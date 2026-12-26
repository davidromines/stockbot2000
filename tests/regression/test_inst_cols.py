"""What every large investor holds (inst_cols.py): one data set, share splits, records without hindsight, and the columns on a panel."""
import runtime  # noqa: F401  — must precede numpy/pandas
import io
import sqlite3
import tempfile
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

import inst_cols as ic

FAILS = []


def check(name, ok, detail=""):
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"  {detail}" if not ok else ""))
    if not ok:
        FAILS.append(name)


def data_set(subs, rows, amend=()):
    """subs: (accession, filed, type, manager, period). rows: (accession, name, cusip, value, shares, type, put or call)."""
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("SUBMISSION.tsv", "ACCESSION_NUMBER\tFILING_DATE\tSUBMISSIONTYPE\tCIK\tPERIODOFREPORT\n" + "".join("\t".join(s) + "\n" for s in subs))
        z.writestr("COVERPAGE.tsv", "ACCESSION_NUMBER\tISAMENDMENT\tAMENDMENTTYPE\n" +
                   "".join(f"{s[0]}\t\t{dict(amend).get(s[0], '')}\n" for s in subs))
        z.writestr("INFOTABLE.tsv", "ACCESSION_NUMBER\tNAMEOFISSUER\tCUSIP\tVALUE\tSSHPRNAMT\tSSHPRNAMTTYPE\tPUTCALL\n" +
                   "".join("\t".join(map(str, r)) + "\n" for r in rows))
    b.seek(0)
    return zipfile.ZipFile(b)


# --- one data set
subs = [("a1", "10-FEB-2016", "13F-HR", "0000000001", "31-DEC-2015"), ("a2", "12-FEB-2016", "13F-HR/A", "0000000001", "31-DEC-2015"),
        ("a3", "13-FEB-2016", "13F-HR/A", "0000000001", "31-DEC-2015"), ("b1", "12-FEB-2016", "13F-HR", "0000000002", "31-DEC-2015"),
        ("c1", "12-FEB-2016", "13F-HR", "0000000003", "31-DEC-2015"), ("d1", "30-MAR-2016", "13F-HR", "0000000004", "31-DEC-2015"),
        ("e1", "12-FEB-2016", "13F-NT", "0000000005", "31-DEC-2015")]
rows = [("a1", "OLD", "000001109", 9, 1000, "SH", ""), ("a2", "ALPHA INC", "000001109", 10, 1000, "SH", ""), ("a2", "ALPHA INC", "000001109", 10, 1000, "SH", ""),
        ("a2", "BETA CORP", "000002107", 60, 1000, "SH", ""), ("a2", "BETA CORP", "000002107", 500, 1000, "SH", "Put"),
        ("a2", "BOND", "000003105", 99, 1000, "PRN", ""), ("a3", "GAMMA", "000004103", 7, 100, "SH", ""),
        ("b1", "ALPHA INC", "1109", 10000, 1000, "SH", ""),                                   # this one wrote dollars, and dropped the zeros
        ("b1", "BETA CORP", "000002107", 30000, 500, "SH", ""), ("b1", "OWN CO", "000005100", 2000, 100, "SH", ""), ("c1", "ALPHA", "000001109", 5, 500, "SH", ""),
        ("c1", "BETA CORP", "000002107", 6, 100, "SH", ""), ("d1", "ALPHA INC", "000001109", 1, 100, "SH", "")]
z = data_set(subs, rows, amend=[("a2", "RESTATEMENT"), ("a3", "NEW HOLDINGS")])
f = ic.filings(z)
check("the last full report handed in on time", sorted(f["acc"]) == ["a2", "b1", "c1"], f.values.tolist())
got, names = ic.holdings(z)
h = got["2015-12-31"].set_index(["manager", "issuer"])
check("options and bonds are left out, lines of one stock added up", len(h) == 7 and h.loc[(1, "000001"), "shares"] == 2000, h.to_string())
check("thousands become dollars, by what most wrote", h.loc[(1, "000001"), "price"] == 10 and h.loc[(2, "000001"), "price"] == 10, h["price"].tolist())
check("so a stock only one of them holds is not a thousand times too big", h.loc[(2, "000005"), "price"] == 20, h.to_string())
check("a book's shares add up", np.allclose(h.groupby("manager")["weight"].sum(), 1) and abs(h.loc[(1, "000001"), "weight"] - .25) < 1e-6, h["weight"].tolist())

# --- a split shows as everybody's shares changing
q = lambda sh, px, who=range(1, 7), i="x": pd.DataFrame({"manager": list(who), "issuer": i, "line": "10", "shares": sh, "price": px, "weight": 1.0})  # noqa: E731
check("a price that moved", abs(ic.moves(q(100, 50.0), q(110, 55.0))[("x", "10")] - .1) < 1e-9)
check("two for one is not a fall", abs(ic.moves(q(100, 50.0), q(200, 27.5))[("x", "10")] - .1) < 1e-9)
check("four holders cannot show a split, and a fall stays a fall", abs(ic.moves(q(100, 50.0, range(4)), q(200, 25.0, range(4)))[("x", "10")] + .5) < 1e-9)
b = pd.DataFrame({"manager": [1, 1, 2, 2], "issuer": ["x", "y", "x", "z"], "line": "10", "weight": [.6, .4, .3, .7]})
r = ic.book_returns(b, pd.Series([.1, .2], index=pd.MultiIndex.from_tuples([("x", "10"), ("y", "10")])))
check("a book's return; unknown when most of it is", abs(r[1] - .14) < 1e-9 and 2 not in r.index, r.to_dict())

# --- records
rng = np.random.default_rng(0)
past = pd.DataFrame(rng.normal(0, .02, (20, 14)), index=range(20), columns=range(14))
past.loc[3] += .05
past.loc[4, :7] = np.nan
rec = ic.records(past)
check("the best record is found, a short one is not judged", rec["record"].idxmax() == 3 and 4 not in rec.index and rec["quarters"].max() == 12, rec.to_string())

# --- a change of breadth
own = lambda who: pd.DataFrame({"manager": list(who), "issuer": "x", "line": "10", "weight": .5, "value": 1.0})  # noqa: E731
rest = lambda n: pd.DataFrame({"manager": range(n), "issuer": "r", "line": "10", "weight": .5, "value": 1.0})  # noqa: E731
step = lambda n: ic.stocks(pd.concat([own(range(20)), rest(100)]), pd.concat([own(range(n)), rest(100)]), None, {"x": 1, "r": 2})[0].loc[1, "breadth"]  # noqa: E731
check("five more holders in a hundred are five points", step(25) == 5, step(25))
check("everybody arriving at once is a new number for the share, not a change of mind", np.isnan(step(60)), step(60))

# --- names
nm = sqlite3.connect(":memory:")
ic.init(nm)
nm.execute("CREATE TABLE sec_filings (ticker TEXT, cik INTEGER, first_tradeable TEXT)")
nm.execute("CREATE TABLE symbols (ticker TEXT, name TEXT, security_type TEXT)")
nm.executemany("INSERT INTO symbols VALUES (?,?,?)", [("NEWX", "Newport Rockets Corp. - Class A Common Stock", "common_stock"),
                                                      ("NEWW", "Zeta Mines Inc. - Warrant", "warrant")])
nm.executemany("INSERT INTO sec_filings VALUES (?,?,?)", [("NEWX", 77, "2016-02-01"), ("NEWW", 78, "2016-02-01")])
nm.executemany("INSERT INTO inst_issuers VALUES (?,?,?,?,NULL)", [("000001", "NEWPORT ROCKETS CORP", "2016-03-31", "2016-06-30"),
                                                                   ("000002", "ZETA MINES INC", "2016-03-31", "2016-06-30")])
with tempfile.TemporaryDirectory() as t:
    ic.name_issuers(nm, t)
check("a new listing is named from the list of stocks, a warrant is not", dict(nm.execute("SELECT issuer, cik FROM inst_issuers")) == {"000001": 77, "000002": None},
      nm.execute("SELECT * FROM inst_issuers").fetchall())

# --- the whole way, with one good manager
with tempfile.TemporaryDirectory() as t:
    t = Path(t)
    conn = sqlite3.connect(":memory:")
    ic.init(conn)
    ends = pd.date_range("2013-06-30", periods=12, freq="QE")
    price = np.full((12, 12), 50.0)
    for i in range(1, 12):
        price[i] = price[i - 1] * np.where(np.arange(12) == i, 1.4, 1 + rng.normal(0, .02, 12))          # stock i rises in quarter i
    for i, d in enumerate(ends):
        rows = []
        for m in range(1, 9):                                                    # manager 1 alone holds the next riser
            pick = [(i + 1) % 12, 0, *range(4, 9)] if m == 1 else rng.choice([x for x in range(12) if x != (i + 1) % 12], 6, replace=False)
            rows += [{"manager": m, "issuer": f"{s:06d}", "line": "10", "shares": 5e6, "price": price[i, s], "value": 5e6 * price[i, s]} for s in set(pick)]
        g = pd.DataFrame(rows)
        g["weight"] = g["value"] / g.groupby("manager")["value"].transform("sum")
        g.to_parquet(t / f"{d.date()}.parquet")
    conn.executemany("INSERT INTO inst_issuers VALUES (?,?,?,?,?)", [(f"{s:06d}", "N", "2013-06-30", "2016-03-31", 100 + s) for s in range(12)])
    keep, ic.BEST = ic.BEST, 1
    n = ic.build(conn, t, least=1)
    first = conn.execute("SELECT MIN(period), COUNT(DISTINCT period) FROM inst_records").fetchone()
    best = conn.execute("SELECT manager, COUNT(*) FROM inst_records WHERE best=1 GROUP BY 1").fetchall()
    check("records start after eight quarters that ended", n == 12 and first == (str(ends[8].date()), 4), (n, first))
    check("the best manager is the one who was right", best == [(1, 4)], best)
    s = dict(conn.execute("SELECT cik, best FROM inst_stocks WHERE period=?", (str(ends[9].date()),)))
    check("and what they hold now is what counts", s[100 + 10] == 1 and s[100 + 9] == 0, s)
    new = dict(conn.execute("SELECT cik, best_new FROM inst_stocks WHERE period=?", (str(ends[9].date()),)))
    check("bought new, not held on", new[110] == 1 and new[100] == 0, new)
    b1 = conn.execute("SELECT SUM(breadth) FROM inst_stocks WHERE period=?", (str(ends[0].date()),)).fetchone()[0]
    check("no change known for the first quarter", b1 is None, b1)
    again = conn.execute("SELECT COUNT(*) FROM inst_stocks").fetchone()
    ic.build(conn, t, least=1)
    check("a second run changes nothing", conn.execute("SELECT COUNT(*) FROM inst_stocks").fetchone() == again)
    ic.BEST = keep
    check("the next data set is asked for when it is due", not ic.due(conn, pd.Timestamp("2016-08-20").date()) and ic.due(conn, pd.Timestamp("2016-08-31").date()))

    ic.build(conn, t, least=9)
    check("a quarter with few managers is left out, and what it wrote before", conn.execute("SELECT COUNT(*) FROM inst_stocks").fetchone()[0] == 0)
    ic.BEST = 1
    ic.build(conn, t, least=1)
    ic.BEST = keep

    # --- on a panel: known 65 days after the quarter, for 110 days
    conn.execute("CREATE TABLE sec_filings (ticker TEXT, cik INTEGER, first_tradeable TEXT)")
    conn.executemany("INSERT INTO sec_filings VALUES (?,?,?)", [("TEN", 110, "2014-01-02"), ("TEN", 110, "2016-03-01")])
    e = ends[9]
    days = [e + pd.Timedelta(days=x) for x in (64, 65, 66)] + [ends[11] + pd.Timedelta(days=x) for x in (174, 175)]
    k = ic.attach(conn, pd.DataFrame({"ticker": "TEN", "date": [str(d.date()) for d in days]}), ["inst_best", "inst_holders", "fil_x"])
    check("known 65 days after the quarter ends", k["inst_best"].tolist()[1:3] == [1, 1] and k["inst_best"][0] == 0, k.to_string())
    check("and not longer than 110 days", k["inst_holders"][3] > 0 and np.isnan(k["inst_holders"][4]), k.to_string())
    dead = ic.attach(conn, pd.DataFrame({"ticker": ["OLD"], "date": [str(days[1].date())]}), ["inst_best"], cik={"OLD": 110})
    check("a company that died is found by its number", dead["inst_best"].tolist() == [1], dead.to_string())
try:
    ic.attach(sqlite3.connect(":memory:"), pd.DataFrame({"ticker": ["A"], "date": ["2020-01-01"]}), ["inst_nothing"])
    check("an unknown column is refused", False)
except KeyError:
    check("an unknown column is refused", True)

page = '<a href="/files/x/01jun2026-31aug2026_form13f.zip">a</a> <a href="/files/y/2013q2_form13f.zip">b</a> <a href="/files/y/01jan2024-29feb2024_form13f.zip">c</a>'
check("the data sets, oldest first", [u.rsplit("/", 1)[1][:9] for u in ic.links(page)] == ["2013q2_fo", "01jan2024", "01jun2026"], ic.links(page))

print("\n  ALL PASS" if not FAILS else f"\n  {len(FAILS)} FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
