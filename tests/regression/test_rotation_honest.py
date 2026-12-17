"""The honest record (team review 2026-12-16, P2.1), in shadow beside the profit rotation. Pinned: open positions count,
valued at the latest close less the fund's own trade cost (a take-profit rule that closes winners and keeps losers no
longer looks good); >= 20 independent entry dates; the t must beat luck among every candidate; a qualifier correlated
above the cap with a better one is skipped; it writes its own table and never a slot assignment."""
import runtime  # noqa: F401
import sqlite3
from datetime import date, timedelta

import profit_rotation as pr
import slots

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok: FAILS.append(name)

c = sqlite3.connect(":memory:")
c.row_factory = sqlite3.Row
c.executescript("""
CREATE TABLE paper_runs (run_id TEXT, name TEXT, status TEXT, label TEXT, family TEXT);
CREATE TABLE paper_trades_restated (version TEXT, run_id TEXT, ticker TEXT, entry_date TEXT, net_pct REAL, cost_pct REAL,
                                    net_usd REAL);
CREATE TABLE paper_positions (run_id TEXT, ticker TEXT, entry_date TEXT, entry_price REAL, shares REAL, stop_price REAL,
                              days_held INTEGER, fill_basis TEXT, fill_date TEXT);
CREATE TABLE prices (ticker TEXT, date TEXT, open REAL, close REAL);
CREATE TABLE paper_equity (run_id TEXT, date TEXT, equity_usd REAL);
""")
D = [(date(2026, 10, 1) + timedelta(days=i)).isoformat() for i in range(40)]
for d in D:
    c.execute("INSERT INTO prices VALUES ('LOS', ?, 10, 10)", (d,))
c.execute("INSERT INTO prices VALUES ('LOS', '2026-12-16', 5, 5)")             # the open losers are down 50%
import random
random.seed(1)
for rid in ("win", "twin", "tp", "few", "noise"):
    c.execute("INSERT INTO paper_runs VALUES (?, ?, 'open', ?, 'f')", (rid, rid, rid))
for i, d in enumerate(D):
    for rid, v in (("win", 2.0 + 0.1 * (i % 3)), ("twin", 2.0 + 0.1 * (i % 3)), ("noise", random.gauss(0, 3))):
        c.execute("INSERT INTO paper_trades_restated VALUES ('v2_next_open', ?, 'X', ?, ?, 0.2, 1)", (rid, d, v))
    c.execute("INSERT INTO paper_trades_restated VALUES ('v2_next_open', 'tp', 'X', ?, 3.0, 0.2, 1)", (d,))
    c.execute("INSERT INTO paper_positions VALUES ('tp', 'LOS', ?, 10, 1, 0, 1, NULL, NULL)", (d,))
    for rid in ("win", "twin", "noise"):                      # win and twin move together
        c.execute("INSERT INTO paper_equity VALUES (?, ?, ?)", (rid, d, 100 + i + (i % 4) * (0.5 if rid != "noise" else -1)))
for d in D[:5]:
    c.execute("INSERT INTO paper_trades_restated VALUES ('v2_next_open', 'few', 'X', ?, 9.0, 0.2, 1)", (d,))
c.commit()

cfg = {"profit_rotation": {"enabled": True, "since": "2026-09-28", "slots": [2, 3]}}
hv = pr.honest(c, cfg)
check("closed-only, 'tp' looks good (+3% on every trade); marked with its open losers it does not",
      hv["tp"]["mean"] < 0 and hv["tp"]["open"] == 40 and not hv["tp"]["qualifies"], hv["tp"])
check("open positions carry the fund's own trade cost", abs(hv["tp"]["mean"] - ((3.0 + (-50 - 0.2)) / 2)) < 1e-6,
      hv["tp"]["mean"])
check("5 entry dates is not a record", not hv["few"]["qualifies"] and "entry dates" in hv["few"]["why"])
from forward_stats import luck_threshold
check("the luck bar is for every candidate (5 here)", abs(hv["win"]["bar"] - luck_threshold(5)) < 1e-9)
check("a steady winner qualifies", hv["win"]["qualifies"], hv["win"])
check("noise does not", not hv["noise"]["qualifies"], hv["noise"])

slots.current = lambda conn, cfg: {2: {"strategy_key": "paper:tp"}}
hp = pr.honest_plan(c, cfg)
check("of two correlated qualifiers, one is chosen", [r["key"] for r in hp["chosen"]] in (["paper:win"], ["paper:twin"]),
      [r["key"] for r in hp["chosen"]])
check("the other is marked as skipped for correlation",
      any("correlated" in r["why"] for r in hp["qualifiers"]), [r["why"] for r in hp["qualifiers"]])
check("every holder gets its honest verdict", hp["holders"][0][:2] == (2, "paper:tp")
      and not hp["holders"][0][2]["qualifies"])
c.execute("CREATE TABLE slot_assignments (id INTEGER PRIMARY KEY, slot_id INTEGER)")
pr.record_honest(c, cfg, hp)
check("recorded in rotation_honest", c.execute("SELECT COUNT(*) FROM rotation_honest").fetchone()[0] == 5)
check("and never a slot assignment", c.execute("SELECT COUNT(*) FROM slot_assignments").fetchone()[0] == 0)
check("the report says it changes nothing", "changes nothing" in pr.render_honest(hp))

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
