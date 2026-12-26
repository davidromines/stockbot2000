"""The daily breadth count: hand-made stocks, rebuilt rows, and no reading of later days."""
import runtime  # noqa: F401
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import numpy as np
import pandas as pd

import market_breadth as mb

FAILS = []


def check(name, ok, detail=""):
    print(f"  {'PASS' if ok else 'FAIL'}  {name}{'' if ok else '  ' + str(detail)}")
    if not ok:
        FAILS.append(name)


DAYS = [str(d)[:10] for d in pd.bdate_range("2018-01-01", periods=420)]
up, down = 50 * 1.001 ** np.arange(420), 50 * 0.999 ** np.arange(420)
C = sqlite3.connect(":memory:")
C.execute("CREATE TABLE prices (ticker TEXT, date TEXT, close REAL, volume REAL)")
C.execute("CREATE TABLE symbols (ticker TEXT, security_type TEXT)")
for t, c, v, kind in (("UP", up, 1e6, "common_stock"), ("DOWN", down, 1e6, "common_stock"), ("TINY", up, 100, "common_stock"),
                      ("FUND", up, 1e6, "etf")):
    C.execute("INSERT INTO symbols VALUES (?,?)", (t, kind))
    C.executemany("INSERT INTO prices VALUES (?,?,?,?)", [(t, d, float(x), v) for d, x in zip(DAYS, c)])
start = DAYS[300]
n = mb.build(C, start)
got = C.execute("SELECT * FROM market_breadth WHERE date=?", (DAYS[-1],)).fetchone()
check("one row a day from the start asked for", n == 120 and C.execute("SELECT MIN(date) FROM market_breadth").fetchone()[0] == start, n)
check("one rises to a high, one falls to a low; the illiquid stock and the fund do not count", got[1:] == (2, 1, 1, 1, 1, 1), got)
C.execute("DELETE FROM prices WHERE date>?", (DAYS[350],))
C.execute("UPDATE prices SET close=1 WHERE ticker='UP' AND date=?", (DAYS[350],))
before = C.execute("SELECT * FROM market_breadth WHERE date<? ORDER BY date", (DAYS[350],)).fetchall()
mb.build(C, start)
check("later days change nothing before them", before == C.execute("SELECT * FROM market_breadth WHERE date<? ORDER BY date", (DAYS[350],)).fetchall())
check("a rebuilt day is replaced, not doubled", C.execute("SELECT rising, falling FROM market_breadth WHERE date=?", (DAYS[350],)).fetchone() == (0, 2)
      and C.execute("SELECT COUNT(*) FROM market_breadth").fetchone()[0] == 120)

print("\n  ALL PASS" if not FAILS else f"\n  {len(FAILS)} FAILED")
raise SystemExit(1 if FAILS else 0)
