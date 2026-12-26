"""
Backtests that include the dead companies. Owner, 2026-09-24: "Use the
synthetic data. Why are you not using the systems we built?"

WHAT WAS WRONG
--------------
The Addendum C generator (universe_synthetic.py) writes price paths for 7,618
dead companies we hold no prices for, and universe_loader.py serves them in
five modes. But every backtest that picks live strategies — the factory, the
Lab evaluations ranking.py reads — ran on `prices` alone, and the synthetic
paths had no indicators, so the simulator could not have traded them anyway.
The only consumer was a sensitivity report.

WHAT THIS DOES
--------------
For every strategy in the ranking pool with an entry rule, one backtest per
mode over the factory backtest window, with the SAME simulator, costs and fills:

    exclude   primary database only (what every backtest here used to be)
    as_is     + the synthetic dead companies as generated — delisting returns
              from the literature (Shumway: -55% NASDAQ performance delistings)
    zero      + the synthetic dead companies, every delisting a total loss

ranking.py then scores a strategy's backtest on **as_is**, gates it on as_is
(a strategy that loses money once dead companies are in the universe is out),
and shows `zero` beside it as the worst case. `exclude` is kept so the cost of
survivorship bias is visible per strategy.

The drawdown exposure check the old promotion ladder applied (promote.py; share
of entries in names already 30% below their 200-day high) is measured here too
and gated in ranking.py.

ASSUMPTIONS — stated because they are not measurements
------------------------------------------------------
- **The generator fails its realism gate** (AUC 0.768 vs < 0.60). The owner
  ruled 2026-09-24 that it is used in the ranking anyway; that overrides the
  Addendum C default "retests and stress bounds only". A biased-toward-
  survivors backtest is the known-wrong alternative.
- **Synthetic volume is unknown** (NULL, never invented). So a synthetic name
  is treated as sitting exactly at the liquidity floor: it may be bought, and
  pays that tier's spread. Volume-derived indicators (vol_ratio, obv_rising,
  chaikin_osc) stay NaN, so rules built on them never fire on a synthetic name
  — `synthetic_trades` shows how many trades each strategy took in them.
- **No fundamentals** exist for synthetic companies, so fundamental screens
  never buy them; their as_is result is close to exclude by construction.
- Synthetic rows trade as `SYN:<company_id>`: a dead company's ticker is often
  reused later by someone else, and two dead companies can share one.

    ./run_bounded.sh ./venv/bin/python survivorship_backtest.py --run
    ./venv/bin/python survivorship_backtest.py --report
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import datetime as dt
import gc
import json
import logging
import os
import sqlite3
import sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd

log = logging.getLogger("survivorship_backtest")

MODES = ("exclude", "as_is", "zero")
SCORE_MODE = "as_is"
WORST_MODE = "zero"
PREFIX = "SYN:"
WARMUP_DAYS = 400             # calendar days of history before the window, for the 200-day indicators
EXIT_MARGIN_DAYS = 120
VOLUME_COLS = ("vol_ratio", "obv_rising", "chaikin_osc")
MIN_SYNTH_ROWS = 20


def init(conn) -> None:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS survivorship_backtests (
            strategy_key     TEXT NOT NULL,
            version          INTEGER NOT NULL,
            mode             TEXT NOT NULL,
            generator        TEXT NOT NULL,
            window           TEXT NOT NULL,
            trades           INTEGER,
            synthetic_trades INTEGER,
            gross_usd        REAL,
            costs_usd        REAL,
            net_usd          REAL,
            per_trade        REAL,
            share_deep       REAL,
            computed_at      TEXT NOT NULL,
            PRIMARY KEY (strategy_key, version, mode, generator, window)
        )""")
    # Stage AD3.2 (2026-10-19): per-trade dispersion, holding period and independent entry dates, so the
    # ranking can score return per unit of risk and weigh evidence by dates, not trades. Older rows read NULL.
    have = {r[1] for r in conn.execute("PRAGMA table_info(survivorship_backtests)")}
    for col in EXTRA_COLS:
        if col not in have:
            conn.execute(f"ALTER TABLE survivorship_backtests ADD COLUMN {col} REAL")
    conn.commit()


EXTRA_COLS = ("sd_per_trade", "avg_hold_days", "entry_dates")


def dispersion(r: dict, size: float, dates=None) -> dict:
    """sd of net return per trade, mean holding days and distinct entry dates from a simulator result."""
    pnl = np.asarray(r.get("pnl_series", []), dtype=float)
    n = len(pnl)
    rows = np.asarray(r.get("entry_rows", []), dtype=int)
    return {"sd_per_trade": float(np.std(pnl / size, ddof=1)) if n > 1 else None,
            "avg_hold_days": float(r.get("avg_hold_days") or 0) or None if n else None,
            "entry_dates": float(len(np.unique(np.asarray(dates)[rows]))) if (n and dates is not None) else None}


def write_row(conn, row: dict) -> None:
    """One result row by column name (the table gained columns; positional inserts would break)."""
    cols = list(row)
    conn.execute(f"INSERT OR REPLACE INTO survivorship_backtests ({', '.join(cols)}) VALUES "
                 f"({', '.join('?' * len(cols))})", [row[c] for c in cols])


def synth_id() -> str | None:
    """The synthetic price build: file name and size."""
    import universe_loader as ul
    if not os.path.exists(ul.SYNTH):
        return None
    return f"{os.path.basename(ul.SYNTH)}:{os.path.getsize(ul.SYNTH)}"


def generator() -> str | None:
    """
    Which synthetic data a result used — prices, plus the dead companies' fundamentals
    and volume model where built — so rebuilding any of them recomputes.
    """
    sid = synth_id()
    if sid is None:
        return None
    import hashlib
    import synthetic_fundamentals as sfund
    import synthetic_volume as svol
    extra = ""
    if sfund.OUT.exists():
        extra += f"|fund:{os.path.getsize(sfund.OUT)}"
    if svol.PARAMS.exists():
        extra += "|vol:" + hashlib.sha1(svol.PARAMS.read_bytes()).hexdigest()[:8]
    return sid + extra


def window_of(cfg) -> tuple:
    return tuple((cfg.get("factory") or {}).get("backtest_window") or ("2016-01-01", "2019-12-31"))


# --- the synthetic panel ------------------------------------------------------------

def dead_ciks(path: str = "data/universe/dead_evidence.parquet") -> dict:
    """{synthetic ticker: SEC company number} for the dead companies that have one."""
    ev = pd.read_parquet(path, columns=["company_id", "cik"]).dropna()
    return dict(zip(PREFIX + ev["company_id"].astype(str), ev["cik"].astype(int)))


def synthetic_frames(conn, cfg, window, mode: str, fundamentals: bool = False, extras=()) -> tuple:
    """
    (panel rows, exit prices) for the synthetic companies in `window` under `mode`,
    shaped like storage.load_training_frame(include_liquidity, include_open). `extras`: the
    columns the rules read; their patterns come from the companies' own bars, their filing ratios from their own filings.
    """
    import features
    import universe_loader as ul
    from train_model import FEATURE_COLS
    start = (dt.date.fromisoformat(window[0]) - dt.timedelta(days=WARMUP_DAYS)).isoformat()
    end = (dt.date.fromisoformat(window[1]) + dt.timedelta(days=EXIT_MARGIN_DAYS)).isoformat()
    all_real = set(t for (t,) in conn.execute("SELECT DISTINCT ticker FROM symbols"))
    syn = ul._synthetic(start, end, mode, all_real)
    if syn.empty:
        return pd.DataFrame(), pd.DataFrame()
    syn = syn.assign(ticker=PREFIX + syn["company_id"].astype(str),
                     date=pd.to_datetime(syn["date"]))
    floor = float(cfg["risk"].get("min_dollar_volume") or 1e6)
    import synthetic_volume as svol
    vp = svol.params()
    parts = []
    for _, g in syn.groupby("ticker", sort=False):
        g = g.copy()
        if vp:
            # Volume from the model fitted on real dead companies (synthetic_volume.py),
            # deterministic per company: liquidity rules and volume indicators can now
            # meet dead companies, and the $1M/day floor applies to them as to real ones.
            cid = str(g["company_id"].iloc[0])
            g["volume"] = svol.volume(g["close"].to_numpy(), vp[svol.kind_of(g["cohort_id"].iloc[0])],
                                      svol._seed(cid))
        f = features.compute_features_for_ticker(g[["ticker", "date", "open", "high", "low", "close", "volume"]]
                                                 .copy(), min_rows=MIN_SYNTH_ROWS)
        if not f.empty:
            parts.append(f)
    if not parts:
        return pd.DataFrame(), pd.DataFrame()
    f = pd.concat(parts, ignore_index=True)
    if not vp:
        # No volume model: volume and liquidity stay unknown. A constant liquidity tied
        # every synthetic company at the bottom of the liquidity rank (Stage O, 09-26),
        # so liquidity is NaN; dollar_volume_20 stays at the floor for the cost model.
        for c in VOLUME_COLS:
            f[c] = np.nan
        f["dollar_volume_20"] = floor
        f["log_dollar_volume"] = np.nan
    exits = f[["ticker", "date", "close", "open"]].copy()
    inwin = (f["date"] >= pd.Timestamp(window[0])) & (f["date"] <= pd.Timestamp(window[1]))
    min_price = float(cfg["risk"].get("min_price") or 0)
    need = ([c for c in FEATURE_COLS] if vp else
            [c for c in FEATURE_COLS if c not in VOLUME_COLS and c != "log_dollar_volume"])
    rows = f[inwin & (f["close"] >= min_price)].dropna(subset=need)
    if vp:
        rows = rows[rows["dollar_volume_20"] >= floor]          # the real panel's liquidity floor
    keep = ["ticker", "date", "close", "open", *FEATURE_COLS, "dollar_volume_20"]
    rows = rows[keep].copy()
    scored = [c for c in extras or () if c.startswith("run_")]
    if scored:
        import run_model
        extras = set(extras) | set(run_model.NEEDS)
    if fundamentals or scored:
        # The dead companies' own filings, priced point-in-time (synthetic_fundamentals.py).
        # Without them no fundamental screen could ever buy a synthetic company.
        import storage
        import synthetic_fundamentals as sfund
        # Fundamentals and earnings surprise (a build from before 2026-09-27 has no SUE:
        # load() returns NaN for it, never zero).
        cols = list(storage.FUNDAMENTAL_PANEL_COLS) + list(storage.SUE_COLS)
        fd = sfund.load(synth_id(), window[0], window[1], cols)
        if fd is not None and not fd.empty:
            fd["ticker"] = PREFIX + fd["company_id"].astype(str)
            fd["date"] = pd.to_datetime(fd["date"])
            rows = rows.merge(fd.drop(columns="company_id"), on=["ticker", "date"], how="left")
        else:
            for c in cols:
                rows[c] = np.nan
    pats = [c for c in extras or () if c.startswith("pat_")]
    if pats:
        import patterns
        rows = patterns.attach_bars(rows, f[["ticker", "date", "open", "high", "low", "close", "volume"]], pats)
    traded = [c for c in extras or () if c.startswith("shr_")]
    if traded:
        import volume_cols
        rows = volume_cols.attach_bars(rows, f[["ticker", "date", "close", "volume"]], traded)
    net = [c for c in extras or () if c.startswith("dnn_")]
    if net:
        import deep_model
        rows = deep_model.attach_bars(rows, f[["ticker", "date", "close"]], net)
    filed = [c for c in extras or () if c.startswith("fil_")]
    if filed:
        import filing_ratios
        if "market_cap" not in rows.columns:
            rows["market_cap"] = np.nan
        rows = filing_ratios.attach(conn, rows, filed, cik=dead_ciks())
    for prefix, module in (("ind_", "industry_cols"), ("evt_", "event_cols"), ("div_", "dividend_cols"),
                           ("guru_", "guru_cols"), ("inst_", "inst_cols"), ("txt_", "wording_cols")):
        mine = [c for c in extras or () if c.startswith(prefix)]
        if mine:
            import importlib
            bars = {"bars": f[["ticker", "date", "close"]]} if prefix == "evt_" else {}
            rows = importlib.import_module(module).attach(conn, rows, mine, cik=dead_ciks(), **bars)
    if scored:
        rows = run_model.attach_rows(rows, scored)
    for c in FEATURE_COLS + ["close", "open"]:
        rows[c] = rows[c].astype("float32")
    return rows, exits


# --- strategies -------------------------------------------------------------------

def strategies(conn) -> list:
    """(key, version, genome, needs_fundamentals) for every pool strategy with an entry rule."""
    import ranking
    import slots
    import storage
    out = []
    for key, ver, _ in ranking.pool(conn):
        # Search strategies score on paper only (ranking.from_search): their backtest is never
        # read, and the 950 Lab survivors would add hours to the nightly run (09-27 rehearsal).
        if ranking.from_search(conn, key):
            continue
        try:
            g = slots.genome_for(conn, key, ver)
        except Exception as e:                                  # noqa: BLE001
            log.warning(f"{key} v{ver}: genome unavailable ({type(e).__name__})")
            continue
        if not g or not g.get("entry"):
            continue
        out.append((key, ver, g, storage.needs_panel(g)))
    return out


def _done(conn, gen, window, refill: bool = False, since: str | None = None) -> set:
    """(strategy, version, mode) already computed for this build and window. With `refill`, a row computed before the
    dispersion columns existed (sd_per_trade NULL with 2+ trades) counts as not done, so it is recomputed once. With
    `since`, so does a row computed before that time (remeasure.py: the data behind it was corrected)."""
    extra = " AND NOT (sd_per_trade IS NULL AND trades > 1)" if refill else ""
    return {(k, v, m) for k, v, m in conn.execute(
        "SELECT strategy_key, version, mode FROM survivorship_backtests WHERE generator=? AND window=? AND computed_at >= ?" + extra,
        (gen, json.dumps(list(window)), since or ""))}


SIM_COLS = {"ticker", "date", "close", "open", "atr_14", "dollar_volume_20", "returns"}


def _trim(df, keep: set):
    """Drop columns nothing in this run reads (memory: OOM at 6 GB with all of them)."""
    if df is None or df.empty:
        return df
    return df[[c for c in df.columns if c in keep]]


def _real(conn, cfg, window, fundamentals: bool, extras=None, keep=None) -> tuple:
    import storage
    from train_model import FEATURE_COLS
    df = storage.load_training_frame(
        conn, FEATURE_COLS, types=cfg["universe"]["tradeable_types"],
        start_date=window[0], end_date=window[1],
        min_price=cfg["risk"].get("min_price"), min_dollar_volume=cfg["risk"].get("min_dollar_volume"),
        include_liquidity=True, include_open=True)
    if keep is not None:
        # Trimmed BEFORE attaching, so the attach's temporary copies are small too. Rows were
        # already filtered on every indicator by the loader, so results are unchanged.
        df = _trim(df, keep)
    if fundamentals and not df.empty:
        df = storage.attach_fundamentals(conn, df, extras=extras)
    end = (dt.date.fromisoformat(window[1]) + dt.timedelta(days=EXIT_MARGIN_DAYS)).isoformat()
    ex = storage.load_exit_prices(conn, df["ticker"].astype(str).unique(), window[0], end) if not df.empty \
        else pd.DataFrame(columns=["ticker", "date", "close", "open"])
    return df, ex


def _combine(a: pd.DataFrame, b: pd.DataFrame) -> pd.DataFrame:
    if b is None or b.empty:
        return a
    out = pd.concat([a.assign(ticker=a["ticker"].astype(str)), b.assign(ticker=b["ticker"].astype(str))],
                    ignore_index=True)
    out["date"] = pd.to_datetime(out["date"])
    out["ticker"] = out["ticker"].astype("category")
    # Sorted here, while nothing larger is held, so simulator.Panel uses it without a second copy.
    return out.sort_values(["ticker", "date"], ignore_index=True)


def batches(items: list, most: int) -> list:
    """
    `items` in groups whose rules together read at most `most` columns, those that read the same ones together.

    One panel for all of them carries every column any of them reads. With 595 strategies waiting that was 223
    columns, and the job was killed at its 6 GB cap each time it ran (2026-12-26). A rule that alone reads more
    than `most` gets a group of its own.
    """
    import storage
    left = [(s, storage.columns_read([s[2]])) for s in items]
    out = []
    while left:
        first = max(range(len(left)), key=lambda i: len(left[i][1]))
        s, cols = left.pop(first)
        group, cols = [s], set(cols)
        while left:
            i = min(range(len(left)), key=lambda j: len(left[j][1] - cols))
            if len(left[i][1] | cols) > most:
                break
            s, more = left.pop(i)
            group.append(s)
            cols |= more
        out.append(group)
    return out


def run(conn, cfg, only: list | None = None, refill: bool = False, since: str | None = None) -> dict:
    """Compute every missing (strategy, mode) for the current generator and window. Resumable."""
    import bias_exposure as bias
    import costs as costs_mod
    import simulator
    init(conn)
    gen = generator()
    if gen is None:
        raise SystemExit("no synthetic build — run universe_synthetic.py --build first")
    window = window_of(cfg)
    wkey = json.dumps(list(window))
    todo = [s for s in (only or strategies(conn))]
    done = _done(conn, gen, window, refill, since)
    size = float(cfg["risk"]["position_size_usd"])
    cap = int((cfg.get("factory") or {}).get("max_entries_per_backtest", 5000))
    cm = costs_mod.CostModel(cfg)
    most = int((cfg.get("factory") or {}).get("max_columns_per_panel", 40))
    wrote = 0
    import storage
    pending = [s for s in todo if any((s[0], s[1], m) not in done for m in MODES)]
    groups = [(fund, g) for fund in (False, True) for g in batches([s for s in pending if s[3] == fund], most)]
    for fund, group in groups:                       # one real panel at a time keeps memory bounded
        # Only the attached columns this group's rules read (OOM at 6 GB with all of them).
        need_cols = storage.columns_read([g for _, _, g, _ in group]) if fund else None
        # ...and only the columns the simulator needs plus what the group's rules read: the
        # panel carried every indicator and attached column (~55) for rules reading a few.
        keep = SIM_COLS | storage.columns_read([g for _, _, g, _ in group])
        real, real_ex = _real(conn, cfg, window, fund, need_cols, keep)
        if real.empty:
            log.warning(f"empty real panel for {window}")
            continue
        for mode in MODES:
            waiting = [s for s in group if (s[0], s[1], mode) not in done]
            if not waiting:
                continue
            if mode == "exclude":
                df, ex = real, real_ex
            else:
                srows, sex = synthetic_frames(conn, cfg, window, mode, fundamentals=fund, extras=need_cols)
                srows = _trim(srows, keep)
                df, ex = _combine(real, srows), _combine(real_ex, sex)
                del srows, sex                          # the combined copy is all that is needed now
                gc.collect()
            panel = simulator.Panel(df, exit_prices=ex)
            del df, ex                                  # the panel holds its own sorted copy
            dd = bias.drawdown_column(panel.df)
            is_syn = panel.df["ticker"].astype(str).str.startswith(PREFIX).to_numpy()
            for key, ver, g, _ in waiting:
                try:
                    r = simulator.simulate(g, panel, cm, size, max_entries=cap)
                except Exception as e:                           # noqa: BLE001
                    log.warning(f"{key} v{ver} {mode}: {type(e).__name__}: {e}")
                    continue
                n = int(r.get("n_trades") or 0)
                rows = np.asarray(r.get("entry_rows", []), dtype=int)
                write_row(conn, {
                    "strategy_key": key, "version": ver, "mode": mode, "generator": gen, "window": wkey,
                    "trades": n, "synthetic_trades": int(is_syn[rows].sum()) if n else 0,
                    "gross_usd": float(r.get("gross_pnl_usd") or 0), "costs_usd": float(r.get("costs_usd") or 0),
                    "net_usd": float(r.get("net_pnl_usd") or 0),
                    "per_trade": (float(r["net_pnl_usd"]) / n / size) if n else None,
                    "share_deep": bias.exposure(r, dd)["share_deep"] if n else None,
                    "computed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    **dispersion(r, size, panel.dates)})
                conn.commit()
                wrote += 1
                log.info(f"{key} v{ver} {mode}: {n:,} trades ({int(is_syn[rows].sum()) if n else 0} synthetic) "
                         f"net ${float(r.get('net_pnl_usd') or 0):,.2f}")
            # Release this mode's combined frames BEFORE the next mode builds its own:
            # holding both (real + synthetic, twice) exceeded the 6 GB cap (exit 137,
            # 2026-09-25). `real` stays; everything derived from it goes.
            del panel, dd, is_syn                       # the synthetic frames went when the panel was built
            gc.collect()
        del real, real_ex
        gc.collect()
    return {"generator": gen, "window": list(window), "strategies": len(todo), "rows_written": wrote}


# --- read side, for ranking.py ------------------------------------------------------

def result(conn, key: str, version: int, mode: str, stale_ok: bool = False) -> dict | None:
    """The newest result for (strategy, mode) under the current generator, or None.
    With stale_ok, fall back to the newest result under any earlier build, marked
    stale=True: rebuilding the synthetic data must not silently turn a dead-company
    backtest into a survivors-only one until the next run (found 2026-09-27)."""
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='survivorship_backtests'").fetchone():
        return None
    gen = generator()
    if gen is None:
        return None
    cur = conn.execute("SELECT * FROM survivorship_backtests WHERE strategy_key=? AND version=? AND mode=? "
                       "AND generator=? ORDER BY computed_at DESC LIMIT 1", (key, version, mode, gen))
    r = cur.fetchone()
    if r:
        return {**dict(zip([c[0] for c in cur.description], r)), "stale": False}
    if not stale_ok:
        return None
    cur = conn.execute("SELECT * FROM survivorship_backtests WHERE strategy_key=? AND version=? AND mode=? "
                       "ORDER BY computed_at DESC LIMIT 1", (key, version, mode))
    r = cur.fetchone()
    return {**dict(zip([c[0] for c in cur.description], r)), "stale": True} if r else None


def render(conn) -> str:
    init(conn)
    gen = generator()
    rows = conn.execute("SELECT strategy_key, version, mode, trades, synthetic_trades, gross_usd, costs_usd, "
                        "net_usd, per_trade, share_deep FROM survivorship_backtests WHERE generator=? "
                        "ORDER BY strategy_key, version, mode", (gen,)).fetchall()
    by = {}
    for r in rows:
        by.setdefault((r[0], r[1]), {})[r[2]] = r
    L = ["", f"  SURVIVORSHIP BACKTESTS — {gen}",
         f"  {'strategy':<34}{'mode':<9}{'trades':>7}{'synth':>6}{'gross':>9}{'costs':>8}{'net':>9}"
         f"{'per trade':>10}{'deep':>6}"]
    for (k, v), modes in by.items():
        for m in MODES:
            r = modes.get(m)
            if not r:
                continue
            pt = "     —" if r[8] is None else f"{r[8]:+.2%}"
            deep = "  —" if r[9] is None else f"{r[9]:.0%}"
            L.append(f"  {(k + ' v' + str(v))[:33]:<34}{m:<9}{r[3]:>7,}{r[4]:>6}{r[5]:>9.2f}{-r[6]:>8.2f}"
                     f"{r[7]:>9.2f}{pt:>10}{deep:>6}")
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Backtests including synthetic dead companies.")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--refill", action="store_true",
                    help="also recompute rows from before the dispersion columns (Stage AD3.2), once")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    from universe import load_config
    cfg = load_config()
    runtime.be_nice()
    conn = sqlite3.connect(cfg["database"]["market_data_path"], timeout=60)
    conn.row_factory = sqlite3.Row
    if a.run or a.refill:
        print(json.dumps(run(conn, cfg, refill=a.refill), indent=1))
    if a.report or not a.run:
        print(render(conn))
    return 0


if __name__ == "__main__":
    sys.exit(main())
