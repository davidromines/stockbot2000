"""
Regression: filing_ratios.py (Stage AQ9c).

Growth compares a filing with the same period a year earlier, never with the filing before it; a trailing year adds up; a
missing fact stays missing; a value is seen from its first tradeable session and not before; dead companies are found by
their company number.
"""
import runtime  # noqa: F401
import sqlite3

import numpy as np
import pandas as pd

import filing_ratios as fr
import genome as gn
import second_market
import storage
import strategy_factory as sf

FAILS = []


def check(name, ok, detail=""):
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + ("" if ok else f"   {detail}"))
    if not ok:
        FAILS.append(name)


def near(a, b, tol=1e-5):
    return a is not None and abs(a - b) < tol


conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE sec_filings (adsh TEXT PRIMARY KEY, cik INT, form TEXT, period TEXT, filed TEXT, ticker TEXT, first_tradeable TEXT)")
conn.execute("CREATE TABLE sec_facts (adsh TEXT, tag TEXT, ddate TEXT, qtrs INT, value REAL, PRIMARY KEY (adsh, tag, ddate, qtrs)) WITHOUT ROWID")
conn.execute("CREATE TABLE daily_fundamentals (ticker TEXT, date TEXT, market_cap REAL)")


def filing(adsh, cik, form, period, filed, ticker, day, facts):
    conn.execute("INSERT INTO sec_filings VALUES (?,?,?,?,?,?,?)", (adsh, cik, form, period, filed, ticker, day))
    conn.executemany("INSERT INTO sec_facts VALUES (?,?,?,?,?)", [(adsh, *f) for f in facts])


REV, OP, EPS, NI = "Revenues", "OperatingIncomeLoss", "EarningsPerShareDiluted", "NetIncomeLoss"
OCF, CAPEX, DIV = "NetCashProvidedByUsedInOperatingActivities", "PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsOfDividends"
filing("k1", 1, "10-K", "20231231", "20240220", "AAA", "2024-02-21", [
    (REV, "20231231", 4, 1000), (REV, "20221231", 4, 800), (OP, "20231231", 4, 200), (OP, "20221231", 4, 80), (EPS, "20231231", 4, 2.0),
    (EPS, "20221231", 4, -1.0), (NI, "20231231", 4, 150), (OCF, "20231231", 4, 180), (CAPEX, "20231231", 4, 60), (DIV, "20231231", 4, 40),
    (DIV, "20221231", 4, 32), ("AssetsCurrent", "20231231", 0, 500), ("LiabilitiesCurrent", "20231231", 0, 250), ("Liabilities", "20231231", 0, 400),
    ("StockholdersEquity", "20231231", 0, 600), ("CashAndCashEquivalentsAtCarryingValue", "20231231", 0, 100), ("LongTermDebtNoncurrent", "20231231", 0, 300)])
filing("q1", 1, "10-Q", "20240331", "20240501", "AAA", "2024-05-02", [
    (REV, "20240331", 1, 330), (REV, "20230401", 1, 220), (OP, "20240331", 1, 66), (OP, "20230401", 1, 33), (EPS, "20240331", 1, 0.6), (EPS, "20230401", 1, 0.4)])
filing("q2", 1, "10-Q", "20240630", "20240801", "AAA", "2024-08-02", [
    (REV, "20240630", 1, 300), (REV, "20230630", 1, 250), (REV, "20240630", 2, 630), (REV, "20230630", 2, 470)])
# A correction of the first quarter, filed after the second: it must not take the panel back in time.
filing("q1a", 1, "10-Q/A", "20240331", "20240901", "AAA", "2024-09-03", [(REV, "20240331", 1, 900), (REV, "20230401", 1, 220)])
# A dead company, no ticker. Its 10-Q has no 10-K before it, so it has no trailing year.
filing("d1", 7, "10-Q", "20240331", "20240501", None, "2024-05-02", [(REV, "20240331", 1, 90), (REV, "20230331", 1, 100)])

n = fr.build(conn)
row = {r[0]: dict(zip([d[0] for d in cur.description], r)) for cur in [conn.execute("SELECT * FROM filing_ratios")] for r in cur}
check("every filing gets one row", n == 5 and len(row) == 5, (n, len(row)))
k, q, q2, d = row["k1"], row["q1"], row["q2"], row["d1"]
check("a 10-K's growth is year on year", near(k["rev_growth"], 0.25) and near(k["div_growth"], 0.25))
check("a 10-Q's growth is the quarter against the same quarter a year earlier", near(q["rev_growth"], 0.5) and near(q["eps_growth"], 0.5), q)
check("there is no growth rate from a loss", k["eps_growth"] is None)
check("the speed-up compares two year-on-year rates", near(q["rev_accel"], 0.25) and k["rev_accel"] is None and near(q2["rev_accel"], 0.2 - 0.5), q2["rev_accel"])
check("the trailing year is last year plus this year to date less last year to date",
      near(q["y_revenue"], 1000 + 330 - 220) and near(q2["y_revenue"], 1000 + 630 - 470), (q["y_revenue"], q2["y_revenue"]))
check("a trailing year with a part missing is unknown", d["y_revenue"] is None and near(d["rev_growth"], -0.1) and q2["y_op_income"] is None)
check("margins", near(k["margin"], 0.2) and near(k["fcf_margin"], 0.12) and near(k["margin_change"], 0.1))
check("return on capital counts debt and leaves out cash", near(k["roic"], 200 / 800), k["roic"])
check("current ratio and net current asset value", near(k["current"], 2.0) and near(k["ncav"], 100))
check("a dividend that is not reported is unknown, not zero", q["y_dividends"] is None and d["y_dividends"] is None)
check("building again does nothing", fr.build(conn) == 0)

# Beneish's score, worked by hand: receivables 10% then 15% of sales, gross margin 40% then 30%, soft assets 20% then 30%, sales up a quarter,
# depreciation 10% then 8%, overhead unreported, debts 40% then 50% of assets, accruals 5% of assets.
A, B = "20231231", "20221231"
conn2 = sqlite3.connect(":memory:")
conn2.execute("CREATE TABLE sec_filings (adsh TEXT PRIMARY KEY, cik INT, form TEXT, period TEXT, filed TEXT, ticker TEXT, first_tradeable TEXT)")
conn2.execute("CREATE TABLE sec_facts (adsh TEXT, tag TEXT, ddate TEXT, qtrs INT, value REAL, PRIMARY KEY (adsh, tag, ddate, qtrs)) WITHOUT ROWID")
FULL = [(REV, A, 4, 1000), (REV, B, 4, 800), ("AccountsReceivableNetCurrent", A, 0, 150), ("AccountsReceivableNetCurrent", B, 0, 80), ("CostOfRevenue", A, 4, 700),
        ("CostOfRevenue", B, 4, 480), ("Assets", A, 0, 2000), ("Assets", B, 0, 1500), ("AssetsCurrent", A, 0, 480), ("AssetsCurrent", B, 0, 300),
        ("PropertyPlantAndEquipmentNet", A, 0, 920), ("PropertyPlantAndEquipmentNet", B, 0, 900), ("Depreciation", A, 4, 80), ("Depreciation", B, 4, 100),
        ("LiabilitiesCurrent", A, 0, 400), ("LiabilitiesCurrent", B, 0, 200), ("LongTermDebtNoncurrent", A, 0, 600), ("LongTermDebtNoncurrent", B, 0, 400),
        (NI, A, 4, 160), (OCF, A, 4, 60)]
conn2.executemany("INSERT INTO sec_facts VALUES (?,?,?,?,?)", [("m1", *f) for f in FULL] + [("m3", *f) for f in FULL if f[0] != "AccountsReceivableNetCurrent"]
                  + [("m2", REV, "20240331", 1, 300)])
conn2.executemany("INSERT INTO sec_filings VALUES (?,?,?,?,?,?,?)", [("m1", 1, "10-K", A, "20240220", "M", "2024-02-21"), ("m2", 1, "10-Q", "20240331", "20240501", "M", "2024-05-02"),
                  ("m3", 2, "10-K", A, "20240220", "N", "2024-02-21")])
fr.build(conn2)
m = dict(conn2.execute("SELECT adsh, mscore FROM filing_ratios"))
hand = -4.84 + 0.920 * 1.5 + 0.528 * (0.4 / 0.3) + 0.404 * (0.3 / 0.2) + 0.892 * 1.25 + 0.115 * (0.1 / 0.08) - 0.172 + 4.679 * 0.05 - 0.327 * (0.5 / 0.4)
check("Beneish's score", near(m["m1"], hand), (m["m1"], hand))
check("the 10-K's score stands in the next 10-Q", near(m["m2"], hand), m["m2"])
check("no receivables: no score", m["m3"] is None, m["m3"])

print("a tag added later")
import tempfile  # noqa: E402
import zipfile  # noqa: E402
from pathlib import Path  # noqa: E402
import sec_fundamentals  # noqa: E402
Z = Path(tempfile.mkdtemp()) / "2024q1.zip"
with zipfile.ZipFile(Z, "w") as z:
    z.writestr("num.txt", "adsh\ttag\tversion\tddate\tqtrs\tuom\tsegments\tcoreg\tvalue\tfootnote\n" + "".join(
        "\t".join(r) + "\n" for r in (("m3", "AccountsReceivableNetCurrent", "us", A, "0", "USD", "", "", "150", ""), ("m3", "AccountsReceivableNetCurrent", "us", B, "0", "USD", "", "", "80", ""),
                                      ("m3", "AccountsReceivableNetCurrent", "us", "20211231", "0", "USD", "Seg=A;", "", "7", ""), ("zz", "AccountsReceivableNetCurrent", "us", A, "0", "USD", "", "", "9", ""),
                                      ("m3", "Goodwill", "us", A, "0", "USD", "", "", "5", ""), ("m3", "AccountsReceivableNetCurrent", "us", "20201231", "0", "USD", "", "", "", ""))))
check("only that tag, of filings we hold, for the whole company", sec_fundamentals.add_tags(conn2, {"AccountsReceivableNetCurrent"}, [Z]) == 2)
fr.build(conn2, since="2024-01-01")
check("and the score follows", near(dict(conn2.execute("SELECT adsh, mscore FROM filing_ratios"))["m3"], hand))
conn.execute("UPDATE sec_facts SET value=440 WHERE adsh='q1' AND tag=? AND ddate='20240331'", (REV,))
check("--since works a filing out again after its facts were corrected",
      fr.build(conn, "2024-05-01") == 4 and near(conn.execute("SELECT rev_growth FROM filing_ratios WHERE adsh='q1'").fetchone()[0], 1.0))
conn.execute("UPDATE sec_facts SET value=330 WHERE adsh='q1' AND tag=? AND ddate='20240331'", (REV,))
fr.build(conn, "2024-05-01")

# --- on a panel
days = pd.bdate_range("2024-02-15", "2025-06-30")
df = pd.DataFrame({"ticker": pd.Categorical(np.repeat(["ZZZ", "AAA"], len(days))), "date": np.tile(days, 2)})
conn.executemany("INSERT INTO daily_fundamentals VALUES ('AAA',?,2000)", [(str(x)[:10],) for x in days])
out = fr.attach(conn, df, fr.COLS)
a = out[out["ticker"] == "AAA"].set_index("date")
check("nothing before the first tradeable session, the value from that day",
      np.isnan(a.loc["2024-02-20", "fil_rev_growth"]) and near(a.loc["2024-02-21", "fil_rev_growth"], 0.25))
check("the next filing takes over on its own day", near(a.loc["2024-05-01", "fil_rev_growth"], 0.25) and near(a.loc["2024-05-02", "fil_rev_growth"], 0.5))
check("a late correction of an old quarter does not replace a newer one", near(a.loc["2024-09-10", "fil_rev_growth"], 0.2), a.loc["2024-09-10", "fil_rev_growth"])
check("a filing stops speaking after MAX_AGE days", np.isnan(a.loc["2025-06-02", "fil_rev_growth"]) and near(a.loc["2025-02-18", "fil_rev_growth"], 0.2))
r = a.loc["2024-02-21"]
check("yields use the market value", near(r["fil_ebit_ev"], 200 / 2200) and near(r["fil_sales_yield"], 0.5) and near(r["fil_div_yield"], 0.02)
      and near(r["fil_payout_yield"], 0.02) and near(r["fil_ncav_yield"], 0.05), r)
check("rule of 40, age", near(r["fil_rule40"], 0.37) and r["fil_age"] == 0 and a.loc["2024-02-26", "fil_age"] == 5)
check("PEG needs earnings growth above zero", np.isnan(r["fil_peg"]))
check("a company without filings has none", out[out["ticker"] == "ZZZ"][fr.COLS].isna().all().all())
check("the frame keeps its rows and order", len(out) == len(df) and (out["date"].to_numpy() == df["date"].to_numpy()).all())
shuffled = df.sample(frac=1, random_state=1)
same = fr.attach(conn, shuffled, ["fil_rev_growth", "fil_ebit_ev"]).sort_index()
check("row order does not matter", np.allclose(same["fil_ebit_ev"], out["fil_ebit_ev"], equal_nan=True) and np.allclose(same["fil_rev_growth"], out["fil_rev_growth"], equal_nan=True))
dead = pd.DataFrame({"ticker": "~X1", "date": days, "market_cap": 50.0})
got = fr.attach(conn, dead, ["fil_rev_growth", "fil_sales_yield"], cik={"~X1": 7}).set_index("date")
check("a dead company is found by its company number", near(got.loc["2024-05-02", "fil_rev_growth"], -0.1) and got["fil_sales_yield"].isna().all())
check("a dead company without a number has none", fr.attach(conn, dead, ["fil_rev_growth"], cik={})["fil_rev_growth"].isna().all())
try:
    fr.attach(conn, df, ["fil_nonsense"])
    check("an unknown column stops the run", False)
except KeyError:
    check("an unknown column stops the run", True)

# --- wiring
frame = storage.attach_own(conn, df, ["fil_margin", "close"])
check("the shared loader finds the module", "fil_margin" in frame.columns and storage.OWN["fil_"] == "filing_ratios")
fams = {n: f for n, f in sf.F.items() if "filing_ratios" in f["data"]}
bad = []
for name, f in fams.items():
    for p in sf.grid_points(f, 8):
        g = f["build"](p)
        cols = storage.columns_read([g])
        if not storage.needs_panel(g) or any(c.startswith("fil_") and c not in fr.COLS for c in cols) or second_market.price_only(g):
            bad.append((name, p))
        if not g["risk"]["stop_atr_multiple"] or not g["risk"]["max_hold_days"]:
            bad.append((name, "no stop or limit"))
check(f"{len(fams)} families read real columns, have a stop and a time limit, and count as company data", len(fams) >= 17 and not bad, bad[:3])
check("every stored or priced column says what it is", set(fr.WHAT) == {c[len(fr.PREFIX):] for c in fr.COLS})
try:
    gn.evaluate(sf.F["roic"]["build"]({"q": 0.8, "hold": 40, "stop": 3.0})["entry"], pd.DataFrame({"ticker": ["AAA"], "date": ["2024-01-02"], "close": [1.0]}))
    check("a panel without the column stops the run", False)
except KeyError:
    check("a panel without the column stops the run", True)

print("\n  ALL PASS" if not FAILS else f"\n  {len(FAILS)} FAILED")
raise SystemExit(1 if FAILS else 0)
