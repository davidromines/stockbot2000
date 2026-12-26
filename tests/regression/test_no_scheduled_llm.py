"""
DeepSeek on a schedule: the research loop's `translate` step alone, at most $0.25 a day (owner 2026-12-26; before that it was
barred from every schedule). No other scheduled job (daily.sh, the cron lines services.sh installs, lab_loop.sh, the loop's other
steps) may call a DeepSeek path: llm_report, orchestrator, ado_ship, knowledge_extract, or knowledge_factory --cycle with
--extract above 0. The cap stops a run and leaves the rest for tomorrow.
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import inspect
import os
import re
import sqlite3
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

import knowledge_extract as ke
import knowledge_factory as kf
import research_loop as rl
from llm import provider as prov
from universe import load_config

FAILED = []


def check(name, cond, detail=""):
    print(("  PASS  " if cond else "  FAIL  ") + name + ("" if cond else f"  [{detail}]"))
    if not cond:
        FAILED.append(name)


s = rl.settings(load_config())
steps = s["once_a_day"] + s["in_turn"]
jobs = {f"research step {st['step']}": st["run"] for st in steps if st["step"] != "translate"}
for script in ("daily.sh", "services.sh", "lab_loop.sh"):
    jobs[script] = "\n".join(l for l in open(os.path.join(ROOT, script)).read().splitlines() if not l.lstrip().startswith("#"))
for name, code in jobs.items():
    used = [bad for bad in ("llm_report.py", "orchestrator.py", "ado_ship.sh", "knowledge_extract.py") if bad in code]
    check(f"{name} calls no DeepSeek path", not used, used)
    for m in re.finditer(r"knowledge_factory\.py[^\n]*", code):
        n = re.search(r"--extract\s+(\d+)", m.group(0))
        check(f"{name}: knowledge cycle passes --extract 0", n is not None and int(n.group(1)) == 0, m.group(0))
paid = [st for st in steps if st["step"] == "translate"]
cap = re.search(r"--max-usd\s+([\d.]+)", paid[0]["run"]) if len(paid) == 1 else None
check("translate runs once a day at most, capped at $0.25", len(paid) == 1 and paid[0] in s["once_a_day"] and cap and float(cap.group(1)) <= 0.25, paid)
check("cycle() defaults to no extraction", inspect.signature(kf.cycle).parameters["extract"].default == 0)

# --- the cap stops a run; what was not reached waits ------------------------------------------------------------------
entries = [{"entry_id": f"e{i}"} for i in range(6)]
ke.pending = lambda conn, limit=50, sources=None: entries[:limit]
ke.store = lambda conn, entry, *a, **k: None


def until(n):
    calls = []
    def compute(provider, entry):
        calls.append(entry["entry_id"])
        if len(calls) > n:
            raise prov.SpendCapReached("daily DeepSeek cap reached")
        return {"machine_translatable": "YES"}, None, None
    return compute


for workers in (1, 2):
    ke.compute = until(2)
    got = ke.run(sqlite3.connect(":memory:"), None, limit=6, workers=workers)
    check(f"{workers} worker(s): the cap ends the run and is not an error", got.get("stopped") and got["errors"] == 0 and got["translated"] <= 2, got)

sys.exit(1 if FAILED else 0)
