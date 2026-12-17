"""Owner slots judge exits on the daily close, like the paper record that earned them (owner 2026-12-09, "fix this"):
a midday dip below the stop or a spike above the take-profit decides nothing; the close does; a fall of twice the stop
distance still sells at once; ordinary slots keep the live, every-5-minutes check."""
import runtime  # noqa: F401
import json
import sqlite3
from datetime import datetime, timezone

import slot_trader as st

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok: FAILS.append(name)

CFG = {"slots": {"close_basis_exits": True, "emergency_stop_multiple": 2.0,
                 "pinned": [{"slot": 2, "key": "paper:x", "version": 1}]}}
c = sqlite3.connect(":memory:")
c.row_factory = sqlite3.Row
c.execute("CREATE TABLE prices (ticker TEXT, date TEXT, open REAL, high REAL, low REAL, close REAL)")
st.slots.genome_for = lambda conn, k, v: {}                    # no take-profit lookups beyond the stored plan
st._expected_close = lambda conn: conn.execute("SELECT MAX(date) FROM prices").fetchone()[0] or ""   # stored = current
plan = [{"type": "atr", "atr_multiple": 2.0}, {"type": "take_profit", "pct": 5.0}, {"type": "time", "max_hold_days": 20},
        {"type": "strategy"}]
pos = {"slot_id": 2, "strategy_key": "paper:x", "version": 1, "symbol": "AAA", "price": 10.0, "atr": 0.5,
       "at": "2026-12-08T14:35:00+00:00", "stop_plan": plan, "high_since_entry": 10.0}   # stop 9.00, target 10.50
def bar(d, close, high=None):
    c.execute("DELETE FROM prices WHERE ticker IN ('AAA','SPY') AND date=?", (d,))
    c.execute("INSERT INTO prices VALUES ('AAA', ?, ?, ?, ?, ?)", (d, close, high or close, close, close))
    c.execute("INSERT INTO prices VALUES ('SPY', ?, 1, 1, 1, 1)", (d,))

v = st._verdict(c, CFG, 2, pos, 8.80, 10.0, False)
check("entry day, no close stored yet: a midday dip below the stop does not sell", not v["exit"], v)
bar("2026-12-08", 9.40)
v = st._verdict(c, CFG, 2, pos, 8.85, 10.0, False)
check("the close is above the stop: an intraday dip below it decides nothing", not v["exit"], v)
v = st._verdict(c, CFG, 2, pos, 10.80, 10.8, False)
check("an intraday spike above the take-profit decides nothing either", not v["exit"], v)
bar("2026-12-09", 8.95)
v = st._verdict(c, CFG, 2, pos, 9.30, 10.0, False)
check("a CLOSE below the stop sells (at the next pass, i.e. the open)", v["exit"] and v["kind"] == "stop"
      and "2026-12-09 close" in v["reason"] and v["reason"].startswith("stop breached"), v)
bar("2026-12-09", 10.60)
v = st._verdict(c, CFG, 2, pos, 10.20, 10.6, False)
check("a CLOSE above the take-profit sells", v["exit"] and v["kind"] == "take_profit", v)
bar("2026-12-09", 9.50)
v = st._verdict(c, CFG, 2, pos, 7.90, 10.0, False)
check("the safety net: a fall of twice the stop distance (to 8.00) sells at once",
      v["exit"] and v["reason"].startswith("emergency stop"), v)
v = st._verdict(c, CFG, 2, pos, 9.50, 10.0, True)
check("the strategy's own exit signal still sells", v["exit"] and v["kind"] == "strategy", v)

v = st._verdict(c, CFG, 3, {**pos, "slot_id": 3}, 8.85, 10.0, False)
check("an ordinary slot keeps the live check: the intraday dip sells", v["exit"] and v["kind"] == "stop", v)
off = {"slots": {**CFG["slots"], "close_basis_exits": False}}
v = st._verdict(c, off, 2, pos, 8.85, 10.0, False)
check("switch off: owner slots use the live check too", v["exit"], v)

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
