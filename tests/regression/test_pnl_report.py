"""The owner's daily and weekly P&L messages: the maths, money moved in or out, holidays, missing days, one send each."""
import runtime  # noqa: F401
import datetime as dt
import sqlite3
import tempfile
from pathlib import Path

import notify
import pnl_report as p

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok: FAILS.append(name)


CFG = {"pnl_report": {"send_at": "06:00", "timezone": "America/Los_Angeles", "cash_move_usd": 5.0, "cash_move_pct": 3.0}}
D = dt.date


def book(equity, trades=(), marks=()):
    c = sqlite3.connect(":memory:")
    c.execute("CREATE TABLE live_equity (at TEXT, session TEXT, equity REAL, buying_power REAL)")
    c.execute("CREATE TABLE slot_trades (id INTEGER PRIMARY KEY, at TEXT, mode TEXT, slot_id INT, strategy_key TEXT, "
              "symbol TEXT, action TEXT, quantity REAL, price REAL, reason TEXT)")
    c.execute("CREATE TABLE slot_marks (id INTEGER PRIMARY KEY, at TEXT, mode TEXT, slot_id INT, symbol TEXT, price REAL)")
    c.executemany("INSERT INTO live_equity VALUES (?,?,?,0)", equity)
    c.executemany("INSERT INTO slot_trades (at, mode, slot_id, strategy_key, symbol, action, quantity, price, reason) "
                  "VALUES (?,'LIVE',?,'s',?,?,?,?,'signal')", trades)
    c.executemany("INSERT INTO slot_marks (at, mode, slot_id, symbol, price) VALUES (?,'LIVE',?,?,?)", marks)
    return c


# Mon 12-14 start $100. Buy 1 AAA at 10 (slot 1). Tue: AAA 11. Wed: AAA 12, buy 1 BBB at 20 (slots 1 and 3), BBB 19.
# Thu: sell AAA at 13. Fri: BBB 18. The week after: Mon-Thu only (12-25 is a holiday).
EQ = [("2026-12-14T15:00", "2026-12-14", 100.0), ("2026-12-14T20:50", "2026-12-14", 100.0),
      ("2026-12-15T15:00", "2026-12-15", 100.4), ("2026-12-15T20:50", "2026-12-15", 101.0),
      ("2026-12-16T20:50", "2026-12-16", 100.0), ("2026-12-17T20:50", "2026-12-17", 101.0),
      ("2026-12-18T20:50", "2026-12-18", 99.0), ("2026-12-19T16:00", "2026-12-19", 98.7),
      ("2026-12-21T20:50", "2026-12-21", 101.0)]
TR = [("2026-12-14T16:00", 1, "AAA", "OPEN", 1, 10), ("2026-12-16T16:00", 1, "BBB", "OPEN", 1, 20),
      ("2026-12-16T16:00", 3, "BBB", "OPEN", 1, 20), ("2026-12-17T16:00", 1, "AAA", "CLOSE", 1, 13)]
MK = [("2026-12-14T20:50", 1, "AAA", 10), ("2026-12-15T20:50", 1, "AAA", 11), ("2026-12-16T20:50", 1, "AAA", 12),
      ("2026-12-16T20:50", 1, "BBB", 19), ("2026-12-16T20:50", 3, "BBB", 19), ("2026-12-18T20:50", 1, "BBB", 18),
      ("2026-12-18T20:50", 3, "BBB", 18), ("2026-12-21T20:50", 1, "BBB", 19), ("2026-12-21T20:50", 3, "BBB", 19)]
c = book(EQ, TR, MK)

r = p.build(c, CFG, "daily", D(2026, 12, 15))
check("the day is the last reading minus the last one before it", round(r["pnl"], 2) == 1.0, r["pnl"])
check("the first day is measured from the first reading", round(p.build(c, CFG, "daily", D(2026, 12, 14))["pnl"], 2) == 0)
r = p.build(c, CFG, "daily", D(2026, 12, 18))
check("a symbol two slots hold is one line, since bought", r["positions"] == [("BBB", -4.0)], r["positions"])
check("running is the latest reading minus the first", round(r["running"], 2) == -1.0, r["running"])
r = p.build(c, CFG, "daily", D(2026, 12, 21))
check("a weekend reading belongs to no session", round(r["pnl"], 2) == 2.0, r["pnl"])
check("days add up to the running total",
      abs(sum(p.build(c, CFG, "daily", D(2026, 12, d))["pnl"] for d in (14, 15, 16, 17, 18, 21)) - r["running"]) < 1e-9)
w = p.build(c, CFG, "weekly", D(2026, 12, 21))
check("the week's change is this week's only", round(w["pnl"], 2) == 2.0 and w["positions"] == [("BBB", 2.0)], w)
w = p.build(c, CFG, "weekly", D(2026, 12, 18))
check("a position bought in the week counts from its price", w["positions"] == [("BBB", -4.0)], w["positions"])

check("the daily text", p.render(p.build(c, CFG, "daily", D(2026, 12, 18))) ==
      "DAILY P&L\n\n\U0001F534 Fri Dec 18: -$2.00\n\n\U0001F534 Since Dec 14: -$1.00\n\n"
      "Positions (since bought)\n\U0001F534 BBB -$4.00", p.render(p.build(c, CFG, "daily", D(2026, 12, 18))))
check("the weekly text", p.render(w).startswith("WEEKLY P&L\n\n\U0001F534 Dec 14 - Dec 18: -$1.00\n\n") and
      "Positions (this week)" in p.render(w), p.render(w))
check("minus sign before the dollar, no minus zero", p.money(-1234.5) == "-$1,234.50" and p.money(-0.001) == "+$0.00")

# A trading day without a reading, and the first one after it.
gap = book([e for e in EQ if e[1] not in ("2026-12-16", "2026-12-17")], TR, MK)
t = p.render(p.build(gap, CFG, "daily", D(2026, 12, 17)))
check("a day without a reading says so and dates the total", "Thu Dec 17: no account reading" in t and
      "(as of Dec 15)" in t, t)
t = p.render(p.build(gap, CFG, "daily", D(2026, 12, 18)))
check("the next report covers the missing days", "Dec 16 - Dec 18: -$2.00" in t, t)
check("no readings at all does not fail", "no account reading" in p.render(p.build(book([]), CFG, "daily", D(2026, 12, 18))))
blank = book(EQ, TR, [m for m in MK if m[2] != "BBB"])
check("a position with no price says so", "BBB no price" in p.render(p.build(blank, CFG, "daily", D(2026, 12, 18))))

# $50 in on Thursday, $20 out on Friday.
moved = book([(a, s, e + (50 if s >= "2026-12-17" else 0) - (20 if s >= "2026-12-18" else 0)) for a, s, e in EQ], TR, MK)
r = p.build(moved, CFG, "daily", D(2026, 12, 17))
check("a deposit is not profit", r["cash"] == 50 and round(r["pnl"], 2) == 1.0, (r["cash"], r["pnl"]))
check("and is shown on its own line", "Money added: $50.00 (not counted as P&L)" in p.render(r), p.render(r))
r = p.build(moved, CFG, "daily", D(2026, 12, 18))
check("a withdrawal is not a loss", r["cash"] == -20 and round(r["pnl"], 2) == -2.0 and "taken out: $20.00" in p.render(r), r)
check("neither moves the running total", round(r["running"], 2) == -1.0, r["running"])
check("the week nets them", p.build(moved, CFG, "weekly", D(2026, 12, 18))["cash"] == 30)
check("a gap the size of a late mark stays in the P&L", all(x["cash"] == 0 for x in p.readings(c, CFG, D(2026, 12, 21))))

# When each report goes out. 06:00 Pacific is 14:00 UTC in winter and 13:00 in summer.
utc = lambda *a: dt.datetime(*a, tzinfo=dt.timezone.utc)
check("before 6 AM Pacific yesterday's is not due", dict(p.due(utc(2026, 12, 23, 13, 45), CFG))["daily"] == D(2026, 12, 21))
check("at 6 AM Pacific it is", dict(p.due(utc(2026, 12, 23, 14, 0), CFG))["daily"] == D(2026, 12, 22))
check("summer time moves with the clock", dict(p.due(utc(2026, 7, 15, 13, 0), CFG))["daily"] == D(2026, 7, 14) and
      dict(p.due(utc(2026, 7, 15, 12, 45), CFG))["daily"] == D(2026, 7, 13))
check("a holiday adds no report", {dict(p.due(utc(2026, 12, d, 15, 0), CFG))["daily"] for d in (25, 26, 27, 28)} ==
      {D(2026, 12, 24)})
check("the weekly is due on Saturday, for the week that ended", dict(p.due(utc(2026, 12, 25, 15, 0), CFG))["weekly"] ==
      D(2026, 12, 18) and dict(p.due(utc(2026, 12, 26, 14, 0), CFG))["weekly"] == D(2026, 12, 24))

# One send each; a refused send is tried again.
notify.SENT = Path(tempfile.mkdtemp()) / "sent.json"
out, up = [], [False]
notify.send = lambda text: (out.append(text), up[0])[1]
sat = utc(2026, 12, 19, 14, 0)
check("a refused send is reported and not recorded", p.send_due(c, CFG, sat) == 2 and not notify.SENT.exists())
up[0] = True
out.clear()
check("the next run sends both", p.send_due(c, CFG, sat) == 0 and [t[:6] for t in out] == ["DAILY ", "WEEKLY"], out)
p.send_due(c, CFG, sat + dt.timedelta(minutes=15))
p.send_due(c, CFG, sat + dt.timedelta(days=1))
check("nothing goes out twice", len(out) == 2, len(out))

raise SystemExit(1 if FAILS else 0)
