"""
Owns the market-data database (`data/market_data.db`).

This is the only module that writes SQL against it. Everything else goes through
these helpers, so schema changes have exactly one place to happen.

The prices and features in it are regenerable by re-running the backfill. The
append-only records beside them (orders, slots, trials, paper funds) are not:
`backup.GROUPS` names those.

Tables:
  prices        OHLCV bars, PK (ticker, date), upserted so reruns update rather
                than duplicate.
  features      Derived indicators, same key. Schema is created here but stays
                empty until the pipeline is repointed off Parquet.
  symbols       Ticker registry with first_seen / last_seen, so that from now on
                we can tell when a symbol leaves the listings.
  ingest_state  Per-ticker backfill progress. This is what makes the long
                backfill resumable.
"""
import runtime  # noqa: F401  — must precede numpy/pandas. Both modules
                #   have a __main__ block, so they are entry points too.
import json
import logging
import sqlite3
from datetime import date

import pandas as pd

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("storage")

PRICE_COLUMNS = ["ticker", "date", "open", "high", "low", "close", "volume", "source"]

# Stored alongside the indicators but deliberately NOT in FEATURE_COLS. These are
# tradeability filters, not model inputs — feeding liquidity to the classifier
# would let it learn "small illiquid names move more", which is exactly the
# artifact the filters exist to remove.
LIQUIDITY_COLS = ["dollar_volume_20"]


def connect(db_path: str) -> sqlite3.Connection:
    """
    Open the market-data database with settings tuned for a long bulk load.

    WAL keeps the database readable while a multi-hour backfill is writing.
    synchronous=NORMAL trades a little crash durability for a large speed gain,
    which is the right trade here: the data is re-fetchable, and the backfill is
    resumable anyway.
    """
    conn = sqlite3.connect(db_path, timeout=60.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute("PRAGMA temp_store=MEMORY")
    conn.execute("PRAGMA cache_size=-64000")  # ~64 MB page cache
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    """Create every table if absent. Safe to call on every run."""
    # WITHOUT ROWID: the primary key IS the access pattern (one ticker's bars in
    # date order), so the usual hidden rowid table would be a wasted second copy
    # of ~31M rows. STRICT rejects type-confused writes at insert time.
    conn.execute("""
        CREATE TABLE IF NOT EXISTS prices (
            ticker  TEXT    NOT NULL,
            date    TEXT    NOT NULL,
            open    REAL,
            high    REAL,
            low     REAL,
            close   REAL,
            volume  INTEGER,
            source  TEXT    NOT NULL DEFAULT 'yfinance',
            PRIMARY KEY (ticker, date)
        ) STRICT, WITHOUT ROWID
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS symbols (
            ticker        TEXT PRIMARY KEY,
            name          TEXT,
            exchange      TEXT,
            security_type TEXT,
            first_seen    TEXT NOT NULL,
            last_seen     TEXT NOT NULL,
            is_active     INTEGER NOT NULL DEFAULT 1
        ) STRICT
    """)
    # Migration for databases created before security_type existed. Cheaper and
    # far safer than rebuilding a table that took hours of downloads to fill.
    existing = {r[1] for r in conn.execute("PRAGMA table_info(symbols)")}
    if "security_type" not in existing:
        conn.execute("ALTER TABLE symbols ADD COLUMN security_type TEXT")
        log.info("Migrated symbols table: added security_type")
    if "data_quality" not in existing:
        conn.execute("ALTER TABLE symbols ADD COLUMN data_quality TEXT")
        log.info("Migrated symbols table: added data_quality")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_symbols_type ON symbols(security_type)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_symbols_quality ON symbols(data_quality)")

    conn.execute("""
        CREATE TABLE IF NOT EXISTS ingest_state (
            ticker      TEXT PRIMARY KEY,
            first_date  TEXT,
            last_date   TEXT,
            row_count   INTEGER NOT NULL DEFAULT 0,
            status      TEXT    NOT NULL DEFAULT 'pending',
            attempts    INTEGER NOT NULL DEFAULT 0,
            last_error  TEXT,
            updated_at  TEXT    NOT NULL
        ) STRICT
    """)

    # Progress queries scan by status; without this they table-scan 6k rows on
    # every batch.
    conn.execute("CREATE INDEX IF NOT EXISTS idx_ingest_status ON ingest_state(status)")

    conn.execute("""
        CREATE TABLE IF NOT EXISTS historical_listings (
            snapshot_date TEXT NOT NULL,
            ticker        TEXT NOT NULL,
            name          TEXT,
            security_type TEXT,
            exchange      TEXT,
            PRIMARY KEY (snapshot_date, ticker)
        ) STRICT, WITHOUT ROWID
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS archive_snapshots (
            key           TEXT PRIMARY KEY,
            snapshot_date TEXT NOT NULL,
            listings      INTEGER NOT NULL,
            fetched_at    TEXT NOT NULL
        ) STRICT
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_hist_ticker ON historical_listings(ticker)")

    # Walk-forward output. Each row was scored by a model trained only on data
    # preceding its date, so the whole table is a continuous out-of-sample series.
    conn.execute("""
        CREATE TABLE IF NOT EXISTS oos_predictions (
            ticker TEXT NOT NULL,
            date   TEXT NOT NULL,
            fold   TEXT NOT NULL,
            score  REAL NOT NULL,
            label  INTEGER NOT NULL,
            PRIMARY KEY (ticker, date)
        ) STRICT, WITHOUT ROWID
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS oos_folds (
            fold        TEXT PRIMARY KEY,
            train_start TEXT NOT NULL, train_end TEXT NOT NULL,
            test_start  TEXT NOT NULL, test_end  TEXT NOT NULL,
            n           INTEGER NOT NULL,
            auc         REAL,
            computed_at TEXT NOT NULL
        ) STRICT
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_oos_date ON oos_predictions(date)")

    # --- Experiment ledger -------------------------------------------------
    # One row per test, backtest or paper, ranked by money. Every idea this
    # project ever tries lands here so they can be compared on the only metric
    # that settles anything.
    conn.execute("""
        CREATE TABLE IF NOT EXISTS experiments (
            id            TEXT PRIMARY KEY,
            name          TEXT NOT NULL,
            kind          TEXT NOT NULL,        -- backtest | paper | live
            config        TEXT NOT NULL,        -- JSON snapshot of what was tested
            period_start  TEXT, period_end TEXT,
            n_trades      INTEGER NOT NULL DEFAULT 0,
            capital_usd   REAL,
            net_pnl_usd   REAL,                 -- THE number
            net_pnl_pct   REAL,
            gross_pnl_usd REAL,
            costs_usd     REAL,
            win_rate_pct  REAL,
            max_drawdown_pct REAL,
            avg_days_held REAL,
            notes         TEXT,
            created_at    TEXT NOT NULL
        ) STRICT
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS experiment_trades (
            experiment_id TEXT NOT NULL,
            ticker        TEXT NOT NULL,
            entry_date    TEXT NOT NULL,
            exit_date     TEXT,
            entry_price   REAL, exit_price REAL,
            shares        REAL,
            gross_pnl_usd REAL, costs_usd REAL, net_pnl_usd REAL,
            pnl_pct       REAL,
            exit_reason   TEXT,
            PRIMARY KEY (experiment_id, ticker, entry_date)
        ) STRICT, WITHOUT ROWID
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_exp_pnl ON experiments(net_pnl_usd DESC)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_exptrade_exp ON experiment_trades(experiment_id)")

    _init_features_table(conn)
    conn.commit()


def _init_features_table(conn: sqlite3.Connection) -> None:
    """
    Create the features table from the canonical column list.

    FEATURE_COLS lives in train_model.py, which owns it. Imported lazily so that
    `storage` stays importable without pulling in xgboost and scikit-learn.
    """
    from train_model import FEATURE_COLS

    cols = ",\n            ".join(f"{c} REAL" for c in FEATURE_COLS + LIQUIDITY_COLS)
    conn.execute(f"""
        CREATE TABLE IF NOT EXISTS features (
            ticker TEXT NOT NULL,
            date   TEXT NOT NULL,
            {cols},
            PRIMARY KEY (ticker, date)
        ) STRICT, WITHOUT ROWID
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS features_date ON features (date, ticker)")
    # Migrate any column the canonical list has gained since the table was made.
    #
    # This used to cover LIQUIDITY_COLS only, so adding an indicator to
    # FEATURE_COLS silently did nothing to an existing database: the CREATE was
    # a no-op because the table existed, and the new column was never added.
    # Everything downstream then read NaN without complaint. Covering both lists
    # means a new indicator needs one edit, in train_model.py, and nothing else.
    have = {r[1] for r in conn.execute("PRAGMA table_info(features)")}
    for c in FEATURE_COLS + LIQUIDITY_COLS:
        if c not in have:
            conn.execute(f"ALTER TABLE features ADD COLUMN {c} REAL")
            log.info(f"Migrated features table: added {c}")
    conn.commit()


# --------------------------------------------------------------------------
# Prices
# --------------------------------------------------------------------------

_UPSERT_PRICES = """
    INSERT INTO prices (ticker, date, open, high, low, close, volume, source)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ON CONFLICT(ticker, date) DO UPDATE SET
        open=excluded.open, high=excluded.high, low=excluded.low,
        close=excluded.close, volume=excluded.volume, source=excluded.source
"""


def is_valid_ohlcv(frame: pd.DataFrame) -> pd.Series:
    """
    Boolean mask of rows that are physically possible prices.

    yfinance's `auto_adjust=True` back-adjusts historical prices for splits and
    dividends. Where the cumulative adjustment exceeds the original price the
    result goes *negative*, and negating the values also inverts high/low
    ordering. Observed on 3 of 6,169 tickers (VATE, CBIO, DEC) — rare, but a
    negative price silently poisons every indicator computed from it, and the
    Strategy Lab searches hard enough to find and exploit exactly this kind of
    artifact. Rejected at write time rather than filtered downstream, so the
    database never holds an impossible bar.
    """
    return (
        frame["close"].notna()
        & (frame["close"] > 0)
        & (frame["open"] > 0)
        & (frame["high"] > 0)
        & (frame["low"] > 0)
        & (frame["high"] >= frame["low"])
    )


def upsert_prices(conn: sqlite3.Connection, df: pd.DataFrame, source: str = "yfinance") -> int:
    """
    Upsert a long-format OHLCV frame (one row per ticker/date).

    Returns rows written. Re-running with the same data updates in place and
    leaves the row count unchanged — the idempotency the project requires of
    every pipeline stage. Rows failing `is_valid_ohlcv` are rejected and logged.
    """
    if df.empty:
        return 0

    frame = df.copy()
    frame["date"] = pd.to_datetime(frame["date"]).dt.strftime("%Y-%m-%d")

    valid = is_valid_ohlcv(frame)
    if not valid.all():
        rejected = frame.loc[~valid]
        for ticker, n in rejected["ticker"].value_counts().items():
            log.warning(f"{ticker}: rejected {n} rows with impossible prices (negative or high<low)")
        frame = frame.loc[valid]
        if frame.empty:
            return 0

    rows = []
    for r in frame.itertuples(index=False):
        volume = getattr(r, "volume", None)
        rows.append((
            str(r.ticker),
            str(r.date),
            _as_float(r.open), _as_float(r.high), _as_float(r.low), _as_float(r.close),
            None if pd.isna(volume) else int(volume),
            source,
        ))

    conn.executemany(_UPSERT_PRICES, rows)
    return len(rows)


def _as_float(v):
    return None if pd.isna(v) else float(v)


def price_stats(conn: sqlite3.Connection) -> dict:
    row = conn.execute("""
        SELECT COUNT(*) AS rows, COUNT(DISTINCT ticker) AS tickers,
               MIN(date) AS first_date, MAX(date) AS last_date
        FROM prices
    """).fetchone()
    return dict(row)


def load_prices(conn: sqlite3.Connection, ticker: str, last_n: int | None = None) -> pd.DataFrame:
    """One ticker's history in date order, shaped for `features.py`: all of it, or its newest `last_n` bars."""
    if not last_n:
        return pd.read_sql_query(
            "SELECT ticker, date, open, high, low, close, volume "
            "FROM prices WHERE ticker = ? ORDER BY date",
            conn, params=(ticker,),
        )
    df = pd.read_sql_query(
        "SELECT ticker, date, open, high, low, close, volume "
        "FROM prices WHERE ticker = ? ORDER BY date DESC LIMIT ?",
        conn, params=(ticker, int(last_n)),
    )
    return df.iloc[::-1].reset_index(drop=True)


# --------------------------------------------------------------------------
# Features
# --------------------------------------------------------------------------

def upsert_features(conn: sqlite3.Connection, df: pd.DataFrame) -> int:
    """
    Upsert computed indicators, keyed on (ticker, date) like prices.

    Only the canonical FEATURE_COLS are stored. `compute_features_for_ticker`
    also emits intermediates (bb_upper, obv, obv_sma_20, vol_sma_20) that the
    model does not consume; keeping them would mean the table and the model
    disagreeing about what a feature is.
    """
    from train_model import FEATURE_COLS

    if df.empty:
        return 0

    stored = FEATURE_COLS + [c for c in LIQUIDITY_COLS if c in df.columns]
    cols = ["ticker", "date"] + stored
    frame = df.copy()
    frame["date"] = pd.to_datetime(frame["date"]).dt.strftime("%Y-%m-%d")
    frame = frame[cols]

    placeholders = ",".join("?" * len(cols))
    updates = ",".join(f"{c}=excluded.{c}" for c in stored)
    sql = (f"INSERT INTO features ({','.join(cols)}) VALUES ({placeholders}) "
           f"ON CONFLICT(ticker, date) DO UPDATE SET {updates}")

    # NaN is normal here — every rolling indicator is undefined for its warm-up
    # window — but sqlite3 has no NaN, so it must become NULL explicitly.
    frame = frame.astype(object).where(pd.notna(frame), None)
    conn.executemany(sql, list(frame.itertuples(index=False, name=None)))
    return len(frame)


MIN_BARS_FOR_FEATURES = 210  # 200-day SMA warm-up


def tickers_needing_features(conn: sqlite3.Connection, min_bars: int = MIN_BARS_FOR_FEATURES,
                             types: list[str] | None = None) -> list[str]:
    """
    Tickers whose features are missing or stale *and* that have enough history
    to compute any.

    Compares the latest feature date against the latest price date per ticker,
    so this is derived state rather than a progress table that could drift out
    of sync with reality. Re-running after new prices arrive picks up exactly
    the tickers that moved.

    The `min_bars` floor matters for honesty as much as efficiency. Tickers listed
    too recently for a 200-day SMA to warm up will never produce a feature row.
    Counting them as outstanding would leave the status output permanently
    reporting unfinished work on a database that is in fact complete — and would
    re-read all of them on every run forever.

    `types` restricts to security types worth indicating at all. Rolling
    indicators on a warrant or a corporate note are arithmetic without meaning.
    """
    params: list = [min_bars]
    type_clause = ""
    if types:
        type_clause = f"""
          AND p.ticker IN (SELECT ticker FROM symbols
                           WHERE security_type IN ({",".join("?" * len(types))}))"""
        params += list(types)

    # Staleness is a row-count comparison, not a max-date one. compute_features_
    # for_ticker emits one row per price bar, so equal counts mean up to date.
    # Comparing latest dates instead would miss history added at the *start* —
    # which is exactly what switching the pull from 20y to max does, leaving
    # every already-computed ticker looking current while missing years of bars.
    # Counted on the small (date, ticker) index: the table itself is 8 GB (80 s against 8, Stage AE3).
    rows = conn.execute(f"""
        SELECT p.ticker
        FROM (SELECT ticker, COUNT(*) AS bars FROM prices GROUP BY ticker) p
        LEFT JOIN (SELECT ticker, COUNT(*) AS feats FROM features INDEXED BY features_date GROUP BY ticker) f
          ON p.ticker = f.ticker
        WHERE p.bars >= ?
          {type_clause}
          AND (f.feats IS NULL OR f.feats <> p.bars)
        ORDER BY p.ticker
    """, params).fetchall()
    return [r["ticker"] for r in rows]


def feature_ineligible_count(conn: sqlite3.Connection, min_bars: int = MIN_BARS_FOR_FEATURES,
                             types: list[str] | None = None) -> int:
    """Tickers of the given types that have prices but too little history for features."""
    clause, params = "", []
    if types:
        clause = (f" AND ticker IN (SELECT ticker FROM symbols "
                  f"WHERE security_type IN ({','.join('?' * len(types))}))")
        params = list(types)
    params.append(min_bars)  # bound last: the HAVING placeholder trails the IN list

    return conn.execute(
        f"SELECT COUNT(*) FROM (SELECT ticker FROM prices WHERE 1=1{clause} "
        f"GROUP BY ticker HAVING COUNT(*) < ?)",
        params,
    ).fetchone()[0]


def prune_features_of_excluded_types(conn: sqlite3.Connection, types: list[str]) -> int:
    """
    Delete feature rows for security types no longer in `feature_types`.

    Narrowing the configured types otherwise leaves orphans behind: rows computed
    under a previous, wider setting that nothing will ever refresh again. They are
    worse than absent, because they look like current data while having been
    derived from whatever price history existed when they were written.
    """
    if not types:
        return 0
    placeholders = ",".join("?" * len(types))
    n = conn.execute(f"""
        DELETE FROM features WHERE ticker IN (
            SELECT ticker FROM symbols WHERE security_type NOT IN ({placeholders})
        )
    """, types).rowcount
    if n:
        conn.commit()
        log.info(f"Pruned {n:,} feature rows for security types outside feature_types")
    return n


def features_last_dates(conn: sqlite3.Connection, tickers: list) -> dict:
    """{ticker: newest feature date} for those of `tickers` that have features. One key lookup each."""
    got = ((t, conn.execute("SELECT MAX(date) FROM features WHERE ticker=?", (t,)).fetchone()[0]) for t in tickers)
    return {t: str(d)[:10] for t, d in got if d}


def feature_stats(conn: sqlite3.Connection) -> dict:
    row = conn.execute("""
        SELECT COUNT(*) AS rows, COUNT(DISTINCT ticker) AS tickers,
               MIN(date) AS first_date, MAX(date) AS last_date
        FROM features
    """).fetchone()
    return dict(row)


CHUNK_ROWS = 500_000


def _read_downcast(conn, sql, params, feature_cols, chunk_rows: int = CHUNK_ROWS) -> pd.DataFrame:
    """
    Read a large result set in chunks, narrowing dtypes as each chunk arrives.

    This is the difference between fitting in memory and being OOM-killed, and
    the reason is not obvious: `pd.read_sql_query` materialises the *entire*
    result set as Python objects before it builds a DataFrame. Every float is a
    24-byte Python object inside a tuple, so downcasting afterwards is far too
    late — the peak has already happened.

    Measured on this database: a 2.6M-row query produced a 0.25 GB frame with a
    4.32 GB peak, a ratio of 17.5x. Extrapolated to the 12M-row training set that
    is roughly 20 GB, against 11.7 GB of RAM. Two runs were killed at 10.4 GB
    resident before this was found.

    Reading in chunks caps the object-overhead peak at one chunk's worth, so peak
    tracks the final frame instead of the row count.
    """
    frames = []
    for chunk in pd.read_sql_query(sql, conn, params=params, chunksize=chunk_rows):
        for c in feature_cols:
            chunk[c] = chunk[c].astype("float32")
        if "close" in chunk:
            chunk["close"] = chunk["close"].astype("float32")
        if "label" in chunk:
            chunk["label"] = chunk["label"].astype("int8")
        if "ticker" in chunk:
            chunk["ticker"] = chunk["ticker"].astype("category")
        if "date" in chunk:
            chunk["date"] = pd.to_datetime(chunk["date"])
        frames.append(chunk)

    if not frames:
        return pd.DataFrame(columns=["ticker", "date", "close", *feature_cols])
    df = pd.concat(frames, ignore_index=True, copy=False)
    del frames
    # Categories are per-chunk until unified; without this the column keeps one
    # category set per chunk and costs more than the plain strings it replaced.
    if "ticker" in df:
        df["ticker"] = df["ticker"].astype("category")
    return df


def _feature_where(feature_cols, types, start_date, end_date,
                   min_price=None, min_dollar_volume=None):
    """Shared WHERE clause and bound parameters for the feature loaders."""
    where = [f"f.{c} IS NOT NULL" for c in feature_cols]
    params: list = []
    if min_price is not None:
        where.append("p.close >= ?"); params.append(float(min_price))
    if min_dollar_volume is not None:
        where.append("f.dollar_volume_20 >= ?"); params.append(float(min_dollar_volume))
    if types:
        where.append(f"f.ticker IN (SELECT ticker FROM symbols "
                     f"WHERE security_type IN ({','.join('?' * len(types))}) "
                     f"AND data_quality IS NULL)")
        params += list(types)
    if start_date:
        where.append("f.date >= ?"); params.append(start_date)
    if end_date:
        where.append("f.date <= ?"); params.append(end_date)
    return " AND ".join(where), params


def feature_dates(conn: sqlite3.Connection, types: list[str] | None = None,
                  start_date: str | None = None, end_date: str | None = None) -> list[str]:
    """
    Distinct dates with usable feature rows, in order.

    Cheap enough to run before loading anything, which is the point: the
    train/test boundary can be chosen from dates alone, so each side is loaded
    separately and the full frame never exists in memory at once.
    """
    clause = []
    params: list = []
    if types:
        clause.append(f"ticker IN (SELECT ticker FROM symbols "
                      f"WHERE security_type IN ({','.join('?' * len(types))}) "
                      f"AND data_quality IS NULL)")
        params += list(types)
    if start_date:
        clause.append("date >= ?"); params.append(start_date)
    if end_date:
        clause.append("date <= ?"); params.append(end_date)
    sql = "SELECT DISTINCT date FROM features"
    if clause:
        sql += " WHERE " + " AND ".join(clause)
    return [r[0] for r in conn.execute(sql + " ORDER BY date", params).fetchall()]


def count_labeled_rows(conn: sqlite3.Connection, feature_cols: list[str],
                       types: list[str] | None = None,
                       start_date: str | None = None,
                       end_date: str | None = None,
                       min_price: float | None = None,
                       min_dollar_volume: float | None = None) -> int:
    """Row count for a prospective load — so memory can be budgeted before committing to it."""
    where, params = _feature_where(feature_cols, types, start_date, end_date,
                                   min_price, min_dollar_volume)
    return conn.execute(
        f"SELECT COUNT(*) FROM features f JOIN prices p "
        f"ON f.ticker = p.ticker AND f.date = p.date WHERE {where}", params
    ).fetchone()[0]


def load_labeled_frame(conn: sqlite3.Connection, feature_cols: list[str],
                       horizon_days: int, up_threshold_pct: float,
                       types: list[str] | None = None,
                       start_date: str | None = None,
                       end_date: str | None = None,
                       sample_per_mille: int | None = None,
                       min_price: float | None = None,
                       min_dollar_volume: float | None = None) -> pd.DataFrame:
    """
    Features, close, and the forward-return label — labelled in SQL, not pandas.

    Doing the label in SQL matters for memory, not elegance. The pandas version
    (`sort_values` then `groupby.shift`) copies the entire frame twice, and at
    15M rows that was the difference between fitting and being OOM-killed with
    10.4 GB resident. A `LEAD()` window does it inside SQLite with no Python-side
    copy at all.

    It also purges the boundary for free: `LEAD` returns NULL for the final
    `horizon_days` rows of each ticker in the loaded range, so those rows drop
    out. Load the train range and the test range separately and no training
    label can reach into the test period.

    Dates come back as `datetime64`, never strings — 15M Python strings cost
    about 1.5 GB on their own.
    """
    horizon = int(horizon_days)          # interpolated, so force it to an int
    where, params = _feature_where(feature_cols, types, start_date, end_date,
                                   min_price, min_dollar_volume)

    # Subsample in SQL, not pandas. Sampling after loading would not help: the
    # peak happens while the full result set is still a pile of Python objects.
    # Applied to `base` so the LEAD window still sees every row — sampling before
    # the window would compute forward returns across gaps and silently corrupt
    # every label.
    sample_clause = ""
    if sample_per_mille is not None and sample_per_mille < 1000:
        sample_clause = f" AND (abs(random()) % 1000) < {int(sample_per_mille)}"
    cols = ", ".join(f"f.{c}" for c in feature_cols)
    sel = ", ".join(feature_cols)

    sql = f"""
        WITH base AS (
            SELECT f.ticker, f.date, p.close, {cols}
            FROM features f JOIN prices p ON f.ticker = p.ticker AND f.date = p.date
            WHERE {where}
        ), lab AS (
            SELECT *, LEAD(close, {horizon}) OVER (
                          PARTITION BY ticker ORDER BY date) AS future_close
            FROM base
        )
        SELECT ticker, date, close, {sel},
               CASE WHEN (future_close / close - 1) * 100 >= ? THEN 1 ELSE 0 END AS label
        FROM lab
        WHERE future_close IS NOT NULL AND close > 0{sample_clause}
    """
    return _read_downcast(conn, sql, params + [up_threshold_pct], feature_cols)


def frame_memory_gb(df: pd.DataFrame) -> float:
    return float(df.memory_usage(deep=True).sum()) / 1e9


def available_memory_gb() -> float:
    """Read MemAvailable from /proc — no psutil dependency needed."""
    try:
        with open("/proc/meminfo") as f:
            for line in f:
                if line.startswith("MemAvailable:"):
                    return int(line.split()[1]) / 1e6
    except OSError:
        pass
    return float("inf")


def load_training_frame(conn: sqlite3.Connection, feature_cols: list[str],
                       types: list[str] | None = None,
                       start_date: str | None = None,
                       end_date: str | None = None,
                       min_price: float | None = None,
                       min_dollar_volume: float | None = None,
                       include_liquidity: bool = False,
                       include_open: bool = False) -> pd.DataFrame:
    """
    Features joined to close price, for model training and backtesting.

    `include_liquidity` adds `dollar_volume_20`, which the cost model needs to
    estimate spreads. Off by default so training never sees it — a classifier
    given liquidity would learn "thin names move more", which is the artifact the
    liquidity floors exist to remove.

    `include_open` adds the opening price, which the simulator needs to fill
    orders on the bar AFTER a signal. Also off by default, and for the same kind
    of reason: a model handed the open of the bar it is predicting has been given
    part of the answer.

    Two memory choices matter at this scale. Indicators come back as `float32`,
    which halves ~15M rows from 2.5 GB to 1.25 GB at no cost to a model that
    trains in single precision anyway. And `ticker` becomes a pandas categorical
    — as plain strings, 15M Python objects would dwarf the numeric data they
    label.

    Rows with any null indicator are excluded here rather than downstream, so the
    caller receives only usable rows.
    """
    select_cols = list(feature_cols) + (["dollar_volume_20"] if include_liquidity else [])
    cols = ", ".join(f"f.{c}" for c in select_cols)
    # Quoted: `open` is a keyword in enough SQL dialects to be worth not finding
    # out about on a different engine.
    price_cols = 'p.close, p."open" AS open' if include_open else "p.close"
    where_sql, params = _feature_where(feature_cols, types, start_date, end_date,
                                       min_price, min_dollar_volume)
    where = [where_sql]

    sql = (f"SELECT f.ticker, f.date, {price_cols}, {cols} "
           f"FROM features f JOIN prices p ON f.ticker = p.ticker AND f.date = p.date "
           f"WHERE {' AND '.join(where)}")

    return _read_downcast(conn, sql, params, feature_cols)


FUNDAMENTAL_PANEL_COLS = ("piotroski_f", "book_to_market", "gross_profitability",
                          "chs_distress", "asset_growth", "accruals", "roa",
                          "earnings_yield", "net_share_issuance", "debt_to_equity",
                          "cash_to_assets", "altman_z", "fcf_to_price", "rd_to_assets", "market_cap")
# Earnings surprise (sue_features.py): its own point-in-time table, joined beside the
# fundamentals. sue_age is calendar days since the filing (rows only up to 63 days).
SUE_COLS = ("sue", "sue_age")
# Columns attach_fundamentals adds beyond the two tables above. One list, read by
# every loader that decides whether a rule needs the attached panel: a rule reading
# a column its loader never attached evaluates to NaN and silently never trades
# (survivorship_backtest missed alpha / short volume / analog until 2026-09-27).
ATTACHED_COLS = ("alpha_252", "short_volume_ratio_20", "analog_p_up", "analog_mean", "analog_q10",
                 "composite", "insider_buy_usd_90", "insider_buyers_90", "opp_buyers_90",
                 "congress_buyers_90", "congress_sellers_90")
PANEL_COLS = FUNDAMENTAL_PANEL_COLS + SUE_COLS + ATTACHED_COLS
# Columns with a module of their own, worked out only when a rule names them (there are about 190).
OWN = {"pat_": "patterns", "fil_": "filing_ratios", "ind_": "industry_cols", "evt_": "event_cols", "shr_": "volume_cols",
       "run_": "run_model", "dnn_": "deep_model", "div_": "dividend_cols",
       "guru_": "guru_cols", "inst_": "inst_cols", "txt_": "wording_cols"}


def own_columns(names) -> list:
    """The columns among `names` that have a module of their own."""
    return sorted(c for c in names if c.startswith(tuple(OWN)))


def needs_panel(genome) -> bool:
    """True when a genome's rules read any column attach_fundamentals provides."""
    text = genome if isinstance(genome, str) else json.dumps(genome)
    return any(f'"{c}"' in text for c in PANEL_COLS) or any(f'"{p}' in text for p in OWN)


def columns_read(genomes) -> set:
    """Every column name a set of genomes' rules read ({"col": NAME} nodes)."""
    import re
    out = set()
    for g in genomes:
        out |= set(re.findall(r'"col":\s*"([^"]+)"', g if isinstance(g, str) else json.dumps(g)))
    return out


def attach_own(conn: sqlite3.Connection, df: "pd.DataFrame", names) -> "pd.DataFrame":
    """Add the columns among `names` that have a module of their own (OWN)."""
    import importlib
    for prefix, module in OWN.items():
        mine = [c for c in own_columns(names) if c.startswith(prefix)]
        if mine:
            df = importlib.import_module(module).attach(conn, df, mine)
    return df


def ensure_own(conn: sqlite3.Connection, df: "pd.DataFrame", genomes) -> None:
    """The same for the columns these genomes read and `df` lacks, written INTO `df`, which others may share."""
    import warnings
    missing = [c for c in own_columns(columns_read(genomes)) if c not in df.columns]
    if missing:
        got = attach_own(conn, df[["ticker", "date"]].reset_index(drop=True), missing)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", pd.errors.PerformanceWarning)     # column by column on purpose: `df` is shared
            for c in missing:
                df[c] = got[c].to_numpy()


def attach_fundamentals(conn: sqlite3.Connection, df: "pd.DataFrame",
                        cols=FUNDAMENTAL_PANEL_COLS, extras=None) -> "pd.DataFrame":
    """
    Join point-in-time fundamentals onto a (ticker, date) frame.

    `daily_fundamentals` is already lagged to the first session each filing was
    tradeable, so an exact (ticker, date) join is point-in-time by
    construction. A missing row stays NaN — never zero: a company with no
    filing is not a company with zero earnings. One loader for backtest and
    paper trading, so a fundamental rule sees the same columns in both; a
    genome reading a column the frame lacks evaluates to NaN and never fires,
    which is indistinguishable from "no signal today".
    """
    import pandas as pd
    if df.empty:
        return df
    # `extras`: the attached columns wanted (None = all, the default for callers that do
    # not know). Each attached group is ~3M float32 values on a 4-year panel, and
    # attaching every group for every run took the survivorship backtest past its 6 GB
    # cap (OOM, 09-27 rehearsal) — so a caller that knows its strategies' columns asks for
    # those only. Fundamentals are limited the same way through `cols`. The pattern columns (OWN) are
    # never part of "all": name them in `extras`, or add them afterwards with ensure_own.
    want = None if extras is None else set(extras)

    def wanted(*names):
        return want is None or any(n in want for n in names)

    if want is not None:
        cols = [c for c in cols if c in want]
    lo, hi = str(df["date"].min())[:10], str(df["date"].max())[:10]
    tickers = df["ticker"].astype(str).unique().tolist()
    parts = []
    for i in (range(0, len(tickers), 900) if cols else ()):   # no fundamentals wanted: no query
        chunk = tickers[i:i + 900]
        ph = ",".join("?" * len(chunk))
        parts.append(pd.read_sql_query(
            f"SELECT ticker, date, {', '.join(cols)} FROM daily_fundamentals "
            f"WHERE date BETWEEN ? AND ? AND ticker IN ({ph})", conn, params=(lo, hi, *chunk)))
    f = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=["ticker", "date", *cols])
    for c in cols:
        f[c] = pd.to_numeric(f[c], errors="coerce").astype("float32")
    left = df.copy()
    left["_d"] = left["date"].astype(str).str[:10]
    left["_t"] = left["ticker"].astype(str)
    f = f.rename(columns={"date": "_d", "ticker": "_t"})
    out = left.merge(f, on=["_t", "_d"], how="left")
    if wanted(*SUE_COLS) and conn.execute("SELECT 1 FROM sqlite_master WHERE name='daily_sue'").fetchone():
        sparts = []
        for i in range(0, len(tickers), 900):
            chunk = tickers[i:i + 900]
            ph = ",".join("?" * len(chunk))
            sparts.append(pd.read_sql_query(
                f"SELECT ticker AS _t, date AS _d, sue, sue_age FROM daily_sue "
                f"WHERE date BETWEEN ? AND ? AND ticker IN ({ph})", conn, params=(lo, hi, *chunk)))
        sf = pd.concat(sparts, ignore_index=True) if sparts else pd.DataFrame(columns=["_t", "_d", *SUE_COLS])
        for c in SUE_COLS:
            sf[c] = pd.to_numeric(sf[c], errors="coerce").astype("float32")
        out = out.merge(sf, on=["_t", "_d"], how="left")
    if wanted("alpha_252"):
        out = _attach_alpha(conn, out, tickers, lo, hi)
    if wanted("short_volume_ratio_20"):
        import short_volume
        out = short_volume.attach(conn, out, lo, hi, tickers)   # FINRA short-sale volume, 20 sessions
    if wanted("analog_p_up", "analog_mean", "analog_q10"):
        import analog
        out = analog.attach(out, lo, hi, tickers)                # Stage P: what similar past setups did next
    if wanted("composite"):
        import composite
        out = composite.attach(conn, out)                        # Stage S: IC-weighted multi-signal score
    if wanted("insider_buy_usd_90", "insider_buyers_90", "opp_buyers_90"):
        import insider
        out = insider.attach(conn, out)                          # O-ins: SEC Form 4 insider buying, 90 days
    if wanted("congress_buyers_90", "congress_sellers_90"):
        import congress_trades
        out = congress_trades.attach(conn, out)                  # O-pol: House members' disclosed trades, 90 days
    return attach_own(conn, out.drop(columns=["_t", "_d"]), want or ())


def _attach_alpha(conn, out, tickers, lo, hi):
    """alpha_252: the newest one-year CAPM alpha (risk_metrics, sampled every 21
    sessions) at or before each date — point-in-time by construction."""
    import pandas as pd
    cols = [r[1] for r in conn.execute("PRAGMA table_info(risk_metrics)")]
    if "alpha" not in cols:
        out["alpha_252"] = float("nan")
        return out
    start = (pd.Timestamp(lo) - pd.Timedelta(days=45)).strftime("%Y-%m-%d")
    parts = []
    for i in range(0, len(tickers), 900):
        chunk = tickers[i:i + 900]
        ph = ",".join("?" * len(chunk))
        parts.append(pd.read_sql_query(
            f"SELECT ticker AS _t, date AS _rd, alpha AS alpha_252 FROM risk_metrics "
            f"WHERE date BETWEEN ? AND ? AND alpha IS NOT NULL AND ticker IN ({ph})",
            conn, params=(start, hi, *chunk)))
    r = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
    if r.empty:
        out["alpha_252"] = float("nan")
        return out
    r["_k"] = pd.to_datetime(r["_rd"])
    r["alpha_252"] = r["alpha_252"].astype("float32")
    out["_k"] = pd.to_datetime(out["_d"])
    out["_i"] = range(len(out))
    m = pd.merge_asof(out.sort_values("_k"), r.sort_values("_k")[["_t", "_k", "alpha_252"]],
                      on="_k", by="_t", direction="backward")
    return m.sort_values("_i").drop(columns=["_k", "_i"]).reset_index(drop=True)


def load_exit_prices(conn: sqlite3.Connection, tickers, start_date: str,
                     end_date: str) -> "pd.DataFrame":
    """
    Unfiltered closes for pricing exits, over a window.

    Entries are chosen from the tradeable universe; **exits are not**. A position
    already open must be priced wherever the stock goes, including below the
    $5 floor it can no longer be bought at. Pricing exits inside the filtered
    frame caps every loss at the boundary: measured on the search's best
    strategy, that inflated net P&L from +$7,575 to +$26,065 and lifted the win
    rate from 49.2% to 60.7%, because a company falling from $6 to $0.20 booked
    its exit near $5.50.

    Returns ticker/date/close/open and nothing else. High and low are
    deliberately absent: this account cannot act on an intraday level. Stops here
    are checked against a daily close and exited by market order, so a low that
    pierced a stop and recovered by the close is not an event this system could
    have traded, and modelling it would invent an exit that never existed.

    `open` is here because fills happen on the bar AFTER the signal. A position
    already open has to be priced wherever the stock goes, which is why this
    reads the unfiltered series — the same reason the closes are here.
    """
    where, params = "date BETWEEN ? AND ? AND close > 0", [start_date, end_date]
    if tickers is not None:                    # by ticker: the date alone reads the whole table (Stage AE3)
        where = "ticker IN (SELECT value FROM json_each(?)) AND " + where
        params.insert(0, json.dumps(sorted(set(map(str, tickers)))))
    df = pd.read_sql_query(f'SELECT ticker, date, close, "open" AS open FROM prices WHERE {where}', conn, params=params)
    return df


def latest_market_caps(conn: sqlite3.Connection) -> dict:
    """
    Newest known market cap per ticker, from the most recent filing.

    Point-in-time by construction: `value_metrics._market_cap` multiplies shares
    taken FROM a filing by the price ON that filing's date. Stale between
    filings, which is fine for a size floor — a company does not cross $100M and
    back between quarters without the price moving enough to notice.

    Coverage is 2,224 of the 3,042 tickers that clear the tradeability floors.
    The 818 without a cap are not junk — median price $30.74 — they are mostly
    issuers whose filings this database has not parsed. Callers decide what to do
    with an unknown; see `risk.require_known_market_cap`.
    """
    rows = conn.execute("""
        SELECT ticker, market_cap FROM fundamentals f
        WHERE f.filed = (SELECT MAX(f2.filed) FROM fundamentals f2
                         WHERE f2.ticker = f.ticker)
          AND market_cap IS NOT NULL AND market_cap > 0
    """).fetchall()
    return {r["ticker"]: float(r["market_cap"]) for r in rows}


def reference_as_of(conn: sqlite3.Connection, reference_tickers: list[str]) -> str | None:
    """
    The last session the market is known to have held, from reference tickers.

    SPY and friends trade every session without exception, so the newest bar
    among them is the newest bar that *should* exist for every active listing.
    Using them instead of `MAX(date)` breaks the circularity described in
    `stale_tickers`: the reference advances because the market moved, not
    because some unrelated straggler happened to be refetched.

    The caller must fetch these tickers unconditionally BEFORE asking, or the
    reference is as stale as everything else and nothing is gained.

    Returns None when no reference ticker has data, so the caller can fall back
    rather than treat a missing reference as "nothing is stale" — the failure
    mode this whole function exists to remove.
    """
    if not reference_tickers:
        return None
    ph = ",".join("?" * len(reference_tickers))
    row = conn.execute(
        f"SELECT MAX(date) FROM prices WHERE ticker IN ({ph})",
        tuple(reference_tickers)).fetchone()
    return row[0] if row and row[0] else None


def price_series(conn: sqlite3.Connection, tickers: list[str],
                 start_date: str, end_date: str) -> dict:
    """
    Unfiltered closes for the given tickers, keyed (ticker, date).

    Exits must never use the same filtered view as entries. Tradeability floors
    decide what may be *bought*; a position already open has to be priced and
    closed on schedule even on days the name slips below the floor. Using the
    filtered set for both made held positions invisible on those days, so the
    holding clock stopped and average hold ran to 58 days against a 5-day
    horizon.
    """
    if not tickers:
        return {}
    out = {}
    CH = 900  # stay under SQLite's variable limit
    for i in range(0, len(tickers), CH):
        block = tickers[i:i + CH]
        ph = ",".join("?" * len(block))
        rows = conn.execute(
            f"SELECT ticker, date, close FROM prices "
            f"WHERE ticker IN ({ph}) AND date BETWEEN ? AND ?",
            (*block, start_date, end_date)).fetchall()
        for r in rows:
            out[(r[0], r[1])] = r[2]
    return out


def next_bars(conn: sqlite3.Connection, tickers: list[str],
              start_date: str, end_date: str) -> dict:
    """
    Per ticker, the next trading bar after any given date: {ticker: {date: (next_date, next_open)}}.

    Exists because orders fill on the bar AFTER the signal. A backtest that buys
    at the close of the bar whose close produced the signal has look-ahead — the
    close is only knowable once the session has ended — and every figure it
    reports is inflated by however much prices drift overnight in the direction
    the signal points.

    Unfiltered, for the same reason `price_series` is: an exit has to be fillable
    on a bar the entry filters would have excluded.
    """
    if not tickers:
        return {}
    out: dict = {}
    CH = 900
    for i in range(0, len(tickers), CH):
        block = tickers[i:i + CH]
        ph = ",".join("?" * len(block))
        rows = conn.execute(
            f'SELECT ticker, date, "open" FROM prices '
            f"WHERE ticker IN ({ph}) AND date BETWEEN ? AND ? "
            f"ORDER BY ticker, date",
            (*block, start_date, end_date)).fetchall()
        cur, seq = None, []
        for r in rows:
            if r[0] != cur:
                _link(out, cur, seq)
                cur, seq = r[0], []
            seq.append((r[1], r[2]))
        _link(out, cur, seq)
    return out


def _link(out: dict, ticker, seq: list) -> None:
    """Map each bar to the one after it. The final bar maps to nothing."""
    if not ticker or len(seq) < 2:
        return
    out[ticker] = {seq[i][0]: (seq[i + 1][0], seq[i + 1][1])
                   for i in range(len(seq) - 1)}


def load_latest_features(conn: sqlite3.Connection, feature_cols: list[str],
                         types: list[str] | None = None,
                         max_staleness_days: int = 5,
                         min_price: float | None = None,
                         min_dollar_volume: float | None = None) -> pd.DataFrame:
    """
    Most recent feature row per ticker — what the daily scorer ranks.

    `max_staleness_days` is not optional hygiene. "Latest row for this ticker"
    and "current" are different things: a halted or delisted name keeps a latest
    row forever, and without this filter the scorer will happily rank a stock
    whose most recent bar is from 2018 and propose buying it. Observed in the
    real table, not hypothetical.

    Staleness is measured against the newest date in the features table rather
    than today's date, so the filter behaves correctly over a weekend, a market
    holiday, or a database that has not been topped up yet.
    """
    # dollar_volume_20 is returned as well as filtered on: the cost model needs
    # it to estimate spreads, and re-querying per ticker would be wasteful.
    cols = ", ".join(f"f.{c}" for c in list(feature_cols) + ["dollar_volume_20"])
    where = [f"f.{c} IS NOT NULL" for c in feature_cols]
    params: list = []
    if min_price is not None:
        where.append("p.close >= ?"); params.append(float(min_price))
    if min_dollar_volume is not None:
        where.append("f.dollar_volume_20 >= ?"); params.append(float(min_dollar_volume))
    if types:
        where.append(f"f.ticker IN (SELECT ticker FROM symbols "
                     f"WHERE security_type IN ({','.join('?' * len(types))}) "
                     f"AND is_active = 1 AND data_quality IS NULL)")
        params += list(types)

    newest = conn.execute("SELECT MAX(date) FROM features").fetchone()[0]
    if newest and max_staleness_days is not None:
        cutoff = (pd.Timestamp(newest) - pd.Timedelta(days=max_staleness_days)).strftime("%Y-%m-%d")
        where.append("f.date >= ?")
        params.append(cutoff)

    # Deliberately close-only. Nothing fills from this function — it scores the
    # most recent bar — so it has no include_open switch and must not reference
    # load_training_frame's price_cols. A blanket string replace gave it that
    # reference and broke every caller at runtime; the two functions share this
    # SELECT line almost verbatim, so edit them one at a time.
    sql = (f"SELECT f.ticker, f.date, p.close, {cols} "
           f"FROM features f JOIN prices p ON f.ticker = p.ticker AND f.date = p.date "
           f"JOIN (SELECT ticker, MAX(date) AS d FROM features GROUP BY ticker) m "
           f"  ON f.ticker = m.ticker AND f.date = m.d "
           f"WHERE {' AND '.join(where)}")
    return pd.read_sql_query(sql, conn, params=params)


# --------------------------------------------------------------------------
# Symbol registry
# --------------------------------------------------------------------------

def record_symbols(conn: sqlite3.Connection, symbols: list[dict], seen_on: str | None = None) -> int:
    """
    Record today's listing snapshot.

    first_seen is preserved across runs; last_seen advances. A ticker that stops
    appearing keeps its old last_seen, which is how we will later identify
    delistings — see the survivorship-bias note in CLAUDE.md. This does not
    recover history that yfinance never served, but it stops the gap widening
    from today forward.
    """
    seen_on = seen_on or date.today().isoformat()
    rows = [
        (s["ticker"], s.get("name"), s.get("exchange"), s.get("security_type"), seen_on, seen_on)
        for s in symbols
    ]
    conn.executemany("""
        INSERT INTO symbols (ticker, name, exchange, security_type, first_seen, last_seen, is_active)
        VALUES (?, ?, ?, ?, ?, ?, 1)
        ON CONFLICT(ticker) DO UPDATE SET
            name=excluded.name, exchange=excluded.exchange,
            security_type=excluded.security_type,
            last_seen=excluded.last_seen, is_active=1
    """, rows)

    # Anything not in today's snapshot is no longer listed.
    conn.execute("UPDATE symbols SET is_active=0 WHERE last_seen < ?", (seen_on,))
    conn.commit()
    return len(rows)


# --------------------------------------------------------------------------
# Ingest state (resumability)
# --------------------------------------------------------------------------

def tickers_by_type(conn: sqlite3.Connection, types: list[str], active_only: bool = True) -> list[str]:
    """Tickers of the given security types, e.g. ['common_stock', 'etf']."""
    placeholders = ",".join("?" * len(types))
    sql = (f"SELECT ticker FROM symbols WHERE security_type IN ({placeholders}) "
           f"AND data_quality IS NULL")
    if active_only:
        sql += " AND is_active = 1"
    return [r["ticker"] for r in conn.execute(sql + " ORDER BY ticker", types).fetchall()]


def seed_ingest_state(conn: sqlite3.Connection, tickers: list[str]) -> int:
    """Register tickers as pending without disturbing rows already completed."""
    now = _now()
    conn.executemany(
        "INSERT OR IGNORE INTO ingest_state (ticker, status, updated_at) VALUES (?, 'pending', ?)",
        [(t, now) for t in tickers],
    )
    conn.commit()
    return conn.execute("SELECT COUNT(*) FROM ingest_state WHERE status='pending'").fetchone()[0]


def pending_tickers(conn: sqlite3.Connection, tickers: list[str], max_attempts: int = 3) -> list[str]:
    """
    Which of `tickers` still need fetching.

    Excludes anything already done, and anything that has failed too many times —
    a handful of symbols in the directory simply have no Yahoo data, and retrying
    them forever would stall the run.
    """
    placeholders = ",".join("?" * len(tickers))
    rows = conn.execute(f"""
        SELECT ticker FROM ingest_state
        WHERE ticker IN ({placeholders})
          AND status != 'done'
          AND attempts < ?
    """, (*tickers, max_attempts)).fetchall()
    known = {r["ticker"] for r in rows}

    seeded = {r["ticker"] for r in conn.execute(
        f"SELECT ticker FROM ingest_state WHERE ticker IN ({placeholders})", tickers
    ).fetchall()}
    unseeded = [t for t in tickers if t not in seeded]

    return [t for t in tickers if t in known or t in unseeded]


def stale_tickers(conn: sqlite3.Connection, tickers: list[str],
                  as_of: str | None = None, max_attempts: int = 3) -> list[str]:
    """
    Which of `tickers` are behind the market and should be topped up.

    `pending_tickers` answers a different question — "what did the initial load
    never finish" — and once the historical backfill marked all 13,121 tickers
    `done`, it correctly returned nothing forever. That made a daily re-run a
    no-op while still logging success: on 2026-09-12 the database held bars to
    2026-09-04 for 12,750 tickers and a full pipeline run advanced 28 of them.
    The README's claim that the loader was "incremental" was describing
    resumability, not top-up.

    Stale means the ticker's last stored bar predates `as_of`, the last session
    the market is known to have held. `attempts` stops a listing whose fetch keeps
    failing. One that returns only old bars is asked for again every morning: 440 of
    13,740 on 2026-12-25, about 3% of the top-up.

    **Pass `as_of` from outside this table.** Defaulting it to `MAX(date)` — as
    this did — makes the test self-referential: a ticker is stale only if it is
    behind the newest bar in the very table the top-up is meant to advance. Once
    every ticker is level at date D nothing is behind anything, the top-up
    fetches nothing, and the database freezes at D permanently.

    It never quite froze only because stragglers existed. A handful of tickers
    behind D got fetched, their fetch returned bars past D, MAX(date) moved, and
    *the next morning* everyone else finally looked stale. Measured 2026-09-15:
    12,769 tickers at 2026-09-11 against a max of 2026-09-14, SPY and AAPL among
    them — the whole universe a full session behind, every day, by construction.

    `reference_as_of()` supplies the honest answer.
    """
    as_of = as_of or conn.execute("SELECT MAX(date) FROM prices").fetchone()[0]
    if not as_of:
        return list(tickers)
    placeholders = ",".join("?" * len(tickers))
    rows = conn.execute(f"""
        SELECT ticker FROM ingest_state
        WHERE ticker IN ({placeholders})
          AND (last_date IS NULL OR last_date < ?)
          AND attempts < ?
    """, (*tickers, as_of, max_attempts)).fetchall()
    return [r["ticker"] for r in rows]


def mark_done(conn: sqlite3.Connection, ticker: str, first_date: str, last_date: str, row_count: int) -> None:
    conn.execute("""
        INSERT INTO ingest_state (ticker, first_date, last_date, row_count, status, attempts, last_error, updated_at)
        VALUES (?, ?, ?, ?, 'done', COALESCE((SELECT attempts FROM ingest_state WHERE ticker=?), 0), NULL, ?)
        ON CONFLICT(ticker) DO UPDATE SET
            first_date=excluded.first_date, last_date=excluded.last_date,
            row_count=excluded.row_count, status='done', last_error=NULL,
            attempts=0, updated_at=excluded.updated_at
    """, (ticker, first_date, last_date, row_count, ticker, _now()))


def mark_failed(conn: sqlite3.Connection, ticker: str, error: str) -> None:
    conn.execute("""
        INSERT INTO ingest_state (ticker, status, attempts, last_error, updated_at)
        VALUES (?, 'failed', 1, ?, ?)
        ON CONFLICT(ticker) DO UPDATE SET
            status='failed', attempts=ingest_state.attempts + 1,
            last_error=excluded.last_error, updated_at=excluded.updated_at
    """, (ticker, error[:500], _now()))


def ingest_summary(conn: sqlite3.Connection) -> dict:
    rows = conn.execute("SELECT status, COUNT(*) AS n FROM ingest_state GROUP BY status").fetchall()
    return {r["status"]: r["n"] for r in rows}


# --------------------------------------------------------------------------
# Point-in-time reconstruction (Internet Archive)
# --------------------------------------------------------------------------

# Highest close ever printed by a US common stock is Berkshire A, near $800k.
# Anything above $1M is definitively an adjustment artifact, not a price.
MAX_PLAUSIBLE_CLOSE = 1_000_000.0
MAX_PLAUSIBLE_RATIO = 1_000_000.0


def flag_price_anomalies(conn: sqlite3.Connection) -> int:
    """
    Mark tickers whose adjusted history is physically impossible.

    yfinance back-adjusts for splits, and serial reverse-splitters compound: TOPS
    carries a maximum adjusted close of $549 *trillion* per share. 425,964 rows
    across 333 tickers sit above $10,000.

    These pass every filter we have. `min_price` is a floor, so an inflated price
    clears it trivially, and `dollar_volume_20` is close x volume, so the same
    tickers look maximally liquid — the guards designed to keep us in tradeable
    names actively prefer them.

    The rule is absolute price plus range, not range alone. Berkshire A really does
    trade near $800k, and Monster Beverage really is up 15,352x — a range-only
    rule at 10,000x would discard both. Validated against NVDA, AAPL, AMZN, MSFT,
    BRK-A/B, TSLA, MNST, GE and F: none are flagged.
    """
    n = conn.execute("""
        UPDATE symbols SET data_quality = 'price_anomaly'
        WHERE ticker IN (
            SELECT ticker FROM (
                SELECT ticker, MAX(close) mx, MIN(close) mn,
                       MAX(close) / MIN(close) ratio
                FROM prices GROUP BY ticker HAVING MIN(close) > 0
            ) WHERE mx > ? OR ratio > ?
        )
    """, (MAX_PLAUSIBLE_CLOSE, MAX_PLAUSIBLE_RATIO)).rowcount
    conn.commit()
    if n:
        log.warning(f"Flagged {n} tickers with impossible adjusted prices")
    return n


def archived_snapshots(conn: sqlite3.Connection) -> set:
    """Snapshot keys already stored — makes the fetch resumable across runs."""
    return {r[0] for r in conn.execute("SELECT key FROM archive_snapshots")}


def record_historical_listings(conn: sqlite3.Connection, snapshot_date: str,
                               key: str, rows: list[dict]) -> int:
    """Store one archived directory capture."""
    conn.executemany("""
        INSERT INTO historical_listings (snapshot_date, ticker, name, security_type, exchange)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(snapshot_date, ticker) DO UPDATE SET
            name=excluded.name, security_type=excluded.security_type,
            exchange=excluded.exchange
    """, [(snapshot_date, r["ticker"], r.get("name"), r.get("security_type"),
           r.get("exchange")) for r in rows])
    conn.execute("""
        INSERT INTO archive_snapshots (key, snapshot_date, listings, fetched_at)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(key) DO UPDATE SET listings=excluded.listings, fetched_at=excluded.fetched_at
    """, (key, snapshot_date, len(rows), _now()))
    conn.commit()
    return len(rows)


def coverage_by_snapshot(conn: sqlite3.Connection, security_type: str = "common_stock") -> list[dict]:
    """
    For each archived capture: how many common stocks were listed, and how many of
    them we hold any price history for.

    The shortfall is the survivorship gap, measured rather than assumed. A ticker
    counts as covered if `prices` holds *any* bar for it — a deliberately generous
    test, so the gap reported is a lower bound on what is really missing.
    """
    rows = conn.execute("""
        SELECT h.snapshot_date,
               COUNT(*) AS listed,
               SUM(CASE WHEN EXISTS (SELECT 1 FROM prices p WHERE p.ticker = h.ticker)
                        THEN 1 ELSE 0 END) AS covered
        FROM historical_listings h
        WHERE h.security_type = ?
        GROUP BY h.snapshot_date
        ORDER BY h.snapshot_date
    """, (security_type,)).fetchall()
    return [dict(r) for r in rows if r["listed"]]


def total_ever_listed(conn: sqlite3.Connection, security_type: str = "common_stock") -> dict:
    row = conn.execute("""
        SELECT COUNT(DISTINCT ticker) AS ever,
               COUNT(DISTINCT CASE WHEN EXISTS
                   (SELECT 1 FROM prices p WHERE p.ticker = h.ticker)
                   THEN ticker END) AS covered
        FROM historical_listings h WHERE security_type = ?
    """, (security_type,)).fetchone()
    return dict(row)


def missing_tickers(conn: sqlite3.Connection, year: str, limit: int = 25) -> list[dict]:
    """Common stocks listed in `year` for which we hold no price history at all."""
    rows = conn.execute("""
        SELECT h.ticker, MIN(h.snapshot_date) AS snapshot_date, h.name
        FROM historical_listings h
        WHERE h.security_type = 'common_stock'
          AND h.snapshot_date LIKE ?
          AND NOT EXISTS (SELECT 1 FROM prices p WHERE p.ticker = h.ticker)
        GROUP BY h.ticker ORDER BY h.ticker LIMIT ?
    """, (f"{year}%", limit)).fetchall()
    return [dict(r) for r in rows]


# --------------------------------------------------------------------------
# Walk-forward out-of-sample predictions
# --------------------------------------------------------------------------

def completed_folds(conn: sqlite3.Connection) -> set:
    """Folds already computed — walk-forward is long, so it must be resumable."""
    return {r[0] for r in conn.execute("SELECT fold FROM oos_folds")}


def record_oos_predictions(conn: sqlite3.Connection, fold: str, window: dict,
                           test: pd.DataFrame, probs, auc: float) -> int:
    """Store one fold's out-of-sample scores."""
    rows = [(str(t), str(d)[:10], fold, float(p) * 100.0, int(l))
            for t, d, p, l in zip(test["ticker"], test["date"], probs, test["label"])]
    conn.executemany("""
        INSERT INTO oos_predictions (ticker, date, fold, score, label)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(ticker, date) DO UPDATE SET
            fold=excluded.fold, score=excluded.score, label=excluded.label
    """, rows)
    conn.execute("""
        INSERT INTO oos_folds (fold, train_start, train_end, test_start, test_end,
                               n, auc, computed_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(fold) DO UPDATE SET n=excluded.n, auc=excluded.auc,
                                        computed_at=excluded.computed_at
    """, (fold, window["train_start"], window["train_end"], window["test_start"],
          window["test_end"], len(rows), None if auc != auc else float(auc), _now()))
    conn.commit()
    return len(rows)


def fold_summary(conn: sqlite3.Connection) -> list[dict]:
    """Per-fold AUC plus the top-decile hit rate, which is what selection cares about."""
    out = []
    for f in conn.execute("SELECT * FROM oos_folds ORDER BY test_start").fetchall():
        r = conn.execute("""
            SELECT AVG(label) AS base, COUNT(*) AS n FROM oos_predictions WHERE fold = ?
        """, (f["fold"],)).fetchone()
        if not r["n"]:
            continue
        cutoff = conn.execute("""
            SELECT score FROM oos_predictions WHERE fold = ?
            ORDER BY score DESC LIMIT 1 OFFSET ?
        """, (f["fold"], max(int(r["n"] * 0.1) - 1, 0))).fetchone()
        top = conn.execute("""
            SELECT AVG(label) AS hit FROM oos_predictions WHERE fold = ? AND score >= ?
        """, (f["fold"], cutoff[0] if cutoff else 0)).fetchone()
        out.append({"test_start": f["test_start"], "test_end": f["test_end"],
                    "n": r["n"], "auc": f["auc"] if f["auc"] is not None else float("nan"),
                    "base": r["base"], "top_hit": top["hit"] or 0.0})
    return out


def overall_oos(conn: sqlite3.Connection) -> dict:
    """Pooled statistics across every fold."""
    r = conn.execute("SELECT COUNT(*) n, AVG(label) base FROM oos_predictions").fetchone()
    cutoff = conn.execute("""
        SELECT score FROM oos_predictions ORDER BY score DESC LIMIT 1 OFFSET ?
    """, (max(int(r["n"] * 0.1) - 1, 0),)).fetchone()
    top = conn.execute("SELECT AVG(label) hit FROM oos_predictions WHERE score >= ?",
                       (cutoff[0] if cutoff else 0,)).fetchone()
    df = pd.read_sql_query("SELECT score, label FROM oos_predictions", conn)
    auc = float("nan")
    if df["label"].nunique() > 1:
        from sklearn.metrics import roc_auc_score
        auc = roc_auc_score(df["label"], df["score"])
    return {"n": r["n"], "base": r["base"], "top_hit": top["hit"] or 0.0, "auc": auc}


# --------------------------------------------------------------------------
# Experiment ledger — every test, ranked by money
# --------------------------------------------------------------------------

def record_experiment(conn: sqlite3.Connection, exp: dict, trades: pd.DataFrame | None = None) -> str:
    """
    Store one test and its trades.

    Deliberately one table for backtests and paper runs alike. The question this
    project keeps needing to answer is "is idea 2 better than idea 1", and that
    is settled by comparing net P&L on a like-for-like basis — not by comparing a
    backtest AUC against a paper-trading win rate.

    Absolute figures from backtests remain survivorship-inflated. Relative ones
    are far more robust, since both ideas carry the same bias. That holds best
    between similar strategies; a dip-buyer is inflated more than a
    trend-follower, because the dips that never recovered are exactly what is
    missing.
    """
    cols = ["id", "name", "kind", "config", "period_start", "period_end", "n_trades",
            "capital_usd", "net_pnl_usd", "net_pnl_pct", "gross_pnl_usd", "costs_usd",
            "win_rate_pct", "max_drawdown_pct", "avg_days_held", "notes", "created_at"]
    exp = {**exp}
    exp.setdefault("created_at", _now())
    row = [exp.get(c) for c in cols]
    conn.execute(f"INSERT OR REPLACE INTO experiments ({','.join(cols)}) "
                 f"VALUES ({','.join('?' * len(cols))})", row)

    if trades is not None and not trades.empty:
        conn.execute("DELETE FROM experiment_trades WHERE experiment_id = ?", (exp["id"],))
        tcols = ["ticker", "entry_date", "exit_date", "entry_price", "exit_price", "shares",
                 "gross_pnl_usd", "costs_usd", "net_pnl_usd", "pnl_pct", "exit_reason"]
        rows = []
        for t in trades.to_dict("records"):
            rows.append([exp["id"]] + [
                (str(t[c])[:10] if c.endswith("_date") and t.get(c) is not None else t.get(c))
                for c in tcols])
        conn.executemany(
            f"INSERT OR REPLACE INTO experiment_trades (experiment_id,{','.join(tcols)}) "
            f"VALUES ({','.join('?' * (len(tcols) + 1))})", rows)
    conn.commit()
    return exp["id"]


def leaderboard(conn: sqlite3.Connection, kind: str | None = None, limit: int = 25) -> list[dict]:
    """Every experiment, best money first."""
    sql = "SELECT * FROM experiments"
    params: list = []
    if kind:
        sql += " WHERE kind = ?"; params.append(kind)
    sql += " ORDER BY net_pnl_usd DESC NULLS LAST LIMIT ?"
    params.append(limit)
    return [dict(r) for r in conn.execute(sql, params).fetchall()]


def max_drawdown_pct(equity: pd.Series) -> float:
    """Worst peak-to-trough fall of an equity curve, as a positive percentage."""
    if equity.empty:
        return 0.0
    peak = equity.cummax()
    return float((1 - equity / peak).max() * 100)


def _now() -> str:
    return pd.Timestamp.utcnow().strftime("%Y-%m-%d %H:%M:%S")


if __name__ == "__main__":
    from universe import load_config

    cfg = load_config()
    path = cfg["database"]["market_data_path"]
    conn = connect(path)
    init_db(conn)
    log.info(f"Initialized market data DB at {path}")
    log.info(f"prices: {price_stats(conn)}")
    log.info(f"ingest: {ingest_summary(conn) or 'empty'}")
    conn.close()
