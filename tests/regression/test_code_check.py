"""Stage AE6: no unused imports, no undefined names, and no SQL value written into the text of a query.

An import kept for its side effect says so with `# noqa: F401`. In SQL, table and column names may come from the code;
a value goes in as a `?` parameter, or is a module constant (ALL_CAPS) or a plain number.
"""
import ast
import re
import subprocess
from pathlib import Path

from pyflakes import checker, messages

# Text that never reaches our database with parameters: (file, expression) -> why.
ALLOWED = {
    ("options_data.py", "date"): "DoltHub's web API takes one text and no parameters; read only, values from our own code",
    ("options_data.py", "symbol"): "same",
    ("options_data.py", "after"): "same",
    ("backup.py", "','.join((_sql_value(v) for v in row))"): "writes the dump file, each value quoted by _sql_value",
}
ROOT = Path(__file__).resolve().parents[2]
SQL = re.compile(r"^\s*(SELECT|INSERT|UPDATE|DELETE|REPLACE|WITH|WHERE|AND|OR)\b|\b(SELECT\b.*\bFROM|INSERT (OR \w+ )?INTO|DELETE FROM|"
                 r"UPDATE\b.*\bSET|WHERE)\b", re.S)
VALUE = re.compile(r"(=|<|>|\bLIKE|\bLIMIT|\bOFFSET|\bBETWEEN|\bTHEN|\bELSE|\bIN\s*\(|\bVALUES\s*\()\s*$", re.I)
BETWEEN = re.compile(r"\bBETWEEN\s+\S+\s+AND\s*$", re.I)


def imports(src: str, name: str = "x.py") -> list[str]:
    """Unused imports, names imported twice and undefined names."""
    lines, out = src.splitlines(), []
    for m in checker.Checker(ast.parse(src), name).messages:
        if not isinstance(m, (messages.UnusedImport, messages.RedefinedWhileUnused, messages.UndefinedName)):
            continue
        if re.search(r"# noqa(?!:)|# noqa:[^#]*F401", lines[m.lineno - 1]):
            continue
        out.append(f"{name}:{m.lineno} {m.message % m.message_args}")
    return out


def _parts(node) -> list | None:
    """A string built from pieces, as text and expressions in order; None when it is not one."""
    if isinstance(node, ast.JoinedStr):
        out = []
        for v in node.values:
            out += [v.value] if isinstance(v, ast.Constant) else [v.value]
        return out
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return [node.value]
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        a, b = _parts(node.left), _parts(node.right)
        if a is None and b is None:
            return None
        return (a if a is not None else [node.left]) + (b if b is not None else [node.right])
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mod):
        args = node.right.elts if isinstance(node.right, ast.Tuple) else [node.right]
        return _filled(node.left, r"%[sdrf]", args)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "format":
        return _filled(node.func.value, r"\{[^{}]*\}", node.args + [k.value for k in node.keywords])
    return None


def _filled(text, hole: str, args: list) -> list | None:
    """'... %s ...' % args and '... {} ...'.format(args), as the same pieces."""
    if not (isinstance(text, ast.Constant) and isinstance(text.value, str)):
        return None
    pieces = re.split(hole, text.value)
    if len(pieces) != len(args) + 1:              # not one argument a hole: every hole is suspect
        args = [ast.Name(id="value", lineno=text.lineno)] * (len(pieces) - 1)
    return [x for pair in zip(pieces, args) for x in pair] + pieces[-1:]


def _safe(e, marks: set[str]) -> bool:
    """A placeholder, a constant of the code or a number."""
    if any(isinstance(n, ast.Constant) and isinstance(n.value, str) and "?" in n.value for n in ast.walk(e)):
        return True
    if isinstance(e, ast.Constant):
        return isinstance(e.value, (int, float))
    if isinstance(e, ast.Call) and isinstance(e.func, ast.Name) and e.func.id in ("int", "float", "len"):
        return True
    name = e.id if isinstance(e, ast.Name) else e.attr if isinstance(e, ast.Attribute) else ""
    return name in marks or bool(name) and name.isupper()


def sql_values(src: str, name: str = "x.py") -> list[str]:
    """Places where a query's text has a value written into it."""
    tree, out = ast.parse(src), []
    marks = set()                                  # names that hold question marks: ph = ",".join("?" * n)
    for n in ast.walk(tree):
        if isinstance(n, ast.Assign) and any(isinstance(c, ast.Constant) and isinstance(c.value, str) and "?" in c.value
                                             for c in ast.walk(n.value)):
            marks |= {t.id for tt in n.targets for t in ast.walk(tt) if isinstance(t, ast.Name)}
    inner = {id(c) for n in ast.walk(tree) if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Add) for c in (n.left, n.right)}
    for n in ast.walk(tree):
        parts = _parts(n) if id(n) not in inner and isinstance(n, (ast.JoinedStr, ast.BinOp, ast.Call)) else None
        if not parts or not SQL.search(" ".join(p for p in parts if isinstance(p, str))):
            continue
        before = ""
        for p in parts:
            if isinstance(p, str):
                before += p
                continue
            quoted = before.count("'") % 2 == 1
            if (quoted or VALUE.search(before) or BETWEEN.search(before)) and not _safe(p, marks):
                out.append(f"{name}:{p.lineno} value in the text of a query: {ast.unparse(p)}")
            before += "x"
    return out


def files() -> list[Path]:
    got = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "*.py"], cwd=ROOT, capture_output=True, text=True)
    return [ROOT / f for f in got.stdout.split()]


def check(name, ok, got=None):
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + ("" if ok else f"  got {got!r}"))
    assert ok, name


if __name__ == "__main__":
    bad = {"quoted": 'c.execute(f"SELECT a FROM t WHERE b=\'{x}\'")', "compared": 'c.execute(f"SELECT a FROM t WHERE b > {x}")',
           "joined with +": 'c.execute("SELECT a FROM t WHERE b=" + x)', "in a list": 'c.execute(f"SELECT a FROM t WHERE b IN ({x})")',
           "filled in with %": 'c.execute("SELECT a FROM t WHERE b=%s" % x)',
           "filled in with format": 'c.execute("SELECT a FROM t WHERE b={}".format(x))',
           "a loose piece": 'w = f"AND b = {x}"', "second of two": 'c.execute(f"SELECT a FROM t WHERE b BETWEEN ? AND {x}")'}
    for k, s in bad.items():
        check(f"found: {k}", len(sql_values(s)) == 1, sql_values(s))
    good = {"table and column names": 'c.execute(f"SELECT {col} FROM {t} WHERE {col} > ?", (x,))',
            "question marks by name": 'ph = ",".join("?" * n)\nc.execute(f"SELECT a FROM t WHERE b IN ({ph})", v)',
            "question marks in place": 'c.execute(f"SELECT a FROM t WHERE b IN ({chr(44).join(\'?\' * n)})", v)',
            "question marks with %": 'c.execute("SELECT %s FROM t WHERE b IN (%s)" % (cols, ",".join("?" * n)), v)',
            "a constant": 'c.execute(f"SELECT a FROM t WHERE b > {FLOOR}")', "not a query": 'print(f"x = {x}")'}
    for k, s in good.items():
        check(f"allowed: {k}", not sql_values(s), sql_values(s))
    check("found: unused import", len(imports("import os\n")) == 1)
    check("found: undefined name", len(imports("def f():\n    return y\n")) == 1)
    check("allowed: import marked F401", not imports("import os  # noqa: F401\n"))
    check("a mark for another rule does not excuse it", len(imports("import os  # noqa: E402\n")) == 1)

    fs = files()
    check("the repository's files are found", len(fs) > 200, len(fs))
    imp = [m for f in fs for m in imports(f.read_text(), str(f.relative_to(ROOT)))]
    sql = [m for f in fs if "tests" not in f.parts for m in sql_values(f.read_text(), str(f.relative_to(ROOT)))]
    sql = [m for m in sql if (m.split(":")[0], m.split("query: ")[1]) not in ALLOWED]
    print("\n".join(imp + sql))
    check("no unused import or undefined name", not imp, len(imp))
    check("no value in the text of a query", not sql, len(sql))
