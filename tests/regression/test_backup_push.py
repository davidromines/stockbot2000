"""The nightly push (team review 2026-12-16, P1.9): the backup had last left this machine on 12-07. backup.push commits
ONLY the backup paths and pushes them; refuses off main and files GitHub would reject; dump_delisted keeps the prices of
tickers the source no longer serves, one deterministic file per first letter, restorable into a database with prices."""
import runtime  # noqa: F401

import gzip
import os
import shutil
import sqlite3
import subprocess
import tempfile
from pathlib import Path

import backup

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok: FAILS.append(name)

def git(cwd, *a):
    return subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True).stdout.strip()

tmp = Path(tempfile.mkdtemp())
here = os.getcwd()
try:
    # --- delisted prices ------------------------------------------------------------------------------------------
    db = sqlite3.connect(tmp / "src.db")
    db.executescript("""
        CREATE TABLE prices(ticker TEXT, date TEXT, open REAL, high REAL, low REAL, close REAL, volume REAL, source TEXT,
                            PRIMARY KEY(ticker, date)) WITHOUT ROWID;
        CREATE TABLE delistings(symbol TEXT, delisting_date TEXT);
        CREATE TABLE symbols(ticker TEXT, is_active INTEGER);
        INSERT INTO delistings VALUES ('ABC', '2020-01-01'), ('NOPX', '2019-01-01');
        INSERT INTO symbols VALUES ('ADD', 0), ('LIVE', 1), ('BEE', 0);
    """)
    for tk in ("ABC", "ADD", "BEE", "LIVE"):
        db.executemany("INSERT INTO prices VALUES (?,?,1,1,1,1,1,'t')", [(tk, f"2019-0{m}-01") for m in (1, 2, 3)])
    db.commit()
    out = tmp / "delisted"
    res = backup.dump_delisted(db, out)
    check("one file per first letter of a ticker the source no longer serves",
          sorted(p.name for p, _, _ in res) == ["prices_A.sql.gz", "prices_B.sql.gz"], [p.name for p, _, _ in res])
    check("rows: A = ABC + ADD, B = BEE; LIVE (active) and NOPX (no prices) left out",
          [n for _, n, _ in res] == [6, 3], [n for _, n, _ in res])
    res2 = backup.dump_delisted(db, out)
    check("an unchanged letter is byte-identical and left alone", all(st == "unchanged" for _, _, st in res2))
    db.execute("INSERT INTO symbols VALUES ('BOO', 0)")
    db.execute("INSERT INTO prices VALUES ('BOO', '2019-01-01', 1,1,1,1,1,'t')")
    db.commit()
    res3 = {p.name: st for p, _, st in backup.dump_delisted(db, out)}
    check("a new dead ticker rewrites only its letter", res3 == {"prices_A.sql.gz": "unchanged",
                                                                 "prices_B.sql.gz": "written"}, res3)
    live = sqlite3.connect(tmp / "live.db")
    live.execute("CREATE TABLE prices(ticker TEXT, date TEXT, open REAL, high REAL, low REAL, close REAL, volume REAL, "
                 "source TEXT, PRIMARY KEY(ticker, date)) WITHOUT ROWID")
    live.execute("INSERT INTO prices VALUES ('ABC', '2019-01-01', 9,9,9,9,9,'kept')")
    for f in sorted(out.glob("*.sql.gz")):
        with gzip.open(f, "rt") as fh:
            live.executescript(fh.read())
    check("restores into a database that already has prices (INSERT OR IGNORE keeps the existing row)",
          live.execute("SELECT COUNT(*) FROM prices").fetchone()[0] == 10
          and live.execute("SELECT source FROM prices WHERE ticker='ABC' AND date='2019-01-01'").fetchone()[0] == "kept")

    # --- push -----------------------------------------------------------------------------------------------------
    remote, repo = tmp / "remote.git", tmp / "repo"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
    for k, v in (("user.name", "t"), ("user.email", "t@t")):
        git(repo, "config", k, v)
    git(repo, "remote", "add", "origin", str(remote))
    (repo / "code.py").write_text("x = 1\n")
    git(repo, "add", "code.py"); git(repo, "commit", "-q", "-m", "init"); git(repo, "push", "-q", "origin", "main")
    (repo / "backups" / "monthly").mkdir(parents=True)
    (repo / "backups" / "forward.sql.gz").write_bytes(b"f1")
    (repo / "backups" / "monthly" / "m_2026-12.sql.gz").write_bytes(b"m1")
    (repo / "code.py").write_text("x = 2\n")            # someone's work in progress, staged
    git(repo, "add", "code.py")
    os.chdir(repo)
    ok, why = backup.push([Path("backups/forward.sql.gz"), Path("backups/monthly"), Path("backups/delisted")],
                          "2026-12-17")
    check("push: ok", ok, why)
    check("the remote has the backup commit", "Forward backup 2026-12-17" in git(remote, "log", "-1", "--format=%s"))
    check("only backup files were committed",
          git(repo, "show", "--name-only", "--format=", "HEAD").split() == ["backups/forward.sql.gz",
                                                                            "backups/monthly/m_2026-12.sql.gz"])
    check("the staged work in progress stays staged, uncommitted", "code.py" in git(repo, "diff", "--cached",
                                                                                     "--name-only"))
    n = git(repo, "rev-list", "--count", "HEAD")
    ok, why = backup.push([Path("backups/forward.sql.gz"), Path("backups/monthly")], "2026-12-18")
    check("nothing changed: no empty commit, push still ok", ok and git(repo, "rev-list", "--count", "HEAD") == n, why)
    (repo / "backups" / "forward.sql.gz").write_bytes(b"f2" * 100)
    lim = backup.PUSH_LIMIT_MB
    backup.PUSH_LIMIT_MB = 0.0001
    ok, why = backup.push([Path("backups/forward.sql.gz")], "2026-12-19")
    backup.PUSH_LIMIT_MB = lim
    check("a file GitHub would refuse is not committed", not ok and "would refuse" in why
          and git(repo, "rev-list", "--count", "HEAD") == n, why)
    git(repo, "checkout", "-q", "-b", "other")
    ok, why = backup.push([Path("backups/forward.sql.gz")], "2026-12-19")
    check("off main: nothing committed or pushed", not ok and "not main" in why, why)
finally:
    os.chdir(here)
    shutil.rmtree(tmp, ignore_errors=True)

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
