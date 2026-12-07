"""Shares the account holds that no slot bought are reported, never halted on and never silent (2026-12-07): a lost order
or a position the log stopped tracking has no stop (SSO/SPY sat unmanaged 11-30 to 12-07). Once per symbol per week;
a test database never messages the owner."""
import runtime  # noqa: F401

import sqlite3
from datetime import datetime, timezone

import slot_trader as st

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok: FAILS.append(name)

c = sqlite3.connect(":memory:")
c.row_factory = sqlite3.Row
st.init(c)
c.execute("CREATE TABLE IF NOT EXISTS system_events (id INTEGER PRIMARY KEY AUTOINCREMENT, at TEXT NOT NULL, "
          "kind TEXT NOT NULL, detail TEXT NOT NULL, severity TEXT NOT NULL DEFAULT 'info')")
c.execute("INSERT INTO slot_trades (at, mode, slot_id, strategy_key, version, symbol, action, quantity, price, atr, "
          "stop_plan, reason, signal_id) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
          (datetime.now(timezone.utc).isoformat(), "LIVE", 1, "fx_a", 1, "OVV", "OPEN", 0.3, 60.0, 1.0, "[]", "t", "s1"))
c.commit()

class Broker:
    def __init__(self, have): self.have = have
    def get_positions(self): return {s: {"quantity": q} for s, q in self.have.items()}

ok, diffs = st.reconcile(c, Broker({"OVV": 0.3, "CDNS": 0.02}), "LIVE", {})
check("an unknown holding does not halt trading", ok and not diffs, diffs)
ev = [dict(r) for r in c.execute("SELECT kind, detail, severity FROM system_events")]
check("it is recorded as a warning", len(ev) == 1 and ev[0]["kind"] == "unknown_holding" and '"CDNS"' in ev[0]["detail"]
      and ev[0]["severity"] == "warning", ev)
check("the in-memory test database is not production, so nothing was sent", not st._is_production(c))

sent = []
check("reported once per week, not every pass", st._flag_unknown(c, {"CDNS": 0.02}, send=sent.append) == [] and not sent)
new = st._flag_unknown(c, {"CDNS": 0.02, "XYZ": 1.0}, send=sent.append)
check("a new symbol is reported with its quantity", new == ["XYZ"] and len(sent) == 1 and "XYZ 1.000000" in sent[0], sent)
st.reconcile(c, Broker({"OVV": 0.3}), "LIVE", {})
check("matching holdings report nothing", c.execute("SELECT COUNT(*) FROM system_events").fetchone()[0] == 2)
bare = sqlite3.connect(":memory:")
check("no system_events table: no report, no error", st._flag_unknown(bare, {"Q": 1.0}, send=sent.append) == [])

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
