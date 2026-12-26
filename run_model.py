"""
Big runs (Stage AQ12, owner 2026-12-26: "why can't our system find the big runs?").

One model a year scores every stock on both sides of the same coin over the next 20 sessions, bought at the next open:

    run_up      the chance that it closes 20% or more higher on the last day
    run_down    the chance that it closes 20% or more lower
    run_edge    the first less the second: wild stocks score high on both, so either one alone only finds wild stocks

The model of a year is trained on the years before it (the last weeks are left out: their 20 sessions end inside the new year), so a
score never knows what came after it. It learns from every 5th session of stocks over the usual price and liquidity floors. Living
companies only: the dead ones are scored by the same models from their own bars in survivorship_backtest.py.

Files in data/run_model/ (git-ignored, all rebuildable): sample_YYYY.parquet (what the models learn from), model_YYYY.json,
scores_YYYY.parquet (ticker, date, up, down).

    ./run_bounded.sh ./venv/bin/python run_model.py --build     # every year that is missing, oldest first
    ./run_bounded.sh ./venv/bin/python run_model.py --score     # nightly: the days since the last score
    ./venv/bin/python run_model.py --report                     # how often the highest scores ran, year by year
"""
import runtime  # noqa: F401  — must precede numpy/pandas/xgboost
import argparse
import datetime as dt
import json
import logging
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import storage
from train_model import FEATURE_COLS
from universe import load_config

log = logging.getLogger("run_model")
DIR = Path(__file__).resolve().parent / "data" / "run_model"
PREFIX = "run_"
COLS = [PREFIX + c for c in ("up", "down", "edge")]
FIRST_SAMPLE, FIRST_SCORE = 2006, 2016
AHEAD, MOVE, EVERY = 20, 0.20, 5            # sessions held, the size of a big run, one session in EVERY is learned from
GAP = 40                                    # days left out before the year that is scored
# Read from the panel. The first list is turned into ratios below, so that no input knows a price level.
OWN = ["pat_vol60", "pat_ret252", "pat_ret12_1", "pat_ret5", "pat_steps", "pat_slope90", "pat_jump90", "pat_overnight21",
       "shr_turnchg", "shr_turnvar", "shr_high50", "ind_mom6", "ind_big5", "ind_mkt24", "ind_mktvol",
       "fil_rev_growth", "fil_eps_growth", "fil_margin"]
PANEL = ["market_cap", "book_to_market", "earnings_yield"]
NEEDS = OWN + PANEL                          # what a panel must hold before it can be scored
PLAIN = ["rsi_14", "roc_10", "adx_14", "bb_pct", "vol_ratio", "stoch_k", "cci_20", "willr_14", "chaikin_osc", "pct_of_52w_high",
         "pct_off_52w_low", "drawdown_200", "log_dollar_volume"]
INPUTS = PLAIN + ["atr", "to50", "to200", "macdh", "size", "book_to_market", "earnings_yield"] + OWN
SETTINGS = {"objective": "multi:softprob", "num_class": 3, "max_depth": 5, "eta": 0.05, "subsample": 0.5, "colsample_bytree": 0.5,
            "min_child_weight": 200, "tree_method": "hist", "seed": 7}
ROUNDS = 250


def inputs(df: pd.DataFrame) -> pd.DataFrame:
    """The model's inputs from a panel that holds the features, `close` and NEEDS."""
    c = df["close"].astype("float32")
    x = {n: df[n].to_numpy("float32") for n in PLAIN + OWN + ["book_to_market", "earnings_yield"]}
    x |= {"atr": df["atr_14"] / c, "to50": c / df["sma_50"] - 1, "to200": c / df["sma_200"] - 1, "macdh": df["macd_hist"] / c}
    cap = pd.Series(np.asarray(df["market_cap"], dtype="float64"))
    x["size"] = np.log10(cap.where(cap > 0)).to_numpy()
    return pd.DataFrame({n: np.asarray(x[n], dtype="float32") for n in INPUTS}).replace([np.inf, -np.inf], np.nan)


def side(entry: np.ndarray, last: np.ndarray) -> np.ndarray:
    """0 neither, 1 up MOVE or more, 2 down MOVE or more; -1 when the 20 sessions are not over or a price is missing."""
    with np.errstate(divide="ignore", invalid="ignore"):
        r = last / entry - 1
    return np.where(~np.isfinite(r), -1, np.where(r >= MOVE - 1e-9, 1, np.where(r <= -MOVE + 1e-9, 2, 0))).astype("int8")


def panel(conn, cfg, start: str, end: str) -> pd.DataFrame:
    df = storage.load_training_frame(conn, FEATURE_COLS, types=cfg["universe"]["tradeable_types"], start_date=start, end_date=end,
                                     min_price=cfg["risk"].get("min_price"), min_dollar_volume=cfg["risk"].get("min_dollar_volume"))
    return df if df.empty else storage.attach_fundamentals(conn, df, cols=tuple(PANEL), extras=set(NEEDS))


def ends(conn, df: pd.DataFrame, hi: str) -> np.ndarray:
    """side() for every row of `df`: bought at the next open, held AHEAD sessions."""
    code, names = pd.factorize(df["ticker"].astype(str))
    day, lo = pd.to_datetime(df["date"]).to_numpy().astype("datetime64[D]"), str(pd.to_datetime(df["date"]).min().date())
    out, at = np.full(len(df), -1, dtype="int8"), pd.Series(np.arange(len(df))).groupby(code).indices
    for k, t in enumerate(names):
        q = np.array(conn.execute('SELECT julianday(date), "open", close FROM prices WHERE ticker=? AND date BETWEEN ? AND ? AND close>0 '
                                  "ORDER BY date", (t, lo, hi)).fetchall(), dtype="float64")
        if not len(q):
            continue
        d = (q[:, 0] - 2440587.5).round().astype("int64").astype("datetime64[D]")
        i = np.searchsorted(d, day[at[k]])
        entry, last = np.append(q[1:, 1], np.nan), np.append(q[AHEAD:, 2], np.full(min(AHEAD, len(q)), np.nan))
        ok = (i < len(q)) & (d[np.minimum(i, len(q) - 1)] == day[at[k]])
        out[at[k][ok]] = side(np.where(entry > 0, entry, np.nan), last)[i[ok]]
    return out


def _file(kind: str, year: int) -> Path:
    return DIR / f"{kind}_{year}.{'json' if kind == 'model' else 'parquet'}"


def make(folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)


def _write(df: pd.DataFrame, path: Path) -> None:
    make(path.parent)
    tmp = path.with_suffix(".tmp")
    df.to_parquet(tmp, index=False)
    tmp.replace(path)


def train(year: int):
    """The model of `year`, from the samples of the years before it."""
    import xgboost as xgb
    end = np.datetime64(dt.date(year, 1, 1) - dt.timedelta(days=GAP))
    parts = [pd.read_parquet(_file("sample", y)) for y in range(FIRST_SAMPLE, year) if _file("sample", y).exists()]
    s = pd.concat(parts, ignore_index=True)
    s = s[(s["date"].to_numpy() < end) & (s["y"] >= 0)]
    m = xgb.train(SETTINGS, xgb.DMatrix(s[INPUTS], label=s["y"]), ROUNDS)
    DIR.mkdir(parents=True, exist_ok=True)
    m.save_model(_file("model", year))
    log.info(f"{year}: trained on {len(s):,} rows to {s['date'].max().date()}, {np.mean(s['y'] == 1):.1%} up and {np.mean(s['y'] == 2):.1%} down")
    return m


def model(year: int):
    """The newest model a day in `year` may use."""
    import xgboost as xgb
    have = [y for y in range(FIRST_SCORE, year + 1) if _file("model", y).exists()]
    if not have:
        return None
    m = xgb.Booster()
    m.load_model(_file("model", have[-1]))
    return m


def predict(m, x: pd.DataFrame) -> pd.DataFrame:
    import xgboost as xgb
    p = m.predict(xgb.DMatrix(x[INPUTS]))
    return pd.DataFrame({"up": p[:, 1].astype("float32"), "down": p[:, 2].astype("float32")})


def year_of(conn, cfg, year: int, last: str) -> None:
    """One year: its scores (by a model of the years before it) and the sample later years learn from."""
    if year >= FIRST_SCORE and not _file("model", year).exists():
        train(year)
    stop = min(f"{year}-12-31", last)
    df = panel(conn, cfg, f"{year}-01-01", stop)
    x, date, name = inputs(df), pd.to_datetime(df["date"]).to_numpy().astype("datetime64[ns]"), df["ticker"].astype(str).to_numpy()
    days = np.unique(date)
    m = np.isin(date, days[::EVERY])
    y = ends(conn, df[["ticker", "date"]][m].reset_index(drop=True), str(pd.Timestamp(stop) + pd.Timedelta(days=GAP))[:10])
    del df
    _write(x[m].reset_index(drop=True).assign(ticker=name[m], date=date[m], y=y), _file("sample", year))
    if year >= FIRST_SCORE:
        _write(predict(model(year), x).assign(ticker=name, date=date), _file("scores", year))
    log.info(f"{year}: {len(x):,} rows, {int(m.sum()):,} of them in the sample")


def last_day(conn) -> str:
    return conn.execute("SELECT MAX(date) FROM features").fetchone()[0]


def build(conn, cfg) -> int:
    """Every year without a full sample. Resumable: a finished year is never done again."""
    last, n = last_day(conn), 0
    done_file = DIR / "done.json"
    done = json.loads(done_file.read_text()) if done_file.exists() else {}
    for y in range(FIRST_SAMPLE, int(last[:4]) + 1):
        full = (dt.date(y, 12, 31) + dt.timedelta(days=GAP)).isoformat() <= last      # the last days' 20 sessions are over
        if done.get(str(y)) in ("full", last):
            continue
        year_of(conn, cfg, y, last)
        done[str(y)] = "full" if full else last
        done_file.write_text(json.dumps(done))
        n += 1
    return n


def score(conn, cfg) -> int:
    """The days since the last score. In a new year it first rebuilds the old year's sample and trains the new model."""
    last = last_day(conn)
    year = int(last[:4])
    if not _file("model", year).exists():
        return build(conn, cfg)
    f = _file("scores", year)
    old = pd.read_parquet(f) if f.exists() else pd.DataFrame(columns=["up", "down", "ticker", "date"])
    start = (old["date"].max() - pd.Timedelta(days=4)).date().isoformat() if len(old) else f"{year}-01-01"     # and a few again: prices get corrected
    df = panel(conn, cfg, start, last)
    if df.empty:
        return 0
    new = predict(model(year), inputs(df)).assign(ticker=df["ticker"].astype(str).to_numpy(), date=pd.to_datetime(df["date"]).to_numpy().astype("datetime64[ns]"))
    _write(pd.concat([old[old["date"] < pd.Timestamp(start)], new], ignore_index=True) if len(old) else new, f)
    log.info(f"scored {start} to {last}: {len(new):,} rows")
    return len(new)


# --- on a panel -----------------------------------------------------------------------------------------------------------
def _known(cols) -> list:
    cols = sorted(c for c in cols if c.startswith(PREFIX))
    unknown = [c for c in cols if c not in COLS]
    if unknown:
        raise KeyError(f"no big-run column {unknown}")
    return cols


def _add(df: pd.DataFrame, up, down, cols) -> pd.DataFrame:
    got = {"run_up": up, "run_down": down, "run_edge": np.asarray(up) - np.asarray(down)}
    return df.assign(**{c: np.asarray(got[c], dtype="float32") for c in cols})


def stored(file_of, df: pd.DataFrame, names: dict) -> dict:
    """{new column: values} for a (ticker, date) frame from the yearly score files; `names`: new column -> column in the files."""
    got = {c: np.full(len(df), np.nan, dtype="float32") for c in names}
    if len(df) and names:
        day, name = pd.to_datetime(df["date"]).to_numpy().astype("datetime64[ns]"), df["ticker"].astype(str)
        years = pd.DatetimeIndex(day).year
        for y in np.unique(years):
            if not file_of("scores", y).exists():
                continue
            s, at = pd.read_parquet(file_of("scores", y)), np.flatnonzero(years == y)
            known = pd.Index(s["ticker"].unique())
            whole = lambda t, d: known.get_indexer(t).astype("int64") * 1_000_000 + d.astype("datetime64[D]").astype("int64")   # noqa: E731
            keys = pd.Index(whole(s["ticker"], s["date"].to_numpy()))
            t = known.get_indexer(name.iloc[at])
            i = keys.get_indexer(whole(name.iloc[at], day[at]))
            ok = (i >= 0) & (t >= 0)
            for c, n in names.items():
                got[c][at[ok]] = s[n].to_numpy()[i[ok]]
    return got


def attach(conn, df: pd.DataFrame, cols, cik=None) -> pd.DataFrame:
    """Add `run_` columns to a (ticker, date) frame from the stored scores. A day without a score stays unknown."""
    got = stored(_file, df, {"up": "up", "down": "down"})
    return _add(df, got["up"], got["down"], _known(cols))


def attach_rows(df: pd.DataFrame, cols) -> pd.DataFrame:
    """The same for companies without stored scores (the dead ones): `df` holds the features and NEEDS, and each year's model scores them."""
    cols = _known(cols)
    up, down = np.full(len(df), np.nan, dtype="float32"), np.full(len(df), np.nan, dtype="float32")
    if len(df) and cols:
        x, years = inputs(df.reset_index(drop=True)), pd.DatetimeIndex(pd.to_datetime(df["date"])).year
        for y in np.unique(years):
            m, at = model(int(y)), np.flatnonzero(years == y)
            if m is not None:
                p = predict(m, x.iloc[at])
                up[at], down[at] = p["up"], p["down"]
    return _add(df, up, down, cols)


def report() -> str:
    """How the highest scores ended, from the sampled sessions of the years that were scored."""
    out = ["year   highest 1%: up 20%+  down 20%+  |  all stocks: up  down"]
    for y in range(FIRST_SCORE, dt.date.today().year + 1):
        if not (_file("scores", y).exists() and _file("sample", y).exists()):
            continue
        s = pd.read_parquet(_file("sample", y), columns=["ticker", "date", "y"]).merge(pd.read_parquet(_file("scores", y)), on=["ticker", "date"])
        s = s[s["y"] >= 0]
        if s.empty:
            continue
        top = s[(s["up"] - s["down"]).groupby(s["date"]).rank(pct=True) > 0.99]
        share = lambda q, k: f"{np.mean(q['y'] == k):.1%}"                                    # noqa: E731
        out.append(f"{y}   {share(top, 1):>18}  {share(top, 2):>9}  |  {share(s, 1):>14}  {share(s, 2):>4}")
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for f in ("build", "score", "report"):
        ap.add_argument(f"--{f}", action="store_true")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s:%(name)s:%(message)s")
    if a.report:
        print(report())
    if a.build or a.score:
        cfg = load_config()
        conn = storage.connect(cfg["database"]["market_data_path"])
        (build if a.build else score)(conn, cfg)
    return 0


if __name__ == "__main__":
    sys.exit(main())
