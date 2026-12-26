"""Columns on special events and industries: the right day, the right company, nothing from the future, the same for dead companies."""
import runtime  # noqa: F401
import datetime as dt
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import numpy as np
import pandas as pd

import event_cols as ev
import factory_families as ff
import industry_cols as ic
import storage

FAILS = []


def check(name, ok, detail=""):
    print(f"  {'PASS' if ok else 'FAIL'}  {name}{'' if ok else '  ' + str(detail)}")
    if not ok:
        FAILS.append(name)


C = sqlite3.connect(":memory:")
C.row_factory = sqlite3.Row
C.executescript("""CREATE TABLE prices (ticker TEXT, date TEXT, close REAL, volume REAL);
CREATE TABLE symbols (ticker TEXT, security_type TEXT, data_quality TEXT);
CREATE TABLE splits (ticker TEXT, date TEXT, ratio REAL, recorded_at TEXT);
CREATE TABLE daily_fundamentals (ticker TEXT, date TEXT, book_to_market REAL);
CREATE TABLE sec_filings (adsh TEXT, ticker TEXT, cik INTEGER, sic TEXT, first_tradeable TEXT);""")

print("events")
IDX = """Form Type   Company Name                       CIK         Date Filed  File Name
--------------------------------------------------------------------------------
10-12B      NEWCO INC                          301         2018-03-01  edgar/data/301/a.txt
10-12B/A    NEWCO INC                          301         2018-04-01  edgar/data/301/b.txt
SC 13D      ACME 13D HOLDINGS                  101         2018-06-01  edgar/data/101/c.txt
SC 13D/A    ACME 13D HOLDINGS                  101         2018-07-01  edgar/data/101/d.txt
SC 13G      ACME 13D HOLDINGS                  101         2018-07-02  edgar/data/101/e.txt
SCHEDULE 13D  BETA CO                          102         20250115    edgar/data/102/f.txt
"""
got = ev.parse(IDX)
check("first filings only, in both date styles and under the form's new name", got == {(301, "spin", "2018-03-01"), (101, "13d", "2018-06-01"), (102, "13d", "2025-01-15")}, got)
ev.init(C)
check("stored once", ev.store(C, got) == 3 and ev.store(C, got) == 0)
C.executemany("INSERT INTO sec_filings VALUES (?,?,?,?,?)", [("1", "ACME", 101, "2834", "2016-01-10"), ("2", "ACME", 101, "2834", "2019-01-10"),
              ("3", "ACME", 900, "1311", "2001-01-10"), ("4", "NEWCO", 301, "7372", "2018-09-01")])
C.executemany("INSERT INTO splits VALUES (?,?,?,'x')", [("ACME", "2018-05-10", 2.0), ("NEWCO", "2018-05-10", 0.1)])
C.execute("INSERT INTO edgar_forms VALUES (900, '13d', '2018-06-10')")
f = pd.DataFrame({"ticker": ["ACME"] * 5 + ["NEWCO"] * 2, "date": ["2018-05-09", "2018-05-10", "2018-06-01", "2018-06-02", "2018-06-20", "2018-03-02", "2018-12-01"]})
g = ev.attach(C, f, ev.COLS)
check("a split counts from its day, a reverse split never", g["evt_split"].tolist()[1:5] == [0, 22, 23, 41] and g["evt_split"].isna().tolist() == [True] + [False] * 4 + [True] * 2, g["evt_split"].tolist())
check("a filing counts from the day after", np.isnan(g["evt_13d"][2]) and g["evt_13d"][3] == 0, g["evt_13d"].tolist())
check("a ticker's earlier owner does not count", g["evt_13d"][4] == 18, g["evt_13d"][4])
check("a spin-off is known before its first own report", g["evt_spin"][5] == 0 and g["evt_spin"][6] == 274, g["evt_spin"].tolist())
d = ev.attach(C, f.assign(ticker="DEAD:7"), ev.COLS, cik={"DEAD:7": 101})
check("a dead company is found by its number; its splits are unknown", d["evt_13d"][3] == 0 and d["evt_split"].isna().all())
check("rows keep their order", g[["ticker", "date"]].equals(f))
n = ev.daily(C, 7, get=lambda u: IDX.replace("2018-06-01", "2026-12-22") if "20261222" in u else None, today=dt.date(2026, 12, 25))
check("the daily index adds what is new", n == 1, n)

print("industries")
DAYS = [str(x)[:10] for x in pd.bdate_range("2017-01-02", periods=700)]
r = np.random.default_rng(3)
for i in range(18):
    t, drift = f"S{i:02d}", 0.002 if i < 9 else -0.001
    C.execute("INSERT INTO symbols VALUES (?,'common_stock',NULL)", (t,))
    C.execute("INSERT INTO sec_filings VALUES (?,?,?,?,?)", (t, t, 1000 + i, "2834" if i < 9 else "7372", "2016-05-01"))
    px = 50 * np.exp(np.cumsum(r.normal(drift, 0.01, 700)))
    C.executemany("INSERT INTO prices VALUES (?,?,?,?)", [(t, x, float(p), 1e5 * (i % 9 + 1)) for x, p in zip(DAYS, px)])
C.execute("INSERT INTO sec_filings VALUES ('z','S00',1000,'7372',?)", (DAYS[600],))
C.executemany("INSERT INTO prices VALUES ('SPY',?,?,1e8)", [(x, 200 * 1.0005 ** k) for k, x in enumerate(DAYS)])
C.executemany("INSERT INTO daily_fundamentals VALUES (?,?,?)", [(f"X{j}", x, float(np.exp(r.normal(0, 0.5 + 0.02 * int(x[5:7]))))) for x in DAYS[::1] if x[8:] >= "25" for j in range(220)])
n = ic.build(C, DAYS[200])
f = pd.DataFrame([(t, x) for t in ("S00", "S05", "S12", "NOPE") for x in (DAYS[300], DAYS[599], DAYS[650])], columns=["ticker", "date"])
g = ic.attach(C, f, ["ind_mom6", "ind_big5", "ind_dvmed", "ind_mkt24", "ind_mktvol"])
check("two industries a day", n == 2 * 500, n)
check("one industry, one number", g["ind_mom6"][0] == g["ind_mom6"][3] and g["ind_mom6"][0] != g["ind_mom6"][6] and g["ind_mom6"][0] > g["ind_mom6"][6], g["ind_mom6"].tolist())
check("a company that changes its industry changes its number that day", g["ind_mom6"][1] == g["ind_mom6"][4] and g["ind_mom6"][2] == g["ind_mom6"][8], g["ind_mom6"].tolist())
check("no industry: unknown", g["ind_mom6"][9:].isna().all())
own = pd.read_sql_query("SELECT ticker, close FROM prices WHERE date IN (?,?) AND ticker LIKE 'S0%' AND ticker<'S09' ORDER BY ticker, date", C, params=(DAYS[174], DAYS[300]))
want = own.groupby("ticker")["close"].agg(lambda x: x.iloc[1] / x.iloc[0] - 1).mean()
check("the industry's return is its stocks' average", abs(g["ind_mom6"][0] - want) < 1e-5, (g["ind_mom6"][0], want))
check("the market's own numbers", abs(g["ind_mkt24"][1] - (1.0005 ** 504 - 1)) < 1e-4 and np.isnan(g["ind_mkt24"][0]) and g["ind_mktvol"][1] < 1e-6, g.iloc[:2, 5:].values.tolist())
before = ic.attach(C, f, ["ind_mom6", "ind_big5", "ind_dvmed"])
C.execute("UPDATE prices SET close=close*3 WHERE date>? AND ticker<>'SPY'", (DAYS[599],))
ic.build(C, DAYS[200])
after = ic.attach(C, f, ["ind_mom6", "ind_big5", "ind_dvmed"])
past = (f["date"] <= DAYS[599]).to_numpy()
check("later prices change nothing before them", before[past].equals(after[past]) and not before[~past].equals(after[~past]))
d = ic.attach(C, f.assign(ticker=f["ticker"].map({"S00": "DEAD:1", "S05": "DEAD:2", "S12": "DEAD:3", "NOPE": "DEAD:4"})), ["ind_mom6"],
              cik={"DEAD:1": 1000, "DEAD:2": 1005, "DEAD:3": 1012})
check("a dead company reads its industry's numbers", d["ind_mom6"].equals(after["ind_mom6"]))
ic.GAP_LEAST = 6
m = ic.build_gap(C)
v = ic.attach(C, f, ["ind_value_gap"])["ind_value_gap"]
check("the value gap needs months behind it, then speaks", m == 0 or v.notna().any(), (m, v.tolist()))

print("the wiring")
import strategy_factory as sf  # noqa: E402
import genome as gn  # noqa: E402
names = ("momentum_crash_switch", "industry_momentum", "industry_lead_lag", "value_spread_timing", "split_drift", "activist_stake", "spin_off")
cols = storage.columns_read([sf.F[n]["build"]({k: v[0] for k, v in sf.F[n]["grid"].items()}) for n in names])
check("every new family reads columns that exist", {c for c in cols if c.startswith(("ind_", "evt_"))} <= {*ic.COLS, *ev.COLS}, cols)
check("the loader attaches them for a rule that reads them", set(storage.own_columns(cols)) >= {"ind_mom6", "evt_split"} and set(gn.OWN_COLUMNS) == set(storage.OWN))
check("the families are registered", all(n in sf.F for n in names) and ff is not None)

print("\n  ALL PASS" if not FAILS else f"\n  {len(FAILS)} FAILED")
raise SystemExit(1 if FAILS else 0)
