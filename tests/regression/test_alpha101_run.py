"""Stage AI2: the trades, the yardstick and the verdict of the 50-formula test.
Run: ./venv/bin/python tests/regression/test_alpha101_run.py"""
import os
import sqlite3
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import runtime  # noqa: E402,F401
import numpy as np  # noqa: E402

import alpha101 as al  # noqa: E402
import alpha101_run as r  # noqa: E402

failed = 0
N = np.nan


def check(name, ok, detail=""):
    global failed
    failed += not ok
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"  {detail}" if not ok else ""))


def panel(o, c=None, v=None, ok=None):
    o = np.asarray(o, dtype=float)
    c = o if c is None else np.asarray(c, dtype=float)
    v = np.full_like(o, 1e6) if v is None else v
    return al.Panel([f"2020-01-{i + 1:02d}" for i in range(len(o))], [f"S{j}" for j in range(o.shape[1])],
                    {"open": o, "high": o, "low": o, "close": c, "volume": v}, np.ones_like(o, dtype=bool) if ok is None else ok)


# --- one trade, by hand: bought at the open after day 0, sold at the open two sessions later ---
o = np.array([[10, 10, 10, 10], [10, 20, 10, N], [11, 20, 30, 10], [12, N, 40, 10], [12, 9, 40, 10]])
c = np.array([[10, 10, 10, 10], [10, 20, 10, 10], [11, 18, 30, 10], [12, N, 40, 10], [12, 9, 40, 10]])
gain, can = r.paths(panel(o, c), np.zeros((5, 4)), 0, hold=2)
check("two buying days fit", gain.shape == (2, 2, 4))
check("a gain is open to open", np.allclose(gain[0].sum(axis=0)[0], 0.2) and np.allclose(gain[0][:, 0], [0.1, 0.1]), gain[0])
check("no open on the way out: the last close", np.allclose(gain[0].sum(axis=0)[1], 18 / 20 - 1), gain[0][:, 1])
check("a gain stops at +100%", np.allclose(gain[0].sum(axis=0)[2], 1.0), gain[0][:, 2])
check("no open on the way in: not bought", not can[0, 3] and can[1, 3] and (gain[0][:, 3] == 0).all())
g2, _ = r.paths(panel(o, c), np.full((5, 4), 0.01), 0, hold=2)
check("costs are paid once, on the first day", np.allclose(g2[0][:, 0], [0.09, 0.1], atol=1e-6), g2[0][:, 0])
_, can2 = r.paths(panel(o, c), np.full((5, 4), N), 0, hold=2)
check("an unknown cost blocks the buy", not can2.any())

# --- a formula that knows, one that does not ---
rng = np.random.default_rng(5)
T, S = 400, 200
drift = rng.normal(0, 0.01, S)
px = 20 * np.exp(np.cumsum(rng.normal(0, 0.02, (T, S)) + drift * 0.3, axis=0))
P = panel(px)
P.dates = [str(i) for i in range(T)]
gain, can = r.paths(P, np.zeros((T, S)), 10)
tie = al.tiebreak(P)
good = r.trade(np.tile(drift, (T, 1)), tie, gain, can, 10)
check("a score that knows the drift is ahead", good["ahead"] > 0.01 and good["p"] < 1e-6, good)
check("every day buys", good["days"] == T - 1 - 5 - 10)
flat = 20 * np.exp(np.cumsum(rng.normal(0, 0.02, (T, S)), axis=0))
F = panel(flat)
F.dates = P.dates
gain, can = r.paths(F, np.zeros((T, S)), 10)
ts = [r.trade(rng.random((T, S)), tie, gain, can, 10)["t"] for _ in range(60)]
check("scores with no skill have a t around 0 with spread about 1", abs(np.mean(ts)) < 0.4 and 0.75 < np.std(ts) < 1.3, (np.mean(ts), np.std(ts)))
sticky = [r.trade(np.tile(rng.random(S), (T, 1)), tie, gain, can, 10)["t"] for _ in range(60)]
check("...also when the picks stay the same for a year", 0.7 < np.std(sticky) < 1.35, np.std(sticky))
few = np.full((T, S), N)
few[:, :19] = 1.0
check("fewer than 20 scores: no trade, p is 1", r.trade(few, tie, gain, can, 10)["days"] == 0 and r.trade(few, tie, gain, can, 10)["p"] == 1.0)
part = np.full((T, S), N)
part[:, :40] = rng.random((T, 40))
one = r.trade(part, tie, gain, can, 10)
check("the yardstick is the stocks it could score", np.isclose(one["random"], gain[:, :, :40].sum(axis=1).mean(), atol=1e-6), one)

# --- prices as traded ---
D = 30
adj = np.tile([5.0, 50.0, 8.0], (D, 1))                                  # adjusted
real = adj.copy()
real[:15, 0] = 20.0                                                       # a 4-for-1 split on day 15
real[:, 1] = 2.0                                                          # a later reverse split: it traded at $2
split = np.zeros((D, 3))
split[15, 0] = 4.0
m = {"close": real.copy(), "volume": np.full((D, 3), 1e6), "split": split}
m["close"][:, 2] = N                                                      # Yahoo has nothing; column 2 is a synthetic company
own = np.array([False, False, True])
A, R, live, dv = r.panels(panel(adj), m, own, 5.0, 1e6)
on = lambda text: np.take_along_axis(np.broadcast_to(al.evaluate(al.parse(text), R), R.eligible.shape), live, axis=1)    # noqa: E731
check("the $5 floor uses the price people saw", A.eligible[-1].tolist() == [True, False, True])
check("both panels may buy the same stocks", (np.take_along_axis(R.eligible, live, axis=1) == A.eligible).all()
      and R.eligible.sum() == A.eligible.sum())
check("prices are the ones people saw", on("close")[14:16, 0].tolist() == [20, 5] and on("open")[14, 0] == 20)
d5 = on("delta(close, 5)")[:, 0]
check("no window crosses a split, not even one that reads only its two ends", np.isnan(d5[15:20]).all() and (d5[20:] == 0).all()
      and (d5[5:15] == 0).all(), d5)
check("returns ignore the split", np.allclose(on("returns")[1:, 0], 0))
check("a synthetic company keeps its own prices", (on("close")[:, 2] == 8).all())
m["close"][20:, 0] = N
A, *_ = r.panels(panel(adj), m, own, 5.0, 1e6)
check("no price as traded: not bought", not A.eligible[20:, 0].any() and A.eligible[19, 0])

# --- the verdict ---
w = lambda net, ahead, p: {"net": net, "ahead": ahead, "p": p, "t": 0.0}                                              # noqa: E731
res = {n: {k: w(0.01, 0.01, 0.5) for k in r.WINDOWS} for n in range(50)}
res[0][r.DECIDES] = w(0.01, 0.01, 0.0005)
res[1][r.DECIDES] = w(0.01, 0.01, 0.01)
res[2] = {"2016-2019": w(-0.01, 0.01, 0.0005), r.DECIDES: w(0.01, 0.01, 0.0001)}
res[3] = {"2016-2019": w(0.01, -0.01, 0.0005), r.DECIDES: w(0.01, 0.01, 0.0001)}
v = r.judge(res)
check("passes when small after correcting for 50", v[0]["pass"] and abs(v[0]["p_holm"] - 48 * 0.0005) < 1e-12, v[0])
check("p = 0.01 is not enough among 50", not v[1]["pass"])
check("both windows must pay and beat random", not v[2]["pass"] and not v[3]["pass"])

conn = sqlite3.connect(":memory:")
for n in res:
    for k in res[n]:
        res[n][k]["days"] = 1
r.store(conn, res, v, {n: f"rank(close + {n})" for n in res})
back, vb = r.stored(conn)
check("every formula and window is in the trial record", conn.execute("SELECT COUNT(*) FROM alpha_trials").fetchone()[0] == 100
      and vb == v and back[1][r.DECIDES]["p"] == 0.01)
check("the record holds a hash, not the formula", not conn.execute("SELECT 1 FROM alpha_trials WHERE metrics LIKE '%close%'").fetchone())
check("the report names the passer", "**1 of 50 pass** (#0)" in r.render(back, vb))

print("FAILED" if failed else "ok", failed or "")
sys.exit(1 if failed else 0)
