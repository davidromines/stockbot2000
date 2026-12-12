"""build_features.py incremental mode (code review AE2, 2026-12-12): each ticker's newest `rewrite_sessions` rows are
recomputed from its newest `rewrite_sessions + warmup_bars` bars; the result must equal a full-history computation on
the same prices, including after the daily top-up rewrites recent bars, and older rows must be left alone. A ticker
whose features lag by more than the rewrite window is computed in full."""
import runtime  # noqa: F401
import os
import tempfile

import numpy as np
import pandas as pd

import build_features as bf
import storage
from features import compute_features_for_ticker
from train_model import FEATURE_COLS

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok: FAILS.append(name)

COLS = FEATURE_COLS + storage.LIQUIDITY_COLS
rng = np.random.default_rng(5)
dates = pd.bdate_range("2021-01-04", periods=1000).strftime("%Y-%m-%d")


def bars(n, ticker="AAA", scale=1.0):
    close = 50 * np.exp(np.cumsum(rng.normal(0.0004, 0.02, n))) * scale
    return pd.DataFrame({"ticker": ticker, "date": dates[:n], "open": close * 0.995, "high": close * 1.01,
                         "low": close * 0.99, "close": close, "volume": rng.integers(2e5, 2e6, n).astype(float)})


def setup(path):
    conn = storage.connect(path)
    storage.init_db(conn)
    conn.execute("INSERT INTO symbols (ticker, first_seen, last_seen, is_active, security_type) VALUES "
                 "('AAA','2021-01-04','2026-12-12',1,'common_stock'), ('BBB','2021-01-04','2026-12-12',1,'common_stock')")
    conn.commit()
    return conn


def put(conn, df):
    conn.executemany("INSERT OR REPLACE INTO prices (ticker, date, open, high, low, close, volume, source) "
                     "VALUES (?,?,?,?,?,?,?,'t')", df[["ticker", "date", "open", "high", "low", "close", "volume"]]
                     .itertuples(index=False, name=None))
    conn.commit()


def stored(conn, ticker):
    return pd.read_sql_query(f"SELECT date, {', '.join(COLS)} FROM features WHERE ticker=? ORDER BY date", conn,
                             params=(ticker,))


with tempfile.TemporaryDirectory() as d:
    path = os.path.join(d, "t.db")
    cfg = {"database": {"market_data_path": path}, "universe": {"feature_types": ["common_stock"]},
           "features_build": {"rewrite_sessions": 80, "warmup_bars": 600}}
    conn = setup(path)
    a = bars(900)
    b = bars(900, "BBB")
    put(conn, a)
    put(conn, b.iloc[:700])                        # BBB will gain 200 bars at once: wider than the rewrite window
    bf.run(cfg)                                    # first build: no features yet -> full
    before = stored(conn, "AAA")
    check("first build computes the full history", len(before) == 900 - 0 and before["sma_200"].notna().sum() > 600,
          len(before))

    # the daily top-up: the last 40 bars rewritten (a re-adjusted window) and 3 new sessions
    a2 = bars(903)
    a2.iloc[:860, 2:] = a.iloc[:860, 2:].to_numpy()
    put(conn, a2)
    put(conn, b)
    bf.run(cfg)
    after = stored(conn, "AAA")
    full = compute_features_for_ticker(storage.load_prices(conn, "AAA"))
    full["date"] = pd.to_datetime(full["date"]).dt.strftime("%Y-%m-%d")
    m = after.merge(full[["date"] + COLS], on="date", suffixes=("", "_full")).tail(80)
    diff = max(float(np.nanmax(np.abs(m[c].to_numpy(float) - m[f"{c}_full"].to_numpy(float))
                               / np.maximum(np.abs(m[f"{c}_full"].to_numpy(float)), 1.0))) for c in COLS)
    check("the newest 80 rows equal a full-history computation after the top-up", len(after) == 903 and diff < 1e-9,
          (len(after), diff))
    old_rows = after[after["date"] < m["date"].min()].reset_index(drop=True)
    check("rows older than the rewrite window are left as they were",
          old_rows.equals(before[before["date"] < m["date"].min()].reset_index(drop=True)))
    bb = stored(conn, "BBB")
    fb = compute_features_for_ticker(storage.load_prices(conn, "BBB"))
    check("a ticker 200 bars behind (wider than the window) is computed in full: every bar has its row",
          len(bb) == 900 and abs(float(bb["sma_200"].iloc[-1]) - float(fb["sma_200"].iloc[-1])) < 1e-9, len(bb))
    bf.run(cfg)
    check("re-running with nothing new changes nothing", stored(conn, "AAA").equals(after))
    conn.close()

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
