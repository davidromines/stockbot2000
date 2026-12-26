"""
how_it_earns.py: the figures that say how a strategy makes its money are right on trades worked out by hand, and each
condition of an entry rule is taken out in turn.

Run: PYTHONPATH=. ./venv/bin/python tests/regression/test_how_it_earns.py
"""
import runtime  # noqa: F401
import sqlite3

import numpy as np
import pandas as pd

import genome as gn
import how_it_earns as h

FAILS = []


def check(name, ok, detail=""):
    print(f"  {'ok  ' if ok else 'FAIL'} {name}" + (f"  {detail}" if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


t = pd.DataFrame({"entry_date": pd.to_datetime(["2016-02-01"] * 10 + ["2017-02-01"] * 10), "ticker": list("ABCDEFGHIJ") * 2,
                  "ret": [0.10] * 6 + [-0.05] * 4 + [0.02] * 4 + [-0.05] * 5 + [1.00],
                  "held": [5] * 10 + [15] * 10, "end": ["exit_rule"] * 6 + ["stop_loss"] * 4 + ["max_hold"] * 4 + ["stop_loss"] * 5 + ["max_hold"]})
p = h.profile(t, {"rank(x) > 0.8": [40, 0.4]}, t.assign(state=["Bull"] * 10 + ["Bear"] * 10))
check("mean and win rate", abs(p["per_trade"] - t["ret"].mean()) < 1e-12 and p["win_rate"] == 0.55)
check("average win and loss", abs(p["win"] - (0.6 + 0.08 + 1.0) / 11) < 1e-12 and abs(p["loss"] + 0.05) < 1e-12)
check("how the trades end", p["ends"]["stop_loss"]["trades"] == 9 and abs(p["ends"]["exit_rule"]["per_trade"] - 0.1) < 1e-12)
check("by year", p["years"]["2016"]["sum"] > 0 and p["years"]["2017"]["trades"] == 10)
check("without the best 5% (here one trade)", abs(p["without_best"] - (t["ret"].sum() - 1.0) / 19) < 1e-12)
check("what a condition adds: the trade with it less the trade without it",
      abs(p["conditions"]["rank(x) > 0.8"]["adds"] - (p["per_trade"] - 0.01)) < 1e-12)
check("by market", set(p["regimes"]) == {"Bull", "Bear"})
w = h.words(p)
check("in words", "20 trades" in w and "2 of 2 years" in w and "stop 45%" in w and "larger wins than losses" in w, w)
low = h.words(h.profile(t.assign(ret=-0.01)))
check("a strategy that lost says so", "lost money" in h.words(h.profile(t.assign(ret=[0.01] * 10 + [-0.05] * 10))) and "won 0%" in low, low)

gt = lambda c, x: {"op": "gt", "args": [{"col": c}, {"const": x}]}      # noqa: E731
e3 = {"op": "and", "args": [{"op": "and", "args": [gt("rsi_14", 50), gt("adx_14", 20)]}, gt("bb_pct", 0.5)]}
got = h.without(e3)
check("three conditions, each left out once", [x[0] for x in got] == ["rsi_14 > 50", "adx_14 > 20", "bb_pct > 0.5"])
df = pd.DataFrame({"ticker": ["A"] * 4, "date": pd.date_range("2020-01-01", periods=4), "rsi_14": [60, 60, 40, 60.],
                   "adx_14": [30, 10, 30, 30.], "bb_pct": [.9, .9, .9, .1]})
check("the rule without its second condition", list(np.asarray(gn.evaluate(got[1][1], df)).astype(int)) == [1, 1, 0, 0])
check("one condition: nothing to leave out", h.without(gt("rsi_14", 50)) == [])

c = sqlite3.connect(":memory:")
c.row_factory = sqlite3.Row
import contenders                                             # noqa: E402
import stress_battery as sb                                   # noqa: E402
contenders.stored = lambda conn, limit=None: [("a", 1), ("etf", 1), ("b", 1), ("d", 1)][:limit]
sb.sleeve = lambda conn, slot, k, v: {"key": k, "version": v, "kind": "timing" if k == "etf" else "genome", "genome": {}, "end": "2022-12-31"}
seen = []
h.measure = lambda conn, cfg, items: seen.append([s["key"] for s in items]) or {("a", 1): p}
check("the best ones first", h.run(c, {}, 2) == 2 and seen[-1] == ["a", "b"], str(seen))
h.run(c, {}, 2)
check("a second run goes on with the next; one without trades is not tried again", seen[-1] == ["d"], str(seen))
check("read back", h.of(c, "a", 1)["trades"] == 20 and h.of(c, "b", 1) is None)
c.execute("CREATE TABLE contenders (strategy_key TEXT, version INTEGER, name TEXT)")
c.execute("INSERT INTO contenders VALUES ('a', 1, 'First')")
check("the report names it", "**1. First**" in h.render(c))

print("\n  ALL PASS" if not FAILS else f"\n  {len(FAILS)} FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
