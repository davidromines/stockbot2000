"""
Regression test for signal_decay.py (Phase 6 §20; §30 checklist item "signal
decay analysis works").

Pinned: returns are measured from the NEXT open; a score that
really sorts forward returns is found at every horizon; the verdict is
sign-aware (a top decile that UNDERperforms is "inverted", not "decaying");
a random score is "nonexistent".

Plain script, no pytest — matches the other tests in tests/regression.
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import os
import sqlite3
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import signal_decay as sd

FAILED = []


def check(name, cond, detail=""):
    if cond:
        print(f"  PASS  {name}")
    else:
        print(f"  FAIL  {name}" + (f"  [{detail}]" if detail else ""))
        FAILED.append(name)


def decay_db(sign: float, noise: bool = False):
    """40 tickers over 120 sessions; each ticker drifts; score = its drift (or noise)."""
    rng = np.random.default_rng(3)
    c = sqlite3.connect(":memory:")
    c.execute("CREATE TABLE oos_predictions (ticker TEXT, date TEXT, fold TEXT, score REAL, label INTEGER)")
    c.execute("CREATE TABLE prices (ticker TEXT, date TEXT, open REAL)")
    days = pd.bdate_range("2020-01-01", periods=120).strftime("%Y-%m-%d")
    for k in range(40):
        drift = (k - 20) / 2000
        px = 100 * np.cumprod(1 + drift + rng.normal(0, 0.002, len(days)))
        for i, d in enumerate(days):
            c.execute("INSERT INTO prices VALUES (?,?,?)", (f"T{k}", d, float(px[i])))
            if i < 90:
                s = rng.uniform() if noise else 0.5 + sign * drift * 10
                c.execute("INSERT INTO oos_predictions VALUES (?,?,'f',?,0)", (f"T{k}", d, float(s)))
    return c


def decay_tests():
    r = sd.measure(decay_db(+1), sample=None)
    check("a score that sorts returns: positive at every horizon", r["verdict"].startswith("persistent"), r["verdict"])
    h1 = r["horizons"][1]
    check("spread measured from the next open (top > bottom)", h1["top_mean"] > h1["bottom_mean"], h1)
    r = sd.measure(decay_db(-1), sample=None)
    check("an inverted score is reported as inverted, not decaying", r["verdict"].startswith("inverted"), r["verdict"])
    r = sd.measure(decay_db(+1, noise=True), sample=None)
    check("a random score is nonexistent", r["verdict"].startswith("nonexistent"), r["verdict"])


def main():
    decay_tests()
    print(f"\n  {'ALL PASS' if not FAILED else str(len(FAILED)) + ' FAILED'}")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
