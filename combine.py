"""
New strategies out of the parts of the old ones (Stage AQ6; owner 2026-12-26, docs/ADDENDUM_I_OWNER_DIRECTIVE.md: "a system
that combines all possible existing components and random ideas to create new and novel trading strategies, back test all of
these. Never stop").

A part is an entry rule, one clause of an entry rule, an exit rule or a stop-and-time plan. Parts come from the contender
list (contenders.py), from every translated paper, book and web rule in the library (knowledge_translations), and from a
random clause over a random column. Seven ways to join them:

    both      A's entry AND B's entry, A's exits
    clause    A's entry AND one clause of B
    swap      one clause of A replaced by one clause of B
    either    A's entry OR B's entry, A's exits
    exits     A's entry with B's exits, stop and time limit
    filter    A's entry AND a random clause
    wild      one or two random clauses with random exits (a random idea, no parents)

Every one leaves with a price stop and a time limit. A batch is tested on 2016-2019, and whatever made money there on
2020-2022: the pipeline's two windows, its simulator (next-open fills, costs) and its panels. 2023 on is not read; a
strategy that gets a paper fund has its one look later (holdout.py), like every other.

Kept for paper: it made money on both windows, on enough trades and separate days, AND its worse window beats the worse
window of each parent by `improve`. Most joins of two rules that make money also make money; the second condition is what
makes a new strategy worth a paper fund instead of a copy of one we have. The best `paper_per_day` waiting get a fund, the
rest wait. Every trial is a row in combo_trials, kept whatever the result, and counts in multiple_testing.py.

    ./run_bounded.sh ./venv/bin/python combine.py --run [--n 60]     # one batch, then the day's paper funds
    ./venv/bin/python combine.py --report
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import copy
import hashlib
import json
import logging
import random
import sqlite3
import sys
from datetime import datetime, timezone

from train_model import FEATURE_COLS
from universe import load_config

log = logging.getLogger("combine")
DEFAULTS = {"batch": 60, "winners": 200, "parents": 16, "library_share": 0.35, "max_columns": 26, "random_columns": 10,
            "min_trades": 30, "min_dates": 20, "improve": 1.1, "paper_per_day": 5, "memo": 24}
KINDS = {"both": 3, "clause": 3, "swap": 2, "either": 1, "exits": 3, "filter": 4, "wild": 4}       # how often each is drawn
RANK_CUTS = (0.05, 0.1, 0.2, 0.3, 0.5, 0.7, 0.8, 0.9, 0.95)
SPANS = (3, 5, 10, 21, 63, 126, 252)
LEVELS = {"close", "volume", "dollar_volume_20", "market_cap", "sma_50", "sma_200", "atr_14"}      # changes are in percent
FLAGS = {"price_above_sma50", "price_above_sma200", "golden_cross", "obv_rising"}
STOPS, HOLDS, TRAILS = (2.0, 3.0, 4.0, 6.0, 10.0), (3, 5, 10, 20, 40, 60), (None, None, 3.0, 5.0)
SOURCE = "combination"


def settings(cfg: dict) -> dict:
    return {**DEFAULTS, **((cfg or {}).get("combine") or {})}


def init(conn) -> None:
    conn.execute("""CREATE TABLE IF NOT EXISTS combo_trials (
        id INTEGER PRIMARY KEY AUTOINCREMENT, at TEXT NOT NULL, batch TEXT NOT NULL, hash TEXT NOT NULL UNIQUE,
        kind TEXT NOT NULL, name TEXT NOT NULL, genome TEXT NOT NULL, parents TEXT NOT NULL,
        first TEXT, second TEXT, score REAL, to_beat REAL, verdict TEXT NOT NULL,
        strategy_key TEXT, enrolled_at TEXT)""")
    conn.commit()


def digest(g: dict) -> str:
    return hashlib.sha256(json.dumps(g, sort_keys=True).encode()).hexdigest()[:16]


# --- the parts ----------------------------------------------------------------------------------------------------------

def clauses(node: dict) -> list:
    """The conditions an entry rule requires together."""
    if node.get("op") == "and":
        return [c for a in node["args"] for c in clauses(a)]
    return [node]


def join(op: str, parts: list) -> dict:
    out = parts[0]
    for p in parts[1:]:
        out = {"op": op, "args": [out, p]}
    return out


def limits(risk: dict | None) -> dict:
    """A price stop and a time limit on everything (the owner's rule 7)."""
    r = copy.deepcopy(risk or {})
    if not float(r.get("stop_atr_multiple") or 0) > 0:
        r["stop_atr_multiple"] = 3.0
    r["max_hold_days"] = int(min(60, max(1, r.get("max_hold_days") or 20)))           # 60: the longest the simulator measures
    return r


def _tree(g) -> bool:
    return isinstance(g, dict) and isinstance(g.get("entry"), dict) and isinstance(g.get("exit"), dict) \
        and bool(g["entry"].get("op"))


def winners(conn, cfg, n: int) -> list:
    """[(key, name, genome)] of the best contenders that are rules (a two-way fund or a basket has no parts to lend)."""
    import contenders
    import slots
    keys = contenders.stored(conn, n)
    if not keys:
        keys = [(r["key"], r["version"]) for r in contenders.build(conn, cfg) if r["contender"]][:n]
    out = []
    for key, ver in keys:
        try:
            g = slots.genome_for(conn, key, ver)
        except Exception as e:                                    # noqa: BLE001
            log.warning(f"{key}: {type(e).__name__}: {e}")
            continue
        if _tree(g):
            r = conn.execute("SELECT name FROM league_strategies WHERE strategy_key=? AND version=?", (key, ver)).fetchone()
            out.append((key, r[0] if r else key, {k: g[k] for k in ("entry", "exit", "risk") if k in g}))
    return out


def library(conn) -> list:
    """[(entry id, name, genome)] of every rule translated out of a paper, book or page, used or not."""
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='knowledge_translations'").fetchone():
        return []
    out = []
    for eid, name, g in conn.execute(
            "SELECT t.entry_id, e.strategy_name, t.genome FROM knowledge_translations t JOIN knowledge_entries e USING (entry_id) "
            "WHERE t.genome IS NOT NULL AND t.machine_translatable IN ('YES','PARTIAL') AND t.data_available LIKE 'YES%' "
            "ORDER BY t.entry_id").fetchall():
        g = json.loads(g)
        if _tree(g):
            out.append((f"library:{eid}", name, {k: g[k] for k in ("entry", "exit", "risk") if k in g}))
    return out


def random_clause(rng: random.Random, columns: list) -> dict:
    """One condition on one column, stated so that it means the same in any year: a rank among the day's stocks, or a
    distance from the stock's own average."""
    col = rng.choice(columns)
    if col in FLAGS:
        return {"op": rng.choice(("gt", "lt")), "args": [{"col": col}, {"const": 0.5}]}
    form = rng.choice(("rank", "rank", "change", "own"))
    if form == "own":
        z = {"op": "zscore", "args": [{"col": col}], "n": rng.choice(SPANS[2:])}
        up = rng.random() < 0.5
        return {"op": "gt" if up else "lt", "args": [z, {"const": rng.choice((0.5, 1.0, 1.5, 2.0)) * (1 if up else -1)}]}
    node = {"col": col}
    if form == "change":
        node = {"op": "pct_change" if col in LEVELS else "delta", "args": [node], "n": rng.choice(SPANS)}
    cut = rng.choice(RANK_CUTS)
    return {"op": "gt" if cut >= 0.5 else "lt", "args": [{"op": "rank", "args": [node]}, {"const": cut}]}


def random_risk(rng: random.Random) -> dict:
    r = {"stop_atr_multiple": rng.choice(STOPS), "max_hold_days": rng.choice(HOLDS)}
    t = rng.choice(TRAILS)
    return {**r, "trailing_atr_multiple": t} if t else r


NEVER = {"op": "lt", "args": [{"const": 1.0}, {"const": 0.0}]}          # an exit rule that never fires: the plan does the selling


def make(rng: random.Random, parents: list, columns: list) -> dict:
    """One new strategy: {kind, name, genome, parents}. `parents`: (key, name, genome), the winners first in the list."""
    kind = rng.choices(list(KINDS), weights=list(KINDS.values()))[0]
    if kind == "wild" or len(parents) < 2:
        parts = [random_clause(rng, columns) for _ in range(rng.choice((1, 2, 2)))]
        g = {"entry": join("and", parts), "exit": rng.choice((NEVER, random_clause(rng, columns))), "risk": random_risk(rng)}
        return {"kind": "wild", "name": "Random idea", "genome": g, "parents": []}
    (ka, na, a), (kb, nb, b) = rng.sample(parents, 2)
    g, used = {"entry": a["entry"], "exit": a["exit"], "risk": limits(a.get("risk"))}, [(ka, na), (kb, nb)]
    if kind in ("both", "either"):
        g["entry"] = join("and" if kind == "both" else "or", [a["entry"], b["entry"]])
    elif kind == "clause":
        g["entry"] = join("and", [a["entry"], rng.choice(clauses(b["entry"]))])
    elif kind == "swap":
        mine = clauses(a["entry"])
        mine[rng.randrange(len(mine))] = rng.choice(clauses(b["entry"]))
        g["entry"] = join("and", mine)
    elif kind == "exits":
        g["exit"], g["risk"] = b["exit"], limits(b.get("risk"))
    else:
        g["entry"], used = join("and", [a["entry"], random_clause(rng, columns)]), [(ka, na)]
    return {"kind": kind, "name": " + ".join(n[:32] for _, n in used), "genome": copy.deepcopy(g), "parents": [k for k, _ in used]}


def draw(conn, cfg, n: int, seed: str) -> tuple:
    """(parents used, new strategies) of one batch. The columns the batch reads stay under `max_columns`, because the
    panel holds them all at once."""
    import storage
    s, rng = settings(cfg), random.Random(seed)
    columns = rng.sample(sorted(set(FEATURE_COLS) | {"returns", "dollar_volume_20"} | set(storage.PANEL_COLS)), int(s["random_columns"]))
    best, lib = winners(conn, cfg, int(s["winners"])), library(conn)
    rng.shuffle(best)
    rng.shuffle(lib)
    parents, seen, cols, want = [], set(), set(columns), int(s["parents"])
    from_lib = round(want * float(s["library_share"])) if best else want
    for pool, k in ((best, want - from_lib), (lib, from_lib)):
        got = 0
        for key, name, g in pool:
            c = storage.columns_read([g])
            if got >= k:
                break
            if digest(g) in seen or len(cols | c) > int(s["max_columns"]):
                continue
            seen.add(digest(g))
            cols |= c
            parents.append((key, name, g))
            got += 1
    known = {r[0] for r in conn.execute("SELECT hash FROM combo_trials")} | seen
    out = []
    for _ in range(n * 20):
        if len(out) >= n:
            break
        c = make(rng, parents, columns)
        c["hash"] = digest(c["genome"])
        if c["hash"] not in known:
            known.add(c["hash"])
            out.append(c)
    return parents, out


# --- the test -----------------------------------------------------------------------------------------------------------

def measure(g: dict, p, cm, size: float, cap: int) -> dict:
    """One strategy on one window."""
    import numpy as np

    import contenders
    import simulator
    r = simulator.simulate(g, p, cm, size, max_entries=cap)
    n = int(r["n_trades"])
    hold = float(r["avg_hold_days"] or 0)
    per = float(r["net_pnl_usd"]) / n / size if n else 0.0
    return {"trades": n, "dates": int(len(np.unique(p.dates[r["entry_rows"]]))) if n else 0, "per_trade": per, "hold": hold,
            "score": per * contenders.PER / max(hold, contenders.DEFAULTS["hold_floor"]),
            "gross_usd": float(r["gross_pnl_usd"]), "costs_usd": float(r["costs_usd"]), "net_usd": float(r["net_pnl_usd"]),
            "win_rate": float(r["win_rate"])}


def verdict(first: dict, second: dict | None, to_beat: float | None, s: dict) -> str:
    for w, years in ((first, "2016-19"), (second, "2020-22")):
        if w is None:
            continue
        if w["trades"] < s["min_trades"] or w["dates"] < s["min_dates"]:
            return f"too few trades {years}"
        if w["net_usd"] <= 0:
            return f"lost money {years}"
    if second is None:
        return "open"
    score = min(first["score"], second["score"])
    if to_beat is not None and score < max(to_beat, 0.0) * s["improve"]:
        return "made money, no better than its parts"
    return "waiting"


def _store(conn, batch: str, c: dict, first, second, score, to_beat, what: str) -> None:
    conn.execute("INSERT OR IGNORE INTO combo_trials (at, batch, hash, kind, name, genome, parents, first, second, score, to_beat, "
                 "verdict) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                 (datetime.now(timezone.utc).isoformat(timespec="seconds"), batch, c["hash"], c["kind"], c["name"],
                  json.dumps(c["genome"], sort_keys=True), json.dumps(c["parents"]), first and json.dumps(first),
                  second and json.dumps(second), score, to_beat, what))
    conn.commit()


def run(conn, cfg, n: int | None = None, seed: str | None = None) -> dict:
    """One batch: draw, test on both windows, keep the record."""
    import costs as costs_mod
    import factory_pipeline as fp
    import genome as gn
    import storage
    init(conn)
    s, f = settings(cfg), cfg["factory"]
    batch = seed or f"{datetime.now(timezone.utc):%Y-%m-%d}#{conn.execute('SELECT COUNT(DISTINCT batch) FROM combo_trials').fetchone()[0]}"
    parents, new = draw(conn, cfg, int(n or s["batch"]), batch)
    part = {digest(g): {"hash": digest(g), "kind": "part", "name": name, "genome": g, "parents": [], "key": key}
            for key, name, g in parents}
    had = {r[0]: r[1] for r in conn.execute("SELECT hash, score FROM combo_trials WHERE kind='part'")}
    todo = [c for h, c in part.items() if h not in had] + new
    size, cap, cm = float(cfg["risk"]["position_size_usd"]), int(f["max_entries_per_backtest"]), costs_mod.CostModel(cfg)
    need, cols = any(storage.needs_panel(c["genome"]) for c in todo), storage.columns_read([c["genome"] for c in todo])
    first, second = {}, {}
    for w, got in ((tuple(f["backtest_window"]), first), (tuple(f["validation_window"]), second)):
        live = [c for c in todo if w[0] == f["backtest_window"][0] or c["kind"] == "part" or verdict(first[c["hash"]], None, None, s) == "open"]
        p = fp.panel(conn, cfg, w, need, cols=cols) if live else None
        if p is None:
            break
        p.memo = gn.Memo(int(s["memo"]))                         # the batch shares its clauses
        for c in live:
            try:
                got[c["hash"]] = measure(c["genome"], p, cm, size, cap)
            except Exception as e:                                # noqa: BLE001
                log.warning(f"{c['name']}: {type(e).__name__}: {e}")
                first.pop(c["hash"], None)
        todo = [c for c in todo if c["hash"] in first]
        p.memo = None
    fp._PANELS.clear()
    score = {h: v for h, v in had.items() if v is not None}
    for c in todo:
        a, b = first[c["hash"]], second.get(c["hash"])
        if a and b:
            score[c["hash"]] = min(a["score"], b["score"])
    by_key = {c["key"]: h for h, c in part.items()}
    out = {"batch": batch, "tested": 0, "parts": 0, "waiting": 0, "verdicts": {}}
    for c in todo:
        a, b = first[c["hash"]], second.get(c["hash"])
        if c["kind"] == "part":
            _store(conn, batch, c, a, b, score.get(c["hash"]), None, "a part")
            out["parts"] += 1
            continue
        beat = max((score[by_key[k]] for k in c["parents"] if by_key.get(k) in score), default=None)
        what = verdict(a, b, beat, s)
        _store(conn, batch, c, a, b, score.get(c["hash"]), beat, what)
        out["tested"] += 1
        out["verdicts"][what] = out["verdicts"].get(what, 0) + 1
        out["waiting"] += what == "waiting"
    return out


# --- the way onto paper -------------------------------------------------------------------------------------------------

def enrol(conn, cfg) -> list:
    """The best waiting ones get a paper fund, `paper_per_day` a day and one a day per first parent. From there they are
    strategies like any other: dead companies, the one unseen look, the stress battery, the contender list."""
    import factory_pipeline as fp
    import hold_period
    import league
    import storage
    import strategy_objects as so
    init(conn)
    s, f, today = settings(cfg), cfg["factory"], datetime.now(timezone.utc).date().isoformat()
    took = [json.loads(r[0]) for r in conn.execute("SELECT parents FROM combo_trials WHERE substr(enrolled_at,1,10)=?", (today,))]
    room, used, out = int(s["paper_per_day"]) - len(took), {p[0] for p in took if p}, []
    for r in conn.execute("SELECT * FROM combo_trials WHERE verdict='waiting' ORDER BY score DESC").fetchall():
        if len(out) >= room:
            break
        parents, g = json.loads(r["parents"]), json.loads(r["genome"])
        if parents and parents[0] in used:
            continue
        a, b = json.loads(r["first"]), json.loads(r["second"])
        key = so.key_for("combo", {"genome": r["hash"]})
        how = {"wild": "a random idea"}.get(r["kind"], f"made from {r['name']} ({r['kind']})")
        ver = so.register(conn, {
            "strategy_key": key, "name": f"New: {r['name']}"[:80], "family": "combination", "league": "tactical", "genome": g,
            "parameters": {"kind": r["kind"], "parents": parents, "trial": r["id"]}, "source": SOURCE, "source_ref": r["hash"],
            "parent_key": parents[0] if parents and not parents[0].startswith("library:") else None,
            "hypothesis": f"Machine-made, {how}. Its worse window made {r['score']:+.2%} per 20 sessions held"
                          + (f" against {r['to_beat']:+.2%} for its best part." if r["to_beat"] is not None else "."),
            "data_requirements": ["features"] + (["daily_fundamentals"] if storage.needs_panel(g) else []),
            "universe": "common stock, price and liquidity floors"}, author="combine")["version"]
        so.decide(conn, key, ver, "PROMOTE", "rules specified with a stop plan", to_state=league.SPECIFIED)
        for phase, w, m, state in (("backtest", f["backtest_window"], a, league.BACKTESTED),
                                   ("validation", f["validation_window"], b, league.VALIDATED)):
            so.record_metrics(conn, key, ver, phase, window=json.dumps(list(w)), survivorship_status="SURVIVORSHIP_LIMITED",
                              **{k: m[k] for k in ("gross_usd", "costs_usd", "net_usd", "trades", "win_rate")})
            so.decide(conn, key, ver, "PROMOTE", f"{phase}: {m['trades']} trades, net ${m['net_usd']:+.2f}", to_state=state,
                      classification="PROFITABLE" if state == league.VALIDATED else None, evidence=m)
        hold_period.record(conn, key, ver, a["hold"], "combine backtest")
        so.decide(conn, key, ver, "PROMOTE", "made money on both windows and beat its parts", to_state=league.PROMISING,
                  classification="PROMISING")
        fp.enroll(conn, cfg, key, ver, {"family": "combination"}, g)
        conn.execute("UPDATE combo_trials SET verdict='on paper', strategy_key=?, enrolled_at=? WHERE id=?",
                     (key, datetime.now(timezone.utc).isoformat(timespec="seconds"), r["id"]))
        conn.commit()
        used |= set(parents[:1])
        out.append(key)
    return out


def report(conn, limit: int = 15) -> str:
    import genome as gn
    init(conn)
    n = dict(conn.execute("SELECT verdict, COUNT(*) FROM combo_trials GROUP BY 1").fetchall())
    made = sum(v for k, v in n.items() if k != "a part")
    L = [f"{made} new strategies made and tested; {n.get('on paper', 0)} on paper, {n.get('waiting', 0)} waiting."]
    L += [f"  {v:>6}  {k}" for k, v in sorted(n.items(), key=lambda x: -x[1])]
    L += ["", f"  {'worst window':>12} {'its parts':>10}  strategy"]
    for r in conn.execute("SELECT * FROM combo_trials WHERE verdict IN ('waiting','on paper') ORDER BY score DESC LIMIT ?", (limit,)):
        L.append(f"  {r['score']:>12.2%} {'—' if r['to_beat'] is None else format(r['to_beat'], '.2%'):>10}  [{r['kind']}] {r['name']}: "
                 f"{gn.describe(json.loads(r['genome'])['entry'])[:110]}")
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--n", type=int)
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    cfg = load_config()
    conn = sqlite3.connect(cfg["database"]["market_data_path"], timeout=120)
    conn.row_factory = sqlite3.Row
    if a.run:
        runtime.be_nice()
        print(json.dumps(run(conn, cfg, a.n), indent=1))
        print(f"new paper funds: {enrol(conn, cfg)}")
    print(report(conn))
    return 0


if __name__ == "__main__":
    sys.exit(main())
