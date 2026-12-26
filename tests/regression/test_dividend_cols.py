"""Dividend columns: what was known on the day, the expected next ex-day, raises, first payers, and splits after a dividend was stored."""
import runtime  # noqa: F401
import sqlite3

import numpy as np
import pandas as pd

import backfill
import dividend_cols as dc
import factory_families  # noqa: F401
import genome
import storage
import strategy_factory as sf

FAILS = []


def check(name, ok, detail=""):
    print(f"  {'ok  ' if ok else 'FAIL'}  {name}" + (f"  {detail}" if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


C = sqlite3.connect(":memory:")
C.execute("CREATE TABLE prices (ticker TEXT, date TEXT, close REAL)")
C.execute("CREATE TABLE splits (ticker TEXT, date TEXT, ratio REAL, recorded_at TEXT)")
dc.init(C)
q = pd.date_range("2015-02-10", periods=20, freq="91D")
C.executemany("INSERT INTO prices VALUES (?,?,1)", [("PAY", "2000-01-03"), ("NEW", "2010-01-04"), ("YOUNG", "2018-06-01"), ("NONE", "2010-01-04")])
dc.store(C, [("PAY", str(d)[:10], 1.0 + 0.1 * (i // 4), 0.01) for i, d in enumerate(q)] + [("NEW", "2018-08-01", 0.5, 0.02), ("YOUNG", "2018-08-01", 0.5, 0.02)])


def at(t, *days, cols=dc.COLS, **kw):
    return dc.attach(C, pd.DataFrame({"ticker": t, "date": days}), cols, **kw)


x = at("PAY", str(q[8] - pd.Timedelta(days=1))[:10], str(q[8])[:10], str(q[8] + pd.Timedelta(days=81))[:10], str(q[8] + pd.Timedelta(days=95))[:10])
check("days since: the ex-day itself counts, the day before does not know it", x["div_since"].tolist() == [90, 0, 81, 4], x["div_since"].tolist())
check("the next ex-day is the last one plus the usual gap", x["div_next"].tolist() == [1, 91, 10, 87], x["div_next"].tolist())
check("a raise is measured against a year before", np.allclose(x["div_growth"], [1.1 / 1.0 - 1, 1.2 / 1.1 - 1, 1.2 / 1.1 - 1, 1.2 / 1.1 - 1]), x["div_growth"].tolist())
check("a year holds four of its dividends", np.allclose(x["div_yield12"], 0.04), x["div_yield12"].tolist())
check("raises count the years in a row", at("PAY", str(q[19])[:10])["div_raises"][0] == 4 and at("PAY", str(q[7])[:10])["div_raises"][0] == 1)
check("too few payments: nothing expected", np.isnan(at("PAY", str(q[2])[:10])["div_next"][0]))
late = at("PAY", str(q[19] + pd.Timedelta(days=97))[:10], str(q[19] + pd.Timedelta(days=100))[:10], str(q[19] + pd.Timedelta(days=401))[:10])
check("a week late is still expected, later is not, and a year of silence forgets", late["div_next"][0] == -6 and np.isnan(late["div_next"][1]) and np.isnan(late["div_since"][2]), late.values.tolist())
f = at(["NEW", "YOUNG", "NONE", "PAY"], *["2018-08-11"] * 4)
check("a first dividend needs two years of prices before it", f["div_first"][0] == 10 and f["div_first"][1:3].isna().all(), f["div_first"].tolist())
check("no dividends reads as unknown, not zero", f.loc[2, dc.COLS].isna().all())
check("the dead companies are unknown", at("PAY", str(q[8])[:10], cik={"PAY": 1})[dc.COLS].isna().all().all())
C.execute("UPDATE dividends SET recorded_at='2017-02-20' WHERE ticker='PAY' AND date<'2017-02-20'")
C.execute("INSERT INTO splits VALUES ('PAY','2017-03-01',2.0,'x')")
C.execute("UPDATE dividends SET amount=amount/2 WHERE ticker='PAY' AND date>'2017-03-01'")
s = at("PAY", str(q[11])[:10])
check("a split after a dividend was stored does not look like a cut", abs(s["div_growth"][0] - (1.2 / 1.1 - 1)) < 1e-6, s["div_growth"].tolist())

raw = pd.DataFrame({"ticker": "TOP", "date": pd.to_datetime(["2026-01-05", "2026-01-06", "2026-01-07"]), "close": [99.0, 99.5, 100.0], "dividends": [0, 1.0, 0]})
check("the nightly top-up stores them once", backfill.record_dividends(C, raw) == 1 and backfill.record_dividends(C, raw) == 0)
y = C.execute("SELECT yield FROM dividends WHERE ticker='TOP'").fetchone()[0]
check("against the close as it stood before the mark-down", abs(y - 0.01) < 1e-9, y)
check("a top-up without dividends changes nothing", backfill.record_dividends(C, raw.drop(columns="dividends")) == 0)
check("the loader attaches them, and a rule stops when they are missing", storage.OWN["div_"] == "dividend_cols" and "div_" in genome.OWN_COLUMNS)
fam = [n for n in ("before_ex_day", "dividend_capture", "after_ex_day", "dividend_raise", "first_dividend", "dividend_growers") if n in sf.F]
check("six rule families read them", len(fam) == 6, fam)
print("\n  ALL PASS" if not FAILS else f"\n  {len(FAILS)} FAILED")
raise SystemExit(1 if FAILS else 0)
