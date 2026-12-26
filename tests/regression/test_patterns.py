"""
Regression: patterns.py (Stage AQ9b).

A pattern column must read bars up to its own date only, give the same answer whether a stock is worked out alone or in a
block, from a DataFrame or from the prices table, and fire on the bars its definition describes. A rule that names a
pattern its panel lacks must stop the run, not read as "never true".
"""
import runtime  # noqa: F401
import json
import sqlite3

import numpy as np
import pandas as pd

import genome as gn
import patterns as pt
import second_market
import storage
import strategy_factory as sf
from train_model import FEATURE_COLS

FAILS = []


def check(name, ok, detail=""):
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + ("" if ok else f"   {detail}"))
    if not ok:
        FAILS.append(name)


def walk(seed, n, start="2015-01-05"):
    """One stock's made-up bars: a drifting random walk with overnight gaps, shadows and changing volume."""
    r = np.random.default_rng(seed)
    step = r.normal(0, 0.02, n) + 0.01 * np.sin(np.arange(n) / 15)
    c = 40 * np.exp(np.cumsum(step))
    o = np.r_[c[0], c[:-1]] * np.exp(r.normal(0, 0.006, n))
    h, lo = np.maximum(o, c) * (1 + r.exponential(0.006, n)), np.minimum(o, c) * (1 - r.exponential(0.006, n))
    return pd.DataFrame({"ticker": f"T{seed}", "date": pd.bdate_range(start, periods=n), "open": o, "high": h, "low": lo, "close": c,
                         "volume": 1e6 * np.exp(r.normal(0, 0.5, n))})


bars = pd.concat([walk(i, 1300 if i % 3 else 700) for i in range(12)], ignore_index=True)
cols = [pt.PREFIX + n for n in {**pt.P, **pt.HELP}]
rows = bars[["ticker", "date"]].sample(frac=1, random_state=1).reset_index(drop=True)      # any order must do
full = pt.attach_bars(rows, bars, cols)

print("the columns")
check("151 patterns in four groups", len(pt.P) == 151 and {n.split("_")[0] for n in pt.P} == {"candle", "chart", "setup", "ind"}, str(len(pt.P)))
flags = [c for c in cols if pt.definition(c).get("flag", True)]
check("a flag is 0 or 1", all(set(np.unique(full[c])) <= {0, 1} for c in flags))
seen = sum(full[c].sum() > 0 for c in flags)
check("most fire somewhere on 12 made-up stocks", seen > 0.8 * len(flags), f"{seen} of {len(flags)}")

print("no look-ahead")
cut = pd.Timestamp("2017-03-15")
m = (rows["date"] <= cut).to_numpy()
past = pt.attach_bars(rows[m].reset_index(drop=True), bars[bars["date"] <= cut], cols)
bad = [c for c in cols if not np.array_equal(full[c].to_numpy()[m], past[c].to_numpy(), equal_nan=True)]
check("cutting the future off changes no past value", not bad, str(bad))
wild = bars.copy()
late = (wild["date"] > cut).to_numpy()
wild.loc[late, ["open", "high", "low", "close"]] *= 7.0
wild.loc[late, "volume"] *= 50
other = pt.attach_bars(rows, wild, cols)
bad = [c for c in cols if not np.array_equal(full[c].to_numpy()[m], other[c].to_numpy()[m], equal_nan=True)]
check("a different future changes no past value", not bad, str(bad))

print("the same answer every way")
one = pt.attach_bars(rows[rows["ticker"] == "T4"].reset_index(drop=True), bars[bars["ticker"] == "T4"], cols)
same = full[full["ticker"] == "T4"].reset_index(drop=True)
bad = [c for c in cols if not np.allclose(one[c], same[c], rtol=1e-5, equal_nan=True)]
check("a stock alone = the same stock in a block", not bad, str(bad))
keep, pt.CHUNK = pt.CHUNK, 5
blocks = pt.attach_bars(rows, bars, cols)
check("the block size does not matter", all(np.allclose(blocks[c], full[c], rtol=1e-5, equal_nan=True) for c in cols))
pt.CHUNK = keep
scaled = bars.copy()
scaled[["open", "high", "low", "close"]] *= 0.25                                 # a later split rescales every past price
x = pt.attach_bars(rows, scaled, cols)
bad = [c for c in flags if (x[c] != full[c]).mean() > 0.002]
check("a later split changes nothing", not bad, str(bad))

conn = sqlite3.connect(":memory:")
conn.execute('CREATE TABLE prices (ticker TEXT, date TEXT, "open" REAL, high REAL, low REAL, close REAL, volume REAL, PRIMARY KEY (ticker, date))')
conn.executemany("INSERT INTO prices VALUES (?,?,?,?,?,?,?)",
                 bars.assign(date=bars["date"].dt.date.astype(str)).itertuples(index=False, name=None))
late_rows = rows[rows["date"] >= "2019-06-01"].reset_index(drop=True)
short = [c for c in cols if pt.definition(c)["look"] <= 300]
got, want = pt.attach(conn, late_rows, short), pt.attach_bars(late_rows, bars, short)
bad = [c for c in short if not np.allclose(got[c].astype(float), want[c].astype(float), rtol=1e-3, equal_nan=True)
       and (got[c] != want[c]).mean() > 0.003]
check("from the prices table = from the bars, with the look-back each pattern asks for", not bad, str(bad))
check("rows keep their order", got[["ticker", "date"]].equals(late_rows))
gone = pt.attach_bars(pd.DataFrame({"ticker": ["NONE"], "date": [pd.Timestamp("2018-01-02")]}), bars, ["pat_candle_hammer", "pat_vol60"])
check("no bar: 0 for a flag, unknown for a number", gone["pat_candle_hammer"][0] == 0 and np.isnan(gone["pat_vol60"][0]))


print("hand-made bars")
FALL = [(100 - i, 100.4 - i, 98.6 - i, 99 - i) for i in range(30)]               # thirty small falling days, down to 70


def fires(name, last, before=FALL, vol=None):
    """Does `name` complete on the last of these bars?"""
    b = pd.DataFrame(before + last, columns=["open", "high", "low", "close"], dtype=float)
    b["volume"] = 1e6 if vol is None else vol
    b["ticker"], b["date"] = "X", pd.bdate_range("2020-01-01", periods=len(b))
    return bool(pt.attach_bars(b[["ticker", "date"]], b, ["pat_" + name])["pat_" + name].iloc[-1])


check("hammer: small body at the top, long lower shadow, after a fall", fires("candle_hammer", [(69.6, 70.05, 66.5, 70.0)]))
check("no hammer when the long shadow is on top", not fires("candle_hammer", [(69.6, 73.0, 69.55, 70.0)]))
check("bullish engulfing", fires("candle_bullish_engulfing", [(70, 70.3, 68.8, 69), (68.7, 71.2, 68.5, 71)]))
check("no engulfing when the body is inside the last one", not fires("candle_bullish_engulfing", [(70, 70.3, 68.8, 69), (69.2, 69.9, 69.1, 69.8)]))
star = [(70, 70.2, 66.8, 67), (66.1, 66.6, 65.8, 66.4), (67, 69.7, 66.9, 69.5)]
check("morning star", fires("candle_morning_star", star) and not fires("candle_morning_doji_star", star))
star[1] = (66.2, 66.5, 65.8, 66.25)
check("with a doji in the middle it is the doji star instead", fires("candle_morning_doji_star", star) and not fires("candle_morning_star", star))
check("three white soldiers", fires("candle_three_white_soldiers", [(68, 70.1, 67.9, 70), (69, 72.1, 68.9, 72), (71, 74.1, 70.9, 74)]))

print("numbers")
t, wave = np.arange(300.0), np.random.default_rng(3).normal(0, 6, 300)
walk = pd.concat([pd.DataFrame({"ticker": n, "date": pd.bdate_range("2020-01-01", periods=300), "close": x}) for n, x in
                  (("LINE", 50 + 0.2 * t), ("ZIGZAG", 50 + 0.2 * t + wave))], ignore_index=True)
walk = walk.assign(open=walk["close"], high=walk["close"] + 1, low=walk["close"] - 1, volume=1e6)
num = pt.attach_bars(walk[["ticker", "date"]], walk, ["pat_clarity", "pat_slope90", "pat_vol10"])
z = walk.loc[walk["ticker"] == "ZIGZAG", "close"].to_numpy()
last = num.iloc[[299, 599]]
want = np.corrcoef(np.arange(231), z[299 - 21 - 230:299 - 21 + 1])[0, 1] ** 2
check("trend clarity: 1 for a straight line, R squared of price on time without the last month otherwise",
      np.allclose(last["pat_clarity"], [1, want], atol=1e-4), str((last["pat_clarity"].tolist(), want)))
m, fit = np.polyfit(np.arange(90), np.log(z[-90:]), 1)[0], np.corrcoef(np.arange(90), np.log(z[-90:]))[0, 1] ** 2
check("Clenow's score is the yearly slope times the fit", np.isclose(last["pat_slope90"].iloc[1], (np.exp(m * 252) - 1) * fit, atol=1e-4))
check("ten-day volatility", np.isclose(last["pat_vol10"].iloc[1], np.diff(np.log(z[-11:])).std(ddof=1), atol=1e-5))

print("as strategies")
fams = {n: f for n, f in sf.F.items() if n.startswith("pat_")}
check("one family per pattern", set(fams) == {"pat_" + n for n in pt.P})
objs = [o for n in fams for o in sf.build_objects(n, 8)]
reads = {c for o in objs for c in storage.columns_read([o["genome"]])}
known = set(cols) | set(FEATURE_COLS) | {"close"}
check("every rule reads columns that exist", reads <= known, str(reads - known))
check("every rule has a price stop and a day limit", all(o["genome"]["risk"]["stop_atr_multiple"] > 0 and o["genome"]["risk"]["max_hold_days"] > 0 for o in objs))
check("no two strategies share a key", len({o["strategy_key"] for o in objs}) == len(objs))

print("the wiring")
g = pt.genome("candle_hammer", 5)
check("the shared loader is asked for a pattern rule", storage.needs_panel(g) and storage.needs_panel(json.dumps(g)))
check("a pattern rule still counts as reading prices only", second_market.price_only(g))
check("a rule on earnings does not", not second_market.price_only(sf.G(sf.gt(sf.col("sue"), sf.k(1)), None, 2.5, 5)))
frame = late_rows.assign(close=50.0)
try:
    gn.evaluate(g["entry"], frame)
    check("a missing pattern column stops the run", False)
except KeyError:
    check("a missing pattern column stops the run", True)
frame.index = frame.index[::-1]                                                  # the shared frame's index is not in order
storage.ensure_own(conn, frame, [g])
check("ensure_own writes the column into the shared frame", frame["pat_candle_hammer"].to_numpy().tolist() == got["pat_candle_hammer"].tolist())
storage.ensure_own(None, frame, [g])                                             # nothing missing: no database needed
check("ensure_own is quiet when nothing is missing", True)

print("\n  ALL PASS" if not FAILS else f"\n  {len(FAILS)} FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
