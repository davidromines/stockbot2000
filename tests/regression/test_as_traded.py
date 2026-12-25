"""Stage AI1b: prices as traded, rebuilt from split-adjusted prices and the split list.
Run: ./venv/bin/python tests/regression/test_as_traded.py"""
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import runtime  # noqa: E402,F401
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import as_traded as at  # noqa: E402

failed = 0


def check(name, ok, detail=""):
    global failed
    failed += not ok
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"  {detail}" if not ok else ""))


D = [f"2020-01-0{i}" for i in range(1, 7)]
r = at.convert(D, [10, 11, 10, 10, 11, 10], [400, 400, 400, 400, 400, 400], [0, 0, 4, 0, 0, 0])
check("before a 4-for-1 split the price was four times higher", list(r["close"]) == [40, 44, 10, 10, 11, 10], list(r["close"]))
check("...and a quarter of the shares traded", list(r["volume"]) == [100, 100, 400, 400, 400, 400])
r = at.convert(D, [100] * 6, [10] * 6, [0, 0.1, 0, 0, 0.5, 0])
check("two reverse splits multiply", np.allclose(r["close"], [5, 50, 50, 50, 100, 100]), list(r["close"]))
r = at.convert(D, [80, 80, 20, 20, 20, 20], [1] * 6, [0, 0, 4, 0, 0, 0])
check("a split the source did not apply is not applied twice", list(r["close"]) == [80, 80, 20, 20, 20, 20], list(r["close"]))
r = at.convert(D, [10, 10, 10, 10, 10, 10], [1] * 6, [0, 0, 1.1, 0, 0, 0])
check("a small stock dividend counts", np.allclose(r["close"][:2], 11))
r = at.convert(D, [10, 10, 10, 10, 10, 10], [1] * 6, [np.nan] * 6)
check("no splits: unchanged", list(r["close"]) == [10] * 6)

ix = pd.to_datetime(D)
raw = pd.concat({"AAA": pd.DataFrame({"Close": [1.0, 1, 1, np.nan, 1, 1], "Volume": 5.0, "Stock Splits": [0, 2.0, 0, 0, 0, 0]}, index=ix),
                 "BBB": pd.DataFrame({"Close": np.nan, "Volume": np.nan, "Stock Splits": np.nan}, index=ix)}, axis=1)
df = at.from_yahoo(raw, ["AAA", "BBB", "CCC"])
check("missing days and unknown tickers are left out", set(df["ticker"]) == {"AAA"} and len(df) == 5 and df["close"].iloc[0] == 2)
with tempfile.TemporaryDirectory() as t:
    p = Path(t)
    check("nothing held yet", at.held(p) == set() and at.load("2020-01-01", "2020-12-31", p).empty)
    df.to_parquet(p / "part_001.parquet", index=False)
    m = at.matrices(D, ["ZZZ", "AAA"], p)
    check("arrays line up with the dates and stocks asked for", np.isnan(m["close"][:, 0]).all() and np.isnan(m["close"][3, 1])
          and m["close"][0, 1] == 2 and m["split"][1, 1] == 2)
    check("a part is read back by date", at.held(p) == {"AAA"} and len(at.load("2020-01-02", "2020-01-03", p)) == 2)

# --- the floor: 3 stocks, 25 days, one bought day; stock 1 later splits forward, stock 2 later reverse-splits ---
import alpha101 as a  # noqa: E402
T = 25
c = np.tile([10.0, 2.0, 50.0], (T, 1))                                # adjusted
real = np.tile([10.0, 20.0, 1.0], (T, 1))                             # as traded
o = c * np.linspace(1, 2, T)[:, None]
P = a.Panel([str(i) for i in range(T)], ["A", "B", "C"], {"open": o, "high": o, "low": o, "close": c, "volume": o}, c > 5)
e = at.floor_effect(P, real, 5.0, np.ones((T, 3), dtype=bool), T - 1 - 21 + 0, hold=20)
check("the floor's three groups", [e[k]["stocks"] for k in e] == [1, 1, 1] and e["in only as traded"]["stock_days"] == 22, e)
check("...and their next return", abs(e["in on both"]["mean"] - (o[24, 0] / o[4, 0] - 1)) < 1e-9, e)

print("FAILED" if failed else "ok", failed or "")
sys.exit(1 if failed else 0)
