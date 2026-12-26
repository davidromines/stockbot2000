"""
ai_calls.py: a case holds only bars up to the decision day and never names the strategy; only today's cases can be answered, once, and
only before the open; a stored call cannot be edited or deleted; results come from the paper trade decided that day, and nothing is
judged before 100 closed trades; no order code reads the calls. In-memory database, made-up prices.
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import datetime as dt
import os
import sqlite3
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

import numpy as np

import ai_calls as ai
import backup
import trading_calendar as tc

FAILS = []


def check(name, ok, detail=""):
    print(f"  {'ok  ' if ok else 'FAIL'}  {name}" + ("" if ok else f"  [{str(detail)[:300]}]"))
    if not ok:
        FAILS.append(name)


C = sqlite3.connect(":memory:")
C.row_factory = sqlite3.Row
C.execute("CREATE TABLE prices (ticker TEXT, date TEXT, open REAL, high REAL, low REAL, close REAL, volume REAL)")
C.execute("CREATE TABLE paper_trades (run_id TEXT, ticker TEXT, entry_date TEXT, pnl_pct REAL)")
FUTURE = dt.date.today() + dt.timedelta(days=30)                         # the day after the last bar has not opened yet
DAYS = [str(d)[:10] for d in tc.sessions(FUTURE - dt.timedelta(days=700), FUTURE)]
rng = np.random.default_rng(3)
for t in ("SPY", "AAA", "BBB", "NEW"):
    n = 100 if t == "NEW" else len(DAYS)
    c = 50 * np.exp(np.cumsum(rng.normal(0.0005, 0.015, n)))
    C.executemany("INSERT INTO prices VALUES (?,?,?,?,?,?,2e6)", [(t, d, x * .995, x * 1.01, x * .985, x) for d, x in zip(DAYS[-n:], c.tolist())])
D = DAYS[-1]

print("THE CASES")
want = [(1, "paper:r1", 1, "AAA", 1), (2, "paper:r2", 1, "AAA", 1), (2, "paper:r2", 1, "BBB", 2), (3, "paper:r3", 1, "NEW", 1)]
text = ai.cases(C, {}, want)
check("one case per symbol; a stock without a year of prices is left out", text.startswith("2 cases") and text.count("## ") == 2 and "NEW" not in text, text[:200])
check("30 bars each, up to the decision day", all(sum(x[:1].isdigit() and len(x.split()) == 9 for x in b.splitlines()) == 30 and b.strip().splitlines()[-1].startswith(D[5:])
                                                  for b in text.split("## ")[1:]))
check("the case does not say which strategy asks", "paper:" not in text and "slot" not in text)
old = ai.case(C, "AAA", DAYS[-40])
C.execute("UPDATE prices SET close=close*3, high=high*3 WHERE ticker='AAA' AND date>?", (DAYS[-40],))
check("later prices change nothing in it", ai.case(C, "AAA", DAYS[-40]) == old)
check("each strategy's wish is kept", C.execute("SELECT COUNT(*) FROM ai_cases").fetchone()[0] == 3)

print("THE ANSWERS")
opens = dt.datetime.combine(dt.date.fromisoformat(str(tc.next_session(dt.date.fromisoformat(D)))[:10]), dt.time(9, 30), ai.NY)
A = {"symbol": "aaa", "call": "buy", "why": "strong\ntrend", "risk": "gap down"}
r = ai.record(C, [A], now=opens)
check("refused once the session is open", r["stored"] == 0 and "opened" in r["refused"][0], r)
r = ai.record(C, [A, {"symbol": "ZZZ", "call": "BUY", "why": "x", "risk": "y"}, {"symbol": "BBB", "call": "SHORT", "why": "x", "risk": "y"},
                  {"symbol": "BBB", "call": "WAIT", "why": "x"}], now=opens - dt.timedelta(minutes=1))
check("only today's cases, only BUY or WAIT, with both lines", r["stored"] == 1 and len(r["refused"]) == 3, r)
ai.record(C, [{**A, "call": "WAIT"}])
row = C.execute("SELECT call, why FROM ai_calls WHERE symbol='AAA'").fetchone()
check("the first answer stands", tuple(row) == ("BUY", "strong trend"), tuple(row))
blocked = 0
for q in ("UPDATE ai_calls SET call='WAIT'", "DELETE FROM ai_calls"):
    try:
        C.execute(q)
    except sqlite3.DatabaseError:
        blocked += 1
check("a call can be neither edited nor deleted", blocked == 2)

print("THE RESULT")
C.executemany("INSERT INTO paper_trades VALUES (?,?,?,?)", [("r1", "AAA", D, 4.0), ("r1", "AAA", DAYS[-30], -9.0), ("r9", "AAA", D, -9.0)])
d = ai.closed(C)
check("only the trade decided that day by a strategy that asked", len(d) == 1 and d.pnl_pct[0] == 4.0, d.to_dict())
check("nothing is judged before 100 closed trades", "Nothing is judged" in ai.report(C) and "points" not in ai.report(C))
for i in range(60):
    for sym, call, x in (("B%02d" % i, "BUY", 2.0), ("W%02d" % i, "WAIT", 0.5)):
        C.execute("INSERT INTO ai_cases VALUES (?,?,1,?,1,1,'')", (D, "paper:r1", sym))
        C.execute("INSERT INTO ai_calls VALUES (?,?,?,'w','r','m','')", (D, sym, call))
        C.execute("INSERT INTO paper_trades VALUES ('r1',?,?,?)", (sym, D, x))
check("then the average BUY less the average WAIT", "difference +1.53 points" in ai.report(C), ai.report(C))
check("both tables are backed up", {"ai_calls", "ai_cases"} <= set(backup.GROUPS["forward"]))
used = subprocess.run(["grep", "-l", "ai_calls", "slot_trader.py", "slots.py", "profit_rotation.py", "contenders.py", "execution.py", "risk_engine.py"],
                      cwd=ROOT, capture_output=True, text=True).stdout.split()
check("no order code reads the calls", used == [], used)

print("\n  ALL PASS" if not FAILS else f"\n  {len(FAILS)} FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
