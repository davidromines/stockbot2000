"""
Resumable historical backfill: pulls OHLCV history for the full universe into
`data/market_data.db`.

Run it, kill it, run it again — it picks up where it stopped. That is the whole
design goal, not a nicety. A full run is ~6,200 tickers x 20 years against a free
Yahoo endpoint with no SLA, over SSH sessions that have dropped mid-run before.
Anything that has to start from zero after an interruption will never finish.

How resumability works: `ingest_state` holds one row per ticker. A ticker is only
marked 'done' after its rows are committed, and state is committed once per batch,
so a hard kill loses at most one batch of work — never the database's consistency.

Usage:
    python backfill.py --limit 20          # prove the loop on 20 tickers
    python backfill.py                     # full universe
    python backfill.py --retry-failed      # another pass at failures
    python backfill.py --retry-failed --period 1y   # rescue instruments too new for max
    python backfill.py --status            # progress, no fetching

For the full run, use nohup — see README.
"""
import runtime  # noqa: F401  — must precede numpy/pandas/xgboost
import argparse
import logging
import random
import signal
import sys
import time

import yfinance as yf
from yfinance.exceptions import YFRateLimitError

import storage
from data_pull import chunked, reshape_to_long
from universe import get_all_us_symbols, load_config

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("backfill")

_interrupted = False


class RateLimited(Exception):
    """Yahoo is throttling us and backing off further is not helping."""


class Throttle:
    """
    Adaptive pacing for Yahoo, which publishes no rate limit and no Retry-After.

    Two behaviours that matter:

    - The delay between batches ratchets *up* on every throttling signal and
      decays back down only after sustained success. Yahoo's limit appears to be
      a moving target, so the safe delay is discovered rather than configured.
    - Every sleep carries jitter. Fixed sleeps synchronise retries into bursts,
      which is the pattern most likely to be read as abuse.
    """

    def __init__(self, base_sec: float, jitter_frac: float, growth: float,
                 max_sec: float, recover_after: int = 10):
        self.base = base_sec
        self.current = base_sec
        self.jitter_frac = jitter_frac
        self.growth = growth
        self.max_sec = max_sec
        self.recover_after = recover_after
        self.strikes = 0
        self._clean_batches = 0

    def _jittered(self, seconds: float) -> float:
        spread = seconds * self.jitter_frac
        return max(0.0, seconds + random.uniform(-spread, spread))

    def wait(self) -> None:
        if self.current > 0:
            time.sleep(self._jittered(self.current))

    def penalize(self) -> None:
        """Called on any throttling signal: slow down and remember it."""
        self.strikes += 1
        self._clean_batches = 0
        previous = self.current
        self.current = min(self.current * self.growth if self.current else 1.0, self.max_sec)
        log.warning(f"Throttling signal #{self.strikes}: batch delay {previous:.1f}s -> {self.current:.1f}s")

    def reward(self) -> None:
        """Called after a clean batch: ease back toward the configured pace."""
        self._clean_batches += 1
        if self._clean_batches >= self.recover_after and self.current > self.base:
            self.current = max(self.base, self.current / self.growth)
            self._clean_batches = 0
            log.info(f"Sustained clean batches; easing batch delay to {self.current:.1f}s")

    def backoff(self, attempt: int, first_pause: float) -> None:
        """Escalating pause after a rate-limited request."""
        pause = min(first_pause * (self.growth ** (attempt - 1)), self.max_sec)
        pause = self._jittered(pause)
        log.warning(f"Rate limited — pausing {pause:.0f}s before retry {attempt}")
        time.sleep(pause)


def _handle_interrupt(signum, frame):
    """
    Ask the loop to stop after the current batch rather than dying mid-write.

    Second Ctrl-C exits immediately, for when the first is not enough.
    """
    global _interrupted
    if _interrupted:
        log.warning("Second interrupt — exiting now.")
        sys.exit(130)
    _interrupted = True
    log.warning("Interrupt received. Finishing current batch, then stopping cleanly...")


def session_today() -> str:
    """
    Today's date in the exchange's own timezone, as 'YYYY-MM-DD'.

    Bars dated on or after this are in progress and are never stored or trusted.
    Measured in New York time rather than UTC: between 20:00 and midnight ET the
    UTC date has already rolled forward, which would quietly move the boundary.
    """
    import datetime as _dt
    from zoneinfo import ZoneInfo
    return _dt.datetime.now(ZoneInfo("America/New_York")).date().isoformat()


def completed_bars(df):
    """
    Drop any bar dated today or later (exchange time).

    `last_market_session` already refused to count today's bar, but the fetch
    itself did not: yfinance returns the in-progress session alongside the
    history, and on 2026-09-23 an intraday top-up stored 41 partial bars as
    closes. Worse than wrong, they were permanent — a ticker whose newest bar
    is today never looks stale again, so the partial bar is never re-fetched.
    Erring by one session is recoverable; storing a partial close is not.
    """
    import pandas as pd
    if df is None or df.empty:
        return df
    d = pd.to_datetime(df["date"]).dt.strftime("%Y-%m-%d")
    return df.loc[d < session_today()]


def last_market_session(reference_tickers: list[str], period: str = "5d") -> str | None:
    """
    The newest session date, asked of the data source rather than of our table.

    This is the fix for a circularity that had the whole universe running a
    session behind every day. Staleness was measured against `MAX(date)` over
    `prices` — the same table the top-up exists to advance — so once every ticker
    sat at date D, nothing was behind anything and nothing was fetched. It only
    ever moved because stragglers dragged the max forward a day late.

    A tiny direct query for one liquid ETF answers "has the market closed since
    our last bar" without consulting our own possibly-stale state. Nothing is
    written here; the reference tickers get topped up by the normal path like
    everything else, since they will now correctly look stale too.

    **Today's bar is excluded.** Asked during market hours the source returns an
    in-progress bar for today, and treating that as the last session would mark
    the whole universe stale and store 13,000 partial bars as if they were
    closes. Only completed sessions count, so the answer is conservative by one
    session if this is ever run intraday — which is the right direction to err.

    Returns None if no reference responds, so the caller can fall back loudly
    instead of concluding that nothing needs fetching.
    """
    import datetime as _dt
    import pandas as pd
    today = _dt.date.fromisoformat(session_today())
    for t in reference_tickers:
        try:
            df = yf.download(tickers=t, period=period, interval="1d",
                             progress=False, auto_adjust=True, threads=False)
            if df is not None and not df.empty:
                dates = [pd.Timestamp(d).date() for d in df.index]
                done = [d for d in dates if d < today]
                if done:
                    return str(max(done))
        except Exception as e:      # noqa: BLE001 — any failure just means "try the next one"
            log.warning(f"reference {t}: {type(e).__name__}")
    return None


def fetch_batch(tickers: list[str], period: str, interval: str, attempts: int,
                backoff: int, throttle: Throttle, rate_limit_pause: float,
                max_strikes: int, threads: bool = True, actions: bool = True):
    """
    Download one batch with retries. Returns a raw yfinance frame, or None if the
    batch genuinely has no data.

    Raises `RateLimited` when Yahoo is throttling and backing off is not helping.
    That is deliberately not the same outcome as "no data": under throttling the
    right move is to stop the run and resume later, not to mark 50 real tickers
    as permanently failed. Getting that distinction wrong would silently hollow
    out the universe — the tickers would be recorded as having no history when in
    fact we were never allowed to ask.
    """
    for attempt in range(1, attempts + 1):
        try:
            raw = yf.download(
                tickers=tickers, period=period, interval=interval,
                group_by="ticker", auto_adjust=True, threads=threads, progress=False,
                actions=actions,        # split events (record_splits): market caps need the price as traded
            )
            if raw is not None and not raw.empty:
                throttle.reward()
                return raw
            # An empty frame is ambiguous: it means either "these tickers have no
            # data" or "we are being throttled and Yahoo returned nothing". Treat
            # a repeated empty as the latter, since the alternative is failing
            # real tickers.
            log.warning(f"Batch returned empty (attempt {attempt}/{attempts})")
        except YFRateLimitError:
            throttle.penalize()
            if throttle.strikes >= max_strikes:
                raise RateLimited(f"rate limited {throttle.strikes} times")
            if attempt < attempts:
                throttle.backoff(attempt, rate_limit_pause)
            continue
        except Exception as e:
            log.warning(f"Batch failed (attempt {attempt}/{attempts}): {e}")

        if attempt < attempts:
            time.sleep(backoff * attempt * random.uniform(0.8, 1.4))

    return None


# --------------------------------------------------------------------------
# Adjustment changes (team review 2026-12-16, P1.4)
# --------------------------------------------------------------------------
# yfinance back-adjusts a ticker's WHOLE history for every split and dividend (auto_adjust=True), but a top-up rewrites
# only its own window. After a split, the stored bars before that window stay on the old basis: SNDK's stored close
# "fell" $1,568.87 -> $200.08 on 08-20 and EMBJ's $78.73 -> $18.90 on 11-17, days on which nothing happened. The fake
# crash inflated ATR stops ~4x and held RSI at 15-20 for weeks (57 paper buys, one live). A top-up now compares its
# window with the stored bars on the same dates; a different basis means the source re-adjusted the history, so the
# ticker's whole history is fetched again and replaced, and its features are cleared (the features stage then
# recomputes them in full). A ticker that cannot be restated is flagged (symbols.data_quality = 'adjustment_break'),
# which keeps it out of every feature loader and so out of new entries, until a restatement succeeds.

BREAK_FLAG = "adjustment_break"


def _init_restatements(conn) -> None:
    conn.execute("""CREATE TABLE IF NOT EXISTS price_restatements (
        ticker TEXT, at TEXT, ratio REAL, rows_before INTEGER, rows_after INTEGER, status TEXT,
        PRIMARY KEY (ticker, at))""")
    conn.execute("""CREATE TABLE IF NOT EXISTS splits (
        ticker TEXT, date TEXT, ratio REAL, recorded_at TEXT, PRIMARY KEY (ticker, date))""")


def record_splits(conn, long_df) -> int:
    """Store the split events a fetch returned (yfinance 'Stock Splits': 2.0 for 2-for-1, 0.1 for 1-for-10). Our prices
    are back-adjusted for every split; a filing's share count is not. value_metrics multiplies the stored price on a
    filing date by the ratios of the splits after it to get the price as traded, so a reverse split after a filing no
    longer inflates that filing's market cap (a 1-for-35 microcap read 35x its size: the TNON case)."""
    from datetime import datetime, timezone
    import pandas as pd
    if long_df is None or long_df.empty or "stock splits" not in long_df.columns:
        return 0
    ev = long_df[pd.to_numeric(long_df["stock splits"], errors="coerce").fillna(0) > 0]
    if ev.empty:
        return 0
    _init_restatements(conn)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    conn.executemany("INSERT OR IGNORE INTO splits VALUES (?,?,?,?)",
                     [(r.ticker, pd.Timestamp(r.date).strftime("%Y-%m-%d"), float(r.ratio), now)
                      for r in ev.rename(columns={"stock splits": "ratio"}).itertuples(index=False)])
    return len(ev)


def record_dividends(conn, long_df) -> int:
    """Store the cash dividends a fetch returned (dividend_cols.py). Its closes are already marked down for them."""
    import dividend_cols
    import pandas as pd
    if long_df is None or long_df.empty or "dividends" not in long_df.columns:
        return 0
    paid = pd.to_numeric(long_df["dividends"], errors="coerce").fillna(0) > 0
    if not paid.any():
        return 0
    dividend_cols.init(conn)
    d = long_df[long_df["ticker"].isin(set(long_df.loc[paid, "ticker"]))].dropna(subset=["close"]).sort_values(["ticker", "date"])
    return dividend_cols.store(conn, [(t, *x) for t, g in d.groupby("ticker", sort=False)
                                      for x in dividend_cols.found(g["date"].to_numpy(), g["close"], g["dividends"], adjusted=True) if x[2] is not None])


def basis_ratio(conn, ticker: str, sub, n: int = 5) -> float | None:
    """Median of stored close / fetched close over the earliest `n` dates both hold: 1.0 when the source's adjustment
    basis is the one stored; None when nothing overlaps (a new ticker, or a gap wider than the window)."""
    import statistics
    import pandas as pd
    f = dict(zip(pd.to_datetime(sub["date"]).dt.strftime("%Y-%m-%d"), sub["close"].astype(float)))
    if not f:
        return None
    rows = conn.execute("SELECT date, close FROM prices WHERE ticker=? AND date>=? AND date<=? ORDER BY date",
                        (ticker, min(f), max(f))).fetchall()
    r = [float(c) / f[str(d)[:10]] for d, c in rows if str(d)[:10] in f and c and f[str(d)[:10]]][:n]
    return statistics.median(r) if r else None


MIN_SPLIT = 1.5            # smaller "splits" (stock dividends, spin-off factors of 1.01-1.13) cannot be told from a day's move


def fix_unadjusted(conn, df):
    """Adjust the bars before a split the SOURCE left unadjusted. Yahoo records EMBJ's 4-for-1 split on 2026-11-16 but its
    "adjusted" history still runs $78.73 -> $18.90 across it, so a re-fetch cannot repair it. For every recorded split
    (splits table) of at least 3-for-2 either way inside the frame: when the last close before it over the first close
    on or after it sits near the split ratio (within a third of the ratio's log distance from 1), the earlier bars are
    divided by the ratio (volume multiplied), as a source adjustment would. A split the source did adjust shows a ratio
    near 1 and is left alone; so is any ratio under MIN_SPLIT (on 12-17 a looser rule took SPGI's 1.057 spin-off factor
    for an unadjusted split). Applied to every fetch before it is compared or stored, so stored bars and later fetches
    agree."""
    import math
    import pandas as pd
    if df is None or df.empty:
        return df
    try:
        ev = conn.execute(f"SELECT ticker, date, ratio FROM splits WHERE ratio > 0 AND ratio != 1 AND ticker IN "
                          f"({','.join('?' * df['ticker'].nunique())})", list(df["ticker"].unique())).fetchall()
    except Exception:                                        # noqa: BLE001 — no splits table yet
        return df
    if not ev:
        return df
    df = df.copy()
    d = pd.to_datetime(df["date"]).dt.strftime("%Y-%m-%d")
    for tk, day, r in ev:
        lr = math.log(float(r))
        if abs(lr) < math.log(MIN_SPLIT):
            continue
        mine = df["ticker"] == tk
        before, after = mine & (d < str(day)[:10]), mine & (d >= str(day)[:10])
        if not before.any() or not after.any():
            continue
        c0 = float(df.loc[before].sort_values("date")["close"].iloc[-1])
        c1 = float(df.loc[after].sort_values("date")["close"].iloc[0])
        if c0 > 0 and c1 > 0 and abs(math.log(c0 / c1) - lr) < abs(lr) / 3:
            for col in ("open", "high", "low", "close"):
                if col in df.columns:
                    df.loc[before, col] = df.loc[before, col] / float(r)
            if "volume" in df.columns:
                df.loc[before, "volume"] = df.loc[before, "volume"] * float(r)
            log.info(f"  {tk}: the source left its {float(r):g}-for-1 split on {str(day)[:10]} unadjusted; adjusted here")
    return df


def _ingest(conn, long_df):
    """A fetched long frame, ready to compare and store: split and dividend events recorded first (the event row can carry no prices
    and would be dropped), rows without a close and in-progress bars dropped, splits the source left unadjusted fixed."""
    record_splits(conn, long_df)
    record_dividends(conn, long_df)
    return fix_unadjusted(conn, completed_bars(long_df.dropna(subset=["close"])))


def _replace_history(conn, ticker: str, sub, ratio: float | None) -> str:
    """Replace one ticker's stored bars with `sub` (its whole history as the source serves it now)."""
    from datetime import datetime, timezone
    import pandas as pd
    _init_restatements(conn)
    n0, first0 = conn.execute("SELECT COUNT(*), MIN(date) FROM prices WHERE ticker=?", (ticker,)).fetchone()
    status, n1 = None, 0
    if sub is None or sub.empty:
        status = "flagged: the source returned no history"
    else:
        first1 = pd.to_datetime(sub["date"]).min()
        if n0 and (len(sub) < 0.9 * n0 or first1 > pd.Timestamp(first0) + pd.Timedelta(days=31)):
            # the source now serves materially less history than is stored (a re-listing, a truncated series):
            # replacing would lose bars, keeping them would keep the break
            status = f"flagged: the source serves {len(sub):,} bars from {first1.date()}, {n0:,} stored from {first0}"
    if status is None:
        conn.execute("DELETE FROM prices WHERE ticker=?", (ticker,))
        n1 = storage.upsert_prices(conn, sub)
        conn.execute("DELETE FROM features WHERE ticker=?", (ticker,))
        conn.execute("UPDATE symbols SET data_quality=NULL WHERE ticker=? AND data_quality=?", (ticker, BREAK_FLAG))
        d = pd.to_datetime(sub["date"])
        storage.mark_done(conn, ticker, d.min().strftime("%Y-%m-%d"), d.max().strftime("%Y-%m-%d"), n1)
        status = "restated"
    else:
        conn.execute("UPDATE symbols SET data_quality=? WHERE ticker=? AND data_quality IS NULL", (BREAK_FLAG, ticker))
    conn.execute("INSERT OR REPLACE INTO price_restatements VALUES (?,?,?,?,?,?)",
                 (ticker, datetime.now(timezone.utc).isoformat(timespec="seconds"), ratio, n0, n1, status))
    return status


def restate(conn, ratios: dict, fetch, batch_size: int = 20) -> dict:
    """Fetch the whole history of each ticker in `ratios` ({ticker: stored/fetched ratio}) and replace its stored bars.
    `fetch(batch)` returns a raw yfinance frame or None. Returns {ticker: status}."""
    import pandas as pd
    out = {}
    for batch in chunked(sorted(ratios), batch_size):
        raw = fetch(batch)
        long_df = reshape_to_long(raw, batch) if raw is not None else pd.DataFrame()
        if not long_df.empty:
            long_df = _ingest(conn, long_df)
        for t in batch:
            sub = long_df[long_df["ticker"] == t] if not long_df.empty else None
            out[t] = _replace_history(conn, t, sub, ratios[t])
            log.info(f"  {t}: stored/source {ratios[t]:.4f} -> {out[t]}")
        conn.commit()
    return out


def run_backfill(config: dict, limit: int | None = None, retry_failed: bool = False,
                 batch_size: int | None = None, period_override: str | None = None,
                 top_up: bool = False) -> None:
    bcfg = config.get("backfill", {})
    # A top-up needs recent bars, not sixty years of them. Requesting `max` for
    # 13,000 tickers every morning would re-download the entire database daily
    # and get the account rate-limited within the hour; the upsert would discard
    # almost all of it. `3mo` covers any realistic gap including a long outage.
    period = period_override or (bcfg.get("top_up_period", "3mo") if top_up
                                 else bcfg.get("period", "max"))
    interval = bcfg.get("interval", "1d")
    batch_size = batch_size or bcfg.get("batch_size", 50)
    pause = bcfg.get("sleep_between_batches_sec", 1.0)
    attempts = bcfg.get("retry_attempts", 3)
    backoff = bcfg.get("retry_backoff_sec", 5)
    max_ticker_attempts = bcfg.get("max_ticker_attempts", 3)
    threads = bcfg.get("threads", True)
    rate_limit_pause = bcfg.get("rate_limit_backoff_sec", 60)
    max_strikes = bcfg.get("rate_limit_max_strikes", 5)
    empty_streak_limit = bcfg.get("empty_batches_before_stopping", 3)
    tolerance = float(bcfg.get("restate_tolerance", 0.002))

    throttle = Throttle(
        base_sec=pause,
        jitter_frac=bcfg.get("jitter_frac", 0.3),
        growth=bcfg.get("throttle_growth", 2.0),
        max_sec=bcfg.get("rate_limit_backoff_max_sec", 900),
    )

    conn = storage.connect(config["database"]["market_data_path"])
    storage.init_db(conn)

    symbols = get_all_us_symbols(config)
    storage.record_symbols(conn, symbols)
    all_tickers = [s["ticker"] for s in symbols]

    storage.seed_ingest_state(conn, all_tickers)

    if retry_failed:
        conn.execute("UPDATE ingest_state SET status='pending', attempts=0 WHERE status='failed'")
        conn.commit()
        log.info("Reset failed tickers to pending.")

    todo = storage.pending_tickers(conn, all_tickers, max_attempts=max_ticker_attempts)
    if top_up:
        # Daily mode. `pending` means "the initial load never finished this one",
        # which is empty once the historical load completes — so a daily re-run
        # of pending-only work is a silent no-op. Stale means "behind the last
        # session the market actually held", which is what a top-up asks.
        #
        # **The reference tickers are fetched first, unconditionally.** Staleness
        # used to be measured against MAX(date) over the same table being
        # updated, which is circular: level the universe at date D and nothing is
        # behind anything, so nothing is fetched and the database stops at D
        # forever. It limped along only because stragglers dragged the max
        # forward a day late — leaving 12,769 tickers at 2026-09-11 against a max
        # of 2026-09-14, SPY and AAPL among them.
        refs = [t for t in (bcfg.get("reference_tickers") or []) if t]
        as_of = last_market_session(refs)
        if as_of:
            log.info(f"Last confirmed market session: {as_of} (from {', '.join(refs)})")
        if as_of is None:
            # No reference data: fall back to the old behaviour rather than
            # treating an unknown reference as "nothing is stale", which would
            # silently skip the entire top-up.
            log.warning("No reference data — falling back to MAX(date), which "
                        "lags by a session. Check the reference tickers.")
        stale = storage.stale_tickers(conn, all_tickers, as_of=as_of,
                                      max_attempts=max_ticker_attempts)
        seen = set(todo)
        todo = todo + [t for t in stale if t not in seen]
        log.info(f"Top-up mode: {len(stale):,} tickers behind {as_of or 'the latest bar'}")
    # Count before --limit truncates, or the summary reports skipped tickers as
    # finished ones.
    outstanding = len(todo)
    done_already = len(all_tickers) - outstanding
    if limit:
        todo = todo[:limit]

    log.info(f"Universe {len(all_tickers)} tickers | {done_already} done | "
             f"{outstanding} outstanding | fetching {len(todo)} this run | period={period}")
    if not todo:
        log.info("Nothing to do.")
        conn.close()
        return

    started = time.time()
    ok = failed = rows_written = 0
    empty_streak = 0
    rate_limited = False
    to_restate = {}

    for i, batch in enumerate(chunked(todo, batch_size), start=1):
        if _interrupted:
            log.warning("Stopping before batch %d as requested.", i)
            break

        try:
            raw = fetch_batch(batch, period, interval, attempts, backoff, throttle,
                              rate_limit_pause, max_strikes, threads)
        except RateLimited as e:
            log.error(f"Sustained rate limiting ({e}). Stopping so progress is kept — "
                      f"re-run later and it will continue from here.")
            rate_limited = True
            break

        if raw is None:
            empty_streak += 1
            # Several empty batches in a row is far more likely to be throttling
            # than a genuine run of dataless tickers. Back off and stop rather
            # than burning attempts and marking real tickers failed.
            if empty_streak >= empty_streak_limit:
                throttle.penalize()
                log.error(f"{empty_streak} consecutive empty batches — treating as throttling. "
                          f"Stopping without marking these tickers failed; re-run later.")
                rate_limited = True
                break
            for t in batch:
                storage.mark_failed(conn, t, "batch download returned nothing")
            failed += len(batch)
            conn.commit()
            throttle.wait()
            continue

        empty_streak = 0

        long_df = reshape_to_long(raw, batch)

        if long_df.empty:
            for t in batch:
                storage.mark_failed(conn, t, "no rows after reshape")
            failed += len(batch)
        else:
            present = set(long_df.dropna(subset=["close"])["ticker"].unique())
            long_df = _ingest(conn, long_df)

            for ticker in batch:
                if ticker not in present:
                    # Symbol is in the listing directory but Yahoo serves nothing
                    # for it. Common for very recent listings.
                    storage.mark_failed(conn, ticker, "no data returned for ticker")
                    failed += 1
                    continue

                sub = long_df[long_df["ticker"] == ticker]
                if sub.empty:
                    # Only an in-progress bar came back — a listing too new to
                    # have a completed session. Not a failure; nothing to store.
                    continue
                if top_up:
                    ratio = basis_ratio(conn, ticker, sub)
                    if ratio is not None and abs(ratio - 1) > tolerance:
                        # the source re-adjusted this ticker's history: replace all of it below, never splice
                        to_restate[ticker] = ratio
                        continue
                n = storage.upsert_prices(conn, sub)
                storage.mark_done(conn, ticker, str(sub["date"].min())[:10],
                                  str(sub["date"].max())[:10], n)
                rows_written += n
                ok += 1

        # One commit per batch: the resumability boundary.
        conn.commit()

        elapsed = time.time() - started
        processed = ok + failed
        rate = processed / elapsed if elapsed else 0
        remaining = (len(todo) - processed) / rate if rate else 0
        log.info(
            f"batch {i} | {processed}/{len(todo)} tickers | {rows_written:,} rows | "
            f"{failed} failed | {rate:.1f} tickers/s | ETA {remaining/60:.1f} min"
        )

        throttle.wait()

    if to_restate and not (rate_limited or _interrupted):
        log.info(f"{len(to_restate)} tickers re-adjusted by the source (split or dividend): replacing their history")
        try:
            res = restate(conn, to_restate, lambda b: fetch_batch(b, "max", interval, attempts, backoff, throttle,
                                                                  rate_limit_pause, max_strikes, threads))
            log.info(f"restated {sum(v == 'restated' for v in res.values())}, "
                     f"flagged {sum(v != 'restated' for v in res.values())}")
        except RateLimited as e:      # the rest stay stale and are detected again on the next top-up
            log.error(f"restatement stopped on rate limiting ({e})")
            rate_limited = True

    log.info("-" * 60)
    log.info(f"Fetched {ok} tickers, {failed} failed, {rows_written:,} rows written "
             f"in {(time.time()-started)/60:.1f} min")
    log.info(f"prices table: {storage.price_stats(conn)}")
    log.info(f"ingest state: {storage.ingest_summary(conn)}")
    if _interrupted:
        log.warning("Run was interrupted — re-run to continue from here.")
    if rate_limited:
        log.warning("Run stopped on rate limiting — progress is saved. Wait a while, "
                    "then re-run to continue. Consider raising "
                    "backfill.sleep_between_batches_sec if it recurs.")
    conn.close()


def check_adjustments(config: dict, period: str = "1y", tolerance: float = 0.02, apply: bool = False,
                      limit: int | None = None) -> dict:
    """Find tickers whose stored history is on an older adjustment basis than the source's (team review 2026-12-16,
    P1.4): fetch `period` for every ticker the features use and compare it with the stored bars on its earliest dates.
    The daily top-up rewrites 3 months, so any split or dividend since a bar was stored shows here as a ratio != 1.
    Records the split events it sees (record_splits). With `apply`, every ticker off by more than `tolerance` has its
    whole history replaced (see restate)."""
    bcfg = config.get("backfill", {})
    throttle = Throttle(base_sec=bcfg.get("sleep_between_batches_sec", 1.0), jitter_frac=bcfg.get("jitter_frac", 0.3),
                        growth=bcfg.get("throttle_growth", 2.0), max_sec=bcfg.get("rate_limit_backoff_max_sec", 900))
    args = (bcfg.get("retry_attempts", 3), bcfg.get("retry_backoff_sec", 5), throttle,
            bcfg.get("rate_limit_backoff_sec", 60), bcfg.get("rate_limit_max_strikes", 5), bcfg.get("threads", True))
    conn = storage.connect(config["database"]["market_data_path"])
    tickers = storage.tickers_by_type(conn, config["universe"].get("feature_types") or ["common_stock"])
    tickers = tickers[:limit] if limit else tickers
    off = {}
    for i, batch in enumerate(chunked(tickers, bcfg.get("batch_size", 50)), start=1):
        if _interrupted:
            log.warning("stopped as requested: nothing is restated")
            apply = False
            break
        raw = fetch_batch(batch, period, "1d", *args)
        if raw is not None:
            long_df = _ingest(conn, reshape_to_long(raw, batch))     # records the split events this fetch saw
            conn.commit()
            for t in batch:
                sub = long_df[long_df["ticker"] == t] if not long_df.empty else None
                r = basis_ratio(conn, t, sub) if sub is not None and not sub.empty else None
                if r is not None and abs(r - 1) > tolerance:
                    off[t] = r
        if i % 20 == 0:
            log.info(f"checked {min(i * len(batch), len(tickers)):,}/{len(tickers):,}: {len(off)} off by > {tolerance:.1%}")
        throttle.wait()
    log.info(f"{len(off)} of {len(tickers):,} tickers are stored on an older adjustment basis (> {tolerance:.1%})")
    for t, r in sorted(off.items(), key=lambda kv: -abs(kv[1] - 1))[:40]:
        log.info(f"  {t:<8} stored/source {r:.4f}")
    if apply and off:
        res = restate(conn, off, lambda b: fetch_batch(b, "max", "1d", *args))
        log.info(f"restated {sum(v == 'restated' for v in res.values())}, "
                 f"flagged {sum(v != 'restated' for v in res.values())}; run build_features.py to recompute them")
    conn.close()
    return off


def show_status(config: dict) -> None:
    conn = storage.connect(config["database"]["market_data_path"])
    storage.init_db(conn)
    stats = storage.price_stats(conn)
    summary = storage.ingest_summary(conn)
    print(f"prices : {stats['rows']:,} rows | {stats['tickers']:,} tickers | "
          f"{stats['first_date']} -> {stats['last_date']}")
    print(f"ingest : {summary or 'nothing seeded yet'}")
    failures = conn.execute("""
        SELECT ticker, attempts, last_error FROM ingest_state
        WHERE status='failed' ORDER BY ticker LIMIT 10
    """).fetchall()
    if failures:
        print(f"\nfirst {len(failures)} failures:")
        for r in failures:
            print(f"  {r['ticker']:8s} attempts={r['attempts']}  {r['last_error']}")
    conn.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--limit", type=int, help="Only fetch this many tickers (for testing).")
    parser.add_argument("--batch-size", type=int, help="Override config batch size.")
    parser.add_argument("--retry-failed", action="store_true", help="Reset failed tickers and retry.")
    parser.add_argument("--top-up", action="store_true",
                        help="Daily mode: also fetch tickers whose last bar is "
                             "behind the newest bar in the table.")
    parser.add_argument("--period", help="Override the configured period, e.g. 5y, 1y, 5d. "
                                         "Used to rescue instruments too new for period=max.")
    parser.add_argument("--status", action="store_true", help="Show progress and exit.")
    parser.add_argument("--check-adjustments", action="store_true",
                        help="Compare a fresh --period (default 1y) fetch of every feature ticker with the stored bars "
                             "and list those on an older adjustment basis (splits, dividends).")
    parser.add_argument("--tolerance", type=float, default=0.02, help="--check-adjustments: ratio off by more than this")
    parser.add_argument("--apply", action="store_true", help="--check-adjustments: replace their whole history")
    args = parser.parse_args()

    config = load_config()
    runtime.be_nice()

    if args.status:
        show_status(config)
        return

    signal.signal(signal.SIGINT, _handle_interrupt)
    signal.signal(signal.SIGTERM, _handle_interrupt)
    if args.check_adjustments:
        check_adjustments(config, period=args.period or "1y", tolerance=args.tolerance, apply=args.apply,
                          limit=args.limit)
        return
    run_backfill(config, limit=args.limit, retry_failed=args.retry_failed,
                 batch_size=args.batch_size, period_override=args.period,
                 top_up=args.top_up)


if __name__ == "__main__":
    main()
