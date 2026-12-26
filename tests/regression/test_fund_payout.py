"""What funds pay out against their price, and the nine rules that read it."""
import runtime  # noqa: F401
import sqlite3

import numpy as np

import dividend_cols as dc
import etf_rules as er
import trading_calendar as tc

FAILS = []


def check(name, ok, detail=""):
    print(f"  {'ok  ' if ok else 'FAIL'}  {name}" + (f"  {detail}" if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


C = sqlite3.connect(":memory:")
C.row_factory = sqlite3.Row
C.execute("CREATE TABLE prices (ticker TEXT, date TEXT, open REAL, high REAL, low REAL, close REAL)")
C.execute("CREATE TABLE rates (series TEXT, date TEXT, value REAL)")
dc.init(C)
DAYS = [str(d) for d in tc.sessions("2012-01-02", "2021-12-31")]
N, EX = len(DAYS), [i for i in range(40, len(DAYS), 63)]


def fund(t, price, pays):
    """`price`: closes as traded; `pays`: ex session -> cash. Stored as Yahoo would: the past marked down for every later payment."""
    down, rows = np.ones(N), []
    for i, cash in pays.items():
        y = cash / price[i - 1]
        down[:i] *= 1 - y
        rows.append((t, DAYS[i], cash, y))
    a = price * down
    C.executemany("INSERT OR REPLACE INTO prices VALUES (?,?,?,?,?,?)", [(t, d, x, x * 1.001, x * 0.999, x) for d, x in zip(DAYS, a)])
    dc.store(C, rows, replace=True)


flat = np.full(N, 100.0)
half = np.where(np.arange(N) < 1600, 100.0, 50.0)
rng = np.random.default_rng(1)
fund("SPY", flat * np.exp(np.cumsum(rng.normal(0, 0.002, N))), {i: 0.5 for i in EX})

print("PAYOUT")
fund("STEADY", flat, {i: 1.0 for i in EX})
fund("HALVED", half, {i: 1.0 for i in EX})
fund("STOPS", flat, {i: 1.0 for i in EX if i < 1000})
fund("NEVER", flat, {})
y = dc.payout(C, DAYS, ["STEADY", "HALVED", "STOPS", "NEVER"])
check("four payments of 1 on a price of 100 are 4%", np.allclose(y["STEADY"].iloc[300:], 0.04), y["STEADY"].iloc[300:].describe().to_dict())
check("the first year on file reads as unknown", y["STEADY"].iloc[:250].isna().all())
check("a price cut in half doubles it that day", abs(y["HALVED"].iloc[1599] - 0.04) < 1e-9 and abs(y["HALVED"].iloc[1600] - 0.08) < 1e-9, y["HALVED"].iloc[1598:1602].tolist())
check("a year without payments, or none ever: unknown", y["STOPS"].iloc[1300:].isna().all() and y["NEVER"].isna().all())
cut = 1500
check("later payments and prices change nothing", np.allclose(dc.payout(C, DAYS[:cut], ["HALVED"])["HALVED"], y["HALVED"].iloc[:cut], equal_nan=True))
check("counted on the ex-day, not before", abs(y["STEADY"].iloc[EX[5]] - 0.04) < 1e-9)

fund("MOVES", flat, {DAYS.index(x): 2.0 for x in ("2013-06-28", "2013-12-20", "2014-06-20", "2014-12-29", "2015-06-26", "2015-12-18", "2016-07-05",
                                                 "2016-12-21")})
fund("SKIPS", flat, {i: 0.5 for i in range(20, 1500, 21) if not 600 <= i < 670})
y = dc.payout(C, DAYS, ["MOVES", "SKIPS"])
check("an ex-day that moves by two weeks is never counted twice, nor missed", np.allclose(y["MOVES"].loc["2014-01-02":"2017-06-01"], 0.04), y["MOVES"].loc["2014-01-02":"2017-06-01"].value_counts().to_dict())
check("months without a payment lower the year", y["SKIPS"].iloc[660] < y["SKIPS"].iloc[590] - 0.009, y["SKIPS"].iloc[[590, 660]].tolist())

print("THE RULES")
MINE = [n for n, r in er.RULES.items() if r["group"] == "income"]
check("nine rules, and their funds are listed for the pull", len(MINE) == 9 and {"EWA", "VNQ", "XLU", "HYG"} <= set(er.payers()), MINE)
C.executemany("INSERT INTO rates VALUES ('DGS3MO',?,2.0)", [(d,) for d in DAYS])
walk = {t: 100 * np.exp(np.cumsum(np.random.default_rng(i + 7).normal(0.0002, 0.006, N))) for i, t in enumerate(er.payers()) if t != "SPY"}
for i, (t, x) in enumerate(walk.items()):
    fund(t, x, {j: (0.2 + 0.05 * i) for j in EX})
C.commit()
for n in MINE:
    w = er.wants(er.load_for(C, n, DAYS[0], DAYS[-1]), n)
    k = er.RULES[n]["k"]
    most = int((w > 0).sum(axis=1).max())
    check(f"{n}: buys, and never more than {k}", 0 < most <= k, most)
    d = DAYS[2200]
    early = er.wants(er.load_for(C, n, DAYS[0], d), n)
    check("  no answer changes when later days are added", np.allclose(w.loc[:d, early.columns], early))
    live = {d: set(er.current(C, er.params(n), d)["holdings"]) for d in DAYS[2100::60]}
    check("  the live reading is the tested one", all(x == set(w.columns[w.loc[d] > 0]) for d, x in live.items()) and any(live.values()), live)

w = er.wants(er.load_for(C, "country_high_yield", DAYS[0], DAYS[-1]), "country_high_yield")
y = dc.payout(C, DAYS, er.COUNTRIES)
check("the four highest yields at the quarter's end", set(w.columns[w.iloc[-1] > 0]) == set(y.iloc[-1].nlargest(4).index), w.columns[w.iloc[-1] > 0].tolist())
q = DAYS.index("2021-11-30")
check("held until the next one", set(w.columns[w.iloc[q] > 0]) == set(y.loc["2021-09-30"].nlargest(4).index) and w.iloc[q].equals(w.loc["2021-10-29"]))
C.execute("UPDATE rates SET value=99")
C.commit()
w = er.wants(er.load_for(C, "highest_yield_assets", DAYS[0], DAYS[-1]), "highest_yield_assets")
check("nothing pays more than the T-bill: nothing is held", not (w > 0).any(axis=None))
C.execute("DELETE FROM dividends")
C.commit()
for n in ("country_high_yield", "sector_yield_against_its_past"):
    w = er.wants(er.load_for(C, n, DAYS[0], DAYS[-1]), n)
    check(f"{n}: without payments on file it wants nothing", not (w > 0).any(axis=None))

print("\n  ALL PASS" if not FAILS else f"\n  {len(FAILS)} FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
