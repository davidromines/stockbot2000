"""entry_time_v1 (market review 2026-12-23 #7): each live fill against the 10:00 ET price the same morning."""
import runtime  # noqa: F401
import sqlite3

import risk_sweep as rs

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok: FAILS.append(name)

c = sqlite3.connect(":memory:")
c.execute("CREATE TABLE orders (symbol TEXT, side TEXT, created_at TEXT, avg_fill_price REAL, mode TEXT, state TEXT)")
c.execute("CREATE TABLE minute_bars (ticker TEXT, ts TEXT, open REAL, high REAL, low REAL, close REAL, volume REAL)")
for i, d in enumerate(("2026-11-02", "2026-11-03", "2026-11-04", "2026-11-05")):
    c.execute("INSERT INTO orders VALUES ('AAA', 'BUY', ?, 101, 'LIVE', 'FILLED')", (f"{d}T14:35:00+00:00",))
    c.execute("INSERT INTO minute_bars VALUES ('AAA', ?, 100, 100, 100, 100, 1)", (f"{d} 10:00",))
    c.execute("INSERT INTO orders VALUES ('AAA', 'SELL', ?, 99, 'LIVE', 'FILLED')", (f"{d}T14:36:00+00:00",))
c.execute("INSERT INTO orders VALUES ('BBB', 'BUY', '2026-11-02T14:35:00+00:00', 50, 'LIVE', 'FILLED')")   # no bars: skipped
c.commit()
r = rs.entry_time_run(c)
check("buys: saving = (fill - 10:00 price) / fill, ~+0.99% each", r["BUY"]["n"] == 4 and abs(r["BUY"]["mean"] - 1 / 101) < 1e-9, r)
check("sells: (10:00 price - fill) / fill", r["SELL"]["n"] == 4 and abs(r["SELL"]["mean"] - 1 / 99) < 1e-9)
check("under 100 buys never passes", r["passes"] is False)

from datetime import datetime
from zoneinfo import ZoneInfo
import slot_trader as st
ny = ZoneInfo("America/New_York")
C = {"slots": {"entry_timing": {"delay_all": True, "delay_until": "10:00"}}}
check("delay_all: buys wait before 10:00 ET on every session",
      st.entry_wait(C, datetime(2026, 12, 23, 9, 36, tzinfo=ny)) and st.entry_wait(C, datetime(2026, 12, 24, 9, 59, tzinfo=ny)))
check("...and go from 10:00", st.entry_wait(C, datetime(2026, 12, 23, 10, 0, tzinfo=ny)) is None)
check("off: no wait", st.entry_wait({"slots": {"entry_timing": {"delay_until": "10:00"}}},
                                    datetime(2026, 12, 23, 9, 36, tzinfo=ny)) is None)

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
