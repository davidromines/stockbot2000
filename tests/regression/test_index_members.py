"""
index_members.py and the ten index and Dow rules: the lists are read with cells that span rows and with named references, a damaged
page is not believed, a company is matched by ticker and name or by the name it filed under, prices are as traded, yields too, the
rules buy the right names on the right days and never answer differently once later days are added. In-memory database, made-up
pages and prices, nothing downloaded.
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import datetime as dt
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import numpy as np

import etf_rules as er
import index_members as im
import trading_calendar as tc

FAILS = []


def check(name, ok, detail=""):
    print(f"  {'ok  ' if ok else 'FAIL'}  {name}" + ("" if ok else f"  [{str(detail)[:300]}]"))
    if not ok:
        FAILS.append(name)


print("READING A PAGE")
PAGE = """Text before.<ref name="late">{{cite web|title=Late|date=June 1, 2018|url=x}}</ref>
{| class="wikitable" id="changes"
! rowspan="2" | Date || colspan="2" | Added || colspan="2" | Removed || rowspan="2" | Reason
|-
! Ticker || Security || Ticker || Security
|-
| rowspan="2" | June 18, 2018
| NEW
| [[New Company (US)|New Co.]]
| OLD
| Old Industries
| Market cap change.<ref>{{cite web|title=A|b=c|date=2018-06-08|url=y}}</ref>
|-
| {{abbr|TWO|x}}TWO/TWOA
| Two Corp
|
|
| Two was spun off.<ref name="late"/>
|-
| March 1, 2017 || BRK.B || Berkshire || GONE || Gone Inc || Acquired by Big Corp.<ref>{{cite web|date=March 9, 2017}}</ref>
|-
| not a day || X || X || Y || Y || nothing
|}
{| id="other"
| June 18, 2018 || NO || No || NO || No || no
|}"""
got = im.changes(PAGE)
check("both rows of the spanning day, the plain row, and nothing else", [r[:3] for r in got] ==
      [("2018-06-18", "in", "NEW"), ("2018-06-18", "out", "OLD"), ("2018-06-18", "in", "TWO"), ("2017-03-01", "in", "BRK-B"), ("2017-03-01", "out", "GONE")], got)
check("links give their text", got[0][3] == "New Co." and got[1][3] == "Old Industries", got)
check("the announcement comes from the reference", got[0][5] == "2018-06-08", got[0])
check("a named reference used later counts, a day outside the window does not", got[2][5] == ("2018-06-01" if im.AHEAD >= 17 else None), got[2])
check("a release dated after the change is not its announcement", got[3][5] is None, got[3])
check("a page without the table has no changes", im.changes("nothing here") == [])

print("WHICH STOCK THAT IS")
DAYS = [str(d)[:10] for d in tc.sessions(dt.date(2014, 1, 2), dt.date(2019, 12, 31))]
N = len(DAYS)
C = sqlite3.connect(":memory:")
C.execute("CREATE TABLE symbols (ticker TEXT, name TEXT, security_type TEXT, data_quality TEXT)")
C.execute("CREATE TABLE sec_filings (adsh TEXT, cik INT, ticker TEXT, name TEXT, filed TEXT)")
C.execute("CREATE TABLE prices (ticker TEXT, date TEXT, open REAL, high REAL, low REAL, close REAL, volume REAL)")
C.execute("CREATE TABLE splits (ticker TEXT, date TEXT, ratio REAL, recorded_at TEXT)")
C.execute("CREATE TABLE dividends (ticker TEXT, date TEXT, amount REAL, yield REAL, recorded_at TEXT)")
C.execute("CREATE TABLE rates (series TEXT, date TEXT, value REAL)")
STOCKS = {"OLD": "Old Industries Inc", "NEW": "New Company Inc", "TWO": "Something Else Ltd", "LATER": "Renamed Holdings", "FIVE": "Five Corp", "PENNY": "Penny Corp",
          "DOWN": "Down Corp", "UP": "Up Corp", "BUYME": "Buyme Corp"}
C.executemany("INSERT INTO symbols VALUES (?,?,'common_stock',NULL)", STOCKS.items())
C.executemany("INSERT INTO sec_filings VALUES (?,?,?,?,?)", [("a", 1, "LATER", "GONE INC", "20160501"), ("b", 1, "LATER", "GONE INC", "20170301"),
                                                             ("c", 1, "LATER", "RENAMED HOLDINGS", "20190301")])


def bars(t, close, first=0):
    C.executemany("INSERT INTO prices VALUES (?,?,?,?,?,?,1e6)", [(t, d, c, c * 1.01, c * 0.99, c) for d, c in zip(DAYS[first:], close[first:])])


rng = np.random.default_rng(5)
for t in [*STOCKS, "SPY"]:
    bars(t, np.full(N, 3.0) if t == "PENNY" else 50 * np.exp(np.cumsum(rng.normal(0, 0.01, N))))
C.commit()
o = im.Ours(C)
check("the same ticker and a word of the name", o.find("OLD", "Old Industries", "2018-06-18") == "OLD")
check("the same ticker of another company is not it", o.find("TWO", "Two Corp", "2018-06-18") is None)
check("another ticker today, the name it filed under then", o.find("GONE", "Gone Inc", "2017-03-01") == "LATER")
check("that name years before or after is not proof", o.find("GONE", "Gone Inc", "2019-06-03") is None)
check("a stock without prices at the time is not ours", o.find("OLD", "Old Industries", "2013-06-03") is None)

print("KEEPING THE LIST")
im.init(C)
check("stored", im.store(C, "ndx", got, o) and C.execute("SELECT COUNT(*), SUM(held IS NOT NULL) FROM index_changes").fetchone() == (5, 3),
      C.execute("SELECT * FROM index_changes").fetchall())
im.store(C, "ndx", got, o)
check("a second reading adds nothing twice", C.execute("SELECT COUNT(*) FROM index_changes").fetchone()[0] == 5)
check("a page that lost entries is not believed", not im.store(C, "ndx", got[:2], o) and C.execute("SELECT COUNT(*) FROM index_changes").fetchone()[0] == 5)
C.execute("DELETE FROM index_changes")

print("WHERE A COMPANY WENT")
D = "2018-06-18"
rows = [("sp500", D, "out", "OLD", "Old", "Market cap change.", "2018-06-08", "OLD"), ("sp500", D, "out", "DOWN", "Down", "Market cap change.", "2018-06-08", "DOWN"),
        ("sp400", D, "in", "DOWN", "Down", "Market cap change.", "2018-06-08", "DOWN"), ("sp400", D, "out", "UP", "Up", "Market cap change.", "2018-06-08", "UP"),
        ("sp500", D, "in", "UP", "Up", "Market cap change.", "2018-06-08", "UP"), ("sp500", "2018-07-02", "out", "BUYME", "Buyme", "Acquired by Big Corp", None, "BUYME"),
        ("sp500", D, "out", "PENNY", "Penny", "Market cap change.", "2018-06-08", "PENNY"), ("sp500", "2018-08-01", "out", "NOPE", "Nope", "Market cap change.", None, None),
        ("ndx", "2018-09-04", "out", "FIVE", "Five", "Annual change", "2018-08-24", "FIVE"), ("sp600", "2018-09-04", "in", "NEW", "New", "", "2018-08-24", "NEW"),
        ("sp500", "2018-10-01", "in", "LATER", "Gone Inc", None, None, "LATER")]
C.executemany("INSERT INTO index_changes VALUES (?,?,?,?,?,?,?,?)", rows)
C.commit()
q = im.moves(C, "2018-01-01", "2018-12-31")
to = {(r.index_name, r.ticker): r.to for r in q.itertuples() if r.side == "out"}
check("down an index, up an index, out of all, bought", to == {("sp500", "OLD"): "out", ("sp500", "DOWN"): "down", ("sp400", "UP"): "up",
                                                               ("sp500", "BUYME"): "gone", ("sp500", "PENNY"): "out", ("ndx", "FIVE"): "out"}, to)
C.execute("INSERT INTO splits VALUES ('OLD','2019-03-01',2.0,'')")
C.commit()
q = im.changed(C, DAYS, list(STOCKS))
at = lambda t, d: C.execute("SELECT close FROM prices WHERE ticker=? AND date<? ORDER BY date DESC LIMIT 1", (t, d)).fetchone()[0]
p = {(r.ticker, r.side): r.price for r in q.itertuples()}
check("the price is that of the day before, before a later split", abs(p["OLD", "out"] - 2 * at("OLD", D)) < 1e-9, p)
check("for a company that joins, that of the day it was announced", abs(p["UP", "in"] - at("UP", "2018-06-09")) < 1e-9, p)

print("WHAT THE RULES BUY")
START = "2016-01-01"
END = DAYS[-1]


def held(name, end=END):
    P = er.load_for(C, name, START, end)
    return P, er.wants(P, name)


def span(w, t):
    on = w.index[w[t] > 0] if t in w else []
    return (str(on[0])[:10], str(on[-1])[:10], len(on)) if len(on) else None


before, after = DAYS[DAYS.index(D) - 1], DAYS[DAYS.index(D) + 251 - 0 - 1]
_, w = held("sp500_deletions_year")
check("from the close before the day it takes effect, for 252 sessions", span(w, "OLD") == (before, after, 252), (span(w, "OLD"), before, after))
check("one that moved down counts, one bought, one moved up or one under $5 does not",
      span(w, "DOWN") is not None and span(w, "BUYME") is None and span(w, "UP") is None and span(w, "PENNY") is None)
_, w = held("sent_down_an_index")
check("sent down: only that one, for 60 sessions", [t for t in w if (w[t] > 0).any()] == ["DOWN"] and span(w, "DOWN")[2] == 60, w.columns[(w > 0).any()].tolist())
_, w = held("nasdaq100_deletions_year")
check("the Nasdaq-100 has its own list", w.columns[(w > 0).any()].tolist() == ["FIVE"])
_, w = held("sp500_additions_before")
last = DAYS[DAYS.index(D) - 2]
check("an addition whose announcement day is unknown is not bought", span(w, "LATER") is None and "LATER" in w)
check("an addition: from the close of the announcement to the last session before it joins", span(w, "UP") == ("2018-06-08", last, DAYS.index(last) - DAYS.index("2018-06-08") + 1),
      (span(w, "UP"), last))
_, w = held("small_index_additions_before")
check("the small lists have theirs", w.columns[(w > 0).any()].tolist() == ["DOWN", "NEW"], w.columns[(w > 0).any()].tolist())

print("THE DOW")
m = im.dow()
check("thirty members after every change", all(len(s) == 30 for _, s in m) and [d for d, _ in m] == sorted(d for d, _ in m), [(d, len(s)) for d, s in m if len(s) != 30])
names = im.dow_tickers(C, START, END)
check("everyone who was in it between the dates, none without prices", {"GE", "AAPL", "DOW"} <= set(names) and not any("." in t for t in names), names)
SH = {}
for j, t in enumerate(names):
    close = (30 + 5 * j) * np.exp(np.cumsum(rng.normal(0, 0.008, N)))
    paid = [i for i in range(40, N, 63)]
    adj, raw = close.copy(), close.copy()
    y = 0.002 + 0.0004 * j
    for i in reversed(paid):                                         # marked down for each payment, as `prices` are
        adj[:i] *= 1 - y
        C.execute("INSERT INTO dividends VALUES (?,?,?,?,'2026-01-01')", (t, DAYS[i], raw[i - 1] * y, y))
    bars(t, adj)
    SH[t] = (raw, y)
C.commit()
P, w = held("dogs_of_the_dow")
f = P.more
d = "2017-12-29"
i = DAYS.index(d)
inside = [t for t in names if f["in"].loc[d, t]]
check("GE is in it at the end of 2017 and out at the end of 2018", f["in"].loc[d, "GE"] and not f["in"].loc["2018-12-31", "GE"])
check("the price is the one traded, not the one marked down", all(abs(f["price"].loc[d, t] / SH[t][0][i] - 1) < 1e-6 for t in inside),
      [(t, f["price"].loc[d, t], SH[t][0][i]) for t in inside][:4])
lastpaid = max(k for k in range(40, N, 63) if k <= i)
want = {t: SH[t][0][lastpaid - 1] * SH[t][1] * 4 / SH[t][0][i] for t in inside}
check("the yield is four times the last payment against it", all(abs(f["yield"].loc[d, t] / want[t] - 1) < 1e-6 for t in inside),
      [(t, f["yield"].loc[d, t], want[t]) for t in inside][:4])
dogs = sorted(want, key=want.get)[-10:]
check("the dogs are the ten highest yields", set(w.columns[w.loc[d] > 0]) == set(dogs), (w.columns[w.loc[d] > 0].tolist(), dogs))
check("held until the last close of the next year", set(w.columns[w.loc["2018-12-28"] > 0]) == set(dogs))
_, five = held("small_dogs_of_the_dow")
cheap = sorted(dogs, key=lambda t: SH[t][0][i])
check("the small dogs are the five with the lowest price", set(five.columns[five.loc[d] > 0]) == set(cheap[:5]))
_, four = held("foolish_four")
check("the foolish four leave out the lowest of them", set(four.columns[four.loc[d] > 0]) == set(cheap[1:5]))
_, lose = held("dow_losers_of_the_year")
C2 = P.c.loc[d] / P.c.iloc[P.dates.index(d) - 252] - 1
check("the losers fell most over the year", set(lose.columns[lose.loc[d] > 0]) == set(C2[inside].nsmallest(10).index))

print("LATER DAYS CHANGE NOTHING")
RULES = [n for n in er.RULES if er.RULES[n]["group"] in ("index", "dow")]
check("ten rules", len(RULES) == 10, RULES)
for name in RULES:
    _, whole = held(name)
    bad = []
    for cut in ("2018-06-08", "2018-06-15", "2018-07-20", "2018-12-31"):
        _, part = held(name, cut)
        a, b = whole.loc[:cut], part.reindex(columns=whole.columns, fill_value=0.0)
        if not np.array_equal(a.to_numpy(), b.to_numpy()):
            bad.append(cut)
    check(f"{name}", not bad, bad)
    k = er.RULES[name]["k"]
    now = er.current(C, {"rule": name}, "2018-06-15")["holdings"]
    top = whole.loc["2018-06-15"]
    check("  read live it is the tested answer", now == top[top > 0].sort_values(ascending=False, kind="stable").index[:k].tolist(), now)

print("\n  ALL PASS" if not FAILS else f"\n  {len(FAILS)} FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
