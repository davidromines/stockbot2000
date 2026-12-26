"""
Days since a company's last special event, as columns a rule can read (Stage AQ11, AQ15). Names start with `evt_`.

    evt_split      forward split (5 new shares for 4 or more), from `splits`
    evt_13d        Schedule 13D: someone reported owning over 5% and may press for change
    evt_spin       Form 10-12B: the company was registered as a spin-off

From `filing_events` (every 8-K item and other filings, see filing_events.py). A company whose filings are on record but that had
no such event within the look-back gets the look-back itself (400 = "not in the last 400 days"); one that is not on record is unknown:

    evt_officer    8-K 5.02: an officer or director leaves or is named
    evt_restructure 8-K 2.05: plants closed, people let go
    evt_tender     SC TO-I: the company offers to buy its own shares at a set price
    evt_contest    PREC14A or DEFC14A: a fight over the board
    evt_deal       the company is being bought (SC 14D9, DEFM14A, PREM14A, SC 13E3)
    evt_sale       424B5: it sells new shares or bonds
    evt_late       NT 10-K or NT 10-Q: its report will be late
    evt_trouble    8-K 1.03, 2.04, 2.06, 3.01, 4.01 or 4.02: bankruptcy, a debt called in, a write-down, a delisting notice, a new auditor, or
                   accounts that can no longer be relied on
    evt_news       days with an 8-K in the last 365 days; evt_news_burst: those in the last 91 days for each expected from the 365 before
    evt_report     days since the last results (8-K 2.02); evt_report_due: days until the next ones, expected 364 days after last year's
    evt_report_move  what the share did on the day its last results were first traded, less what SPY did (0.05 = 5%); evt_report_move4: the mean
                   of the last four

The 13D and spin-off filings come from EDGAR's form index: the quarterly files edgar_registry.py keeps, then the daily index each night.
A filing counts from the day AFTER its filing date, because it may arrive after the close. No event in the look-back: unknown.
The index lists a 13D under the company it is about and under its filer, without saying which is which; a listed company that
files one about another is therefore counted too (rare).

    ./venv/bin/python event_cols.py --load             # every quarterly index on disk, once
    ./venv/bin/python event_cols.py --daily --days 7   # nightly
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import datetime as dt
import logging
import sys
from pathlib import Path

import numpy as np
import pandas as pd

log = logging.getLogger("event_cols")
PREFIX = "evt_"
KINDS = {"SC 13D": "13d", "SCHEDULE 13D": "13d", "10-12B": "spin"}        # first filings only: an amendment (/A) is not the event
LOOK = {"evt_split": 400, "evt_13d": 400, "evt_spin": 1200}                # days an event is remembered
FILED = {"evt_officer": ("5.02",), "evt_restructure": ("2.05",), "evt_tender": ("tender",), "evt_contest": ("contest",), "evt_deal": ("deal",),
         "evt_sale": ("sale",), "evt_late": ("late",), "evt_trouble": ("1.03", "2.04", "2.06", "3.01", "4.01", "4.02")}
NEWS, REPORT = ("evt_news", "evt_news_burst"), ("evt_report", "evt_report_due", "evt_report_move", "evt_report_move4")
COLS = [*LOOK, *FILED, *NEWS, *REPORT]
REMEMBERED = 400                                                           # days, for the columns from `filing_events`
RESULTS_LAST = 130                                                         # results older than this are not the last quarter's
SLACK = 400                                                                # days around a company's own reports that a ticker is its


def init(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS edgar_forms (cik INTEGER, kind TEXT, filed_date TEXT, PRIMARY KEY (cik, kind, filed_date)) WITHOUT ROWID")


def parse(text: str) -> set:
    """(cik, kind, filing date) of the wanted forms in one form index. Fields are read from the right; the form comes first."""
    out = set()
    for line in text.splitlines():
        kind = next((k for f, k in KINDS.items() if line.startswith(f + "  ")), None)
        parts = line.split()
        if kind is None or len(parts) < 5 or not parts[-3].isdigit():
            continue
        d = parts[-2].replace("-", "")
        if len(d) == 8 and d.isdigit():
            out.add((int(parts[-3]), kind, f"{d[:4]}-{d[4:6]}-{d[6:]}"))
    return out


def store(conn, rows) -> int:
    n = conn.executemany("INSERT OR IGNORE INTO edgar_forms VALUES (?,?,?)", sorted(rows)).rowcount
    conn.commit()
    return n


def load(conn, folder: str = "data/edgar") -> int:
    init(conn)
    return sum(store(conn, parse(f.read_text(encoding="latin-1"))) for f in sorted(Path(folder).glob("form_*.idx")))


def daily(conn, days: int = 7, get=None, today: dt.date | None = None) -> int:
    import edgar_financials as ef
    import requests
    init(conn)
    get, n = get or ef.get_text, 0
    for i in range(days, -1, -1):
        d = (today or dt.date.today()) - dt.timedelta(days=i)
        if d.weekday() < 5:
            try:
                n += store(conn, parse(get(ef._index_url(d.isoformat())) or ""))
            except (OSError, requests.RequestException) as e:              # a holiday or an index not out yet
                log.info(f"{d}: {type(e).__name__}")
    return n


# --- on a panel -----------------------------------------------------------------------------------------------------------
def _events(conn, names: list, cik: dict | None, col: str) -> pd.DataFrame:
    """(name, day it can be acted on) for one column."""
    if col == "evt_split":
        rows = [] if cik is not None else conn.execute("SELECT ticker, date FROM splits WHERE ratio>=1.25").fetchall()
        rows = [(t, d, 0) for t, d in rows]
    else:
        kind = col[len(PREFIX):]
        init(conn)
        if cik is None:
            rows = conn.execute("""WITH own AS (SELECT ticker, cik, MIN(first_tradeable) a, MAX(first_tradeable) b FROM sec_filings
                                       WHERE ticker IS NOT NULL AND first_tradeable IS NOT NULL GROUP BY ticker, cik)
                                   SELECT o.ticker, e.filed_date, 1 FROM edgar_forms e JOIN own o ON o.cik=e.cik
                                   WHERE e.kind=? AND e.filed_date BETWEEN date(o.a, ?) AND date(o.b, ?)""",
                                (kind, f"-{SLACK if kind != 'spin' else LOOK[col]} days", f"+{SLACK} days")).fetchall()
        else:
            by = {}
            for c, d in conn.execute("SELECT cik, filed_date FROM edgar_forms WHERE kind=?", (kind,)):
                by.setdefault(c, []).append(d)
            rows = [(n, d, 1) for n in names for d in by.get(cik.get(n), ())]
    have = set(names)
    x = pd.DataFrame([(t, d, late) for t, d, late in rows if t in have], columns=["name", "day", "late"])
    x["day"] = (pd.to_datetime(x["day"]) + pd.to_timedelta(x["late"].astype("int64"), unit="D")).astype("datetime64[ns]")
    return x[["name", "day"]]


def _filed(conn, names: list, cik: dict | None, kinds) -> pd.DataFrame:
    """(name, day) of the filings of these kinds, once a day."""
    marks = ",".join("?" * len(kinds))
    if cik is None:
        rows = conn.execute(f"""WITH own AS (SELECT ticker, cik, MIN(first_tradeable) a, MAX(first_tradeable) b FROM sec_filings
                                    WHERE ticker IS NOT NULL AND first_tradeable IS NOT NULL GROUP BY ticker, cik)
                                SELECT DISTINCT o.ticker, e.day FROM filing_events e JOIN own o ON o.cik=e.cik
                                WHERE e.kind IN ({marks}) AND e.day BETWEEN date(o.a, '-{SLACK} days') AND date(o.b, '+{SLACK} days')""", tuple(kinds)).fetchall()
    else:
        by = {}
        for c, d in conn.execute(f"SELECT DISTINCT cik, day FROM filing_events WHERE kind IN ({marks})", tuple(kinds)):
            by.setdefault(c, []).append(d)
        rows = [(n, d) for n in names for d in by.get(cik.get(n), ())]
    have = set(names)
    x = pd.DataFrame([(t, d) for t, d in rows if t in have], columns=["name", "day"])
    return x.assign(day=pd.to_datetime(x["day"]).astype("datetime64[ns]"))


def _on_record(conn, names: list, cik: dict | None) -> np.ndarray:
    """Whether each company's filings have been read."""
    read = {r[0] for r in conn.execute("SELECT cik FROM filing_events_read")}
    if cik is None:
        own = {t for t, c in conn.execute("SELECT DISTINCT ticker, cik FROM sec_filings WHERE ticker IS NOT NULL") if c in read}
        return np.array([n in own for n in names], dtype=bool)
    return np.array([cik.get(n) in read for n in names], dtype=bool)


def _moves(conn, names: list, e: pd.DataFrame, bars) -> np.ndarray:
    """For each (code, day), what the share did on the first session of or after `day`, less what SPY did. A gap in its prices: unknown."""
    lo = (e["day"].min() - pd.Timedelta(days=15)).date().isoformat()
    spy = pd.read_sql_query("SELECT date, close FROM prices WHERE ticker='SPY' AND date>=? AND close>0 ORDER BY date", conn, params=(lo,))
    day = pd.to_datetime(spy["date"]).to_numpy().astype("datetime64[ns]")
    move = spy["close"].to_numpy(dtype=float)
    move = np.r_[np.nan, move[1:] / move[:-1] - 1]
    at = np.searchsorted(day, e["day"].to_numpy())                         # the session's number
    ok = (at < len(day)) & (at > 0)
    out = np.full(len(e), np.nan)
    if bars is None:
        want = sorted({names[c] for c in e["code"].to_numpy()[ok]})
        got = [pd.read_sql_query(f"SELECT ticker, date, close FROM prices WHERE ticker IN ({','.join('?' * len(part))}) AND date>=? AND close>0",
                                 conn, params=(*part, lo)) for part in (want[i:i + 500] for i in range(0, len(want), 500))]
        bars = pd.concat(got, ignore_index=True) if got else pd.DataFrame({"ticker": [], "date": [], "close": []})
    number = {n: i for i, n in enumerate(names)}
    b = bars.assign(code=bars["ticker"].astype(str).map(number), at=np.searchsorted(day, pd.to_datetime(bars["date"]).to_numpy().astype("datetime64[ns]")))
    b = b.dropna(subset=["code", "close"])
    n = len(day) + 1
    key = b["code"].to_numpy(dtype="int64") * n + b["at"].to_numpy()
    order = np.argsort(key, kind="stable")
    key, close = key[order], b["close"].to_numpy(dtype=float)[order]
    if not len(key):
        return out

    def price(shift):
        k = e["code"].to_numpy(dtype="int64")[ok] * n + at[ok] + shift
        i = np.minimum(np.searchsorted(key, k), len(key) - 1)
        return np.where(key[i] == k, close[i], np.nan)
    with np.errstate(all="ignore"):
        out[ok] = price(0) / price(-1) - 1 - move[at[ok]]
    return out


def _since(code, day, e_code, e_day):
    """(position of the last event at or before each row, days since it); position -1 where the company had none."""
    big = 10 ** 6
    ek, k = e_code * big + e_day, code * big + day
    i = np.searchsorted(ek, k, side="right") - 1
    good = (i >= 0) & (e_code[np.maximum(i, 0)] == code) if len(ek) else np.zeros(len(k), dtype=bool)
    return np.where(good, i, -1), ek, k


def _from_filings(conn, df, code, names, cik, cols, bars) -> dict:
    """The columns that come from `filing_events`."""
    import filing_events
    filing_events.init(conn)
    code, days = code.astype("int64"), pd.to_datetime(df["date"]).to_numpy().astype("datetime64[D]").astype("int64")
    record, at = _on_record(conn, names, cik), {n: i for i, n in enumerate(names)}
    known, out = record[code], {}

    def filed(kinds):
        e = _filed(conn, names, cik, kinds)
        e = pd.DataFrame({"code": e["name"].map(at).astype("int64"), "day": e["day"]}).sort_values(["code", "day"], ignore_index=True)
        return e, e["code"].to_numpy(dtype="int64"), e["day"].to_numpy().astype("datetime64[D]").astype("int64")
    for c in (c for c in cols if c in FILED):
        _, ec, ed = filed(FILED[c])
        i, _, _ = _since(code, days, ec, ed)
        gone = np.where(i >= 0, days - ed[np.maximum(i, 0)], REMEMBERED) if len(ed) else np.full(len(days), REMEMBERED)
        out[c] = np.where(known, np.minimum(gone, REMEMBERED), np.nan)
    if set(cols) & set(NEWS):
        _, ec, ed = filed(("8-K",))
        ek, k = ec * 10 ** 6 + ed, code * 10 ** 6 + days
        upto = lambda back: np.searchsorted(ek, k - back, side="right")    # noqa: E731
        now, year = upto(0), upto(365)
        out["evt_news"] = np.where(known, now - year, np.nan)
        usual = (year - upto(730)) * 91 / 365
        with np.errstate(all="ignore"):
            out["evt_news_burst"] = np.where(known & (usual > 0), (now - upto(91)) / usual, np.nan)
    if set(cols) & set(REPORT):
        e, ec, ed = filed(("2.02",))
        i, ek, k = _since(code, days, ec, ed)
        since = np.where(i >= 0, days - ed[np.maximum(i, 0)], np.nan) if len(ed) else np.full(len(days), np.nan)
        since = np.where(since <= RESULTS_LAST, since, np.nan)
        out["evt_report"] = since
        if "evt_report_due" in cols:
            out["evt_report_due"] = _due(code, days, ec, ed, ek, k, since)
        if {"evt_report_move", "evt_report_move4"} & set(cols):
            m = _moves(conn, names, e, bars) if len(e) else np.empty(0)
            last = pd.Series(m).groupby(ec).transform(lambda x: x.rolling(4, min_periods=4).mean()).to_numpy() if len(e) else m
            for c, x in (("evt_report_move", m), ("evt_report_move4", last)):
                out[c] = np.where(since == since, x[np.maximum(i, 0)], np.nan) if len(e) else np.full(len(days), np.nan)
    return {c: np.asarray(out[c], dtype="float32") for c in cols}


def _due(code, days, ec, ed, ek, k, since):
    """Days until the next results: 364 days after those of a year ago, or the next ones after that if this quarter's are already out."""
    out = np.full(len(days), np.nan)
    if not len(ek):
        return out
    j = np.searchsorted(ek, k - 364, side="left")                          # the first results on or after a year ago
    for _ in range(3):
        ok = (j < len(ek)) & (ec[np.minimum(j, len(ek) - 1)] == code)
        due = np.where(ok, ed[np.minimum(j, len(ek) - 1)] + 364 - days, np.nan)
        out = np.where(np.isnan(out) & (due <= 120) & ~(due + since < 45), due, out)     # results within 45 days before it are this quarter's
        j = j + 1
    return out


def attach(conn, df: pd.DataFrame, cols, cik: dict | None = None, bars: pd.DataFrame | None = None) -> pd.DataFrame:
    """Add `evt_` columns to a (ticker, date) frame. `cik`: company numbers when the names are not tickers (the dead companies), and
    `bars` (ticker, date, close) their prices."""
    cols = sorted(c for c in cols if c.startswith(PREFIX))
    unknown = [c for c in cols if c not in COLS]
    if unknown:
        raise KeyError(f"no event column {unknown}")
    if df.empty or not cols:
        return df.assign(**{c: np.full(len(df), np.nan, dtype="float32") for c in cols})
    code, names = pd.factorize(df["ticker"])
    names = [str(n) for n in names]
    at = {n: i for i, n in enumerate(names)}
    left = pd.DataFrame({"code": code.astype("int64"), "date": pd.to_datetime(df["date"]).to_numpy().astype("datetime64[ns]"),
                         "row": np.arange(len(df))}).sort_values("date", kind="stable")
    filed = [c for c in cols if c not in LOOK]
    out = _from_filings(conn, df, code, names, cik, filed, bars) if filed else {}
    for c in (c for c in cols if c in LOOK):
        e = _events(conn, names, cik, c)
        e = pd.DataFrame({"code": e["name"].map(at).astype("int64"), "day": e["day"]}).sort_values("day", kind="stable")
        m = pd.merge_asof(left, e.assign(seen=e["day"]), left_on="date", right_on="day", by="code",
                          tolerance=pd.Timedelta(days=LOOK[c])).sort_values("row")
        out[c] = (m["date"] - m["seen"]).dt.days.to_numpy(dtype="float32", na_value=np.nan)
    return df.assign(**out)


def main(argv=None) -> int:
    import storage
    from universe import load_config
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    a = argparse.ArgumentParser()
    a.add_argument("--load", action="store_true")
    a.add_argument("--daily", action="store_true")
    a.add_argument("--days", type=int, default=7)
    a = a.parse_args(argv)
    conn = storage.connect(load_config()["database"]["market_data_path"])
    if a.load:
        log.info(f"{load(conn):,} filings from the quarterly indexes")
    if a.daily:
        log.info(f"{daily(conn, a.days):,} new filings")
    init(conn)
    for k, n, lo, hi in conn.execute("SELECT kind, COUNT(*), MIN(filed_date), MAX(filed_date) FROM edgar_forms GROUP BY kind"):
        print(f"{k:<6}{n:>8,}  {lo} to {hi}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
