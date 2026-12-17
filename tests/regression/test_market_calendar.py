"""quotes.market_open and trading_calendar.session_close (team review 2026-12-16, P1.2): the slot trader trades only
inside an exchange session — no holidays, and not after a 13:00 early close (on 11-27 it sent orders after the close,
which Robinhood filled at the next open)."""
import runtime  # noqa: F401
from datetime import datetime, time
from zoneinfo import ZoneInfo

import intraday_stops as st
import quotes as qt
import trading_calendar as tc

NY = ZoneInfo("America/New_York")
FAILS = []
def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok: FAILS.append(name)

def at(d, hhmm):
    return datetime.fromisoformat(f"{d}T{hhmm}:00").replace(tzinfo=NY)

check("early closes: day after Thanksgiving and Dec 24 at 13:00",
      tc.session_close("2026-11-27") == time(13) and tc.session_close("2026-12-24") == time(13))
check("Jul 3 is an early close only when Jul 4 is a weekday (2025 yes; 2027 Jul 2 no; 2026 Jul 3 is the holiday)",
      tc.session_close("2025-07-03") == time(13) and tc.session_close("2027-07-02") == time(16)
      and tc.session_close("2026-07-03") is None)
check("holidays and weekends are not sessions", tc.session_close("2026-12-25") is None
      and tc.session_close("2026-11-26") is None and tc.session_close("2026-12-19") is None)
check("an ordinary day: open 09:30-15:59, closed at 16:00",
      qt.market_open(at("2026-12-17", "09:30")) and qt.market_open(at("2026-12-17", "15:59"))
      and not qt.market_open(at("2026-12-17", "16:00")) and not qt.market_open(at("2026-12-17", "09:29")))
check("12-24: open at 12:59, closed from 13:00", qt.market_open(at("2026-12-24", "12:59"))
      and not qt.market_open(at("2026-12-24", "13:00")) and not qt.market_open(at("2026-12-24", "14:00")))
check("11-27 at 13:00 (when orders went out in November) is closed", not qt.market_open(at("2026-11-27", "13:00")))
check("Christmas and Thanksgiving are closed all day", not qt.market_open(at("2026-12-25", "11:00"))
      and not qt.market_open(at("2026-11-26", "11:00")))
check("the Intraday Runner reads the same calendar", st.session_close(at("2026-12-24", "10:00").date()) == time(13))

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
