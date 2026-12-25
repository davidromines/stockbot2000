"""
Stage AP1: which parts of the system use the outside data (owner 2026-12-24: "ensure all existing systems and files and
scripts and everything actually references the new data"). The verdicts are in config/data_use.yaml; this checks that every
file, nightly stage, config block and document has exactly one, that the ones marked as using it do, and that nothing
which trades reads it, and writes the readable table.

    ./venv/bin/python data_use.py            # what is missing or wrong, and the count per verdict
    ./venv/bin/python data_use.py --write    # docs/DATA_USE.md
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import ast
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent
VERDICTS = ("uses", "connect", "rerun", "no")
TOUCHES = re.compile(r"\b(ext_(series|snapshots|prices|earnings|news)|f13_quarter|cusip_map|filing_phrases|external_data|external_sources|"
                     r"publisher_rates)\b")


def tracked(*patterns) -> list:
    out = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", *patterns], cwd=ROOT, capture_output=True, text=True).stdout.split()
    return sorted(f for f in set(out) if (ROOT / f).exists())


def verdicts(kind: str, name: str = "files") -> dict:
    """{file: group}; a file listed twice keeps a list, which `problems` reports."""
    out: dict = {}
    for g in yaml.safe_load((ROOT / "config/data_use.yaml").read_text())[kind]:
        for f in g[name]:
            out.setdefault(f, []).append(g)
    return out


def stages() -> list:
    """(line, stage, script) for every script daily.sh and services.sh run."""
    out = []
    for f in ("daily.sh", "services.sh"):
        for i, line in enumerate((ROOT / f).read_text().splitlines(), 1):
            if line.lstrip().startswith("#") or not (m := re.search(r"(?:\$PY|/python) (\w+\.py)", line)):
                continue
            label = re.search(r'run "([^"]+)"', line)
            out.append((f"{f}:{i}", label[1] if label else line.strip().split("=")[0][:40], m[1]))
    return out


def problems() -> list:
    out = []
    want = {"files": [f for f in tracked("*.py", "*.sh") if not f.startswith("tests/")],
            "docs": [f.removeprefix("docs/") for f in tracked("docs/*.md", "*.md") if f.count("/") == f.startswith("docs/")],
            "config": list(yaml.safe_load((ROOT / "config.yaml").read_text()))}
    for kind, have in want.items():
        v = verdicts(kind, "keys" if kind == "config" else "files")
        out += [f"{kind}: {f} has no verdict" for f in have if f not in v]
        out += [f"{kind}: {f} is listed but does not exist" for f in v if f not in have]
        for f, gs in v.items():
            if len(gs) > 1:
                out.append(f"{kind}: {f} is listed {len(gs)} times")
            g = gs[0]
            if g["verdict"] not in VERDICTS or not (g.get("why") or g.get("what") and g.get("step")):
                out.append(f"{kind}: {f} needs a known verdict and a reason (or a step and what)")
    v = verdicts("files")
    for f in want["files"]:
        if f in v:
            text = re.sub(r"#.*", "", (ROOT / f).read_text(errors="replace"))
            reads, says = bool(TOUCHES.search(text)) or f == "data_use.py", v[f][0]["verdict"] == "uses"
            if reads and not says and f != "backup.py":
                out.append(f"files: {f} reads the outside data but its verdict is {v[f][0]['verdict']}")
            if says and not reads:
                out.append(f"files: {f} is marked as using it but does not")
    out += [f"{at}: {script} has no verdict" for at, _, script in stages() if script not in v]
    return out


def purpose(f: str) -> str:
    s = (ROOT / f).read_text(errors="replace")
    d = (ast.get_docstring(ast.parse(s)) or "") if f.endswith(".py") else " ".join(x.strip("# ") for x in s.splitlines()[1:3])
    d = re.sub(r"\s+", " ", d).replace("|", "/")
    return re.split(r"(?<=[a-z)])[.:] ", d)[0][:110]


def render() -> str:
    def cell(g: dict) -> str:
        return f"{g['step']}: {g['what']}" if g["verdict"] == "connect" else g["why"]
    L = ["# Who uses the outside data (Stage AP1)", "", "Made by `data_use.py --write` from `config/data_use.yaml`. Do not edit by hand.", ""]
    v = verdicts("files")
    n = Counter(g[0]["verdict"] for g in v.values())
    L += ["| Verdict | Files | Meaning |", "|---|---:|---|"]
    for k, m in zip(VERDICTS, ("reads it now", "is to read it, in the step named", "its result is redone in Stage AQ", "does not need it")):
        L.append(f"| **{k}** | {n[k]} | {m} |")
    for k, title in zip(VERDICTS, ("Uses it now", "To connect", "Results to redo in Stage AQ", "Does not need it")):
        L += ["", f"## {title}", "", "| File | What it is | " + ("Step" if k == "connect" else "Why") + " |", "|---|---|---|"]
        L += [f"| `{f}` | {purpose(f)} | {cell(g[0])} |" for f, g in sorted(v.items()) if g[0]["verdict"] == k]
    L += ["", "## Nightly stages and services", "", "| Where | Stage | Script | Verdict |", "|---|---|---|---|"]
    L += [f"| {at.split(':')[0]} | {label} | `{s}` | {v[s][0]['verdict']} |" for at, label, s in stages()]
    for kind, title, name in (("config", "Config blocks", "keys"), ("docs", "Documents", "files")):
        L += ["", f"## {title}", "", "| Name | Verdict | Why |", "|---|---|---|"]
        L += [f"| `{f}` | {g[0]['verdict']} | {cell(g[0])} |" for f, g in sorted(verdicts(kind, name).items())]
    return "\n".join(L) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    bad = problems()
    for b in bad:
        print("  " + b)
    if a.write and not bad:
        (ROOT / "docs/DATA_USE.md").write_text(render())
    print("  " + ", ".join(f"{k} {n}" for k, n in Counter(g[0]["verdict"] for g in verdicts("files").values()).items()))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
