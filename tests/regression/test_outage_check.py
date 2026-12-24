"""outage_check.py reports a server outage once the machine is back (2026-12-07): the VM stopped uncleanly on 11-12 and
12-04 and nothing told the owner. Replays both real gaps."""
import runtime  # noqa: F401

import shutil
import sqlite3
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import outage_check as oc

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok: FAILS.append(name)

U = lambda *a: datetime(*a, tzinfo=timezone.utc)
tmp = Path(tempfile.mkdtemp())
try:
    hb = tmp / "heartbeat.json"
    sent = []
    check("first run: stamps, reports nothing", oc.check(U(2026, 12, 4, 15, 45), hb, sent.append, catch_up=lambda now: False) is None and hb.exists())
    check("a minute later: nothing", oc.check(U(2026, 12, 4, 15, 46), hb, sent.append, catch_up=lambda now: False) is None and not sent)

    c = sqlite3.connect(":memory:")
    c.execute("CREATE TABLE system_events (id INTEGER PRIMARY KEY AUTOINCREMENT, at TEXT NOT NULL, kind TEXT NOT NULL, "
              "detail TEXT NOT NULL, severity TEXT NOT NULL DEFAULT 'info')")
    r = oc.check(U(2026, 12, 7, 3, 3), hb, sent.append, conn=c, catch_up=lambda now: False)          # the 12-04 -> 12-07 outage
    check("the 12-04 outage is reported once", r is not None and len(sent) == 1)
    check("it missed Friday's market hours only", r["sessions"] == ["2026-12-04"], r["sessions"])
    check("no weekday nightly run fell inside it (Sat/Sun none, Mon's is at 07:00)", r["daily_runs"] == [], r["daily_runs"])
    check("the message is in Pacific time", "Fri 12-04 7:46 AM PT" in sent[0] and "Sun 12-06 7:03 PM PT" in sent[0], sent[0])
    line = oc.one_line(U(2026, 12, 4, 15, 46), U(2026, 12, 7, 3, 3), r)
    check("the phone gets one line with the cost", "\n" not in line and "2 d 11 h, until Sun Dec 6 7:03 PM Pacific" in line
          and "missed market hours on 1 day, so stops were not checked" in line, line)
    check("recorded in system_events", c.execute("SELECT kind, severity FROM system_events").fetchone() == ("outage", "warning"))
    check("the next minute is quiet again", oc.check(U(2026, 12, 7, 3, 4), hb, sent.append, catch_up=lambda now: False) is None and len(sent) == 1)

    cost = oc.missed(U(2026, 11, 12, 15, 2), U(2026, 11, 18, 3, 7))     # the 11-12 -> 11-18 outage
    check("11-12 outage: four sessions' market hours", cost["sessions"] == ["2026-11-12", "2026-11-13", "2026-11-16",
                                                                          "2026-11-17"], cost["sessions"])
    check("11-12 outage: three nightly runs", cost["daily_runs"] == ["2026-11-13", "2026-11-16", "2026-11-17"],
          cost["daily_runs"])
    check("an overnight gap on a holiday weekend misses no session",
          oc.missed(U(2026, 12, 24, 22, 0), U(2026, 12, 26, 12, 0))["sessions"] == [])
    check("a failed send does not crash the check",
          oc.check(U(2026, 12, 8, 3, 4), hb, lambda body: 1 / 0, catch_up=lambda now: False) is not None)
    # The listing catch-up after an outage: only on a weekday after 07:00 UTC, only when today's snapshot is missing.
    snaps = tmp / "snaps"; snaps.mkdir()
    ran = []
    d = oc.date(2026, 12, 7)
    check("a weekday after 07:00 with no snapshot: recorded now",
          oc.catch_up_listings(U(2026, 12, 7, 10, 0), snaps, lambda: ran.append(1), d) and ran == [1])
    check("before 07:00 UTC: left to the nightly run", not oc.catch_up_listings(U(2026, 12, 7, 6, 0), snaps,
                                                                                 lambda: ran.append(1), d))
    (snaps / "2026-12-07_nasdaqlisted.txt").write_text("x")
    check("today's snapshot already there: nothing to do", not oc.catch_up_listings(U(2026, 12, 7, 10, 0), snaps,
                                                                                     lambda: ran.append(1), d))
    check("a weekend: nothing to do", not oc.catch_up_listings(U(2026, 12, 5, 10, 0), snaps, lambda: ran.append(1),
                                                               oc.date(2026, 12, 5)) and ran == [1])
    hb2 = tmp / "hb2.json"
    oc.check(U(2026, 12, 7, 9, 0), hb2, sent.append, catch_up=lambda now: False)
    r2 = oc.check(U(2026, 12, 7, 10, 0), hb2, sent.append, catch_up=lambda now: True)
    check("the message says when the snapshot was caught up", "recorded now" in r2["text"], r2["text"])
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
