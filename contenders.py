"""
The list of possible real-money strategies (Stage AQ1; owner 2026-12-26, docs/ADDENDUM_I_OWNER_DIRECTIVE.md: "If it makes
money, if it has a positive P&L it's good, add it to the list of possible real money contestants").

One row per strategy that is running on paper. It is a CONTENDER when it made money on every period it has been measured
on, has a price stop and has an exit limit:

    history    2016-2019 with the companies that died (survivorship_backtests). A two-way fund, or a strategy with no
               other history, uses the window its stress battery ran on
    2020-22    the validation window
    unseen     2023 on, its one look (holdout_results)
    paper      since `since`, open positions marked at the last close
    live       its real-money trades, whenever it had any

A period with fewer than `min_period_trades` trades (paper: `min_dates` separate entry days) is not measured: its sign is
noise, so it neither helps nor hurts. All figures are net of modelled costs. Nothing is compared with an index.

The order: `checks` first, then `score`.
    checks     +1 for each period it made money on, +1 if it still makes money when every dead company is a total loss,
               +1 for a stress battery PASS and -1 for a FAIL, +1 for a second-market HOLDS and -1 for a FAILS.
               A failed check moves a strategy down the list. It never removes it.
    score      the net result per 20 sessions held in its WORST period. The paper and live figures count from the first
               trade, pulled toward the backtest in proportion to how few entry days they have (`prior_dates`).

Many strategies were tried, so some of the best places are luck: the list says how many were measured, and the paper and
live records push the lucky ones down as they lengthen.

    ./venv/bin/python contenders.py              # the list (writes nothing)
    ./venv/bin/python contenders.py --write      # store tonight's list (daily.sh, before the rotation)
    ./venv/bin/python contenders.py --audit      # stops and exit limits of every strategy on paper
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import json
import math
import sqlite3
import statistics as st
import sys
from collections import defaultdict
from datetime import datetime, timezone

import slots
import stop_plans
from universe import load_config

DEFAULTS = {"min_period_trades": 20, "min_dates": 20, "min_live_trades": 10, "prior_dates": 60, "min_trades": 30,
            "hold_floor": 5, "keep_rows": 400}
PER = 20                                       # sessions: the common holding time every result is scaled to
PERIODS = ("history", "validation", "unseen", "paper", "live")


def settings(cfg: dict) -> dict:
    return {**DEFAULTS, **((cfg or {}).get("contenders") or {})}


def _has(conn, table: str) -> bool:
    return bool(conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def exits_of(g: dict | None) -> tuple:
    """(has a price stop, has an exit limit) — the owner's rule 7. A time limit, a take-profit or the strategy's own exit
    rule is a limit; a price stop alone is not."""
    plan = stop_plans.from_genome(g)
    kinds = {r["type"] for r in plan}
    if ((g or {}).get("risk") or {}).get("stop_pct_col"):
        kinds.add("fixed_pct")
    return bool(kinds & (set(stop_plans.PRICE_STOPS) - {"option_expiry"})), bool(kinds & {"time", "take_profit", "strategy"})


def rules_of(conn, cfg, key: str, version: int) -> tuple:
    """(the strategy's rules, whether a slot can trade them). The score model's fund stores no rules: its stop and its limit
    are the ones paper_trading gives it. The slots have no buying path for that fund or for the Kalman pair."""
    try:
        g = slots.genome_for(conn, key, version)
    except Exception:                                        # noqa: BLE001 — unreadable rules cannot trade
        g = None
    if key.startswith("paper:") and not g:
        r = conn.execute("SELECT strategy FROM paper_runs WHERE run_id=?", (key.split(":", 1)[1],)).fetchone()
        if r and r[0] == "model":
            k = cfg["risk"]
            stop = {"stop_atr_multiple": k["stop_loss_atr_multiple"]} if k["stop_loss_type"] == "atr" else \
                {"stop_pct": k["stop_loss_fixed_pct"]}
            return {"risk": stop | {"max_hold_days": cfg["labeling"]["horizon_days"]}}, False
    return g, (g or {}).get("family") != "kalman_pair"


# --- the evidence, one loader per period; every per-trade figure is a FRACTION of the trade -----------------------------

def _factory(conn, cfg) -> dict:
    """(key, version) -> {history, zero, validation, unseen: (per trade, trades)}, hold days."""
    size = float(cfg["risk"]["position_size_usd"])
    out = defaultdict(dict)
    if _has(conn, "survivorship_backtests"):
        for r in conn.execute("SELECT strategy_key, version, mode, per_trade, trades, avg_hold_days FROM survivorship_backtests "
                              "WHERE mode IN ('as_is', 'zero') ORDER BY computed_at"):
            k = (r[0], int(r[1]))
            if r[3] is None or not r[4]:
                continue
            out[k]["history" if r[2] == "as_is" else "zero"] = (float(r[3]), int(r[4]))
            if r[2] == "as_is" and r[5]:
                out[k]["hold"] = float(r[5])
    if _has(conn, "strategy_metrics"):
        for r in conn.execute("SELECT strategy_key, version, net_usd, trades FROM strategy_metrics WHERE phase='validation' "
                              "ORDER BY id"):
            if r[3] and r[2] is not None:                    # dollars on trades of position_size_usd
                out[(r[0], int(r[1]))]["validation"] = (float(r[2]) / int(r[3]) / size, int(r[3]))
        # An ETF rule's history is its own 2006-2019 backtest: the dead-company runs are for stocks.
        for r in conn.execute("SELECT m.strategy_key, m.version, m.net_usd, m.trades FROM strategy_metrics m JOIN strategy_meta s "
                              "ON s.strategy_key=m.strategy_key AND s.version=m.version WHERE m.phase='backtest' AND "
                              "s.source='etf_rotation' ORDER BY m.id") if _has(conn, "strategy_meta") else ():
            if r[3] and r[2] is not None:
                out[(r[0], int(r[1]))].setdefault("history", (float(r[2]) / int(r[3]) / size, int(r[3])))
    if _has(conn, "holdout_results"):
        for r in conn.execute("SELECT strategy_key, version, per_trade, trades FROM holdout_results"):
            if r[2] is not None and r[3]:
                out[(r[0], int(r[1]))]["unseen"] = (float(r[2]), int(r[3]))
    return out


def _lab(conn, cfg, runs: list) -> dict:
    """run_id -> the same for the search's own strategies, whose windows are in `evaluations`."""
    if not (_has(conn, "strategies") and _has(conn, "evaluations") and cfg.get("lab")):
        return {}
    import degradation
    size, lab, out = float(cfg["risk"]["position_size_usd"]), cfg["lab"], {}
    for rid in runs:
        sid, _ = degradation._link(conn, rid)
        if not sid:
            continue
        e = {}
        for name, a, b in (("history", "search_start", "search_end"), ("validation", "validation_start", "validation_end")):
            r = conn.execute("SELECT net_pnl_usd, n_trades FROM evaluations WHERE strategy_id=? AND window_start=? AND "
                             "window_end=? LIMIT 1", (sid, lab[a], lab[b])).fetchone()
            if r and r[1] and r[0] is not None:
                e[name] = (float(r[0]) / int(r[1]) / size, int(r[1]))
        out[rid] = e
    return out


def live_record(conn) -> dict:
    """key -> [(return, entry day)] of every closed real-money round trip, basket positions kept apart by symbol."""
    if not _has(conn, "slot_trades"):
        return {}
    opened, out = {}, defaultdict(list)
    for slot, sym, action, px, key, why, at in conn.execute(
            "SELECT slot_id, symbol, action, price, strategy_key, reason, at FROM slot_trades WHERE mode='LIVE' ORDER BY id"):
        if action == "OPEN":
            opened[(slot, sym)] = (key, float(px), str(at)[:10])
        elif not str(why or "").startswith("corporate action"):
            o = opened.pop((slot, sym), None)
            if o and o[1] > 0 and px:
                out[o[0]].append((float(px) / o[1] - 1, o[2]))
    return out


def _verdicts(conn, table: str) -> dict:
    """(key, version) -> True / False of the newest verdict in stress_battery or second_market."""
    if not _has(conn, table):
        return {}
    return {(r[0], int(r[1] or 1)): bool(r[2]) for r in conn.execute(
        f"SELECT strategy_key, version, passes FROM {table} WHERE test='verdict' AND passes IS NOT NULL ORDER BY run_at")}


def _battery_history(conn, key: str, version: int = 1, whole_fund: bool = False) -> tuple | None:
    """(net per 20 sessions of the whole book, count) over the window its newest battery ran on. A two-way fund always
    holds one thing, so months stand for its trades: ten switches in ten years is a long record, not ten observations."""
    if not _has(conn, "stress_battery"):
        return None
    r = conn.execute("SELECT detail, window_start, window_end FROM stress_battery WHERE strategy_key=? AND version=? AND "
                     "test='verdict' ORDER BY run_at DESC LIMIT 1", (key, version)).fetchone()
    d = json.loads(r[0]) if r else {}
    n = int(conn.execute("SELECT COUNT(*) FROM prices WHERE ticker='SPY' AND date BETWEEN ? AND ?",
                         (r[1], r[2])).fetchone()[0]) if r else 0
    if d.get("net") is None or not d.get("trades") or n < PER:
        return None
    return float(d["net"]) * PER / n, n // PER if whole_fund else int(d["trades"])


def _pairs(conn, s: dict, since: str) -> list:
    """The two-way and metal funds (pair_funds.py): history from their battery run, paper from their own equity."""
    if not _has(conn, "pair_funds"):
        return []
    out = []
    for name, label in conn.execute("SELECT name, label FROM pair_funds WHERE status='open'").fetchall():
        key = f"pair:{name}"
        ev = {"hold": PER, "scaled": ("history", "paper")}
        h = _battery_history(conn, key, whole_fund=True)
        if h:
            ev["history"] = h
        eq = [float(x[0]) for x in conn.execute("SELECT equity_usd FROM pair_fund_equity WHERE name=? AND date>=? ORDER BY date",
                                                (name, since))]
        if len(eq) > 1 and eq[0]:                            # one position holding the whole fund: sessions stand for dates
            ev["paper"] = ((eq[-1] / eq[0] - 1) * PER / (len(eq) - 1), len(eq) - 1)
        out.append({"key": key, "version": 1, "name": label, "family": "pair", "ev": ev})
    return out


def judge(ev: dict, s: dict, stop: bool, limit: bool, battery=None, second=None, tradable: bool = True) -> dict:
    """The verdict on one strategy's evidence. ev: period -> (per trade, trades or entry days), plus zero, hold and
    `scaled`, the periods already stated per 20 sessions."""
    hold = max(float(ev.get("hold") or PER), float(s["hold_floor"]))
    unit = {p: 1.0 if p in ev.get("scaled", ()) else PER / hold for p in PERIODS}
    need = {"paper": s["min_dates"], "live": s["min_live_trades"]}
    got = {p: ev[p] for p in PERIODS if ev.get(p) and ev[p][1] >= need.get(p, s["min_period_trades"])}
    per = {p: v[0] * unit[p] for p, v in got.items()}
    past = [per[p] for p in ("history", "validation", "unseen") if p in per]
    base = st.mean(past) if past else 0.0
    worst = {p: v for p, v in per.items() if p not in ("paper", "live")}
    for p in ("paper", "live"):                              # a short record counts for as much as it is long
        if ev.get(p) and ev[p][1]:
            v, n = ev[p][0] * unit[p], ev[p][1]
            worst[p] = (v * n + base * s["prior_dates"]) / (n + s["prior_dates"])
    lost = [p for p in PERIODS if p in got and got[p][0] <= 0]
    trades = sum(v[1] for p, v in got.items())
    why = ("no price stop" if not stop else "no exit limit" if not limit else
           "lost money on " + ", ".join(lost) if lost else
           "nothing measured yet" if not got else
           f"{trades} trades measured (needs {s['min_trades']})" if trades < s["min_trades"] else
           "contender" if tradable else "the slots cannot trade this kind")
    zero = ev.get("zero")
    checks = (sum(1 for p in got if got[p][0] > 0) + (1 if zero and zero[0] > 0 else 0)
              + sum(0 if v is None else 1 if v else -1 for v in (battery, second)))
    return {"contender": why == "contender", "why": why, "checks": checks, "score": min(worst.values()) if worst else 0.0,
            "measured": got, "lost": lost, "hold": hold}


def build(conn, cfg) -> list:
    """Every open paper strategy with its evidence and verdict, contenders first, best first."""
    import profit_rotation as pr
    s, since = settings(cfg), pr.settings(cfg)["since"]
    paper, live = pr.honest(conn, cfg), live_record(conn)
    link = {r[2]: (r[0], int(r[1])) for r in conn.execute("SELECT strategy_key, version, run_id FROM factory_paper_link")} \
        if _has(conn, "factory_paper_link") else {}
    fac, bat, sec = _factory(conn, cfg), _verdicts(conn, "stress_battery"), _verdicts(conn, "second_market")
    runs = conn.execute("SELECT run_id, coalesce(label, name), coalesce(family, '') FROM paper_runs WHERE status='open' "
                        "AND coalesce(family, '') != ?", (pr.REPLICA_FAMILY,)).fetchall()
    lab = _lab(conn, cfg, [r[0] for r in runs if r[0] not in link and str(r[2]).startswith("lab")])
    rows = []
    for rid, name, fam in runs:
        key, src = f"paper:{rid}", link.get(rid)
        ver = pr._version(conn, key)
        ev = dict(fac.get(src) or {}) if src else {**(lab.get(rid) or {}), **(fac.get((key, ver)) or {})}
        rows.append({"key": key, "version": ver, "source": src[0] if src else None, "name": name, "family": fam, "ev": ev,
                     "paper": paper.get(rid), "live": live.get(key, []) + (live.get(src[0], []) if src else [])})
    rows += [{**p, "source": None, "paper": None, "live": live.get(p["key"], [])} for p in _pairs(conn, s, since)]
    for r in rows:
        ev, p, lv = r["ev"], r["paper"], r["live"]
        if not any(ev.get(x) for x in ("history", "validation", "unseen")):
            h = _battery_history(conn, r["key"], r["version"])
            if h:
                ev |= {"history": h, "scaled": ("history",)}
        if p:
            ev["paper"] = (p["mean"] / 100, p["dates"])      # the paper record is in per cent
        if lv:
            ev["live"] = (st.mean(x for x, _ in lv), len(lv))
        g, tradable = rules_of(conn, cfg, r["key"], r["version"])
        if g and "hold" not in ev:
            ev["hold"] = min(float((g.get("risk") or {}).get("max_hold_days") or PER), 60.0)
        k, alias = (r["key"], r["version"]), (r["source"], link.get(r["key"].split(":", 1)[-1], (None, 1))[1])
        r["battery"], r["second"] = bat.get(k, bat.get(alias)), sec.get(k, sec.get(alias))
        r |= judge(ev, s, *exits_of(g), r["battery"], r["second"], tradable)
    rows.sort(key=lambda r: (not r["contender"], -r["checks"], -r["score"], r["key"]))
    for i, r in enumerate(rows, 1):
        r["rank"] = i if r["contender"] else None
    return rows


def init(conn) -> None:
    conn.execute("""CREATE TABLE IF NOT EXISTS contenders (
        as_of TEXT NOT NULL, strategy_key TEXT NOT NULL, version INTEGER NOT NULL, name TEXT, family TEXT, rank INTEGER,
        checks INTEGER, score REAL, history REAL, validation REAL, unseen REAL, paper REAL, paper_dates INTEGER, live REAL,
        live_trades INTEGER, hold_days REAL, battery INTEGER, second_market INTEGER, why TEXT, evidence TEXT,
        PRIMARY KEY (as_of, strategy_key))""")
    conn.commit()


def record(conn, cfg, rows: list, as_of: str | None = None) -> int:
    """Store tonight's list: the first `keep_rows` contenders and every slot holder. A rerun replaces its own night."""
    init(conn)
    as_of = as_of or datetime.now(timezone.utc).date().isoformat()
    held = {h["strategy_key"] for h in slots.current(conn, cfg).values() if h}
    keep = [r for r in rows if (r["rank"] and r["rank"] <= settings(cfg)["keep_rows"]) or r["key"] in held]
    val = lambda r, p: (r["ev"].get(p) or (None, None))      # noqa: E731
    conn.execute("DELETE FROM contenders WHERE as_of=?", (as_of,))
    conn.executemany(f"INSERT INTO contenders VALUES ({','.join('?' * 20)})", [
        (as_of, r["key"], r["version"], r["name"], r["family"], r["rank"], r["checks"], r["score"], val(r, "history")[0],
         val(r, "validation")[0], val(r, "unseen")[0], val(r, "paper")[0], val(r, "paper")[1], val(r, "live")[0],
         val(r, "live")[1], r["hold"], r["battery"], r["second"], r["why"],
         json.dumps({p: r["ev"][p] for p in PERIODS + ("zero",) if r["ev"].get(p)})) for r in keep])
    conn.commit()
    return len(keep)


def stored(conn, limit: int | None = None) -> list:
    """[(key, version)] of the newest stored list, best first."""
    if not _has(conn, "contenders"):
        return []
    return [(r[0], int(r[1])) for r in conn.execute(
        "SELECT strategy_key, version FROM contenders WHERE as_of=(SELECT MAX(as_of) FROM contenders) AND rank IS NOT NULL "
        "ORDER BY rank LIMIT ?", (limit or -1,))]


def _pct(v) -> str:
    return "—" if v is None or (isinstance(v, float) and math.isnan(v)) else f"{v * 100:+.2f}%"


def render(rows: list, limit: int = 40) -> str:
    good = [r for r in rows if r["contender"]]
    L = [f"CONTENDERS — {len(good)} of {len(rows):,} strategies on paper made money on every period measured, with a stop and "
         f"an exit limit",
         "  net per trade; checks and order: contenders.py", "",
         "| # | strategy | checks | per 20 sessions, worst period | 2016-19 | 2020-22 | 2023 on | paper (days) | live (trades) | "
         "stress | second market |", "|---:|---|---:|---:|---:|---:|---:|---:|---:|---|---|"]
    word = {None: "not tested", True: "PASS", False: "FAIL"}
    for r in good[:limit]:
        v = lambda p, n=False: (_pct(r["ev"][p][0]) + (f" ({r['ev'][p][1]})" if n else "")) if r["ev"].get(p) else "—"  # noqa: E731
        L.append(f"| {r['rank']} | {str(r['name'])[:46].replace('|', '/')} `{r['key']}` | {r['checks']} | {_pct(r['score'])} | "
                 f"{v('history')} | {v('validation')} | {v('unseen')} | {v('paper', True)} | {v('live', True)} | "
                 f"{word[r['battery']]} | {word[r['second']]} |")
    left = defaultdict(int)
    for r in rows:
        if not r["contender"]:
            left[r["why"] if not r["why"][0].isdigit() else "too few trades measured"] += 1
    L += ["", "Not on the list: " + "; ".join(f"{n} {w}" for w, n in sorted(left.items(), key=lambda x: -x[1])[:12])]
    return "\n".join(L)


def audit(conn, cfg, rows: list) -> str:
    """Rule 7: which strategies lack a stop or an exit limit."""
    bad = [r for r in rows if r["why"] in ("no price stop", "no exit limit")]
    L = [f"STOPS AND EXIT LIMITS — {len(rows) - len(bad):,} of {len(rows):,} strategies on paper have both"]
    return "\n".join(L + [f"  {r['key']} {str(r['name'])[:50]}: {r['why']}" for r in bad])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--audit", action="store_true")
    ap.add_argument("--limit", type=int, default=40)
    a = ap.parse_args(argv)
    cfg = load_config()
    path = cfg["database"]["market_data_path"]
    conn = sqlite3.connect(path if a.write else f"file:{path}?mode=ro", uri=not a.write, timeout=120)
    conn.row_factory = sqlite3.Row
    rows = build(conn, cfg)
    if a.write:
        record(conn, cfg, rows)
    print(audit(conn, cfg, rows) if a.audit else render(rows, a.limit))
    return 0


if __name__ == "__main__":
    sys.exit(main())
