"""
The research that never stops (Stage AQ7; owner 2026-12-26, docs/ADDENDUM_I_OWNER_DIRECTIVE.md: "Never stop. Always test and
find new ones").

Cron starts this every 15 minutes (services.sh); a lock keeps one running. It works through config.yaml `research:`:

    once_a_day   each step once per UTC day, in the order written: translate new papers and books (DeepSeek, capped), register
                 the library's strategies, open paper funds, refill the test queue, one evolutionary search
    in_turn      for the rest of the time, one after the other and round again: combine parts into new strategies, test the
                 queue, test against dead companies, take each one's single unseen look, refresh the contender list, stress it

Nothing here places an order. New strategies reach real money only through the nightly rotation (profit_rotation.py).

It stays out of the way: nothing starts inside the daily job or market hours (`search.schedule.blocked_utc`), or when it could
not finish before the next block, or without `min_free_gb` of free memory. One heavy job at a time, each under run_bounded.sh and
its own time limit. Every run is a row in research_runs. A step that failed `max_failures` times today waits for tomorrow; a
whole day without one finished step is a line in logs/events.log. `touch data/STOP_LAB` stops it, or `research.enabled: false`.

    ./venv/bin/python research_loop.py --run       # until the next block (cron)
    ./venv/bin/python research_loop.py --report    # what ran, how often, how long
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import datetime as dt
import logging
import os
import shlex
import sqlite3
import subprocess
import sys
import time

import search_gate
from universe import load_config

log = logging.getLogger("research_loop")
DEFAULTS = {"enabled": True, "min_free_gb": 7.0, "max_failures": 3, "quick_seconds": 60, "once_a_day": [], "in_turn": []}
STOP_FILE = "data/STOP_LAB"


def settings(cfg: dict) -> dict:
    return {**DEFAULTS, **((cfg or {}).get("research") or {})}


def init(conn) -> None:
    conn.execute("""CREATE TABLE IF NOT EXISTS research_runs (
        id INTEGER PRIMARY KEY AUTOINCREMENT, at TEXT NOT NULL, step TEXT NOT NULL, exit INTEGER, seconds REAL)""")
    conn.commit()


def next_block(cfg: dict, now: dt.datetime) -> dt.datetime | None:
    """`now` when inside a blocked window, else the start of the next one (None: none within three days)."""
    blocks = search_gate._blocks(now, search_gate.settings(cfg))
    if any(a <= now < b for a, b in blocks):
        return now
    return next((a for a, _ in blocks if a > now), None)


def choose(cfg: dict, now: dt.datetime, runs: list) -> tuple:
    """(step or None, why). `runs`: [(at, step, exit)] oldest first. The day's list first, then the turns."""
    s = settings(cfg)
    if not s["enabled"]:
        return None, "research.enabled is false"
    block = next_block(cfg, now)
    left = 1e9 if block is None else (block - now).total_seconds() / 60
    if left <= 0:
        return None, "the daily job or market hours"
    today = [(name, code) for at, name, code in runs if at[:10] == now.date().isoformat()]
    failed = {n: sum(1 for m, c in today if m == n and c != 0) for n, _ in today}
    ok = lambda st: float(st["minutes"]) <= left and failed.get(st["step"], 0) < int(s["max_failures"])
    done = {n for n, c in today if c == 0}
    for st in s["once_a_day"]:
        if st["step"] not in done and ok(st):
            return st, "today's list"
    turns = s["in_turn"]
    names = [st["step"] for st in turns]
    last = next((names.index(n) for _, n, _ in reversed(runs) if n in names), -1)
    for i in range(1, len(turns) + 1):
        st = turns[(last + i) % len(turns)]
        if ok(st):
            return st, "its turn"
    return None, f"nothing fits in the {left:.0f} minutes before the next block" if left < 1e9 else "nothing left to run"


def free_gb() -> float:
    with open("/proc/meminfo") as f:
        return next(int(x.split()[1]) for x in f if x.startswith("MemAvailable")) / 1048576


def command(step: dict) -> list:
    """The step's command line, inside its time limit and the memory ceiling."""
    args = shlex.split(step["run"])
    args = ["bash", f"./{args[0]}", *args[1:]] if args[0].endswith(".sh") else ["./venv/bin/python", *args]
    bus = f"{os.environ.get('XDG_RUNTIME_DIR', '')}/bus"
    return ["timeout", "-k", "60", f"{float(step['minutes']):g}m", *(["./run_bounded.sh"] if os.path.exists(bus) else []), *args]


def run_step(step: dict) -> int:
    with open(f"logs/research_{step['step']}.log", "a") as f:
        f.write(f"\n=== {dt.datetime.now(dt.timezone.utc):%F %T} UTC: {step['run']}\n")
        f.flush()
        return subprocess.run(command(step), stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL).returncode


def _runs(conn, now: dt.datetime, days: int = 3) -> list:
    since = (now - dt.timedelta(days=days)).isoformat(timespec="seconds")
    return [tuple(r) for r in conn.execute("SELECT at, step, exit FROM research_runs WHERE at>=? ORDER BY id", (since,))]


def loop(connect, start=run_step, memory=free_gb, clock=lambda: dt.datetime.now(dt.timezone.utc), conf=load_config) -> str:
    """Steps, one after the other, until something says stop. Returns why it stopped; cron starts it again."""
    quick = 0
    while True:
        cfg = conf()                                              # a changed setting counts from the next step
        s = settings(cfg)
        if os.path.exists(STOP_FILE):
            return f"{STOP_FILE} is present"
        conn = connect(cfg)
        init(conn)
        step, why = choose(cfg, clock(), _runs(conn, clock()))
        conn.close()                                              # never held open while a step works
        if step is None:
            return why
        if memory() < float(s["min_free_gb"]):
            return f"{memory():.1f} GB free, {s['min_free_gb']} needed: another heavy job is running"
        if subprocess.run(["pgrep", "-f", "[d]aily.sh"], stdout=subprocess.DEVNULL).returncode == 0:
            return "the daily job is still running"
        at, t0 = clock().isoformat(timespec="seconds"), time.monotonic()
        code, took = start(step), time.monotonic() - t0
        conn = connect(cfg)
        conn.execute("INSERT INTO research_runs (at, step, exit, seconds) VALUES (?,?,?,?)", (at, step["step"], code, round(took, 1)))
        conn.commit()
        conn.close()
        log.info(f"{step['step']}: exit {code}, {took / 60:.1f} minutes ({why})")
        quick = quick + 1 if took < float(s["quick_seconds"]) else 0
        if quick > len(s["in_turn"]) + len(s["once_a_day"]):
            return "every step finished at once: nothing to do for now"


def health(conn, cfg, now: dt.datetime) -> str | None:
    """What is wrong, in one line, or None. Quiet over the first day, and while it is switched off."""
    if not settings(cfg)["enabled"] or os.path.exists(STOP_FILE):
        return None
    first = conn.execute("SELECT MIN(at) FROM research_runs").fetchone()[0]
    day = (now - dt.timedelta(hours=30)).isoformat(timespec="seconds")
    if first is None or first > day or conn.execute("SELECT 1 FROM research_runs WHERE at>? AND exit=0", (day,)).fetchone():
        return None
    return "the strategy research has not finished one step in 30 hours. Check logs/research_loop.log."


def report(conn, days: int = 7) -> str:
    init(conn)
    since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)).isoformat(timespec="seconds")
    L = [f"Research, last {days} days", f"  {'step':<16}{'runs':>6}{'failed':>8}{'hours':>8}  last"]
    for r in conn.execute("SELECT step, COUNT(*), SUM(exit<>0), SUM(seconds)/3600.0, MAX(at) FROM research_runs WHERE at>=? "
                          "GROUP BY 1 ORDER BY 4 DESC", (since,)):
        L.append(f"  {r[0]:<16}{r[1]:>6}{r[2]:>8}{r[3]:>8.1f}  {r[4][:16]}")
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    os.makedirs("logs", exist_ok=True)
    if not os.environ.get("XDG_RUNTIME_DIR"):                     # cron has no session: point at the user's own (as daily.sh)
        os.environ["XDG_RUNTIME_DIR"] = f"/run/user/{os.getuid()}"
    connect = lambda cfg: sqlite3.connect(cfg["database"]["market_data_path"], timeout=120)
    if a.run:
        log.info(f"stopped: {loop(connect)}")
        cfg = load_config()
        conn = connect(cfg)
        wrong = health(conn, cfg, dt.datetime.now(dt.timezone.utc))
        if wrong:
            import notify
            notify.notify("research", wrong)                      # events.log only: a new phone message is the owner's to add
    if a.report or not a.run:
        print(report(connect(load_config())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
