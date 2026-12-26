"""
Regression tests for research_loop.py (Stage AQ7): the day's list comes first and the turns go round, nothing starts in or
into the daily job and market hours, a failing step gives way, and the loop always ends for a reason cron can see.
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import datetime as dt
import os
import sqlite3
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

import backup
import research_loop as rl
from universe import load_config

FAILS = []


def check(name, ok, detail=""):
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"  [{detail}]" if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


def at(s):
    return dt.datetime.fromisoformat(s).replace(tzinfo=dt.timezone.utc)


def st(name, minutes):
    return {"step": name, "minutes": minutes, "run": f"{name}.py"}


CFG = {"database": {"market_data_path": ""}, "search": {"mode": "ACTIVE"},
       "research": {"once_a_day": [st("read", 30), st("search", 240)], "in_turn": [st("mix", 45), st("test", 120), st("rank", 10)]}}
SAT, MON = "2026-12-26T10:00:00", "2026-12-28T00:30:00"
pick = lambda now, runs=(): (rl.choose(CFG, at(now), list(runs))[0] or {}).get("step")      # noqa: E731

# --- the order ----------------------------------------------------------------------------------------------------------
check("the day's list comes first", pick(SAT) == "read")
check("then the next on the list", pick(SAT, [(SAT, "read", 0)]) == "search")
DONE = [(SAT, "read", 0), (SAT, "search", 0)]
check("then the turns, one after the other and round again",
      [pick(SAT, DONE + [(SAT, x, 0)]) for x in ("read", "mix", "test", "rank")] == ["mix", "test", "rank", "mix"])
check("yesterday's list does not count for today", pick("2026-12-27T00:01:00", DONE) == "read")
check("the turn is remembered across days", pick("2026-12-27T00:01:00", [(SAT, "mix", 0), ("2026-12-27T00:00:30", "read", 0),
                                                                        ("2026-12-27T00:00:40", "search", 0)]) == "test")

# --- the hours ------------------------------------------------------------------------------------------------------------
check("Monday 00:30: the search still fits before the daily job", pick(MON, [(MON, "read", 0)]) == "search")
check("Monday 03:00: it no longer fits, so the turns go on", pick("2026-12-28T03:00:00", [(MON, "read", 0)]) == "mix")
check("Monday 06:00: only what ends by 06:45", pick("2026-12-28T06:00:00", [(MON, "read", 0), (MON, "mix", 0)]) == "rank")
check("Monday 06:40: nothing fits", pick("2026-12-28T06:40:00") is None)
check("nothing in the daily job or market hours", pick("2026-12-28T07:30:00") is None and pick("2026-12-28T15:00:00") is None)
check("Saturday at the same hour: all day", pick("2026-12-26T15:00:00") == "read")

# --- failures -------------------------------------------------------------------------------------------------------------
check("a failed step is tried again", pick(SAT, [(SAT, "read", 1)]) == "read")
check("after three failures it waits for tomorrow", pick(SAT, [(SAT, "read", 1)] * 3) == "search"
      and pick("2026-12-27T10:00:00", [(SAT, "read", 1)] * 3) == "read")
check("switched off: nothing", rl.choose({**CFG, "research": {**CFG["research"], "enabled": False}}, at(SAT), [])[0] is None)

# --- the loop -------------------------------------------------------------------------------------------------------------
work = tempfile.mkdtemp()
os.chdir(work)
os.makedirs("data")
DB = os.path.join(work, "t.db")
connect = lambda cfg: sqlite3.connect(DB)                                                                     # noqa: E731
clock = {"now": at("2026-12-28T04:00:00")}
ran = []


def start(step):                                                       # each step takes its whole limit
    ran.append(step["step"])
    clock["now"] += dt.timedelta(minutes=step["minutes"])
    return 0


args = dict(clock=lambda: clock["now"], conf=lambda: {**CFG, "research": {**CFG["research"], "quick_seconds": 0}})
rl.subprocess = type("S", (), {"run": staticmethod(lambda *a, **k: type("R", (), {"returncode": 1})()), "DEVNULL": None})
why = rl.loop(connect, start=start, memory=lambda: 9.0, **args)
check("it works up to the block and stops", ran[:3] == ["read", "mix", "rank"] and not {"search", "test"} & set(ran)
      and at("2026-12-28T06:35:00") < clock["now"] <= at("2026-12-28T06:45:00") and "before the next block" in why, (ran, why))
rows = sqlite3.connect(DB).execute("SELECT step, exit FROM research_runs ORDER BY id").fetchall()
check("every run is recorded", rows == [(x, 0) for x in ran], rows)
clock["now"], was = at("2026-12-28T09:00:00"), len(ran)
check("another heavy job has the memory: nothing starts", "free" in rl.loop(connect, start=start, memory=lambda: 3.0, **args) and len(ran) == was)
open("data/STOP_LAB", "w").close()
check("the stop file stops it", "STOP_LAB" in rl.loop(connect, start=start, memory=lambda: 9.0, **args) and len(ran) == was)
os.remove("data/STOP_LAB")
clock["now"] = at(SAT)
n = len(ran)
quick = lambda step: ran.append(step["step"]) or 0                                                            # noqa: E731
why = rl.loop(connect, start=quick, memory=lambda: 9.0, clock=lambda: clock["now"], conf=lambda: CFG)
check("when every step has nothing to do it stops instead of spinning", "nothing to do" in why and len(ran) - n <= 7, (why, len(ran) - n))
rl.subprocess.run = staticmethod(lambda *a, **k: type("R", (), {"returncode": 0})())
check("it waits while daily.sh runs", "daily job" in rl.loop(connect, start=start, memory=lambda: 9.0, **args))

# --- the alarm ------------------------------------------------------------------------------------------------------------
def health(runs, now="2026-12-28T10:00:00", cfg=CFG):
    c = sqlite3.connect(":memory:")
    rl.init(c)
    c.executemany("INSERT INTO research_runs (at, step, exit) VALUES (?,?,?)", runs)
    return rl.health(c, cfg, at(now))


check("no alarm on the first day", health([]) is None and health([("2026-12-28T01:00:00+00:00", "mix", 1)]) is None)
check("a day of failures is a problem", "30 hours" in (health([("2026-12-26T01:00:00+00:00", "mix", 0), ("2026-12-28T01:00:00+00:00", "mix", 1)]) or ""))
check("one finished step in the day is enough", health([("2026-12-26T01:00:00+00:00", "mix", 1), ("2026-12-28T01:00:00+00:00", "mix", 0)]) is None)
check("switched off is no alarm", health([("2026-12-26T01:00:00+00:00", "mix", 1)], cfg={**CFG, "research": {"enabled": False}}) is None)

# --- the live settings ----------------------------------------------------------------------------------------------------
os.chdir(ROOT)
live = rl.settings(load_config())
steps = live["once_a_day"] + live["in_turn"]
check("every configured step is a script that exists, with a limit", all(os.path.exists(x["run"].split()[0]) and x["minutes"] > 0 for x in steps))
check("step names are unique", len({x["step"] for x in steps}) == len(steps))
need = {"translate", "library", "search", "combine", "pipeline", "dead_companies", "unseen", "contenders", "battery"}
check("finding, combining, testing and ranking are all in it", need <= {x["step"] for x in steps}, need - {x["step"] for x in steps})
os.environ["XDG_RUNTIME_DIR"] = work
check("a step runs inside its time limit", rl.command(steps[0])[:4] == ["timeout", "-k", "60", f"{steps[0]['minutes']}m"], rl.command(steps[0]))
check("a shell step runs through bash", rl.command({"step": "x", "minutes": 5, "run": "lab_loop.sh --once"})[-3:] == ["bash", "./lab_loop.sh", "--once"])
check("cron starts it under a lock", "flock -n /tmp/stockbot2000_research.lock ./venv/bin/python research_loop.py --run" in open("services.sh").read())
check("no broker, trader or order code in it", not any(w in open("research_loop.py").read() for w in ("import slot_trader", "import execution", "robinhood")))
check("the record is backed up", "research_runs" in backup.TABLES)

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
