"""Stage AO: every loader reads its source's documented answer; a value is never usable before it was known; a revision is
a new row; missing is never zero; keys never reach a message; a failing source does not stop the others. No network."""
import runtime  # noqa: F401  — must precede numpy/pandas
import io
import json
import os
import re
import sqlite3
import sys
import tempfile
import zipfile
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import external_data as x
import external_sources as src
from universe import load_config

FAILED, TODAY = [], "2026-12-24"
KEYS = {k: f"SECRET-{k}" for k in ("BEA_API_KEY", "EIA_API_KEY", "FINNHUB_API_KEY", "TIINGO_API_KEY", "STOOQ_API_KEY",
                                   "COINGECKO_API_KEY", "ETHERSCAN_API_KEY", "SEC_CONTACT")}
CFG = load_config()["external_data"]


def check(name, cond, detail=""):
    print(("  PASS  " if cond else "  FAIL  ") + name + ("" if cond else f"  [{detail}]"))
    if not cond:
        FAILED.append(name)


class Answer:
    def __init__(self, data, code=200, headers=None):
        self.data, self.status_code, self.headers = data, code, headers or {}
        self.text = data if isinstance(data, str) else "" if isinstance(data, bytes) else json.dumps(data)

    def json(self):
        return json.loads(self.text)

    def iter_content(self, _):
        yield self.data


class Session:
    """Answers by a piece of the address; a list is given one at a time. Records what was asked."""
    def __init__(self, answers):
        self.answers, self.headers, self.asked = answers, {}, []

    def get(self, url, params=None, headers=None, **_):
        self.asked.append((url, params, headers))
        for piece, a in self.answers.items():
            if piece in url:
                a = a.pop(0) if isinstance(a, list) and a and isinstance(a[0], Answer) else a
                if isinstance(a, Exception):
                    raise a
                return a if isinstance(a, Answer) else Answer(a)
        return Answer("", 404)

    def post(self, url, json=None, **k):                        # noqa: A002 — requests' own name
        return self.get(url, json, k.get("headers"))


def db():
    c = sqlite3.connect(":memory:")
    x.init(c)
    return c


def go(name, answers, conn=None, cfg=None, full=False, today=TODAY):
    conn = conn or db()
    s = Session(answers)
    return conn, s, x.load(conn, [name], cfg or CFG, full, x.Web(0, s, lambda _: None), today)[name]


def values(conn, source):
    return {(r[0], r[1]): r[2] for r in conn.execute("SELECT series, date, value FROM ext_series WHERE source=?", (source,))}


def known_rules():
    c = db()
    r = x.Run(c, CFG, x.Web(0, Session({})), True, "2026-12-01")
    x.store(r, "t", [("a", "2026-09-30", "1.0"), ("a", "2026-10-31", "2.0"), ("a", "2026-08-31", "-"), ("a", "2026-07-31", None)], 20)
    check("history is known the lag after its date", x.as_of(c, "t", "a", "2026-10-19") == [] and
          x.as_of(c, "t", "a", "2026-10-20") == [("2026-09-30", 1.0)])
    check("a missing value is left out, never zero", len(values(c, "t")) == 2, values(c, "t"))
    check("the same answer again adds nothing", x.store(r, "t", [("a", "2026-10-31", 2.0)], 20) == 0)
    r.today = "2026-12-20"
    x.store(r, "t", [("a", "2026-10-31", 2.5), ("a", "2026-11-30", 3.0)], 5)
    check("a revision does not change the past", dict(x.as_of(c, "t", "a", "2026-12-19"))["2026-10-31"] == 2.0)
    check("a revision counts from the day it was seen", dict(x.as_of(c, "t", "a", "2026-12-20"))["2026-10-31"] == 2.5)
    check("a new date is known from the day it was seen, not the lag", "2026-11-30" not in dict(x.as_of(c, "t", "a", "2026-12-19"))
          and dict(x.as_of(c, "t", "a", "2026-12-20"))["2026-11-30"] == 3.0)
    check("seen_only leaves assumed days out", dict(x.as_of(c, "t", "a", "2026-12-20", True)) == {"2026-10-31": 2.5, "2026-11-30": 3.0})
    try:
        x.store(r, "t", [("a", "30/11/2026", 1)], 5)
        check("a malformed date stops the source", False)
    except ValueError:
        check("a malformed date stops the source", True)


def failures():
    class Loud(Exception):
        pass
    bad = Loud("https://api.eia.gov/v2/x?api_key=SECRET-EIA_API_KEY")
    c, _, r = go("eia", {"eia.gov": bad})
    check("a network error is a failure that names the host only", r[0] == "failed" and "SECRET" not in r[2] and "api.eia.gov" in r[2], r)
    c, _, r = go("eia", {"eia.gov": Answer("no", 403)})
    check("a refusal is not retried and hides the key", r == ("failed", 0, "api.eia.gov: HTTP 403"), r)
    c, s, r = go("mempool", {"recommended": [Answer("", 429, {"Retry-After": "3"}), Answer({"fastestFee": 5, "hourFee": 2})],
                             "/api/mempool": {"count": 10, "vsize": 99}})
    check("a 429 is waited out", r == ("ok", 4, "") and len(s.asked) == 3, r)
    c, _, r = go("stooq", {"stooq": "<html>Get your apikey"})
    check("a page in place of prices is a failure, not data", r[0] == "failed", r)
    old = os.environ.pop("BEA_API_KEY")
    keep, x.ROOT = x.ROOT, Path(tempfile.mkdtemp())
    try:
        c, s, r = go("bea", {})
        check("no key: skipped, and nothing asked", r[0] == "skipped" and not s.asked, r)
        (x.ROOT / ".env").write_text("OTHER=1\nexport BEA_API_KEY='from file'\n")
        check("a key is read from .env", x.key("BEA_API_KEY") == "from file")
    finally:
        x.ROOT = keep
        os.environ["BEA_API_KEY"] = old
    c = db()
    s = Session({"mempool": Answer("", 404), "stooq": Answer("", 404)})
    for _ in range(2):
        x.load(c, ["mempool", "stooq"], CFG, web=x.Web(0, s, lambda _: None), today=TODAY)
    check("two bad runs do not raise the alarm", x.broken(c, 3) == [])
    x.load(c, ["mempool", "stooq"], CFG, web=x.Web(0, s, lambda _: None), today=TODAY)
    check("three bad runs in a row do; one source failing does not stop the next", x.broken(c, 3) == ["mempool", "stooq"], x.broken(c, 3))


def series_sources():
    def cot(code, spec="100"):
        return {"cftc_contract_market_code": code, "report_date_as_yyyy_mm_dd": "2026-12-15T00:00:00.000", "open_interest_all": "900",
                "noncomm_positions_long_all": spec, "noncomm_positions_short_all": "40", "comm_positions_long_all": "7",
                "comm_positions_short_all": "8"}
    every = [cot(v) for v in CFG["cftc"]["contracts"].values()]
    c, _, r = go("cftc", {"cftc.gov": every}, full=True)
    check("cftc: five numbers a contract", r == ("ok", 55, "") and values(c, "cftc")[("sp500:spec_long", "2026-12-15")] == 100, r)
    check("cftc: Tuesday's positions cannot be used that week", x.as_of(c, "cftc", "sp500:spec_long", "2026-12-20") == [])
    _, _, r = go("cftc", {"cftc.gov": every[1:]}, full=True)
    check("cftc: a contract that disappears is a failure by name", r[0] == "failed" and "sp500" in r[2], r)

    def fiscal(*rows):
        return {"data": list(rows), "meta": {"total-pages": 1}}
    c, _, r = go("treasury", {"debt_to_penny": fiscal({"record_date": "2026-12-22", "tot_pub_debt_out_amt": "39000.5", "debt_held_public_amt": "31000"}),
                              "avg_interest_rates": fiscal({"record_date": "2026-11-30", "security_type_desc": "Marketable", "security_desc": "Treasury Notes", "avg_interest_rate_amt": "3.1"}),
                              "auctions_query": fiscal({"auction_date": "2026-12-10", "security_type": "Note", "security_term": "10-Year", "high_yield": "4.2", "bid_to_cover_ratio": "null"},
                                                       {"auction_date": "2026-12-29", "security_type": "Note", "security_term": "5-Year", "high_yield": "null", "bid_to_cover_ratio": "null"})})
    check("treasury: debt, rate and a held auction; 'null' is missing", r == ("ok", 4, "") and
          values(c, "treasury")[("auction:Note:10-Year:high_yield", "2026-12-10")] == 4.2, (r, values(c, "treasury")))

    one = {"status": "REQUEST_SUCCEEDED", "Results": {"series": [{"seriesID": i, "data": [
        {"year": "2026", "period": "M11", "value": "330.1"}, {"year": "2026", "period": "M10", "value": "-"},
        {"year": "2025", "period": "M13", "value": "320"}]} for i in CFG["bls"]["series"]]}}
    c, s, r = go("bls", {"bls.gov": one})
    check("bls: month ends; the yearly average and a '-' are left out", r == ("ok", 6, "") and
          set(d for _, d in values(c, "bls")) == {"2026-11-30"} and "/v1/" in s.asked[0][0], r)
    _, _, r = go("bls", {"bls.gov": {"status": "REQUEST_NOT_PROCESSED", "message": ["limit"]}})
    check("bls: over the allowance is a failure", r[0] == "failed", r)

    def nipa(code, period, v):
        return {"SeriesCode": code, "TimePeriod": period, "DataValue": v}
    c, _, r = go("bea", {"bea.gov": [Answer({"BEAAPI": {"Results": {"Data": [nipa("A191RL", "2026Q3", "2.1"), nipa("OTHER", "2026Q3", "9")]}}}),
                                     Answer({"BEAAPI": {"Results": {"Data": [nipa("DPCERG", "2026M11", "1,128.4"), nipa("DPCCRG", "2026M11", "127")]}}})]})
    check("bea: quarters and months end, commas read", r == ("ok", 3, "") and values(c, "bea")[("T20804:DPCERG", "2026-11-30")] == 1128.4
          and ("T10101:A191RL", "2026-09-30") in values(c, "bea"), (r, values(c, "bea")))
    _, _, r = go("bea", {"bea.gov": {"BEAAPI": {"Results": {"Error": {"APIErrorDescription": "bad key SECRET"}}}}})
    check("bea: an error inside a 200 is a failure", r[0] == "failed" and "SECRET" not in r[2], r)

    c, s, r = go("eia", {"eia.gov": {"response": {"data": [{"period": "2026-12-18", "value": "61.5"}]}}})
    check("eia: three series", r == ("ok", 3, "") and ("RWTC", "2026-12-18") in values(c, "eia"), r)
    ecb = "KEY,TIME_PERIOD,OBS_VALUE\nX,2026-12-22,1.17\nX,2026-12-23,NaN\n"
    c, _, r = go("ecb", {"ecb.europa.eu": ecb})
    check("ecb: NaN is missing", r == ("ok", 2, "") and len(values(c, "ecb")) == 2, r)
    oecd = "REF_AREA,Reference area,TIME_PERIOD,OBS_VALUE\n" + "".join(f"{a},x,2026-10,100.2\n" for a in CFG["oecd"]["areas"] + ["FRA"])
    c, _, r = go("oecd", {"oecd.org": oecd})
    check("oecd: only the areas asked for", r == ("ok", 5, "") and ("cli:USA", "2026-10-31") in values(c, "oecd"), r)
    c, _, r = go("worldbank", {"worldbank.org": [{"page": 1}, [{"countryiso3code": "USA", "date": "2025", "value": 3.0}, {"countryiso3code": "USA", "date": "2024", "value": None}]]})
    check("worldbank: a year ends in December, null is missing", r == ("ok", 2, "") and ("NY.GDP.MKTP.CD:USA", "2025-12-31") in values(c, "worldbank"), r)
    day, now = 1766361600, 1782259200 + 15897600
    c, _, r = go("defillama", {"historicalChainTvl": [{"date": day, "tvl": 5}, {"date": now, "tvl": 6}],
                               "stablecoincharts": [{"date": str(day), "totalCirculating": {"peggedUSD": 7}}], "overview/fees": {"totalDataChart": [[day, 8]]}})
    check("defillama: three series, the unfinished day left out", r == ("ok", 3, "") and values(c, "defillama")[("stablecoins_usd", "2025-12-22")] == 7, (r, values(c, "defillama")))
    c, _, r = go("etherscan", {"etherscan": [Answer({"status": "1", "result": "121000000000000000000000000"}), Answer({"status": "1", "result": {"ProposeGasPrice": "0.4"}})]})
    check("etherscan: supply in ether", r == ("ok", 2, "") and values(c, "etherscan")[("eth_supply", TODAY)] == 121e6, r)


def markets():
    k = {"ticker": "KXFED-1", "title": "Fed?", "last_price_dollars": "0.5600", "yes_bid_dollars": "0.5500", "yes_ask_dollars": "0.5700",
         "volume_fp": "10.00", "open_interest_fp": "4.00", "event_ticker": "KXFED", "close_time": "2027-01-28T19:00:00Z"}
    empty = [Answer({"markets": [], "cursor": ""}) for _ in range(3)]
    c, s, r = go("kalshi", {"kalshi": [Answer({"markets": [k], "cursor": "n"}), Answer({"markets": [{**k, "ticker": "KXFED-2"}], "cursor": ""})] + empty})
    check("kalshi: both pages, dollars as numbers", r == ("ok", 2, "") and c.execute("SELECT price, open_interest FROM ext_snapshots").fetchone() == (0.56, 4.0), r)
    m = {"id": "7", "question": "Will the Fed cut in January?", "outcomes": "[\"Yes\", \"No\"]", "outcomePrices": "[\"0.085\", \"0.915\"]",
         "clobTokenIds": "[\"11\", \"22\"]", "bestBid": 0.08, "bestAsk": 0.09, "volumeNum": 5e6, "endDateIso": "2027-01-28", "liquidityNum": 100}
    page = {"markets": [m, {**m, "id": "8", "question": "Who wins the federation cup?"}], "next_cursor": None}
    c, _, r = go("polymarket", {"gamma": page})
    check("polymarket: whole words only, first outcome's price", r == ("ok", 1, "") and c.execute("SELECT item, price FROM ext_snapshots").fetchall() == [("7", 0.085)], r)
    c, s, r = go("polymarket_book", {"gamma": page, "clob": {"bids": [{"price": "0.01", "size": "900"}, {"price": "0.08", "size": "100"}], "asks": [{"price": "0.99", "size": "5"}, {"price": "0.09", "size": "50"}]}})
    bid, ask, e = c.execute("SELECT bid, ask, extra FROM ext_snapshots").fetchone()
    check("polymarket book: best prices whatever the order, depth near them", (bid, ask) == (0.08, 0.09) and json.loads(e) == {"bid_usd_5c": 8.0, "ask_usd_5c": 4.5}, (bid, ask, e))
    c, _, r = go("deribit", {"deribit": {"result": [{"instrument_name": "BTC-26MAR27-100000-C", "mark_price": 0.1, "bid_price": None, "ask_price": 0.11, "volume": 1, "open_interest": 2, "mark_iv": 50.1, "underlying_price": 90000}]}})
    check("deribit: no bid stays missing", c.execute("SELECT bid FROM ext_snapshots").fetchone() == (None,), r)
    c, _, r = go("coingecko", {"coingecko": [{"id": "bitcoin", "name": "Bitcoin", "symbol": "btc", "current_price": 90000, "total_volume": 5, "market_cap": 9}]})
    check("coingecko: one reading a coin", r == ("ok", 1, ""), r)
    c, _, r = go("kraken", {"kraken": {"error": [], "result": {"last": 1, "XXBTZUSD": [[1766361600, "1", "2", "0.5", "1.5", "1.2", "10", 3], [1798070400 + 86400, "1", "2", "0.5", "1.6", "1", "1", 1]]}}})
    check("kraken: finished days only", c.execute("SELECT DISTINCT date, close FROM ext_prices").fetchall() == [("2025-12-22", 1.5)], (r, c.execute("SELECT * FROM ext_prices").fetchall()))
    c, s, r = go("tiingo", {"tiingo": [{"date": "2026-12-23T00:00:00.000Z", "close": 10, "adjClose": 9.5, "volume": 100}, {"date": "2026-12-22T00:00:00.000Z", "close": 0, "adjClose": 0, "volume": 0}]})
    check("tiingo: a zero price is refused; the key is not in the address", r == ("ok", 8, "") and all("SECRET" not in str(a[:2]) for a in s.asked), r)
    c, _, r = go("stooq", {"stooq": "Date,Open,High,Low,Close,Volume\n2026-12-23,1,2,0.5,1.5,100\n"})
    check("stooq: the documented file", r == ("ok", 8, ""), r)

    e = {"symbol": "BRK.B", "year": 2026, "quarter": 4, "date": "2027-01-20", "hour": "bmo", "epsEstimate": 5.0, "epsActual": None, "revenueEstimate": None, "revenueActual": None}
    news = [{"id": 1, "datetime": 1766361600, "headline": "H", "url": "u"}]
    c, _, r = go("finnhub", {"calendar": {"earningsCalendar": [e]}, "company-news": news})
    go("finnhub", {"calendar": {"earningsCalendar": [e]}, "company-news": news}, c, today="2026-12-25")
    go("finnhub", {"calendar": {"earningsCalendar": [{**e, "epsEstimate": 5.2}]}, "company-news": news}, c, today="2026-12-26")
    got = c.execute("SELECT ticker, known_at, eps_estimate FROM ext_earnings ORDER BY known_at").fetchall()
    check("finnhub: an estimate is stored when it changes, under our ticker", got == [("BRK-B", TODAY, 5.0), ("BRK-B", "2026-12-26", 5.2)], got)
    check("finnhub: a headline once", c.execute("SELECT COUNT(*) FROM ext_news").fetchone()[0] == 2)


def f13_zip(filed="14-FEB-2025"):
    sub = ("ACCESSION_NUMBER\tFILING_DATE\tSUBMISSIONTYPE\tCIK\tPERIODOFREPORT\n"
           f"A\t{filed}\t13F-HR\t1\t31-DEC-2024\nB\t{filed}\t13F-HR\t2\t31-DEC-2024\n"
           f"C\t{filed}\t13F-HR/A\t1\t31-DEC-2024\nD\t{filed}\t13F-HR\t3\t30-SEP-2024\n")
    head = "ACCESSION_NUMBER\tINFOTABLE_SK\tNAMEOFISSUER\tTITLEOFCLASS\tCUSIP\tFIGI\tVALUE\tSSHPRNAMT\tSSHPRNAMTTYPE\tPUTCALL\n"

    def row(a, cusip, v, n, kind="SH", pc=""):
        return f"{a}\t1\tAPPLE \"INC\tCOM\t{cusip}\t\t{v}\t{n}\t{kind}\t{pc}\n"
    info = head + row("A", "037833100", 500, 2) + row("A", "037833100", 250, 1) + row("B", "37833100", 1000, 4) + \
        row("B", "037833100", 9, 9, pc="Call") + row("B", "037833100", 9, 9, "PRN") + row("C", "037833100", 9, 9) + row("D", "037833100", 9, 9)
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("F/SUBMISSION.tsv", sub)
        z.writestr("F/INFOTABLE.tsv", info)
    return b.getvalue()


def filings():
    check("13F: both kinds of file name", (src.f13_window_end("2023q4_form13f.zip"), src.f13_window_end("01dec2024-28feb2025_form13f.zip")) == ("2023-12-31", "2025-02-28"))
    page = '<a href="/files/x/01dec2024-28feb2025_form13f.zip">ZIP</a>'
    a = {"form-13f-data-sets": page, "_form13f.zip": f13_zip()}
    c, s, r = go("sec_13f", a)
    row = c.execute("SELECT period, cusip, known_at, holders, shares, value_usd FROM f13_quarter").fetchall()
    check("13F: two managers; lots added; options, bonds, amendments and old quarters left out; a lost zero restored",
          row == [("2024-12-31", "037833100", "2025-03-15", 2, 7.0, 1750.0)], (r, row))
    check("13F: the SEC gets the owner's contact", s.asked[0][2]["User-Agent"] == KEYS["SEC_CONTACT"])
    _, s, r = go("sec_13f", {"form-13f-data-sets": page}, c)
    check("13F: a finished file is not fetched again", r == ("ok", 0, "") and len(s.asked) == 1, r)
    c2, _, _ = go("sec_13f", {"form-13f-data-sets": page.replace("01dec2024-28feb2025", "2021q1"), "_form13f.zip": f13_zip("14-FEB-2021")})
    check("13F: values before 2023 are in thousands", c2.execute("SELECT value_usd FROM f13_quarter").fetchone() == (1750000.0,))

    c.execute("INSERT INTO f13_quarter VALUES ('2024-12-31','999999999','2025-03-15','GONE',1,1,1)")
    c.commit()
    _, _, r = go("openfigi", {"openfigi": [{"data": [{"ticker": "BRK/B", "figi": "F", "name": "N", "securityType": "Common Stock"}]}, {"warning": "No identifier found."}]}, c)
    got = c.execute("SELECT cusip, ticker FROM cusip_map ORDER BY cusip").fetchall()
    check("openfigi: our ticker form; no match is recorded as none", got == [("037833100", "BRK-B"), ("999999999", None)], (r, got))
    _, s, r = go("openfigi", {}, c)
    check("openfigi: nothing is asked twice", r[0] == "skipped" and not s.asked, r)

    def hits(*names):
        return {"hits": {"total": {"value": len(names)}, "hits": [{"_source": {"ciks": ["0000001234"], "display_names": [n], "adsh": f"000-{i}", "form": "10-K", "file_date": "2026-12-23"}} for i, n in enumerate(names)]}}
    c, s, r = go("edgar_text", {"efts": hits("ACME (ACM)", "BETA")}, cfg={**CFG, "edgar_text": {**CFG["edgar_text"], "start": "2026-12-23"}})
    got = c.execute("SELECT phrase, cik, filed, known_at FROM filing_phrases").fetchall()
    check("edgar text: usable from the day after filing", r == ("ok", 4, "") and set(got) == {(p, 1234, "2026-12-23", "2026-12-24") for p in CFG["edgar_text"]["phrases"]}, (r, got))


def wiring():
    root = Path(x.__file__).resolve().parent
    check("27 sources", len(src.SOURCES) == 27)
    check("no loader writes to prices, rates or any table it does not own", not re.search(
        r"(INSERT[^\"]*INTO|UPDATE|DELETE FROM) (?!ext_|f13_quarter|cusip_map|filing_phrases|SET)\w+", (root / "external_sources.py").read_text() + (root / "external_data.py").read_text()))
    check("no FRED: its terms forbid keeping a copy", not re.search("stlouisfed", (root / "external_sources.py").read_text(), re.I))
    live = ("slot_trader.py", "slots.py", "ranking.py", "execution.py", "risk_engine.py", "profit_rotation.py")
    check("nothing that trades reads the new data yet (Stage AQ first)", not any(set(live) & set(f) for f in x.usage().values()), x.usage())
    check("the nightly step is in daily.sh", "external_data.py --daily" in (root / "daily.sh").read_text())


def main():
    os.environ.update(KEYS)
    for k in ("BLS_API_KEY", "OPENFIGI_API_KEY"):
        os.environ.pop(k, None)
    keep, x.ROOT = x.ROOT, Path(tempfile.mkdtemp())              # the machine's own .env must not decide a test
    try:
        for part in (known_rules, failures, series_sources, markets, filings):
            part()
    finally:
        x.ROOT = keep
    wiring()
    print(f"\n  {len(FAILED)} FAILED" if FAILED else "\n  ALL PASS")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
