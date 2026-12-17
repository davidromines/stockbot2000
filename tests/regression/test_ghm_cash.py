"""ghm_cash_v1 (team review 2026-12-16, P3.1): the Nasdaq slot's down state in cash instead of the inverse fund. Pinned:
in cash the slot's equity does not move; the bull leg is bought back when the state turns; the verdict needs a higher
CAGR in BOTH periods and no deeper drawdown."""
import runtime  # noqa: F401
import numpy as np

import risk_sweep as rs


class CM:
    def round_trip(self, e, dollar_volume=None, shares=None):
        return 0.0


FAILS = []
def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok: FAILS.append(name)

n = 10
want = np.array([True] * 3 + [False] * 4 + [True] * 3)
o = {"ERX": np.array([100, 101, 102, 103, 104, 105, 106, 107, 108, 109.0]),
     "ERY": np.array([50, 50, 50, 50, 50, 45, 40, 35, 35, 35.0])}             # an open near the last close
c = {"ERX": o["ERX"] + 0.5, "ERY": np.array([50, 50, 50, 50, 45, 40, 35, 35, 35, 35.0])}
atr = {"ERX": np.full(n, 1.0), "ERY": np.full(n, 1.0)}
idx = list(range(n))
psq = rs.pair_with_stop(idx, want, o, c, atr, CM(), 0, None, bear=True)
cash = rs.pair_with_stop(idx, want, o, c, atr, CM(), 0, None, bear=False)
check("the falling inverse leg costs the PSQ variant; cash does not", cash["final"] > psq["final"], (cash, psq))
check("both switch back to the bull leg when the state turns", cash["switches"] == 1 and psq["switches"] == 2,
      (cash["switches"], psq["switches"]))
rows = [{"period": p, "variant": v, "cagr": g, "max_dd": d} for p in rs.PAIR_PERIODS
        for v, g, d in (("psq", 0.10, 0.30), ("cash", 0.12, 0.25))]
check("better CAGR and shallower drawdown in both periods: PASS", rs.ghm_cash_verdict(rows)["passes"])
rows[-1]["max_dd"] = 0.35
check("a deeper drawdown in one period: FAIL", not rs.ghm_cash_verdict(rows)["passes"])

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
