"""
The list of every known kind of trading strategy, and what this system has done about each (Stage AQ9, the owner's
points 2 and 3: "develop every single strategy, do not leave any out").

config/strategy_catalogue.yaml names them by group and says what covers each one. This module looks the coverage up in the
database, adds what no line names (a new factory family, the published factors, the papers), and prints the ones still to
be built. The daily Claude research job works through that last list and adds what it finds in new books and papers.

    ./venv/bin/python catalogue.py             # counts per group and what is still to be built
    ./venv/bin/python catalogue.py --write     # the full list -> reports/strategy_catalogue.md
    ./venv/bin/python catalogue.py --check     # every reference exists (also in the tests)
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import re
import sqlite3
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent
FILE = ROOT / "config" / "strategy_catalogue.yaml"
REPORT = ROOT / "reports" / "strategy_catalogue.md"
OPEN = ("todo", "needs", "cannot")
SAYS = {"made money": "at least one version made money in every period measured", "lost": "tested, every version lost in a period",
        "paper": "judged forward on paper", "ran": "tested once by its own program (report named)",
        "queued": "written, waiting for its test", "todo": "to be built",
        "needs": "needs data we do not hold", "cannot": "cannot be traded in this account"}


def parse(text: str) -> tuple:
    """('refs', [(kind, name), ...]) or (one of OPEN, why)."""
    m = re.match(r"(todo|needs|cannot):\s*(.+)", str(text), re.S)
    if m:
        return m.group(1), m.group(2).strip()
    out = []
    for part in str(text).split():
        kind, _, names = part.partition(":")
        out += [(kind, n) for n in names.split(",") if n]
    return "refs", out


def load(path: Path = FILE) -> dict:
    return {g: dict(e) for g, e in yaml.safe_load(path.read_text()).items()}


def named(cat: dict, kind: str) -> set:
    return {r for e in cat.values() for text in e.values() for k, r in (parse(text)[1] if parse(text)[0] == "refs" else []) if k == kind}


def _families() -> dict:
    import factory_families  # noqa: F401  — registers its families
    import strategy_factory as sf
    return sf.F


def unknown(cat: dict) -> list:
    """References to something that does not exist."""
    import etf_rules
    import metals
    import pair_funds
    from universe import load_config
    fams = _families()
    pairs = {f[0] for f in pair_funds.FUNDS} | set(metals.RULES) | set(load_config()["slots"].get("pair_cash_when_down") or [])
    bad = []
    for group, entries in cat.items():
        for name, text in entries.items():
            how, what = parse(text)
            if how != "refs":
                continue
            if not what:
                bad.append((group, name, text))
            for kind, ref in what:
                report = (ROOT / "reports" / ref).exists() if ref.endswith(".md") else (ROOT / f"{ref}.py").exists()
                ok = {"fx": ref in fams, "etf": ref in etf_rules.RULES, "pair": ref in pairs, "kf": ref.startswith("kf_"),
                      "run": report, "paper": report}.get(kind, False)
                if not ok:
                    bad.append((group, name, f"{kind}:{ref}"))
    return bad


def _table(conn, name: str) -> bool:
    return conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone() is not None


def evidence(conn) -> tuple:
    """({family: [strategies written, tested, made money in every period measured]}, {strategy_key: made money, None if not tested})
    from each strategy's newest result per period. The history and unseen windows and the validation all count."""
    per, by_key = {}, {}
    if not _table(conn, "strategy_meta"):
        return per, by_key
    nets = {}
    for key, ver, phase, net, n in conn.execute(
            "SELECT strategy_key, version, phase, net_usd, trades FROM strategy_metrics WHERE id IN (SELECT MAX(id) FROM strategy_metrics "
            "WHERE phase IN ('backtest', 'validation', 'holdout') GROUP BY strategy_key, version, phase)"):
        if net is not None and (n or 0) > 0:
            nets.setdefault((key, ver), []).append(float(net))
    for fam, key, ver in conn.execute("SELECT family, strategy_key, version FROM strategy_meta"):
        got = nets.get((key, ver))
        made = None if not got else min(got) > 0
        row = per.setdefault(fam, [0, 0, 0])
        row[0] += 1
        row[1] += made is not None
        row[2] += bool(made)
        by_key[key] = made
    return per, by_key


def status(text: str, fams: dict, etf: dict) -> tuple:
    """(status, a few words) of one entry. etf: {rule: made money, None if not tested}."""
    how, what = parse(text)
    if how in OPEN:
        return how, what
    n, kinds = [0, 0, 0], {k for k, _ in what}
    for kind, ref in what:
        if kind in ("fx", "kf"):
            n = [a + b for a, b in zip(n, fams.get(ref, [0, 0, 0]))]
        elif kind == "etf":
            n = [n[0] + 1, n[1] + (etf.get(ref) is not None), n[2] + bool(etf.get(ref))]
    words = f"{n[0]} written, {n[1]} tested, {n[2]} made money in every period" if n[0] else ""
    if n[2]:
        return "made money", words
    if kinds & {"pair", "paper"}:
        return "paper", ", ".join(r for k, r in what if k in ("pair", "paper"))
    if n[1]:
        return "lost", words
    if "run" in kinds:
        return "ran", ", ".join(r for k, r in what if k == "run")
    return "queued", words


def build(conn, cat: dict | None = None) -> list:
    """[(group, name, status, words)] for the whole list, the families no line names included."""
    import etf_rules
    import strategy_objects as so
    cat = cat or load()
    fams, by_key = evidence(conn)
    etf = {n: by_key.get(so.key_for("etf_rotation", etf_rules.params(n))) for n in etf_rules.RULES}
    rows = [(g, name, *status(text, fams, etf)) for g, e in cat.items() for name, text in e.items()]
    seen = named(cat, "fx") | named(cat, "kf")
    # A reproduced paper is stored under its own kf_ family, a factory rule under the family's name.
    for f in sorted((set(_families()) | {f for f in fams if f and not f.startswith("fx_combo")}) - seen):
        rows.append(("Families no line names", f, *status(f"fx:{f}", fams, etf)))
    rows += [("Families no line names", f"ETF rule {r}", *status(f"etf:{r}", fams, etf)) for r in sorted(set(etf_rules.RULES) - named(cat, "etf"))]
    return rows


def published(conn) -> list:
    """[(source, entries, with a rule a program can read, reproduced)] of the papers, factors and code library."""
    if not _table(conn, "knowledge_entries"):
        return []
    done = "(SELECT 1 FROM knowledge_reproductions r WHERE r.entry_id = e.entry_id)" if _table(conn, "knowledge_reproductions") else "(SELECT 1 WHERE 0)"
    return conn.execute(f"SELECT source, COUNT(*), SUM(machine_translatable IN ('YES', 'PARTIAL')), SUM(EXISTS {done}) "
                        "FROM knowledge_entries e GROUP BY source ORDER BY 2 DESC").fetchall()


def render(rows: list, papers: list, full: bool = False) -> str:
    n = {s: sum(1 for r in rows if r[2] == s) for s in SAYS}
    L = ["# Every known kind of trading strategy", "",
         "Made by `catalogue.py --write` from `config/strategy_catalogue.yaml` and the database. One line can stand for many strategies.", "",
         "| status | kinds |", "|---|---|"] + [f"| {SAYS[s]} | {n[s]} |" for s in SAYS] + [f"| **all** | **{len(rows)}** |", ""]
    if papers:
        L += ["| papers, factors and code | entries | with a rule a program can read | tested here |", "|---|---|---|---|"]
        L += [f"| {s} | {a:,} | {b or 0:,} | {c or 0:,} |" for s, a, b, c in papers] + [""]
    L += ["## Still to be built", ""] + [f"- **{name}** ({g}): {w}" for g, name, s, w in rows if s == "todo"] + [""]
    if full:
        for g in dict.fromkeys(r[0] for r in rows):
            L += [f"## {g}", "", "| kind | status | |", "|---|---|---|"]
            L += [f"| {name} | {s} | {w} |" for gg, name, s, w in rows if gg == g] + [""]
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    if a.check:
        bad = unknown(load())
        print("\n".join(f"{g}: {n}: {r} does not exist" for g, n, r in bad) or "every reference exists")
        return 1 if bad else 0
    from universe import load_config
    conn = sqlite3.connect(f"file:{load_config()['database']['market_data_path']}?mode=ro", uri=True, timeout=60)
    rows, papers = build(conn), published(conn)
    if a.write:
        REPORT.write_text(render(rows, papers, full=True) + "\n")
        print(f"{len(rows)} kinds -> {REPORT.relative_to(ROOT)}")
    else:
        print(render(rows, papers))
    return 0


if __name__ == "__main__":
    sys.exit(main())
