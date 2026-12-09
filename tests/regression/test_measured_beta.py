"""The book beta cap measures a beta it has not stored (2026-12-09): risk_metrics holds no ETF betas, so every ETF fell
to the 1.5 fallback and the cap refused PSQ, an inverse ETF, as if it raised the book's beta (slot 1 never bought on
12-08). A stored beta still wins; too little history is still unknown."""
import runtime  # noqa: F401
import math
import sqlite3

import slot_trader as st

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok: FAILS.append(name)

c = sqlite3.connect(":memory:")
c.execute("CREATE TABLE prices (ticker TEXT, date TEXT, close REAL)")
c.execute("CREATE TABLE risk_metrics (ticker TEXT, date TEXT, beta REAL)")
spy, inv, lev = 100.0, 100.0, 100.0
for i in range(300):
    r = 0.01 * math.sin(i * 0.7) + 0.002 * math.cos(i * 1.3)         # a wiggly market
    spy *= 1 + r; inv *= 1 - r; lev *= 1 + 2 * r
    d = f"2026-{1 + i // 28:02d}-{1 + i % 28:02d}"
    c.executemany("INSERT INTO prices VALUES (?,?,?)", [("SPY", d, spy), ("INV", d, inv), ("LEV", d, lev)])
for i in range(30):
    c.execute("INSERT INTO prices VALUES ('NEW', ?, ?)", (f"2026-01-{1 + i:02d}", 10 + i))
c.execute("INSERT INTO risk_metrics VALUES ('LEV', '2026-11-01', 1.7)")
c.commit()

st._BETA_CACHE.clear()
check("an inverse ETF measures about -1", abs(st._beta(c, "INV") + 1) < 0.05, st._beta(c, "INV"))
check("a stored beta wins over a measured one", st._beta(c, "LEV") == 1.7)
check("SPY against itself is 1", abs(st._beta(c, "SPY") - 1) < 1e-9)
check("too little history stays unknown", st._beta(c, "NEW") is None)

cfg = {"slots": {"book": {"beta_cap": 1.3, "assume_unknown_beta": 1.5}}}
held = [{"symbol": "LEV", "quantity": 1.0, "price": 12.0, "strategy_key": "paper:x"}]
check("the cap allows an inverse ETF that lowers the book's beta", st.beta_block(c, cfg, held, "INV", 12.5) is None)
check("the cap still refuses a purchase that lifts it", st.beta_block(c, cfg, held, "LEV", 12.5) is not None)

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
