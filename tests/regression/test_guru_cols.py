"""13F columns: both table layouts, names to companies, and only what was filed by the day before."""
import runtime  # noqa: F401
import datetime as dt
import sqlite3
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

import factory_families  # noqa: F401
import genome
import guru_cols as g
import storage
import strategy_factory as sf

FAILS = []


def check(name, ok, detail=""):
    print(f"  {'ok  ' if ok else 'FAIL'}  {name}" + (f"  {detail}" if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


HEAD = "CONFORMED PERIOD OF REPORT:  {}\n"
OLD = HEAD.format("20061231") + """
                              Title             Value      Shares    SH/ PUT/
NAME OF ISSUER                of     CUSIP      (x$1000)   PRN AMT   PRN CALL
American
 Express Co.                  Com    025816 10 9   10,000     100,000 SH
                                                    5,000      50,000 SH
Coca Cola Co                  Com    191216100     $3,000      60,000 SH  SOLE
INTERNATIONAL BUSINESS MACHS  Com    459200101      2,000      20,000 SH
YAHOO INC                     CALL   984332106      9,000      90,000 SH CALL
SOME NOTE                     NOTE   984332106      9,000      90,000 PRN
Not a holding                 Com    025816 10 8    7,000      70,000 SH
"""
for line, want in (("ACE Ltd.                   SHS     H0023R105  \t51.48    179448   3485800  SH           SOLE            3485800", ("H0023R105", "ACE Ltd.", 179448, 3485800, False)),
                   ("     ALCOA INC                       013817101   COM      46,013,709  1,135,300  SH           SOLE           1,135,300", ("013817101", "ALCOA INC", 46013709, 1135300, False)),
                   ("AT&T Wireless Svcs Inc         Common     00209a106      3,995.00    500,000    SH             Yes       None     Sole", ("00209A106", "AT&T Wireless Svcs Inc", 3995, 500000, False)),
                   ("D\tWells Fargo Company\tCOMMON STOCK\t949746101\t1,000\t20,000\tX", ("949746101", "Wells Fargo Company", 1000, 20000, False)),
                   ("ALCOA INC    CALL   013817101   46,013  1,135,300  CALL  SOLE", ("013817101", "ALCOA INC", 46013, 1135300, True)), ("TOTAL 1,000 2,000", None)):
    check("a line: " + line[:24].strip(), g.typed(line) == want, g.typed(line))
XML = HEAD.format("20150331") + """<ns1:infoTable><ns1:nameOfIssuer>AT&amp;T INC</ns1:nameOfIssuer><ns1:cusip>00206R102</ns1:cusip><ns1:value>750</ns1:value>
<ns1:shrsOrPrnAmt><ns1:sshPrnamt>10</ns1:sshPrnamt><ns1:sshPrnamtType>SH</ns1:sshPrnamtType></ns1:shrsOrPrnAmt></ns1:infoTable>
<infoTable><nameOfIssuer>COCA COLA CO</nameOfIssuer><cusip>191216100</cusip><value>250</value><sshPrnamt>5</sshPrnamt><sshPrnamtType>SH</sshPrnamtType></infoTable>
<infoTable><nameOfIssuer>COCA COLA CO</nameOfIssuer><cusip>191216100</cusip><value>999</value><sshPrnamt>5</sshPrnamt><sshPrnamtType>SH</sshPrnamtType><putCall>Put</putCall></infoTable>"""
p, r = g.read(OLD)
check("typed table: quarter, spaced CUSIP, a second line of the same stock", p == "2006-12-31" and r["025816109"][1:] == [15000, 150000], (p, r))
check("options, bonds and numbers that are no CUSIP are left out", set(r) == {"025816109", "191216100", "459200101"}, set(r))
p, x = g.read(XML)
check("XML table: prefixes, entities, no puts", p == "2015-03-31" and x["00206R102"][0] == "AT&T INC" and x["191216100"][1] == 250, x)

with tempfile.TemporaryDirectory() as d:
    line = "{:<12}{:<62}{:<12}{:<12}edgar/data/x.txt\n"
    for y in (2006, 2014):
        Path(d, f"form_{y}_QTR1.idx").write_text("".join(line.format(*v, f"{y}-02-20") for v in (
            ("10-K", "AMERICAN EXPRESS CO", 4962), ("10-K", "COCA COLA CO", 21344), ("10-K", "INTERNATIONAL BUSINESS MACHINES CORP", 51143),
            ("10-K", "AT&T INC.", 732717), ("10-K", "TWIN CO", 1), ("10-K", "TWIN INC", 2), ("8-K", "ONLY NEWS INC", 3))))
    exact, letter = {}, {}
    for cik, names in g.companies(d).items():
        for w, s in names.items():
            exact.setdefault(w, []).append((cik, s))
            letter.setdefault(w[0][0], []).append((w, cik, s))
    m = lambda n, a="2006-12-31", b="2006-12-31": g.match(n, a, b, exact, letter)      # noqa: E731
    check("names: the same words, an abbreviation", (m("COCA COLA CO"), m("INTERNATIONAL BUSINESS MACHS"), m("AT&T INC NEW")) == (21344, 51143, 732717))
    check("two companies of one name, no annual report, or another time: unknown", (m("TWIN CORP"), m("ONLY NEWS INC"), m("COCA COLA CO", "1999-12-31", "1999-12-31")) == (None,) * 3)
    check("initials and share classes", g.words("M D C HLDGS INC COM") == ("MDC", "HLDGS") and g.words("Kraft Foods Inc-A COMMON STOCK") == ("KRAFT", "FOODS"))
    exact[("SAME",)] = [(5, ["1994-03-30", "1998-03-30"]), (6, ["1999-03-30", "2020-03-30"])]
    check("a name used twice: the one that lived while it was held", m("SAME INC", "1999-03-31", "2015-03-31") == 6)

    C = sqlite3.connect(":memory:")
    C.execute("CREATE TABLE sec_filings (ticker TEXT, cik INTEGER, first_tradeable TEXT)")
    C.executemany("INSERT INTO sec_filings VALUES (?,?,?)", [("KO", 21344, "2006-01-03"), ("KO", 21344, "2020-01-03"), ("AXP", 4962, "2006-01-03"), ("AXP", 4962, "2020-01-03"),
                                                            ("T", 732717, "2014-06-02"), ("T", 732717, "2020-01-03"), ("NOPE", 9, "2010-01-04")])
    TOP = HEAD + "<infoTable><nameOfIssuer>{}</nameOfIssuer><cusip>{}</cusip><value>{}</value><sshPrnamt>5</sshPrnamt></infoTable>"
    more = lambda n, c, v: TOP[len(HEAD):].format(n, c, v)                              # noqa: E731
    ko, axp, att = ("COCA COLA CO", "191216100"), ("AMERICAN EXPRESS CO", "025816109"), ("AT&T INC", "00206R102")
    files = {"b1": TOP.format("20141231", *ko, 80) + more(*axp, 20), "b2": TOP.format("20150331", *ko, 50) + more(*axp, 20) + more(*att, 30),
             "o1": TOP.format("20150331", *ko, 5) + more(*att, 95), "am": TOP.format("20150331", *att, 1)}
    idx = "13F-HR      BERKSHIRE HATHAWAY INC   1067983  2015-02-17  b1\n13F-HR      BERKSHIRE HATHAWAY INC   1067983  20150515  b2\n" \
          "13F-HR      THIRD POINT LLC   1040273  2015-05-20  o1\n13F-HR/A    THIRD POINT LLC   1040273  2015-06-20  am\n13F-HR      SOMEBODY ELSE   77  2015-05-20  zz\n"
    check("the wanted managers' filings, no corrections", [x[2] for x in g.listed(idx)] == ["b1", "b2", "o1"] and g.listed(idx)[1][1] == "2015-05-15")
    check("loading them, and nothing new the second time", (g.load(C, [idx], files.get), g.load(C, [idx], files.get)) == (3, 0))
    two = "13F-HR      PERSHING SQUARE INC.   2026053  2025-08-14  p2\n13F-HR      PERSHING SQUARE CAPITAL   1336528  2025-08-14  p1\n"
    T = sqlite3.connect(":memory:")
    same = {"p1": TOP.format("20250630", *ko, 80), "p2": TOP.format("20250630", *axp, 80)}
    check("one manager under two numbers on one day: the older number is read", (g.load(T, [two], same.get), T.execute(
        "SELECT manager, path FROM guru_filings").fetchall()) == (1, [("Pershing Square", "p1")]))
    C.execute("INSERT INTO cusip_names VALUES ('191216100','D COCA COLA CO',9), ('191216100','TWIN CO',9), ('025816109','AT&T INC',1), ('025816109','AMERICAN EXPRESS',5)")
    check("every CUSIP named, by the most votes", g.name_companies(C, d) == (3, 3) and dict(C.execute("SELECT * FROM cusips"))["025816109"] == 4962, C.execute("SELECT * FROM cusips").fetchall())


def at(t, *days, **kw):
    return g.attach(C, pd.DataFrame({"ticker": t, "date": days}), kw.pop("cols", g.COLS), **kw)


k = at("KO", "2015-02-17", "2015-02-18", "2015-05-16", "2015-05-21", "2015-10-05")
check("read from the day after the filing, for 135 days", np.isnan(k["guru_holders"][0]) and k["guru_holders"].tolist()[1:4] == [1, 1, 2] and np.isnan(k["guru_holders"][4]), k.values.tolist())
check("the largest share of one book", np.allclose(k["guru_top"][1:4], [0.8, 0.5, 0.5]), k["guru_top"].tolist())
t = at("T", "2015-05-15", "2015-05-16", "2015-06-15")
check("new in a book it was not in the quarter before", np.isnan(t["guru_new"][0]) and t["guru_new"].tolist()[1:] == [0, 30], t["guru_new"].tolist())
check("a first filing is not a purchase", at("KO", "2015-05-21")["guru_new"].isna().all())
check("a stock nobody holds is unknown", at("NOPE", "2015-05-21")[g.COLS].isna().all().all())
check("a ticker before the company used it is unknown", at("T", "2012-05-21")[g.COLS].isna().all().all())
check("dead companies by their number", at("dead_1", "2015-05-21", cik={"dead_1": 732717})["guru_holders"][0] == 2)
check("the frame keeps its order and type", list(k["date"]) == ["2015-02-17", "2015-02-18", "2015-05-16", "2015-05-21", "2015-10-05"] and k["guru_top"].dtype == "float32")
try:
    at("KO", "2015-05-21", cols=["guru_magic"])
    check("an unknown column is refused", False)
except KeyError:
    check("an unknown column is refused", True)


def nightly(url):
    if "20150520" in url or "2015-05-20" in url:
        return "13F-HR      SOROS FUND   1029160  20150520  s1\n"
    if url == "s1":
        return TOP.format("20150331", *axp, 1)
    raise OSError("no index that day")


keep, g._get = g._get, nightly
g.name_companies = lambda conn, folder=None: (0, 0)
n = g.daily(C, 7, nightly, dt.date(2015, 5, 22))
g._get = keep
check("the nightly step reads the daily index", n == 1 and at("AXP", "2015-05-21")["guru_holders"][0] == 2, n)
check("registered: columns and families", "guru_" in genome.OWN_COLUMNS and storage.OWN["guru_"] == "guru_cols"
      and {"guru_best_ideas", "guru_new_buy", "guru_consensus", "guru_on_sale", "guru_trend"} <= set(sf.F))
print("\n  ALL PASS" if not FAILS else f"\n  {len(FAILS)} FAILED")
raise SystemExit(1 if FAILS else 0)
