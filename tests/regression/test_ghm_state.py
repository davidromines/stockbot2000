"""erx_momentum.m_ghm_state, the Nasdaq slot's rule from 2026-12-10 (Goulding-Harvey-Mazzoleni states, registered test
nasdaq_turning_points_v1): bearish only when the slow AND fast returns are both down at a month-end close; the state holds
until the next month-end; a mid-month newest bar never decides."""
import runtime  # noqa: F401
import numpy as np
import pandas as pd

import erx_momentum as em
import trading_calendar as tc

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok: FAILS.append(name)

days = [str(d) for d in tc.sessions("2024-01-02", "2026-12-09")]
n = len(days)
up = pd.Series(np.linspace(100, 200, n), index=days)                    # a steady rise
s = em.m_ghm_state(up, 252)
check("a steady rise is bullish once the slow return exists", bool(s.iloc[-1]) and bool(s.iloc[300]))
crash = up.copy()
crash.iloc[-60:] = np.linspace(200, 80, 60)                             # a deep fall over the last 60 sessions
s2 = em.m_ghm_state(crash, 252)
me = [d for d, nx in zip(days, days[1:] + [str(tc.next_session(days[-1]))]) if nx[:7] != d[:7]]
last_me = me[-1] if me[-1] != days[-1] else me[-2]
check("a deep fall: bearish at the month-end when both returns are down", not bool(s2[last_me]), s2[last_me])
check("the state holds through the month (no daily flipping)", len(set(bool(x) for x in s2[last_me:].iloc[1:])) <= 1)
mid = up.copy()
mid.iloc[-1] = 1.0                                                       # a mad newest bar mid-month
check("a mid-month newest bar does not decide", bool(em.m_ghm_state(mid, 252).iloc[-1]) == bool(s.iloc[-1]))
corr = up.copy()
corr.iloc[-25:] = np.linspace(200, 185, 25)                              # a dip: slow still up, fast down = Correction
s3 = em.m_ghm_state(corr, 252)
check("a Correction (slow up, fast down) stays bullish", bool(s3[last_me]), s3[last_me])
check("listed among the switching methods", "ghm_state" in em.METHODS)

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
