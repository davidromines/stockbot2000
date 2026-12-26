"""
Regression tests for combine.py (Stage AQ6): every machine-made strategy leaves with a stop and a time limit, a batch keeps
to its column budget, nothing after 2022 is read, a new strategy has to beat its parts, and the best ones reach paper.
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import json
import os
import random
import sqlite3
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import combine
import contenders
import factory_pipeline as fp
import genome as gn
import league
import leagues
import paper_trading
import simulator
import storage
import strategy_objects as so

FAILS = []


def check(name, ok, detail=""):
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"  [{detail}]" if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


def rule(col, cut, stop=3.0, hold=20):
    return {"entry": {"op": "gt", "args": [{"op": "rank", "args": [{"col": col}]}, {"const": cut}]},
            "exit": {"op": "lt", "args": [{"col": col}, {"const": 0.0}]}, "risk": {"stop_atr_multiple": stop, "max_hold_days": hold}}


CFG = {"risk": {"position_size_usd": 20, "max_open_positions": 5}, "universe": {"tradeable_types": ["stock"]},
       "factory": {"backtest_window": ["2016-01-01", "2019-12-31"], "validation_window": ["2020-01-01", "2022-12-31"],
                   "max_entries_per_backtest": 5000},
       "combine": {"batch": 12, "parents": 4, "min_trades": 5, "min_dates": 3, "paper_per_day": 2}}
PARENTS = [("fx_a", "Rule A", rule("rsi_14", 0.8)), ("fx_b", "Rule B", rule("adx_14", 0.7)),
           ("fx_c", "Rule C", {**rule("roc_10", 0.6), "entry": {"op": "and", "args": [rule("roc_10", 0.6)["entry"], rule("macd", 0.5)["entry"]]}})]


def connect():
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    c.execute("CREATE TABLE prices (ticker TEXT, date TEXT, close REAL)")
    c.execute("INSERT INTO prices VALUES ('AAA', '2026-12-24', 10.0)")
    for m in (so, leagues, paper_trading, combine):
        m.init(c)
    return c


def frame(start):
    rng, out = np.random.default_rng(3), []
    days = pd.bdate_range(start, periods=120).strftime("%Y-%m-%d")
    for t in range(30):
        close = 20 * np.cumprod(1 + rng.normal(0.001, 0.02, len(days)))
        d = pd.DataFrame({"ticker": f"T{t:02d}", "date": days, "close": close, "open": close, "volume": 1e6, "atr_14": close * 0.03})
        for c in set(gn.BASE_PRIMITIVES) | set(combine.FEATURE_COLS) - {"atr_14"}:
            if c not in d:
                d[c] = rng.normal(0, 1, len(days))
        out.append(d)
    return pd.concat(out, ignore_index=True)


print("\n1. What comes out of the mixer")
rng, cols = random.Random(1), ["rsi_14", "golden_cross", "close", "returns", "roc_10"]
made = [combine.make(rng, PARENTS, cols) for _ in range(600)]
check("all seven ways to join are used", {m["kind"] for m in made} == set(combine.KINDS), str({m["kind"] for m in made}))
check("every one has a price stop and a time limit of at most 60 sessions",
      all(m["genome"]["risk"]["stop_atr_multiple"] > 0 and 1 <= m["genome"]["risk"]["max_hold_days"] <= 60 for m in made))
check("a parent with no stop gets one", combine.limits({"max_hold_days": 252}) == {"max_hold_days": 60, "stop_atr_multiple": 3.0})
check("the parents are left as they were", PARENTS[0][2] == rule("rsi_14", 0.8) and len(combine.clauses(PARENTS[2][2]["entry"])) == 2)
df = frame("2016-01-04").sort_values(["ticker", "date"]).reset_index(drop=True)
bad = []
for m in made[:150]:
    for side in ("entry", "exit"):
        try:
            gn.evaluate(m["genome"][side], df)
        except Exception as e:                                    # noqa: BLE001
            bad.append((m["kind"], side, str(e)))
check("every one can be evaluated", not bad, str(bad[:2]))
check("with fewer than two parents it makes random ideas", combine.make(rng, PARENTS[:1], cols)["kind"] == "wild")

print("\n2. What counts as worth keeping")
s = combine.settings(CFG)
w = lambda net, score, n=50, d=20: {"net_usd": net, "score": score, "trades": n, "dates": d}
check("a loss on either window ends it", combine.verdict(w(-1, -.1), None, None, s) == "lost money 2016-19"
      and combine.verdict(w(1, .1), w(-1, -.1), None, s) == "lost money 2020-22")
check("few separate days is not evidence", combine.verdict(w(5, .1, 500, 2), None, None, s) == "too few trades 2016-19")
check("it has to beat its parts by a tenth, on its worse window",
      combine.verdict(w(1, .05), w(1, .0209), .02, s) == "made money, no better than its parts"
      and combine.verdict(w(1, .05), w(1, .023), .02, s) == "waiting")
check("parts that lost money are beaten by any profit", combine.verdict(w(1, .01), w(1, .001), -.02, s) == "waiting")

print("\n3. A whole batch")
conn, loads = connect(), []


def panel(conn, cfg, window, fundamentals, cols=None):
    loads.append((window, set(cols)))
    d = frame(window[0])
    return simulator.Panel(d, exit_prices=d[["ticker", "date", "close", "open"]])


keep = (fp.panel, combine.winners, combine.library)
fp.panel, combine.winners, combine.library = panel, (lambda *a: list(PARENTS)), (lambda *a: [("library:7", "A paper", rule("cci_20", 0.9))])
try:
    out = combine.run(conn, CFG, seed="t1")
    again = combine.draw(conn, CFG, 12, "t1")[1]
    rows = [dict(r) for r in conn.execute("SELECT * FROM combo_trials")]
    check("every trial is kept, whatever came of it", out["tested"] == 12 and len(rows) == 12 + out["parts"], str(out))
    check("the parts are measured on the same data", out["parts"] >= 3 and all(r["second"] for r in rows if r["kind"] == "part"), str(out))
    check("only the two development windows are read, once each", [w[0][:4] for w, _ in loads] == ["2016", "2020"]
          and max(w[1] for w, _ in loads) == "2022-12-31", str([w for w, _ in loads]))
    check("the columns stay under the budget", len(loads[0][1]) <= s["max_columns"], str(len(loads[0][1])))
    check("the same strategy is never drawn twice", not {c["hash"] for c in again} & {r["hash"] for r in rows})
    first = rows[-1]
    g, p2 = json.loads(first["genome"]), panel(None, None, ("2016-01-01", ""), False, set())
    plain = simulator.simulate(g, p2, __import__("costs").CostModel(CFG), 20.0, max_entries=5000)["net_pnl_usd"]
    check("sharing clauses across the batch changes no result", abs(plain - json.loads(first["first"])["net_usd"]) < 1e-9)
finally:
    fp.panel, combine.winners, combine.library = keep

print("\n4. The way onto paper")
conn.execute("DELETE FROM combo_trials")
ok = {"trades": 60, "dates": 40, "per_trade": .02, "hold": 8.0, "score": .05, "gross_usd": 30.0, "costs_usd": 6.0, "net_usd": 24.0, "win_rate": .6}
for i, (par, score) in enumerate((("fx_a", .05), ("fx_a", .04), ("fx_b", .03), ("fx_c", .02))):
    c = {"hash": f"h{i}", "kind": "both", "name": f"mix {i}", "genome": rule("rsi_14", 0.5 + i / 100), "parents": [par, "library:7"]}
    combine._store(conn, "b", c, ok, ok, score, .01, "waiting")
got = combine.enrol(conn, CFG)
st = [league.canonical(league.state(conn, k, 1)) for k in got]
check("the best one of each first parent gets a paper fund, up to the day's number", len(got) == 2 and st == [league.PAPER] * 2
      and {r[0] for r in conn.execute("SELECT name FROM combo_trials WHERE verdict='on paper'")} == {"mix 0", "mix 2"}, f"{got} {st}")
check("a second pass the same day adds none", combine.enrol(conn, CFG) == [])
check("both windows are on its record", {r[0] for r in conn.execute("SELECT phase FROM strategy_metrics WHERE strategy_key=?", (got[0],))}
      >= {"backtest", "validation"})
check("the trial counter sees them", __import__("multiple_testing").count(conn)["backtests"] == 4)
check("the report reads", "on paper" in combine.report(conn))

print("\n  ALL PASS" if not FAILS else f"\n  {len(FAILS)} FAILED")
raise SystemExit(1 if FAILS else 0)
