"""published_basket_v1 (team review 2026-12-16, P3.2). Pinned: 12-1 momentum skips the latest month and needs both
reviews; the research screen never reaches the daily book or the paper conviction funds; the backtest reviews monthly
and reports the equal-weighted basket of every eligible name beside the screen, which a skilled screen beats."""
import runtime  # noqa: F401
import numpy as np
import pandas as pd

import conviction as cv

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok: FAILS.append(name)

dates = pd.date_range("2018-01-03", "2020-12-30", freq="W-WED")
rows = []
rng = np.random.default_rng(3)
for i in range(40):
    q = i / 39                                     # the factors know the future: a higher q grows faster
    px = 20.0
    for d in dates:
        px *= 1 + 0.004 * (q - 0.3) + rng.normal(0, 0.01)
        rows.append({"ticker": f"T{i:02d}", "date": d, "close": px, "fcf_to_price": q, "earnings_yield": q,
                     "piotroski_f": 9 * q, "market_cap": 1e9})
df = pd.DataFrame(rows)
m = cv.add_mom_12_1(df)
one = m[(m["ticker"] == "T10") & (m["date"] == dates[60])].iloc[0]
c1 = df[(df["ticker"] == "T10") & (df["date"] <= dates[60] - pd.Timedelta(days=30))]["close"].iloc[-1]
c12 = df[(df["ticker"] == "T10") & (df["date"] <= dates[60] - pd.Timedelta(days=365))]["close"].iloc[-1]
check("12-1 momentum: the close a month back over the close a year back", abs(one["mom_12_1"] - (c1 / c12 - 1)) < 1e-12)
check("no year of history: none", m[m["date"] < dates[0] + pd.Timedelta(days=360)]["mom_12_1"].isna().all())
check("a research screen, not a live one", "published_four" in cv.RESEARCH_SCREENS and "published_four" not in cv.SCREENS)
sc = cv.RESEARCH_SCREENS["published_four"]
three = pd.DataFrame({"ticker": ["BANK", "TWO", "ALL"], "fcf_to_price": [np.nan, np.nan, 0.1],
                      "earnings_yield": [0.1, np.nan, 0.1], "piotroski_f": [7, 7, 7], "mom_12_1": [0.2, 0.2, 0.2]})
ok3 = cv.scoreable(three, sc)
check("a stock with 3 of the 4 factors (a bank: no free cash flow) is scored; one with 2 is not",
      list(ok3["ticker"]) == ["BANK", "ALL"], list(ok3["ticker"]))
check("...on the factors it has (no NaN score)", sc["score"](ok3).notna().all())

cfg = {"risk": {"min_price": 0, "min_dollar_volume": 0}, "costs": {}}
class CM:
    def __init__(self, cfg): pass
    def round_trip(self, *a, **k): return 0.0
cv.costs_mod.CostModel = CM
r = cv.backtest(None, cfg, "published_four", "2019-01-01", "2020-12-31", df=m, **cv.PUB_ARGS)
check("monthly reviews (24 months)", 23 <= r["reviews"] <= 25, r["reviews"])
check("the screen that knows the future beats every eligible name equal-weighted", r["cagr"] > r["universe_cagr"],
      (r["cagr"], r["universe_cagr"]))

# a held name the screen drops on a review (one factor missing) is still worth its price, never $0
m2 = m.copy()
ds = pd.Series(sorted(m2[m2["date"] >= "2019-01-01"]["date"].unique()))
gap = ds.groupby(ds.dt.to_period("M")).min().iloc[12]          # a monthly review date, mid-run
m2.loc[(m2["date"] == gap) & (m2["ticker"] >= "T30"), "fcf_to_price"] = np.nan
r2 = cv.backtest(None, cfg, "published_four", "2019-01-01", "2020-12-31", df=m2, **cv.PUB_ARGS)
check("a held name missing a factor is marked from the market (no fake crash)", r2["max_dd"] < 0.2, r2["max_dd"])

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
