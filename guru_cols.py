"""
What famous investors hold, from their quarterly 13F filings, as columns a rule can read (Stage AQ11). Names start with `guru_`.

    guru_holders   how many of the MANAGERS below held the stock in their latest filing
    guru_top       the largest share of one manager's book that it is
    guru_new       days since a filing first showed it in the book of a manager who did not hold it the quarter before

A filing counts from the day AFTER its filing date (up to 45 days after the quarter it describes) until the manager's next one, or for
STALE days. Options and bonds are left out. A stock nobody on the list holds reads as unknown.
MANAGERS was fixed before any result: stock pickers with books of their own who were widely written about by 2013. They are remembered
because they did well, so results before 2013 read too high. Filings are XML since mid-2013 and typed tables before.
A CUSIP becomes a company by its name, looked up in EDGAR's own list of who filed annual reports, dead companies included.

    ./venv/bin/python guru_cols.py --load              # every 13F of these managers in the quarterly indexes; resumable
    ./venv/bin/python guru_cols.py --daily --days 7    # nightly
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import datetime as dt
import html
import logging
import re
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

log = logging.getLogger("guru_cols")
PREFIX = "guru_"
COLS = ["guru_holders", "guru_top", "guru_new"]
STALE, LOOK, SLACK = 135, 400, 400          # days a filing stands; days a new position is remembered; days a ticker reaches past its reports
MANAGERS = {
    1067983: "Berkshire Hathaway", 1061768: "Baupost", 1336528: "Pershing Square", 1079114: "Greenlight", 1006438: "Appaloosa",
    1656456: "Appaloosa", 1040273: "Third Point", 921669: "Icahn", 1035674: "Paulson", 1029160: "Soros", 1536411: "Duquesne",
    1167483: "Tiger Global", 1061165: "Lone Pine", 1103804: "Viking", 934639: "Maverick", 1056831: "Fairholme", 949509: "Oaktree",
    1549575: "Pabrai", 1418814: "ValueAct", 1345471: "Trian", 1159159: "Jana", 898382: "Cooperman", 1138995: "Glenview",
    1062589: "Blue Ridge", 1135730: "Coatue", 807985: "Southeastern", 728014: "Ruane Cunniff", 1720792: "Ruane Cunniff",
    1358706: "Abrams", 1112520: "Akre", 1535472: "Corvex", 1517137: "Starboard", 1107310: "Eminence", 1079563: "Highfields",
    732905: "Tweedy Browne", 905567: "Yacktman", 1096343: "Markel", 1553733: "Brave Warrior", 1649339: "Scion"}
FORMS = ("10-K ", "10-K405 ", "10-KSB ", "20-F ", "40-F ")


def init(conn) -> None:
    conn.execute("CREATE TABLE IF NOT EXISTS guru_filings (manager TEXT, period TEXT, filed_date TEXT, path TEXT, positions INTEGER, "
                 "PRIMARY KEY (manager, period)) WITHOUT ROWID")
    conn.execute("CREATE TABLE IF NOT EXISTS guru_holdings (manager TEXT, period TEXT, cusip TEXT, value REAL, shares REAL, weight REAL, "
                 "PRIMARY KEY (manager, period, cusip)) WITHOUT ROWID")
    conn.execute("CREATE TABLE IF NOT EXISTS cusips (cusip TEXT PRIMARY KEY, name TEXT, cik INTEGER) WITHOUT ROWID")


# --- one filing -----------------------------------------------------------------------------------------------------------
def valid(cusip: str) -> bool:
    """The ninth character is a check digit."""
    total = 0
    for i, ch in enumerate(cusip[:8]):
        v = int(ch) if ch.isdigit() else {"*": 36, "@": 37, "#": 38}.get(ch, ord(ch) - 55)
        v *= 1 + i % 2
        total += v // 10 + v % 10
    return cusip[8].isdigit() and (10 - total % 10) % 10 == int(cusip[8])


NUM = r"\$?\s*([\d,]+)"
ROW = re.compile(r"(?<![0-9A-Z])([0-9A-Z]{5}[0-9A-Z*@#])[ -]?([0-9A-Z*@#]{2})[ -]?(\d)\s+" + NUM + r"\s+" + NUM + r"(.*)")
MORE = re.compile(r"^\s+" + NUM + r"\s+" + NUM + r"\s+(?!\S*%)(.*)")


def read(text: str) -> tuple:
    """(period, {cusip: [name, value, shares]}) of one filing."""
    m = re.search(r"CONFORMED PERIOD OF REPORT:\s*(\d{4})(\d\d)(\d\d)", text)
    period, out = "-".join(m.groups()) if m else None, {}

    def add(cusip, name, value, shares):
        x = out.setdefault(cusip, [name, 0.0, 0.0])
        x[0], x[1], x[2] = x[0] or name, x[1] + value, x[2] + shares

    def tag(block, name):
        m = re.search(rf"<(?:\w+:)?{name}>\s*(.*?)\s*</", block, re.S | re.I)
        return html.unescape(m.group(1)) if m else ""

    blocks = re.findall(r"<(?:\w+:)?infoTable>(.*?)</(?:\w+:)?infoTable>", text, re.S | re.I)
    for b in blocks:
        cusip = tag(b, "cusip").upper().zfill(9)
        if len(cusip) == 9 and not tag(b, "putCall") and tag(b, "sshPrnamtType").upper() != "PRN":
            add(cusip, tag(b, "nameOfIssuer"), float(tag(b, "value").replace(",", "") or 0), float(tag(b, "sshPrnamt").replace(",", "") or 0))
    if blocks:
        return period, out
    last = None
    for line in text.splitlines():
        m, n = ROW.search(line.upper()), MORE.match(line)
        if m and valid("".join(m.groups()[:3])):
            last = None
            if not re.search(r"\b(PUT|CALL|PRN)\b", m.group(6)):
                last = "".join(m.groups()[:3])
                add(last, re.split(r"\s{2,}", line[:m.start()].strip())[0], *(float(x.replace(",", "") or 0) for x in m.groups()[3:5]))
        elif last and n and not re.search(r"\b(PUT|CALL|PRN)\b", n.group(3).upper()):      # the same stock under another of its managers
            add(last, "", *(float(x.replace(",", "") or 0) for x in n.groups()[:2]))
        elif line.strip():
            last = None
    return period, out


def store(conn, cik: int, filed: str, path: str, text: str) -> int:
    period, rows = read(text)
    total = sum(v for _, v, _ in rows.values())
    if not period or period > filed:
        return 0
    if conn.execute("SELECT 1 FROM guru_filings WHERE manager=? AND period=? AND path<>?", (MANAGERS[cik], period, path)).fetchone():
        return 0                                                # the first filing for a quarter is the one that was read then
    conn.execute("INSERT OR REPLACE INTO guru_filings VALUES (?,?,?,?,?)", (MANAGERS[cik], period, filed, path, len(rows)))
    conn.executemany("INSERT OR REPLACE INTO guru_holdings VALUES (?,?,?,?,?,?)",
                     [(MANAGERS[cik], period, c, v, s, v / total if total else None) for c, (_, v, s) in rows.items()])
    conn.executemany("INSERT INTO cusips VALUES (?,?,NULL) ON CONFLICT(cusip) DO UPDATE SET name=excluded.name WHERE length(excluded.name)>length(name)",
                     [(c, n) for c, (n, _, _) in rows.items()])
    conn.commit()
    return len(rows)


def listed(text: str) -> list:
    """(manager's cik, filing date, path) of the wanted filings in one form index."""
    out = []
    for line in text.splitlines():
        p = line.split()
        if line.startswith("13F-HR ") and len(p) > 4 and p[-3].isdigit() and int(p[-3]) in MANAGERS:
            d = p[-2].replace("-", "")
            out.append((int(p[-3]), f"{d[:4]}-{d[4:6]}-{d[6:]}", p[-1]))
    return out


def _get(path: str) -> str:
    import edgar_registry
    import requests
    r = requests.get("https://www.sec.gov/Archives/" + path, headers={"User-Agent": edgar_registry.UA}, timeout=60)
    time.sleep(0.2)
    r.raise_for_status()
    return r.text


def load(conn, texts, get=None) -> int:
    init(conn)
    get = get or _get
    have = {r[0] for r in conn.execute("SELECT path FROM guru_filings")}
    todo = sorted({x for t in texts for x in listed(t) if x[2] not in have}, key=lambda x: x[1])
    n = 0
    for i, (cik, filed, path) in enumerate(todo, 1):
        try:
            n += store(conn, cik, filed, path, get(path)) > 0
        except OSError as e:
            log.info(f"{path}: {type(e).__name__}")
        if i % 200 == 0:
            log.info(f"{i:,} of {len(todo):,} filings, to {filed}")
    return n


# --- which company a CUSIP is ---------------------------------------------------------------------------------------------
DROP = set("INC INCORPORATED CORP CORPORATION CO COMPANY COS COMPANIES LTD LIMITED PLC LP LLC SA NV AG SE THE NEW DEL DE COM CL CLASS A B C "
           "AND OF N V S L P TR TRUST ADR SPONSORED SHS ORD MD NJ NY PA OH VA MN WI TX CA GA IN NC FL MA NEV NV CDA".split())


def words(name: str) -> tuple:
    x = re.sub(r"/.*?(/|$)", " ", name.upper().replace("&", " "))
    x = re.sub(r"[.']", "", x)
    w = [t for t in re.sub(r"[^A-Z0-9]+", " ", x).split()]
    return tuple(t for i, t in enumerate(w) if t not in DROP) or tuple(w)


def short_for(a: str, b: str) -> bool:
    """`a` abbreviates `b`: the same first letter, and the rest of it in order (MACHS for MACHINES, BK for BANK)."""
    it = iter(b)
    return a[:1] == b[:1] and all(ch in it for ch in a)


def companies(folder="data/edgar") -> dict:
    """{cik: {name words: [first, last annual report]}} from the quarterly form indexes."""
    out = {}
    for f in sorted(Path(folder).glob("form_*.idx")):
        with open(f, encoding="latin-1") as fh:
            for line in fh:
                if line.startswith(FORMS):
                    p = line.split()
                    if len(p) > 4 and p[-3].isdigit():
                        x = out.setdefault(int(p[-3]), {}).setdefault(words(" ".join(p[1:-3])), [p[-2], p[-2]])
                        x[1] = p[-2]
    return out


def match(name: str, first: str, last: str, exact: dict, by_letter: dict):
    """The one company with this name that filed annual reports around the time it was held; None when it is not clear."""
    def around(span):
        far = lambda d, n: (dt.date.fromisoformat(d) + dt.timedelta(days=n)).isoformat()     # noqa: E731
        return span[0] <= far(last, 500) and span[1] >= far(first, -500)
    w = words(name)
    if not w:
        return None
    hit = {cik for cik, span in exact.get(w, ()) if around(span)}
    if not hit:
        cut = len(name) >= 26                                   # typed tables cut long names off
        hit = {cik for full, cik, span in by_letter.get(w[0][0], ())
               if (len(full) == len(w) or cut and len(full) > len(w)) and all(short_for(a, b) for a, b in zip(w, full)) and around(span)}
    return hit.pop() if len(hit) == 1 else None


def name_companies(conn, folder="data/edgar") -> tuple:
    """Fill cusips.cik where it is unknown. Returns (known, all)."""
    rows = conn.execute("SELECT c.cusip, c.name, MIN(h.period), MAX(h.period) FROM cusips c JOIN guru_holdings h USING (cusip) "
                        "WHERE c.cik IS NULL GROUP BY c.cusip").fetchall()
    if rows:
        exact, by_letter = {}, {}
        for cik, names in companies(folder).items():
            for w, span in names.items():
                exact.setdefault(w, []).append((cik, span))
                by_letter.setdefault(w[0][0] if w else "", []).append((w, cik, span))
        got = [(match(n, a, b, exact, by_letter), c) for c, n, a, b in rows]
        conn.executemany("UPDATE cusips SET cik=? WHERE cusip=?", [x for x in got if x[0]])
        conn.commit()
    return tuple(conn.execute("SELECT COUNT(cik), COUNT(*) FROM cusips").fetchone())


def daily(conn, days: int = 7, get=None, today: dt.date | None = None) -> int:
    import edgar_financials as ef
    get, texts = get or ef.get_text, []
    for i in range(days, -1, -1):
        d = (today or dt.date.today()) - dt.timedelta(days=i)
        if d.weekday() < 5:
            try:
                texts.append(get(ef._index_url(d.isoformat())) or "")
            except OSError as e:                                # a holiday or an index not out yet
                log.info(f"{d}: {type(e).__name__}")
    n = load(conn, texts)
    if n:
        name_companies(conn)
    return n


def owners(conn, names, cik: dict | None = None) -> dict:
    """{name: [(company number, first day, last day)]}: a ticker is a company's from its first report to its last, with SLACK days either side.
    `cik`: company numbers when the names are not tickers (the dead companies)."""
    if cik is not None:
        return {n: [(cik[n], -10**9, 10**9)] for n in names if cik.get(n) is not None}
    num = lambda s, n: int(np.datetime64(str(s)[:10], "D").astype("int64")) + n                        # noqa: E731
    out = {}
    for t, c, a, b in conn.execute("SELECT ticker, cik, MIN(first_tradeable), MAX(first_tradeable) FROM sec_filings "
                                   "WHERE ticker IS NOT NULL AND first_tradeable IS NOT NULL GROUP BY ticker, cik"):
        out.setdefault(t, []).append((c, num(a, -SLACK), num(b, SLACK)))
    return out


# --- on a panel -----------------------------------------------------------------------------------------------------------
_SEEN = {}


def spans(conn) -> pd.DataFrame:
    """One row per company and filing: cik, first and last day it can be read, share of the book, new in it or not."""
    init(conn)
    stamp = (id(conn), *conn.execute("SELECT COUNT(*), MAX(filed_date) FROM guru_filings").fetchone(),
             *conn.execute("SELECT COUNT(cik) FROM cusips").fetchone())
    if stamp in _SEEN:
        return _SEEN[stamp]
    f = pd.read_sql_query("SELECT manager, period, filed_date FROM guru_filings WHERE positions>0 ORDER BY manager, period", conn)
    h = pd.read_sql_query("SELECT h.manager, h.period, c.cik, SUM(h.weight) AS weight FROM guru_holdings h JOIN cusips c USING (cusip) "
                          "WHERE c.cik IS NOT NULL AND h.weight>0 GROUP BY 1, 2, 3", conn)
    day = lambda s: pd.to_datetime(s).to_numpy().astype("datetime64[D]").astype("int64")              # noqa: E731
    f["a"], f["q"] = day(f["filed_date"]) + 1, day(f["period"])
    f["n"] = f.groupby("manager").cumcount()
    after = f.groupby("manager")["a"].shift(-1)
    f["b"] = np.minimum(after.fillna(1e9), f["a"] + STALE).astype("int64")
    f["follows"] = f["q"] - f.groupby("manager")["q"].shift(1) <= 100
    h = h.merge(f[["manager", "period", "n", "a", "b", "follows"]], on=["manager", "period"])
    before = pd.MultiIndex.from_arrays([h["manager"], h["cik"], h["n"] + 1])
    h["new"] = ~pd.MultiIndex.from_arrays([h["manager"], h["cik"], h["n"]]).isin(before) & h["follows"].astype(bool)
    h = h[h["b"] > h["a"]].reset_index(drop=True)
    _SEEN.clear()
    _SEEN[stamp] = h
    return h


def attach(conn, df: pd.DataFrame, cols, cik: dict | None = None) -> pd.DataFrame:
    """Add `guru_` columns to a (ticker, date) frame. `cik`: as in `owners`."""
    cols = sorted(c for c in cols if c.startswith(PREFIX))
    unknown = [c for c in cols if c not in COLS]
    if unknown:
        raise KeyError(f"no 13F column {unknown}")
    got = {c: np.full(len(df), np.nan, dtype="float32") for c in cols}
    if df.empty or not cols:
        return df.assign(**got)
    h = spans(conn)
    code, names = pd.factorize(df["ticker"].astype(str))
    day = pd.to_datetime(df["date"]).to_numpy().astype("datetime64[D]").astype("int64")
    own = owners(conn, names, cik)
    held = {c: g for c, g in h.groupby("cik")}
    rows = pd.Series(np.arange(len(df))).groupby(code).indices
    for i, n in enumerate(names):
        for c, lo, hi in own.get(n, ()):
            g = held.get(c)
            if g is None:
                continue
            r = rows[i]
            d = day[r]
            keep = (d >= lo) & (d <= hi)
            r, d = r[keep], d[keep]
            if not len(r):
                continue
            a, b, w = g["a"].to_numpy(), g["b"].to_numpy(), g["weight"].to_numpy()
            u, back = np.unique(d, return_inverse=True)
            on = (u[:, None] >= a) & (u[:, None] < b)
            k = on.sum(axis=1)
            if "guru_holders" in got:
                got["guru_holders"][r] = np.where(k > 0, k, np.nan)[back]
            if "guru_top" in got:
                got["guru_top"][r] = np.where(k > 0, np.where(on, w, 0).max(axis=1), np.nan)[back]
            new = np.sort(a[g["new"].to_numpy(bool)])
            if "guru_new" in got and len(new):
                j = np.searchsorted(new, u, side="right") - 1
                since = np.where(j >= 0, u - new[np.maximum(j, 0)], np.nan)
                got["guru_new"][r] = np.where(since <= LOOK, since, np.nan)[back]
    return df.assign(**got)


def main(argv=None) -> int:
    import storage
    from universe import load_config
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--load", action="store_true")
    ap.add_argument("--daily", action="store_true")
    ap.add_argument("--days", type=int, default=7)
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    conn = storage.connect(load_config()["database"]["market_data_path"])
    init(conn)
    if a.load:
        n = load(conn, (f.read_text(encoding="latin-1") for f in sorted(Path("data/edgar").glob("form_*.idx"))))
        known, every = name_companies(conn)
        log.info(f"{n:,} new filings; {known:,} of {every:,} CUSIPs are a company we can name")
    if a.daily:
        log.info(f"{daily(conn, a.days):,} new 13F filings")
    print("{:,} filings of {} managers, {} to {}".format(*conn.execute("SELECT COUNT(*), COUNT(DISTINCT manager), MIN(filed_date), MAX(filed_date) "
                                                                       "FROM guru_filings").fetchone()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
