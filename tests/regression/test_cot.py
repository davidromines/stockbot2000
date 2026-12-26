"""
cot.py: the CFTC's yearly file becomes two shares of open contracts per market; a second load changes nothing; a year that fails
does not stop the others; a number is read six days after its Tuesday and not before. In-memory database, a made-up file.
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import io
import os
import sqlite3
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import numpy as np
import pandas as pd

import cot
import etf_rules as er

FAILS = []


def check(name, ok, detail=""):
    print(f"  {'ok  ' if ok else 'FAIL'}  {name}" + ("" if ok else f"  [{str(detail)[:300]}]"))
    if not ok:
        FAILS.append(name)


HEAD = ("Market and Exchange Names,As of Date in Form YYMMDD,As of Date in Form YYYY-MM-DD,CFTC Contract Market Code,Open Interest (All),"
        "Noncommercial Positions-Long (All),Noncommercial Positions-Short (All),Commercial Positions-Long (All),Commercial Positions-Short (All)")


def archive(rows) -> bytes:
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("annual.txt", "\n".join([HEAD, *rows]))
    return b.getvalue()


ONE = archive(['"GOLD - COMMODITY EXCHANGE INC.",190108,2019-01-08,088691, 1000, 400, 100, 200, 600',
               '"CLASS III MILK",190108,2019-01-08,052641,500,1,2,3,4', '"SILVER",190108,2019-01-08,084691,0,1,2,3,4'])
x = {(s, d): v for s, d, v in cot.parse(ONE)}
check("two shares for a market we follow, none for another or an empty one",
      x == {("COT_GC_COMM", "2019-01-08"): -0.4, ("COT_GC_SPEC", "2019-01-08"): 0.3}, x)

C = sqlite3.connect(":memory:")


def get(year):
    if year == 2018:
        raise OSError("no such file")
    return ONE


n = [cot.load(C, [2018, 2019], get), cot.load(C, [2019], get)]
check("a missing year is skipped, and loading twice changes nothing",
      n == [2, 2] and C.execute("SELECT COUNT(*), MIN(source) FROM rates").fetchone() == (2, "CFTC"), n)

days = [str(d)[:10] for d in er.tc.sessions(er._day("2019-01-02"), er._day("2019-02-15"))]
f = pd.DataFrame(100.0, index=days, columns=["SPY"])
p = er.Panel(f, f, f, f, {"COT_GC_COMM": pd.Series([-0.4], index=["2019-01-08"])})
k = p.known("COT_GC_COMM")
check("readable from the Monday after its Tuesday, and only while fresh",
      np.isnan(k["2019-01-11"]) and k["2019-01-14"] == -0.4 and np.isnan(k["2019-02-15"]), k.dropna())
check("every market has a series and a fund", len(cot.SERIES) == 26 and all(s in er.WEEKLY for s in cot.SERIES))

print("\n  ALL PASS" if not FAILS else f"\n  {len(FAILS)} FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
