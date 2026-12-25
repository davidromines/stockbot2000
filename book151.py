"""
Eight rules from "151 Trading Strategies" (Kakushadze & Serur 2018) on index and sector ETFs, and their one registered test
(Stage AO, docs/BOOK151_PLAN.md; every rule and setting there was fixed before the run). Written from the book, not from the
repository that codes it.

    ibs         4.4   the 2 of 13 funds that closed lowest in their day's range, ranked daily
    alpha       4.2   the 3 of 9 sectors with the best intercept on SPY over a year, ranked monthly
    r2          4.3   of the 3 sectors that follow SPY least, the one with the best intercept, monthly
    voltarget   6.5   SPY at 15 / VIX, never above 100%, changed when the share moves by over a tenth of itself
    pivot       3.14  each of 13 funds while its close is between the previous day's pivot and resistance
    channel     3.15  each of 13 funds from a 20-close low to a 20-close high
    announce    19.5  SPY from the close before a scheduled Fed, jobs or inflation day to that day's close
    vixcarry    7.2   SVXY (short VIX futures) while the futures' daily roll is above 0.10, out below 0.05

A rule returns the share of the money in each fund, decided at the close of a session. It is filled at the next open, `announce`
at that same close (its dates are known weeks ahead). The yardstick is the same funds held as many days at random dates, with as
many trades: each fund's average share times its return, so no dice.

    PASS       net above zero and ahead of random in both windows, and p <= 0.05 in 2018-2022 after Holm over the eight,
               one observation a day. Research only: a PASS fills no slot. 2023+ is not read.

    ./venv/bin/python book151.py --load             # 3-month VIX into `rates`, announcement dates into data/macro_dates.csv
    ./venv/bin/python book151.py --register
    ./venv/bin/python book151.py --run --write      # once
    ./venv/bin/python book151.py --report
    ./venv/bin/python book151.py --follow           # ibs, unchanged, on sessions from 2026-12-28 only
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import csv
import hashlib
import json
import logging
import math
import re
import sqlite3
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

import overlap_t as ot

log = logging.getLogger("book151")
ROOT = Path(__file__).resolve().parent
EXP, KIND = "book151_v1", "etf_rule"
SECTORS = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]
FUNDS = ["SPY", "QQQ", "IWM", "DIA", *SECTORS]
WINDOWS = {"2001-2017": ("2001-01-01", "2017-12-31"), "2018-2022": ("2018-01-01", "2022-12-31")}
DECIDES, LOAD_FROM, SEALED, P_MAX = "2018-2022", "1999-06-01", "2023-01-01", 0.05
FOLLOW, MIN_DAYS = "2026-12-28", 60                               # fixed 2026-12-25, before that session
YEAR, TARGET_VOL, REBALANCE, CHANNEL = 252, 15.0, 0.10, 20
ROLL_IN, ROLL_OUT, ROLL_DAYS = 0.10, 0.05, 21                    # the book's thresholds, VIX points a session
DATES = ROOT / "data" / "macro_dates.csv"
ALFRED = {"jobs": "PAYEMS", "inflation": "CPIAUCNS"}
FED = "https://www.federalreserve.gov/monetarypolicy/"


# --- announcement dates ---------------------------------------------------------------------------------------------------
def fed_days(html: str, year: int) -> list:
    """The last day of every scheduled meeting on the Fed's page for a year up to 2020. Calls, votes and cancelled or
    unscheduled meetings were not known ahead and are left out."""
    out = []
    for h in re.findall(r"<h5[^>]*>([^<]+)</h5>", html):
        if "Meeting" not in h or "(" in h:
            continue
        m = re.match(r"\s*([A-Z][a-z]+)(?:[/-]([A-Z][a-z]+))?\s+(\d+)(?:\s*[-/]\s*(?:([A-Z][a-z]+)\s+)?(\d+))?", h)
        month, day = m[4] or m[2] or m[1], m[5] or m[3]
        out.append(datetime.strptime(f"{month[:3]} {day} {year}", "%b %d %Y").date().isoformat())
    eve = {(date.fromisoformat(d) - timedelta(days=1)).isoformat() for d in out}
    return sorted(d for d in out if d not in eve)                # 15 September 2003 sat the day before the real one


def first_of_month(days: list) -> list:
    """The first publication in each month: later ones are corrections."""
    out = {}
    for d in sorted(days):
        out.setdefault(d[:7], d)
    return list(out.values())


def collect(get) -> list:
    """[(kind, date, source)] for 2001-2022. `get(url)` returns the page's text."""
    a, b = WINDOWS["2001-2017"][0], WINDOWS[DECIDES][1]
    rows = []
    for kind, s in ALFRED.items():
        days = re.findall(r'value="(\d{4}-\d\d-\d\d)"', get(f"https://alfred.stlouisfed.org/series/downloaddata?seid={s}"))
        rows += [(kind, d, f"alfred:{s}") for d in first_of_month([d for d in days if a <= d <= b])]
    for y in range(2001, 2021):
        rows += [("fed", d, f"fomchistorical{y}") for d in fed_days(get(f"{FED}fomchistorical{y}.htm"), y)]
    late = {f"{d[:4]}-{d[4:6]}-{d[6:]}" for d in re.findall(r"monetary(202[12]\d{4})a", get(f"{FED}fomccalendars.htm"))}
    return sorted(rows + [("fed", d, "fomccalendars") for d in late])


def load_dates(path: Path = DATES) -> dict:
    out = {}
    with open(path) as f:
        for r in csv.DictReader(f):
            out.setdefault(r["kind"], set()).add(r["date"])
    return out


# --- data -----------------------------------------------------------------------------------------------------------------
class Bars:
    """Open, high, low, close and dollar volume (sessions x funds) on SPY's sessions, and the daily series beside them."""

    def __init__(self, dates, funds, o, h, l, c, dv, vix, vix3m, bill, macro):
        self.dates, self.funds = list(dates), list(funds)
        self.o, self.h, self.l, self.c, self.dv = o, h, l, c, dv
        self.vix, self.vix3m, self.bill, self.macro = vix, vix3m, bill, macro

    def of(self, names) -> list:
        return [self.funds.index(n) for n in names]


def _rate(conn, series: str, dates: list) -> np.ndarray:
    """A FRED series by session, a missing day filled from at most five sessions back."""
    r = dict(conn.execute("SELECT date, value FROM rates WHERE series=? AND date<=?", (series, dates[-1])))
    return pd.Series([r.get(d) for d in dates], dtype=float).ffill(limit=5).to_numpy()


def load(conn, end: str = SEALED, macro: Path = DATES) -> Bars:
    """Every bar before `end`."""
    funds = [*FUNDS, "SVXY"]
    q = pd.read_sql_query(f"SELECT ticker, date, open, high, low, close, volume FROM prices WHERE date>=? AND date<? AND ticker IN "
                          f"({','.join('?' * len(funds))})", conn, params=[LOAD_FROM, end, *funds])
    dates = sorted(q.loc[q.ticker == "SPY", "date"])
    f = {k: q.pivot(index="date", columns="ticker", values=k).reindex(index=dates, columns=funds).to_numpy(float)
         for k in ("open", "high", "low", "close", "volume")}
    dv = pd.DataFrame(f["close"] * f["volume"]).rolling(20, min_periods=1).mean().to_numpy()
    return Bars(dates, funds, f["open"], f["high"], f["low"], f["close"], dv, _rate(conn, "VIXCLS", dates),
                _rate(conn, "VXVCLS", dates), _rate(conn, "DGS3MO", dates), load_dates(macro))


# --- the rules ------------------------------------------------------------------------------------------------------------
def ibs(b: Bars, k: int = 2) -> np.ndarray:
    j = b.of(FUNDS)
    with np.errstate(all="ignore"):
        s = (b.c[:, j] - b.l[:, j]) / (b.h[:, j] - b.l[:, j])
    w = np.zeros_like(b.c)
    for i in np.flatnonzero(np.isfinite(s).all(axis=1)):
        w[i, [j[x] for x in np.argsort(s[i], kind="stable")[:k]]] = 1 / k
    return w


def month_ends(dates: list) -> list:
    """Sessions that are the last of their month. The end of the data is not one."""
    return [i for i in range(len(dates) - 1) if dates[i][:7] != dates[i + 1][:7]]


def regress(b: Bars, i: int) -> tuple:
    """(intercept, R-squared) of each sector's last year of daily returns on SPY, both less the T-bill."""
    x = b.c[i - YEAR:i + 1]
    bill = b.bill[i - YEAR:i, None] / 100 / YEAR
    r = x[1:] / x[:-1] - 1 - bill
    m, y = r[:, b.of(["SPY"])[0]], r[:, b.of(SECTORS)]
    beta = ((m - m.mean())[:, None] * (y - y.mean(axis=0))).sum(axis=0) / ((m - m.mean()) ** 2).sum()
    a = y.mean(axis=0) - beta * m.mean()
    return a, 1 - ((y - a - m[:, None] * beta) ** 2).sum(axis=0) / ((y - y.mean(axis=0)) ** 2).sum(axis=0)


def _monthly(b: Bars, pick) -> np.ndarray:
    w, j, last = np.zeros_like(b.c), b.of(SECTORS), np.zeros(b.c.shape[1])
    ends = set(month_ends(b.dates))
    for i in range(len(b.dates)):
        if i in ends and i >= YEAR:
            a, r2 = regress(b, i)
            last = np.zeros(b.c.shape[1])
            if np.isfinite(a).all():
                x = pick(a, r2)
                last[[j[n] for n in x]] = 1 / len(x)
        w[i] = last
    return w


def alpha(b: Bars) -> np.ndarray:
    return _monthly(b, lambda a, r2: np.argsort(-a, kind="stable")[:3])


def r2(b: Bars) -> np.ndarray:
    def pick(a, r):
        low = np.argsort(r, kind="stable")[:3]
        return low[[np.argmax(a[low])]]
    return _monthly(b, pick)


def voltarget(b: Bars) -> np.ndarray:
    w, j, now = np.zeros_like(b.c), b.of(["SPY"])[0], 0.0
    for i, v in enumerate(b.vix):
        want = min(1.0, TARGET_VOL / v) if v == v else 0.0
        if now == 0 or want == 0 or abs(want - now) / now > REBALANCE:
            now = want
        w[i, j] = now
    return w


def pivot(b: Bars) -> np.ndarray:
    j, w = b.of(FUNDS), np.zeros_like(b.c)
    mid = (b.h[:-1, j] + b.l[:-1, j] + b.c[:-1, j]) / 3
    c = b.c[1:, j]
    w[np.ix_(range(1, len(w)), j)] = ((c > mid) & (c < 2 * mid - b.l[:-1, j])) / len(j)
    return w


def channel(b: Bars, n: int = CHANNEL) -> np.ndarray:
    w = np.zeros_like(b.c)
    for j in b.of(FUNDS):
        c, held = b.c[:, j], False
        for i in range(n, len(c)):
            before = c[i - n:i]
            if np.isfinite(before).all() and np.isfinite(c[i]):
                held = True if c[i] <= before.min() else False if c[i] >= before.max() else held
            w[i, j] = held / len(FUNDS)
    return w


def announce(b: Bars) -> np.ndarray:
    w, days = np.zeros_like(b.c), set().union(*b.macro.values())
    w[:-1, b.of(["SPY"])[0]] = [d in days for d in b.dates[1:]]
    return w


def roll(vix: np.ndarray, vix3m: np.ndarray) -> np.ndarray:
    """VIX points a session the one-month future is expected to lose: the volatility the two indexes imply between day 30
    and day 93, less the VIX, over 21 sessions."""
    ahead = np.sqrt(np.maximum((93 * vix3m ** 2 - 30 * vix ** 2) / 63, 0))
    return (ahead - vix) / ROLL_DAYS


def vixcarry(b: Bars) -> np.ndarray:
    w, j, held = np.zeros_like(b.c), b.of(["SVXY"])[0], False
    for i, d in enumerate(roll(b.vix, b.vix3m)):
        held = False if d != d or not np.isfinite(b.c[i, j]) else True if d > ROLL_IN else False if d < ROLL_OUT else held
        w[i, j] = held
    return w


RULES = {"ibs": ibs, "alpha": alpha, "r2": r2, "voltarget": voltarget, "pivot": pivot, "channel": channel, "announce": announce,
         "vixcarry": vixcarry}
AT_CLOSE = {"announce"}
SAYS = {"ibs": "closed near the day's low", "alpha": "sectors, best beyond the market", "r2": "sectors, least like the market",
        "voltarget": "less SPY when it swings more", "pivot": "above the pivot, below resistance", "channel": "bottom to top of a channel",
        "announce": "Fed, jobs and inflation days", "vixcarry": "short VIX futures fund"}


# --- the test -------------------------------------------------------------------------------------------------------------
def returns(b: Bars, at_close: bool) -> tuple:
    """(return of a share decided at each close, the session it is bought in). The last rows cannot be held to the end: NaN."""
    p, lag = (b.c, 0) if at_close else (b.o, 1)
    r = np.full_like(p, np.nan)
    r[:len(p) - 1 - lag] = p[1 + lag:] / p[lag:len(p) - 1] - 1
    return r, [b.dates[min(i + 1, len(b.dates) - 1)] for i in range(len(b.dates))]


def score(w: np.ndarray, r: np.ndarray, side: np.ndarray) -> dict:
    """One window. `side`: the cost of trading the whole amount once, per session and fund."""
    held = w.any(axis=0)
    w, r, side = w[:, held], r[:, held], side[:, held]
    keep = np.isfinite(r).all(axis=1)
    if not held.any() or keep.sum() < MIN_DAYS:
        return {"days": int(keep.sum()), "net": float("nan"), "random": float("nan"), "ahead": float("nan"), "t": float("nan"), "p": 1.0,
                "invested": 0.0, "trades": 0.0, "needed": float("nan")}
    w, r, side = w[keep], r[keep], side[keep]
    n, avg = len(w), w.mean(axis=0)
    turn = np.abs(np.diff(w, axis=0, prepend=0 * w[:1]))
    cost = np.where(turn > 0, turn * side, 0).sum(axis=1)        # no trade, no cost: a fund's first day has no volume yet
    cost[-1] += (w[-1] * side[-1]).sum()
    grow = lambda x: float(np.exp(np.log1p(x).sum() * YEAR / n) - 1)                                                  # noqa: E731
    ahead = ((w - avg) * r).sum(axis=1)
    t, df = ot.daily_t(ahead)
    return {"days": n, "net": grow((w * r).sum(axis=1) - cost), "random": grow((avg * r).sum(axis=1) - cost.mean()),
            "ahead": float(ahead.mean() * YEAR), "t": float(t), "p": float(ot.p_value(t, df)) if t == t else 1.0,
            "invested": float(w.sum(axis=1).mean()), "trades": float(turn.sum() * YEAR / n),
            "needed": float(2.5 * ahead.std(ddof=1) / math.sqrt(n) * YEAR)}              # 2.5: Holm's first step of eight


def run(b: Bars, cm) -> dict:
    side = np.where(np.isfinite(b.dv), cm.round_trip(1.0, b.dv), np.nan) / 2
    res = {}
    for name, rule in RULES.items():
        w, (r, day) = rule(b), returns(b, name in AT_CLOSE)
        res[name] = {}
        for win, (lo, hi) in WINDOWS.items():
            i = [n for n, d in enumerate(day) if lo <= d <= hi and (name != "vixcarry" or np.isfinite(r[n, b.of(["SVXY"])[0]]))]
            res[name][win] = score(w[i], r[i], side[i])
            log.info(f"{name} {win}: " + ", ".join(f"{k} {v:.4g}" for k, v in res[name][win].items()))
    return res


def follow(b: Bars, cm) -> str:
    """`ibs` on paper, with the model's cost and with none; the truth lies between. Nothing before FOLLOW is scored or shown."""
    w, (r, day) = ibs(b), returns(b, False)
    i = [n for n, d in enumerate(day) if d >= FOLLOW and np.isfinite(r[n, b.of(FUNDS)]).all()]
    if len(i) < MIN_DAYS:
        return f"ibs on paper from {FOLLOW}: {len(i)} sessions, shown from {MIN_DAYS}"
    side = cm.round_trip(1.0, b.dv) / 2
    m, free = score(w[i], r[i], side[i]), score(w[i], r[i], 0 * side[i])
    return (f"ibs on paper from {FOLLOW}: {m['days']} sessions, a year: ahead of random {m['ahead']:+.1%} (t {m['t']:.1f}), "
            f"net {m['net']:+.1%} at the model's cost, {free['net']:+.1%} at none")


def judge(res: dict) -> dict:
    import forward_stats as fs
    adj = dict(zip(res, fs.holm([r[DECIDES]["p"] for r in res.values()])))
    return {n: {"p_holm": adj[n], "pass": bool(adj[n] <= P_MAX and all(w["net"] > 0 and w["ahead"] > 0 for w in r.values()))}
            for n, r in res.items()}


# --- the record -----------------------------------------------------------------------------------------------------------
def hashes() -> dict:
    return {f: hashlib.sha256((ROOT / f).read_bytes()).hexdigest()[:16] for f in ("book151.py", "data/macro_dates.csv")}


def register(conn) -> dict:
    import experiment_registry as er
    try:
        return er.get(conn, EXP)
    except er.RegistryError:
        pass
    er.create(conn, EXP, "At least one of eight long-only ETF rules from Kakushadze & Serur (2018) makes money and beats holding the same "
              "funds at random dates after its publication.", "claude (owner 2026-12-25: 151 strategies)",
              {"primary_metric": "daily value of the rule less its average holding, one observation a day",
               "universe": " ".join([*FUNDS, "SVXY"]), "entry_rule": {n: f.__name__ for n, f in RULES.items()},
               "exit_rule": "docs/BOOK151_PLAN.md, 'The exact rules'", "holding_period": "a day to months, by rule",
               "cost_assumptions": "costs.CostModel; the 0.4% live gap is left to the stress battery", "evaluation_period": WINDOWS,
               "data_version": "prices, rates and data/macro_dates.csv as of 2026-12-25", "sample_size": f"{len(RULES)} rules",
               "stopping_rule": "one run", "holdout_policy": "2023+ is not read",
               "pass_rule": f"net > 0 and ahead of random in both windows; Holm p <= {P_MAX} in {DECIDES}", "code": hashes()})
    er.register(conn, EXP)
    return er.get(conn, EXP)


def store(conn, res: dict, verdict: dict) -> None:
    import alpha_bench as ab
    ab.init(conn)
    for n, r in res.items():
        for w, m in r.items():
            ab.trial(conn, EXP, f"book151:{n}", KIND, None, w, "book settings", {**m, **(verdict[n] if w == DECIDES else {})})
    conn.commit()


def stored(conn) -> tuple:
    res, verdict = {}, {}
    for sid, w, m in conn.execute("SELECT signal_id, window, metrics FROM alpha_trials WHERE experiment=? ORDER BY id", (EXP,)):
        n, m = sid.split(":")[1], json.loads(m)
        res.setdefault(n, {})[w] = m
        if w == DECIDES:
            verdict[n] = {k: m[k] for k in ("p_holm", "pass")}
    return res, verdict


def render(res: dict, verdict: dict) -> str:
    pct = lambda x: "—" if x is None or x != x else f"{x:+.1%}"                                                       # noqa: E731
    won = [n for n in res if verdict[n]["pass"]]
    both = [n for n, r in res.items() if all(w["ahead"] > 0 for w in r.values())]
    paid = [n for n, r in res.items() if all(w["net"] > 0 for w in r.values())]
    L = [f"# Eight rules from \"151 Trading Strategies\", {date.today().isoformat()}", "",
         f"**{len(won)} of {len(res)} pass** ({', '.join(won) or 'none'}). Ahead of random dates in both windows: {len(both)} "
         f"({', '.join(both) or 'none'}). Net above zero in both: {len(paid)} ({', '.join(paid) or 'none'}). Rules: `docs/BOOK151_PLAN.md`.", "",
         "A year, after costs. *Random* = the same funds, as many days and trades, random dates. *Ahead* = the average gain over it.", ""]
    for w in WINDOWS:
        L += [f"## {w}" + (" (decides)" if w == DECIDES else ""), "",
              "| rule | | net | random | ahead | t | invested | amounts traded | ahead needed |" + (" p, corrected | |" if w == DECIDES else ""),
              "|---|---|" + "---:|" * 7 + ("---:|---|" if w == DECIDES else "")]
        for n, r in sorted(res.items(), key=lambda x: -x[1][DECIDES]["t"]):
            m = r[w]
            L.append(f"| {n} | {SAYS[n]} | {pct(m['net'])} | {pct(m['random'])} | {pct(m['ahead'])} | {m['t']:.1f} | {m['invested']:.0%} | "
                     f"{m['trades']:.0f}x | {pct(m['needed'])} |"
                     + (f" {verdict[n]['p_holm']:.2f} | {'PASS' if verdict[n]['pass'] else ''} |" if w == DECIDES else ""))
        L.append("")
    return "\n".join(L)


def main(argv=None) -> int:
    import costs
    import experiment_registry as er
    import regimes
    from universe import load_config
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for f in ("load", "register", "run", "report", "write", "follow"):
        ap.add_argument(f"--{f}", action="store_true")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    cfg = load_config()
    conn = sqlite3.connect(cfg["database"]["market_data_path"], timeout=120)
    conn.row_factory = sqlite3.Row
    if a.load:
        import requests
        df = regimes.fetch_fred("VXVCLS")
        conn.executemany("INSERT OR REPLACE INTO rates VALUES (?,?,?,?)",
                         [("VXVCLS", str(d)[:10], float(v), "fred") for d, v in zip(df["date"], df["value"])])
        conn.commit()

        def get(url):
            r = requests.get(url, timeout=60)
            r.raise_for_status()
            return r.text
        rows = collect(get)
        with open(DATES, "w", newline="") as f:
            csv.writer(f, lineterminator="\n").writerows([("kind", "date", "source"), *rows])
        print(f"3-month VIX: {len(df):,} days; announcement dates: {len(rows)}")
    if a.register or a.run:
        e = register(conn)
        print(f"{EXP}: {e['status']}")
        if a.run:
            if e["status"] == er.COMPLETE:
                raise SystemExit(f"{EXP} is {e['status']}: it runs once")
            if json.loads(e["spec"])["code"] != hashes():
                raise SystemExit("the code or the dates are not the registered ones")
            if e["status"] == er.REGISTERED:
                er.start(conn, EXP)
            b = load(conn)
            assert b.dates[-1] < SEALED
            res = run(b, costs.CostModel(cfg))
            verdict = judge(res)
            store(conn, res, verdict)
            won = [n for n, v in verdict.items() if v["pass"]]
            er.complete(conn, EXP, {"passed": won, "rules": len(res)}, f"{len(won)} of {len(res)} pass")
    if a.follow:
        print(follow(load(conn, "9999"), costs.CostModel(cfg)))
    if a.run or a.report:
        text = render(*stored(conn))
        print(text)
        if a.write:
            f = ROOT / "reports" / f"book151_{date.today().isoformat()}.md"
            f.write_text(text)
            print(f)
    return 0


if __name__ == "__main__":
    sys.exit(main())
