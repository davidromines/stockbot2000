"""
fund_navs.py and the three fund-discount rules: closes are put back to what they were before later splits, a value counts from the
next session on, impossible pairs and thin funds are unknown, the pull resumes and stops when throttled, the rules buy wide discounts
and never answer differently once later days are added. In-memory database, made-up prices, nothing downloaded.
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import datetime as dt
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import numpy as np
import pandas as pd

import etf_rules as er
import fund_navs as fn
import trading_calendar as tc

FAILS = []


def check(name, ok, detail=""):
    print(f"  {'ok  ' if ok else 'FAIL'}  {name}" + ("" if ok else f"  [{str(detail)[:300]}]"))
    if not ok:
        FAILS.append(name)


print("PRICE AND ASSETS OF THE SAME DAY")
D = pd.to_datetime(["2020-01-02", "2020-01-03", "2020-01-06", "2020-01-07"])
fund = pd.DataFrame({"Close": [40.0, 40.4, 10.2, 5.2], "Volume": [100.0, 100, 400, 800], "Stock Splits": [0, 0, 0, 2.0]}, index=D)
nav = pd.DataFrame({"Close": [88.0, 90.0, 22.0]}, index=D[:3])
got = fn.pairs("ABC", fund, nav)
check("a close from before a 2-for-1 split is doubled; a day without a value is left out",
      [(r[1], r[2], r[3]) for r in got] == [("2020-01-02", 80.0, 88.0), ("2020-01-03", 80.8, 90.0), ("2020-01-06", 20.4, 22.0)], got)
check("dollars traded do not depend on splits", got[0][4] == 4000.0)
s = fn.as_traded(pd.Series([40.0, 41.0, 10.0]), pd.Series([0, 0.25, 0.0]))
check("a reverse split: only the days before it change", s.tolist() == [10.0, 41.0, 10.0], s.tolist())

print("THE PULL")
C = sqlite3.connect(":memory:")
C.execute("CREATE TABLE symbols (ticker TEXT, name TEXT, security_type TEXT)")
C.executemany("INSERT INTO symbols VALUES (?,?,?)", [("AAF", "Big Income Fund", "closed_end_fund"), ("GAB", "Gabelli Equity Trust", "common_stock"),
                                                     ("NOP", "Plain Company", "common_stock"), ("SPY", "SPDR Trust", "etf")])
check("funds, and common stocks named like one", fn.candidates(C) == ["AAF", "GAB"], fn.candidates(C))
asked = []


def download(names, **kw):
    asked.append(names)
    cols = {("AAF", "Close"): [9.0, 9.1], ("AAF", "Volume"): [1e6, 1e6], ("XAAFX", "Close"): [10.0, 10.0], ("GAB", "Close"): [5.0, 5.0],
            ("GAB", "Volume"): [1e6, 1e6]}
    return pd.DataFrame(cols, index=D[:2])


check("one fund with values, one without", fn.pull(C, fn.candidates(C), "2020-01-01", download) == 0 and
      C.execute("SELECT ticker, found FROM fund_navs_pulled ORDER BY 1").fetchall() == [("AAF", 2), ("GAB", 0)])
check("asked for the fund and its value under X...X", asked == [["AAF", "XAAFX", "GAB", "XGABX"]], asked)
fn.pull(C, ["AAF"], "2020-01-01", download, mark=False)
check("a second pull adds nothing twice", C.execute("SELECT COUNT(*) FROM fund_navs").fetchone()[0] == 2)
check("an empty answer stops the pull and marks nothing",
      fn.pull(C, ["ZZZ"], "2020-01-01", lambda n, **k: pd.DataFrame()) == 2 and C.execute("SELECT COUNT(*) FROM fund_navs_pulled").fetchone()[0] == 2)

print("WHAT A RULE SEES")
DAYS = [str(d)[:10] for d in tc.sessions(dt.date(2015, 1, 2), dt.date(2019, 12, 31))]
N = len(DAYS)
C = sqlite3.connect(":memory:")
C.execute("CREATE TABLE prices (ticker TEXT, date TEXT, open REAL, high REAL, low REAL, close REAL, volume REAL)")
C.execute("CREATE TABLE rates (series TEXT, date TEXT, value REAL)")
fn.init(C)
rng = np.random.default_rng(3)
gap = {"WIDE": np.full(N, -0.15), "NEAR": np.full(N, -0.02), "THIN": np.full(N, -0.30), "MOVE": -0.05 + 0.01 * np.sin(np.arange(N) / 9.0)}
for a in (400, 800):
    gap["MOVE"][a:a + 40] = -0.12
for t in [*gap, "SPY"]:
    nav = 20 * np.exp(np.cumsum(rng.normal(0.0004, 0.006, N)))
    c = nav * (1 + gap.get(t, 0) + rng.normal(0, 0.001, N))
    C.executemany("INSERT INTO prices VALUES (?,?,?,?,?,?,1e6)", zip([t] * N, DAYS, c.tolist(), (c * 1.005).tolist(), (c * .995).tolist(), c.tolist()))
    if t in gap:
        C.executemany("INSERT INTO fund_navs VALUES (?,?,?,?,?)", zip([t] * N, DAYS, c.tolist(), nav.tolist(), [1e5 if t == "THIN" else 5e6] * N))
C.execute("UPDATE fund_navs SET nav=nav*4 WHERE ticker='WIDE' AND date=?", (DAYS[300],))      # a slip of the decimal point
C.execute("UPDATE fund_navs SET nav=nav*1.6 WHERE ticker='NEAR' AND date=?", (DAYS[300],))
names = fn.tickers(C, DAYS[0], DAYS[-1])
x = fn.discounts(C, DAYS, names)
raw = {t: C.execute("SELECT close/nav-1 FROM fund_navs WHERE ticker=? ORDER BY date", (t,)).fetchall() for t in names}
check("a value is read one session late", abs(x["WIDE"].iloc[500] - raw["WIDE"][499][0]) < 1e-9)
check("a fund that hardly trades is unknown", x["THIN"].isna().all())
check("an impossible pair is passed over, the day before stands", abs(x["WIDE"].iloc[301] - raw["WIDE"][299][0]) < 1e-9 and
      abs(x["NEAR"].iloc[301] - raw["NEAR"][299][0]) < 1e-9, (x["WIDE"].iloc[301], x["NEAR"].iloc[301]))
C.execute("DELETE FROM fund_navs WHERE ticker='NEAR' AND date>?", (DAYS[900],))
C.commit()                                                            # pandas rolls back when a table is missing
x = fn.discounts(C, DAYS, names)["NEAR"]
check("without new values a discount is unknown after six sessions", x.iloc[901:907].notna().all() and x.iloc[907:].isna().all(), x.iloc[899:909].tolist())

print("THE RULES")
MINE = [n for n, r in er.RULES.items() if r["tickers"] is fn.tickers]
check("three rules", len(MINE) == 3, MINE)
want = {"widest_fund_discounts": {"WIDE", "MOVE"}, "unusual_fund_discount": {"WIDE", "NEAR", "MOVE"}, "fund_discount_in_uptrend": {"WIDE", "MOVE"}}
for n in MINE:
    w = er.wants(er.load_for(C, n, DAYS[0], DAYS[-1]), n)
    held = set(w.columns[(w > 0).any()])
    check(f"{n}: buys {', '.join(sorted(want[n]))}", held == want[n], held)
    cut = DAYS[430]
    early = er.wants(er.load_for(C, n, DAYS[0], cut), n)
    check("  no answer changes when later days are added", np.allclose(w.loc[:cut, early.columns], early) and bool((early > 0).any(axis=None)))
    live = {d: set(er.current(C, er.params(n), d)["holdings"]) for d in DAYS[815:1015:20]}
    check("  the live reading is the tested one", all(x == set(w.columns[w.loc[d] > 0]) for d, x in live.items()) and any(live.values()), live)
z = er.wants(er.load_for(C, "unusual_fund_discount", DAYS[0], DAYS[-1]), "unusual_fund_discount")["MOVE"]
on = np.flatnonzero(z.to_numpy() > 0)
check("bought the session after the discount opened, sold when it is back at its average", on[0] == 401 and 440 <= on[on < 700][-1] <= 460, (on[:2], on[on < 700][-1]))
C.execute("DELETE FROM fund_navs")
C.commit()
check("without data a rule is not tested", er.run.__doc__ and len(er.load_for(C, MINE[0], DAYS[0], DAYS[-1]).c.columns) == 1)

print("\n  ALL PASS" if not FAILS else f"\n  {len(FAILS)} FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
