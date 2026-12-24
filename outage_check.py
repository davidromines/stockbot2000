"""
Tell the owner when the server was down. Runs every minute from cron (services.sh).

Each run stamps data/heartbeat.json. A run that finds the previous stamp older than `GAP_MIN` minutes knows the machine
(or cron) was not running in between, and sends one Telegram/desktop message saying for how long, in Pacific time, and
what the gap cost: market sessions whose stops went unchecked and nightly runs (07:00 UTC) that did not happen.

Why: the VM stopped uncleanly twice (Thu 11-12 15:02 -> Wed 11-18 03:07 UTC, Fri 12-04 15:46 -> Mon 12-07 03:03 UTC)
and nothing reported either outage, because every alert runs on the VM itself. This cannot alert DURING an outage —
that needs a check from outside the machine — but no outage goes unreported any more once the machine is back.

    ./venv/bin/python outage_check.py            # stamp; report a gap if there was one
    ./venv/bin/python outage_check.py --status   # print the last stamp
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import json
import logging
import sqlite3
import sys
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import trading_calendar as tc

log = logging.getLogger("outage_check")
HEARTBEAT = Path("data/heartbeat.json")
GAP_MIN = 10              # cron runs this every minute; ten silent minutes is not a slow run
NY = ZoneInfo("America/New_York")
PT = ZoneInfo("America/Los_Angeles")
DAILY_UTC = time(7, 0)    # daily.sh cron (weekdays)


def _read(path: Path) -> datetime | None:
    try:
        return datetime.fromisoformat(json.loads(path.read_text())["at"])
    except (OSError, ValueError, KeyError, TypeError):
        return None


def missed(start: datetime, end: datetime) -> dict:
    """What a gap from `start` to `end` (aware datetimes) cost: market sessions it overlapped (any part of
    09:30-16:00 New York on a trading day) and weekday daily runs (07:00 UTC) inside it."""
    sessions, runs = [], []
    d = start.astimezone(NY).date()
    while d <= end.astimezone(NY).date():
        if tc.is_session(d):
            o = datetime.combine(d, time(9, 30), tzinfo=NY)
            c = datetime.combine(d, time(16, 0), tzinfo=NY)
            if start < c and end > o:
                sessions.append(d.isoformat())
        d += timedelta(days=1)
    u = start.astimezone(timezone.utc).date()
    while u <= end.astimezone(timezone.utc).date():
        t = datetime.combine(u, DAILY_UTC, tzinfo=timezone.utc)
        if u.weekday() < 5 and start < t < end:
            runs.append(u.isoformat())
        u += timedelta(days=1)
    return {"sessions": sessions, "daily_runs": runs}


def catch_up_listings(now: datetime, snap_dir: Path = Path("data/symbol_snapshots"), run=None,
                      today: date | None = None) -> bool:
    """After an outage: record today's symbol directory now if the nightly run's slot has passed on a weekday and
    today's snapshot is missing (daily.sh step 1, ~3 s). A missed day's delistings are lost for good, so a machine back
    at 10:00 UTC must not also lose that day. Same date convention as universe.py (the VM's local date)."""
    today = today or date.today()
    if today.weekday() >= 5 or now.astimezone(timezone.utc).time() < DAILY_UTC:
        return False
    if (snap_dir / f"{today.isoformat()}_nasdaqlisted.txt").exists():
        return False
    if run is None:
        import subprocess
        run = lambda: subprocess.run([sys.executable, "universe.py", "--record"], timeout=300, check=False)  # noqa: E731
    try:
        run()
        return True
    except Exception as e:                                       # noqa: BLE001 — the alert still goes out
        log.warning(f"listing catch-up failed: {type(e).__name__}: {e}")
        return False


def _span(td: timedelta) -> str:
    h = int(td.total_seconds() // 3600)
    return f"{h // 24} d {h % 24} h" if h >= 24 else f"{h} h {int(td.total_seconds() // 60) % 60} min"


def message(start: datetime, end: datetime, cost: dict) -> str:
    f = lambda dt: dt.astimezone(PT).strftime("%a %m-%d %-I:%M %p PT")
    lines = [f"The server was offline from {f(start)} to {f(end)} ({_span(end - start)})."]
    if cost["sessions"]:
        lines.append(f"Market hours missed on {len(cost['sessions'])} session(s) ({', '.join(cost['sessions'])}): "
                     "no stops checked, no trades, Runners off.")
    else:
        lines.append("No market hours were missed.")
    if cost["daily_runs"]:
        lines.append(f"Nightly runs missed: {len(cost['daily_runs'])} ({', '.join(cost['daily_runs'])}); "
                     "those days' delisting records are lost.")
    lines.append("Trading resumes on its schedule; the next live pass reconciles the account with Robinhood.")
    return "\n".join(lines)


def one_line(start: datetime, end: datetime, cost: dict) -> str:
    """The same, for the owner's phone; `message` goes to the log."""
    n = len(cost["sessions"])
    return (f"The server was offline for {_span(end - start)}, until {end.astimezone(PT):%a %b %-d %-I:%M %p} Pacific. "
            + (f"It missed market hours on {n} day{'s' if n > 1 else ''}, so stops were not checked." if n
               else "No market hours were missed."))


def check(now: datetime | None = None, path: Path = HEARTBEAT, send=None, conn=None, catch_up=None) -> dict | None:
    """Stamp `path`; return (and send) the outage report when the previous stamp is more than GAP_MIN minutes old.
    `catch_up` (default catch_up_listings) runs once on an outage."""
    now = now or datetime.now(timezone.utc)
    prev = _read(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"at": now.isoformat()}))
    if prev is None or now - prev <= timedelta(minutes=GAP_MIN):
        return None
    cost = missed(prev, now)
    text = message(prev, now, cost)
    if (catch_up or catch_up_listings)(now):
        text += "\nToday's listing snapshot was missing and has been recorded now."
    if send is None:
        import notify
        def send(body):
            notify.notify("server was offline", body)
            notify.problem("server offline", one_line(prev, now, cost))
    try:
        send(text)
    except Exception as e:                                       # noqa: BLE001 — the stamp is already written
        log.warning(f"outage alert not sent: {type(e).__name__}: {e}")
    if conn is not None:
        try:
            conn.execute("INSERT INTO system_events (at, kind, detail, severity) VALUES (?,?,?,'warning')",
                         (now.isoformat(), "outage", json.dumps({"from": prev.isoformat(), "to": now.isoformat(), **cost})))
            conn.commit()
        except sqlite3.Error as e:
            log.warning(f"outage not recorded in system_events: {e}")
    return {"from": prev, "to": now, **cost, "text": text}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Report server outages after the fact.")
    ap.add_argument("--status", action="store_true")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    if a.status:
        print(_read(HEARTBEAT))
        return 0
    conn = None
    try:
        from universe import load_config
        conn = sqlite3.connect(load_config()["database"]["market_data_path"], timeout=30)
        cols = {r[1] for r in conn.execute("PRAGMA table_info(system_events)")}
        if not {"at", "kind", "detail"} <= cols:
            conn = None
    except Exception:                                            # noqa: BLE001 — the alert matters more than the record
        conn = None
    r = check(conn=conn)
    if r:
        print(r["text"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
