"""
Stage AO: one loader per outside source. Each takes an external_data.Run and returns the rows it added or replaced; it
raises Skipped when it cannot run yet and SourceError when the source fails. What to ask for is in config.yaml
`external_data`; the store, the point-in-time rule and the command line are in external_data.py.

An answer with nothing in it is a failure wherever something was asked for by name, so a renamed series is noticed.
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import calendar
import csv
import io
import json
import re
import tempfile
import zipfile
from datetime import date, datetime, timezone

from external_data import Run, Skipped, SourceError, key, need, number, plus, prices, snapshot, store


def _all_there(source: str, asked: list, got: set) -> None:
    missing = [str(a) for a in asked if a not in got]
    if missing:
        raise SourceError(f"{source}: nothing for {', '.join(missing)}")


def _month_end(year: int, month: int) -> str:
    return date(year, month, calendar.monthrange(year, month)[1]).isoformat()


def _period_end(p: str) -> str:
    """The last day of 2024, 2024-05, 2024M05, 2024Q2 or 2024-Q2; a full date stays."""
    if re.fullmatch(r"\d{4}-\d\d-\d\d", p):
        return p
    if m := re.fullmatch(r"(\d{4})-?Q([1-4])", p):
        return _month_end(int(m[1]), 3 * int(m[2]))
    if m := re.fullmatch(r"(\d{4})[-M](\d\d)", p):
        return _month_end(int(m[1]), int(m[2]))
    if re.fullmatch(r"\d{4}", p):
        return f"{p}-12-31"
    raise SourceError(f"a period this loader does not know: {p[:20]}")


def _day(unix) -> str:
    return datetime.fromtimestamp(int(unix), timezone.utc).date().isoformat()


# --- wave 1: no key -----------------------------------------------------------------------------------------------------
COT_FIELDS = {"open_interest": "open_interest_all", "spec_long": "noncomm_positions_long_all",
              "spec_short": "noncomm_positions_short_all", "comm_long": "comm_positions_long_all",
              "comm_short": "comm_positions_short_all"}


def cftc(run: Run) -> int:
    """Weekly futures positions (legacy report, futures only): Tuesday's positions, published on Friday."""
    c = run.cfg["cftc"]
    codes = {str(v): k for k, v in c["contracts"].items()}
    where = ("cftc_contract_market_code in (" + ",".join(f"'{x}'" for x in codes)
             + f") and report_date_as_yyyy_mm_dd >= '{run.since(60)}'")
    rows, seen, off = [], set(), 0
    while True:
        page = run.web.json("https://publicreporting.cftc.gov/resource/6dca-aqww.json", params={
            "$where": where, "$order": "report_date_as_yyyy_mm_dd,cftc_contract_market_code", "$limit": 5000, "$offset": off})
        for r in page:
            name = codes[r["cftc_contract_market_code"].strip()]
            seen.add(name)
            rows += [(f"{name}:{f}", r["report_date_as_yyyy_mm_dd"][:10], r.get(col)) for f, col in COT_FIELDS.items()]
        off += len(page)
        if len(page) < 5000:
            break
    n = store(run, "cftc", rows, c["lag_days"])
    _all_there("cftc", list(codes.values()), seen)
    return n


def treasury(run: Run) -> int:
    """US Treasury Fiscal Data: the debt each day, the average rate paid on it, and auction results."""
    c = run.cfg["treasury"]
    base = "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/"

    def pages(path: str, field: str, days: int):
        page = 1
        while True:
            a = run.web.json(base + path, params={"filter": f"{field}:gte:{run.since(days)}", "sort": field,
                                                  "page[size]": 10000, "page[number]": page})
            yield from a["data"]
            if page >= int(a["meta"]["total-pages"]):
                return
            page += 1

    debt = [r for r in pages("v2/accounting/od/debt_to_penny", "record_date", 30)]
    n = store(run, "treasury", [(f"debt:{k}", r["record_date"], r[f]) for r in debt for k, f in
                                (("total", "tot_pub_debt_out_amt"), ("public", "debt_held_public_amt"))], c["debt_lag_days"])
    rate = [r for r in pages("v2/accounting/od/avg_interest_rates", "record_date", 120)]
    n += store(run, "treasury", [(f"avg_rate:{r['security_type_desc']}:{r['security_desc']}", r["record_date"],
                                  r["avg_interest_rate_amt"]) for r in rate], c["rate_lag_days"])
    auc = [r for r in pages("v1/accounting/od/auctions_query", "auction_date", 30) if r["auction_date"] < run.today]
    n += store(run, "treasury", [(f"auction:{r['security_type']}:{r['security_term']}:{f}", r["auction_date"], r.get(f))
                                 for r in auc for f in ("high_yield", "bid_to_cover_ratio")], 1)
    _all_there("treasury", ["debt", "average rate"], {k for k, v in (("debt", debt), ("average rate", rate)) if v})
    return n


def _sec(run: Run) -> dict:
    """The SEC wants a name and an address to write to. The owner sets it; it is never in the code."""
    return {"User-Agent": need("SEC_CONTACT"), "Accept-Encoding": "gzip, deflate"}


def edgar_text(run: Run) -> int:
    """Filings that contain a phrase. A mention, not a finding: most "material weakness" hits say there was none."""
    c, h, n = run.cfg["edgar_text"], _sec(run), 0
    day = max(str(c["start"]), run.since(10))
    days = []
    while day < run.today:
        if date.fromisoformat(day).weekday() < 5:
            days.append(day)
        day = plus(day, 1)
    if run.cfg.get("probe"):
        days = days[-2:]
    for d in days:
        for p in c["phrases"]:
            part, off, got = f"{p}|{d}", 0, {}
            if run.done("edgar_text", part) and d < plus(run.today, -5):
                continue
            while True:
                a = run.web.json("https://efts.sec.gov/LATEST/search-index", headers=h, params={
                    "q": f'"{p}"', "forms": ",".join(c["forms"]), "dateRange": "custom", "startdt": d, "enddt": d, "from": off})
                hits = a["hits"]["hits"]
                for x in hits:
                    s = x["_source"]
                    for cik, name in zip(s["ciks"], s["display_names"]):
                        got[(s["adsh"], int(cik))] = (s.get("form"), s["file_date"], name)
                off += len(hits)
                total = int(a["hits"]["total"]["value"])
                if not hits or off >= total:
                    break
                if off >= 10000:
                    raise SourceError("edgar_text: over 10,000 hits in one day, narrow the phrase or the forms")
            run.conn.executemany("INSERT INTO filing_phrases VALUES (?,?,?,?,?,?,?) ON CONFLICT DO NOTHING",
                                 [(p, acc, cik, form, filed, plus(filed, 1), name)
                                  for (acc, cik), (form, filed, name) in got.items()])
            run.mark("edgar_text", part, len(got))
            n += len(got)
    return n


F13_PAGE = "https://www.sec.gov/data-research/sec-markets-data/form-13f-data-sets"


def f13_window_end(name: str) -> str:
    """The last filing day a data set covers, from its file name (2023q4_form13f.zip, 01jun2025-31aug2025_form13f.zip)."""
    if m := re.match(r"(\d{4})q([1-4])_", name):
        return _month_end(int(m[1]), 3 * int(m[2]))
    if m := re.match(r"\d\d[a-z]{3}\d{4}-(\d\d[a-z]{3}\d{4})_", name):
        return datetime.strptime(m[1], "%d%b%Y").date().isoformat()
    raise SourceError(f"13F: a file name this loader does not know: {name[:40]}")


def f13_read(z: zipfile.ZipFile):
    """One row per CUSIP for the quarter the data set is about: how many managers hold it, shares and dollars.
    First reports only (13F-HR): an amendment repeats or adds to one. Shares only: no options, no bonds."""
    import pandas as pd
    names = {n.rsplit("/", 1)[-1].upper(): n for n in z.namelist()}
    with z.open(names["SUBMISSION.TSV"]) as f:
        sub = pd.read_csv(f, sep="\t", dtype=str)
    sub = sub[sub["SUBMISSIONTYPE"] == "13F-HR"].copy()
    sub["period"] = pd.to_datetime(sub["PERIODOFREPORT"], format="%d-%b-%Y")
    period = sub["period"].mode().iloc[0]                       # late reports for older quarters are left out
    sub = sub[sub["period"] == period]
    # Dollars from 2023-01-03; thousands of dollars before.
    scale = (pd.to_datetime(sub["FILING_DATE"], format="%d-%b-%Y") < "2023-01-03").map({True: 1000.0, False: 1.0})
    scale.index = sub["ACCESSION_NUMBER"]
    parts = []
    with z.open(names["INFOTABLE.TSV"]) as f:
        for ch in pd.read_csv(f, sep="\t", dtype=str, chunksize=500_000, quoting=csv.QUOTE_NONE, usecols=[
                "ACCESSION_NUMBER", "NAMEOFISSUER", "CUSIP", "VALUE", "SSHPRNAMT", "SSHPRNAMTTYPE", "PUTCALL"]):
            ch = ch[ch["ACCESSION_NUMBER"].isin(scale.index) & (ch["SSHPRNAMTTYPE"] == "SH") & ch["PUTCALL"].isna()].copy()
            ch["cusip"] = ch["CUSIP"].str.strip().str.upper().str.zfill(9)
            ch["value"] = pd.to_numeric(ch["VALUE"], errors="coerce") * ch["ACCESSION_NUMBER"].map(scale)
            ch["shares"] = pd.to_numeric(ch["SSHPRNAMT"], errors="coerce")
            parts.append(ch.groupby(["cusip", "ACCESSION_NUMBER"]).agg(
                issuer=("NAMEOFISSUER", "first"), value=("value", "sum"), shares=("shares", "sum")).reset_index())
    a = pd.concat(parts, ignore_index=True)
    out = a.groupby("cusip").agg(issuer=("issuer", "first"), holders=("ACCESSION_NUMBER", "nunique"),
                                 shares=("shares", "sum"), value=("value", "sum")).reset_index()
    return period.strftime("%Y-%m-%d"), out[out["shares"] > 0]


def sec_13f(run: Run) -> int:
    """The SEC's quarterly 13F files. Known from when the file is out, not from the quarter end or the first filings."""
    h, n = _sec(run), 0
    html = run.web.get(F13_PAGE, headers=h).text
    links = {x.rsplit("/", 1)[-1].lower(): x for x in re.findall(r'href="([^"]+_form13f\.zip)"', html, re.I)}
    if not links:
        raise SourceError("13F: no data sets on the SEC's page")
    todo = sorted(links, key=f13_window_end)
    if run.cfg.get("probe"):
        return len(todo)
    if not run.full:
        todo = todo[-2:]
    for name in todo:
        if run.done("sec_13f", name):
            continue
        url = links[name] if links[name].startswith("http") else "https://www.sec.gov" + links[name]
        with tempfile.TemporaryFile() as tmp:
            for block in run.web.get(url, headers=h, stream=True).iter_content(1 << 20):
                tmp.write(block)
            with zipfile.ZipFile(tmp) as z:
                period, df = f13_read(z)
        known = plus(f13_window_end(name), run.cfg["sec_13f"]["lag_days"])
        run.conn.executemany(
            "INSERT INTO f13_quarter VALUES (?,?,?,?,?,?,?) ON CONFLICT (period, cusip) DO NOTHING",
            [(period, r.cusip, known, r.issuer, int(r.holders), float(r.shares), float(r.value)) for r in df.itertuples()])
        run.mark("sec_13f", name, len(df))
        n += len(df)
    return n


def openfigi(run: Run) -> int:
    """13F CUSIPs to tickers, the widest-held first. Today's ticker: check a dead company's own dates before using it."""
    k = key("OPENFIGI_API_KEY")
    per, calls = (100, run.cfg["openfigi"]["calls_with_key"]) if k else (10, run.cfg["openfigi"]["calls_without_key"])
    todo = [r[0] for r in run.conn.execute(
        "SELECT f.cusip FROM f13_quarter f LEFT JOIN cusip_map m ON m.cusip=f.cusip WHERE m.cusip IS NULL "
        "GROUP BY f.cusip ORDER BY MAX(f.holders) DESC LIMIT ?", (per * calls,))]
    if not todo:
        raise Skipped("no unmapped CUSIPs")
    n, slow = 0, run.web.pause
    run.web.pause = 0.3 if k else 2.6                           # 25 calls in 6 seconds with a key, 25 a minute without
    try:
        for i in range(0, len(todo), per):
            ids = todo[i:i + per]
            ans = run.web.json("https://api.openfigi.com/v3/mapping", headers={"X-OPENFIGI-APIKEY": k} if k else None,
                               body=[{"idType": "ID_CUSIP", "idValue": c, "exchCode": "US"} for c in ids])
            if len(ans) != len(ids):
                raise SourceError("openfigi: answers do not match the questions")
            rows = []
            for c, a in zip(ids, ans):
                d = (a.get("data") or [{}])[0]                  # no match: stored with no ticker, so it is not asked again
                rows.append((c, (d.get("ticker") or "").replace("/", "-") or None, d.get("figi"), d.get("name"),
                             d.get("securityType"), run.at))
            run.conn.executemany("INSERT INTO cusip_map VALUES (?,?,?,?,?,?) ON CONFLICT (cusip) DO NOTHING", rows)
            run.conn.commit()
            n += len(rows)
    finally:
        run.web.pause = slow
    return n


# --- wave 2: a free key (BLS runs without one, on a smaller allowance) -----------------------------------------------------
def bls(run: Run) -> int:
    c, k = run.cfg["bls"], key("BLS_API_KEY")
    span, y1 = (20 if k else 10), int(run.today[:4])
    y0 = int(run.since(400)[:4])
    ids, rows, seen = list(c["series"]), [], set()
    for a in range(y0, y1 + 1, span):
        body = {"seriesid": ids, "startyear": str(a), "endyear": str(min(a + span - 1, y1))}
        if k:
            body["registrationkey"] = k
        r = run.web.json(f"https://api.bls.gov/publicAPI/{'v2' if k else 'v1'}/timeseries/data/", body=body)
        if r.get("status") != "REQUEST_SUCCEEDED":
            raise SourceError("bls: " + str(r.get("status")))
        for s in r["Results"]["series"]:
            for x in s["data"]:
                if re.fullmatch(r"M(0[1-9]|1[0-2])", x["period"]):              # M13 is the year's average
                    rows.append((s["seriesID"], _month_end(int(x["year"]), int(x["period"][1:])), x["value"]))
                    seen.add(s["seriesID"])
    n = store(run, "bls", rows, c["lag_days"])
    _all_there("bls", ids, seen)
    return n


def bea(run: Run) -> int:
    c, k, rows, seen, asked = run.cfg["bea"], need("BEA_API_KEY"), [], set(), []
    for t in c["tables"]:
        a = run.web.json("https://apps.bea.gov/api/data", params={
            "UserID": k, "method": "GetData", "datasetname": "NIPA", "TableName": t["table"], "Frequency": t["frequency"],
            "Year": "ALL" if run.full else ",".join(str(int(run.today[:4]) - i) for i in range(3)), "ResultFormat": "JSON"})["BEAAPI"]
        res = a.get("Results") or {}
        if a.get("Error") or not isinstance(res, dict) or res.get("Error"):
            raise SourceError(f"bea: refused {t['table']}")
        asked += t["codes"]
        for r in res["Data"]:
            if r["SeriesCode"] in t["codes"]:
                seen.add(r["SeriesCode"])
                rows.append((f"{t['table']}:{r['SeriesCode']}", _period_end(r["TimePeriod"]), r["DataValue"]))
    n = store(run, "bea", rows, c["lag_days"])
    _all_there("bea", asked, seen)
    return n


def eia(run: Run) -> int:
    c, k, n = run.cfg["eia"], need("EIA_API_KEY"), 0
    for s in c["series"]:
        rows = []
        while True:
            a = run.web.json(f"https://api.eia.gov/v2/{s['route']}/data/", params=[
                ("api_key", k), ("frequency", s["frequency"]), ("data[0]", "value"), ("facets[series][]", s["id"]),
                ("start", run.since(60)), ("sort[0][column]", "period"), ("sort[0][direction]", "asc"),
                ("offset", len(rows)), ("length", 5000)])["response"]
            page = [(s["id"], _period_end(r["period"]), r["value"]) for r in a["data"]]
            rows += page
            if len(page) < 5000:
                break
        n += store(run, "eia", rows, s["lag_days"])
        _all_there("eia", [s["id"]], {r[0] for r in rows})
    return n


def finnhub(run: Run) -> int:
    """The earnings calendar with its estimates as they stood each day, and headlines for the tickers named."""
    c, h = run.cfg["finnhub"], {"X-Finnhub-Token": need("FINNHUB_API_KEY")}
    cal = run.web.json("https://finnhub.io/api/v1/calendar/earnings", headers=h, params={
        "from": plus(run.today, -c["days_back"]), "to": plus(run.today, c["days_ahead"])})["earningsCalendar"]
    n = 0
    for r in cal:
        if not (r.get("symbol") and r.get("year") and r.get("quarter")):
            continue
        k = ("finnhub", r["symbol"].replace(".", "-"), int(r["year"]), int(r["quarter"]))
        v = (r.get("date"), r.get("hour"), *(number(r.get(f)) for f in
             ("epsEstimate", "epsActual", "revenueEstimate", "revenueActual")))
        old = run.conn.execute("SELECT date, hour, eps_estimate, eps_actual, revenue_estimate, revenue_actual FROM ext_earnings "
                               "WHERE source=? AND ticker=? AND year=? AND quarter=? ORDER BY known_at DESC LIMIT 1", k).fetchone()
        if old is None or tuple(old) != v:
            run.conn.execute("INSERT OR REPLACE INTO ext_earnings VALUES (?,?,?,?,?,?,?,?,?,?,?)", (*k, run.today, *v))
            n += 1
    run.conn.commit()
    run.web.pause = max(run.web.pause, 1.1)                      # 60 calls a minute
    for t in c["news_tickers"]:
        news = run.web.json("https://finnhub.io/api/v1/company-news", headers=h, params={
            "symbol": t, "from": plus(run.today, -5), "to": run.today})
        run.conn.executemany("INSERT INTO ext_news VALUES (?,?,?,?,?,?) ON CONFLICT DO NOTHING", [
            ("finnhub", str(x["id"]), t, datetime.fromtimestamp(x["datetime"], timezone.utc).isoformat(), x["headline"], x.get("url"))
            for x in news])
        run.conn.commit()
        n += len(news)
    return n


def tiingo(run: Run) -> int:
    h, n = {"Authorization": "Token " + need("TIINGO_API_KEY")}, 0
    for t in run.cfg["check_tickers"]:
        a = run.web.json(f"https://api.tiingo.com/tiingo/daily/{t.lower()}/prices", headers=h, params={"startDate": run.since(10)})
        n += prices(run, "tiingo", [(t, r["date"][:10], r["close"], r["adjClose"], r["volume"]) for r in a])
    return n


def stooq(run: Run) -> int:
    """Daily prices to check ours against. The key comes from the site's own form, filled in by a person."""
    k, n = need("STOOQ_API_KEY"), 0
    for t in run.cfg["check_tickers"]:
        text = run.web.get("https://stooq.com/q/d/l/", params={
            "s": t.lower() + ".us", "i": "d", "d1": run.since(10).replace("-", ""), "d2": run.today.replace("-", ""), "apikey": k}).text
        if not text.startswith("Date,"):
            raise SourceError("stooq: no prices in the answer (the key has lapsed, or the daily allowance is used up)")
        n += prices(run, "stooq", [(t, r["Date"], r["Close"], None, r.get("Volume")) for r in csv.DictReader(io.StringIO(text))])
    return n


# --- wave 3: prediction markets (read only) and world macro -----------------------------------------------------------------
def kalshi(run: Run) -> int:
    rows = []
    for s in run.cfg["kalshi"]["series"]:
        cur = ""
        while True:
            a = run.web.json("https://api.elections.kalshi.com/trade-api/v2/markets", params={
                "series_ticker": s, "status": "open", "limit": 1000, **({"cursor": cur} if cur else {})})
            rows += [(m["ticker"], m.get("title"), m.get("last_price_dollars"), m.get("yes_bid_dollars"), m.get("yes_ask_dollars"),
                      m.get("volume_fp"), m.get("open_interest_fp"), {"event": m.get("event_ticker"), "closes": m.get("close_time")})
                     for m in a["markets"]]
            cur = a.get("cursor") or ""
            if not cur:
                break
    if not rows:
        raise SourceError("kalshi: no open market in any series asked for")
    return snapshot(run, "kalshi", rows)


def _polymarkets(run: Run) -> list:
    """The busiest open markets whose question matches the words asked for: (id, question, first outcome's token, record)."""
    c = run.cfg["polymarket"]
    words = re.compile("|".join(rf"\b{w}\b" for w in c["words"]), re.I)
    out, cur = [], None
    for _ in range(c["pages"]):
        a = run.web.json("https://gamma-api.polymarket.com/markets/keyset", params={
            "closed": "false", "order": "volumeNum", "ascending": "false", "limit": 100, **({"after_cursor": cur} if cur else {})})
        out += [m for m in a["markets"] if words.search(m.get("question") or "") and m.get("clobTokenIds")]
        cur = a.get("next_cursor")
        if not cur:
            break
    return out[:c["most"]]


def polymarket(run: Run) -> int:
    rows = []
    for m in _polymarkets(run):
        names, px = json.loads(m.get("outcomes") or "[]"), json.loads(m.get("outcomePrices") or "[]")
        rows.append((str(m["id"]), m["question"], px[0] if px else None, m.get("bestBid"), m.get("bestAsk"), m.get("volumeNum"),
                     None, {"outcome": names[0] if names else None, "ends": m.get("endDateIso"), "liquidity": m.get("liquidityNum")}))
    if not rows:
        raise SourceError("polymarket: no open market matches the words asked for")
    return snapshot(run, "polymarket", rows)


def polymarket_book(run: Run) -> int:
    """Depth within five cents of the best price, for the first outcome of the same markets."""
    rows = []
    for m in _polymarkets(run)[:run.cfg["polymarket"]["books"]]:
        b = run.web.json("https://clob.polymarket.com/book", params={"token_id": json.loads(m["clobTokenIds"])[0]})
        bids, asks = ([(float(x["price"]), float(x["size"])) for x in b.get(s) or []] for s in ("bids", "asks"))
        bid, ask = max((p for p, _ in bids), default=None), min((p for p, _ in asks), default=None)
        rows.append((str(m["id"]), m["question"], None, bid, ask, None, None, {
            "bid_usd_5c": round(sum(p * s for p, s in bids if p >= bid - 0.05), 2) if bids else 0,
            "ask_usd_5c": round(sum(p * s for p, s in asks if p <= ask + 0.05), 2) if asks else 0}))
    return snapshot(run, "polymarket_book", rows)


def ecb(run: Run) -> int:
    n = 0
    for s in run.cfg["ecb"]["series"]:
        flow, k = s["key"].split("/")
        text = run.web.get(f"https://data-api.ecb.europa.eu/service/data/{flow}/{k}", params={
            "format": "csvdata", "startPeriod": run.since(120)}).text
        rows = [(s["name"], _period_end(r["TIME_PERIOD"]), r["OBS_VALUE"]) for r in csv.DictReader(io.StringIO(text))]
        _all_there("ecb", [s["name"]], {r[0] for r in rows})
        n += store(run, "ecb", rows, s["lag_days"])
    return n


def oecd(run: Run) -> int:
    """Composite leading indicators, amplitude adjusted (100 = trend). Revised every month; 60 calls an hour."""
    c = run.cfg["oecd"]
    text = run.web.get("https://sdmx.oecd.org/public/rest/data/OECD.SDD.STES,DSD_STES@DF_CLI/.M.LI...AA...H", params={
        "startPeriod": run.since(400)[:7], "dimensionAtObservation": "AllDimensions", "format": "csvfilewithlabels"}).text
    rows = [(f"cli:{r['REF_AREA']}", _period_end(r["TIME_PERIOD"]), r["OBS_VALUE"]) for r in csv.DictReader(io.StringIO(text))
            if r["REF_AREA"] in c["areas"]]
    n = store(run, "oecd", rows, c["lag_days"])
    _all_there("oecd", [f"cli:{a}" for a in c["areas"]], {r[0] for r in rows})
    return n


def worldbank(run: Run) -> int:
    c, n = run.cfg["worldbank"], 0
    for ind in c["indicators"]:
        a = run.web.json(f"https://api.worldbank.org/v2/country/{';'.join(c['countries'])}/indicator/{ind}",
                         params={"format": "json", "per_page": 20000})
        if len(a) < 2 or not a[1]:
            raise SourceError(f"worldbank: nothing for {ind}")
        n += store(run, "worldbank", [(f"{ind}:{r['countryiso3code']}", _period_end(r["date"]), r["value"]) for r in a[1]], c["lag_days"])
    return n


# --- the publishers behind the FRED series the regime engine uses (Stage AP2; publisher_rates.py compares and switches) ------
def _us_date(s: str) -> str:
    """12/24/2026 or 2026-12-24."""
    s = s.strip()
    return s if re.fullmatch(r"\d{4}-\d\d-\d\d", s) else datetime.strptime(s, "%m/%d/%Y").date().isoformat()


def treasury_yields(run: Run) -> int:
    """The Treasury's own par yield curve, one file a year: what FRED republishes as DGS3MO, DGS10 and T10Y3M."""
    rows = []
    for y in range(int(run.since(20)[:4]), int(run.today[:4]) + 1):
        text = run.web.get("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/"
                           f"{y}/all", params={"type": "daily_treasury_yield_curve", "field_tdr_date_value": y, "page": "",
                                               "_format": "csv"}).text
        for r in csv.DictReader(io.StringIO(text)):
            d = _us_date(r["Date"])
            m3, y10 = number(r.get("3 Mo")), number(r.get("10 Yr"))
            rows += [("DGS3MO", d, m3), ("DGS10", d, y10),
                     ("T10Y3M", d, None if m3 is None or y10 is None else round(y10 - m3, 2))]
    n = store(run, "treasury_yields", rows, 1)
    _all_there("treasury_yields", ["DGS3MO", "T10Y3M"], {s for s, _, v in rows if v is not None})
    return n


def cboe(run: Run) -> int:
    """The VIX close from Cboe's own history file."""
    text = run.web.get(run.cfg["cboe"]["url"]).text
    rows = [("VIXCLS", _us_date(r["DATE"]), r["CLOSE"]) for r in csv.DictReader(io.StringIO(text))]
    rows = [r for r in rows if run.since(30) <= r[1] < run.today]
    _all_there("cboe", ["VIXCLS"], {r[0] for r in rows})
    return store(run, "cboe", rows, 1)


def nfci(run: Run) -> int:
    """The Chicago Fed's financial conditions index: weeks ending Friday, out the next Wednesday, all history revised."""
    text = run.web.get(run.cfg["nfci"]["url"]).text.lstrip("\ufeff")
    rows = []
    for r in csv.DictReader(io.StringIO(text)):
        r = {(k or "").strip().lower(): v for k, v in r.items()}
        if "nfci" not in r:
            raise SourceError("nfci: the file has no NFCI column")
        rows.append(("NFCI", _us_date(next(iter(r.values())).split(" ")[0]), r["nfci"]))
    rows = [r for r in rows if r[1] >= run.since(400)]
    _all_there("nfci", ["NFCI"], {r[0] for r in rows})
    return store(run, "nfci", rows, 7)


def claims(run: Run) -> int:
    """Initial jobless claims, seasonally adjusted, from the Labor Department's own form: weeks ending Saturday."""
    import xml.etree.ElementTree as ET
    c = run.cfg["claims"]
    text = run.web.get(c["url"], form={**c["form"], "strtdate": run.since(400)[:4], "enddate": run.today[:4]}).text
    try:
        root = ET.fromstring(text.strip().encode())
    except ET.ParseError:
        raise SourceError("claims: the answer is not the XML asked for") from None

    def plain(tag: str) -> str:
        return re.sub(r"[^a-z]", "", tag.lower())
    rows = []
    for week in root.iter():
        cells = {plain(x.tag): (x.text or "").strip() for x in week}
        day = next((v for k, v in cells.items() if k.startswith("week") and re.match(r"\d+/\d+/\d{4}|\d{4}-", v)), None)
        sa = next((v for k, v in cells.items() if "initial" in k and k.endswith("sa") and not k.endswith("nsa")), None)
        if day and sa:
            rows.append(("ICSA", _us_date(day), sa))
    _all_there("claims", ["ICSA"], {r[0] for r in rows})
    return store(run, "claims", rows, 7)


# --- wave 4: crypto. Coinbase is crypto_data.py's source already; Binance answers 451 from the US -----------------------------
def kraken(run: Run) -> int:
    n = 0
    for t, pair in run.cfg["kraken"]["pairs"].items():
        a = run.web.json("https://api.kraken.com/0/public/OHLC", params={"pair": pair, "interval": 1440})
        if a.get("error"):
            raise SourceError("kraken: " + str(a["error"][0])[:80])
        rows = next(v for k, v in a["result"].items() if k != "last")
        n += prices(run, "kraken", [(t, _day(r[0]), r[4], None, r[6]) for r in rows])
    return n


def deribit(run: Run) -> int:
    """Every listed BTC and ETH option: mark, bid and ask in coin, implied volatility, open interest."""
    n = 0
    for coin in ("BTC", "ETH"):
        a = run.web.json("https://www.deribit.com/api/v2/public/get_book_summary_by_currency", params={"currency": coin, "kind": "option"})
        n += snapshot(run, "deribit", [(r["instrument_name"], None, r.get("mark_price"), r.get("bid_price"), r.get("ask_price"),
                                        r.get("volume"), r.get("open_interest"),
                                        {"iv": r.get("mark_iv"), "underlying": r.get("underlying_price")}) for r in a["result"]])
    return n


def coingecko(run: Run) -> int:
    h, rows = {"x-cg-demo-api-key": need("COINGECKO_API_KEY")}, []
    for page in range(1, run.cfg["coingecko"]["pages"] + 1):
        a = run.web.json("https://api.coingecko.com/api/v3/coins/markets", headers=h, params={
            "vs_currency": "usd", "order": "market_cap_desc", "per_page": 250, "page": page})
        rows += [(r["id"], r.get("name"), r.get("current_price"), None, None, r.get("total_volume"), None,
                  {"symbol": r.get("symbol"), "market_cap": r.get("market_cap")}) for r in a]
    return snapshot(run, "coingecko", rows)


def defillama(run: Run) -> int:
    """Value locked, stablecoins in issue and protocol fees, by day. The unfinished day is left out."""
    tvl = [("tvl", _day(r["date"]), r["tvl"]) for r in run.web.json("https://api.llama.fi/v2/historicalChainTvl")]
    coins = [("stablecoins_usd", _day(r["date"]), (r.get("totalCirculating") or {}).get("peggedUSD"))
             for r in run.web.json("https://stablecoins.llama.fi/stablecoincharts/all")]
    fees = [("fees_usd", _day(t), v) for t, v in run.web.json("https://api.llama.fi/overview/fees", params={
        "excludeTotalDataChartBreakdown": "true"})["totalDataChart"]]
    _all_there("defillama", ["tvl", "stablecoins_usd", "fees_usd"], {r[0] for r in tvl + coins + fees})
    return store(run, "defillama", [r for r in tvl + coins + fees if r[1] < run.today], 1)


def mempool(run: Run) -> int:
    f = run.web.json("https://mempool.space/api/v1/fees/recommended")
    m = run.web.json("https://mempool.space/api/mempool")
    return store(run, "mempool", [("fee_fastest", run.today, f["fastestFee"]), ("fee_hour", run.today, f["hourFee"]),
                                  ("waiting_count", run.today, m["count"]), ("waiting_vsize", run.today, m["vsize"])], 0)


def etherscan(run: Run) -> int:
    """Network totals only: ether in issue and the gas price. No wallet is followed."""
    p = {"chainid": 1, "apikey": need("ETHERSCAN_API_KEY")}

    def ask(module: str, action: str):
        a = run.web.json("https://api.etherscan.io/v2/api", params={**p, "module": module, "action": action})
        if str(a.get("status")) != "1":
            raise SourceError(f"etherscan: {action} refused")
        return a["result"]

    return store(run, "etherscan", [("eth_supply", run.today, float(ask("stats", "ethsupply")) / 1e18),
                                    ("gas_gwei", run.today, ask("gastracker", "gasoracle")["ProposeGasPrice"])], 0)


# In build order. openfigi follows sec_13f, which gives it its CUSIPs.
SOURCES = {f.__name__: f for f in (
    cftc, treasury, edgar_text, sec_13f, openfigi, bls, bea, eia, finnhub, tiingo, stooq, kalshi, polymarket, polymarket_book,
    ecb, oecd, worldbank, treasury_yields, cboe, nfci, claims, kraken, deribit, coingecko, defillama, mempool, etherscan)}
