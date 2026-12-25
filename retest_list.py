"""
Stage AQ1: the list of everything to test again (owner 2026-12-24: "ensure all of the existing testing and conclusions are
retested again on the new and improved data set"). config/retest.yaml says what each test claimed, what it read and how it
is redone; this checks that no registered experiment, report or finding is missing, works out which inputs have changed
since each one ran, and writes docs/RETEST_LIST.md. It runs no test.

    ./venv/bin/python retest_list.py              # what is missing (reads the registry from the database, else the backup)
    ./venv/bin/python retest_list.py --write
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import gzip
import re
import sqlite3
import subprocess
import sys
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent
HOW = {"redo": "test again", "look": "check the code only; its one look is spent", "running": "let it finish",
       "record": "a record, nothing to redo", "fixed": "check the repair still holds"}


def registry(db: str | None = None) -> tuple:
    """([(id, version, status, completed)], where it was read): the live database when it is here, else the nightly backup."""
    q = "SELECT experiment_id, version, status, substr(completed_at,1,10) FROM experiment_registry ORDER BY registered_at, version"
    if db and Path(db).exists():
        c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        if c.execute("SELECT 1 FROM sqlite_master WHERE name='experiment_registry'").fetchone():
            return c.execute(q).fetchall(), "the database"
    c, buf, on = sqlite3.connect(":memory:"), "", False
    path = ROOT / "backups/forward.sql.gz"
    if not path.exists():
        return [], "nowhere"
    made = ""
    with gzip.open(path, "rt", errors="replace") as f:
        for line in f:
            made = made or (line[11:21] if line.startswith("-- created ") else "")
            if not on and re.match(r'(CREATE TABLE|INSERT INTO) "?experiment_registry"?\b', line):
                on, buf = True, ""
            if on:
                buf += line
                if sqlite3.complete_statement(buf):
                    c.execute(buf)
                    on = False
    return c.execute(q).fetchall(), f"the backup of {made}"


def spec() -> dict:
    return yaml.safe_load((ROOT / "config/retest.yaml").read_text())


def headings() -> list:
    return re.findall(r"^## (.+)$", (ROOT / "docs/FINDINGS.md").read_text(), re.M)


def problems(reg: list, s: dict) -> list:
    out = [f"experiment {i} is registered but not on the list" for i in sorted({r[0] for r in reg} - set(s["experiments"]))]
    git = subprocess.run(["git", "ls-files", "reports/*.md"], cwd=ROOT, capture_output=True, text=True).stdout.split()
    reports = {Path(f).name for f in git}                       # the nightly ones are not versioned
    out += [f"report {r} is not on the list" for r in sorted(reports - set(s["reports"]))]
    out += [f"finding '{h[:50]}' is not on the list" for h in headings() if not any(h.startswith(k) for k in s["findings"])]
    out += [f"finding '{k}' has no heading" for k in s["findings"] if not any(h.startswith(k) for h in headings())]
    for r, v in s["reports"].items():
        for e in ([v] if isinstance(v, str) else v if isinstance(v, list) else []):
            if e not in s["experiments"]:
                out.append(f"report {r} names an unknown experiment {e}")
    for kind in ("experiments", "reports", "findings"):
        for k, v in s[kind].items():
            if isinstance(v, dict) and v["how"] not in HOW:
                out.append(f"{k}: unknown way '{v['how']}'")
    return out


def changed(reads: list, run: str | None, s: dict) -> str:
    """Which inputs are not what the test read: already changed since it ran, or to be changed by Stages AO and AP."""
    now = [f"{k} since {c['date']}" for k, c in s["changes"].items() if k in reads and run and run < c["date"]]
    then = [k for k in s["planned"] if k in reads]
    return "; ".join(now + [f"{k} to come" for k in then]) or "no"


def render(reg: list, where: str, s: dict) -> str:
    last = {}
    for i, ver, status, done in reg:
        last[i] = (ver, status, done)
    L = ["# Everything to test again (Stage AQ1)", "", f"Made by `retest_list.py --write` from `config/retest.yaml`; registry read from {where}. "
         "Rules for the retests: `docs/EXTERNAL_DATA.md`. No retest has been run.", "",
         "**Inputs already changed**, whatever the new sources add:", ""]
    L += [f"- `{k}`, {c['date']}: {c['what']}. A test that ran before that day read the old values." for k, c in s["changes"].items()]
    L += ["", "**Inputs still to change:**", ""] + [f"- `{k}`: {v}" for k, v in s["planned"].items()]
    n = Counter(v["how"] for v in s["experiments"].values())
    L += ["", "Order: the tests behind the real-money slots first (`published_basket_v1`, `nasdaq_turning_points_v1`, `ghm_cash_v1`, "
          "`slot_stops_wide_v1`, `entry_time_v1`, `stress_battery_v1`, `second_market_v1`), then `regime_map_v1`, then the rest.", "",
          "## Registered experiments", "", ", ".join(f"{HOW[k]}: {v}" for k, v in n.items()) + ".", "",
          "| Experiment | Version, state | It said | Reads | Inputs changed | Now | New result |", "|---|---|---|---|---|---|---|"]
    for k, v in s["experiments"].items():
        ver, status, done = last.get(k, (None, "after the backup", None))
        run = done or ("2026-12-25" if k not in last else None)
        L.append(f"| `{k}` | {f'v{ver}, {status.lower()} {done or chr(32)}'.strip() if ver else status} | {v['said']} | {', '.join(v['reads'])} | "
                 f"{changed(v['reads'], run, s)} | {HOW[v['how']]}{'. ' + v['note'] if v.get('note') else ''} | |")
    L += ["", "## Reports and studies without an experiment of their own", "",
          "| Report | Run | Reads | Inputs changed | Now | New result |", "|---|---|---|---|---|---|"]
    L += [f"| `{k}` | {v['run']} | {', '.join(v['reads'])} | {changed(v['reads'], v['run'], s)} | {HOW[v['how']]}{'. ' + v['note'] if v.get('note') else ''} | |"
          for k, v in s["reports"].items() if isinstance(v, dict)]
    L += ["", "The other reports are the results of experiments above: " + ", ".join(
        f"`{k}`" for k, v in s["reports"].items() if not isinstance(v, dict)) + ".", "", "## Findings (`docs/FINDINGS.md`)", "",
        "| Finding | Date | Reads | Inputs changed | Now | New result |", "|---|---|---|---|---|---|"]
    L += [f"| {k} | {v['run']} | {', '.join(v['reads'])} | {changed(v['reads'], v['run'], s)} | {HOW[v['how']]}{'. ' + v['note'] if v.get('note') else ''} | |"
          for k, v in s["findings"].items()]
    return "\n".join(L) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    from universe import load_config
    reg, where = registry(load_config()["database"]["market_data_path"])
    s = spec()
    bad = problems(reg, s)
    for b in bad:
        print("  " + b)
    print(f"  {len({r[0] for r in reg})} registered experiments in {where}; {len(s['experiments'])} on the list; "
          f"{sum(isinstance(v, dict) for v in s['reports'].values())} other studies; {len(s['findings'])} findings")
    if a.write and not bad:
        (ROOT / "docs/RETEST_LIST.md").write_text(render(reg, where, s))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
