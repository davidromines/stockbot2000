"""
Published timing, rotation, chart, calendar and macro rules on exchange-traded funds (Stage AQ9, owner directive 2026-12-26:
"develop every single strategy"). One setting each, the published one, fixed here before any run.

A rule says at each close which funds it wants, best first. The trade is made at the NEXT open. `k` is how many it may hold,
each with 1/k of the money; when a rule wants nothing it holds nothing (a slot then lends the money to the next contender).
Every position carries a stop 10 x ATR(14) below its entry, judged on the close and sold at the next open (that fund is then left
alone for 5 sessions, as in a live slot), and an exit after 252 sessions. Tests, paper and live slots share this code:

    history 2006-2019   makes money per trade and in total, else REJECTED
    2020-2022           the same
    2023 -> today       one look, stored in holdout_results; then paper (rotation_funds.evaluate)

Two rules buy companies new to the market (`new_listings`), three buy closed-end funds below the value of what they own (fund_navs.py),
ten trade around changes of the stock indexes or pick from the Dow once a year (index_members.py); the same engine, but the list of names
changes from day to day. Nine compare what funds pay out against their price (dividend_cols.payout).

Daily numbers from FRED count one session late (T-bills two), weekly ones six or seven days late: that is when they can be read.

    ./venv/bin/python etf_rules.py --run        # every rule not tested yet (the research loop runs this daily)
    ./venv/bin/python etf_rules.py --report
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import datetime as dt
import logging
import sqlite3
import sys
from functools import lru_cache

import numpy as np
import pandas as pd

import cot
import dividend_cols
import features
import fund_navs
import index_members
import kalman_pair
import trading_calendar as tc

log = logging.getLogger("etf_rules")
STOP_ATR, MAX_HOLD, COOLDOWN, BPS = 10.0, 252, 5, 5.0
LIVE_YEARS = 5                                          # history `current` reads: the slowest rule needs 36 months
SECTORS = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]
EQUITY = ["SPY", "QQQ", "IWM", "DIA", "EFA", "EEM", *SECTORS]
BROAD = ["SPY", "QQQ", "IWM", "EFA", "EEM", "TLT", "GLD", "DBC"]
TREND = ["SPY", "EFA", "EEM", "TLT", "GLD", "VNQ", "DBC", "UUP", "USO", "SLV"]
COUNTRIES = ["EWA", "EWC", "EWD", "EWG", "EWH", "EWI", "EWJ", "EWK", "EWL", "EWM", "EWN", "EWO", "EWP", "EWQ", "EWS", "EWT",
             "EWU", "EWW", "EWY", "EWZ"]
SERIES = {"VIXCLS": 1, "VXVCLS": 1, "BAA10Y": 1, "T10Y3M": 1, "DGS3MO": 2}       # sessions late
WEEKLY = {"ICSA": 7, "WALCL": 7, **cot.SERIES}                                    # days late
BREADTH = {"rising": 0, "falling": 0, "highs": 0, "lows": 0, "above200": 0}      # shares of our liquid stocks (market_breadth.py)
RULES = {}


def rule(name, group, k, tickers, source, says, warm=252, years=LIVE_YEARS, more=None):
    """`tickers`: the funds, or a function (conn, start, end) -> tickers for a rule whose list changes; each name then waits only for
    its own `warm` sessions. `years`: the history `current` reads. `more` (conn, dates, tickers): what else the rule reads, as `p.more`."""
    def add(fn):
        RULES[name] = {"fn": fn, "group": group, "k": k, "tickers": tickers if callable(tickers) else list(tickers), "source": source,
                       "says": says, "warm": warm, "years": years, "more": more}
        return fn
    return add


def load_for(conn, name: str, start: str, end: str):
    """The panel one rule reads."""
    t, more = RULES[name]["tickers"], RULES[name]["more"]
    t = t(conn, start, end) if callable(t) else t
    p = load(conn, t, start, end)
    if more and p.dates:
        p.more = more(conn, p.dates, t)
    return p


# --- what a rule sees -----------------------------------------------------------------------------------------------------
class Panel:
    """Daily bars (sessions x funds) on SPY's sessions, FRED series as they could be read at each close, and the calendar of the
    session each decision is traded in."""

    def __init__(self, o, h, l, c, raw=None):
        self.c = c.ffill(limit=5)
        self.o, self.h, self.l = o, h, l
        self.dates = [str(d) for d in c.index]
        self.raw = raw or {}
        days = [dt.date.fromisoformat(d) for d in self.dates]
        cal = [_day(d) for d in tc.sessions(days[0], days[-1] + dt.timedelta(days=45))]
        at = {d: i for i, d in enumerate(cal)}
        nxt = [cal[at[d] + 1] if d in at else _day(tc.next_session(d)) for d in days]
        self.next, self.days = nxt, days
        self.month = np.array([d.month for d in nxt])
        self.first = _position(cal, nxt)                         # 1 = the first session of its month
        self.left = _position(cal[::-1], nxt) - 1                # 0 = the last session of its month
        self.before_holiday = np.array([_holiday_follows(d) for d in nxt])
        self.month_end = np.array([d.month != n.month for d, n in zip(days, nxt)])
        self.week_end = np.array([n.isocalendar()[:2] != d.isocalendar()[:2] for d, n in zip(days, nxt)])

    @property
    def m(self):
        return self.c[self.month_end]

    def atr(self):
        return pd.DataFrame({t: features.atr(self.h[t], self.l[t], self.c[t], 14) for t in self.c.columns})

    def known(self, name: str, fn=lambda x: x) -> pd.Series:
        """`fn` of a FRED series, as it could be read at each close. Nothing older than 15 days counts."""
        s = self.raw.get(name)
        if s is None or not len(s):
            return pd.Series(np.nan, index=self.c.index)
        s = fn(s).dropna()
        if name in WEEKLY:
            cut = [(d - dt.timedelta(days=WEEKLY[name])).isoformat() for d in self.days]
        else:
            n = SERIES[name] if name in SERIES else BREADTH[name]
            cut = [self.dates[i - n] if i >= n else "" for i in range(len(self.dates))]
        have, out = list(s.index), []
        for c, j in zip(cut, np.searchsorted(have, cut, side="right")):
            fresh = j and (dt.date.fromisoformat(c) - dt.date.fromisoformat(have[j - 1])).days <= 15
            out.append(float(s.iloc[j - 1]) if fresh else np.nan)
        return pd.Series(out, index=self.c.index)


def _day(d) -> dt.date:
    return d if type(d) is dt.date else dt.date.fromisoformat(str(d)[:10])


def _position(cal, days) -> np.ndarray:
    pos, n, seen = {}, 0, None
    for d in cal:
        n = n + 1 if (d.year, d.month) == seen else 1
        seen, pos[d] = (d.year, d.month), n
    return np.array([pos.get(d, 0) for d in days])


@lru_cache(maxsize=None)
def _holiday_follows(d: dt.date) -> bool:
    """A weekday without trading comes before the session after `d`."""
    x, end = d + dt.timedelta(days=1), _day(tc.next_session(d))
    while x < end:
        if x.weekday() < 5:
            return True
        x += dt.timedelta(days=1)
    return False


def load(conn, tickers, start: str, end: str) -> Panel:
    tickers = list(dict.fromkeys([*tickers, "SPY"]))
    q = pd.read_sql_query("SELECT ticker, date, open, high, low, close FROM prices WHERE date>=? AND date<=? AND ticker IN "
                          f"({','.join('?' * len(tickers))})", conn, params=[start, end, *tickers])
    dates = sorted(q.loc[q.ticker == "SPY", "date"])
    f = {x: q.pivot(index="date", columns="ticker", values=x).reindex(index=dates, columns=tickers).astype(float)
         for x in ("open", "high", "low", "close")}
    raw = {}
    for s in [*SERIES, *WEEKLY]:
        r = conn.execute("SELECT date, value FROM rates WHERE series=? AND date>=? AND date<=? ORDER BY date",
                         (s, str(int(start[:4]) - 2) + start[4:], end)).fetchall()
        raw[s] = pd.Series([x[1] for x in r], index=[str(x[0])[:10] for x in r], dtype=float)
    try:
        b = pd.read_sql_query(f"SELECT date, stocks, {', '.join(BREADTH)} FROM market_breadth WHERE date>=? AND date<=? ORDER BY date", conn,
                              params=[start, end], index_col="date")
        raw.update({x: b[x] / b["stocks"] for x in BREADTH})
    except (sqlite3.OperationalError, pd.errors.DatabaseError):          # not built yet: the breadth rules want nothing
        pass
    return Panel(f["open"], f["high"], f["low"], f["close"], raw)


# --- tools ----------------------------------------------------------------------------------------------------------------
def sma(x, n):
    return x.rolling(n, min_periods=n).mean()


def ema(x, n):
    return x.ewm(span=n, adjust=False, min_periods=n).mean()


def ret(x, n):
    return x / x.shift(n) - 1


def rsi(x, n):
    d = x.diff()
    up, dn = d.clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean(), \
        (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    return 100 - 100 / (1 + up / dn.replace(0, 1e-12))


def pick(score: pd.DataFrame, k: int) -> pd.DataFrame:
    """The k highest scores, best first: k, k-1, ... 1; everything else 0."""
    r = score.rank(axis=1, ascending=False, method="first")
    return (k + 1 - r).where(r <= k, 0.0).fillna(0.0)


def carry(p: Panel, w: pd.DataFrame) -> pd.DataFrame:
    """Decisions made at some closes, kept until the next one."""
    return w.reindex(p.c.index).ffill().fillna(0.0)


def monthly(p: Panel, w: pd.DataFrame) -> pd.DataFrame:
    return carry(p, w[p.month_end])


def only(p: Panel, ticker: str, on) -> pd.DataFrame:
    """One fund, held while `on`."""
    on = pd.Series(np.asarray(on), index=p.c.index)
    return pd.DataFrame({ticker: on.fillna(False).astype(float)})


def either(on: pd.Series, a: pd.DataFrame, b: pd.DataFrame) -> pd.DataFrame:
    """`a` where on, else `b`."""
    on = on.fillna(False).astype(bool)
    cols = list(dict.fromkeys([*a.columns, *b.columns]))
    a, b = a.reindex(columns=cols, fill_value=0.0), b.reindex(columns=cols, fill_value=0.0)
    return a.where(on, b)


def all_in(p: Panel, ticker: str, index=None) -> pd.DataFrame:
    return pd.DataFrame({ticker: 1.0}, index=p.c.index if index is None else index)


def between(enter: pd.DataFrame, leave: pd.DataFrame) -> pd.DataFrame:
    """Held from a session where `enter` until one where `leave` (leave wins)."""
    s = enter.astype(float).where(enter, np.nan)
    return s.mask(leave.reindex_like(enter).fillna(False).astype(bool), 0.0).ffill().fillna(0.0)


def ranked(w: pd.DataFrame, score: pd.DataFrame) -> pd.DataFrame:
    """The same holdings, highest `score` first (the order decides when there are more than k)."""
    r = score.where(w > 0).rank(axis=1, ascending=False, method="first")
    return (100 - r).where(w > 0, 0.0).fillna(0.0)


def above200(p, t):
    return p.c[t] > sma(p.c[t], 200)


def blend(m, unweighted=False):
    """Keller's momentum: 1, 3, 6 and 12 month returns, the recent ones weighing more (13612W) or not (13612U)."""
    a = [1, 1, 1, 1] if unweighted else [12, 4, 2, 1]
    return sum(x * ret(m, n) for x, n in zip(a, (1, 3, 6, 12))) / 4


# --- trend ----------------------------------------------------------------------------------------------------------------
@rule("faber_10_month", "trend", 5, ["SPY", "EFA", "IEF", "VNQ", "DBC"], "Faber 2007", "each asset above its 10-month average")
def _(p, t):
    m = p.m[t]
    return carry(p, (m > sma(m, 10)) * 1.0)


@rule("price_above_200_day", "trend", 1, ["SPY"], "Siegel 1998", "SPY above its 200-day average")
def _(p, t):
    return only(p, "SPY", above200(p, "SPY"))


@rule("leverage_2x_above_200_day", "trend", 1, ["SSO", "SPY"], "Gayed & Bilello 2016", "2x SPY while SPY is above its 200-day average")
def _(p, t):
    return only(p, "SSO", above200(p, "SPY"))


@rule("leverage_3x_above_200_day", "trend", 1, ["UPRO", "SPY"], "Gayed & Bilello 2016", "3x SPY while SPY is above its 200-day average")
def _(p, t):
    return only(p, "UPRO", above200(p, "SPY"))


@rule("nasdaq_2x_above_200_day", "trend", 1, ["QLD", "QQQ"], "Gayed & Bilello 2016", "2x QQQ while QQQ is above its 200-day average")
def _(p, t):
    return only(p, "QLD", above200(p, "QQQ"))


@rule("golden_cross", "trend", 4, BROAD, "Brock, Lakonishok & LeBaron 1992", "50-day average above the 200-day one")
def _(p, t):
    a, b = sma(p.c[t], 50), sma(p.c[t], 200)
    return ranked((a > b) * 1.0, a / b)


@rule("time_series_momentum", "trend", 4, TREND, "Moskowitz, Ooi & Pedersen 2012", "up over 12 months, by more than the volatility")
def _(p, t):
    c = p.c[t]
    r = ret(c, 252)
    return monthly(p, ranked((r > 0) * 1.0, r / c.pct_change(fill_method=None).rolling(60).std()))


@rule("turtle_55_20", "trend", 4, TREND, "Dennis & Eckhardt (Faith 2007)", "a 55-day high until a 20-day low")
def _(p, t):
    c = p.c[t]
    return ranked(between(c >= c.shift(1).rolling(55).max(), c <= c.shift(1).rolling(20).min()), ret(c, 55))


@rule("donchian_20_10", "trend", 4, TREND, "Donchian (Faith 2007, system 1)", "a 20-day high until a 10-day low")
def _(p, t):
    c = p.c[t]
    return ranked(between(c >= c.shift(1).rolling(20).max(), c <= c.shift(1).rolling(10).min()), ret(c, 20))


@rule("macd_12_26_9", "trend", 4, BROAD, "Appel 1979", "the MACD line above its signal line")
def _(p, t):
    x = ema(p.c[t], 12) - ema(p.c[t], 26)
    d = x - x.ewm(span=9, adjust=False).mean()
    return ranked((d > 0) * 1.0, d / p.c[t])


@rule("adx_directional", "trend", 4, BROAD, "Wilder 1978", "+DI above -DI with ADX above 25")
def _(p, t):
    up, dn = p.h[t].diff(), -p.l[t].diff()
    a = p.atr()[t]
    w = lambda x: x.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()        # noqa: E731
    pdi, mdi = w(up.where((up > dn) & (up > 0), 0.0)) / a, w(dn.where((dn > up) & (dn > 0), 0.0)) / a
    adx = 100 * w((pdi - mdi).abs() / (pdi + mdi))
    return ranked(((pdi > mdi) & (adx > 25)) * 1.0, adx)


@rule("parabolic_sar", "trend", 4, BROAD, "Wilder 1978", "above the parabolic stop-and-reverse")
def _(p, t):
    out = {}
    for x in t:
        h, l, w = p.h[x].to_numpy(), p.l[x].to_numpy(), np.zeros(len(p.c))
        ok = np.flatnonzero(np.isfinite(h) & np.isfinite(l))
        if len(ok) < 5:
            out[x] = w
            continue
        long, sar, ep, af = True, l[ok[0]], h[ok[0]], 0.02
        for a, i in zip(ok, ok[1:]):
            sar += af * (ep - sar)
            sar = min(sar, l[a]) if long else max(sar, h[a])
            if (long and l[i] < sar) or (not long and h[i] > sar):
                long, sar, af = not long, ep, 0.02
                ep = h[i] if long else l[i]
            elif (h[i] > ep) if long else (l[i] < ep):
                ep, af = (h[i] if long else l[i]), min(0.2, af + 0.02)
            w[i] = long
        out[x] = w
    return ranked(pd.DataFrame(out, index=p.c.index), ret(p.c[t], 20))


@rule("ichimoku_cloud", "trend", 4, BROAD, "Hosoda 1969", "above the cloud with the fast line over the slow one")
def _(p, t):
    mid = lambda n: (p.h[t].rolling(n).max() + p.l[t].rolling(n).min()) / 2        # noqa: E731
    fast, slow = mid(9), mid(26)
    a, b = ((fast + slow) / 2).shift(26), mid(52).shift(26)
    top = a.where(a > b, b)
    return ranked(((p.c[t] > top) & (fast > slow)) * 1.0, p.c[t] / top)


@rule("supertrend_10_3", "trend", 4, BROAD, "Seban 2008", "above the 3 x ATR trailing band")
def _(p, t):
    out = {}
    for x in t:
        c, mid = p.c[x].to_numpy(), ((p.h[x] + p.l[x]) / 2).to_numpy()
        a = features.atr(p.h[x], p.l[x], p.c[x], 10).to_numpy()
        w, up, lo, hi = np.zeros(len(c)), True, np.nan, np.nan
        for i in range(1, len(c)):
            if not np.isfinite(a[i]):
                continue
            nl, nh = mid[i] - 3 * a[i], mid[i] + 3 * a[i]
            lo = max(nl, lo) if np.isfinite(lo) and c[i - 1] > lo else nl
            hi = min(nh, hi) if np.isfinite(hi) and c[i - 1] < hi else nh
            up = c[i] >= lo if up else c[i] > hi
            w[i] = up
        out[x] = w
    return ranked(pd.DataFrame(out, index=p.c.index), ret(p.c[t], 20))


@rule("aroon_25", "trend", 4, BROAD, "Chande 1995", "the 25-day high is more recent than the 25-day low, and fresh")
def _(p, t):
    up = p.h[t].rolling(26).apply(np.argmax, raw=True) * 4
    dn = p.l[t].rolling(26).apply(np.argmin, raw=True) * 4
    return ranked(((up > dn) & (up > 70)) * 1.0, up - dn)


@rule("bollinger_breakout", "trend", 4, BROAD, "Bollinger 2001, method I", "a close over the upper band until the 20-day average")
def _(p, t):
    c = p.c[t]
    m, s = sma(c, 20), c.rolling(20).std()
    return ranked(between(c > m + 2 * s, c < m), (c - m) / s)


@rule("keltner_breakout", "trend", 4, BROAD, "Keltner 1960; Raschke", "a close over the 2 x ATR channel until its middle")
def _(p, t):
    c, m, a = p.c[t], ema(p.c[t], 20), p.atr()[t]
    return ranked(between(c > m + 2 * a, c < m), (c - m) / a)


@rule("kaufman_adaptive_average", "trend", 4, BROAD, "Kaufman 1995", "above an average that speeds up in a clean trend")
def _(p, t):
    out = {}
    for x in t:
        c = p.c[x]
        er = (c - c.shift(10)).abs() / c.diff().abs().rolling(10).sum()
        sc, v, k = ((er * (2 / 3 - 2 / 31) + 2 / 31) ** 2).to_numpy(), c.to_numpy(), np.nan
        w = np.zeros(len(v))
        for i in range(len(v)):
            if np.isfinite(sc[i]):
                k = v[i] if not np.isfinite(k) else k + sc[i] * (v[i] - k)
                w[i] = v[i] > k
        out[x] = w
    return ranked(pd.DataFrame(out, index=p.c.index), ret(p.c[t], 20))


@rule("heikin_ashi", "trend", 4, BROAD, "Valcu 2004", "weekly average candles that close above their open")
def _(p, t):
    out = {}
    for x in t:
        wk = np.cumsum(np.r_[0, p.week_end[:-1]])
        g = pd.DataFrame({"o": p.o[x], "h": p.h[x], "l": p.l[x], "c": p.c[x]}).groupby(wk)
        b = pd.DataFrame({"o": g.o.first(), "h": g.h.max(), "l": g.l.min(), "c": g.c.last()})
        hc, ho = b.mean(axis=1, skipna=False).to_numpy(), np.full(len(b), np.nan)
        for i in range(1, len(b)):
            ho[i] = (ho[i - 1] + hc[i - 1]) / 2 if np.isfinite(ho[i - 1]) else (b.o.iloc[i - 1] + b.c.iloc[i - 1]) / 2
        out[x] = (pd.Series(hc, b.index) > pd.Series(ho, b.index)).reindex(wk).to_numpy() * 1.0
    w = pd.DataFrame(out, index=p.c.index)
    return ranked(carry(p, w[p.week_end]), ret(p.c[t], 20))


@rule("coppock_curve", "trend", 2, ["SPY", "QQQ", "IWM", "EFA", "EEM"], "Coppock 1962", "the Coppock curve rises", warm=600)
def _(p, t):
    x = ret(p.m[t], 14) + ret(p.m[t], 11)
    w = np.arange(1, 11)
    c = x.rolling(10).apply(lambda v: float(v @ w) / w.sum(), raw=True)
    return carry(p, ranked((c > c.shift(1)) * 1.0, c - c.shift(1)))


@rule("dow_theory", "trend", 1, ["DIA", "IYT"], "Hamilton 1922; Brown, Goetzmann & Kumar 1998",
      "industrials and transports have both made their latest 63-day extreme at the top")
def _(p, t):
    c = p.c[t]
    w = between(c >= c.shift(1).rolling(63).max(), c <= c.shift(1).rolling(63).min())
    return only(p, "DIA", (w > 0).all(axis=1))


# --- rotation and allocation ----------------------------------------------------------------------------------------------
@rule("global_equities_momentum", "rotation", 1, ["SPY", "EFA", "AGG", "SHY"], "Antonacci 2014",
      "US or foreign stocks, whichever did better in a year; bonds when bills beat US stocks")
def _(p, t):
    r = ret(p.m[t], 12)
    return carry(p, either(r["SPY"] > r["SHY"], pick(r[["SPY", "EFA"]], 1), all_in(p, "AGG", r.index)))


@rule("accelerating_dual_momentum", "rotation", 1, ["SPY", "SCZ", "TLT"], "Ludlow & Hanly 2018",
      "US large or foreign small stocks by 1, 3 and 6 month return; long bonds when both fell")
def _(p, t):
    m = p.m[t]
    s = (ret(m, 1) + ret(m, 3) + ret(m, 6))[["SPY", "SCZ"]]
    return carry(p, either(s.max(axis=1) > 0, pick(s, 1), all_in(p, "TLT", s.index)))


@rule("vigilant_allocation", "rotation", 1, ["SPY", "EFA", "EEM", "AGG", "LQD", "IEF", "SHY"], "Keller & Keuning 2017",
      "the strongest of four assets while all four rise, else the strongest bond fund")
def _(p, t):
    z = blend(p.m[t])
    off = z[["SPY", "EFA", "EEM", "AGG"]]
    return carry(p, either((off > 0).all(axis=1), pick(off, 1), pick(z[["LQD", "IEF", "SHY"]], 1)))


G12 = ["SPY", "IWM", "QQQ", "VGK", "EWJ", "EEM", "VNQ", "GSG", "GLD", "TLT", "HYG", "LQD"]


@rule("defensive_allocation", "rotation", 6, [*G12, "AGG", "SHY", "IEF"], "Keller & Keuning 2018",
      "the top 6 of 12 assets; fewer when emerging stocks or bonds fall")
def _(p, t):
    z = blend(p.m[t])
    bad = (~(z[["EEM", "AGG"]] > 0)).sum(axis=1)
    risky = pick(z[G12], 6).where(bad == 0, pick(z[G12], 3).where(bad == 1, 0.0))
    safe = pick(z[["SHY", "IEF", "LQD"]], 1).where(bad > 0, 0.0)
    return carry(p, risky.add(safe, fill_value=0.0))


@rule("bold_allocation", "rotation", 1, ["SPY", "EFA", "EEM", "AGG", "QQQ", "TIP", "DBC", "SHY", "IEF", "TLT", "LQD"], "Keller 2022",
      "the strongest of QQQ, EFA, EEM and AGG while four canaries rise, else the strongest defensive fund", warm=290)
def _(p, t):
    m = p.m[t]
    z, x = blend(m), m / sma(m, 13)
    return carry(p, either((z[["SPY", "EFA", "EEM", "AGG"]] > 0).all(axis=1), pick(x[["QQQ", "EFA", "EEM", "AGG"]], 1),
                           pick(x[["TIP", "DBC", "SHY", "IEF", "TLT", "LQD", "AGG"]], 1)))


H8 = ["SPY", "IWM", "EFA", "EEM", "VNQ", "DBC", "IEF", "TLT"]


@rule("hybrid_allocation", "rotation", 4, [*H8, "TIP", "SHY"], "Keller & Keuning 2023",
      "the top 4 of 8 assets that rise while inflation-linked bonds rise, else short bonds")
def _(p, t):
    z = blend(p.m[t], unweighted=True)
    top = pick(z[H8], 4).where(z[H8] > 0, 0.0)
    return carry(p, either(z["TIP"] > 0, top, pick(z[["SHY", "IEF"]], 1)))


@rule("protective_allocation", "rotation", 6, [*G12, "IEF"], "Keller & Keuning 2016",
      "the top 6 of 12 assets above their yearly average, fewer the more of them are below it", warm=290)
def _(p, t):
    m = p.m[t]
    x = m[G12] / sma(m[G12], 13) - 1
    n = ((x > 0).sum(axis=1) - 6).clip(lower=0)                      # of six places, the share left for the risky funds
    r = x.where(x > 0).rank(axis=1, ascending=False, method="first")
    w = (10 - r).where(r.le(n, axis=0), 0.0).fillna(0.0)
    w["IEF"] = (n < 6) * 1.0
    return carry(p, w)


@rule("adaptive_allocation", "rotation", 5, ["SPY", "VGK", "EWJ", "EEM", "VNQ", "RWX", "IEF", "TLT", "DBC", "GLD"],
      "Butler, Philbrick & Gordillo 2012", "the top 5 of 10 assets by 6-month return")
def _(p, t):
    return carry(p, pick(ret(p.m[t], 6), 5))


@rule("permanent_portfolio", "rotation", 4, ["SPY", "TLT", "GLD", "SHY"], "Browne 1981", "stocks, long bonds, gold and bills, a quarter each")
def _(p, t):
    return pd.DataFrame(1.0, index=p.c.index, columns=t)


@rule("country_momentum", "rotation", 4, COUNTRIES, "Asness, Liew & Stevens 1997", "the 4 of 20 countries that rose most in a year")
def _(p, t):
    return carry(p, pick(ret(p.m[t], 12), 4))


@rule("country_reversal", "rotation", 4, COUNTRIES, "Richards 1997", "the 4 of 20 countries that fell most in three years", warm=760)
def _(p, t):
    return carry(p, pick(-ret(p.m[t], 36), 4))


@rule("style_momentum", "rotation", 1, ["IWD", "IWF", "IWN", "IWO"], "Chen & De Bondt 2004", "large or small, value or growth: the year's best")
def _(p, t):
    return carry(p, pick(ret(p.m[t], 12), 1))


@rule("size_momentum", "rotation", 1, ["SPY", "IWM"], "Reinganum 1999", "large or small stocks, whichever did better in a year")
def _(p, t):
    return carry(p, pick(ret(p.m[t], 12), 1))


@rule("sector_reversal", "rotation", 3, SECTORS, "Jegadeesh 1990 on sectors", "the 3 sectors that fell most last month")
def _(p, t):
    return carry(p, pick(-ret(p.m[t], 1), 3))


@rule("sector_low_volatility", "rotation", 3, SECTORS, "Blitz & van Vliet 2007 on sectors", "the 3 calmest sectors of the last year")
def _(p, t):
    return monthly(p, pick(-p.c[t].pct_change(fill_method=None).rolling(252).std(), 3))


@rule("sector_52_week_high", "rotation", 3, SECTORS, "George & Hwang 2004 on sectors", "the 3 sectors nearest their 52-week high")
def _(p, t):
    return monthly(p, pick(p.c[t] / p.c[t].rolling(252).max(), 3))


@lru_cache(maxsize=4)
def _regressions(p):
    """Month-end (intercept, R-squared) of each sector on SPY over a year, as book151.regress measures them."""
    import book151 as bk
    cols = ["SPY", *SECTORS]
    c = p.c[cols].to_numpy()
    b = bk.Bars(p.dates, cols, c, c, c, c, c, None, None, p.known("DGS3MO").to_numpy(), {})
    a, r = {}, {}
    for i in np.flatnonzero(p.month_end):
        if i >= bk.YEAR:
            a[p.dates[i]], r[p.dates[i]] = bk.regress(b, i)
    return tuple(pd.DataFrame.from_dict(x, orient="index", columns=SECTORS) for x in (a, r))


@rule("sector_alpha", "rotation", 3, ["SPY", *SECTORS], "Kakushadze & Serur 2018, 4.2", "the 3 sectors with the best return beyond their beta")
def _(p, t):
    return carry(p, pick(_regressions(p)[0], 3))


@rule("sector_low_r2", "rotation", 1, ["SPY", *SECTORS], "Kakushadze & Serur 2018, 4.3",
      "of the 3 sectors that follow SPY least, the one with the best return beyond its beta")
def _(p, t):
    a, r2 = _regressions(p)
    return carry(p, pick(a.where(pick(-r2, 3) > 0), 1))


@rule("cyclical_defensive_seasons", "rotation", 4, ["XLY", "XLI", "XLB", "XLK", "XLP", "XLV", "XLU"], "Jacobsen & Visaltanachoti 2009",
      "cyclical sectors from November to April, defensive ones from May to October")
def _(p, t):
    w = pd.DataFrame(0.0, index=p.c.index, columns=t)
    winter = np.isin(p.month, [11, 12, 1, 2, 3, 4])
    w.loc[winter, t[:4]], w.loc[~winter, t[4:]] = 1.0, 1.0
    return w


@rule("utilities_beta_rotation", "rotation", 1, ["XLU", "SPY"], "Bilello & Gayed 2014", "utilities after 4 weeks in which they beat SPY, else SPY")
def _(p, t):
    r = ret(p.c[t], 20)
    return carry(p, either(r["XLU"] > r["SPY"], all_in(p, "XLU"), all_in(p, "SPY"))[p.week_end])


# --- buying weakness ------------------------------------------------------------------------------------------------------
@rule("connors_rsi2", "reversion", 4, EQUITY, "Connors & Alvarez 2009", "2-day RSI under 10 above the 200-day average, until over the 5-day one")
def _(p, t):
    c, r = p.c[t], rsi(p.c[t], 2)
    return ranked(between((c > sma(c, 200)) & (r < 10), c > sma(c, 5)), -r)


@rule("cumulative_rsi", "reversion", 4, EQUITY, "Connors & Alvarez 2009", "two days of 2-day RSI adding to under 35, until RSI is over 65")
def _(p, t):
    c, r = p.c[t], rsi(p.c[t], 2)
    s = r + r.shift(1)
    return ranked(between((c > sma(c, 200)) & (s < 35), r > 65), -s)


@rule("double_seven", "reversion", 4, EQUITY, "Connors & Alvarez 2009", "a 7-day low above the 200-day average, until a 7-day high")
def _(p, t):
    c = p.c[t]
    return ranked(between((c > sma(c, 200)) & (c <= c.rolling(7).min()), c >= c.rolling(7).max()), -ret(c, 7))


@rule("three_day_high_low", "reversion", 4, EQUITY, "Connors & Alvarez 2009 (ETFs)", "three lower highs and lows under the 5-day average, until over it")
def _(p, t):
    c, h, l = p.c[t], p.h[t], p.l[t]
    down = ((h < h.shift(1)) & (l < l.shift(1))).astype(float).rolling(3).sum() == 3
    return ranked(between((c > sma(c, 200)) & (c < sma(c, 5)) & down, c > sma(c, 5)), -ret(c, 3))


@rule("rsi4_25_75", "reversion", 4, EQUITY, "Connors & Alvarez 2009 (ETFs)", "4-day RSI under 25 above the 200-day average, until over 55")
def _(p, t):
    c, r = p.c[t], rsi(p.c[t], 4)
    return ranked(between((c > sma(c, 200)) & (r < 25), r > 55), -r)


@rule("r3", "reversion", 4, EQUITY, "Connors & Alvarez 2009 (ETFs)", "2-day RSI falls three days from under 60 to under 10, until over 70")
def _(p, t):
    c, r = p.c[t], rsi(p.c[t], 2)
    fall = (r < r.shift(1)) & (r.shift(1) < r.shift(2)) & (r.shift(2) < r.shift(3)) & (r.shift(2) < 60)
    return ranked(between((c > sma(c, 200)) & fall & (r < 10), r > 70), -r)


@rule("percent_b", "reversion", 4, EQUITY, "Connors & Alvarez 2009 (ETFs)", "three closes in the lowest fifth of a 5-day band, until the highest fifth")
def _(p, t):
    c = p.c[t]
    b = (c - (sma(c, 5) - c.rolling(5).std())) / (2 * c.rolling(5).std())
    low = (b < 0.2).astype(float).rolling(3).sum() == 3
    return ranked(between((c > sma(c, 200)) & low, b > 0.8), -b)


@rule("multiple_down_days", "reversion", 4, EQUITY, "Connors & Alvarez 2009 (ETFs)", "down 4 of 5 days above the 200-day average, until over the 5-day one")
def _(p, t):
    c = p.c[t]
    down = (c.diff() < 0).astype(float).rolling(5).sum() >= 4
    return ranked(between((c > sma(c, 200)) & (c < sma(c, 5)) & down, c > sma(c, 5)), -ret(c, 5))


@rule("internal_bar_strength", "reversion", 4, EQUITY, "Pagonidis 2013", "a close in the lowest fifth of the day's range, until the highest fifth")
def _(p, t):
    s = (p.c[t] - p.l[t]) / (p.h[t] - p.l[t]).replace(0, np.nan)
    return ranked(between(s < 0.2, s > 0.8), -s)


@rule("bollinger_reversion", "reversion", 4, EQUITY, "Bollinger 2001, method III", "a close under the lower band, until the 20-day average")
def _(p, t):
    c = p.c[t]
    z = (c - sma(c, 20)) / c.rolling(20).std()
    return ranked(between(z < -2, z > 0), -z)


@rule("stochastic_14_3", "reversion", 4, EQUITY, "Lane 1984", "%K crosses over %D under 20, until over 80")
def _(p, t):
    lo, hi = p.l[t].rolling(14).min(), p.h[t].rolling(14).max()
    k = 100 * sma((p.c[t] - lo) / (hi - lo), 3)
    d = sma(k, 3)
    return ranked(between((k > d) & (k.shift(1) <= d.shift(1)) & (k < 20), k > 80), -k)


@rule("williams_r", "reversion", 4, EQUITY, "Williams 1973", "%R under -90, until over -30")
def _(p, t):
    hi, lo = p.h[t].rolling(10).max(), p.l[t].rolling(10).min()
    r = -100 * (hi - p.c[t]) / (hi - lo)
    return ranked(between(r < -90, r > -30), -r)


@rule("cci_20", "reversion", 4, EQUITY, "Lambert 1980", "CCI under -100, until over 100")
def _(p, t):
    x = (p.h[t] + p.l[t] + p.c[t]) / 3
    m = sma(x, 20)
    dev = x.rolling(20).apply(lambda v: np.abs(v - v.mean()).mean(), raw=True)
    z = (x - m) / (0.015 * dev)
    return ranked(between(z < -100, z > 100), -z)


@rule("price_channel_20", "reversion", 4, ["SPY", "QQQ", "IWM", "DIA", *SECTORS], "Kakushadze & Serur 2018, 3.15",
      "a 20-close low, until a 20-close high")
def _(p, t):
    c = p.c[t]
    lo, hi = c.shift(1).rolling(20).min(), c.shift(1).rolling(20).max()
    return ranked(between(c <= lo, (c >= hi) & ~(c <= lo)), (hi - c) / (hi - lo))


@rule("vix_stretch", "reversion", 1, ["SPY"], "Connors & Alvarez 2009", "VIX 5% over its 10-day average for 3 days in a rising market, until RSI(2) > 65")
def _(p, t):
    v = p.known("VIXCLS")
    high = (v > 1.05 * sma(v, 10)).astype(float).rolling(3).sum() == 3
    on = (high & above200(p, "SPY")).to_frame("SPY")
    return between(on, (rsi(p.c["SPY"], 2) > 65).to_frame("SPY"))


@rule("turnaround_tuesday", "reversion", 4, ["SPY", "QQQ", "IWM", "DIA"], "Cross 1973; Kelly 1930", "after a Monday that fell, until the first close above the day before")
def _(p, t):
    c = p.c[t]
    mon = np.array([d.weekday() == 0 for d in p.days])
    return ranked(between((c < c.shift(1)).mul(mon, axis=0).astype(bool), c > c.shift(1)), -ret(c, 1))


# --- the calendar ---------------------------------------------------------------------------------------------------------
@rule("turn_of_month", "calendar", 1, ["SPY"], "Lakonishok & Smidt 1988", "the last session of a month and the first three")
def _(p, t):
    return only(p, "SPY", (p.left == 0) | (p.first <= 3))


@rule("halloween", "calendar", 1, ["SPY"], "Bouman & Jacobsen 2002", "November to April")
def _(p, t):
    return only(p, "SPY", np.isin(p.month, [11, 12, 1, 2, 3, 4]))


@rule("best_six_months_macd", "calendar", 1, ["SPY"], "Harding 1999; Hirsch", "October to May, both ends timed by the MACD", warm=300)
def _(p, t):
    x = ema(p.c["SPY"], 12) - ema(p.c["SPY"], 26)
    up = (x > x.ewm(span=9, adjust=False).mean()).to_numpy()
    winter, w, on = np.isin(p.month, [10, 11, 12, 1, 2, 3]), np.zeros(len(up)), False
    for i in range(len(up)):
        on = (on or up[i]) if winter[i] else (on and up[i])
        w[i] = on
    return only(p, "SPY", w > 0)


@rule("skip_september", "calendar", 1, ["SPY"], "Hirsch", "every month but September")
def _(p, t):
    return only(p, "SPY", p.month != 9)


@rule("santa_claus", "calendar", 1, ["SPY"], "Hirsch 1972", "the last five sessions of a year and the first two")
def _(p, t):
    return only(p, "SPY", ((p.month == 12) & (p.left <= 4)) | ((p.month == 1) & (p.first <= 2)))


@rule("january_small_stocks", "calendar", 1, ["IWM"], "Keim 1983", "small stocks in January")
def _(p, t):
    return only(p, "IWM", p.month == 1)


@rule("before_holidays", "calendar", 1, ["SPY"], "Ariel 1990", "the session before a market holiday")
def _(p, t):
    return only(p, "SPY", p.before_holiday)


@rule("option_expiry_week", "calendar", 1, ["SPY"], "Stivers & Sun 2013", "the week of the third Friday")
def _(p, t):
    def week(d):
        first = d.replace(day=1)
        f = first + dt.timedelta(days=(4 - first.weekday()) % 7 + 14)
        return f - dt.timedelta(days=4) <= d <= f
    return only(p, "SPY", [week(d) for d in p.next])


@rule("payday", "calendar", 1, ["SPY"], "Ma & Pratt 2018", "the first session from the 16th of a month")
def _(p, t):
    return only(p, "SPY", [n.day >= 16 and (d.day < 16 or d.month != n.month) for d, n in zip(p.days, p.next)])


@rule("presidential_cycle", "calendar", 1, ["SPY"], "Hirsch 1967; Wong & McAleer 2009", "the last two years of a president's term")
def _(p, t):
    return only(p, "SPY", [n.year % 4 in (3, 0) for n in p.next])


@rule("skip_mondays", "calendar", 1, ["SPY"], "French 1980", "every day but Monday")
def _(p, t):
    return only(p, "SPY", [n.weekday() != 0 for n in p.next])


@rule("new_moon", "calendar", 1, ["SPY"], "Dichev & Janes 2003; Yuan, Zheng & Zhu 2006", "the fifteen days around a new moon")
def _(p, t):
    ref, month = dt.datetime(2000, 1, 6, 18, 14), 29.530588853
    age = [((dt.datetime(n.year, n.month, n.day, 14) - ref).total_seconds() / 86400) % month for n in p.next]
    return only(p, "SPY", [a <= 7.5 or a >= month - 7.5 for a in age])


# --- volatility, credit and the economy -----------------------------------------------------------------------------------
@rule("vix_term_structure", "macro", 1, ["SPY"], "Fassas & Hourvouliades 2019", "one-month VIX under three-month VIX")
def _(p, t):
    return only(p, "SPY", p.known("VIXCLS") < p.known("VXVCLS"))


@rule("volatility_managed", "macro", 1, ["SPY"], "Moreira & Muir 2017", "months after a calmer month than the three-year median", warm=760)
def _(p, t):
    v = p.c["SPY"].pct_change(fill_method=None).rolling(21).std()
    return monthly(p, only(p, "SPY", v < v.rolling(720).median()))


@rule("credit_spread", "macro", 1, ["SPY"], "Gilchrist & Zakrajsek 2012", "Baa bonds' extra yield under its yearly average")
def _(p, t):
    b = p.known("BAA10Y")
    return only(p, "SPY", b < b.rolling(252, min_periods=200).mean())


@rule("yield_curve", "macro", 1, ["SPY", "IEF"], "Estrella & Mishkin 1998", "SPY while ten-year yields top three-month ones, else ten-year bonds")
def _(p, t):
    x = p.known("T10Y3M")
    return either(x > 0, all_in(p, "SPY"), all_in(p, "IEF")).where(x.notna(), 0.0)


@rule("jobless_claims", "macro", 1, ["SPY"], "Boyd, Hu & Jagannathan 2005", "new claims' 4-week average under their yearly one")
def _(p, t):
    return only(p, "SPY", p.known("ICSA", lambda s: (s.rolling(4).mean() < s.rolling(52).mean()).astype(float)) == 1)


@rule("growth_and_trend", "macro", 1, ["SPY"], "Philosophical Economics 2016", "out only when claims rise and SPY is under its 200-day average")
def _(p, t):
    grow = p.known("ICSA", lambda s: (s.rolling(4).mean() < s.rolling(52).mean()).astype(float)) == 1
    return only(p, "SPY", grow | above200(p, "SPY"))


@rule("lumber_gold", "macro", 1, ["WOOD", "GLD", "IWM", "IEF"], "Gayed 2015 (a timber fund for lumber)",
      "small stocks after 13 weeks in which timber beat gold, else bonds")
def _(p, t):
    r = ret(p.c[t], 65)
    return carry(p, either(r["WOOD"] > r["GLD"], all_in(p, "IWM"), all_in(p, "IEF"))[p.week_end])


@rule("discretionary_staples", "macro", 1, ["XLY", "XLP", "SPY"], "Stovall; Pring", "SPY while consumers' wants beat needs, else staples")
def _(p, t):
    x = p.c["XLY"] / p.c["XLP"]
    return monthly(p, either(x > sma(x, 210), all_in(p, "SPY"), all_in(p, "XLP")))


# --- Stage AQ11: the kinds the catalogue still listed as not built -------------------------------------------------------
@rule("buy_the_crash", "reversion", 1, ["SPY"], "the usual 20% line of a bear market; our reading", "SPY bought 20% under its high, kept until a new high")
def _(p, t):
    c = p.c[t]
    fall = c / c.cummax() - 1
    return between(fall <= -0.20, fall >= 0)


@rule("gold_autumn", "calendar", 1, ["GLD"], "Baur, The autumn effect of gold, 2013", "gold in September and November")
def _(p, t):
    return only(p, "GLD", np.isin(p.month, (9, 11)))


@rule("natural_gas_season", "calendar", 1, ["UNG"], "commodity almanacs; our reading", "natural gas in March, April, September and October")
def _(p, t):
    return only(p, "UNG", np.isin(p.month, (3, 4, 9, 10)))


@rule("crude_oil_season", "calendar", 1, ["USO"], "commodity almanacs; our reading", "oil from February to May, before the driving season")
def _(p, t):
    return only(p, "USO", np.isin(p.month, (2, 3, 4, 5)))


@rule("grain_season", "calendar", 2, ["CORN", "SOYB"], "commodity almanacs; our reading", "corn and soybeans from the harvest low (December) to planting (May)")
def _(p, t):
    on = np.isin(p.month, (12, 1, 2, 3, 4, 5))
    return pd.concat([only(p, "CORN", on), only(p, "SOYB", on)], axis=1)


@rule("copper_gold", "macro", 1, ["CPER", "GLD", "SPY", "IEF"], "Gundlach; our reading", "SPY while copper gains on gold (100-day average), else bonds")
def _(p, t):
    x = p.c["CPER"] / p.c["GLD"]
    return monthly(p, either(x > sma(x, 100), all_in(p, "SPY"), all_in(p, "IEF")).where(sma(x, 100).notna(), 0.0))


@rule("oil_last_month", "macro", 1, ["USO", "SPY", "SHY"], "Driesprong, Jacobsen & Maat 2008", "SPY in the month after oil fell, else short bonds")
def _(p, t):
    r = ret(p.m["USO"], 1)
    return carry(p, either(r < 0, all_in(p, "SPY", r.index), all_in(p, "SHY", r.index)).where(r.notna(), 0.0))


@rule("weak_dollar", "macro", 1, ["UUP", "EEM", "SPY"], "Avdjiev et al. 2019; our reading", "emerging markets while the dollar is under its 200-day average, else SPY")
def _(p, t):
    weak = p.c["UUP"] < sma(p.c["UUP"], 200)
    return monthly(p, either(weak, all_in(p, "EEM"), all_in(p, "SPY")))


@rule("fed_balance_sheet", "macro", 1, ["SPY"], "central-bank liquidity; our reading", "SPY while the Fed's balance sheet is larger than 13 weeks ago")
def _(p, t):
    return only(p, "SPY", p.known("WALCL", lambda s: (s > s.shift(13)).astype(float).where(s.shift(13).notna())) == 1)


def _advances(p):
    up, dn = p.known("rising"), p.known("falling")
    return up / (up + dn)


@rule("breadth_thrust", "breadth", 1, ["SPY"], "Zweig, Winning on Wall Street, 1986",
      "10-day average share of rising stocks goes from under 40% to over 61.5% within ten sessions; held six months")
def _(p, t):
    x = ema(_advances(p), 10)
    go = (x > 0.615) & (x.shift(1) <= 0.615) & (x.rolling(10).min() < 0.40)
    return only(p, "SPY", go.astype(float).rolling(126, min_periods=1).max() > 0)


@rule("mcclellan_oscillator", "breadth", 1, ["SPY"], "McClellan 1969", "bought when the oscillator turns up through -70, sold when it turns down through +70")
def _(p, t):
    a = 2000 * (_advances(p) - 0.5)
    x = pd.DataFrame({"SPY": ema(a, 19) - ema(a, 39)})
    return between((x > -70) & (x.shift(1) <= -70), (x < 70) & (x.shift(1) >= 70))


@rule("new_highs_lows", "breadth", 1, ["SPY"], "the high-low index", "10-day average of new highs over new lows above one half")
def _(p, t):
    hi, lo = p.known("highs"), p.known("lows")
    x = (hi / (hi + lo).replace(0, np.nan)).rolling(10, min_periods=5).mean()
    return only(p, "SPY", x > 0.5)


@rule("breadth_majority", "breadth", 1, ["SPY"], "Pring; percent above the 200-day average", "SPY while over half of all stocks stand above their 200-day average")
def _(p, t):
    return only(p, "SPY", p.known("above200") > 0.5)


@rule("breadth_washout", "breadth", 1, ["SPY"], "Pring; percent above the 200-day average",
      "bought when fewer than 20% of stocks stand above their 200-day average and the count turns up, sold above 70%")
def _(p, t):
    x = pd.DataFrame({"SPY": p.known("above200")})
    return between((x.rolling(10).min() < 0.20) & (x > x.shift(5)), x > 0.70)


# --- several rules, several units, several assets -------------------------------------------------------------------------
# Every holding gets the same money, so a larger weight is several funds that follow the same thing.
@rule("managed_futures_trend", "trend", 2, ["WTMF", "FMF"], "Hurst, Ooi & Pedersen 2017", "managed-futures funds above their 200-day average")
def _(p, t):
    return (p.c[t] > sma(p.c[t], 200)) * 1.0


@rule("turtle_pyramid", "trend", 4, ["SPY", "IVV", "VTI", "IWB"], "Faith, Way of the Turtle, 2007",
      "a 55-day high buys one unit of four, every half ATR up one more; all sold at the 20-day low or 2 ATR under the last unit")
def _(p, t):
    c, a = p.c["SPY"], p.atr()["SPY"]
    hi, lo = p.h["SPY"].shift(1).rolling(55).max(), p.l["SPY"].shift(1).rolling(20).min()
    units, last, w = 0, 0.0, np.zeros((len(c), len(t)))
    for i, (x, r, top, low) in enumerate(zip(c, a, hi, lo)):
        if units and (x < low or x < last - 2 * r):
            units = 0
        elif (not units and x > top) or (0 < units < len(t) and x >= last + r / 2):
            units, last = units + 1, x
        w[i, :units] = range(len(t), len(t) - units, -1)
    return pd.DataFrame(w, index=c.index, columns=t)


R3 = {"stocks": ["SPY", "VTI", "IVV"], "bonds": ["IEF", "AGG", "IEI", "BND"], "gold": ["GLD", "IAU"]}


@rule("risk_parity", "rotation", 6, [t for x in R3.values() for t in x], "Qian 2005; Maillard, Roncalli & Teiletche 2010",
      "six parts shared among stocks, bonds and gold so that each carries the same risk, set monthly from 60 days")
def _(p, t):
    v = p.c[[x[0] for x in R3.values()]].pct_change(fill_method=None).rolling(60).std()[p.month_end]
    part = 6 * (1 / v).div((1 / v).sum(axis=1, min_count=3), axis=0)
    n = np.floor(part)
    n = n.add((part - n).rank(axis=1, ascending=False, method="first").le(6 - n.sum(axis=1), axis=0) * 1.0)
    w = pd.DataFrame({f: (n[x[0]] > i) * 1.0 for x in R3.values() for i, f in enumerate(x)})
    return carry(p, w)


@rule("minimum_variance", "rotation", 4, ["SPY", "QQQ", "IWM", "EFA", "EEM", "VNQ", "IEF", "TLT", "LQD", "GLD", "DBC"], "Markowitz 1952; Clarke, de Silva & Thorley 2006",
      "the four of eleven funds whose equal mix moved least in the last half year, chosen monthly")
def _(p, t):
    from itertools import combinations
    r = p.c[t].pct_change(fill_method=None)
    sets = np.array([[j in s for j in range(len(t))] for s in combinations(range(len(t)), 4)], dtype=float)
    w = pd.DataFrame(0.0, index=p.m.index, columns=t)
    for i in np.flatnonzero(p.month_end):
        x = r.iloc[max(i - 125, 0):i + 1]
        if len(x) == 126 and x.notna().all(axis=None):
            v = np.cov(x.to_numpy().T)
            w.loc[p.dates[i]] = sets[np.einsum("sj,jk,sk->s", sets, v, sets).argmin()]
    return carry(p, w)


@rule("shannons_demon", "rotation", 2, ["SPY", "GLD"], "Shannon; Poundstone, Fortune's Formula, 2005",
      "half stocks, half gold, made even again each month (both sold on the tenth session and bought back the next)")
def _(p, t):
    return pd.DataFrame({x: (p.first != 10) * 1.0 for x in t}, index=p.c.index)


VOTERS = ["price_above_200_day", "golden_cross", "time_series_momentum", "turtle_55_20", "donchian_20_10", "macd_12_26_9", "adx_directional",
          "parabolic_sar", "ichimoku_cloud", "supertrend_10_3", "aroon_25", "bollinger_breakout", "keltner_breakout",
          "kaufman_adaptive_average", "heikin_ashi"]                        # written out: a rule added later does not change the vote
ROTATORS = ["global_equities_momentum", "accelerating_dual_momentum", "vigilant_allocation", "defensive_allocation", "bold_allocation",
            "hybrid_allocation", "protective_allocation", "adaptive_allocation"]
ROTATED = sorted({t for r in ROTATORS for t in RULES[r]["tickers"]})


@rule("vote_of_trend_rules", "trend", 4, BROAD, "Wolpert 1992 (stacking); our choice of rules", "funds more than half of 15 trend rules want, the most wanted first")
def _(p, t):
    one = [pd.DataFrame({x: above200(p, x) for x in t})] + [RULES[v]["fn"](p, t) > 0 for v in VOTERS[1:]]
    votes = sum(x.reindex(columns=t, fill_value=False).fillna(False).astype(float) for x in one)
    return votes.where(votes > len(VOTERS) / 2, 0.0)


def _shares(p, name):
    """What a rule holds, as shares of its money."""
    w, k = RULES[name]["fn"](p, RULES[name]["tickers"]), RULES[name]["k"]
    r = w.where(w > 0).rank(axis=1, ascending=False, method="first")
    return (r <= k).reindex(columns=ROTATED, fill_value=False) / k


@rule("most_held_fund", "rotation", 3, ROTATED, "Wolpert 1992 (stacking); our choice of rules", "the three funds eight allocation rules together hold most of", warm=290)
def _(p, t):
    return pick(sum(_shares(p, r) for r in ROTATORS).replace(0, np.nan), 3)


@rule("learning_among_rules", "rotation", 3, ROTATED, "Freund & Schapire 1997 (Hedge)",
      "the same eight rules, each weighing exp(4 x its last year's return); the three funds with the most weight, monthly", warm=560)
def _(p, t):
    r, total = p.c[ROTATED].pct_change(fill_method=None).fillna(0.0), 0.0
    for name in ROTATORS:
        s = _shares(p, name)
        total = total + s.mul(np.exp(4 * (s.shift(2) * r).sum(axis=1).rolling(252).sum()), axis=0)
    return monthly(p, pick(total.where(total > 0), 3))


# --- what hedgers and speculators hold (cot.py) ---------------------------------------------------------------------------
def _cot(p, tickers, who, fn):
    at = {fund: m for m, fund in cot.MARKETS.values()}
    return pd.DataFrame({t: p.known(f"COT_{at[t]}_{who}", fn) for t in tickers})


@rule("hedgers_at_an_extreme", "macro", 3, ["SPY", "QQQ", "GLD", "SLV", "USO", "UNG", "TLT", "IEF", "FXE", "FXY", "UUP"], "Briese 2008; Williams 2005",
      "futures hedgers' net position in the top tenth of its three-year range, held until it is back at the middle")
def _(p, t):
    x = _cot(p, t, "COMM", lambda s: (s - s.rolling(156).min()) / (s.rolling(156).max() - s.rolling(156).min()))
    return ranked(between(x >= 0.9, x < 0.5), x)


@rule("hedging_pressure", "macro", 3, ["GLD", "SLV", "USO", "UNG", "CORN", "CPER"], "De Roon, Nijman & Veld 2000; Basu & Miffre 2013",
      "the commodities speculators were most net long in over a year: hedgers pay them to carry the risk; monthly")
def _(p, t):
    x = _cot(p, t, "SPEC", lambda s: s.rolling(52).mean())
    return monthly(p, pick(x.where(x > 0), 3))


# --- pairs, the cheap side only (the account cannot sell short) ------------------------------------------------------------
PAIRS = kalman_pair.PAIRS                                    # declared there before any result
SIX = [t for ab in PAIRS for t in ab]


def _cheap_side(p, pairs, state):
    """state(a, b) -> +1 (b is cheap), -1 (a is cheap) or 0 per session. Holds the cheap fund of each pair."""
    w = pd.DataFrame(0.0, index=p.c.index, columns=[t for ab in pairs for t in ab])
    for a, b in pairs:
        both = p.c[[a, b]].dropna()
        s = pd.Series(state(both[a], both[b]), index=both.index).reindex(p.c.index).fillna(0)
        w[a], w[b] = (s < 0).astype(float), (s > 0).astype(float)
    return w


def _kalman(a, b):
    q = kalman_pair.DEFAULT_PARAMS
    return kalman_pair.positions(kalman_pair.kalman(a, b, q["delta"], q["ve"]), q["entry_z"]).to_numpy()


def _ratio(a, b, n=60, z=2.0):
    x = np.log(a / b)
    x = (x - x.rolling(n).mean()) / x.rolling(n).std()
    return between(pd.DataFrame({"v": x >= z}), pd.DataFrame({"v": x <= 0}))["v"].astype(int).to_numpy() - \
        between(pd.DataFrame({"v": x <= -z}), pd.DataFrame({"v": x >= 0}))["v"].astype(int).to_numpy()


@rule("kalman_pair_cheap_side", "reversion", 1, ["EWA", "EWC"], "Chan 2013, example 3.3",
      "Australia or Canada, whichever is below the price a Kalman filter expects from the other; until it is back")
def _(p, t):
    return _cheap_side(p, [("EWA", "EWC")], _kalman)


@rule("kalman_six_pairs", "reversion", 6, SIX, "Chan 2013, example 3.3", "the same in six pairs of related funds, a sixth of the money each")
def _(p, t):
    return _cheap_side(p, PAIRS, _kalman)


@rule("distance_six_pairs", "reversion", 6, SIX, "Gatev, Goetzmann & Rouwenhorst 2006",
      "the fund of each pair that has fallen two deviations behind the other over 60 sessions; until the gap is back at its average")
def _(p, t):
    return _cheap_side(p, PAIRS, _ratio)


# --- companies new to the market ------------------------------------------------------------------------------------------
FLAT = 0.05


def new_listings(conn, start: str, end: str) -> list:
    """Common stocks whose first bar lies between the two dates, judged on their first ten sessions: first close of $5 or more, a
    median of $1M a day traded, and a range of 5% or more (a blank-cheque company trades flat at $10). Prices begin in 2005, so a
    first bar before 2006 is the start of our data. Only companies still listed are on file: a test on them reads too high."""
    out = []
    for t, name, first in conn.execute("SELECT ticker, name, (SELECT MIN(date) FROM prices p WHERE p.ticker=s.ticker) FROM symbols s "
                                       "WHERE security_type='common_stock' AND data_quality IS NULL").fetchall():
        if not first or not max(start, "2006-01-01") < str(first)[:10] <= end or "acquisition" in str(name).lower():
            continue
        b = conn.execute("SELECT high, low, close, volume FROM prices WHERE ticker=? AND date<=? ORDER BY date LIMIT 10", (t, end)).fetchall()
        if len(b) == 10 and b[0][2] >= 5 and np.median([x[2] * x[3] for x in b]) >= 1e6 and max(x[0] for x in b) / min(x[1] for x in b) - 1 >= FLAT:
            out.append(t)
    return out


def _listed(p, t):
    """Calendar days since each stock's first bar."""
    day = pd.Series([d.toordinal() for d in p.days], index=p.c.index, dtype=float)
    first = p.c[t].notna().idxmax().map(day)
    return pd.DataFrame(day.to_numpy()[:, None] - first.to_numpy()[None, :], index=p.c.index, columns=t).where(p.c[t].notna())


@rule("quiet_period_end", "event", 10, new_listings, "Bradley, Jordan & Ritter 2003",
      "new companies from six days before the end of the quiet period (25 days after the first trade, when the banks' analysts may write) "
      "to ten days after it; the newest first", warm=12, years=1)
def _(p, t):
    age = _listed(p, t)
    return (100 - age).where((age >= 19) & (age <= 35), 0.0)


@rule("new_issue_breakout", "event", 10, new_listings, "O'Neil 2009 (the IPO base)",
      "companies listed less than a year that close above every close since their first day, at least five weeks after it; until they close "
      "below their 20-session average; the newest first", warm=26, years=2)
def _(p, t):
    c, age = p.c[t], _listed(p, t)
    high = c >= c.cummax()
    return ranked(between(high & (age >= 35) & (age <= 365), c < sma(c, 20)), -age)


# --- closed-end funds below the value of what they own (fund_navs.py) -----------------------------------------------------
def _fund_rule(name, source, says, **kw):
    return rule(name, "fund_discount", 10, fund_navs.tickers, source, says, more=fund_navs.discounts, **kw)


@_fund_rule("widest_fund_discounts", "Thompson 1978; Pontiff 1995", "the ten closed-end funds furthest below their assets, at least 10%, monthly",
            warm=60, years=1)
def _(p, t):
    d = p.more[t]
    return monthly(p, pick(-d.where(d <= -0.10), 10))


@_fund_rule("unusual_fund_discount", "Patro, Piccotti & Wu 2017 (premiums return to their average)",
            "closed-end funds whose discount is two standard deviations wider than over the last year, until it is back at that year's average; "
            "the most unusual first", years=3)
def _(p, t):
    d = p.more[t]
    z = (d - d.rolling(252, min_periods=200).mean()) / d.rolling(252, min_periods=200).std()
    return ranked(between((z <= -2) & (d < 0), z >= 0), -z)


@_fund_rule("fund_discount_in_uptrend", "our combination: Pontiff 1995 with Faber 2007",
            "the ten widest discounts of at least 5% among closed-end funds above their 200-session average, monthly", years=2)
def _(p, t):
    d = p.more[t]
    return monthly(p, pick(-d.where((d <= -0.05) & (p.c[t] > sma(p.c[t], 200))), 10))


# --- what funds pay out, against their price (dividend_cols.payout) --------------------------------------------------------
ASSETS = ["SPY", "EFA", "EEM", "VNQ", "IEF", "TLT", "TIP", "LQD", "HYG", "EMB", "PFF"]


def _income_rule(name, k, tickers, source, says, warm=400, **kw):
    return rule(name, "income", k, tickers, source, says, warm=warm, more=dividend_cols.payout, **kw)


def payers() -> list:
    """Every fund whose payments a rule reads."""
    return sorted({t for r in RULES.values() if r["group"] == "income" for t in r["tickers"]})


def _own_past(y):
    """Today's yield against the fund's own average of the last five years (three at least)."""
    return y / y.rolling(1260, min_periods=756).mean()


@_income_rule("country_high_yield", 4, COUNTRIES, "Keppler 1991, The Importance of Dividend Yields in Country Selection",
              "the 4 of 20 countries that paid out most over the last year against their price, chosen each quarter")
def _(p, t):
    return carry(p, pick(p.more[t], 4)[p.month_end & np.isin(p.month, (1, 4, 7, 10))])


@_income_rule("country_high_yield_rising", 4, COUNTRIES, "our combination: Keppler 1991 with Faber 2007",
              "the 4 countries with the highest yields among those above their 200-session average, monthly")
def _(p, t):
    return monthly(p, pick(p.more[t].where(p.c[t] > sma(p.c[t], 200)), 4))


@_income_rule("country_yield_against_its_past", 4, COUNTRIES, "Weiss & Lowe 1988, Dividends Don't Lie, here on countries",
              "the 4 countries whose yield is furthest above their own five-year average, monthly", warm=1160, years=8)
def _(p, t):
    x = _own_past(p.more[t])
    return monthly(p, pick(x.where(x > 1), 4))


@_income_rule("sector_yield_against_its_past", 3, SECTORS, "Weiss & Lowe 1988, Dividends Don't Lie, here on sectors",
              "the 3 sectors whose yield is furthest above their own five-year average, monthly", warm=1160, years=8)
def _(p, t):
    x = _own_past(p.more[t])
    return monthly(p, pick(x.where(x > 1), 3))


@_income_rule("highest_yield_assets", 3, ASSETS, "Koijen, Moskowitz, Pedersen & Vrugt 2018, Carry",
              "the 3 of 11 kinds of asset that pay most, if more than three-month T-bills, monthly")
def _(p, t):
    y = p.more[t]
    return monthly(p, pick(y.where(y.gt(p.known("DGS3MO") / 100, axis=0)), 3))


@_income_rule("highest_yield_assets_rising", 3, ASSETS, "our combination: Koijen, Moskowitz, Pedersen & Vrugt 2018 with Faber 2007",
              "the same among those above their 200-session average")
def _(p, t):
    y = p.more[t]
    return monthly(p, pick(y.where(y.gt(p.known("DGS3MO") / 100, axis=0) & (p.c[t] > sma(p.c[t], 200))), 3))


def _wider(p, a, b):
    """The extra yield of `a` over `b` above its own average of the last five years."""
    x = p.more[a] - p.more[b]
    return x > x.rolling(1260, min_periods=756).mean()


@_income_rule("property_yield_spread", 1, ["VNQ", "IEF"], "the usual yield gap of property funds over Treasuries; our reading",
              "VNQ while its yield over ten-year Treasuries is above its five-year average, else IEF, monthly", warm=1160, years=8)
def _(p, t):
    return monthly(p, either(_wider(p, "VNQ", "IEF"), all_in(p, "VNQ"), all_in(p, "IEF")))


@_income_rule("stocks_or_bonds_by_yield", 1, ["SPY", "IEF"], "the Fed model (Yardeni 1997), here with dividends in place of earnings",
              "SPY while its yield less that of Treasuries is above its five-year average, else IEF, monthly", warm=1160, years=8)
def _(p, t):
    return monthly(p, either(_wider(p, "SPY", "IEF"), all_in(p, "SPY"), all_in(p, "IEF")))


@_income_rule("junk_bond_spread", 1, ["HYG", "IEF"], "the usual reading of the junk-bond spread; our rule",
              "HYG while it pays more over Treasuries than its five-year average and is above its 100-session average, else IEF, monthly", warm=1160, years=8)
def _(p, t):
    return monthly(p, either(_wider(p, "HYG", "IEF") & (p.c["HYG"] > sma(p.c["HYG"], 100)), all_in(p, "HYG"), all_in(p, "IEF")))


# --- companies that join or leave an index, and the Dow once a year (index_members.py) ------------------------------------
def _index_rule(name, k, names, source, says, **kw):
    return rule(name, "index", k, names, source, says, more=index_members.changed, **kw)


def _change(p, t, lists, held, side="out", to=None, floor=5.0):
    """Sessions x names: above 0 in the sessions `held` gives after a change of this `side`, the newest first. A stock under `floor`
    dollars, as traded just before, is left out."""
    q = p.more
    q = q[(q["side"] == side) & q["index_name"].isin(lists) & (q["price"] >= floor)]
    q = q[q["to"].isin(to)] if to else q
    nxt = np.array([d.isoformat() for d in p.next])                   # the session a decision is traded in
    w = np.zeros((len(p.dates), len(t)))
    col = {x: j for j, x in enumerate(t)}
    for r in q.itertuples():
        i = int(np.searchsorted(nxt, r.effective))
        if r.held in col and r.effective > p.dates[0]:
            on = held(r, nxt, i)
            w[on, col[r.held]] = np.maximum(w[on, col[r.held]], pd.Timestamp(r.effective).toordinal())
    return pd.DataFrame(w, index=p.c.index, columns=t).where(p.c[t].notna(), 0.0)


def _after(n):
    """Bought at the open of the day the change takes effect, when the funds have sold, and held n sessions."""
    return lambda r, nxt, i: slice(i, i + n)


def _before(r, nxt, i):
    """Bought at the open after the announcement, sold at the open of the day the change takes effect, when the funds have bought."""
    return (nxt > r.announced) & (nxt < r.effective) if isinstance(r.announced, str) else slice(0, 0)


@_index_rule("sp500_deletions_year", 10, index_members.movers("sp500"), "Research Affiliates 2024 (Nixed); Vijh & Wang 2022",
             "companies that left the S&P 500 for their size, from the day they leave, for a year; the newest first", warm=60, years=2)
def _(p, t):
    return _change(p, t, ["sp500"], _after(252), to=["down", "out"])


@_index_rule("sp500_deletions_quarter", 10, index_members.movers("sp500"), "Chen, Noronha & Singal 2004 (the fall after a deletion is made good)",
             "the same, for 60 sessions", warm=60, years=2)
def _(p, t):
    return _change(p, t, ["sp500"], _after(60), to=["down", "out"])


@_index_rule("nasdaq100_deletions_year", 10, index_members.movers("ndx"), "Research Affiliates 2024 (Nixed), here on the Nasdaq-100",
             "companies that left the Nasdaq-100 without being bought, from the day they leave, for a year; the newest first", warm=60, years=2)
def _(p, t):
    return _change(p, t, ["ndx"], _after(252), to=["out"])


@_index_rule("sent_down_an_index", 10, index_members.movers("sp500", "sp400"), "Vijh & Wang 2022",
             "companies moved from the S&P 500 to the 400 or from the 400 to the 600, from that day, for 60 sessions: funds of the smaller index "
             "now own more of them than those of the larger one did", warm=60, years=2)
def _(p, t):
    return _change(p, t, ["sp500", "sp400"], _after(60), to=["down"])


@_index_rule("sp500_additions_before", 5, index_members.movers("sp500", side="in"), "Beneish & Whaley 1996 (the S&P game)",
             "companies that will join the S&P 500, from the open after the announcement to the open of the day they join", warm=60, years=2)
def _(p, t):
    return _change(p, t, ["sp500"], _before, side="in")


@_index_rule("small_index_additions_before", 10, index_members.movers("sp400", "sp600", side="in"), "Shleifer 1986; Shankar & Miller 2006, on the S&P 400 and 600",
             "the same for the S&P 400 and 600", warm=60, years=2)
def _(p, t):
    return _change(p, t, ["sp400", "sp600"], _before, side="in")


def _dow_rule(name, k, source, says):
    return rule(name, "dow", k, index_members.dow_tickers, source, says, more=index_members.dow_facts, warm=200, years=3)


def _yearly(p, w):
    """Chosen at the last close of a year, held for the next one."""
    return carry(p, w.reindex(columns=p.more["in"].columns).fillna(0.0))


def _dogs(p):
    return pick(p.more["yield"].where(p.more["in"]), 10)


@_dow_rule("dogs_of_the_dow", 10, "O'Higgins 1991, Beating the Dow", "the ten Dow members with the highest dividend yield at the end of the year, for a year")
def _(p, t):
    return _yearly(p, _dogs(p))


@_dow_rule("small_dogs_of_the_dow", 5, "O'Higgins 1991, Beating the Dow", "of those ten the five with the lowest price")
def _(p, t):
    return _yearly(p, pick(-p.more["price"].where(_dogs(p) > 0), 5))


@_dow_rule("foolish_four", 4, "Gardner & Gardner 1996; McQueen & Thorley 1999", "of those five all but the one with the lowest price")
def _(p, t):
    five = pick(-p.more["price"].where(_dogs(p) > 0), 5)
    return _yearly(p, five.where(five < 5, 0.0))


@_dow_rule("dow_losers_of_the_year", 10, "De Bondt & Thaler 1985, here on the Dow", "the ten Dow members that fell most, or rose least, over the year, for the next one")
def _(p, t):
    who = p.more["in"]
    return _yearly(p, pick(-(p.c / p.c.shift(252) - 1).loc[who.index, who.columns].where(who), 10))


# --- one engine for tests, paper and slots --------------------------------------------------------------------------------
def wants(p: Panel, name: str) -> pd.DataFrame:
    """Sessions x funds: above 0 = held, the highest first. Nothing before every fund has `warm` sessions of its own."""
    r = RULES[name]
    changing = callable(r["tickers"])
    t = [x for x in p.c.columns if x != "SPY"] if changing else r["tickers"]
    w = r["fn"](p, t).reindex(index=p.c.index, columns=t, fill_value=0.0).fillna(0.0)
    ready = p.c[t].notna().cumsum() >= r["warm"]
    return w.where(ready if changing else ready.all(axis=1), 0.0)


def simulate(p: Panel, w: pd.DataFrame, k: int, start: str, end: str, bps: float = BPS) -> dict:
    """One window in the form rotation.backtest returns. Decided at a close, traded at the next open."""
    cols, cost = list(w.columns), bps / 10000
    W, O, C, A = w.to_numpy(), p.o[cols].to_numpy(), p.c[cols].to_numpy(), p.atr()[cols].to_numpy()
    rows = [i for i, d in enumerate(p.dates) if start <= d <= end and i > 0]
    cash, held, cool, trades, eq = 1.0, {}, {}, [], {}

    def sell(j, i, px, why):
        nonlocal cash
        q = held.pop(j)
        gross = px / q["px"] - 1
        cash += q["paid"] * (1 + gross) * (1 - cost)
        trades.append({"ticker": cols[j], "entry_date": p.dates[q["i"]], "exit_date": p.dates[i], "why": why, "ret_gross": gross,
                       "ret_net": (1 + gross) * (1 - cost) / (1 + cost) - 1})

    for i in rows:
        for j in [j for j in held if O[i, j] == O[i, j]]:
            q, c = held[j], C[i - 1, j]
            why = "stop" if c <= q["stop"] else "rule" if W[i - 1, j] <= 0 else "time" if i - q["i"] >= MAX_HOLD else None
            if why:
                sell(j, i, O[i, j], why)
                if why == "stop":
                    cool[j] = i
        worth = cash + sum(q["paid"] * O[i, j] / q["px"] if O[i, j] == O[i, j] else q["paid"] for j, q in held.items())
        for j in sorted(np.flatnonzero(W[i - 1] > 0), key=lambda j: -W[i - 1, j]):
            if len(held) >= k:
                break
            if j in held or i - cool.get(j, -99) <= COOLDOWN or not (O[i, j] > 0 and A[i - 1, j] > 0):
                continue
            spend = min(cash, worth / k)
            if spend <= 1e-6:
                break
            cash -= spend
            held[j] = {"px": O[i, j], "paid": spend * (1 - cost), "i": i, "stop": O[i, j] - STOP_ATR * A[i - 1, j]}
        eq[p.dates[i]] = cash + sum(q["paid"] * (C[i, j] / q["px"] if C[i, j] == C[i, j] else 1) for j, q in held.items())
    for j in list(held):
        if C[rows[-1], j] == C[rows[-1], j]:
            sell(j, rows[-1], C[rows[-1], j], "window ended")
    e = pd.Series(eq, dtype=float)
    net, gross = [x["ret_net"] for x in trades], [x["ret_gross"] for x in trades]
    years = max(len(e) / 252, 1e-9)
    spy = p.c["SPY"].reindex(e.index).dropna()
    grow = lambda x: float((x.iloc[-1] / x.iloc[0]) ** (1 / years) - 1) if len(x) > 1 else 0.0        # noqa: E731
    return {"trades": trades, "n_trades": len(trades), "mean_net": float(np.mean(net)) if net else 0.0,
            "mean_gross": float(np.mean(gross)) if gross else 0.0, "win_rate": float(np.mean([x > 0 for x in net])) if net else 0.0,
            "equity": e, "cagr": float(max(e.iloc[-1], 1e-9) ** (1 / years) - 1) if len(e) else 0.0,
            "max_drawdown": float(-(e / e.cummax() - 1).min()) if len(e) else 0.0, "benchmark_cagr": grow(spy)}


def params(name: str) -> dict:
    return {"rule": name, "v": 1}


def genome(q: dict) -> dict:
    return {"rotation": q, "risk": {"stop_atr_multiple": STOP_ATR, "max_hold_days": MAX_HOLD}, "k": RULES[q["rule"]]["k"]}


def current(conn, q: dict, as_of: str | None = None) -> dict:
    """What a rule wants after the close of `as_of`, best first (rotation.current calls this for a rule)."""
    as_of = as_of or conn.execute("SELECT MAX(date) FROM prices WHERE ticker='SPY'").fetchone()[0]
    if as_of is None:
        return {"as_of": None, "holdings": [], "ranked": []}
    p = load_for(conn, q["rule"], str(int(as_of[:4]) - RULES[q["rule"]]["years"]) + "-01-01", as_of)
    if not p.dates or p.dates[-1] != as_of:
        return {"as_of": as_of, "holdings": [], "ranked": []}
    w = wants(p, q["rule"]).iloc[-1]
    w = w[w > 0].sort_values(ascending=False, kind="stable")
    return {"as_of": as_of, "holdings": list(w.index), "ranked": [(t, float(x)) for t, x in w.items()]}


# --- paper ----------------------------------------------------------------------------------------------------------------
def step(conn, cfg, run: dict, today: str, cost_model) -> bool:
    """One session of a rule's paper fund: yesterday's close decides, today's open fills, today's close marks. As in
    paper_trading, entry_date / exit_date are the decision dates and fill_date / exit_fill_date the sessions filled."""
    import json

    import paper_trading as pt
    g, rid = json.loads(run["strategy"]), run["run_id"]
    q, k, size = g["rotation"], int(g["k"]), float(cfg["risk"]["position_size_usd"])
    days = [r[0] for r in conn.execute("SELECT date FROM prices WHERE ticker='SPY' AND date<=? ORDER BY date DESC LIMIT 300", (today,))]
    if len(days) < 2 or days[0] != today or today <= str(run["started_on"])[:10]:      # nothing from before the fund existed
        return False
    decided = days[1]
    bar = lambda t, d, col: (conn.execute(f"SELECT {col} FROM prices WHERE ticker=? AND date=?", (t, d)).fetchone() or [None])[0]  # noqa: E731
    want = current(conn, q, as_of=decided)["holdings"]
    pos, cash = [dict(r) for r in conn.execute("SELECT * FROM paper_positions WHERE run_id=?", (rid,))], run["cash_usd"]
    for x in list(pos):
        o, c = bar(x["ticker"], today, "open"), bar(x["ticker"], decided, "close")
        if not o:
            continue
        e, sh, gross, paid = pt._exit_values(conn, x, o)
        n = days.index(x["fill_date"]) if x["fill_date"] in days else MAX_HOLD
        stop = float(x["stop_price"]) * e / float(x["entry_price"]) if x["stop_price"] else None
        why = "stop" if stop and c and c <= stop else "rule" if x["ticker"] not in want else "time" if n >= MAX_HOLD else None
        if n == 0 or not why:
            continue
        cost = float(cost_model.round_trip(paid, 1e9, sh))
        conn.execute("""INSERT OR REPLACE INTO paper_trades (run_id,ticker,entry_date,exit_date,entry_price,exit_price,shares,
            gross_pnl_usd,costs_usd,net_pnl_usd,pnl_pct,exit_reason,fill_basis,fill_date,exit_fill_date)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""", (rid, x["ticker"], x["entry_date"], decided, e, o, sh, gross, cost, gross - cost,
                                                        (o / e - 1) * 100, why, "next_open", x["fill_date"], today))
        conn.execute("DELETE FROM paper_positions WHERE run_id=? AND ticker=?", (rid, x["ticker"]))
        cash += paid + gross - cost
        pos.remove(x)
    since = days[min(COOLDOWN, len(days) - 1)]
    cool = {r[0] for r in conn.execute("SELECT ticker FROM paper_trades WHERE run_id=? AND exit_reason='stop' AND exit_fill_date>=?",
                                       (rid, since))}
    for t in want:
        o = bar(t, today, "open")
        if len(pos) >= k:
            break
        if t in {x["ticker"] for x in pos} or t in cool or not o or cash < size:
            continue
        b = pd.read_sql_query("SELECT date, high, low, close FROM prices WHERE ticker=? AND date<? ORDER BY date DESC LIMIT 60", conn,
                              params=(t, today)).iloc[::-1]
        a = float(features.atr(b.high, b.low, b.close, 14).iloc[-1])
        if not a > 0:
            continue
        x = {"run_id": rid, "ticker": t, "entry_date": decided, "entry_price": float(o), "shares": size / o,
             "stop_price": float(o) - STOP_ATR * a, "days_held": 0, "fill_basis": "next_open", "fill_date": today}
        conn.execute(f"INSERT OR REPLACE INTO paper_positions ({','.join(x)}) VALUES ({','.join('?' * len(x))})", tuple(x.values()))
        cash -= size
        pos.append(x)
    worth = sum(pt._mark_value(conn, x, bar(x["ticker"], today, "close")) for x in pos)
    conn.execute("INSERT OR REPLACE INTO paper_equity (run_id,date,cash_usd,positions_usd,equity_usd,open_positions) VALUES (?,?,?,?,?,?)",
                 (rid, today, cash, worth, cash + worth, len(pos)))
    conn.execute("UPDATE paper_runs SET cash_usd=?, last_step_on=?, last_review=? WHERE run_id=?", (cash, today, today, rid))
    conn.commit()
    return True


# --- the tests ------------------------------------------------------------------------------------------------------------
def describe(q: dict) -> dict:
    r = RULES[q["rule"]]
    return {"name": "ETF rule: " + q["rule"].replace("_", " "), "family": f"etf_rule_{r['group']}",
            "hypothesis": f"{r['says']} ({r['source']})"}


def run(conn, cfg, names=None) -> list:
    """Every rule without a result: history, 2020-2022, then its one look at 2023 on, and paper if all three made money."""
    import league
    import rotation_funds as rf
    import strategy_objects as so
    end = conn.execute("SELECT MAX(date) FROM prices WHERE ticker='SPY'").fetchone()[0]
    out = []
    for name in names or RULES:
        q = params(name)
        if league.canonical(league.state(conn, so.key_for("etf_rotation", q), 1)) not in (league.DISCOVERED, None):
            continue
        p = load_for(conn, name, "2001-01-01", end)
        if len(p.c.columns) < 2 and callable(RULES[name]["tickers"]):
            log.warning(f"{name}: its data is not here yet")
            continue
        w = wants(p, name)
        r = rf.evaluate(conn, cfg, q, p.c, p.o, end, backtest=lambda a, b: simulate(p, w, RULES[name]["k"], a, b))
        conn.execute("UPDATE paper_runs SET label=? WHERE run_id IN (SELECT run_id FROM factory_paper_link WHERE strategy_key=?)",
                     (describe(q)["name"], r["key"])) if r.get("state") == "PAPER" else None
        conn.commit()
        out.append({"rule": name, **r})
        log.info(f"{name}: {r.get('state')} " + " ".join(f"{x} {r[x]:+.2%}" for x in ("backtest", "validation", "unseen") if r.get(x) is not None))
    return out


def report(conn) -> str:
    import league
    import strategy_objects as so
    rows = [f"{'rule':<30}{'2006-2019':>11}{'2020-2022':>11}{'2023 on':>11}{'trades':>8}  state"]
    for name in RULES:
        key = so.key_for("etf_rotation", params(name))
        m = {r[0]: r for r in conn.execute("SELECT phase, net_usd, trades FROM strategy_metrics WHERE strategy_key=? ORDER BY id", (key,))}
        u = conn.execute("SELECT per_trade, trades FROM holdout_results WHERE strategy_key=?", (key,)).fetchone()
        st = league.canonical(league.state(conn, key, 1))
        per = [f"{m[x][1] / m[x][2] / 20:+.2%}" if x in m and m[x][2] else "-" for x in ("backtest", "validation")]
        n = sum(m[x][2] or 0 for x in ("backtest", "validation") if x in m) + ((u[1] or 0) if u else 0)
        rows.append(f"{name:<30}{per[0]:>11}{per[1]:>11}{(f'{u[0]:+.2%}' if u and u[0] is not None else '-'):>11}{n:>8}  {st or 'not run'}")
    return "\n".join(rows)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--only", nargs="+", choices=sorted(RULES))
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    from universe import load_config
    cfg = load_config()
    conn = sqlite3.connect(cfg["database"]["market_data_path"], timeout=120)
    conn.row_factory = sqlite3.Row
    if a.run:
        run(conn, cfg, a.only)
    if a.report or a.run:
        print(report(conn))
    return 0


if __name__ == "__main__":
    sys.exit(main())
