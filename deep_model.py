"""
Deep learning on prices (Stage AQ11): a neural network that sees nothing but a stock's own past returns.

After Krauss, Do and Huck (2017, European Journal of Operational Research), who fed a deep network the returns over the last 1 to 20
days and the last 40, 60 ... 240 days and let it sort stocks into the better and the worse half of the day. Here each return is
divided by the stock's own daily swing over that many days, so a quiet stock and a wild one look alike, and the swing itself is one
more input. Three hidden layers, one network a year, trained on the ten years before it (the last weeks are left out: their sessions
end inside the new year). The average of SEEDS networks is the score, because one network alone depends on its random start.

    dnn_week     the chance that the stock ends the next 5 sessions in the better half of the day's stocks, bought at the next open
    dnn_month    the same over 20 sessions

Which stocks and days are learned from and scored is taken from run_model.py's files, so that one runs first. Living companies only
are learned from; dead ones are scored by the same networks from their own bars in survivorship_backtest.py.

Files in data/deep_model/ (git-ignored, all rebuildable): sample_YYYY.parquet, net_YYYY.npz, scores_YYYY.parquet.

    ./run_bounded.sh ./venv/bin/python deep_model.py --build     # every year that is missing, oldest first
    ./run_bounded.sh ./venv/bin/python deep_model.py --score     # nightly: the days since the last score
    ./venv/bin/python deep_model.py --report                     # how the highest and lowest tenth ended, year by year
"""
import runtime  # noqa: F401  — must precede numpy/pandas/scikit-learn
import argparse
import datetime as dt
import logging
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

import run_model
import storage
from universe import load_config

log = logging.getLogger("deep_model")
DIR = Path(__file__).resolve().parent / "data" / "deep_model"
PREFIX = "dnn_"
AHEAD = {"week": 5, "month": 20}
COLS = [PREFIX + n for n in AHEAD]
LAGS = [*range(1, 21), *range(40, 241, 20)]
INPUTS = [f"r{m}" for m in LAGS] + ["swing"]
BACK = 240                                  # sessions a stock needs before it can be scored
LAYERS, EPOCHS, SEEDS, YEARS = (64, 32, 16), 8, 5, 10
FIRST_SAMPLE, FIRST_SCORE, GAP = run_model.FIRST_SAMPLE, run_model.FIRST_SCORE, run_model.GAP


def inputs(close: np.ndarray) -> np.ndarray:
    """One row of INPUTS per bar of one stock; unknown until BACK sessions have passed."""
    out = np.full((len(close), len(INPUTS)), np.nan, dtype="float32")
    if len(close) <= BACK:
        return out
    with np.errstate(divide="ignore", invalid="ignore"):
        lg = np.log(np.where(close > 0, close, np.nan))
        day = np.diff(lg)
        w = np.lib.stride_tricks.sliding_window_view(day, BACK)
        swing = w.std(axis=1)
        swing = np.where(swing > 1e-4, swing, np.nan)           # a price that never moves says nothing
        for j, m in enumerate(LAGS):
            out[BACK:, j] = np.clip((lg[BACK:] - lg[BACK - m:len(lg) - m]) / (swing * m ** 0.5), -6, 6)
        out[BACK:, -1] = np.log(swing / 0.025) / 0.6
    out[~np.isfinite(out).all(axis=1)] = np.nan
    return out


def rows_of(conn, df: pd.DataFrame, hi: str, ends: bool) -> tuple:
    """(inputs, returns over each of AHEAD from the next open) for every (ticker, date) of `df`; `hi`: the last bar that may be read."""
    day, lo = pd.to_datetime(df["date"]).to_numpy().astype("datetime64[D]"), pd.to_datetime(df["date"]).min() - pd.Timedelta(days=400)
    x, r = np.full((len(df), len(INPUTS)), np.nan, dtype="float32"), np.full((len(df), len(AHEAD)), np.nan, dtype="float32")
    for t, at in df.reset_index(drop=True).groupby("ticker", observed=True).indices.items():
        q = np.array(conn.execute('SELECT julianday(date), "open", close FROM prices WHERE ticker=? AND date BETWEEN ? AND ? AND close>0 '
                                  "ORDER BY date", (str(t), str(lo.date()), hi)).fetchall(), dtype="float64")
        if len(q) <= BACK:
            continue
        d = (q[:, 0] - 2440587.5).round().astype("int64").astype("datetime64[D]")
        i = np.minimum(np.searchsorted(d, day[at]), len(q) - 1)
        ok = d[i] == day[at]
        x[at[ok]] = inputs(q[:, 2])[i[ok]]
        if ends:
            entry = np.append(np.where(q[1:, 1] > 0, q[1:, 1], np.nan), np.nan)
            for j, n in enumerate(AHEAD.values()):
                last = np.append(q[n:, 2], np.full(min(n, len(q)), np.nan))
                r[at[ok], j] = (last / entry - 1)[i[ok]]
    return x, r


def _file(kind: str, year: int) -> Path:
    return DIR / f"{kind}_{year}.{'npz' if kind == 'net' else 'parquet'}"


def train(year: int) -> list:
    """The networks of `year`, from the samples of the YEARS before it."""
    from sklearn.exceptions import ConvergenceWarning
    from sklearn.neural_network import MLPClassifier
    from threadpoolctl import threadpool_limits
    end = np.datetime64(dt.date(year, 1, 1) - dt.timedelta(days=GAP))
    s = pd.concat([pd.read_parquet(_file("sample", y)) for y in range(year - YEARS, year) if _file("sample", y).exists()], ignore_index=True)
    s = s[s["date"].to_numpy() < end]
    x, y, nets, last = s[INPUTS].to_numpy("float32"), s[list(AHEAD)].to_numpy("int8"), {}, s["date"].max().date()
    del s
    for k in range(SEEDS):
        with warnings.catch_warnings(), threadpool_limits(1):               # these matrices are small: several threads only wait for each other
            warnings.simplefilter("ignore", ConvergenceWarning)             # a fixed number of passes, on purpose
            m = MLPClassifier(LAYERS, batch_size=1024, alpha=1e-3, max_iter=EPOCHS, random_state=k).fit(x, y)
        nets |= {f"w{k}_{i}": c.astype("float32") for i, c in enumerate(m.coefs_)} | {f"b{k}_{i}": c.astype("float32") for i, c in enumerate(m.intercepts_)}
        log.info(f"{year}: network {k + 1} of {SEEDS} from {len(x):,} rows to {last}, loss {m.loss_:.4f}")
    run_model.make(DIR)
    np.savez(_file("net", year), **nets)
    return model(year)


def model(year: int):
    """The newest networks a day in `year` may use: a list of [(weights, bias), ...]."""
    have = [y for y in range(FIRST_SCORE, year + 1) if _file("net", y).exists()]
    if not have:
        return None
    with np.load(_file("net", have[-1])) as z:
        return [[(z[f"w{k}_{i}"], z[f"b{k}_{i}"]) for i in range(len(LAYERS) + 1)] for k in range(SEEDS)]


def predict(nets, x: np.ndarray) -> np.ndarray:
    """The average chance of each of AHEAD; unknown inputs stay unknown."""
    out = np.zeros((len(x), len(AHEAD)), dtype="float32")
    for net in nets:
        for a in range(0, len(x), 200_000):
            h = x[a:a + 200_000]
            for w, b in net[:-1]:
                h = np.maximum(h @ w + b, 0)
            out[a:a + 200_000] += 1 / (1 + np.exp(-(h @ net[-1][0] + net[-1][1]))) / len(nets)
    return out


def scored(nets, x: np.ndarray, df: pd.DataFrame) -> pd.DataFrame:
    p, ok = predict(nets, x), np.isfinite(x).all(axis=1)
    got = pd.DataFrame(p, columns=list(AHEAD)).assign(ticker=df["ticker"].astype(str).to_numpy(),
                                                      date=pd.to_datetime(df["date"]).to_numpy().astype("datetime64[ns]"))
    return got[ok].reset_index(drop=True)


def better_half(r: np.ndarray, date: np.ndarray) -> np.ndarray:
    """1 where a return is over the median of its day."""
    d = pd.DataFrame(r)
    return (d > d.groupby(date).transform("median")).to_numpy("int8")


def build(conn) -> int:
    """Every year without its files. Resumable; the newest years are made again until all their sessions are over."""
    last, n = run_model.last_day(conn), 0
    for y in range(FIRST_SAMPLE, int(last[:4]) + 1):
        src, f = run_model._file("sample", y), _file("sample", y)
        if src.exists() and not (f.exists() and f.stat().st_mtime > src.stat().st_mtime):
            df = pd.read_parquet(src, columns=["ticker", "date"])
            x, r = rows_of(conn, df, last, True)
            ok = np.isfinite(x).all(axis=1) & np.isfinite(r).all(axis=1)
            date = df["date"].to_numpy()[ok]
            run_model._write(pd.DataFrame(x[ok], columns=INPUTS).assign(**dict(zip(AHEAD, better_half(r[ok], date).T)), date=date), f)
            log.info(f"{y}: {int(ok.sum()):,} of {len(df):,} rows to learn from")
            n += 1
        src, f = run_model._file("scores", y), _file("scores", y)
        if y < FIRST_SCORE or not src.exists() or f.exists():
            continue
        nets = model(y) if _file("net", y).exists() else train(y)
        df = pd.read_parquet(src, columns=["ticker", "date"])
        run_model._write(scored(nets, rows_of(conn, df, last, False)[0], df), f)
        n += 1
    return n


def score(conn) -> int:
    """The days run_model.py has scored and this has not, and a few again: prices get corrected. A new year is trained first."""
    year = int(run_model.last_day(conn)[:4])
    f, src = _file("scores", year), run_model._file("scores", year)
    if not (f.exists() and src.exists() and _file("net", year).exists()):
        return build(conn)
    old, df = pd.read_parquet(f), pd.read_parquet(src, columns=["ticker", "date"])
    start = old["date"].max() - pd.Timedelta(days=4)
    df = df[df["date"] >= start].reset_index(drop=True)
    if df.empty:
        return 0
    new = scored(model(year), rows_of(conn, df, run_model.last_day(conn), False)[0], df)
    run_model._write(pd.concat([old[old["date"] < start], new], ignore_index=True), f)
    log.info(f"scored from {start.date()}: {len(new):,} rows")
    return len(new)


# --- on a panel -----------------------------------------------------------------------------------------------------------
def _known(cols) -> list:
    cols = sorted(c for c in cols if c.startswith(PREFIX))
    unknown = [c for c in cols if c not in COLS]
    if unknown:
        raise KeyError(f"no network column {unknown}")
    return cols


def attach(conn, df: pd.DataFrame, cols, cik=None) -> pd.DataFrame:
    """Add `dnn_` columns to a (ticker, date) frame from the stored scores. A day without a score stays unknown."""
    cols = _known(cols)
    return df.assign(**run_model.stored(_file, df, {c: c.removeprefix(PREFIX) for c in cols}))


def attach_bars(df: pd.DataFrame, bars: pd.DataFrame, cols) -> pd.DataFrame:
    """The same for companies without stored scores (the dead ones), from their own `bars`, each year by its own networks."""
    cols = _known(cols)
    b = bars.sort_values(["ticker", "date"]).reset_index(drop=True)
    x = np.full((len(b), len(INPUTS)), np.nan, dtype="float32")
    for at in b.groupby("ticker", observed=True).indices.values():
        x[at] = inputs(b["close"].to_numpy("float64")[at])
    day = pd.to_datetime(b["date"])
    p, ok, years = np.full((len(b), len(AHEAD)), np.nan, dtype="float32"), np.isfinite(x).all(axis=1), day.dt.year.to_numpy()
    for y in np.unique(years):
        nets, at = model(int(y)), np.flatnonzero((years == y) & ok)
        if nets and len(at):
            p[at] = predict(nets, x[at])
    got = pd.DataFrame(p, columns=COLS, index=pd.MultiIndex.from_arrays([b["ticker"].astype(str), day]))[cols]
    got = got[~got.index.duplicated()].reindex(pd.MultiIndex.from_arrays([df["ticker"].astype(str), pd.to_datetime(df["date"])]))
    return df.assign(**{c: got[c].to_numpy("float32") for c in cols})


def report(conn) -> str:
    """The average return of the tenth with the highest and the lowest score, on the sampled sessions of the scored years."""
    out = ["year   20 sessions: highest tenth  lowest tenth  |  5 sessions: highest  lowest"]
    for y in range(FIRST_SCORE, dt.date.today().year + 1):
        if not (_file("scores", y).exists() and run_model._file("sample", y).exists()):
            continue
        s = pd.read_parquet(run_model._file("sample", y), columns=["ticker", "date"]).merge(pd.read_parquet(_file("scores", y)), on=["ticker", "date"])
        r = pd.DataFrame(rows_of(conn, s, run_model.last_day(conn), True)[1], columns=list(AHEAD))
        line = []
        for n in ("month", "week"):
            k = s[n].groupby(s["date"]).rank(pct=True)
            line += [f"{r[n][k > 0.9].clip(upper=2).mean():.2%}", f"{r[n][k <= 0.1].clip(upper=2).mean():.2%}"]
        out.append(f"{y}   {line[0]:>26}  {line[1]:>12}  |  {line[2]:>19}  {line[3]:>6}")
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for f in ("build", "score", "report"):
        ap.add_argument(f"--{f}", action="store_true")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s:%(name)s:%(message)s")
    conn = storage.connect(load_config()["database"]["market_data_path"])
    if a.build or a.score:
        (build if a.build else score)(conn)
    if a.report:
        print(report(conn))
    return 0


if __name__ == "__main__":
    sys.exit(main())
