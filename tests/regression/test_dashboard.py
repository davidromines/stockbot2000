"""build_dashboard: the page shows the slots, the contender list and the paper funds, and says nothing against the owner's directive."""
import runtime  # noqa: F401
import sqlite3

import build_dashboard as bd

FAILS = []


def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + ("" if ok else f"  ({detail})"))
    if not ok:
        FAILS.append(name)


c = sqlite3.connect(":memory:")
c.row_factory = sqlite3.Row
c.executescript("""
CREATE TABLE paper_runs (run_id TEXT, label TEXT, family TEXT, capital_usd REAL, started_on TEXT, status TEXT);
CREATE TABLE paper_equity (run_id TEXT, date TEXT, equity_usd REAL);
CREATE TABLE pair_funds (name TEXT, label TEXT, capital_usd REAL, status TEXT);
CREATE TABLE pair_fund_equity (name TEXT, date TEXT, equity_usd REAL);
CREATE TABLE contenders (rank INT, strategy_key TEXT, name TEXT, family TEXT, history REAL, validation REAL, unseen REAL, paper REAL, why TEXT);
INSERT INTO contenders VALUES (1, 'paper:a', 'Best <one>', 'fam', 0.01, 0.02, 0.03, NULL, 'contender');
""")
c.executemany("INSERT INTO paper_runs VALUES (?,?,'fam',400,'2026-12-01','open')", [(f"r{i}", f"fund {i}") for i in range(bd.SHOWN + 5)])
c.executemany("INSERT INTO paper_equity VALUES (?,'2026-12-24',?)", [(f"r{i}", 380 + i) for i in range(bd.SHOWN + 5)])
d = bd.gather(c, {"slots": {"count": 3}})
page = bd.render(d)
check("the contender list, with names made safe and a missing period shown as missing", "Best &lt;one&gt;" in page and ">—</td></tr>" in page and "+3.00%" in page)
check("only the best paper funds are listed", page.count(">fund ") == bd.SHOWN and "fund 0<" not in page and f"fund {bd.SHOWN + 4}<" in page)
check("slots without a database behind them do not stop the page", d["slots"]["execution_mode"] and "Real money slots" in page)
check("nothing on it argues for idle cash or against testing", not any(x in page for x in ("stay in cash", "idle capital", "DO NOT SEARCH", "SPY")))

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
