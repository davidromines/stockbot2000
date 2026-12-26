"""10-K wording: the text without its markup, two reports a year apart, resuming, and only what was filed by the day before."""
import runtime  # noqa: F401
import datetime as dt
import sqlite3

import numpy as np
import pandas as pd

import factory_families  # noqa: F401
import genome
import storage
import strategy_factory as sf
import wording_cols as w

FAILS = []


def check(name, ok, detail=""):
    print(f"  {'ok  ' if ok else 'FAIL'}  {name}" + (f"  {detail}" if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


RAW = """<SEC-HEADER>COMPANY CONFORMED NAME: X</SEC-HEADER><DOCUMENT><TYPE>10-K<TEXT><html><ix:header><p>hidden context</p></ix:header><style>p {margin}</style>
<p>It<span class="a">em</span>&#160;1A.</p><p>Risk Factors</p><p>see below</p><p>Item 1B. None</p>
<p>ITEM 1A. RISK FACTORS</p><div>Our <b>cus</b>tomers may leave</div><p>and rivals &amp; regulators may arrive</p><p>Item 2. Properties</p><p>A plant</p></TEXT></DOCUMENT>
<DOCUMENT><TYPE>EX-13<TEXT>exhibit words</TEXT></DOCUMENT>"""
words, risk = w.measure(RAW)
check("no header, script, hidden block, exhibit or function words", not {"hidden", "margin", "exhibit", "conformed", "our", "and"} & set(words) and {"item", "customers", "plant"} <= set(words), dict(words))
check("the longest risk section, up to the next item", dict(risk) == {"customers": 1, "leave": 1, "rivals": 1, "regulators": 1, "arrive": 1}, dict(risk))
a, b = w.count("alpha beta " * 600), w.count("alpha beta " * 300 + "gamma delta " * 300)
check("the same words are 1, half of them changed are less", abs(w.cosine(a, a) - 1) < 1e-9 and abs(w.cosine(a, b) - 0.5 ** 0.5) < 1e-9, w.cosine(a, b))
check("compared: length, likeness, overlap; too little risk text is unknown", w.compare((b, a), (a, w.count("alpha"))) == (1200, w.cosine(b, a), 0.5, 0.0, 1200, None), w.compare((b, a), (a, w.count("alpha"))))
check("nothing to compare with, or a cover page", w.compare((a, a), None)[1] is None and w.compare((w.count("alpha"), a), (a, a))[1] is None)

C = sqlite3.connect(":memory:")
C.execute("CREATE TABLE sec_filings (ticker TEXT, cik INTEGER, first_tradeable TEXT)")
C.executemany("INSERT INTO sec_filings VALUES (?,?,?)", [("ONE", 1, "2010-01-04"), ("ONE", 1, "2016-01-04"), ("TWO", 2, "2010-01-04"), ("TWO", 2, "2016-01-04")])
DOC = {"a10": "alpha beta " * 600, "a11": "alpha beta " * 600, "a12": "alpha beta " * 300 + "gamma delta " * 300, "a14": "alpha beta " * 700, "b10": "alpha beta " * 900}
IDX = "\n".join(["10-K        ONE CORP     1  2010-03-01  a10", "10-K405     ONE CORP     1  20110301  a11", "10-K        ONE CORP     1  2012-03-01  a12",
                 "10-K        ONE CORP     1  2014-03-03  a14", "10-K        TWO CORP     2  2010-03-01  b10", "10-K/A      ONE CORP     1  2010-04-01  zz", "10-K        SOMEONE      9  2010-04-01  zz"])
found = w.listed(IDX, {1, 2})
check("the annual reports of our companies, no corrections", [x[2] for x in found] == ["a10", "a11", "a12", "a14", "b10"] and found[1][1] == "2011-03-01", found)
asked = []


def get(path):
    asked.append(path)
    if path == "a12" and asked.count("a12") == 1:
        raise OSError("down")
    return DOC[path]


check("a failure leaves the rest of that company for later", w.load(C, found, get) == 3 and asked == ["a10", "a11", "a12", "b10"], asked)
asked.clear()
asked.append("a12")
check("resumed: reads the one before again, and nothing it has", w.load(C, found, get) == 2 and asked[1:] == ["a12", "a11", "a14"], asked)
asked[:] = ["a12"]
D = sqlite3.connect(":memory:")
check("several threads store the same, the dead companies last", w.load(D, found, get, last={int(found[0][0])}, threads=4) == 5
      and D.execute("SELECT * FROM filing_wording").fetchall() == C.execute("SELECT * FROM filing_wording").fetchall())
asked.clear()
check("nothing left", w.load(C, found, get) == 0 and not asked)
r = dict((x[0], x[1:]) for x in C.execute("SELECT path, same, words FROM filing_wording"))
check("each against the year before; two years apart is not compared", r["a10"][0] is None and abs(r["a11"][0] - 1) < 1e-9 and abs(r["a12"][0] - 0.5 ** 0.5) < 1e-9 and r["a14"][0] is None, r)


def at(t, *days, **kw):
    return w.attach(C, pd.DataFrame({"ticker": t, "date": days}), kw.pop("cols", w.COLS), **kw)


x = at("ONE", "2010-03-01", "2010-03-02", "2011-03-01", "2011-03-02", "2012-03-02", "2013-04-07")
check("read from the day after the filing", np.isnan(x["txt_words"][0]) and x["txt_words"][1] == 1200 and np.isnan(x["txt_same"][2]) and x["txt_same"][3] == 1, x.values.tolist())
check("days since, until it is too old", x["txt_since"].tolist()[1:5] == [0, 364, 0, 0] and np.isnan(x["txt_since"][5]), x["txt_since"].tolist())
check("a company without reports, and dead companies by number", at("NONE", "2012-03-05")[w.COLS].isna().all().all() and at("dead_1", "2010-03-05", cik={"dead_1": 2})["txt_words"][0] == 1800)
try:
    at("ONE", "2012-03-05", cols=["txt_magic"])
    check("an unknown column is refused", False)
except KeyError:
    check("an unknown column is refused", True)


def nightly(url):
    if url == "b11":
        return "alpha beta " * 900
    if url == "b10":
        return DOC["b10"]
    if "20110302" in url:
        return "10-K        TWO CORP     2  20110302  b11\n"
    raise OSError("no index that day")


w.ours = lambda conn: {1, 2}
check("the nightly step", w.daily(C, 7, nightly, dt.date(2011, 3, 4)) == 1 and at("TWO", "2011-03-05")["txt_same"][0] == 1)
check("registered: columns and families", "txt_" in genome.OWN_COLUMNS and storage.OWN["txt_"] == "wording_cols"
      and {"lazy_prices", "unchanged_risks", "unchanged_and_rising", "short_report"} <= set(sf.F))
print("\n  ALL PASS" if not FAILS else f"\n  {len(FAILS)} FAILED")
raise SystemExit(1 if FAILS else 0)
