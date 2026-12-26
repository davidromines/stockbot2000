"""
What a closed-end fund owns per share, against its price (Stage AQ14). Such a fund cannot be handed back for its assets, so its share
trades below or above them; three rules in etf_rules.py buy the discounts.

Yahoo keeps the net asset value of fund ABC under XABCX, by day. It is stored next to the close of the same day, both as they stood
then: Yahoo marks old closes down for later splits, and `as_traded` takes that out again. The value of a day comes out that evening
and is read one session late. A pair that cannot be right (a price under 0.4 or over 2.5 times the assets, or one far off the days
before it) is unknown. Funds that closed are not on file; most of them paid out their full assets, so their absence flatters nothing
by much, but a test on these funds is still one on those that lasted.

    ./venv/bin/python fund_navs.py --pull       # every fund from 1999 on, once; resumable, stops when Yahoo throttles
    ./venv/bin/python fund_navs.py --daily      # the last month of every fund that has values (nightly)
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import datetime as dt
import logging
import re
import sys
import time

import pandas as pd

log = logging.getLogger("fund_navs")
START, BATCH, PAUSE = "1995-01-01", 40, 2.0
LOW, HIGH, OFF = 0.4, 2.5, 0.25                          # price over assets that can be right; how far one may stand from its last days
LIQUID, DAYS = 1e6, 60                                   # dollars a day (median) before a fund counts
FUND = re.compile(r"\b(fund|funds|trust|municipal|municipals|closed.end)\b", re.I)      # some funds are listed as common stock


def init(conn) -> None:
    conn.execute("CREATE TABLE IF NOT EXISTS fund_navs (ticker TEXT, date TEXT, close REAL, nav REAL, dollars REAL, PRIMARY KEY (ticker, date)) "
                 "WITHOUT ROWID")
    conn.execute("CREATE TABLE IF NOT EXISTS fund_navs_pulled (ticker TEXT PRIMARY KEY, at TEXT, found INTEGER) WITHOUT ROWID")


def candidates(conn) -> list:
    return [t for t, kind, name in conn.execute("SELECT ticker, security_type, name FROM symbols ORDER BY ticker")
            if kind == "closed_end_fund" or (kind == "common_stock" and FUND.search(name or ""))]


def as_traded(close: pd.Series, splits: pd.Series | None) -> pd.Series:
    """The closes of each day as they were: times every split that came later."""
    if splits is None:
        return close
    s = splits.reindex(close.index).fillna(0.0)
    s = s.where(s > 0, 1.0)
    return close * (s[::-1].cumprod()[::-1] / s)


def pairs(ticker: str, fund: pd.DataFrame, nav: pd.DataFrame) -> list:
    """(ticker, date, close, nav, dollars traded) of the days that have both."""
    if fund.empty or nav.empty:
        return []
    close = as_traded(fund["Close"], fund["Stock Splits"] if "Stock Splits" in fund else None)
    x = pd.DataFrame({"close": close, "nav": nav["Close"], "dollars": fund["Close"] * fund["Volume"]}).dropna(subset=["close", "nav"])
    x = x[(x["close"] > 0) & (x["nav"] > 0)]
    return [(ticker, pd.Timestamp(d).strftime("%Y-%m-%d"), float(c), float(n), float(v) if v == v else 0.0) for d, c, n, v in x.itertuples()]


def fetch(tickers, start: str, download=None) -> dict:
    """{ticker: pairs}; a fund Yahoo sent no price for is left out, one without asset values has an empty list."""
    if download is None:
        import yfinance as yf
        download = yf.download
    raw = download([x for t in tickers for x in (t, f"X{t}X")], start=start, group_by="ticker", auto_adjust=False, actions=True, threads=True,
                   progress=False)
    have = set(raw.columns.get_level_values(0)) if raw is not None and len(raw) else set()
    part = lambda t: raw[t].dropna(subset=["Close"]) if t in have else pd.DataFrame()                                   # noqa: E731
    return {t: pairs(t, part(t), part(f"X{t}X")) for t in tickers if len(part(t))}


def pull(conn, tickers, start: str, download=None, mark: bool = True) -> int:
    from yfinance.exceptions import YFRateLimitError
    init(conn)
    total = 0
    for i in range(0, len(tickers), BATCH):
        b = tickers[i:i + BATCH]
        try:
            got = fetch(b, start, download)
        except YFRateLimitError:
            got = {}
        if len(got) < len(b) / 2:                                    # throttled and empty look the same (backfill.fetch_batch)
            log.warning(f"only {len(got)} of {len(b)} came back: stopped; run it again later")
            return 2
        rows = [r for v in got.values() for r in v]
        conn.executemany("INSERT OR REPLACE INTO fund_navs VALUES (?,?,?,?,?)", rows)
        if mark:
            now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
            conn.executemany("INSERT OR REPLACE INTO fund_navs_pulled VALUES (?,?,?)", [(t, now, len(v)) for t, v in got.items()])
        conn.commit()
        total += len(rows)
        log.info(f"{i + len(b):,} of {len(tickers):,}: {sum(bool(v) for v in got.values())} funds with asset values, {len(rows):,} days")
        if i + BATCH < len(tickers):
            time.sleep(PAUSE)
    log.info(f"{total:,} days written")
    return 0


# --- what a rule reads ----------------------------------------------------------------------------------------------------
def tickers(conn, start: str, end: str) -> list:
    """Funds with asset values between the two dates."""
    init(conn)
    return [r[0] for r in conn.execute("SELECT DISTINCT ticker FROM fund_navs WHERE date>=? AND date<=? ORDER BY ticker", (start, end))]


def discounts(conn, dates, names) -> pd.DataFrame:
    """Price over assets less 1, sessions x funds, as it could be read at each close: the evening's value counts from the next session on,
    for five sessions. Unknown while the fund trades less than $1M a day."""
    q = pd.read_sql_query(f"SELECT * FROM fund_navs WHERE date>=? AND date<=? AND ticker IN ({','.join('?' * len(names))})", conn,
                          params=[dates[0], dates[-1], *names])
    f = {x: q.pivot(index="date", columns="ticker", values=x).reindex(index=dates, columns=names).astype(float) for x in ("close", "nav", "dollars")}
    d = f["close"] / f["nav"]
    d = d.where((d >= LOW) & (d <= HIGH)) - 1
    d = d.where((d - d.rolling(5, min_periods=3).median()).abs() <= OFF)
    busy = f["dollars"].rolling(DAYS, min_periods=DAYS // 2).median() >= LIQUID
    return d.where(busy).shift(1).ffill(limit=5)


def main(argv=None) -> int:
    import storage
    from universe import load_config
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pull", action="store_true")
    ap.add_argument("--daily", action="store_true")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    logging.getLogger("yfinance").setLevel(logging.CRITICAL)
    conn = storage.connect(load_config()["database"]["market_data_path"])
    init(conn)
    if a.pull:
        done = {r[0] for r in conn.execute("SELECT ticker FROM fund_navs_pulled")}
        return pull(conn, [t for t in candidates(conn) if t not in done], START)
    if a.daily:
        return pull(conn, [r[0] for r in conn.execute("SELECT ticker FROM fund_navs_pulled WHERE found>0 ORDER BY ticker")],
                    str(dt.date.today() - dt.timedelta(days=30)), mark=False)
    print("{:,} days of {:,} funds, {} to {}".format(*conn.execute("SELECT COUNT(*), COUNT(DISTINCT ticker), MIN(date), MAX(date) FROM fund_navs").fetchone()))
    names = tickers(conn, str(dt.date.today() - dt.timedelta(days=150)), "9999")
    if names:
        dates = [r[0] for r in conn.execute("SELECT date FROM prices WHERE ticker='SPY' ORDER BY date DESC LIMIT 90")][::-1]
        last = discounts(conn, dates, names).iloc[-1].dropna().sort_values()
        print(f"{len(last)} trade $1M a day; half stand below {last.median():+.1%}; widest: " + ", ".join(f"{t} {x:+.0%}" for t, x in last.head(8).items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
