"""
Chart and candlestick patterns, trader setups and classic indicators, one column each. Stage AQ9b.

Every column answers one question at a day's close: "did this pattern complete today?" (1 or 0). The definitions are in
pattern_rules.py, one published reading each, fixed before any run. storage.attach_fundamentals adds the columns a rule
reads (their names start with `pat_`) to any panel, so a backtest, a paper fund, the stress battery and a live slot all
read the same thing from the same code.

- A column reads bars up to its own date only (tests/regression/test_patterns.py cuts the future off and compares).
- Bars are counted per stock, not per calendar day, so a halted day never breaks a pattern.
- A swing point is a high or low with five lower highs or higher lows on each side. It counts from the day it is
  confirmed, five sessions later, never from the day it happened.

    ./venv/bin/python patterns.py --list
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
from functools import cached_property

import numpy as np
import pandas as pd

PREFIX = "pat_"
CHUNK = 900               # stocks worked out at a time
SWING = 5                 # sessions on each side of a swing point
P = {}                    # name -> the pattern and how it is traded
HELP = {}                 # name -> a column that is no strategy by itself (an exit, a filter, a ranking input)


def pattern(name, group, source, why, hold=(5, 10), stop=2.5, exit=None, look=80, league="tactical", also=None):
    """Register a pattern that is a buying rule. `exit` is a HELP column that ends the trade early; `also` a feature column
    that must be 1 as well."""
    def add(fn):
        P[name] = {"fn": fn, "group": group, "source": source, "why": why, "hold": list(hold), "stop": stop, "exit": exit,
                   "look": look, "league": league, "also": also}
        return fn
    return add


def helper(name, look=80, flag=True):
    def add(fn):
        HELP[name] = {"fn": fn, "look": look, "flag": flag}
        return fn
    return add


def definition(col: str) -> dict:
    n = col[len(PREFIX):]
    d = P.get(n) or HELP.get(n)
    if d is None:
        raise KeyError(f"no pattern column {col}")
    return d


# --- the bars -----------------------------------------------------------------------------------------------------------

def s(x, n=1):
    """x, n bars ago."""
    return x.shift(n)


def first(x):
    """True on the first bar of a run of True."""
    return x & ~x.shift(1, fill_value=False)


def over(a, b):
    """a crosses above b (a table or a number)."""
    before = b.shift(1) if isinstance(b, pd.DataFrame) else b
    return (a > b) & (a.shift(1) <= before)


class Bars:
    """Open, high, low, close, volume as bar-number x stock tables, and what the patterns share."""

    def __init__(self, o, h, l, c, v):                                   # noqa: E741
        self.o, self.h, self.l, self.c, self.v = (x if isinstance(x, pd.DataFrame) else pd.DataFrame(x) for x in (o, h, l, c, v))
        self._kept = {}

    def _keep(self, key, make):
        if key not in self._kept:
            self._kept[key] = make()
        return self._kept[key]

    def sma(self, n, x="c"):
        return self._keep(("sma", n, x), lambda: getattr(self, x).rolling(n).mean())

    def ema(self, n, x="c"):
        return self._keep(("ema", n, x), lambda: getattr(self, x).ewm(span=n, adjust=False).mean())

    def hh(self, n):
        """Highest high of the n bars ending today."""
        return self._keep(("hh", n), lambda: self.h.rolling(n).max())

    def ll(self, n):
        return self._keep(("ll", n), lambda: self.l.rolling(n).min())

    def rsi(self, n):
        return self._keep(("rsi", n), lambda: rsi(self.c, n))

    def atr(self, n):
        return self._keep(("atr", n), lambda: self.tr.ewm(alpha=1 / n, adjust=False).mean())

    @cached_property
    def tr(self):
        p = s(self.c)
        return pd.DataFrame(np.fmax(self.h - self.l, np.fmax((self.h - p).abs(), (self.l - p).abs())), index=self.c.index, columns=self.c.columns)

    @cached_property
    def typical(self):
        return (self.h + self.l + self.c) / 3

    @cached_property
    def macd_hist(self):
        m = self.ema(12) - self.ema(26)
        return m - m.ewm(span=9, adjust=False).mean()

    @cached_property
    def dmi(self):
        """(+DI, -DI, ADX), 14 bars, Wilder."""
        up, dn = self.h.diff(), -self.l.diff()
        w = lambda x: x.ewm(alpha=1 / 14, adjust=False).mean()          # noqa: E731
        a = self.atr(14)
        p, m = 100 * w(up.where((up > dn) & (up > 0), 0.0)) / a, 100 * w(dn.where((dn > up) & (dn > 0), 0.0)) / a
        return p, m, w(100 * (p - m).abs() / (p + m).replace(0, np.nan))

    # Candle parts, in the usual convention (TA-Lib): long and short against the last ten bodies, shadows and "equal"
    # against the last ten ranges, both without today.
    @cached_property
    def body(self):
        return (self.c - self.o).abs()

    @cached_property
    def rng(self):
        return self.h - self.l

    @cached_property
    def avg_body(self):
        return s(self.body.rolling(10).mean())

    @cached_property
    def avg_rng(self):
        return s(self.rng.rolling(10).mean())

    @cached_property
    def top(self):
        return self.c.where(self.c > self.o, self.o)

    @cached_property
    def bot(self):
        return self.c.where(self.c < self.o, self.o)

    @cached_property
    def white(self):
        return self.c > self.o

    @cached_property
    def black(self):
        return self.c < self.o

    @cached_property
    def long(self):
        return self.body > self.avg_body

    @cached_property
    def short(self):
        return self.body < self.avg_body

    @cached_property
    def doji(self):
        return self.body <= 0.1 * self.avg_rng

    @cached_property
    def up_sh(self):
        return self.h - self.top

    @cached_property
    def lo_sh(self):
        return self.bot - self.l

    @cached_property
    def no_up(self):
        return self.up_sh < 0.1 * self.avg_rng

    @cached_property
    def no_lo(self):
        return self.lo_sh < 0.1 * self.avg_rng

    @cached_property
    def mid(self):
        return (self.o + self.c) / 2

    def same(self, a, b):
        return (a - b).abs() <= 0.05 * self.avg_rng

    def down(self, k):
        """The close k bars ago, before the pattern began, was under its 10-day average."""
        return s(self.c < self.sma(10), k).fillna(False).astype(bool)

    def up(self, k):
        return s(self.c > self.sma(10), k).fillna(False).astype(bool)

    def was(self, x, k=1):
        """A yes/no table k bars ago."""
        return x.shift(k, fill_value=False)

    # Swing points and the breaks of a level they set.
    @cached_property
    def stocks(self):
        """Per stock: (high, low, close, swing-high bars, swing-low bars) as arrays."""
        out, w = [], SWING
        H, L, C = self.h.to_numpy(), self.l.to_numpy(), self.c.to_numpy()
        hi = ((self.h > s(self.hh(w))) & (self.h >= self.h[::-1].rolling(w).max()[::-1].shift(-1))).to_numpy()
        lo = ((self.l < s(self.ll(w))) & (self.l <= self.l[::-1].rolling(w).min()[::-1].shift(-1))).to_numpy()
        for j in range(C.shape[1]):
            n = int(np.isfinite(C[:, j]).sum())
            out.append((H[:n, j], L[:n, j], C[:n, j], np.flatnonzero(hi[:n, j]).tolist(), np.flatnonzero(lo[:n, j]).tolist()))
        return out

    def breaks(self, find, touch=False):
        """
        The first close through a level set by swing points. `find(h, l, c, highs, lows)` yields (from bar, level, floor,
        last bar): from that bar the first close above `level` is the signal, unless a close under `floor` came before.
        `level` is a price or (bar, price, slope) for a line. With `touch` the pattern waits for the price to come DOWN to
        the level: the signal is the first bar whose low reaches it and whose close is back above.
        """
        out = np.zeros(self.c.shape, dtype=bool)
        for j, (h, l, c, hi, lo) in enumerate(self.stocks):              # noqa: E741
            n = len(c)
            for a, level, floor, b in find(h, l, c, hi, lo):
                if a >= n:
                    continue
                b = min(b, n - 1)
                x = c[a:b + 1]
                lv = level[1] + level[2] * (np.arange(a, b + 1) - level[0]) if isinstance(level, tuple) else level
                hit = (l[a:b + 1] <= lv) & (x > lv) if touch else x > lv
                if not hit.any():
                    continue
                k = int(hit.argmax())
                # The level must be new: a close already through it the day before is no break.
                if (x[:k] < floor).any() or x[k] < floor or (not touch and k == 0 and a > 0 and c[a - 1] > (lv[0] if isinstance(lv, np.ndarray) else lv)):
                    continue
                out[a + k, j] = True
        return pd.DataFrame(out, index=self.c.index, columns=self.c.columns)

    def by_bar(self, step):
        """For recursive indicators: step(t) is called bar by bar and returns that bar's row."""
        return pd.DataFrame(np.vstack([step(t) for t in range(len(self.c))]), index=self.c.index, columns=self.c.columns)


def rsi(x, n):
    d = x.diff()
    up, dn = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(), (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan)).fillna(np.inf)


# --- the columns on a panel ---------------------------------------------------------------------------------------------

def columns(names) -> list:
    """The pattern columns among `names`, checked."""
    out = sorted(c for c in names if c.startswith(PREFIX))
    for c in out:
        definition(c)
    return out


def compute(b: Bars, cols) -> dict:
    """{column: table} for one block of stocks."""
    out = {}
    for c in cols:
        d = definition(c)
        with np.errstate(all="ignore"):
            x = d["fn"](b)
        out[c] = x.fillna(False).astype("int8") if d.get("flag", True) else x.astype("float32")
    return out


def _add(df: pd.DataFrame, got: dict) -> pd.DataFrame:
    """All the new columns in one step: one at a time slows a wide panel down."""
    return pd.concat([df.drop(columns=[c for c in got if c in df.columns]), pd.DataFrame(got, index=df.index)], axis=1)


def attach_bars(df: pd.DataFrame, bars: pd.DataFrame, cols) -> pd.DataFrame:
    """Add the pattern columns to a (ticker, date) frame from `bars` (ticker, date, open, high, low, close, volume), which
    must reach back far enough. A row whose stock has no bar that day gets 0, or NaN for a number."""
    cols = columns(cols)
    kind = {c: definition(c).get("flag", True) for c in cols}
    got = {c: np.zeros(len(df), dtype="int8") if kind[c] else np.full(len(df), np.nan, dtype="float32") for c in cols}
    if len(bars) and len(df) and cols:
        bars = bars.assign(ticker=bars["ticker"].astype(str), date=pd.to_datetime(bars["date"])).sort_values(["ticker", "date"], ignore_index=True)
        where = pd.Series(np.arange(len(df)), index=pd.MultiIndex.from_arrays([df["ticker"].astype(str), pd.to_datetime(df["date"])]))
        names = bars["ticker"].unique()
        code = pd.Categorical(bars["ticker"], categories=names).codes.astype("int64")
        n = np.bincount(code)
        bar = np.arange(len(bars)) - np.repeat(np.cumsum(n) - n, n)      # the stock's own bar number
        for a in range(0, len(names), CHUNK):
            m = (code >= a) & (code < a + CHUNK)
            j, i = code[m] - a, bar[m]
            shape = (int(i.max()) + 1, int(j.max()) + 1)

            def table(col):
                x = np.full(shape, np.nan)
                x[i, j] = bars[col].to_numpy(dtype="float64", na_value=np.nan)[m]
                return x
            done = compute(Bars(*(table(x) for x in ("open", "high", "low", "close", "volume"))), cols)
            at = where.reindex(pd.MultiIndex.from_arrays([bars["ticker"].to_numpy()[m], bars["date"].to_numpy()[m]])).to_numpy()
            ok = np.isfinite(at)
            rows = at[ok].astype("int64")
            for c, x in done.items():
                got[c][rows] = x.to_numpy()[i[ok], j[ok]]
    return _add(df, got)


def attach(conn, df: pd.DataFrame, cols) -> pd.DataFrame:
    """The pattern columns for a panel, from the prices table."""
    cols = columns(cols)
    if df.empty or not cols:
        return df
    look, day = max(definition(c)["look"] for c in cols), pd.to_datetime(df["date"])
    lo = (day.min() - pd.Timedelta(days=int(look * 1.5) + 40)).date().isoformat()
    hi, code, names = day.max().date().isoformat(), *pd.factorize(df["ticker"].astype(str))
    got = {}
    for i in range(0, len(names), CHUNK):                                # one block of prices in memory at a time
        part, at = list(names[i:i + CHUNK]), np.flatnonzero((code >= i) & (code < i + CHUNK))
        bars = pd.read_sql_query(
            'SELECT ticker, date, "open" AS open, high, low, close, volume FROM prices WHERE ticker IN '
            f"({','.join('?' * len(part))}) AND date BETWEEN ? AND ? AND close > 0", conn, params=(*part, lo, hi))
        one = attach_bars(pd.DataFrame({"ticker": names[code[at]], "date": day.to_numpy()[at]}), bars, cols)
        for c in cols:
            got.setdefault(c, np.empty(len(df), dtype=one[c].dtype))[at] = one[c].to_numpy()
    return _add(df, got)


# --- as strategies ------------------------------------------------------------------------------------------------------

def genome(name: str, hold: int) -> dict:
    """Buy when the pattern completes; out on its own exit column, the stop or the day limit."""
    import strategy_factory as sf
    d = P[name]
    fires = sf.gt(sf.col(PREFIX + name), sf.k(0.5))
    if d["also"]:
        fires = sf.and_(fires, sf.gt(sf.col(d["also"]), sf.k(0.5)))
    out = sf.gt(sf.col(PREFIX + d["exit"]), sf.k(0.5)) if d["exit"] else None
    return sf.G(fires, out, d["stop"], hold)


# Run as a script this file is __main__; without the alias pattern_rules would fill a second copy of P.
import sys as _sys  # noqa: E402
_sys.modules.setdefault("patterns", _sys.modules[__name__])
import pattern_rules  # noqa: E402,F401  — registers every pattern


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--list", action="store_true")
    ap.parse_args(argv)
    for g in dict.fromkeys(d["group"] for d in P.values()):
        mine = {n: d for n, d in P.items() if d["group"] == g}
        print(f"\n  {g} ({len(mine)})")
        for n, d in mine.items():
            print(f"    {n:<26} {d['why'][:110]}")
    print(f"\n  {len(P)} patterns")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
