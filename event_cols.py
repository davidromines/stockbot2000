"""
Days since a company's last special event, as columns a rule can read (Stage AQ11). Names start with `evt_`.

    evt_split      forward split (5 new shares for 4 or more), from `splits`
    evt_13d        Schedule 13D: someone reported owning over 5% and may press for change
    evt_spin       Form 10-12B: the company was registered as a spin-off

The two filings come from EDGAR's form index: the quarterly files edgar_registry.py keeps, then the daily index each night.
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
COLS = list(LOOK)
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


def attach(conn, df: pd.DataFrame, cols, cik: dict | None = None) -> pd.DataFrame:
    """Add `evt_` columns to a (ticker, date) frame. `cik`: company numbers when the names are not tickers (the dead companies)."""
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
    out = {}
    for c in cols:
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
