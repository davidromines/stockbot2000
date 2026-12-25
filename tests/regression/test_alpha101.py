"""Stage AI1: the formula engine. Hand-worked operators, the language, and no formula sees a later day.
Run: ./venv/bin/python tests/regression/test_alpha101.py"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import runtime  # noqa: E402,F401
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import alpha101 as a  # noqa: E402

failed = 0


def check(name, ok, detail=""):
    global failed
    failed += not ok
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"  {detail}" if not ok else ""))


def col(*v):
    return np.array(v, dtype="float64")[:, None]


def same(x, y, tol=1e-9):
    return np.allclose(np.asarray(x, dtype=float), np.asarray(y, dtype=float), atol=tol, rtol=tol, equal_nan=True)


N = np.nan
x = col(1, 3, 2, 5, 4)
# --- operators, worked by hand ---
check("delay", same(a.delay(x, 2), col(N, N, 1, 3, 2)))
check("delta", same(a.TS["delta"](x, 1), col(N, 2, -1, 3, -1)))
check("sum", same(a.ts_sum(x, 3), col(N, N, 6, 10, 11)))
check("product", same(a.product(x, 2), col(N, 3, 6, 10, 20)))
check("ts_min and ts_max", same(a.ts_min(x, 3), col(N, N, 1, 2, 2)) and same(a.ts_max(x, 3), col(N, N, 3, 5, 5)))
check("ts_argmax counts days back, today 0", same(a.ts_argbest(x, 3, 1), col(N, N, 1, 0, 1)))
check("ts_argmin", same(a.ts_argbest(x, 3, -1), col(N, N, 2, 1, 2)))
check("ts_argmax takes the most recent of a tie", same(a.ts_argbest(col(5, 1, 5), 3, 1)[-1], [0]))
check("ts_rank", same(a.ts_rank(x, 3), col(N, N, 2 / 3, 1, 2 / 3)))
check("ts_rank averages ties", same(a.ts_rank(col(2, 2, 1), 2), col(N, 0.75, 0.5)))
check("decay_linear weights today most", same(a.decay_linear(x, 3), col(N, N, (3 * 2 + 2 * 3 + 1) / 6, (15 + 4 + 3) / 6, (12 + 10 + 2) / 6)))
check("a missing bar gives no value, in the window only", same(a.ts_sum(col(1, N, 1, 1, 1), 2), col(N, N, N, 2, 2)))
rng = np.random.default_rng(1)
u, v = rng.normal(size=(60, 4)), rng.normal(size=(60, 4))
U, V = pd.DataFrame(u), pd.DataFrame(v)
check("stddev matches pandas", same(a.stddev(u, 7), U.rolling(7).std()))
check("correlation matches pandas", same(a.correlation(u, v, 7), U.rolling(7).corr(V), 1e-8))
check("covariance matches pandas", same(a.covariance(u, v, 7), U.rolling(7).cov(V), 1e-8))
check("ts_rank matches pandas", same(a.ts_rank(u, 9), U.rolling(9).rank(pct=True)))
flat = a.correlation(np.full((8, 1), 0.1), rng.normal(size=(8, 1)), 5)
check("a constant input has no correlation", np.isnan(flat).all(), flat.ravel())

# --- the language ---
P = a.Panel(["2020-01-01", "2020-01-02"], ["A", "B", "C", "D"],
            {"open": [[1, 2, 3, 4]] * 2, "high": [[4, 4, 4, 4]] * 2, "low": [[1, 1, 1, 1]] * 2,
             "close": [[1, 2, 3, 4], [2, 2, 6, 2]], "volume": [[10, 20, 30, 40]] * 2}, [[True, True, True, False]] * 2)
ev = lambda s: np.broadcast_to(a.evaluate(a.parse(s), P), (2, 4))[1]  # noqa: E731
check("precedence", same(ev("1 + 2 * 3 - 4 / 2"), [5] * 4) and same(ev("(1 + 2) * 3"), [9] * 4))
check("power binds tighter than minus", same(ev("-2^2"), [-4] * 4) and same(ev("2^3"), [8] * 4))
check("left to right", same(ev("8 - 3 - 2"), [3] * 4) and same(ev("8 / 4 / 2"), [1] * 4))
check("?: with a comparison", same(ev("(open < 3) ? 1 : -1"), [1, 1, -1, -1]))
check("nested ?: and ||", same(ev("open == 1 ? 7 : open == 2 || open == 4 ? 8 : 9"), [7, 8, 9, 8]))
check("names in any case", same(ev("Ts_Max(CLOSE, 2)"), [2, 2, 6, 4]))
check("returns", same(ev("returns"), [1, 0, 1, -0.5]))
check("adv is the average volume in shares", same(ev("adv2"), [10, 20, 30, 40]))
check("rank is across the stocks that can be bought", same(ev("rank(open)"), [1 / 3, 2 / 3, 1, N]))
check("scale sums to one", same(ev("scale(open)"), [1 / 6, 2 / 6, 3 / 6, N]))
check("min with a number is over days, with a formula the lower of two",
      same(ev("min(close, 2)"), [1, 2, 3, 2]) and same(ev("min(close, open)"), [1, 2, 3, 2]) and
      same(ev("max(close, 2)"), [2, 2, 6, 4]) and same(ev("max(low, open)"), [1, 2, 3, 4]))
check("day counts are rounded down", same(ev("sum(open, 2.9)"), [2, 4, 6, 8]))
check("a division by zero is no value", np.isnan(ev("open / (high - 4)")).all())
check("an unknown comparison is unknown", np.isnan(ev("(open / (high - 4)) < 1 ? 1 : 2")).all())
check("signedpower keeps the sign", same(ev("signedpower(-1 * open, 2)"), [-1, -4, -9, -16]))
for bad in ("rank(open", "open close", "nosuch(open, 2)", "vwap", "open $ 2"):
    try:
        ev(bad)
        check(f"refuses {bad!r}", False)
    except ValueError:
        check(f"refuses {bad!r}", True)
check("score is for buyable stocks only", same(a.score("open", P)[1], [1, 2, 3, N]))

# --- the paper's text ---
txt = ("Alpha#1: (rank(open) - 0.5) Alpha#2: (-1 * rank(vwap)) Alpha#3: ((open < 1) ? 1 : (-1 * 1)) 9 Alpha#4: rank(low) + "
       "rank(high) 10 Alpha#5: (cap * 1) Alpha#53: (-1 * open) Alpha#101: ((close - open) / .5) A.1. Functions (Below) 7")
got = a.parse_paper(txt)
check("price formulas only, page numbers gone", got == {1: "(rank(open) - 0.5)", 3: "((open < 1) ? 1 : (-1 * 1))",
                                                       4: "rank(low) + rank(high)", 101: "((close - open) / .5)"}, got)
check("the fingerprint ignores spacing", a.fingerprint("(A + b)") == a.fingerprint("(a+B)"))

# --- picking ---
tie = a.tiebreak(P)
check("the best scores, missing ones never", list(a.picks(np.array([1.0, N, 3.0, 2.0]), tie[0], 2)) == [2, 3])
check("the tie-break is fixed and differs by day", same(tie, a.tiebreak(P)) and len(np.unique(tie)) == 8 and tie.max() < 1)

# --- no formula sees a later day ---
T, S = 420, 40
rng = np.random.default_rng(7)
c = 50 * np.exp(np.cumsum(rng.normal(0, 0.02, (T, S)), axis=0))
o = c * np.exp(rng.normal(0, 0.01, (T, S)))
h, lo = np.maximum(o, c) * (1 + rng.random((T, S)) * 0.01), np.minimum(o, c) * (1 - rng.random((T, S)) * 0.01)
vol = np.round(1e6 * np.exp(rng.normal(0, 0.5, (T, S))))
hole = rng.random((T, S)) < 0.0005
big = a.Panel([str(d)[:10] for d in pd.bdate_range("2018-01-01", periods=T)], [f"S{i}" for i in range(S)],
              {k: np.where(hole, N, w) for k, w in zip(a.FIELDS, (o, h, lo, c, vol))}, rng.random((T, S)) < 0.98)
own = {900: "rank(ts_rank(correlation(rank(close), adv10, 6), 4)) * sign(delta(close, 3)) - scale(stddev(returns, 5))",
       901: "(ts_min(low, 5) < delay(open, 2)) ? decay_linear(volume / adv20, 8) : product(1 + returns, 3)",
       902: "covariance(rank(high), rank(volume), 5) + ts_argmax(close, 10) + ts_argmin(low, 7) + ts_max(sum(returns, 4), 3)"}
paper = a.load_formulas()
print(f"  ({len(paper)} formulas in the file)" if paper else "  (no formula file here: the paper's formulas are not checked)")
late, empty = [], []
for n, f in {**own, **paper}.items():
    full = a.score(f, big)
    if any(not same(full[t], a.score(f, big.head(t + 1))[t], 1e-12) for t in (T - 30, T - 7)):
        late.append(n)
    if np.isfinite(full[-20:]).mean() < 0.5:
        empty.append(n)
check("a day's scores are the same after every later day is deleted", not late, late)
check("every formula gives a score", not empty, empty)

# --- the price unit ---
r = a.unit_check(big, {1: "-1 * delta(close, 1)", 2: "-1 * returns"}, first=30)
check("a price change in dollars depends on the unit, a return does not", r[2] == 1.0 and r[1] < a.UNIT_KEEP, r)

print("FAILED" if failed else "ok", failed or "")
sys.exit(1 if failed else 0)
