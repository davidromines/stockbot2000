"""
The published shortlist (owner 2026-12-24: "go with this", docs/HISTORY.md 2026-12-25).

The rotation's bar is what luck reaches among every paper fund (about 2,700 of them: t 4.1), so slots 4 and 6 sit empty.
A short list fixed in advance faces far fewer lucky draws. This builds one, in an order that cannot be bent to the result:

    --register   pick the candidates by the rule below and register them. No stress test has been seen at this point.
    --run        run the stress battery (stress_battery.py) on exactly those, then freeze up to `MAX_LIST` that pass. Once.
    (no flag)    nightly, daily.sh [9k10]: each listed strategy's paper trades entered AFTER the freeze. Shadow: it changes
                 no slot.
    --report     the list and the newest night

Who may be a candidate: a rule written from a paper or a textbook template (never bred, varied or recombined by our own
search, and not `analog_top`, which is our own method), that has had its one look at 2023+, has an open paper fund, made money
in that look, and beat random picks in 2016-2019, in 2020-2022 and in the look. Ranked by the smallest of those three margins
per trade. Up to two per type, the second reading different columns; a rule identical to one already taken is dropped.
A type is what the entry rule reads, not what the paper is called: some reproductions do not match their title.
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import hashlib
import json
import logging
import math
import sqlite3
import statistics as st
import sys
from datetime import datetime, timezone
from pathlib import Path

import profit_rotation as pr
import stress_battery as sb

EXP = "published_shortlist_v1"
MAX_LIST, PER_TYPE = 10, 2
FILTERS = {"log_dollar_volume", "price_above_sma200", "altman_z", "market_cap"}      # who may be bought, not why
TYPES = (("short interest", {"short_volume_ratio_20"}), ("earnings surprise", {"sue"}),
         ("cash flow and accruals", {"accruals", "fcf_to_price"}), ("profitability", {"roa", "gross_profitability"}),
         ("fundamental score", {"piotroski_f"}), ("value", {"book_to_market", "earnings_yield"}),
         ("share issuance and debt", {"net_share_issuance", "debt_to_equity"}), ("momentum", {"sma_50", "sma_200"}),
         ("oversold", {"rsi_14", "bb_pct", "cci_20"}))
PRICE_ONLY = {"momentum": "momentum", "reversal": "short-term reversal", "volatility": "low volatility"}   # by family name


def init(conn) -> None:
    conn.execute("""CREATE TABLE IF NOT EXISTS shortlist (
        list TEXT NOT NULL, frozen_on TEXT NOT NULL, strategy_key TEXT NOT NULL, version INTEGER NOT NULL, rank INTEGER,
        type TEXT, name TEXT, PRIMARY KEY (list, strategy_key))""")
    conn.execute("""CREATE TABLE IF NOT EXISTS shortlist_nights (
        as_of TEXT NOT NULL, list TEXT NOT NULL, strategy_key TEXT NOT NULL, dates INTEGER, trades INTEGER, mean REAL,
        h1 REAL, h2 REAL, t REAL, days INTEGER, t_daily REAL, bar REAL, clears INTEGER,
        PRIMARY KEY (as_of, list, strategy_key))""")
    conn.commit()


def columns(node, out=None) -> set:
    """Every column a rule reads."""
    out = set() if out is None else out
    if isinstance(node, dict):
        if "col" in node:
            out.add(node["col"])
        for v in node.values():
            columns(v, out)
    elif isinstance(node, list):
        for v in node:
            columns(v, out)
    return out


def kind(cols: set, family: str) -> str | None:
    if "close" in cols and cols & {"fcf_to_price", "book_to_market", "earnings_yield"}:
        return "value with momentum"
    for name, any_of in TYPES:
        if cols & any_of:
            return name
    return next((t for k, t in PRICE_ONLY.items() if k in family), None) if cols == {"close"} else None


def candidates(conn) -> list:
    """Every strategy that meets the rule in the module docstring, best first."""
    margin = {}
    for r in conn.execute("SELECT strategy_key, version, phase, trades, excess_vs_null_usd x FROM strategy_metrics WHERE "
                          "(phase='backtest' AND window LIKE '%2016%') OR (phase='validation' AND window LIKE '%2020%') "
                          "ORDER BY id"):
        margin.setdefault((r["strategy_key"], r["version"]), {})[r["phase"]] = \
            r["x"] / r["trades"] if r["trades"] and r["x"] is not None else None
    out = []
    for r in conn.execute("""SELECT h.strategy_key, h.version, h.trades, h.excess_vs_null_usd x, m.family, l.name, f.run_id,
                                    p.strategy FROM holdout_results h
                             JOIN strategy_meta m USING (strategy_key, version)
                             JOIN strategy_provenance v USING (strategy_key, version)
                             JOIN factory_paper_link f USING (strategy_key, version)
                             JOIN paper_runs p ON p.run_id = f.run_id
                             LEFT JOIN league_strategies l USING (strategy_key, version)
                             WHERE v.origin_kind IN ('ORIGINAL_REPRODUCTION', 'TEMPLATE')
                             AND m.source IN ('factory_template', 'knowledge_reproduction') AND m.family != 'analog_top'
                             AND p.status = 'open' AND h.net_usd > 0 AND h.trades > 0"""):
        m = margin.get((r["strategy_key"], r["version"]), {})
        ms = [m.get("backtest"), m.get("validation"), r["x"] / r["trades"] if r["x"] is not None else None]
        g = json.loads(r["strategy"])
        cols = columns(g["entry"]) - FILTERS
        if None in ms or min(ms) <= 0 or not kind(cols, r["family"]):              # unknown blocks
            continue
        out.append({"key": f"paper:{r['run_id']}", "source_key": r["strategy_key"], "name": str(r["name"])[:80],
                    "type": kind(cols, r["family"]), "columns": sorted(cols), "margin_usd": round(min(ms), 4),
                    "rule": hashlib.sha256(json.dumps([g.get(k) for k in ("entry", "exit", "risk")],
                                                      sort_keys=True).encode()).hexdigest()[:12]})
    return sorted(out, key=lambda c: (-c["margin_usd"], c["key"]))


def pick(cands: list) -> list:
    taken, rules = {}, set()
    for c in cands:
        mine = taken.setdefault(c["type"], [])
        if len(mine) < PER_TYPE and c["rule"] not in rules and c["columns"] not in [m["columns"] for m in mine]:
            mine.append(c)
            rules.add(c["rule"])
    return sorted((c for v in taken.values() for c in v), key=lambda c: (-c["margin_usd"], c["key"]))


def choose(picks: list, passed: set) -> list:
    """Up to MAX_LIST passers: the best of every type first, then the seconds; each by margin."""
    ok = [c for c in picks if c["key"] in passed]
    first = {}
    for c in ok:
        first.setdefault(c["type"], c["key"])
    return sorted(ok, key=lambda c: (first[c["type"]] != c["key"], -c["margin_usd"]))[:MAX_LIST]


def register(conn) -> dict:
    import experiment_registry as er
    try:
        return er.get(conn, EXP)
    except er.RegistryError:
        pass
    cands, latest = candidates(conn), conn.execute("SELECT MAX(date) FROM prices WHERE ticker='SPY'").fetchone()[0]
    picks = pick(cands)
    spec = {"primary_metric": "stress battery verdict", "universe": "as stress_battery_v1", "entry_rule": picks,
            "exit_rule": "each strategy's own", "holding_period": "each strategy's own", "cost_assumptions": "as stress_battery_v1",
            "evaluation_period": f"{sb.START} to {latest}", "data_version": f"prices to {latest}", "stopping_rule": "one run",
            "sample_size": f"{len(picks)} picks of {len(cands)} candidates", "holdout_policy": "every pick has already had its "
            "one look at 2023+; this list is judged on paper trades entered after the freeze and on nothing earlier",
            "pass_rule": {"battery": sb.RULES, "list": f"the best passer of each type, then the seconds, at most {MAX_LIST}"},
            "end": latest, "code": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:16]}
    er.create(conn, EXP, "Among rules taken from papers that beat random picks in three separate periods, some also survive "
              "the stress battery.", "claude (owner 2026-12-24: build the shortlist)", spec)
    er.register(conn, EXP)
    return er.get(conn, EXP)


def run(conn, cfg, e: dict, battery=sb.run) -> list:
    """The battery on the registered picks, then the frozen list."""
    import experiment_registry as er
    init(conn)
    if e["status"] == er.RUNNING and not conn.execute("SELECT 1 FROM shortlist WHERE list=?", (EXP,)).fetchone():
        logging.warning(f"{EXP}: the last run died before it froze anything; the same picks, seed and dates again")
    elif e["status"] != er.REGISTERED:
        raise SystemExit(f"{EXP} is {e['status']}: it runs once")
    else:
        er.start(conn, EXP)
    spec = json.loads(e["spec"])
    # a pick's one look was spent under its factory key, so its paper key may be tested over the same years
    items = [{**sb.sleeve(conn, "shortlist", c["key"], pr._version(conn, c["key"])), "end": spec["end"]}
             for c in spec["entry_rule"]]
    rows = battery(conn, cfg, items, EXP)
    chosen = choose(spec["entry_rule"], {s["key"] for s, r, _ in rows if r["verdict"] == "PASS"})
    today = datetime.now(timezone.utc).date().isoformat()
    ver = {s["key"]: s["version"] for s in items}
    conn.executemany("INSERT INTO shortlist VALUES (?,?,?,?,?,?,?)",
                     [(EXP, today, c["key"], ver[c["key"]], i, c["type"], c["name"]) for i, c in enumerate(chosen, 1)])
    conn.commit()
    er.complete(conn, EXP, {s["key"]: {"verdict": r["verdict"], "failures": r["failures"]} for s, r, _ in rows},
                f"{sum(r['verdict'] == 'PASS' for _, r, _ in rows)} of {len(rows)} pass; {len(chosen)} frozen on {today}")
    return rows


def judge(conn, cfg) -> list:
    """Each listed strategy on the paper trades it entered after the freeze, open ones marked: the rotation's own honest
    record, with the bar for a list this long. `t_daily` is the same record as daily fund returns, where positions held
    together are not counted as separate evidence."""
    from forward_stats import luck_threshold
    init(conn)
    listed = conn.execute("SELECT * FROM shortlist WHERE list=? ORDER BY rank", (EXP,)).fetchall()
    if not listed:
        return []
    since = conn.execute("SELECT date(?, '+1 day')", (listed[0]["frozen_on"],)).fetchone()[0]
    recs = pr.honest(conn, {**cfg, "profit_rotation": {**(cfg.get("profit_rotation") or {}), "since": since}})
    bar, need, out = luck_threshold(len(listed)), pr._honest_cfg(cfg)["min_dates"], []
    for x in listed:
        rid = x["strategy_key"].split(":", 1)[1]
        r = recs.get(rid) or {"dates": 0, "closed": 0, "open": 0, "mean": None, "h1": None, "h2": None, "t": 0.0}
        d = list(pr._equity_returns(conn, rid, listed[0]["frozen_on"]).values())
        out.append({"key": x["strategy_key"], "type": x["type"], "name": x["name"], "dates": r["dates"],
                    "trades": r["closed"] + r["open"], "mean": r["mean"], "h1": r["h1"], "h2": r["h2"], "t": r["t"],
                    "days": len(d), "t_daily": st.mean(d) / (st.stdev(d) / math.sqrt(len(d))) if len(d) > 2 and st.stdev(d) else None,
                    "bar": bar, "clears": r["dates"] >= need and all((r[k] or 0) > 0 for k in ("mean", "h1", "h2")) and r["t"] >= bar})
    return out


def record(conn, cfg, as_of: str | None = None) -> list:
    rows, as_of = judge(conn, cfg), as_of or datetime.now(timezone.utc).date().isoformat()
    conn.execute("DELETE FROM shortlist_nights WHERE as_of=? AND list=?", (as_of, EXP))        # a rerun replaces its own night
    conn.executemany("INSERT INTO shortlist_nights VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                     [(as_of, EXP, r["key"], r["dates"], r["trades"], r["mean"], r["h1"], r["h2"], r["t"], r["days"],
                       r["t_daily"], r["bar"], int(r["clears"])) for r in rows])
    conn.commit()
    return rows


def render(rows: list) -> str:
    if not rows:
        return "SHORTLIST: nothing frozen"
    num = lambda x, f: "—" if x is None else format(x, f)                                                  # noqa: E731
    L = [f"SHORTLIST (shadow; changes nothing): {len(rows)} strategies on paper trades entered since the freeze; the bar for a "
         f"list this long is t {rows[0]['bar']:.2f}", "",
         "| strategy | type | name | entry dates | trades | mean per trade | t by entry date | t by day | clears |",
         "|---|---|---|---:|---:|---:|---:|---:|---|"]
    L += [f"| {r['key']} | {r['type']} | {r['name'][:44]} | {r['dates']} | {r['trades']} | {num(r['mean'], '+.2f')}% | "
          f"{num(r['t'], '+.2f')} | {num(r['t_daily'], '+.2f')} | {'yes' if r['clears'] else 'no'} |" for r in rows]
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for f in ("register", "run", "report"):
        ap.add_argument(f"--{f}", action="store_true")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    runtime.be_nice()
    from universe import load_config
    cfg = load_config()
    conn = sqlite3.connect(cfg["database"]["market_data_path"], timeout=120)
    conn.row_factory = sqlite3.Row
    if a.register or a.run:
        e = register(conn)
        for c in json.loads(e["spec"])["entry_rule"]:
            print(f"{c['key']}  {c['type']:<24} {c['margin_usd'] / float(cfg['risk']['position_size_usd']):+.2%}  {c['name'][:70]}")
        print(f"{EXP}: {e['status']}")
        if a.run:
            print(sb.render(run(conn, cfg, e)))
    print(render(judge(conn, cfg) if a.report or a.register or a.run else record(conn, cfg)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
