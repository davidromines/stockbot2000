"""accounting.value_fund reconciles a fund whose engine books no costs (2026-12-23: the costs were added to the engine's
curve instead of subtracted, so they counted twice once the fund had closed trades -> a false ACCOUNTING_PROBLEM)."""
import runtime  # noqa: F401
import sqlite3

import accounting

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok: FAILS.append(name)

c = sqlite3.connect(":memory:")
c.row_factory = sqlite3.Row
c.executescript("""
CREATE TABLE value_fund (name TEXT, capital_usd REAL, started_on TEXT, cash_usd REAL);
CREATE TABLE value_fund_equity (name TEXT, date TEXT, equity_usd REAL);
CREATE TABLE value_fund_trades (name TEXT, ticker TEXT, entry_price REAL, shares REAL, opened_on TEXT, net_pnl_usd REAL);
CREATE TABLE value_fund_positions (name TEXT, ticker TEXT, entry_price REAL, shares REAL);
CREATE TABLE prices (ticker TEXT, date TEXT, close REAL);
CREATE TABLE features (ticker TEXT, date TEXT, dollar_volume_20 REAL);
INSERT INTO value_fund VALUES ('vf', 100, '2026-09-01', 0);
INSERT INTO value_fund_trades VALUES ('vf', 'OLD', 10, 5, '2026-09-01', 40);     -- closed: +$40 gross (no costs booked)
INSERT INTO value_fund_positions VALUES ('vf', 'NEW', 14, 10);                 -- bought with the $140 at 14
INSERT INTO prices VALUES ('NEW', '2026-12-22', 14), ('OLD', '2026-09-01', 10);
INSERT INTO features VALUES ('NEW', '2026-12-22', 5e7), ('OLD', '2026-09-01', 5e7);
INSERT INTO value_fund_equity VALUES ('vf', '2026-12-22', 140);
""")
class CM:
    def round_trip(self, notional, dv, shares):
        return 0.01 * notional
r = accounting.value_fund(c, CM())[0]
check("an engine that books no costs reconciles with its ledger once costs are charged on both sides",
      r["recon_status"] == "RECONCILED" and abs(r["recon_diff_usd"]) < 1e-9, (r["recon_status"], r["recon_diff_usd"]))
check("the restated equity carries the costs", abs(r["equity_restated"] - (100 + 40 - 0.5 - 1.4)) < 1e-9, r["equity_restated"])

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
