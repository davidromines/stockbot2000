"""
Fifteen rules newly translated from published papers, tested once on history (Stage AQ8).

Owner 2026-12-26: "Should I test the 15 new rules once on history, as I did with the metals rules? ... yes do this."

DeepSeek translated 47 waiting entries of the published-factor library (Jensen, Kelly and Pedersen's list) on 12-26. Most
repeat a rule we already had; these fifteen entry rules are new. Several papers land on the same rule: the first is tested
and the others point at it, so one rule gets one test and one look at the unseen years.

Every rule: buy the top (or bottom) tenth of all stocks by the measure, 3x ATR stop, sold at its time limit.
Four measurements, in this order, and a rule stops at the first one it loses money on:
    2016-2019, 2020-2022, both windows again with the dead companies put back, 2023 to today (looked at once).
Pass: made money on every one, which puts it on the contender list (contenders.judge). A pass goes on paper by itself.

Three of the rules are only near the paper, because the rule language has no such measure: see PROXY.

    python jkp_rules.py --register     # writes the test down before it runs
    ./run_bounded.sh ./venv/bin/python jkp_rules.py --run --write
    python jkp_rules.py --report
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import hashlib
import json
import logging
import sqlite3
from datetime import date
from pathlib import Path

import contenders
import experiment_registry as er
import factory_pipeline as fp
import holdout
import knowledge_factory as kf
import league
import simulator
import strategy_objects as so

log = logging.getLogger("jkp_rules")
ROOT = Path(__file__).resolve().parent
EXP = "jkp_rules_v1"
RULES = {                                      # what it buys: (the entry tested, the entries with the same rule)
    "least net new shares and debt": ("dbnetis_at", ["chcsho_12m", "eqnetis_at", "netis_at"]),
    "most debt for its equity": ("debt_me", []),
    "trading dollars far below usual": ("dolvol_126d", []),
    "cheapest on free cash flow": ("fcf_me", ["ocf_me"]),
    "biggest rise in return on assets": ("niq_at_chg1", ["niq_be_chg1"]),
    "most research spending": ("rd5_at", ["rd_me", "rd_sale"]),
    "best 12 months, skipping the last": ("ret_12_1", ["ret_12_7"]),
    "best 3 months, skipping the last": ("ret_3_1", []),
    "best 6 months, skipping the last": ("ret_6_1", []),
    "best 9 months, skipping the last": ("ret_9_1", []),
    "biggest fall yesterday": ("ret_1_0", []),
    "unusually bad day for that stock": ("rvol_21d", ["rmax5_rvol_21d"]),
    "best year, a year ago": ("seas_1_1an", []),
    "furthest from bankruptcy (Altman Z)": ("z_score", []),
    "volume growth far below usual": ("turnover_126d", []),
}
PROXY = {"trading dollars far below usual": "the paper ranks by the level of dollar volume, ours by the change against the stock's own past",
         "unusually bad day for that stock": "the papers rank by volatility, ours by yesterday's return against the stock's own past",
         "volume growth far below usual": "the paper ranks by shares traded over shares outstanding, ours by volume growth"}


def entry(eid: str) -> str:
    return f"jkp:{eid}"


def same_trades(a: dict, b: dict) -> bool:
    """Two translations that place identical trades: same entry and stop, the same time limit once the simulator's own
    ceiling is applied, and exit conditions that can never be true."""
    def shape(g):
        r = g.get("risk") or {}
        return (json.dumps(g["entry"], sort_keys=True), r.get("stop_atr_multiple"), r.get("take_profit_pct"), r.get("trailing_atr_multiple"),
                min(int(r.get("max_hold_days") or simulator.MAX_HOLD_CAP), simulator.MAX_HOLD_CAP), "never" if never(g["exit"]) else json.dumps(g["exit"]))
    return shape(a) == shape(b)


def never(x: dict) -> bool:
    """`close < 0` or `0 < 0`: how the translator writes "no exit condition"."""
    a = x.get("args") or [{}, {}]
    return x.get("op") == "lt" and a[1].get("const") == 0 and (a[0].get("col") == "close" or a[0].get("const") == 0)


def genome_of(conn, eid: str) -> dict:
    r = conn.execute("SELECT genome FROM knowledge_translations WHERE entry_id=?", (entry(eid),)).fetchone()
    if not r or not r[0]:
        raise SystemExit(f"{entry(eid)} has no translation")
    return json.loads(r[0])


def hashes() -> dict:
    return {f: hashlib.sha256((ROOT / f).read_bytes()).hexdigest()[:16]
            for f in ("jkp_rules.py", "factory_pipeline.py", "simulator.py", "survivorship_backtest.py", "holdout.py", "contenders.py")}


def register(conn, cfg) -> dict:
    er.init(conn)
    try:
        return er.get(conn, EXP)
    except er.RegistryError:
        pass
    f = cfg["factory"]
    er.create(conn, EXP, "At least one of fifteen rules newly translated from published papers makes money on every period we can measure.",
              "claude (owner 2026-12-26: yes do this)",
              {"primary_metric": "net result per trade", "universe": "US common stock over the price and liquidity floors",
               "entry_rule": {n: genome_of(conn, e)["entry"] for n, (e, _) in RULES.items()},
               "exit_rule": "3x ATR stop, or the time limit", "holding_period": f"the paper's, at most {simulator.MAX_HOLD_CAP} sessions",
               "cost_assumptions": "costs.CostModel", "evaluation_period": [f["backtest_window"], f["validation_window"], "both with dead companies",
                                                                           [holdout.START, "today"]],
               "data_version": f"prices to {conn.execute('SELECT MAX(date) FROM prices').fetchone()[0]}", "sample_size": f"{len(RULES)} rules",
               "stopping_rule": "one run; a rule stops at the first period it loses money on",
               "holdout_policy": f"{holdout.START} on is read once, only for rules that made money on everything before it",
               "pass_rule": "net above zero on every period measured (contenders.judge)", "proxies": PROXY, "code": hashes()})
    er.register(conn, EXP)
    return er.get(conn, EXP)


def strategies(conn) -> dict:
    """name -> (key, version). Registers the fifteen, and points the other papers with the same rule at them."""
    kf.init(conn)
    kf.assign_lineage(conn)
    kf.reproduce(conn, only=[entry(e) for e, _ in RULES.values()])
    out = {}
    for name, (eid, others) in RULES.items():
        r = conn.execute("SELECT * FROM knowledge_reproductions WHERE entry_id=?", (entry(eid),)).fetchone()
        out[name] = (r["strategy_key"], int(r["version"]))
        row = dict(r)
        for o in others:
            if not same_trades(genome_of(conn, eid), genome_of(conn, o)):
                raise SystemExit(f"{o} is not the same rule as {eid}")
            twin = {**row, "entry_id": entry(o), "source_claim_text": None, "source_version": None,
                    "reproduction_assumptions": f"same trades as {entry(eid)}; tested once, there"}
            conn.execute(f"INSERT OR IGNORE INTO knowledge_reproductions ({','.join(twin)}) VALUES ({','.join('?' * len(twin))})",
                         tuple(twin.values()))
            conn.execute("INSERT OR IGNORE INTO knowledge_links VALUES (?,?,?,?,?)", (entry(o), *out[name], "SOURCE_REPRODUCTION", kf._now()))
    conn.commit()
    return out


def known(conn) -> dict:
    """The same map without registering anything."""
    out = {}
    for name, (eid, _) in RULES.items():
        r = conn.execute("SELECT strategy_key, version FROM knowledge_reproductions WHERE entry_id=?", (entry(eid),)).fetchone()
        if r:
            out[name] = (r[0], int(r[1]))
    return out


def alive(conn, cfg, keys: dict, periods: tuple) -> list:
    """The strategies measured on each of these periods that lost money on none of them."""
    ev = contenders._factory(conn, cfg)
    return [k for k in keys.values() if all((ev.get(k) or {}).get(p) and ev[k][p][0] > 0 for p in periods)]


def run(conn, cfg) -> dict:
    """The four measurements. Resumable: each part skips what is already stored."""
    import survivorship_backtest as sbt
    keys = strategies(conn)
    todo = [k for k in keys.values() if league.canonical(league.state(conn, *k)) in (league.DISCOVERED, league.SPECIFIED, league.BACKTESTED)]
    log.info(f"{len(todo)} of {len(keys)} rules to test on the two windows")
    if todo:
        fp.batch(conn, cfg, todo)
    second = alive(conn, cfg, keys, ("validation",))
    log.info(f"{len(second)} made money on both windows")
    if second:
        sbt.run(conn, cfg, only=[(k, v, g, fp._needs_fund(so.meta(conn, k, v) or {}, g)) for k, v in second for g in [so.genome(conn, k, v)]])
    third = alive(conn, cfg, keys, ("validation", "history"))
    log.info(f"{len(third)} still do with the dead companies put back")
    if third:
        holdout.run(conn, cfg, only=third)
    return verdicts(conn, cfg)


def verdicts(conn, cfg) -> dict:
    s, ev, out = contenders.settings(cfg), contenders._factory(conn, cfg), {}
    for name, (key, ver) in known(conn).items():
        e = dict(ev.get((key, ver)) or {})
        first = conn.execute("SELECT net_usd, trades FROM strategy_metrics WHERE strategy_key=? AND version=? AND phase='backtest' ORDER BY id DESC",
                             (key, ver)).fetchone()
        j = contenders.judge(e, s, *contenders.exits_of(so.genome(conn, key, ver)))
        size = float(cfg["risk"]["position_size_usd"])
        got = {"2016-2019": (first[0] / first[1] / size, first[1]) if first and first[1] else None, "2020-2022": e.get("validation"),
               "with dead companies": e.get("history"), "2023 on": e.get("unseen")}
        lost = next((p for p, v in got.items() if v and v[0] <= 0), None)
        done = all(got.values())
        out[name] = {"key": key, "version": ver, "periods": got, "pass": bool(done and not lost and j["contender"]),
                     "why": f"lost money on {lost}" if lost else "made money on all four" if done and j["contender"] else
                            f"stopped: {first[1] or 0} trades" if first and league.canonical(league.state(conn, key, ver)) == league.REJECTED else
                            j["why"] if done else "not finished"}
    return out


def render(conn, cfg) -> str:
    v = verdicts(conn, cfg)
    won = [n for n, r in v.items() if r["pass"]]
    cell = lambda x: f"{x[0]:+.2%} ({x[1]:,})" if x else ""                                                       # noqa: E731
    L = [f"# Fifteen rules from published papers, tested once ({EXP})", "",
         f"**{len(won)} of {len(RULES)} made money on every period.** Net result per trade, number of trades in brackets. A rule stops at the first period "
         "it loses money on, and 2023 onwards is looked at once.", "",
         "| buys the tenth of stocks with | 2016-2019 | 2020-2022 | both, with dead companies | 2023 on | verdict |", "|---|---|---|---|---|---|"]
    for n, r in v.items():
        L.append(f"| {n}{' *' if n in PROXY else ''} | " + " | ".join(cell(r["periods"][p]) for p in r["periods"]) + f" | {'**contender**' if r['pass'] else r['why']} |")
    L += ["", "\\* Near the paper, not the same: " + "; ".join(f"{n}: {t}" for n, t in PROXY.items()) + ".", "",
          "A backtest is an upper bound, not a forecast. Fifteen tries on the same years will favour a few by luck; the paper record decides from here.", ""]
    return "\n".join(L)


def main(argv=None) -> int:
    from universe import load_config
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for f in ("register", "run", "report", "write"):
        ap.add_argument(f"--{f}", action="store_true")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    cfg = load_config()
    conn = sqlite3.connect(cfg["database"]["market_data_path"], timeout=120)
    conn.row_factory = sqlite3.Row
    if a.register or a.run:
        e = register(conn, cfg)
        print(f"{EXP}: {e['status']}")
        if a.run:
            if e["status"] == er.COMPLETE:
                raise SystemExit(f"{EXP} is {e['status']}: it runs once")
            if json.loads(e["spec"])["code"] != hashes():
                raise SystemExit("the code is not the registered one")
            if e["status"] == er.REGISTERED:
                er.start(conn, EXP)
            v = run(conn, cfg)
            open_ = [n for n, r in v.items() if r["why"] == "not finished"]
            if open_ or len(v) < len(RULES):
                raise SystemExit(f"not finished, run it again: {', '.join(open_) or 'rules missing'}")
            won = [n for n, r in v.items() if r["pass"]]
            er.complete(conn, EXP, {"passed": won, "rules": {n: {k: r[k] for k in ("key", "periods", "why")} for n, r in v.items()}},
                        f"{len(won)} of {len(RULES)} made money on every period")
    if a.run or a.report:
        text = render(conn, cfg)
        print(text)
        if a.write:
            f = ROOT / "reports" / f"jkp_rules_{date.today().isoformat()}.md"
            f.write_text(text)
            print(f"wrote {f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
