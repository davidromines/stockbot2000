"""
Cash dividends, as columns a rule can read (Stage AQ11). Names start with `div_`.

    div_since     days since the last ex-day (0 on the day itself)
    div_next      days to the next ex-day a regular payer should have: the last one plus its usual gap. The announced day is not in
                  the data, so this is what a holder could have worked out from the past ones alone
    div_yield     what the last dividend was worth against the close before it
    div_yield12   the same summed over the last 365 days
    div_growth    the last dividend against the one paid a year earlier, less 1
    div_raises    years in a row in which the year's dividends rose
    div_first     days since a stock with two years of prices paid its first dividend, or its first in two years

Ex-days and amounts come from Yahoo, in shares of today's size, which cancels in every ratio here. History: --pull. New ones:
the nightly price top-up (backfill.record_dividends). A stock without dividends reads as unknown. Dead companies have none on file.
`payout` is the last year's payments of exchange-traded funds against their price, for the rules in etf_rules.py that compare them.

    ./run_bounded.sh ./venv/bin/python dividend_cols.py --pull     # once; resumable, stops when Yahoo throttles
    ./venv/bin/python dividend_cols.py --pull --funds              # the funds those rules read
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import datetime as dt
import logging
import sys

import numpy as np
import pandas as pd

log = logging.getLogger("dividend_cols")
PREFIX = "div_"
COLS = [PREFIX + c for c in ("since", "next", "yield", "yield12", "growth", "raises", "first")]
START, BATCH, PAUSE = "1995-01-01", 100, 2.0
LOOK, LATE, YEAR, FRESH = 400, 7, 365, 730     # days a dividend is remembered; days the next one may be late; a year; a new payer's silence


def init(conn) -> None:
    conn.execute("CREATE TABLE IF NOT EXISTS dividends (ticker TEXT, date TEXT, amount REAL, yield REAL, recorded_at TEXT, "
                 "PRIMARY KEY (ticker, date)) WITHOUT ROWID")
    conn.execute("CREATE TABLE IF NOT EXISTS dividends_pulled (ticker TEXT PRIMARY KEY, at TEXT, found INTEGER) WITHOUT ROWID")


def found(day, close, paid, adjusted: bool) -> list:
    """[(date, amount, yield)] of one stock, oldest first. `adjusted`: the closes are already marked down for the dividend itself."""
    close, paid = np.asarray(close, dtype=float), np.nan_to_num(np.asarray(paid, dtype=float))
    out = []
    for i in np.flatnonzero(paid > 0):
        y = paid[i] / close[i - 1] if i and close[i - 1] > 0 else np.nan
        out.append((pd.Timestamp(day[i]).strftime("%Y-%m-%d"), float(paid[i]), None if not np.isfinite(y) else float(y / (1 + y) if adjusted else y)))
    return out


def store(conn, rows, replace: bool = False) -> int:
    """rows: (ticker, date, amount, yield)."""
    now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    n = conn.executemany(f"INSERT OR {'REPLACE' if replace else 'IGNORE'} INTO dividends VALUES (?,?,?,?,?)", [(*r, now) for r in rows]).rowcount
    return max(n, 0)


def pull(conn, cfg, funds=None) -> int:
    import time

    import yfinance as yf
    from yfinance.exceptions import YFRateLimitError
    init(conn)
    types = cfg["universe"]["tradeable_types"]
    have = {r[0] for r in conn.execute("SELECT ticker FROM dividends_pulled")}
    names = funds or [r[0] for r in conn.execute(f"SELECT ticker FROM symbols WHERE security_type IN ({','.join('?' * len(types))})", types)]
    todo = sorted(set(names) - have)
    log.info(f"{len(todo):,} {'funds' if funds else 'stocks'} to fetch")
    for i in range(0, len(todo), BATCH):
        b = todo[i:i + BATCH]
        try:
            raw = yf.download(b, start=START, group_by="ticker", auto_adjust=False, actions=True, threads=True, progress=False)
        except YFRateLimitError:
            log.warning("Yahoo is throttling: stopped; run --pull again later")
            return 2
        have, rows, count = set(raw.columns.get_level_values(0)) if raw is not None and len(raw) else set(), [], {}
        for t in b:
            g = raw[t].dropna(subset=["Close"]) if t in have else pd.DataFrame()
            if len(g):
                got = found(g.index, g["Close"], g["Dividends"] if "Dividends" in g else np.zeros(len(g)), adjusted=False)
                count[t] = len(got)
                rows += [(t, *x) for x in got]
        if len(count) < len(b) / 2:                                  # throttled and empty look the same (backfill.fetch_batch)
            log.warning(f"only {len(count)} of {len(b)} came back: stopped; run --pull again later")
            return 2
        store(conn, rows, replace=True)
        now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
        conn.executemany("INSERT OR REPLACE INTO dividends_pulled VALUES (?,?,?)", [(t, now, count.get(t, 0)) for t in b])
        conn.commit()
        log.info(f"{i + len(b):,} of {len(todo):,}: {sum(v > 0 for v in count.values())} payers, {len(rows):,} dividends")
        time.sleep(PAUSE)
    return 0


# --- funds ----------------------------------------------------------------------------------------------------------------
def payout(conn, dates, names) -> pd.DataFrame:
    """What each fund paid out over the last year against its price at each close, sessions x funds. `prices` are marked down for later
    payments; that is taken back first, so the level is the one a reader saw that day. A year is as many payments as the fund usually
    makes in one, none much older than a year: an ex-day that moves by two weeks does not count twice. Unknown in the first year on
    file, before a second payment, and after a year without any."""
    marks = ",".join("?" * len(names))
    c = pd.read_sql_query(f"SELECT ticker, date, close FROM prices WHERE date>=? AND date<=? AND ticker IN ({marks})", conn,
                          params=[dates[0], dates[-1], *names]).pivot(index="date", columns="ticker", values="close")
    c = c.reindex(index=dates, columns=names).astype(float).ffill(limit=5)
    day = np.array([dt.date.fromisoformat(str(d)[:10]).toordinal() for d in dates])
    out = c * np.nan
    for t in names:
        kept, close = np.ones(len(dates)), c[t].to_numpy()
        paid = [(int(np.searchsorted(dates, d)), y) for d, y in
                conn.execute("SELECT date, yield FROM dividends WHERE ticker=? AND date>? AND date<=? AND yield>0 ORDER BY date", (t, dates[0], dates[-1]))]
        for i, y in paid:
            kept[:i] *= 1 - y
        price = close / kept
        at, cash = np.array([i for i, _ in paid], dtype=int), np.array([y * price[i - 1] for i, y in paid])
        year = np.full(len(dates), np.nan)
        for j in range(1, len(paid)):
            gap = float(np.median(np.diff(day[at[max(0, j - 8):j + 1]])))
            most, old = max(1, round(YEAR / gap)), YEAR + 0.35 * min(gap, YEAR)
            k = np.arange(max(0, j - most + 1), j + 1)
            s = np.arange(at[j], at[j + 1] if j + 1 < len(paid) else len(dates))
            young = day[s][:, None] - day[at[k]][None, :] < old
            year[s] = np.where(young.any(axis=1), (young * np.nan_to_num(cash[k])).sum(axis=1), np.nan)
        year[day < day[0] + YEAR] = np.nan
        out[t] = year / price
    return out


# --- on a panel -----------------------------------------------------------------------------------------------------------
def facts(d: pd.DataFrame, first_bar: dict) -> pd.DataFrame:
    """One row per ex-day with what was known on it. d: ticker, day, amount, yield, sorted by ticker and day."""
    out = []
    for t, g in d.groupby("ticker", sort=False):
        day = g["day"].to_numpy().astype("datetime64[D]").astype("int64")
        paid, y = g["amount"].to_numpy(float), g["yield"].to_numpy(float)
        begin = first_bar.get(t)
        for i in range(len(day)):
            gaps = np.diff(day[max(0, i - 4):i + 1])
            regular = len(gaps) >= 3 and gaps.max() <= 1.5 * gaps.min() and gaps.min() >= 20
            gap = float(np.median(gaps)) if regular else np.nan
            ago = np.flatnonzero(np.abs(day[:i] - (day[i] - YEAR)) <= 35)
            old = ago[np.argmin(np.abs(day[ago] - (day[i] - YEAR)))] if len(ago) else None
            raises = np.nan
            if regular:
                n = max(1, round(YEAR / gap))                            # payments a year
                sums = [paid[j - n + 1:j + 1].sum() for j in range(i, n - 2, -n) if j - n + 1 >= 0]
                raises = 0
                while raises + 1 < len(sums) and sums[raises] > 1.001 * sums[raises + 1]:
                    raises += 1
            new = (day[i] - day[i - 1] > FRESH) if i else (begin is not None and day[i] - begin > FRESH)
            out.append((t, day[i], gap, y[i], paid[i] / paid[old] - 1 if old is not None else np.nan, raises, np.nansum(y[:i + 1][day[:i + 1] > day[i] - YEAR + 10]),
                        day[i] if new else np.nan))
    x = pd.DataFrame(out, columns=["ticker", "day", "gap", "yield", "growth", "raises", "yield12", "first"])
    x["first"] = x.groupby("ticker")["first"].ffill()
    return x


def attach(conn, df: pd.DataFrame, cols, cik: dict | None = None) -> pd.DataFrame:
    """Add `div_` columns to a (ticker, date) frame. The dead companies (`cik` given) have no dividends on file: unknown."""
    cols = sorted(c for c in cols if c.startswith(PREFIX))
    unknown = [c for c in cols if c not in COLS]
    if unknown:
        raise KeyError(f"no dividend column {unknown}")
    blank = {c: np.full(len(df), np.nan, dtype="float32") for c in cols}
    if df.empty or not cols or cik is not None:
        return df.assign(**blank)
    init(conn)
    code, names = pd.factorize(df["ticker"].astype(str))
    day = pd.to_datetime(df["date"]).to_numpy().astype("datetime64[D]").astype("int64")
    d = pd.read_sql_query("SELECT ticker, date, amount, yield, recorded_at FROM dividends WHERE date<=? AND amount>0 ORDER BY ticker, date", conn,
                          params=(str(np.datetime64(int(day.max()), "D")),))
    d = d[d["ticker"].isin(set(names))]
    if d.empty:
        return df.assign(**blank)
    d["day"] = pd.to_datetime(d["date"])
    if conn.execute("SELECT 1 FROM sqlite_master WHERE name='splits'").fetchone():        # stored before a split: in the old, larger shares
        for t, when, ratio in conn.execute("SELECT ticker, date, ratio FROM splits WHERE ratio>0 AND date>?", (d["recorded_at"].min()[:10],)):
            d.loc[(d["ticker"] == t) & (d["recorded_at"].str[:10] < when), "amount"] /= ratio
    first = {}
    if "div_first" in cols:
        for t in d["ticker"].unique():
            r = conn.execute("SELECT MIN(date) FROM prices WHERE ticker=?", (t,)).fetchone()[0]
            if r:
                first[t] = int(np.datetime64(str(r)[:10], "D").astype("int64"))
    f = facts(d, first)
    f["code"] = f["ticker"].map({n: i for i, n in enumerate(names)}).astype("int64")
    f = f.rename(columns={"day": "seen"}).sort_values("seen", kind="stable")
    left = pd.DataFrame({"code": code.astype("int64"), "day": day, "row": np.arange(len(df))}).sort_values("day", kind="stable")
    m = pd.merge_asof(left, f.drop(columns="ticker"), left_on="day", right_on="seen", by="code", tolerance=LOOK).sort_values("row")
    since, ahead = m["day"] - m["seen"], m["seen"] + m["gap"] - m["day"]
    got = {"div_since": since, "div_next": ahead.where(ahead >= -LATE), "div_yield": m["yield"], "div_yield12": m["yield12"].where(since < YEAR),
           "div_growth": m["growth"], "div_raises": m["raises"], "div_first": m["day"] - m["first"]}
    return df.assign(**{c: got[c].to_numpy(dtype="float32", na_value=np.nan) for c in cols})


def main(argv=None) -> int:
    import storage
    from universe import load_config
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pull", action="store_true")
    ap.add_argument("--funds", action="store_true", help="with --pull: the funds of the rules in etf_rules.py")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    logging.getLogger("yfinance").setLevel(logging.CRITICAL)
    cfg = load_config()
    conn = storage.connect(cfg["database"]["market_data_path"])
    if a.pull:
        import etf_rules
        return pull(conn, cfg, etf_rules.payers() if a.funds else None)
    init(conn)
    print("{:,} dividends of {:,} stocks, {} to {}".format(*conn.execute("SELECT COUNT(*), COUNT(DISTINCT ticker), MIN(date), MAX(date) FROM dividends").fetchone()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
