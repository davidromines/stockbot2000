"""
101 Formulaic Alphas (Stage AI; Kakushadze 2016, arXiv 1601.00991): an engine for the paper's formula language, over a
sessions x stocks panel. Plan and rules: docs/ALPHA101_PLAN.md. Research only: changes no slot.

THE FORMULAS ARE NOT IN THIS REPO. WorldQuant keeps the rights to them and the repo is public, so the text lives in
data/external/alpha101/formulas.txt (git-ignored), written once from the paper's own text by --import. The database and
the reports name a formula by its number and a hash.

NO FORMULA SEES THE FUTURE. Every operator reads today and earlier rows only, and rank and scale read one day only:
tests/regression/test_alpha101.py deletes all later days and asks for the same score. The public Python version
(yli188/WorldQuant_alpha101_code) ranks a value against its own later history; nothing here comes from it.

WHERE THE PAPER LEAVES A CHOICE (fixed 2026-12-25, before any result):
  adv{d}       the average daily volume in SHARES. The paper says dollars, but its formulas compare it with volume in
               shares: in dollars, #7's test is false for every stock above $1 and the formula is a constant
  ts_argmax    how many days ago the highest value was; today is 0
  min, max     a number as the second argument means "over that many days"; anything else means the lower of the two
  rank, scale  across the stocks that could be bought that day: common stock, at least $5 and $1M a day
  day counts   rounded down, as the paper says
  missing      a missing bar anywhere in a window, a division by zero or a constant input to a correlation gives NO score,
               never zero

PRICE UNITS. Our prices are adjusted for LATER splits and dividends, so a stock's price level years ago already knows
about its later reverse splits. A formula whose ranking moves when a stock's unit changes would be reading that.
`--units` rescales a random set of stocks and counts how much of each day's top 20 stays; a formula below UNIT_KEEP is
not tested (our splits table is not complete enough to rebuild the prices as traded).

    ./venv/bin/python alpha101.py --import paper.txt      # write the formula file from the paper's text (once)
    ./run_bounded.sh ./venv/bin/python alpha101.py --units   # which formulas depend on the price unit
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import datetime as dt
import hashlib
import logging
import math
import re
import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd

log = logging.getLogger("alpha101")
ROOT = Path(__file__).resolve().parent
FORMULAS = ROOT / "data" / "external" / "alpha101" / "formulas.txt"
SAME_CLOSE = (53, 54)                 # traded at the close they are computed from; we buy the next morning
FIELDS = ("open", "high", "low", "close", "volume")
WARMUP_DAYS = 480                     # calendar days before a window: the longest formula looks back 250 sessions, then ranks
TOP_K = 20
UNIT_KEEP, UNIT_SEED = 0.95, 20261225
UNIT_FACTORS = (0.1, 0.2, 0.5, 2.0, 5.0, 10.0)


# --- the formula file ---------------------------------------------------------------------------------------------------
def parse_paper(text: str) -> dict:
    """{number: formula} from the paper's plain text: page numbers dropped, only price and volume formulas kept."""
    flat = " ".join(text.split())
    parts = re.split(r"Alpha#\s?(\d+)\s?:", flat[flat.find("Alpha#1:"):])
    out = {}
    for n, body in zip(parts[1::2], parts[2::2]):
        depth, end = 0, None                                          # a formula ends where its brackets close for good
        for m in re.finditer(r"[()]", body):
            depth += 1 if m.group() == "(" else -1
            if depth == 0:
                end = m.end()
                if not re.match(r"\s*(\*|/|\+|-|<|>|=|\^|\?|:|\|)", body[end:]):
                    break
        f = body[:end].strip()
        if int(n) in SAME_CLOSE or re.search(r"indclass|indneutralize|vwap|\bcap\b", f, re.I):
            continue
        out[int(n)] = f
    return out


def load_formulas(path: Path = FORMULAS) -> dict:
    if not path.exists():
        return {}
    rows = [ln.split("\t", 1) for ln in path.read_text().splitlines() if ln.strip()]
    return {int(n): f.strip() for n, f in rows}


def fingerprint(formula: str) -> str:
    return hashlib.sha256("".join(formula.lower().split()).encode()).hexdigest()[:16]


# --- the language -------------------------------------------------------------------------------------------------------
TOKEN = re.compile(r"\s*(?:(\d+\.?\d*|\.\d+)|([A-Za-z_]\w*)|(\|\||==|[-+*/^<>?:(),]))")
BINARY = ({"||"}, {"<", ">", "=="}, {"+", "-"}, {"*", "/"})           # loosest first; ?: is looser, unary - and ^ are tighter


def tokens(s: str) -> list:
    out, i = [], 0
    s = s.rstrip()
    while i < len(s):
        m = TOKEN.match(s, i)
        if not m:
            raise ValueError(f"cannot read {s[i:i + 20]!r}")
        out.append(("num", float(m[1])) if m[1] else ("name", m[2].lower()) if m[2] else ("op", m[3]))
        i = m.end()
    return out


def parse(s: str) -> tuple:
    """The formula as nested tuples: ('num', x), ('field', name), ('call', name, args), ('op', sign, a, b), ('if', c, a, b)."""
    t, i = tokens(s) + [("end", None)], 0

    def take(op=None):
        nonlocal i
        if op is not None and t[i] != ("op", op):
            raise ValueError(f"expected {op!r}, found {t[i][1]!r}")
        i += 1
        return t[i - 1]

    def ternary():
        c = binary(0)
        if t[i] != ("op", "?"):
            return c
        take()
        a = ternary()
        take(":")
        return ("if", c, a, ternary())

    def binary(level):
        if level == len(BINARY):
            return unary()
        a = binary(level + 1)
        while t[i][0] == "op" and t[i][1] in BINARY[level]:
            op = take()[1]
            a = ("op", op, a, binary(level + 1))
        return a

    def unary():
        if t[i] == ("op", "-"):
            take()
            a = unary()
            return ("num", -a[1]) if a[0] == "num" else ("op", "*", ("num", -1.0), a)
        a = atom()
        if t[i] == ("op", "^"):
            take()
            return ("op", "^", a, unary())
        return a

    def atom():
        kind, v = take()
        if kind == "num":
            return ("num", v)
        if kind == "name":
            if t[i] != ("op", "("):
                return ("field", v)
            take()
            args = [ternary()]
            while t[i] == ("op", ","):
                take()
                args.append(ternary())
            take(")")
            return ("call", v, tuple(args))
        if (kind, v) == ("op", "("):
            a = ternary()
            take(")")
            return a
        raise ValueError(f"unexpected {v!r}")

    tree = ternary()
    if t[i][0] != "end":
        raise ValueError(f"left over: {t[i][1]!r}")
    return tree


# --- the operators: arrays of sessions x stocks, oldest first ---------------------------------------------------------------
def _window(x: np.ndarray, d: int, step, start) -> np.ndarray:
    """Fold today and the d - 1 rows before it; the first d - 1 rows have no full window."""
    out = start(x)
    for k in range(1, d):
        step(out[k:], x[:-k], k)
    out[:d - 1] = np.nan
    return out


def delay(x, d):
    if d == 0:
        return x.copy()
    out = np.full_like(x, np.nan)
    out[d:] = x[:-d]
    return out


def ts_sum(x, d):
    return _window(x, d, lambda o, y, k: np.add(o, y, out=o), np.copy)


def product(x, d):
    return _window(x, d, lambda o, y, k: np.multiply(o, y, out=o), np.copy)


def ts_min(x, d):
    return _window(x, d, lambda o, y, k: np.minimum(o, y, out=o), np.copy)       # np.minimum keeps NaN


def ts_max(x, d):
    return _window(x, d, lambda o, y, k: np.maximum(o, y, out=o), np.copy)


def ts_argbest(x, d, sign):
    """Days since the highest (sign 1) or lowest (-1) value; the most recent one when tied."""
    best, out = sign * x, np.zeros_like(x)
    for k in range(1, d):
        y = sign * x[:-k]
        better = y > best[k:]
        best[k:][better] = y[better]
        out[k:][better] = k
    out[np.isnan(ts_sum(x, d))] = np.nan
    return out


def ts_rank(x, d):
    """Today's rank inside its own window, 1/d (lowest) to 1 (highest), ties averaged."""
    out = np.full_like(x, 1.0)
    for k in range(1, d):
        out[k:] += (x[:-k] < x[k:]) + 0.5 * (x[:-k] == x[k:])
    out[np.isnan(ts_sum(x, d))] = np.nan
    return out / d


def decay_linear(x, d):
    out = _window(x, d, lambda o, y, k: np.add(o, (d - k) * y, out=o), lambda a: d * a)
    return out / (d * (d + 1) / 2)


def _moments(x, y, d):
    """Sums of squares and products about each window's own mean, NaN where an input is constant over the window."""
    mx, my = ts_sum(x, d) / d, ts_sum(y, d) / d
    sxy, sxx, syy = np.zeros_like(x), np.zeros_like(x), np.zeros_like(x)
    for k in range(d):
        a, b = x[:len(x) - k] - mx[k:], y[:len(y) - k] - my[k:]
        sxy[k:] += a * b
        sxx[k:] += a * a
        syy[k:] += b * b
    flat = (sxx <= 1e-14 * d * mx * mx) | (syy <= 1e-14 * d * my * my)
    return sxy, sxx, syy, flat


def covariance(x, y, d):
    sxy, *_ = _moments(x, y, d)
    return sxy / (d - 1)


def correlation(x, y, d):
    sxy, sxx, syy, flat = _moments(x, y, d)
    with np.errstate(all="ignore"):
        out = np.where(flat, np.nan, sxy / np.sqrt(sxx * syy))
    return np.clip(out, -1.0, 1.0)


def stddev(x, d):
    m = ts_sum(x, d) / d
    out = np.zeros_like(x)
    for k in range(d):
        out[k:] += (x[:len(x) - k] - m[k:]) ** 2
    return np.sqrt(out / (d - 1))


TS = {"delay": delay, "sum": ts_sum, "product": product, "ts_min": ts_min, "ts_max": ts_max, "ts_rank": ts_rank,
      "stddev": stddev, "decay_linear": decay_linear, "delta": lambda x, d: x - delay(x, d),
      "ts_argmax": lambda x, d: ts_argbest(x, d, 1), "ts_argmin": lambda x, d: ts_argbest(x, d, -1)}
TS2 = {"correlation": correlation, "covariance": covariance}


# --- the panel and the evaluator ------------------------------------------------------------------------------------------
class Panel:
    """Daily bars as arrays (sessions x stocks) and the stocks that could be bought each day."""

    def __init__(self, dates, tickers, fields: dict, eligible: np.ndarray):
        self.dates, self.tickers = list(dates), list(tickers)
        self.f = {k: np.asarray(v, dtype="float64") for k, v in fields.items()}
        self.eligible = np.asarray(eligible, dtype=bool)
        self._memo = {}

    def head(self, n: int) -> "Panel":
        return Panel(self.dates[:n], self.tickers, {k: v[:n] for k, v in self.f.items()}, self.eligible[:n])

    def field(self, name: str) -> np.ndarray:
        if name in self.f:
            return self.f[name]
        if name not in self._memo:
            if name == "returns":
                c = self.f["close"]
                v = c / delay(c, 1) - 1
            elif re.fullmatch(r"adv\d+", name):
                d = int(name[3:])
                v = ts_sum(self.f["volume"], d) / d
            else:
                raise ValueError(f"no field {name!r}")
            self._memo[name] = np.where(np.isfinite(v), v, np.nan)
        return self._memo[name]

    def rank(self, x):
        x = np.broadcast_to(x, self.eligible.shape)
        return pd.DataFrame(np.where(self.eligible, x, np.nan)).rank(axis=1, pct=True).to_numpy()

    def scale(self, x, a=1.0):
        total = np.nansum(np.where(self.eligible, np.abs(x), 0.0), axis=1, keepdims=True)
        return a * np.where(self.eligible, x, np.nan) / np.where(total > 0, total, np.nan)


def evaluate(tree: tuple, p: Panel):
    kind = tree[0]
    if kind == "num":
        return tree[1]
    if kind == "field":
        return p.field(tree[1])
    if kind == "if":
        c, a, b = (evaluate(t, p) for t in tree[1:])
        return np.where(np.isnan(c), np.nan, np.where(c != 0, a, b))
    if kind == "op":
        op, a, b = tree[1], evaluate(tree[2], p), evaluate(tree[3], p)
        with np.errstate(all="ignore"):
            if op in ("<", ">", "==", "||"):
                v = {"<": np.less, ">": np.greater, "==": np.equal, "||": np.logical_or}[op](a, b).astype("float64")
                return np.where(np.isnan(a) | np.isnan(b), np.nan, v)
            v = {"+": np.add, "-": np.subtract, "*": np.multiply, "/": np.divide, "^": np.power}[op](a, b)
        return np.where(np.isfinite(v), v, np.nan)
    name, args = tree[1], tree[2]
    if name in ("min", "max"):
        if args[1][0] == "num":
            name = "ts_" + name
        else:
            return (np.minimum if name == "min" else np.maximum)(evaluate(args[0], p), evaluate(args[1], p))
    x = evaluate(args[0], p)
    with np.errstate(all="ignore"):
        if name == "rank":
            return p.rank(x)
        if name == "scale":
            return p.scale(x, *(a[1] for a in args[1:]))
        if name in ("abs", "sign", "log"):
            v = {"abs": np.abs, "sign": np.sign, "log": np.log}[name](x)
            return np.where(np.isfinite(v), v, np.nan)
        if name == "signedpower":
            return np.sign(x) * np.abs(x) ** args[1][1]
        x = np.broadcast_to(x, p.eligible.shape)
        if name in TS2:
            v = TS2[name](x, np.broadcast_to(evaluate(args[1], p), p.eligible.shape), math.floor(args[2][1]))
        elif name in TS:
            v = TS[name](x, math.floor(args[1][1]))
        else:
            raise ValueError(f"no function {name!r}")
    return np.where(np.isfinite(v), v, np.nan)


def score(formula: str, p: Panel) -> np.ndarray:
    """The formula's value for every stock that could be bought that day; NaN for the rest."""
    v = np.broadcast_to(evaluate(parse(formula), p), p.eligible.shape)
    return np.where(p.eligible, v, np.nan)


# --- picking ----------------------------------------------------------------------------------------------------------------
def tiebreak(p: Panel) -> np.ndarray:
    """A fixed pseudo-random number per stock and day: many formulas give hundreds of stocks the same score."""
    t = pd.util.hash_array(np.asarray(p.tickers, dtype=object)).astype("uint64")
    d = pd.util.hash_array(np.asarray([str(x)[:10] for x in p.dates], dtype=object)).astype("uint64")
    h = (t[None, :] ^ d[:, None]) * np.uint64(0x9E3779B97F4A7C15)
    h ^= h >> np.uint64(32)
    return (h * np.uint64(0xD6E8FEB86659FD93) >> np.uint64(11)).astype("float64") / 2.0 ** 53


def picks(s: np.ndarray, tie: np.ndarray, k: int = TOP_K) -> np.ndarray:
    """Column numbers of one day's k best scores (fewer when fewer stocks have a score)."""
    ok = np.flatnonzero(np.isfinite(s))
    return ok[np.lexsort((tie[ok], -s[ok]))[:k]]


# --- the price unit ---------------------------------------------------------------------------------------------------------
def rescaled(p: Panel, seed: int = UNIT_SEED) -> Panel:
    """The same market with half the stocks quoted in another unit, as later splits would leave them. Who could be bought
    is unchanged."""
    rng = np.random.default_rng(seed)
    f = np.where(rng.random(len(p.tickers)) < 0.5, rng.choice(UNIT_FACTORS, len(p.tickers)), 1.0)
    return Panel(p.dates, p.tickers, {k: v / f if k == "volume" else v * f for k, v in p.f.items()}, p.eligible)


def unit_check(p: Panel, formulas: dict, every: int = 5, first: int = 0) -> dict:
    """{number: mean share of a day's top picks that stay the same when the units change}."""
    q, tie, out = rescaled(p), tiebreak(p), {}
    for n, f in formulas.items():
        a, b = score(f, p), score(f, q)
        share = [len(np.intersect1d(x, picks(b[i], tie[i]))) / len(x)
                 for i in range(first, len(p.dates), every) if len(x := picks(a[i], tie[i])) == TOP_K]
        out[n] = float(np.mean(share)) if share else float("nan")
        log.info(f"#{n}: {out[n]:.1%} of the top {TOP_K} unchanged on {len(share)} days")
    return out


# --- the data ----------------------------------------------------------------------------------------------------------------
def load_panel(conn, cfg, start: str, end: str, synthetic: bool = True) -> Panel:
    """Real common stock and the synthetic dead companies (survivorship_backtest's `as_is`), warm-up included."""
    import universe_loader as ul
    s0 = (dt.date.fromisoformat(start) - dt.timedelta(days=WARMUP_DAYS)).isoformat()
    dates = [r[0] for r in conn.execute("SELECT date FROM prices WHERE ticker='SPY' AND date BETWEEN ? AND ? ORDER BY date",
                                        (s0, end))]
    di = {d: i for i, d in enumerate(dates)}
    real = [r[0] for r in conn.execute("SELECT ticker FROM symbols WHERE security_type='common_stock' AND "
                                       "COALESCE(data_quality,'')='' ORDER BY ticker")]
    syn = pd.DataFrame()
    if synthetic:
        import survivorship_backtest as sb
        import synthetic_volume as svol
        syn = ul._synthetic(s0, end, sb.SCORE_MODE, set())
        syn["ticker"] = sb.PREFIX + syn["company_id"].astype(str)
        vp = svol.params()
        if vp:
            syn["volume"] = syn["volume"].astype("float64")
            for _, g in syn.groupby("ticker", sort=False):
                cid = str(g["company_id"].iloc[0])
                syn.loc[g.index, "volume"] = svol.volume(g["close"].to_numpy(), vp[svol.kind_of(g["cohort_id"].iloc[0])],
                                                         svol._seed(cid))
    tick = real + (sorted(syn["ticker"].unique()) if len(syn) else [])
    ti = {t: j for j, t in enumerate(tick)}
    f = {k: np.full((len(dates), len(tick)), np.nan) for k in FIELDS}
    cur = conn.execute("SELECT ticker, date, open, high, low, close, volume FROM prices WHERE date BETWEEN ? AND ?", (s0, end))
    while rows := cur.fetchmany(200_000):
        at = [(di[r[1]], ti[r[0]], r) for r in rows if r[1] in di and r[0] in ti]
        if at:
            i, j = np.array([a[0] for a in at]), np.array([a[1] for a in at])
            for c, k in enumerate(FIELDS, 2):
                f[k][i, j] = np.array([a[2][c] for a in at], dtype="float64")
    if len(syn):
        d = pd.to_datetime(syn["date"]).dt.strftime("%Y-%m-%d").map(di)
        ok = d.notna().to_numpy()
        i, j = d[ok].astype(int).to_numpy(), syn["ticker"][ok].map(ti).to_numpy()
        for k in FIELDS:
            f[k][i, j] = syn[k].to_numpy(dtype="float64")[ok]
    keep = np.isfinite(f["close"]).any(axis=0)
    f = {k: v[:, keep] for k, v in f.items()}
    dv = ts_sum(f["close"] * f["volume"], 20) / 20
    risk = cfg["risk"]
    with np.errstate(invalid="ignore"):
        eligible = (f["close"] >= float(risk["min_price"])) & (dv >= float(risk["min_dollar_volume"]))
    return Panel(dates, [t for t, k in zip(tick, keep) if k], f, eligible)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--import", dest="paper", metavar="TXT", help="the paper's plain text -> the formula file")
    ap.add_argument("--units", action="store_true", help="which formulas depend on the price unit")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s:%(name)s:%(message)s")
    if a.paper:
        got = parse_paper(Path(a.paper).read_text())
        for f in got.values():
            parse(f)
        FORMULAS.parent.mkdir(parents=True, exist_ok=True)
        FORMULAS.write_text("".join(f"{n}\t{f}\n" for n, f in sorted(got.items())))
        print(f"{len(got)} formulas -> {FORMULAS}")
        return 0
    if a.units:
        from universe import load_config
        forms = load_formulas()
        if not forms:
            print("no formula file: run --import first")
            return 1
        conn = sqlite3.connect(f"file:{ROOT / 'data' / 'market_data.db'}?mode=ro", uri=True)
        p = load_panel(conn, load_config(), "2016-01-01", "2016-12-31")
        log.info(f"{len(p.dates)} sessions x {len(p.tickers):,} stocks, {p.eligible[-1].sum():,} could be bought on the last day")
        res = unit_check(p, forms, first=next(i for i, d in enumerate(p.dates) if d >= "2016-01-01"))
        ok = [n for n, v in res.items() if v >= UNIT_KEEP]
        print(f"{len(ok)} of {len(res)} keep at least {UNIT_KEEP:.0%} of their picks when the units change: {ok}")
        return 0
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
