"""
overlap_t.py (Stage AJ): four ways to count the evidence in overlapping trades.
"""
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import numpy as np
import overlap_t as ot

FAILS = []


def check(name, ok, extra=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + ("" if ok else f"  {extra}"))
    if not ok: FAILS.append(name)


rng = np.random.default_rng(1)
start = np.repeat(np.arange(0, 50, 5), 2)
rets = rng.normal(0.01, 0.05, len(start))
t0, df0 = ot.entry_t(rets, start)
t1, df1 = ot.overlap_t(rets, start, start + 5)
check("trades that never overlap: every date is its own evidence", df1 == 9 and abs(t1 - t0 * np.sqrt(10 / 9)) < 1e-9, (t0, t1, df1))
t2, df2 = ot.overlap_t(rets, start, np.full(len(start), 1000))
check("trades all held together are close to one piece of evidence, not ten", df2 < 1, df2)
check("a record that cannot be measured has shown nothing", ot.p_value(t2, df2) == 1.0 and ot.p_value(float("nan"), 5) == 1.0)
pnl = np.arange(1.0, 24.0)
tb, dfb = ot.blocks_t(pnl, 5)
check("blocks count back from now and drop the short one", dfb == 3 and abs(tb - ot._t([pnl[3:8].sum(), pnl[8:13].sum(), pnl[13:18].sum(),
                                                                                       pnl[18:23].sum()])) < 1e-9)
check("fewer than three blocks is not a record", ot.p_value(*ot.blocks_t(pnl, 10)) == 1.0)
check("the live rule's p is the normal one, the others allow for a short record", abs(ot.p_value(2.576, None) - 0.005) < 1e-4
      and ot.p_value(2.576, 10) > 0.01)

R = rng.normal(0, 0.01, (1000, 1)) + rng.normal(0, 0.02, (1000, 40))                    # a market and forty stocks, no skill
R -= R.mean(axis=0)
a, b, s = ot.fund(np.random.default_rng(2), 60, 21, 2, 40)
v = np.cumprod(1 + R[:60][:, s] * ((np.arange(60)[:, None] >= a) & (np.arange(60)[:, None] < b)), axis=0)
check("the daily profits add up to the trades' own total", abs(np.diff(np.vstack([np.ones(len(s)), v]), axis=0).sum() - (v[-1] - 1).sum()) < 1e-9)
check("open trades end with the record, and the dates are staggered", b.max() == 60 and len(np.unique(a)) >= 20 and (b > a).all())
luck = ot.simulate(R, sims=400, windows=(60,), holds=(5, 40), picks=(2,))
f = {(r["hold"], r["method"]): r["0.05"] for r in luck}
check("no skill, long holds: today's rule passes far too many", f[(40, "entry")] > 0.15, f)
check("no skill: the daily count keeps its promise", max(f[(5, "daily")], f[(40, "daily")]) < 0.09, f)
skill = ot.simulate(R, sims=200, edge=0.003, windows=(60,), holds=(5, 40), picks=(2,))
check("an edge is found more often than luck", all(np.mean([r["0.05"] for r in skill if r["method"] == m]) >
                                                    np.mean([r["0.05"] for r in luck if r["method"] == m]) for m in ot.METHODS))
row = lambda m, q5, q05: {"method": m, "0.05": q5, "0.005": q05}
ch = ot.choose([row("entry", .2, .1), row("overlap", .07, .007), row("daily", .05, .005), row("blocks", .05, .009)],
               [row("entry", 1, .9), row("overlap", 1, .3), row("daily", 1, .4), row("blocks", 1, .1)])
check("the rule: honest at every level first, then the most often right", ch["honest"] == ["overlap", "daily"] and ch["chosen"] == "daily", ch)
check("none honest, none chosen", ot.choose([row(m, .5, .5) for m in ot.METHODS], [row(m, 1, 1) for m in ot.METHODS])["chosen"] is None)

c = sqlite3.connect(":memory:")
c.row_factory = sqlite3.Row
c.execute("CREATE TABLE prices (ticker TEXT, date TEXT, close REAL)")
c.execute("CREATE TABLE symbols (ticker TEXT, security_type TEXT, data_quality TEXT)")
for tk, n, q in (("SPY", 300, None), ("AAA", 300, None), ("BBB", 300, None), ("NEW", 100, None), ("BAD", 300, "anomalous")):
    c.execute("INSERT INTO symbols VALUES (?,?,?)", (tk, "etf" if tk == "SPY" else "common_stock", q))
    px = 50 * np.cumprod(1 + rng.normal(0.001, 0.01, 300))
    c.executemany("INSERT INTO prices VALUES (?,?,?)", [(tk, str(np.datetime64("2007-01-01") + np.timedelta64(i, "D")), float(px[i])) for i in range(300 - n, 300)])
P = ot.panel(c)
check("the panel: stocks priced throughout, bad data out, each one's own average removed", P.shape == (299, 2)
      and abs(P.mean(axis=0)).max() < 1e-12, P.shape)
e = ot.register(c)
check("registered once", e["status"] == "REGISTERED" and ot.register(c)["version"] == 1)

print(f"\n{len(FAILS)} failure(s)")
sys.exit(1 if FAILS else 0)
