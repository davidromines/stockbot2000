"""
What every large investor holds, from the SEC's quarterly 13F data sets, as columns a rule can read (Stage AQ11). Names start with `inst_`.

    inst_breadth    how many more of the managers hold the stock than a quarter before, in percent of the managers who filed both times
    inst_best       how many of the BEST managers with the best record so far hold it
    inst_best_new   how many of those bought it new in the quarter
    inst_quality    the average record of the managers who hold it (0 the worst, 1 the best), counted by the share of their book it is
    inst_holders    how many managers hold it

guru_cols.py follows famous names, who are famous because they did well. Here nobody is picked by hand: a manager's record at the end of
a quarter is what the stocks in their earlier filings did up to that day, so the list of the best changes every quarter and knows nothing
about later ones. Records are the mean over the last YEARS years of the book's return in the quarter after each filing date, against the
average manager, divided by how much it varied. What a stock did comes from the filings themselves (value over shares; a split shows as
everybody's shares changing at once), so companies that died are in the records too.

The SEC publishes the filings of a quarter about two months after it ends. A quarter counts from KNOWN days after its end, for STALE days,
in the history tests and live alike. Options and bonds are left out.

Files: data/edgar13f/YYYY-MM-DD.parquet (git-ignored, rebuildable): manager, issuer, shares, share of the book, price. One per quarter.

    ./run_bounded.sh ./venv/bin/python inst_cols.py --load      # every data set (55 files, 3 GB, each deleted once read); resumable
    ./run_bounded.sh ./venv/bin/python inst_cols.py --build     # records and stock columns, from the files
    ./run_bounded.sh ./venv/bin/python inst_cols.py --daily     # nightly: the next data set when it is due
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import datetime as dt
import logging
import re
import sys
import tempfile
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

import guru_cols
import sec_gate

log = logging.getLogger("inst_cols")
PREFIX = "inst_"
COLS = ["inst_breadth", "inst_best", "inst_best_new", "inst_quality", "inst_holders"]
ROOT = Path(__file__).resolve().parent
DIR = ROOT / "data" / "edgar13f"
PAGE = "https://www.sec.gov/data-research/sec-markets-data/form-13f-data-sets"
KNOWN, STALE, LATE = 65, 110, 60          # days after the quarter's end; days it stands; the latest filing that counts for it
QUARTERS, LEAST, BEST = 12, 8, 50         # a record: the last 12 quarters, at least 8 of them; the managers called the best
NAMES, BOOK = (5, 100), 1e8               # the best have 5 to 100 holdings and a book of $100M: stock pickers, not index funds
SEEN = 3                                  # managers who must hold a stock before its price judges the units of a filing
SAME = 5                                  # managers who must hold a stock in both quarters before their share counts show a split
JUMP = 10                                 # a larger change of breadth is a new CUSIP or a new listing, not a change of mind
ENDS = ("03-31", "06-30", "09-30", "12-31")
NEAR, SURE, SHARE = 0.002, 4, 0.8         # a reported price is a stock's close; quarters that prove it; of the quarters both are there


def init(conn) -> None:
    conn.execute("CREATE TABLE IF NOT EXISTS inst_issuers (issuer TEXT PRIMARY KEY, name TEXT, first TEXT, last TEXT, cik INTEGER) WITHOUT ROWID")
    conn.execute("CREATE TABLE IF NOT EXISTS inst_stocks (cik INTEGER, period TEXT, holders INTEGER, breadth REAL, best INTEGER, best_new INTEGER, "
                 "quality REAL, PRIMARY KEY (cik, period)) WITHOUT ROWID")
    conn.execute("CREATE TABLE IF NOT EXISTS inst_records (manager INTEGER, period TEXT, quarters INTEGER, mean REAL, record REAL, best INTEGER, "
                 "PRIMARY KEY (manager, period)) WITHOUT ROWID")
    conn.execute(guru_cols.PRICED)


# --- one data set ---------------------------------------------------------------------------------------------------------
def _table(z: zipfile.ZipFile, name: str, cols: list, **kw):
    member = next(i for i in z.namelist() if i.upper().endswith(name + ".TSV"))
    return pd.read_csv(z.open(member), sep="\t", usecols=cols, dtype=str, quoting=3, encoding="utf-8", encoding_errors="replace",
                       keep_default_na=False, **kw)


def filings(z: zipfile.ZipFile) -> pd.DataFrame:
    """One filing for each manager and quarter: the last full report handed in within LATE days. Added holdings alone are left out."""
    s = _table(z, "SUBMISSION", ["ACCESSION_NUMBER", "FILING_DATE", "SUBMISSIONTYPE", "CIK", "PERIODOFREPORT"])
    p = _table(z, "COVERPAGE", ["ACCESSION_NUMBER", "ISAMENDMENT", "AMENDMENTTYPE"])
    s = s[s["SUBMISSIONTYPE"].isin(["13F-HR", "13F-HR/A"])].merge(p, on="ACCESSION_NUMBER", how="left")
    s = s[~s["AMENDMENTTYPE"].fillna("").str.upper().str.startswith("NEW")]
    s["filed"] = pd.to_datetime(s["FILING_DATE"], format="%d-%b-%Y", errors="coerce")
    s["q"] = pd.to_datetime(s["PERIODOFREPORT"], format="%d-%b-%Y", errors="coerce")
    late = (s["filed"] - s["q"]).dt.days
    s = s[late.between(0, LATE) & s["q"].dt.strftime("%m-%d").isin(ENDS)]
    s = s.sort_values(["filed", "ACCESSION_NUMBER"]).drop_duplicates(["CIK", "q"], keep="last")
    return pd.DataFrame({"acc": s["ACCESSION_NUMBER"], "manager": s["CIK"].astype("int64"), "period": s["q"].dt.strftime("%Y-%m-%d")})


def holdings(z: zipfile.ZipFile, chunk: int = 400_000) -> tuple:
    """({period: rows of manager, issuer, shares, weight, price}, {issuer: {name: count}}) of one data set."""
    f = filings(z)
    parts, names = [], {}
    for x in _table(z, "INFOTABLE", ["ACCESSION_NUMBER", "NAMEOFISSUER", "CUSIP", "VALUE", "SSHPRNAMT", "SSHPRNAMTTYPE", "PUTCALL"], chunksize=chunk):
        x = x[(x["SSHPRNAMTTYPE"].str.upper() == "SH") & (x["PUTCALL"].str.strip() == "")]
        x = x.merge(f, left_on="ACCESSION_NUMBER", right_on="acc")
        cusip = x["CUSIP"].str.upper().str.strip().str.zfill(9)
        x = x.assign(issuer=cusip.str[:6], line=cusip.str[6:8], value=pd.to_numeric(x["VALUE"], errors="coerce"),
                     shares=pd.to_numeric(x["SSHPRNAMT"], errors="coerce"))
        x = x[(x["value"] > 0) & (x["shares"] > 0) & cusip.str.fullmatch(r"[0-9A-Z*@#]{9}") & (x["issuer"] != "000000")]
        for (i, n), k in x.groupby(["issuer", "NAMEOFISSUER"]).size().items():
            d = names.setdefault(i, {})
            d[n] = d.get(n, 0) + int(k)
        parts.append(x.groupby(["period", "manager", "issuer", "line"], as_index=False)[["value", "shares"]].sum())
    if not parts:
        return {}, names
    h = pd.concat(parts).groupby(["period", "manager", "issuer", "line"], as_index=False)[["value", "shares"]].sum()
    out = {}
    for period, g in h.groupby("period"):
        g, by = g.assign(price=g["value"] / g["shares"]), ["issuer", "line"]
        most = g.groupby(by)["price"].transform("median")                                          # what most managers wrote
        known = g.groupby(by)["price"].transform("size") >= SEEN
        off = (g["price"] / most)[known].groupby(g["manager"][known]).median()                     # a filing in dollars among thousands
        g["price"] /= g["manager"].map(1000.0 ** (np.log10(off) / 3).round()).fillna(1.0)
        g["price"] = g.groupby(by)["price"].transform("median")
        if g.drop_duplicates(by)["price"].median() < 1:                                            # values were in thousands before 2023
            g["price"] *= 1000
        g = g[g["price"] < 2e6].copy()                                                             # no share has cost that much
        g["value"] = g["shares"] * g["price"]                                                      # one unit for everybody
        g["weight"] = g["value"] / g.groupby("manager")["value"].transform("sum")
        out[period] = g[["manager", "issuer", "line", "shares", "weight", "price", "value"]].reset_index(drop=True)
    return out, names


def store(conn, z: zipfile.ZipFile, folder: Path = DIR) -> dict:
    """Write the quarters of one data set. Returns {period: managers}. A quarter already on file is added to, first come first kept."""
    folder.mkdir(parents=True, exist_ok=True)
    got, names = holdings(z)
    done = {}
    for period, g in got.items():
        path = folder / f"{period}.parquet"
        if path.exists():
            old = pd.read_parquet(path)
            g = pd.concat([old, g[~g["manager"].isin(old["manager"].unique())]])
        g["shares"], g["price"] = g["shares"].astype("float64"), g["price"].astype("float32")
        g["weight"], g["value"] = g["weight"].astype("float32"), g["value"].astype("float32")
        g.to_parquet(path.with_suffix(".tmp"), index=False)
        path.with_suffix(".tmp").replace(path)
        done[period] = int(g["manager"].nunique())
    if got:
        a, b = min(got), max(got)
        conn.executemany("INSERT INTO inst_issuers VALUES (?,?,?,?,NULL) ON CONFLICT(issuer) DO UPDATE SET first=MIN(first, excluded.first), "
                         "last=MAX(last, excluded.last), name=excluded.name", [(i, max(d, key=d.get), a, b) for i, d in names.items()])
        conn.commit()
    return done


# --- the files at the SEC -------------------------------------------------------------------------------------------------
def _get(url: str, to=None):
    import requests

    import edgar_registry
    r = sec_gate.ask(requests.get, url, headers={"User-Agent": edgar_registry.UA}, timeout=300, stream=to is not None)
    r.raise_for_status()
    if to is None:
        return r.text
    for block in r.iter_content(1 << 20):
        to.write(block)
    to.flush()
    return None


def links(page: str) -> list:
    """The data sets on the SEC's page, oldest first."""
    found = {m.group(1) for m in re.finditer(r'href="([^"]*?_form13f\.zip)"', page)}

    def when(u):
        n = u.rsplit("/", 1)[1]
        m = re.match(r"(\d{4})q(\d)", n)
        return (int(m.group(1)), 3 * int(m.group(2))) if m else (lambda d: (d.year, d.month))(dt.datetime.strptime(n[:9], "%d%b%Y"))
    return ["https://www.sec.gov" + u if u.startswith("/") else u for u in sorted(found, key=when)]


def load(conn, folder: Path = DIR, get=_get, newest: int | None = None) -> int:
    """Read the data sets not read yet; each file is deleted as soon as its quarters are stored."""
    init(conn)
    folder.mkdir(parents=True, exist_ok=True)
    log_file = folder / "read.txt"
    seen = set(log_file.read_text().split()) if log_file.exists() else set()
    todo = [u for u in links(get(PAGE)) if u.rsplit("/", 1)[1] not in seen]
    for u in todo[-newest:] if newest else todo:
        with tempfile.NamedTemporaryFile(dir=folder, suffix=".zip") as t:
            get(u, t)
            with zipfile.ZipFile(t.name) as z:
                done = store(conn, z, folder)
        with open(log_file, "a") as fh:
            fh.write(u.rsplit("/", 1)[1] + "\n")
        log.info(f"{u.rsplit('/', 1)[1]}: " + ", ".join(f"{p} {n:,} managers" for p, n in done.items()))
    return len(todo)


def listed(conn) -> dict:
    """{cik: {name words: [first, last report]}} of the common stocks in `symbols`, whose names carry the kind of share after them."""
    out = {}
    for name, cik, a, b in conn.execute("SELECT s.name, f.cik, MIN(f.first_tradeable), MAX(f.first_tradeable) FROM symbols s JOIN sec_filings f "
                                        "USING (ticker) WHERE s.security_type='common_stock' AND f.first_tradeable IS NOT NULL GROUP BY 1, 2"):
        w = guru_cols.words(re.split(r" - | Common S| Ordinary S| American Dep| Class [A-Z]\b", name or "")[0])
        if w:
            out.setdefault(cik, {})[w] = [a[:10], b[:10]]
    return out


def name_issuers(conn, folder="data/edgar") -> tuple:
    """Fill inst_issuers.cik: from the CUSIPs guru_cols has named, then by name among the companies that filed annual reports, then among
    the listed ones (two companies of one name, and new listings without an annual report)."""
    guru_cols.init(conn)
    conn.execute("UPDATE inst_issuers SET cik=(SELECT MAX(cik) FROM cusips WHERE substr(cusip, 1, 6)=issuer) WHERE cik IS NULL")
    for source in (guru_cols.companies(folder), listed(conn)):
        exact, by_letter = {}, {}
        for cik, names in source.items():
            for w, span in names.items():
                exact.setdefault(w, []).append((cik, span))
                by_letter.setdefault(w[0][0] if w else "", []).append((w, cik, span))
        rows = [(guru_cols.match(n, a, b, exact, by_letter), i) for i, n, a, b in
                conn.execute("SELECT issuer, name, first, last FROM inst_issuers WHERE cik IS NULL").fetchall()]
        conn.executemany("UPDATE inst_issuers SET cik=? WHERE issuer=?", [r for r in rows if r[0]])
        conn.commit()
    return tuple(conn.execute("SELECT COUNT(cik), COUNT(*) FROM inst_issuers").fetchone())


# --- records and stocks ---------------------------------------------------------------------------------------------------
def by_price(conn, folder: Path = DIR, close: pd.DataFrame | None = None) -> tuple:
    """Which stock an issuer is, from the prices its holders reported: the close of the quarter's last day, to the cent, quarter after quarter.
    Names are typed in too many ways to tell D R Horton from Hortonworks. SURE quarters need no name; fewer must share its first word and the
    first letter of the second. The company numbers of that ticker go to issuer_ciks, all of them: Disney changed its number in 2019 and
    `owners` knows the days of each. An issuer whose name led to a listed company with other prices gets cik 0 there: it is not that company.
    `close`: ticker, date, close as traded. Returns (issuers known by price, issuers whose name was wrong)."""
    import as_traded
    init(conn)
    files = {f.stem: f for f in sorted(folder.glob("????-??-??.parquet"))}
    ends = {p: conn.execute("SELECT MAX(date) FROM prices WHERE ticker='SPY' AND date BETWEEN date(?, '-6 days') AND ?", (p, p)).fetchone()[0] for p in files}
    if close is None:
        close = as_traded.closes(sorted({d for d in ends.values() if d}))
    by_day = {d: g.sort_values("close") for d, g in close[close["close"] > 0].groupby("date")}
    hits, seen, days = {}, {}, {}
    for t, d in zip(close["ticker"], close["date"]):
        days.setdefault(t, set()).add(d)
    for period, f in files.items():
        g = by_day.get(ends[period])
        if g is None:
            continue
        x = pd.read_parquet(f, columns=["issuer", "line", "price"]).groupby(["issuer", "line"])["price"].agg(["first", "size"])
        x = x[(x["size"] >= SEEN) & (x["first"] > 0)]
        c, t = g["close"].to_numpy(float), g["ticker"].to_numpy()
        lo, hi = np.searchsorted(c, x["first"] * (1 - NEAR)), np.searchsorted(c, x["first"] * (1 + NEAR), side="right")
        for key, a, b in zip(x.index, lo, hi):
            seen.setdefault(key, set()).add(ends[period])
            for k in t[a:b]:
                hits[key, k] = hits.get((key, k), 0) + 1
    rate = {}
    for (key, t), n in hits.items():
        both = len(seen[key] & days[t])
        if n >= SHARE * both:
            rate.setdefault(key[0], []).append((n, t))
    spelled = {i: guru_cols.words(n or "") for i, n in conn.execute("SELECT issuer, name FROM inst_issuers")}
    called = {t: guru_cols.words(n or "") for t, n in conn.execute("SELECT ticker, name FROM symbols")}
    same = lambda a, b: bool(a and b) and (guru_cols.short_for(a[0], b[0]) or guru_cols.short_for(b[0], a[0])) and \
        (len(a) < 2 or len(b) < 2 or a[1][0] == b[1][0])                                                         # noqa: E731
    numbers = {}
    for t, c in conn.execute("SELECT DISTINCT ticker, cik FROM sec_filings WHERE ticker IS NOT NULL"):
        numbers.setdefault(t, set()).add(c)
    found = {}
    for i, x in rate.items():
        x = [(n, same(spelled.get(i), called.get(t)), t) for n, t in x]
        x = [r for r in x if r[0] >= SURE or r[1]]
        if x:
            n, named, t = max(x, key=lambda r: (r[1], r[0], r[2]))
            if not any(r[1] and r[2] != t and r[0] == n and numbers.get(r[2]) != numbers.get(t) for r in x):
                found[i] = (t, n)
    tickers = {}
    for t, cs in numbers.items():
        for c in cs:
            tickers.setdefault(c, set()).add(t)
    quarters = {}
    for (i, _), d in seen.items():
        quarters.setdefault(i, set()).update(d)
    best = {}
    for ((i, _), t), n in hits.items():
        best[i, t] = max(best.get((i, t), 0), n)
    wrong = []
    for i, c in conn.execute("SELECT issuer, cik FROM inst_issuers WHERE cik IS NOT NULL").fetchall():
        if i in found:
            continue
        x = [(len(quarters.get(i, set()) & days[t]), best.get((i, t), 0)) for t in tickers.get(c, ()) if t in days]
        if x and max(a for a, _ in x) >= SURE and all(n < a * (1 - SHARE) for a, n in x if a):
            wrong.append(i)
    conn.execute("DELETE FROM issuer_ciks")
    conn.executemany("INSERT INTO issuer_ciks VALUES (?,?,?,?)", [(i, c, t, n) for i, (t, n) in found.items() for c in numbers.get(t, ())]
                     + [(i, 0, None, 0) for i in wrong])
    conn.commit()
    return sum(t in numbers for t, _ in found.values()), len(wrong)


def moves(a: pd.DataFrame, b: pd.DataFrame) -> pd.Series:
    """What each stock (issuer, line) did between two quarters, in the prices and share counts the managers reported."""
    pa, pb = (x.drop_duplicates(["issuer", "line"]).set_index(["issuer", "line"])["price"] for x in (a, b))
    r = (pb / pa.reindex(pb.index)).dropna()
    both = a[["manager", "issuer", "line", "shares"]].merge(b[["manager", "issuer", "line", "shares"]], on=["manager", "issuer", "line"])
    both["x"] = both["shares_y"] / both["shares_x"]
    g = both.groupby(["issuer", "line"])["x"].agg(["median", "size"]).reindex(r.index)
    split = (g["size"] >= SAME) & ((g["median"] >= 1.3) | (g["median"] <= 0.77))
    r = r.where(~split, r * g["median"]) - 1
    return r[r.between(-0.95, 3.0)]


def book_returns(a: pd.DataFrame, move: pd.Series) -> pd.Series:
    """Each manager's return in the quarter after a filing date, had the book stood still; at least half of it must be known."""
    x = a[["manager", "issuer", "line", "weight"]].join(move.rename("r"), on=["issuer", "line"]).dropna(subset=["r"])
    x["wr"] = x["weight"].astype("float64") * x["r"]
    g = x.groupby("manager")[["wr", "weight"]].sum()
    g = g[g["weight"] >= 0.5]
    return g["wr"] / g["weight"]


def records(past: pd.DataFrame) -> pd.DataFrame:
    """past: one row per manager, one column per quarter of book returns, newest last. Mean and record of those with LEAST quarters."""
    x = past.iloc[:, -QUARTERS:]
    x = x.sub(x.mean())
    n, mean, sd = x.notna().sum(axis=1), x.mean(axis=1), x.std(axis=1)
    out = pd.DataFrame({"quarters": n, "mean": mean, "record": mean / sd * np.sqrt(n)})
    return out[(n >= LEAST) & (sd > 0)]


def companies(conn) -> dict:
    """{issuer: its company number, or several}: what the prices prove, and the name for the rest."""
    out = {i: (c,) for i, c in conn.execute("SELECT issuer, cik FROM inst_issuers WHERE cik IS NOT NULL")}
    priced = {}
    for i, c in conn.execute("SELECT issuer, cik FROM issuer_ciks ORDER BY issuer, cik"):
        priced.setdefault(i, []).append(c)
    out.update({i: tuple(c for c in cs if c) for i, cs in priced.items()})
    return {i: c if len(c) > 1 else c[0] for i, c in out.items() if c}


def stocks(before: pd.DataFrame | None, now: pd.DataFrame, rec: pd.DataFrame | None, cik: dict) -> tuple:
    """(one row per company, the best managers) for one quarter. Columns with nothing to go on are left empty."""
    several = {i: c for i, c in cik.items() if isinstance(c, tuple)}
    one, extra = {i: c[0] if i in several else c for i, c in cik.items()}, [(i, c) for i, cs in several.items() for c in cs[1:]]

    def by_company(x):
        more = x.merge(pd.DataFrame(extra, columns=["issuer", "cik"]), on="issuer") if extra else None
        x = x.assign(cik=x["issuer"].map(one)).dropna(subset=["cik"])
        x = pd.concat([x, more]).astype({"cik": "int64"}) if more is not None and len(more) else x
        return x.groupby(["cik", "manager"], as_index=False)["weight"].sum()
    h = by_company(now)
    out = pd.DataFrame({"holders": h.groupby("cik").size()})
    out[["breadth", "best", "best_new", "quality"]] = np.nan
    follows = None
    if before is not None:
        follows = set(before["manager"].unique()) & set(now["manager"].unique())
        old = by_company(before)
        k0 = old[old["manager"].isin(follows)].groupby("cik").size()
        k1 = h[h["manager"].isin(follows)].groupby("cik").size()
        every = k0.index.union(k1.index)
        out["breadth"] = (100.0 * (k1.reindex(every, fill_value=0) - k0.reindex(every, fill_value=0)) / max(len(follows), 1)).reindex(out.index)
        out.loc[out["breadth"].abs() > JUMP, "breadth"] = np.nan
    best = []
    if rec is not None and len(rec):
        g = now.groupby("manager").agg(names=("issuer", "nunique"), book=("value", "sum"))
        ok = g[g["names"].between(*NAMES) & (g["book"] >= BOOK)].index
        best = rec[rec.index.isin(ok)]["record"].nlargest(BEST).index.tolist()
        mine = h[h["manager"].isin(best)]
        out["best"] = mine.groupby("cik").size().reindex(out.index, fill_value=0)
        if before is not None:
            was = pd.MultiIndex.from_frame(old[["manager", "cik"]])
            new = mine[~pd.MultiIndex.from_frame(mine[["manager", "cik"]]).isin(was) & mine["manager"].isin(follows)]
            out["best_new"] = new.groupby("cik").size().reindex(out.index, fill_value=0)
        q = h.assign(p=h["manager"].map(rec["record"].rank(pct=True))).dropna(subset=["p"])
        q["wp"] = q["weight"] * q["p"]
        s = q.groupby("cik")[["wp", "weight"]].sum()
        out["quality"] = (s["wp"] / s["weight"]).reindex(out.index)
    return out, best


def build(conn, folder: Path = DIR, least: int = 1000) -> int:
    """Records and stock columns of every quarter on file, oldest first. Returns the quarters written."""
    init(conn)
    cik = companies(conn)
    past, before, last, n = pd.DataFrame(), None, None, 0
    for path in sorted(folder.glob("????-??-??.parquet")):
        period, now = path.stem, pd.read_parquet(path)
        if now["manager"].nunique() < least:                                       # the first file holds a few late filings only
            conn.execute("DELETE FROM inst_stocks WHERE period=?", (period,))
            conn.execute("DELETE FROM inst_records WHERE period=?", (period,))
            conn.commit()
            continue
        gap = last is not None and (pd.Timestamp(period) - pd.Timestamp(last)).days > 100
        if before is not None and not gap:
            past = past.join(book_returns(before, moves(before, now)).rename(period), how="outer")
        rec = records(past) if past.shape[1] >= LEAST else None
        out, best = stocks(None if gap else before, now, rec, cik)
        conn.execute("DELETE FROM inst_stocks WHERE period=?", (period,))
        conn.executemany("INSERT INTO inst_stocks VALUES (?,?,?,?,?,?,?)",
                         [(int(c), period, *(None if v != v else float(v) for v in r)) for c, r in
                          zip(out.index, out[["holders", "breadth", "best", "best_new", "quality"]].to_numpy(float))])
        if rec is not None:
            conn.execute("DELETE FROM inst_records WHERE period=?", (period,))
            conn.executemany("INSERT INTO inst_records VALUES (?,?,?,?,?,?)",
                             [(int(m), period, int(r.quarters), float(r.mean), float(r.record), int(m in set(best))) for m, r in
                              zip(rec.index, rec.itertuples(index=False))])
        conn.commit()
        log.info(f"{period}: {now['manager'].nunique():,} managers, {len(out):,} companies, {len(rec) if rec is not None else 0:,} records")
        before, last, n = now, period, n + 1
    return n


def due(conn, today: dt.date | None = None) -> bool:
    """The data set after the newest quarter on file should be out."""
    last = conn.execute("SELECT MAX(period) FROM inst_stocks").fetchone()[0]
    return last is not None and ((today or dt.date.today()) - dt.date.fromisoformat(last)).days >= 91 + LATE


# --- on a panel -----------------------------------------------------------------------------------------------------------
def attach(conn, df: pd.DataFrame, cols, cik: dict | None = None) -> pd.DataFrame:
    """Add `inst_` columns to a (ticker, date) frame. `cik`: as in guru_cols.owners."""
    cols = sorted(c for c in cols if c.startswith(PREFIX))
    unknown = [c for c in cols if c not in COLS]
    if unknown:
        raise KeyError(f"no 13F data set column {unknown}")
    got = {c: np.full(len(df), np.nan, dtype="float32") for c in cols}
    if df.empty or not cols:
        return df.assign(**got)
    init(conn)
    t = pd.read_sql_query(f"SELECT cik, period, {', '.join(c[len(PREFIX):] for c in cols)} FROM inst_stocks ORDER BY cik, period", conn)
    t["a"] = pd.to_datetime(t["period"]).to_numpy().astype("datetime64[D]").astype("int64") + KNOWN
    code, names = pd.factorize(df["ticker"].astype(str))
    day = pd.to_datetime(df["date"]).to_numpy().astype("datetime64[D]").astype("int64")
    own, held = guru_cols.owners(conn, names, cik), {c: g for c, g in t.groupby("cik")}
    rows = pd.Series(np.arange(len(df))).groupby(code).indices
    for i, n in enumerate(names):
        for c, lo, hi in own.get(n, ()):
            g = held.get(c)
            if g is None:
                continue
            r = rows[i]
            r = r[(day[r] >= lo) & (day[r] <= hi)]
            a = g["a"].to_numpy()
            j = np.searchsorted(a, day[r], side="right") - 1
            ok = (j >= 0) & (day[r] - a[np.maximum(j, 0)] < STALE)
            for col in cols:
                got[col][r[ok]] = g[col[len(PREFIX):]].to_numpy(dtype=float)[j[ok]]
    return df.assign(**got)


def main(argv=None) -> int:
    import storage
    from universe import load_config
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--load", action="store_true")
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--names", action="store_true", help="only find out which company each issuer is")
    ap.add_argument("--daily", action="store_true")
    ap.add_argument("--newest", type=int, help="with --load: only the newest N data sets")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    conn = storage.connect(load_config()["database"]["market_data_path"])
    init(conn)
    new = 0
    if a.load or a.daily and due(conn):
        new = load(conn, newest=a.newest)
        log.info(f"{new} data sets read")
    if a.build or a.names or a.daily and new:
        known, every = name_issuers(conn)
        log.info(f"{known:,} of {every:,} issuers are a company we can name")
        log.info("{:,} known by the prices their holders reported, {:,} names led to another company".format(*by_price(conn)))
    if a.build or a.daily and new:
        build(conn)
    print("{:,} companies in {} quarters, {} to {}".format(*conn.execute("SELECT COUNT(DISTINCT cik), COUNT(DISTINCT period), MIN(period), MAX(period) "
                                                                        "FROM inst_stocks").fetchone()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
