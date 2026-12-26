"""8-K items and other filings as events: the first close that could know them, the right company, the same for dead companies."""
import runtime  # noqa: F401
import datetime as dt
import json
import sqlite3
import sys
import tempfile
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import numpy as np
import pandas as pd

import event_cols as ev
import filing_events as fe

FAILS = []


def check(name, ok, detail=""):
    print(f"  {'PASS' if ok else 'FAIL'}  {name}{'' if ok else '  ' + str(detail)}")
    if not ok:
        FAILS.append(name)


print("when a filing is known")
check("before 4 PM New York: that day", fe.known("2026-06-10T19:59:00.000Z", "2026-06-10") == "2026-06-10")
check("after 4 PM: the day after", fe.known("2026-06-10T20:00:00.000Z", "2026-06-10") == "2026-06-11")
check("winter time counts", fe.known("2026-01-12T20:30:00.000Z", "2026-01-12") == "2026-01-12" and fe.known("2026-01-12T21:30:00.000Z", "2026-01-12") == "2026-01-13")
check("after 5:30 PM it is dated the next business day and known then", fe.known("2026-06-12T22:10:00.000Z", "2026-06-15") == "2026-06-15")
check("no time kept: the day after the filing date", fe.known("1996-05-03T00:00:00.000Z", "1996-05-03") == "1996-05-04" and fe.known("", "1996-05-03") == "1996-05-04"
      and fe.known("1996-05-03T04:00:00.000Z", "1996-05-03") == "1996-05-04" and fe.known("1996-12-03T05:00:00.000Z", "1996-12-03") == "1996-12-04")

print("what a filing is")
check("items, without the exhibits", fe.kinds("8-K", "2.02,9.01", "2020-01-01") == {"8-K", "2.02"})
check("old item numbers are translated", fe.kinds("8-K", "7,12", "2004-01-15") == {"8-K", "2.02"} and fe.kinds("8-K", "4", "1999-01-15") == {"8-K", "4.01"})
check("an old number after the change is not guessed", fe.kinds("8-K", "5", "2005-01-15") == {"8-K"})
check("other forms by name; amendments and the rest are nothing", fe.kinds("NT 10-Q", "", "2020-01-01") == {"late"} and not fe.kinds("8-K/A", "2.02", "2020-01-01") and not fe.kinds("4", "", "2020-01-01"))


def listing(rows):
    return {"form": [r[0] for r in rows], "items": [r[1] for r in rows], "filingDate": [r[2] for r in rows], "acceptanceDateTime": [f"{r[2]}T{r[3]}:00.000Z" for r in rows]}


# ACME reports results after the close every quarter; BETA has nothing special; OLD is a dead company
quarters = ["2018-01-30", "2018-05-01", "2018-07-31", "2018-10-30", "2019-01-29", "2019-04-30"]
acme = listing([("8-K", "2.02,9.01", d, "21:05") for d in quarters] + [("8-K", "5.02", "2018-09-05", "14:00"), ("NT 10-Q", "", "2018-11-09", "15:00")])
earlier = listing([("8-K", "12", "2004-02-03", "21:05")])
beta = listing([("10-Q", "", "2018-05-05", "15:00")])
C = sqlite3.connect(":memory:")
C.row_factory = sqlite3.Row
C.executescript("""CREATE TABLE prices (ticker TEXT, date TEXT, close REAL);
CREATE TABLE splits (ticker TEXT, date TEXT, ratio REAL);
CREATE TABLE sec_filings (ticker TEXT, cik INTEGER, first_tradeable TEXT);""")
C.executemany("INSERT INTO sec_filings VALUES (?,?,?)", [("ACME", 101, "2017-02-01"), ("ACME", 101, "2019-05-01"), ("BETA", 102, "2018-05-07"), ("GAMMA", 104, "2018-05-07"), (None, 103, "2018-01-01")])
C.commit()

print("the bulk file")
with tempfile.TemporaryDirectory() as tmp:
    path = str(Path(tmp) / "s.zip")
    with zipfile.ZipFile(path, "w") as z:
        for name, j in (("CIK0000000101.json", {"filings": {"recent": acme, "files": [{"name": "CIK0000000101-submissions-001.json"}]}}), ("CIK0000000101-submissions-001.json", earlier),
                        ("CIK0000000102.json", {"filings": {"recent": beta, "files": []}}), ("CIK0000000103.json", {"filings": {"recent": acme, "files": []}}),
                        ("CIK0000000999.json", {"filings": {"recent": acme, "files": []}})):
            z.writestr(zipfile.ZipInfo(name, date_time=(2019, 6, 2, 3, 0, 0)), json.dumps(j))
    n = fe.load(C, path, only={101, 102, 103, 104})
    again = fe.load(C, path, only={101, 102, 103, 104})
check("both parts of a long list are read, nothing twice", C.execute("SELECT COUNT(*) FROM filing_events WHERE cik=101 AND kind='2.02'").fetchone()[0] == 7 and n > 0 and again == 0, (n, again))
check("a company outside the wanted set is left out; one without a list is not read", {r[0] for r in C.execute("SELECT cik FROM filing_events_read")} == {101, 102, 103})
check("complete to the day before the file was made", C.execute("SELECT MIN(upto) FROM filing_events_read").fetchone()[0] == "2019-06-01")

print("the nightly step")
index = "8-K         ACME INC       101     20190604    edgar/data/101/x.txt\n8-K         OTHER          555     20190604    edgar/data/555/x.txt\n8-K/A       BETA           102     20190604    edgar/data/102/x.txt\n"
asked = []


def one(url):
    asked.append(url)
    return {"filings": {"recent": listing([("8-K", "2.05", "2019-06-04", "13:00")]) if "101" in url else beta, "files": []}}


import survivorship_backtest as sb                                         # noqa: E402
sb.dead_ciks = lambda path="": {}
got = fe.daily(C, 7, get=lambda u: index if "20190604" in u else "", get_json=one, today=dt.date(2019, 6, 5))
check("only our companies that filed, and those never read", got == 2 and sorted(u[-15:-5] for u in asked) == ["0000000101", "0000000104"], (got, asked))
asked.clear()
fe.daily(C, 7, get=lambda u: index if "20190604" in u else "", get_json=one, today=dt.date(2019, 6, 5))
check("not asked again", not asked, asked)

print("columns")
S = pd.bdate_range("2017-12-01", "2019-05-31")
rng = np.random.default_rng(1)
spy = 100 * np.cumprod(1 + rng.normal(0, 0.005, len(S)))
px = pd.Series(spy, S).copy()
own = pd.Series(1.0, S)
for d, m in zip(("2018-01-31", "2018-05-02", "2018-08-01", "2018-10-31", "2019-01-30", "2019-05-01"), (0.10, 0.02, -0.04, 0.08, -0.06, 0.05)):
    ratio = (px[d] / px[S[S.get_loc(pd.Timestamp(d)) - 1]] + m) / (px[d] / px[S[S.get_loc(pd.Timestamp(d)) - 1]])
    own[d:] *= ratio
C.executemany("INSERT INTO prices VALUES (?,?,?)", [("SPY", d.date().isoformat(), float(x)) for d, x in px.items()]
              + [(t, d.date().isoformat(), float(x)) for t in ("ACME", "BETA", "GAMMA2") for d, x in (px * own).items()])
C.commit()
days = ["2018-07-31", "2018-08-01", "2018-09-05", "2018-11-09", "2019-01-29", "2019-01-30", "2019-05-31"]
f = pd.DataFrame({"ticker": ["ACME"] * len(days) + ["BETA", "NOBODY"], "date": [*days, "2018-08-01", "2018-08-01"]})
C.execute("DELETE FROM filing_events_read WHERE cik=104")
g = ev.attach(C, f, [c for c in ev.COLS])
a = g.iloc[:len(days)].set_index("date")
check("results reported after the close are not known at that close", a["evt_report"]["2018-07-31"] == 90 and a["evt_report"]["2018-08-01"] == 0, a["evt_report"].to_dict())
check("the share's move on the first session that could react, less SPY's", np.allclose(a["evt_report_move"][["2018-07-31", "2018-08-01", "2019-01-30"]], [0.02, -0.04, -0.06], atol=1e-5), a["evt_report_move"].to_dict())
check("the mean of the last four", np.isnan(a["evt_report_move4"]["2018-08-01"]) and abs(a["evt_report_move4"]["2019-01-30"] - 0.0) < 1e-5, a["evt_report_move4"].to_dict())
check("the next results are expected 364 days after last year's", a["evt_report_due"]["2019-01-29"] == 1 and a["evt_report_due"]["2018-11-09"] == 82, a["evt_report_due"].to_dict())
check("this quarter's are already out: the ones after", a["evt_report_due"]["2019-01-30"] == 91 or a["evt_report_due"]["2019-01-30"] == 90, a["evt_report_due"]["2019-01-30"])
check("an officer change counts from its day", a["evt_officer"]["2018-09-05"] == 0 and a["evt_officer"]["2018-11-09"] == 65 and a["evt_officer"]["2018-08-01"] == 400, a["evt_officer"].to_dict())
check("a late notice", a["evt_late"]["2018-11-09"] == 0 and a["evt_late"]["2018-09-05"] == 400)
check("days with an 8-K in a year", a["evt_news"]["2018-11-09"] == 5, a["evt_news"].to_dict())
check("on record without any: the look-back; not on record: unknown", g["evt_officer"][len(days)] == 400 and g["evt_news"][len(days)] == 0 and np.isnan(g["evt_officer"][len(days) + 1]) and np.isnan(g["evt_news"][len(days) + 1]))
check("no results on record: no days since, no move", np.isnan(g["evt_report"][len(days)]) and np.isnan(g["evt_report_move"][len(days)]))
bars = pd.DataFrame({"ticker": "DEAD:7", "date": S, "close": (px * own).to_numpy()})
d = ev.attach(C, f.iloc[:len(days)].assign(ticker="DEAD:7"), ev.COLS, cik={"DEAD:7": 103}, bars=bars)
cols = [*ev.FILED, *ev.REPORT, "evt_news"]
same = d[cols].to_numpy() - g[cols].iloc[:len(days)].to_numpy()
check("a dead company reads the same from its own number and prices", np.nanmax(np.abs(same)) < 1e-5 and (d[cols].isna().to_numpy() == g[cols].iloc[:len(days)].isna().to_numpy()).all(), same)
one_by_one = pd.concat([ev.attach(C, f.iloc[[i]].reset_index(drop=True), ev.COLS) for i in range(len(f))], ignore_index=True)
check("one day alone reads the same as in the whole table", np.allclose(one_by_one[cols].to_numpy(), g[cols].to_numpy(), equal_nan=True, atol=1e-6))

print("\n  ALL PASS" if not FAILS else f"\n  {len(FAILS)} FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
