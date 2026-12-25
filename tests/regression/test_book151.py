"""Stage AO: the eight book rules, by hand, and the yardstick they are judged against.
Run: ./venv/bin/python tests/regression/test_book151.py"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import runtime  # noqa: E402,F401
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import book151 as bk  # noqa: E402

failed = 0
ALL = [*bk.FUNDS, "SVXY"]


def check(name, ok, detail=""):
    global failed
    failed += not ok
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"  {detail}" if not ok else ""))


def near(a, b, tol=1e-9):
    return bool(np.allclose(np.asarray(a, float), np.asarray(b, float), atol=tol, rtol=0, equal_nan=True))


def bars(n=700, seed=0, **over):
    rng = np.random.default_rng(seed)
    dates = [d.date().isoformat() for d in pd.bdate_range("2017-01-02", periods=n)]
    c = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, (n, len(ALL))), axis=0))
    o = c * np.exp(rng.normal(0, 0.003, c.shape))
    h, l = np.maximum(o, c) * 1.004, np.minimum(o, c) * 0.996
    x = dict(o=o, h=h, l=l, c=c, dv=np.full_like(c, 1e9), vix=20 + 3 * rng.normal(size=n), vix3m=21 + 3 * rng.normal(size=n),
             bill=np.full(n, 2.0), macro={"fed": set(dates[5::40]), "jobs": set(dates[6::21])})
    return bk.Bars(dates, ALL, **{**x, **over})


late, wrong = [], []
for name, rule in bk.RULES.items():
    a, b, cut = bars(), bars(), 500
    for k in ("o", "h", "l", "c"):
        getattr(b, k)[cut + 1:] *= np.random.default_rng(9).uniform(0.5, 2, getattr(b, k)[cut + 1:].shape)
    b.vix[cut + 1:], b.vix3m[cut + 1:] = 60, 20
    wa, wb = rule(a), rule(b)
    late += [name] * (not np.array_equal(wa[:cut + 1], wb[:cut + 1]))
    wrong += [name] * int(not wa.any() or wa.min() < 0 or wa.sum(axis=1).max() > 1 + 1e-9)
check("no rule reads a later day", not late, late)
check("every rule buys, none goes short or borrows", not wrong, wrong)

# --- the rules by hand ---
b = bars(3)
b.h[1], b.l[1], b.c[1] = 110, 100, 109
b.c[1, [4, 7]] = 101, 100.5
b.c[1, ALL.index("SVXY")] = 100
w = bk.ibs(b)[1]
check("ibs: the two lowest closes in their range, of the thirteen funds only", w[4] == w[7] == 0.5 and w.sum() == 1, w)

b, good = bars(600), ("XLE", "XLK", "XLV")
r = b.c[1:, 0] / b.c[:-1, 0] - 1
for k, n in enumerate(bk.SECTORS):
    noise = np.random.default_rng(k).normal(0, 0.0002 * (k + 1), len(r))
    b.c[1:, ALL.index(n)] = b.c[0, ALL.index(n)] * np.cumprod(1 + r + noise + 0.002 * (n in good))
a, r2 = bk.regress(b, 400)
check("the regression finds a planted intercept", {bk.SECTORS[i] for i in np.argsort(-a)[:3]} == set(good) and near(a.max(), 0.002, 3e-4), a)
check("R-squared falls as a sector follows SPY less", r2[0] > r2[4] > r2[8] > 0, r2)
w = bk.alpha(b)
check("alpha: the best three, equal shares", {ALL[j] for j in np.flatnonzero(w[450])} == set(good) and near(w[450].sum(), 1))
moved = np.flatnonzero(np.abs(np.diff(w, axis=0)).sum(axis=1)) + 1
check("alpha: changes at month ends only", set(moved) <= set(bk.month_ends(b.dates)), moved)
check("r2: the best intercept of the three that follow SPY least", [ALL[j] for j in np.flatnonzero(bk.r2(b)[450])] == ["XLV"])

b = bars(6, vix=np.array([30, 28, 26, 10, 14, np.nan]))
check("voltarget: waits for a tenth, never above 100%, unknown = out", near(bk.voltarget(b)[:, 0], [0.5, 0.5, 15 / 26, 1, 1, 0]), bk.voltarget(b)[:, 0])

b = bars(4)
b.h[:, 0], b.l[:, 0], b.c[:, 0] = 12, 9, [9, 10.5, 11, 8]                # pivots 10, 10.5, 10.67; resistances 11, 12, 12.33
check("pivot: held between the pivot and resistance", near(bk.pivot(b)[:, 0] * 13, [0, 1, 1, 0]), bk.pivot(b)[:, 0] * 13)
b = bars(30)
b.c[:, 0] = [10 + i % 2 for i in range(20)] + [10.5, 10, 10.5, 10.9, 11, 10.5, 9, 9.5, 12, 11]
w = bk.channel(b)[19:, 0] * 13
check("channel: bought at the bottom, sold at the top", near(w, [0, 0, 1, 1, 1, 0, 0, 1, 1, 0, 0]), w)

b = bars(10)
b.macro = {"fed": {b.dates[4]}}
w, (r, day) = bk.announce(b), bk.returns(b, True)
check("announce: bought the evening before, sold that day", list(np.flatnonzero(w[:, 0])) == [3] and day[3] == b.dates[4]
      and near(r[3, 0], b.c[4, 0] / b.c[3, 0] - 1))
r, day = bk.returns(b, False)
check("the others: next open to the open after, nothing past the end", near(r[3, 0], b.o[5, 0] / b.o[4, 0] - 1)
      and np.isnan(r[-2:]).all() and not np.isnan(r[:-2]).any())

check("roll: worked out from the two indexes", near(bk.roll(np.array([13.0]), np.array([15.5])), (((93 * 15.5 ** 2 - 30 * 169) / 63) ** 0.5 - 13) / 21))
b = bars(6, vix=np.full(6, 17.0), vix3m=np.array([18.0, 20, 18, 17, 18, 20]))        # roll 0.07, 0.20, 0.07, 0, 0.07, 0.20
check("vixcarry: in above 0.10, out below 0.05", list(bk.vixcarry(b)[:, -1]) == [0, 1, 1, 0, 0, 1], bk.vixcarry(b)[:, -1])

# --- the yardstick ---
b = bars(700)
r, _ = bk.returns(b, False)
side, w = np.full_like(b.c, 0.0005), np.zeros_like(b.c)
w[:, 0] = 1
m = bk.score(w, r, side)
check("always invested is not ahead of itself", near(m["ahead"], 0) and near(m["net"], m["random"], 1e-3), m)
w[:, 0] = np.nan_to_num(r[:, 0]) > 0
m = bk.score(w, r, side)
check("knowing tomorrow is", m["ahead"] > 0.5 and m["p"] < 1e-6 and 0.4 < m["invested"] < 0.6, m)
check("amounts traded are counted by hand", near(m["trades"], np.abs(np.diff(w[:-2, 0], prepend=0)).sum() * 252 / 698, 1e-6), m)
late = side.copy()
late[0] = np.nan
w[0] = 0
check("a day without a trade needs no known cost", near(bk.score(w, r, late)["net"], bk.score(w, r, side)["net"]))
rng, p = np.random.default_rng(3), []
for _ in range(400):
    r = rng.normal(0.0004, 0.01, (600, 1))
    p.append(bk.score(np.repeat(rng.random((60, 1)) < 0.5, 10, axis=0).astype(float), r, np.zeros_like(r))["p"])
check("luck gets under 5% about 5% of the time", 0.02 < np.mean(np.array(p) <= 0.05) < 0.08, np.mean(np.array(p) <= 0.05))
ok, A, D = {"net": 0.1, "ahead": 0.1, "p": 0.001}, *bk.WINDOWS
v = bk.judge({"a": {A: ok, D: ok}, "b": {A: {**ok, "net": -0.1}, D: ok}, "c": {A: ok, D: {**ok, "p": 0.04}}})
check("a verdict needs both windows and a corrected p", v["a"]["pass"] and not v["b"]["pass"] and near(v["c"]["p_holm"], 0.04), v)

# --- on paper ---
class Flat:
    def round_trip(self, usd, dv):
        return np.full_like(dv, 0.001)


b = bars(300)
at = lambda k: setattr(b, "dates", [f"2025-{n:05d}" for n in range(300 - k)] + [f"2027-{n:05d}" for n in range(k)])      # noqa: E731
at(60)
check("on paper: silent before 60 sessions", "59 sessions, shown" in bk.follow(b, Flat()), bk.follow(b, Flat()))
at(101)
said = bk.follow(b, Flat())
b.o[:190], b.c[:190], b.h[:190], b.l[:190] = b.o[:190] * 3, b.c[:190] * 3, b.h[:190] * 3, b.l[:190] * 3
check("on paper: nothing before the first day counts", "100 sessions" in said and bk.follow(b, Flat()) == said, said)

# --- the dates ---
page = "".join(f"<h5 class='x'>{t} - 2003</h5>" for t in (
    "January 28-29 Meeting", "March 25 Conference Call", "April 30-May 1 Meeting", "June 9 (unscheduled) Meeting", "September 15 Meeting",
    "September 16 Meeting", "October 31/November 1 Meeting", "March 17-18 (cancelled) Meeting"))
got = bk.fed_days(page, 2003)
check("the Fed's page: scheduled meetings only, last day", got == ["2003-01-29", "2003-05-01", "2003-09-16", "2003-11-01"], got)
check("one release a month, the first", bk.first_of_month(["2020-02-07", "2020-01-10", "2020-01-15"]) == ["2020-01-10", "2020-02-07"])

print("FAILED" if failed else "ok", failed or "")
sys.exit(1 if failed else 0)
