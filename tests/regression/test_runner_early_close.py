"""The Runner's entry window ends before an early close (found 2026-12-07: on 11-27 the twin Runner sent buys at
13:00-13:01 ET, after the 13:00 close; they filled at the next open and two were held for a week)."""
import runtime  # noqa: F401

from datetime import datetime
from zoneinfo import ZoneInfo

import intraday_runner as ir

FAILS = []
def check(name, ok):
    print(("  PASS  " if ok else "  FAIL  ") + name)
    if not ok: FAILS.append(name)

NY = ZoneInfo("America/New_York")
s = {"entry_start": "09:50", "entry_end": "14:30"}
at = lambda y, mo, d, h, mi: datetime(y, mo, d, h, mi, tzinfo=NY)

# A regular session: unchanged.
check("regular day 09:49 is before the window", not ir.in_window(at(2026, 12, 7, 9, 49), s))
check("regular day 10:00 is inside", ir.in_window(at(2026, 12, 7, 10, 0), s))
check("regular day 14:30 is the last minute", ir.in_window(at(2026, 12, 7, 14, 30), s))
check("regular day 14:31 is outside", not ir.in_window(at(2026, 12, 7, 14, 31), s))
# The day after Thanksgiving (13:00 close): the window ends 90 minutes before the close, like 14:30 on a 16:00 day.
check("11-27 11:30 is still inside", ir.in_window(at(2026, 11, 27, 11, 30), s))
check("11-27 11:31 is outside", not ir.in_window(at(2026, 11, 27, 11, 31), s))
check("11-27 12:57 (the IWM entry) is outside", not ir.in_window(at(2026, 11, 27, 12, 57), s))
check("11-27 13:00 (the SSO/SPY/QLD entries) is outside", not ir.in_window(at(2026, 11, 27, 13, 0), s))
# Christmas Eve on a weekday closes at 13:00 too.
check("12-24 12:00 is outside", not ir.in_window(at(2026, 12, 24, 12, 0), s))
check("12-24 10:30 is inside", ir.in_window(at(2026, 12, 24, 10, 30), s))

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
