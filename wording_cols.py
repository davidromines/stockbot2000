"""
How much a company changed the wording of its annual report, as columns a rule can read (Stage AQ11). Names start with `txt_`.

    txt_same        cosine similarity of the words of this 10-K and the one a year before (1 = the same words as often)
    txt_overlap     the share of distinct words the two have in common
    txt_risk_same   the same cosine for the risk factors alone (Item 1A, since 2005)
    txt_words       how long the report is
    txt_growth      how much longer than a year before (natural log)
    txt_since       days since it was filed

Cohen, Malloy and Nguyen (2020, "Lazy Prices"): companies that change the wording do badly for months, those that repeat it do better.
We only buy, so the rules look for the ones that repeat it. A report counts from the day AFTER its filing date, for KEEP days.
Only the counts are stored, never the text. Exhibits are not read, so a report that points to its annual report by exhibit is short.

    ./venv/bin/python wording_cols.py --load              # every 10-K of our companies, the dead ones last; resumable, hours
    ./venv/bin/python wording_cols.py --daily --days 7    # nightly
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import datetime as dt
import html
import logging
import re
import sys
import threading
import time
from collections import Counter
from math import sqrt
from pathlib import Path

import numpy as np
import pandas as pd

import guru_cols

log = logging.getLogger("wording_cols")
PREFIX = "txt_"
COLS = ["txt_same", "txt_overlap", "txt_risk_same", "txt_words", "txt_growth", "txt_since"]
KEEP, FROM, REST = 400, "2003-01-01", 0.15       # days a report stands; the first filings read; seconds between requests
THREADS = 6                                         # reports read at the same time while loading
YEAR = (250, 500)                                # days between two reports that are a year apart


def init(conn) -> None:
    conn.execute("CREATE TABLE IF NOT EXISTS filing_wording (cik INTEGER, filed_date TEXT, path TEXT, words INTEGER, same REAL, overlap REAL, "
                 "growth REAL, risk_words INTEGER, risk_same REAL, PRIMARY KEY (cik, filed_date, path)) WITHOUT ROWID")


# --- one report -----------------------------------------------------------------------------------------------------------
INLINE = re.compile(r"</?(?:span|font|b|i|u|a|em|strong|small|sup|sub|ix:(?!header)[\w]+)\b[^>]*>", re.I)
RISK = re.compile(r"\bitem\s*1a\b\W*risk\s+factors", re.I)
NEXT = re.compile(r"\bitem\s*(?:1b|1c|2)\b", re.I)
# Every report is full of these, and they would make all of them look alike.
STOP = set("the of and to in or for by on as is are be was were with that this from at an our we us it its not any which have has had may such "
           "other these those their they will would could been than also if all no each under into upon more but".split())


def plain(text: str) -> str:
    """The first document of a submission without its markup."""
    m = re.search(r"<TEXT>", text)
    text = text[m.end() if m else 0:].split("</DOCUMENT>")[0]
    text = re.sub(r"<(ix:header|script|style)\b.*?</\1>", " ", text, flags=re.S | re.I)
    return html.unescape(re.sub(r"<[^>]*>", " ", INLINE.sub("", text))).replace("\xa0", " ")


def count(text: str) -> Counter:
    return Counter(w for w in re.findall(r"[a-z]{2,}", text.lower()) if w not in STOP)


def measure(text: str) -> tuple:
    """(words of the report, words of its risk factors: the longest stretch from an 'Item 1A Risk Factors' to the next item)."""
    text, best = plain(text), ""
    for m in RISK.finditer(text):
        end = NEXT.search(text, m.end())
        part = text[m.end():end.start() if end else m.end()]
        best = max(best, part, key=len)
    return count(text), count(best)


def cosine(a: Counter, b: Counter):
    if not a or not b:
        return None
    return sum(n * b[w] for w, n in a.items() if w in b) / sqrt(sum(n * n for n in a.values()) * sum(n * n for n in b.values()))


def compare(new: tuple, old: tuple | None) -> tuple:
    """(words, same, overlap, growth, risk words, risk same). Under 1,000 words is a cover page, and tells nothing."""
    n, risk = sum(new[0].values()), sum(new[1].values())
    if old is None or min(n, sum(old[0].values())) < 1000:
        return n, None, None, None, risk, None
    both = len(new[0].keys() & old[0].keys()) / len(new[0].keys() | old[0].keys())
    far = min(risk, sum(old[1].values())) < 300
    return n, cosine(new[0], old[0]), both, float(np.log(n / sum(old[0].values()))), risk, None if far else cosine(new[1], old[1])


_OWN, _TURN, _NEXT = threading.local(), threading.Lock(), [0.0]


def fetch(path: str) -> str:
    """The submission up to the end of its first document: the exhibits after it are most of the file."""
    import edgar_registry
    import requests
    if not hasattr(_OWN, "session"):
        _OWN.session = requests.Session()
        _OWN.session.headers.update({"User-Agent": edgar_registry.UA, "Accept-Encoding": "gzip, deflate"})
    with _TURN:                                                     # one request every REST seconds, however many threads ask
        time.sleep(max(0.0, _NEXT[0] - time.monotonic()))
        _NEXT[0] = time.monotonic() + REST
    got = b""
    with _OWN.session.get("https://www.sec.gov/Archives/" + path, stream=True, timeout=60) as r:
        r.raise_for_status()
        for part in r.iter_content(1 << 17):
            at = max(0, len(got) - 20)
            got += part
            if got.find(b"</DOCUMENT>", at) >= 0 or len(got) > 40_000_000:
                break
    return got.decode("utf-8", "replace")


# --- all of them ----------------------------------------------------------------------------------------------------------
def listed(text: str, ciks) -> list:
    """(cik, filing date, path) of the 10-Ks of `ciks` in one form index."""
    out = []
    for line in text.splitlines():
        if line.startswith(("10-K ", "10-K405 ")):
            p = line.split()
            if len(p) > 4 and p[-3].isdigit() and int(p[-3]) in ciks:
                d = p[-2].replace("-", "")
                out.append((int(p[-3]), f"{d[:4]}-{d[4:6]}-{d[6:]}", p[-1]))
    return out


def listed_now(conn) -> set:
    return {r[0] for r in conn.execute("SELECT DISTINCT cik FROM sec_filings WHERE ticker IS NOT NULL")}


def ours(conn) -> set:
    import survivorship_backtest as sbt
    out = listed_now(conn)
    try:
        out |= set(sbt.dead_ciks().values())
    except OSError:
        log.info("no list of dead companies here")
    return out


def company(todo, have: set, get) -> list:
    """The rows of one company's reports; `todo` holds its (day, path), `have` the ones already stored."""
    rows, past = [], []                                             # past: [day, path, words] of the reports before, words read when needed
    for d, path in sorted(set(todo) | have):
        day = dt.date.fromisoformat(d)
        if (d, path) in have:
            past.append([day, path, None])
            continue
        try:
            new, old = measure(get(path)), None
            for p in reversed(past):
                if YEAR[0] <= (day - p[0]).days <= YEAR[1]:
                    p[2] = p[2] or measure(get(p[1]))
                    old = p[2]
                    break
        except OSError as e:
            log.info(f"{path}: {type(e).__name__}")
            break                                                   # the rest of this company waits for the next run
        past = past[-3:] + [[day, path, new]]
        rows.append((d, path, *compare(new, old)))
    return rows


def load(conn, entries, get=None, last=(), threads: int = 1) -> int:
    """Read the reports not read yet, a company at a time and oldest first; the companies in `last` after all others. Returns how many."""
    from concurrent.futures import ThreadPoolExecutor
    init(conn)
    get, by, n = get or fetch, {}, 0
    for cik, d, path in entries:
        if d >= FROM:
            by.setdefault(cik, set()).add((d, path))
    done = {}
    for cik, d, path in conn.execute("SELECT cik, filed_date, path FROM filing_wording"):
        if cik in by:
            done.setdefault(cik, set()).add((d, path))
    todo = sorted((c for c in by if by[c] - done.get(c, set())), key=lambda c: (c in last, c))
    with ThreadPoolExecutor(threads) as pool:
        for a in range(0, len(todo), 100):
            part = todo[a:a + 100]
            for cik, rows in zip(part, pool.map(lambda c: company(by[c], done.get(c, set()), get), part)):
                conn.executemany("INSERT OR REPLACE INTO filing_wording VALUES (?,?,?,?,?,?,?,?,?)", [(cik, *r) for r in rows])
                conn.commit()
                n += len(rows)
            log.info(f"{a + len(part):,} of {len(todo):,} companies, {n:,} reports")
    return n


def daily(conn, days: int = 7, get=None, today: dt.date | None = None) -> int:
    import edgar_financials as ef
    ciks, found, get_index = ours(conn), [], get or ef.get_text
    for i in range(days, -1, -1):
        d = (today or dt.date.today()) - dt.timedelta(days=i)
        if d.weekday() < 5:
            try:
                found += listed(get_index(ef._index_url(d.isoformat())) or "", ciks)
            except OSError as e:                                        # a holiday or an index not out yet
                log.info(f"{d}: {type(e).__name__}")
    return load(conn, found, get)


def attach(conn, df: pd.DataFrame, cols, cik: dict | None = None) -> pd.DataFrame:
    """Add `txt_` columns to a (ticker, date) frame. `cik`: as in guru_cols.owners."""
    cols = sorted(c for c in cols if c.startswith(PREFIX))
    unknown = [c for c in cols if c not in COLS]
    if unknown:
        raise KeyError(f"no wording column {unknown}")
    got = {c: np.full(len(df), np.nan, dtype="float32") for c in cols}
    if df.empty or not cols:
        return df.assign(**got)
    init(conn)
    t = pd.read_sql_query("SELECT cik, filed_date, words AS txt_words, same AS txt_same, overlap AS txt_overlap, growth AS txt_growth, "
                          "risk_same AS txt_risk_same FROM filing_wording WHERE words>=1000 ORDER BY cik, filed_date, path", conn)
    t["a"] = pd.to_datetime(t["filed_date"]).to_numpy().astype("datetime64[D]").astype("int64") + 1
    code, names = pd.factorize(df["ticker"].astype(str))
    day = pd.to_datetime(df["date"]).to_numpy().astype("datetime64[D]").astype("int64")
    own, held = guru_cols.owners(conn, names, cik), {c: g for c, g in t.groupby("cik")}
    rows = pd.Series(np.arange(len(df))).groupby(code).indices
    for i, n in enumerate(names):
        for c, lo, hi in own.get(n, ()):
            g = held.get(c)
            if g is None:
                continue
            a = g["a"].to_numpy()
            r = rows[i][(day[rows[i]] >= max(lo, a[0])) & (day[rows[i]] <= hi)]
            j = np.searchsorted(a, day[r], side="right") - 1
            since = day[r] - a[j]
            r, j, since = r[since <= KEEP], j[since <= KEEP], since[since <= KEEP]
            for col in cols:
                got[col][r] = since if col == "txt_since" else g[col].to_numpy(dtype="float64")[j]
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
        ciks, found = ours(conn), []
        for f in sorted(Path("data/edgar").glob("form_*.idx")):
            if f.name[5:9] >= FROM[:4]:
                found += listed(f.read_text(encoding="latin-1"), ciks)
        log.info(f"{len(found):,} annual reports of {len({x[0] for x in found}):,} companies in the indexes")
        log.info(f"{load(conn, found, last=ciks - listed_now(conn), threads=THREADS):,} read")
    if a.daily:
        log.info(f"{daily(conn, a.days):,} new annual reports")
    print("{:,} annual reports of {:,} companies, {} to {}; {:,} compared with the year before".format(*conn.execute(
        "SELECT COUNT(*), COUNT(DISTINCT cik), MIN(filed_date), MAX(filed_date), COUNT(same) FROM filing_wording").fetchone()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
