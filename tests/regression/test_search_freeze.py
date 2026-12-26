"""
The evolutionary search's switch. Owner 2026-12-26: it is ACTIVE (it was FROZEN from 2026-09-22). `search.mode: FROZEN` must
still stop lab_loop.sh at once rather than leave it waiting, and `touch data/STOP_LAB` halts it.

Run:  PYTHONPATH=. venv/bin/python tests/regression/test_search_freeze.py
"""
import runtime  # noqa: F401
from pathlib import Path

from universe import load_config

fails = []


def check(name, cond, detail=""):
    print(f"  {'PASS' if cond else 'FAIL'}  {name}" + (f"  — {detail}" if detail and not cond else ""))
    if not cond:
        fails.append(name)


cfg = load_config()
search = cfg.get("search") or {}

check("config declares a search mode", "mode" in search, str(search))
check("mode is one of FROZEN / ACTIVE",
      search.get("mode") in ("FROZEN", "ACTIVE"), str(search.get("mode")))
check("the search is on (owner 2026-12-26: never stop, always test and find new ones)", search.get("mode") == "ACTIVE")

loop = Path("lab_loop.sh").read_text()
check("lab_loop.sh reads the mode", "FROZEN" in loop and "search" in loop)
check("lab_loop.sh EXITS on a frozen mode rather than spinning",
      "FROZEN" in loop and "break" in loop,
      "a sleep loop would hold the CPU the freeze exists to release")

check("STOP_LAB halts it", "STOP_LAB" in loop)
check("--once: one run, and waiting is not a run", loop.count('"${1:-}" = "--once"') >= 3)

print()
print(f"  RESULT: {'PASS' if not fails else 'FAIL — ' + ', '.join(fails)}")
raise SystemExit(0 if not fails else 1)
