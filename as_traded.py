"""
Prices as traded (Stage AI1b). `prices` are adjusted for every later split and dividend, so an old price level already
knows what happened afterwards: NVDA in January 2016 is stored near $0.80 and traded at $33; a stock with later reverse
splits is stored far above what it cost. Any rule on the price LEVEL (a $5 floor, a change in dollars) reads that.

This keeps one more fact per stock and day, which never changes afterwards: the close and the volume people saw that day.
From Yahoo's split-adjusted close and its split list: close x every later split ratio, volume / the same. A split Yahoo
lists but did not apply to its own history (the EMBJ case, backfill.fix_unadjusted) is recognised by the jump it leaves
and not applied twice.

Files: data/as_traded/part_NNN.parquet (git-ignored, rebuildable): ticker, date, close, volume, split. Common stock only.
Research only: no live rule reads it.

    ./run_bounded.sh ./venv/bin/python as_traded.py --pull      # resumable; stops when Yahoo throttles
    ./run_bounded.sh ./venv/bin/python as_traded.py --floor     # what the $5 floor does on both prices
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import logging
import math
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

log = logging.getLogger("as_traded")
ROOT = Path(__file__).resolve().parent
DIR = ROOT / "data" / "as_traded"
START, BATCH, PAUSE = "2006-01-01", 100, 2.0
MIN_SPLIT = 1.5                       # as backfill.MIN_SPLIT: a smaller one cannot be told from a day's move
COLS = ["ticker", "date", "close", "volume", "split"]


def convert(date, close, volume, split) -> pd.DataFrame:
    """One stock, oldest first: Yahoo's split-adjusted close and volume -> as traded. `split` is 0 on most days."""
    close, volume = np.asarray(close, dtype=float), np.asarray(volume, dtype=float)
    split = np.nan_to_num(np.asarray(split, dtype=float))
    ratio = np.where(split > 0, split, 1.0)
    for i in np.flatnonzero(ratio != 1.0):
        r = math.log(ratio[i])
        if i and abs(r) >= math.log(MIN_SPLIT) and close[i - 1] > 0 and close[i] > 0 and \
                abs(math.log(close[i] / close[i - 1]) + r) < abs(r) / 3:
            ratio[i] = 1.0                                           # its history still shows the jump: already as traded
    later = np.append(np.cumprod(ratio[::-1])[::-1][1:], 1.0)        # the splits after each day, not that day's own
    return pd.DataFrame({"date": date, "close": close * later, "volume": volume / later, "split": split})


def from_yahoo(raw: pd.DataFrame, tickers: list) -> pd.DataFrame:
    parts = []
    for t in tickers:
        if t not in raw.columns.get_level_values(0):
            continue
        g = raw[t].dropna(subset=["Close"])
        g = g[g["Close"] > 0]
        if len(g):
            parts.append(convert(pd.to_datetime(g.index).strftime("%Y-%m-%d"), g["Close"], g["Volume"],
                                 g["Stock Splits"] if "Stock Splits" in g else np.zeros(len(g))).assign(ticker=t))
    return pd.concat(parts, ignore_index=True)[COLS] if parts else pd.DataFrame(columns=COLS)


def held(folder: Path = DIR) -> set:
    return set().union(*(set(pd.read_parquet(f, columns=["ticker"])["ticker"].unique()) for f in folder.glob("part_*.parquet")),
                       set())


def load(start: str, end: str, folder: Path = DIR) -> pd.DataFrame:
    parts = [pd.read_parquet(f, filters=[("date", ">=", start), ("date", "<=", end)]) for f in sorted(folder.glob("part_*.parquet"))]
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=COLS)


def closes(dates: list, folder: Path = DIR) -> pd.DataFrame:
    """ticker, date, close on these days only."""
    parts = [pd.read_parquet(f, columns=["ticker", "date", "close"], filters=[("date", "in", list(dates))]) for f in sorted(folder.glob("part_*.parquet"))]
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=["ticker", "date", "close"])


def matrices(dates: list, tickers: list, folder: Path = DIR) -> dict:
    """close, volume and split as arrays (sessions x stocks); NaN where Yahoo has no bar."""
    df = load(dates[0], dates[-1], folder)
    di, ti = {d: i for i, d in enumerate(dates)}, {t: j for j, t in enumerate(tickers)}
    i, j = df["date"].map(di), df["ticker"].map(ti)
    ok = (i.notna() & j.notna()).to_numpy()
    out = {}
    for c in ("close", "volume", "split"):
        out[c] = np.full((len(dates), len(tickers)), np.nan)
        out[c][i[ok].astype(int), j[ok].astype(int)] = df[c].to_numpy(dtype=float)[ok]
    return out


def pull(conn, folder: Path = DIR) -> int:
    import time

    import yfinance as yf
    from yfinance.exceptions import YFRateLimitError
    folder.mkdir(parents=True, exist_ok=True)
    tried_file = folder / "no_data.txt"
    have = held(folder) | set(tried_file.read_text().split() if tried_file.exists() else ())
    todo = [r[0] for r in conn.execute("SELECT ticker FROM symbols WHERE security_type='common_stock' ORDER BY ticker")
            if r[0] not in have]
    n = 1 + max([int(f.stem.split("_")[1]) for f in folder.glob("part_*.parquet")], default=0)
    log.info(f"{len(have):,} done, {len(todo):,} to fetch")
    for i in range(0, len(todo), BATCH):
        b = todo[i:i + BATCH]
        try:
            raw = yf.download(b, start=START, group_by="ticker", auto_adjust=False, actions=True, threads=True, progress=False)
        except YFRateLimitError:
            log.warning("Yahoo is throttling: stopped; run --pull again later")
            return 2
        df = from_yahoo(raw, b) if raw is not None and len(raw) else pd.DataFrame(columns=COLS)
        got = set(df["ticker"].unique())
        if len(got) < len(b) / 2:                                    # throttled and empty look the same (backfill.fetch_batch)
            log.warning(f"only {len(got)} of {len(b)} came back: stopped; run --pull again later")
            return 2
        df["close"], df["split"] = df["close"].astype("float32"), df["split"].astype("float32")
        df.to_parquet(folder / f"part_{n:03d}.parquet", index=False)
        with tried_file.open("a") as fh:
            fh.writelines(f"{t}\n" for t in b if t not in got)
        log.info(f"part {n}: {len(got)} of {len(b)} stocks, {len(df):,} days, {(df['split'] > 0).sum()} splits")
        n += 1
        time.sleep(PAUSE)
    return 0


FLOOR_WINDOWS = (("2007-01-01", "2015-12-31"), ("2016-01-01", "2019-12-31"), ("2020-01-01", "2022-12-31"))


def floor_effect(p, close: np.ndarray, floor: float, volume_ok: np.ndarray, first: int, hold: int = 20) -> dict:
    """Stock-days the price floor decides differently on the two prices, and what those stocks did next (from the next
    open, `hold` sessions). p: an alpha101.Panel of adjusted prices; close: as traded."""
    o = p.f["open"]
    nxt = np.full_like(o, np.nan)
    with np.errstate(all="ignore"):
        nxt[:-1 - hold] = o[1 + hold:] / o[1:-hold] - 1
        adj, real = p.f["close"] >= floor, close >= floor
    base = volume_ok & np.isfinite(close) & np.isfinite(p.f["close"])
    base[:first] = False
    known = np.isfinite(nxt)
    out = {}
    for name, m in (("in on both", adj & real), ("in only on adjusted prices", adj & ~real), ("in only as traded", ~adj & real)):
        m = m & base
        r = nxt[m & known]
        out[name] = {"stock_days": int(m.sum()), "stocks": int(m.any(axis=0).sum()),
                     "mean": float(r.mean()) if len(r) else float("nan"), "median": float(np.median(r)) if len(r) else float("nan")}
    return out


def floor_report(conn, cfg) -> str:
    import alpha101
    floor, dv_min = float(cfg["risk"]["min_price"]), float(cfg["risk"]["min_dollar_volume"])
    L = [f"Stock-days with ${dv_min / 1e6:g}M a day; return = the next 20 sessions from the next open", "",
         "| window | the ${:g} floor lets it in | stock-days | stocks | mean | median |".format(floor), "|---|---|---:|---:|---:|---:|"]
    for a, b in FLOOR_WINDOWS:
        p = alpha101.load_panel(conn, cfg, a, b, synthetic=False)
        m = matrices(p.dates, p.tickers)
        with np.errstate(invalid="ignore"):
            vol = alpha101.ts_sum(p.f["close"] * p.f["volume"], 20) / 20 >= dv_min
        res = floor_effect(p, m["close"], floor, vol, next(i for i, d in enumerate(p.dates) if d >= a))
        for k, v in res.items():
            L.append(f"| {a[:4]}-{b[:4]} | {k} | {v['stock_days']:,} | {v['stocks']:,} | {v['mean']:+.2%} | {v['median']:+.2%} |")
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--pull", action="store_true")
    ap.add_argument("--floor", action="store_true")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s:%(name)s:%(message)s")
    logging.getLogger("yfinance").setLevel(logging.CRITICAL)
    conn = sqlite3.connect(f"file:{ROOT / 'data' / 'market_data.db'}?mode=ro", uri=True)
    if a.pull:
        return pull(conn)
    if a.floor:
        from universe import load_config
        print(floor_report(conn, load_config()))
        return 0
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
