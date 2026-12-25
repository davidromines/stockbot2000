"""Stages AP1 and AQ1: every module, script, config block and document has one verdict on the outside data; nothing that
trades reads it; every registered experiment, report and finding is on the retest list; the written table is complete."""
import runtime  # noqa: F401
import sys

import data_use as du
import retest_list as rl

FAILS = []


def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


bad = du.problems()
check("every file, config block, document and stage has one verdict that is true (config/data_use.yaml)", not bad, bad[:8])
old = du.tracked
du.tracked = lambda *p: old(*p) + (["brand_new.py"] if "*.py" in p else [])
(du.ROOT / "brand_new.py").write_text("import external_data\n")
try:
    check("a new file without a verdict is caught", any("brand_new.py has no verdict" in b for b in du.problems()))
finally:
    (du.ROOT / "brand_new.py").unlink()
    du.tracked = old
v = du.verdicts("files")
for f in ("slot_trader.py", "slots.py", "ranking.py", "profit_rotation.py", "risk_engine.py", "execution.py"):
    check(f"{f} decides real trades and does not read it", v[f][0]["verdict"] == "no" and not du.TOUCHES.search((du.ROOT / f).read_text()))
page = (du.ROOT / "docs/DATA_USE.md").read_text()
gone = [f for f in v if f"| `{f}` |" not in page]
check("docs/DATA_USE.md names every file (data_use.py --write)", not gone, gone[:8])

reg, where = rl.registry()                                       # the backup: the live database is not a test's business
s = rl.spec()
bad = rl.problems(reg, s)
check("the registry is read from the backup", len(reg) >= 36 and "backup" in where, (len(reg), where))
check("every experiment, report and finding is on the retest list (config/retest.yaml)", not bad, bad[:8])
check("an experiment that is not on the list is caught", any("ghost_v1" in b for b in rl.problems(reg + [("ghost_v1", 1, "COMPLETE", None)], s)))
check("a test from before a repair is marked, one from the day itself is not",
      "prices since" in rl.changed(["prices"], "2026-12-16", s) and rl.changed(["prices"], "2026-12-17", s) == "no")
check("the regime map is marked for its change of source", "fred to come" in rl.changed(["fred"], "2026-12-23", s))
check("tests that spent their one look are never 'test again'", all(s["experiments"][k]["how"] == "look" for k in
                                                               ("sealed_holders_v1", "classifier_timing_dial_v1", "analog_vs_baseline_2026_10")))

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
sys.exit(1 if FAILS else 0)
