"""
Share volume for the history tests (Stage AQ9d). Names start with `shr_`:

    shr_volume     shares traded that day, as traded
    shr_turn21     ) shares traded a day over the last 21, 126 or 252 sessions, as a part of all shares the company has
    shr_turn126    ) (Datar, Naik and Radcliffe 1998; Lee and Swaminathan 2000)
    shr_turn252    )
    shr_turnvar    how uneven that turnover is: standard deviation over average, 126 sessions (Chordia et al. 2001)
    shr_turnchg    the last 21 sessions' volume against the last 252
    shr_high50     part of the previous 49 sessions with less volume than today (Gervais, Kaniel and Mingelgrin 2001)

`prices.volume` is adjusted for every later split, so a ranking of it across stocks knows which ones split afterwards.
The share count is the last filing's, from its first tradeable session, for at most MAX_AGE days; none means no turnover.
Every ratio here uses the same adjustment above and below the line, so it cancels.
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import numpy as np
import pandas as pd

PREFIX = "shr_"
TURN = {"turn21": 21, "turn126": 126, "turn252": 252}
COLS = [PREFIX + c for c in ("volume", *TURN, "turnvar", "turnchg", "high50")]
LOOK, CHUNK, MAX_AGE = 252, 400, 200
LEAST, MOST = 1e-5, 0.5                     # a year's trading under 0.25% of all shares, or half of them every day: a wrong share count


def split_after(ticker: np.ndarray, date: np.ndarray, splits: pd.DataFrame) -> np.ndarray:
    """For each (ticker, date): the product of the ratios of the splits after that day. `splits`: ticker, date, ratio."""
    out = np.ones(len(ticker))
    by = {t: g for t, g in splits[splits["ratio"] > 0].groupby("ticker")}
    rows = pd.Series(np.arange(len(ticker))).groupby(np.asarray(ticker)).indices if by else {}
    for t, g in by.items():
        if t in rows:
            i = rows[t]
            g = g.sort_values("date")
            later = np.append(np.cumprod(g["ratio"].to_numpy(float)[::-1])[::-1], 1.0)
            out[i] = later[np.searchsorted(g["date"].to_numpy(), date[i], side="right")]
    return out


def measure(bars: pd.DataFrame, want) -> pd.DataFrame:
    """The columns for bars (ticker, date, volume, later, per_share), oldest first in each stock. `later`: the splits still
    to come; `per_share`: one over all shares, in the units of `volume`."""
    by, v, out = bars["ticker"], bars["volume"].astype("float64"), {}

    def avg(x, n, least=None):
        return x.groupby(by, sort=False).rolling(n, min_periods=least or n).mean().to_numpy()
    for c, n in TURN.items():
        if c in want:
            t = avg(v, n) * bars["per_share"].to_numpy()
            out[c] = np.where((t >= LEAST) & (t <= MOST), t, np.nan)
    if "turnvar" in want:
        r = v.groupby(by, sort=False).rolling(126)
        m = r.mean().to_numpy()
        out["turnvar"] = r.std().to_numpy() / np.where(m > 0, m, np.nan)
    if "turnchg" in want:
        m = avg(v, 252)
        out["turnchg"] = avg(v, 21) / np.where(m > 0, m, np.nan) - 1
    if "high50" in want:
        out["high50"] = (v.groupby(by, sort=False).rolling(50).rank(method="min").to_numpy() - 1) / 49
    if "volume" in want:
        out["volume"] = v.to_numpy() / bars["later"].to_numpy()
    return pd.DataFrame(out, index=bars.index)


def shares(conn, names: list) -> pd.DataFrame:
    """(ticker, day, count): shares outstanding by each filing, from the day it could be traded on."""
    x = pd.read_sql_query(
        "SELECT f.ticker, s.first_tradeable AS day, f.filed, f.period, f.market_cap / p.close AS count FROM fundamentals f "
        "JOIN filing_prices p ON p.ticker = f.ticker AND p.filed = f.filed JOIN sec_filings s ON s.adsh = f.adsh "
        f"WHERE f.ticker IN ({','.join('?' * len(names))}) AND f.market_cap > 0 AND p.close > 0 AND s.first_tradeable IS NOT NULL",
        conn, params=names)
    return x.sort_values(["ticker", "day", "period"], ignore_index=True)


def attach(conn, df: pd.DataFrame, cols, cik=None) -> pd.DataFrame:
    """Add `shr_` columns to a (ticker, date) frame, from the prices table."""
    cols = _known(cols)
    out = {c: np.full(len(df), np.nan, dtype="float32") for c in cols}
    if df.empty or not cols:
        return df.assign(**out)
    want = {c[len(PREFIX):] for c in cols}
    day = pd.to_datetime(df["date"]).to_numpy().astype("datetime64[ns]")
    lo = str((pd.Timestamp(day.min()) - pd.Timedelta(days=int(LOOK * 1.5) + 40)).date())
    hi, (code, names) = str(pd.Timestamp(day.max()).date()), pd.factorize(df["ticker"].astype(str))
    splits = pd.read_sql_query("SELECT ticker, date, ratio FROM splits", conn)
    for i in range(0, len(names), CHUNK):                                   # one block of prices in memory at a time
        part, at = list(names[i:i + CHUNK]), np.flatnonzero((code >= i) & (code < i + CHUNK))
        bars = pd.read_sql_query(f"SELECT ticker, date, volume FROM prices WHERE ticker IN ({','.join('?' * len(part))}) "
                                 "AND date BETWEEN ? AND ? AND close > 0 ORDER BY ticker, date", conn, params=(*part, lo, hi))
        if bars.empty:
            continue
        text = bars["date"].to_numpy()
        bars["later"] = split_after(bars["ticker"].to_numpy(), text, splits)
        bars["date"] = pd.to_datetime(bars["date"]).astype("datetime64[ns]")
        bars["per_share"] = np.nan
        if want & set(TURN):
            s = shares(conn, part)
            if len(s):
                filed = s["filed"].str[:4] + "-" + s["filed"].str[4:6] + "-" + s["filed"].str[6:8]
                s["per_share"] = 1 / (s["count"] * split_after(s["ticker"].to_numpy(), filed.to_numpy(), splits))
                s["day"] = pd.to_datetime(s["day"]).astype("datetime64[ns]")
                m = pd.merge_asof(bars[["ticker", "date"]].reset_index().sort_values("date", kind="stable"), s[["ticker", "day", "per_share"]]
                                  .sort_values("day", kind="stable"), left_on="date", right_on="day", by="ticker", tolerance=pd.Timedelta(days=MAX_AGE))
                bars["per_share"] = m.set_index("index")["per_share"].reindex(bars.index)
        _put(out, at, names[code[at]], day[at], bars, want)
    return df.assign(**out)


def attach_bars(df: pd.DataFrame, bars: pd.DataFrame, cols) -> pd.DataFrame:
    """The same for companies with no ticker (the dead ones): `bars` (ticker, date, close, volume) are their own, never split,
    and turnover is dollars traded over the market value in `df` (market_cap)."""
    cols = _known(cols)
    out = {c: np.full(len(df), np.nan, dtype="float32") for c in cols}
    if len(df) and len(bars) and cols:
        want = {c[len(PREFIX):] for c in cols}
        b = bars[["ticker", "date", "close", "volume"]].assign(ticker=bars["ticker"].astype(str), later=1.0,
                                                               date=pd.to_datetime(bars["date"]).astype("datetime64[ns]"))
        b = b.sort_values(["ticker", "date"], ignore_index=True)
        cap = df["market_cap"] if "market_cap" in df.columns else np.full(len(df), np.nan)
        cap = pd.DataFrame({"ticker": df["ticker"].astype(str).to_numpy(), "cap": np.asarray(cap, dtype="float64"),
                            "date": pd.to_datetime(df["date"]).to_numpy().astype("datetime64[ns]")}).drop_duplicates(["ticker", "date"])
        b = b.merge(cap, on=["ticker", "date"], how="left")
        b["per_share"] = b["close"] / b["cap"].where(b["cap"] > 0)
        _put(out, np.arange(len(df)), df["ticker"].astype(str).to_numpy(), pd.to_datetime(df["date"]).to_numpy().astype("datetime64[ns]"), b, want)
    return df.assign(**out)


def _known(cols) -> list:
    cols = sorted(c for c in cols if c.startswith(PREFIX))
    unknown = [c for c in cols if c not in COLS]
    if unknown:
        raise KeyError(f"no volume column {unknown}")
    return cols


def _put(out: dict, at, ticker, day, bars: pd.DataFrame, want) -> None:
    got = measure(bars, want)
    row = pd.Series(np.arange(len(bars)), index=pd.MultiIndex.from_arrays([bars["ticker"], bars["date"]]))
    k = row.reindex(pd.MultiIndex.from_arrays([ticker, day])).to_numpy()
    ok = np.isfinite(k)
    for c in got.columns:
        out[PREFIX + c][at[ok]] = got[c].to_numpy()[k[ok].astype("int64")]
