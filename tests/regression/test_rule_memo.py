"""
genome.Memo and paper_trading._genome_signals (Stage AE3): sharing the ranks and look-backs that strategies have in
common changes no result. Random rules on a made-up frame, worked out with and without the memo. No database.
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import numpy as np
import pandas as pd

import genome as gn
import paper_trading as pt

FAILED = []


def check(name, cond, detail=""):
    print(("  PASS  " if cond else "  FAIL  ") + name + ("" if cond else f"  [{detail}]"))
    if not cond:
        FAILED.append(name)


def frame() -> pd.DataFrame:
    rng = np.random.default_rng(3)
    df = pd.DataFrame([(t, d) for t in ("AA", "BB", "CC", "DD", "EE") for d in pd.date_range("2026-01-01", periods=60)],
                      columns=["ticker", "date"])
    for c in ("close", "rsi_14", "dollar_volume_20"):
        df[c] = rng.normal(50, 10, len(df))
    df.loc[rng.choice(len(df), 20, replace=False), "rsi_14"] = np.nan
    return df


def rule(rnd) -> dict:
    def value():
        node = {"col": rnd.choice(["close", "rsi_14"])}
        if rnd.random() < 0.6:
            node = {"op": rnd.choice(sorted(gn.TS_TRANSFORMS)), "n": rnd.choice([3, 5]), "args": [node]}
        return {"op": "rank", "args": [node]} if rnd.random() < 0.6 else node
    one = [{"op": rnd.choice(["gt", "lt", "crosses_above", "crosses_below"]), "args": [value(), value()]} for _ in "ab"]
    return {"op": rnd.choice(["and", "or"]), "args": one}


def main():
    df, rnd = frame(), random.Random(5)
    rules = [rule(rnd) for _ in range(150)]
    plain = [gn.evaluate(r, df) for r in rules]
    for size in (64, 2):                                   # 2: entries are dropped and worked out again
        memo = gn.Memo(size)
        check(f"same results with a memo of {size}", all(gn.evaluate(r, df, memo).equals(p) for r, p in zip(rules, plain)))
        check(f"never more than {size} kept", len(memo.got) <= size, len(memo.got))

    newest = (df["date"] == df["date"].max()).to_numpy()
    pt._FRAME.clear()
    pt._FRAME.update(df=df, newest=newest, today=df[newest], memo=gn.Memo(), fires={})
    before, bad, fired = df.copy(), 0, 0
    for a, b, on, off in zip(rules, rules[1:], plain, plain[1:]):
        cands, exits = pt._genome_signals(None, {}, {"entry": a, "exit": b})
        want = df[newest & gn._as_bool(on).to_numpy()].sort_values("dollar_volume_20", ascending=False)
        bad += not (cands.equals(want) and exits == set(df.loc[newest & gn._as_bool(off).to_numpy(), "ticker"]))
        fired += len(cands)
        cands["close"] = -1.0                              # a caller may write into what it is given
    check("paper funds get the same candidates, order and exits", bad == 0 and fired > 0, (bad, fired))
    check("the shared frame is not changed", df.equals(before))
    pt._FRAME.clear()
    print()
    if FAILED:
        print(f"  {len(FAILED)} FAILED")
        return 1
    print("  ALL PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
