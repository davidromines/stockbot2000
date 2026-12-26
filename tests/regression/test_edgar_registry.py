"""The cached form indexes: one downloaded during its quarter is taken again (found 2026-12-26: the third quarter of 2026 stopped on
September 11, so no 13F or 10-K filed after that day was known to exist)."""
import calendar
import os
import tempfile
from pathlib import Path

import runtime  # noqa: F401
import edgar_registry as er

FAILS = []


def check(name, ok, detail=""):
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"  — {detail}" if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


def taken(path, *day):
    t = calendar.timegm((*day, 12, 0, 0))
    os.utime(path, (t, t))
    return path


with tempfile.TemporaryDirectory() as d:
    f = Path(d) / "form.idx"
    check("no file is not complete", not er.complete(f, 2026, 3))
    f.write_text("x" * 5000)
    check("taken during its quarter: not complete", not er.complete(taken(f, 2026, 9, 12), 2026, 3))
    check("taken the day the quarter ended: not complete", not er.complete(taken(f, 2026, 9, 30), 2026, 3))
    check("taken after its quarter: complete", er.complete(taken(f, 2026, 10, 5), 2026, 3))
    check("an old quarter taken today: complete", er.complete(taken(f, 2026, 9, 12), 1994, 1))
    check("the fourth quarter ends with the year", not er.complete(taken(f, 2026, 12, 26), 2026, 4)
          and er.complete(taken(f, 2027, 1, 5), 2026, 4))
    f.write_text("x")
    check("an empty file is not complete", not er.complete(taken(f, 2027, 1, 5), 2026, 3))

print("\n  ALL PASS" if not FAILS else f"\n  {len(FAILS)} FAILED")
raise SystemExit(1 if FAILS else 0)
