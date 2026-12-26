"""Stock splits in stored prices (team review 2026-12-16, P1.4). yfinance back-adjusts a ticker's whole history for a split
or dividend, but a top-up rewrote only its 3-month window, so the older stored bars stayed on the old basis: SNDK
"fell" $1,568.87 -> $200.08 on 08-20 and EMBJ $78.73 -> $18.90 on 11-17. Pinned: the top-up detects a changed basis on
the dates its window shares with the stored bars and replaces the ticker's WHOLE history (never splices), clears its
features so they are recomputed in full, and records it; a ticker that cannot be replaced is flagged and so leaves the
feature loaders (no new entries) until a later restatement succeeds."""
import runtime  # noqa: F401
import os
import shutil
import tempfile

import pandas as pd

import backfill
import storage

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok: FAILS.append(name)

DATES = pd.bdate_range("2026-06-01", "2026-12-11")
SPLIT = pd.Timestamp("2026-10-01")          # a 10-for-1 split: the source divides every earlier price by 10


def source(ticker, period, old_basis=False):
    """What the source serves now: a smooth series on the post-split basis; old_basis = the pre-split prices (x10) that
    a top-up before the split stored."""
    d = DATES if period == "max" else DATES[DATES >= DATES[-60]]
    close = pd.Series([100.0 + i * 0.1 for i in range(len(DATES))], index=DATES).loc[d]
    if old_basis:
        close = close.where(close.index >= SPLIT, close * 10)
    df = pd.DataFrame({"Open": close, "High": close * 1.01, "Low": close * 0.99, "Close": close, "Volume": 1000,
                       "Dividends": 0.0, "Stock Splits": [10.0 if x == SPLIT and ticker in ("AAA", "CCC") else 0.0
                                                          for x in close.index]},
                      index=pd.DatetimeIndex(d, name="Date"))
    return df


def raw_for(batch, period, served):
    frames = {t: served(t, period) for t in batch}
    frames = {t: f for t, f in frames.items() if f is not None}
    if not frames:
        return None
    if len(batch) == 1:
        return next(iter(frames.values()))
    return pd.concat(frames, axis=1)


tmp = tempfile.mkdtemp()
try:
    path = os.path.join(tmp, "m.db")
    conn = storage.connect(path)
    storage.init_db(conn)
    storage.record_symbols(conn, [{"ticker": t, "security_type": "common_stock"} for t in ("AAA", "BBB", "CCC")])
    # stored before the split: AAA and CCC on the old basis (x10 before 10-01), BBB never split
    for t in ("AAA", "BBB", "CCC"):
        old = source(t, "max", old_basis=(t != "BBB")).iloc[:-5].reset_index().rename(columns=str.lower)
        old["ticker"] = t
        storage.upsert_prices(conn, old)
        storage.mark_done(conn, t, "2026-06-01", str(old["date"].max())[:10], len(old))
        conn.execute("INSERT INTO features (ticker, date) VALUES (?, '2026-12-01')", (t,))
    conn.commit()

    win = source("AAA", "3mo").reset_index().rename(columns=str.lower).assign(ticker="AAA")
    check("basis ratio: on the dates the window shares with the stored bars, the old basis reads 10x the source's",
          abs(backfill.basis_ratio(conn, "AAA", win) - 10) < 1e-6, backfill.basis_ratio(conn, "AAA", win))
    bbb = source("BBB", "3mo").reset_index().rename(columns=str.lower).assign(ticker="BBB")
    check("an unchanged basis reads 1.0", abs(backfill.basis_ratio(conn, "BBB", bbb) - 1) < 1e-9,
          backfill.basis_ratio(conn, "BBB", bbb))
    check("no shared dates: None", backfill.basis_ratio(conn, "ZZZ", bbb) is None)

    # --- restate: AAA served in full; CCC served truncated (must not be replaced) ----------------------------------------
    def served(t, period):
        if t == "CCC":
            return source(t, period).iloc[-30:]
        return source(t, period)
    res = backfill.restate(conn, {"AAA": 10.0, "CCC": 10.0}, lambda b: raw_for(b, "max", served))
    check("AAA restated", res.get("AAA") == "restated", res)
    pre = conn.execute("SELECT close FROM prices WHERE ticker='AAA' AND date='2026-09-30'").fetchone()[0]
    post = conn.execute("SELECT close FROM prices WHERE ticker='AAA' AND date='2026-10-01'").fetchone()[0]
    check("AAA's history is continuous across the split (no 10x step)", abs(post / pre - 1) < 0.01, (pre, post))
    check("AAA's features are cleared, so the features stage recomputes them in full",
          conn.execute("SELECT COUNT(*) FROM features WHERE ticker='AAA'").fetchone()[0] == 0)
    check("a source serving far less history than stored: flagged, stored bars kept",
          res.get("CCC", "").startswith("flagged") and
          conn.execute("SELECT COUNT(*) FROM prices WHERE ticker='CCC'").fetchone()[0] > 100, res.get("CCC"))
    check("the flagged ticker leaves the feature loaders' universe (no new entries)",
          "CCC" not in storage.tickers_by_type(conn, ["common_stock"]) and
          "AAA" in storage.tickers_by_type(conn, ["common_stock"]))
    check("every restatement is recorded",
          conn.execute("SELECT COUNT(*) FROM price_restatements").fetchone()[0] == 2)
    res = backfill.restate(conn, {"CCC": 10.0}, lambda b: raw_for(b, "max", source))
    check("a later successful restatement clears the flag",
          res["CCC"] == "restated" and "CCC" in storage.tickers_by_type(conn, ["common_stock"]), res)

    # --- split events and market caps -------------------------------------------------------------------------------------
    check("the split event is recorded with its ratio",
          conn.execute("SELECT ratio FROM splits WHERE ticker='AAA' AND date='2026-10-01'").fetchone()[0] == 10.0)
    import value_metrics as vm
    vm.init(conn)
    adj = conn.execute("SELECT close FROM prices WHERE ticker='AAA' AND date='2026-09-15'").fetchone()[0]
    cap = vm._market_cap(conn, "AAA", "20260915", 1_000_000)
    check("a filing before the split: cap = the price as traded (adjusted x 10) x the filing's shares",
          abs(cap - adj * 10 * 1_000_000) < 1, (cap, adj))
    cap = vm._market_cap(conn, "AAA", "20261015", 10_000_000)
    adj = conn.execute("SELECT close FROM prices WHERE ticker='AAA' AND date='2026-10-15'").fetchone()[0]
    check("a filing after the split: no correction", abs(cap - adj * 10_000_000) < 1)
    conn.execute("INSERT INTO splits VALUES ('BBB', '2026-11-02', 0.02857, 'x')")      # a 1-for-35 reverse split
    adj = conn.execute("SELECT close FROM prices WHERE ticker='BBB' AND date='2026-10-15'").fetchone()[0]
    cap = vm._market_cap(conn, "BBB", "20261015", 35_000_000)
    check("a reverse split after the filing no longer inflates the cap 35x (the TNON case)",
          abs(cap - adj * 0.02857 * 35_000_000) < 1, cap)
    conn.close()

    # --- the daily top-up detects the break and replaces, never splices --------------------------------------------------
    path2 = os.path.join(tmp, "m2.db")
    c2 = storage.connect(path2)
    storage.init_db(c2)
    storage.record_symbols(c2, [{"ticker": "AAA", "security_type": "common_stock"},
                                {"ticker": "BBB", "security_type": "common_stock"}])
    for t in ("AAA", "BBB"):
        old = source(t, "max", old_basis=(t == "AAA")).iloc[:-5].reset_index().rename(columns=str.lower)
        old["ticker"] = t
        storage.upsert_prices(c2, old)
        storage.mark_done(c2, t, "2026-06-01", str(old["date"].max())[:10], len(old))
    c2.commit(); c2.close()
    calls = []
    def fake_fetch(batch, period, *a, **k):
        calls.append((tuple(batch), period))
        return raw_for(batch, period, source)      # the source serves both on the current basis
    backfill.fetch_batch = fake_fetch
    backfill.get_all_us_symbols = lambda cfg: [{"ticker": "AAA", "security_type": "common_stock"},
                                               {"ticker": "BBB", "security_type": "common_stock"}]
    backfill.last_market_session = lambda refs, period="5d": "2026-12-11"
    cfg = {"database": {"market_data_path": path2},
           "backfill": {"sleep_between_batches_sec": 0, "restate_tolerance": 0.002, "reference_tickers": []}}
    backfill.run_backfill(cfg, top_up=True)
    c2 = storage.connect(path2)
    check("the top-up asked for AAA's whole history", (("AAA",), "max") in calls, calls)
    check("BBB (no adjustment) was not re-fetched in full", not any("BBB" in b and p == "max" for b, p in calls))
    pre = c2.execute("SELECT close FROM prices WHERE ticker='AAA' AND date='2026-09-30'").fetchone()[0]
    post = c2.execute("SELECT close FROM prices WHERE ticker='AAA' AND date='2026-10-01'").fetchone()[0]
    check("after the top-up AAA is continuous", abs(post / pre - 1) < 0.01, (pre, post))
    check("and current to the newest bar",
          c2.execute("SELECT MAX(date) FROM prices WHERE ticker='AAA'").fetchone()[0] == "2026-12-11")
    check("BBB topped up as usual", c2.execute("SELECT MAX(date) FROM prices WHERE ticker='BBB'").fetchone()[0]
          == "2026-12-11")
    c2.close()
    # --- a split the SOURCE left unadjusted (EMBJ: 4-for-1 on 2026-11-16, Yahoo's history still $78.73 -> $18.90) ------
    def embj(ticker, period):
        d = DATES if period == "max" else DATES[DATES >= DATES[-60]]
        close = pd.Series([20.0 + i * 0.01 for i in range(len(DATES))], index=DATES).loc[d]
        sd = pd.Timestamp("2026-11-16")
        close = close.where(close.index >= sd, close * 4)           # unadjusted before the split
        df = pd.DataFrame({"Open": close, "High": close, "Low": close, "Close": close, "Volume": 1000.0,
                           "Dividends": 0.0, "Stock Splits": 0.0}, index=pd.DatetimeIndex(d, name="Date"))
        df.loc[sd, ["Open", "High", "Low", "Close", "Volume"]] = float("nan")   # the event row carries no prices
        df.loc[sd, "Stock Splits"] = 4.0
        return df
    c3 = storage.connect(os.path.join(tmp, "m3.db"))
    storage.init_db(c3)
    storage.record_symbols(c3, [{"ticker": "EMBJ", "security_type": "common_stock"}])
    res = backfill.restate(c3, {"EMBJ": 4.0}, lambda b: raw_for(b, "max", embj))
    pre = c3.execute("SELECT close FROM prices WHERE ticker='EMBJ' AND date='2026-11-13'").fetchone()[0]
    post = c3.execute("SELECT close FROM prices WHERE ticker='EMBJ' AND date='2026-11-17'").fetchone()[0]
    check("a split recorded from a row with no prices", c3.execute("SELECT ratio FROM splits WHERE ticker='EMBJ'")
          .fetchone()[0] == 4.0)
    check("the source's unadjusted split is adjusted here: continuous across it", abs(post / pre - 1) < 0.01, (pre, post))
    vol = c3.execute("SELECT volume FROM prices WHERE ticker='EMBJ' AND date='2026-11-13'").fetchone()[0]
    check("volume before it multiplied by the ratio", vol == 4000, vol)
    r = backfill.basis_ratio(c3, "EMBJ", backfill._ingest(c3, backfill.reshape_to_long(embj("EMBJ", "3mo"), ["EMBJ"])))
    check("the next window, fixed the same way, agrees with the stored bars (no restatement loop)", abs(r - 1) < 1e-9, r)
    # a spin-off factor / stock dividend the source did adjust (SPGI 1.057 on 2026-07-01): never "fixed"
    c3.execute("INSERT INTO splits VALUES ('SPGI', '2026-07-01', 1.057, 'x'), ('BIG', '2026-07-01', 2.0, 'x')")
    flat = pd.DataFrame({"ticker": ["SPGI"] * 2 + ["BIG"] * 2, "date": ["2026-06-30", "2026-07-01"] * 2,
                         "open": [100.0, 100.5, 50.0, 50.2], "high": [100.0, 100.5, 50.0, 50.2],
                         "low": [100.0, 100.5, 50.0, 50.2], "close": [100.0, 100.5, 50.0, 50.2], "volume": [1.0] * 4})
    out = backfill.fix_unadjusted(c3, flat)
    check("a small ratio, or a split the source did adjust, is left alone", out["close"].tolist() == flat["close"].tolist(),
          out["close"].tolist())
    c3.close()
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
