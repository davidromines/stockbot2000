"""Live reconciliation leaves out a symbol whose order is in flight (found 2026-10-28: the Runner's RWM sale was sent at
18:34:00 and confirmed at 18:34:06; the 5-minute pass reconciled at 18:34:05, saw the slot log ahead of the account, and
halted trading). Bounded in time, so an order that never resolves cannot hide a real difference for good."""
import runtime  # noqa: F401

import sqlite3
from datetime import datetime, timedelta, timezone

import slot_trader as st

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok: FAILS.append(name)

class Broker:
    def get_positions(self): return {"OVV": {"quantity": 0.3}}

def case(age_min: float, state: str):
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    st.init(c)
    now = datetime.now(timezone.utc)
    for sym, q in (("OVV", 0.3), ("RWM", 0.348208)):
        c.execute("INSERT INTO slot_trades (at, mode, slot_id, strategy_key, version, symbol, action, quantity, price, "
                  "atr, stop_plan, reason, signal_id) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                  ((now - timedelta(hours=1)).isoformat(), "LIVE", 5 if sym == "RWM" else 1,
                   "intraday:twin_etf_runner" if sym == "RWM" else "fx_a", 1, sym, "OPEN", q, 14.3, 1.0, "[]", "t", sym))
    if age_min is not None:
        cols = {r[1]: r for r in c.execute("PRAGMA table_info(orders)")}
        row = {"client_order_id": "x", "signal_id": "x", "session": now.date().isoformat(), "symbol": "RWM",
               "side": "SELL", "asset_type": "equity", "mode": "LIVE", "state": state,
               "created_at": (now - timedelta(minutes=age_min)).isoformat()}
        row = {k: v for k, v in row.items() if k in cols}
        c.execute(f"INSERT INTO orders ({','.join(row)}) VALUES ({','.join('?' * len(row))})", list(row.values()))
    c.commit()
    return st.reconcile(c, Broker(), "LIVE", {})

ok, d = case(0.1, "APPROVED")
check("a sale sent seconds ago (not yet in the log) does not halt", ok, d)
ok, d = case(1, "FILLED")
check("a sale filled a minute ago, before the log records it, does not halt", ok, d)
ok, d = case(10, "SUBMITTED")
check("an order still unresolved after 10 minutes is still left out", ok, d)
ok, d = case(10, "FILLED")
check("a filled order 10 minutes old no longer excuses a difference", not ok and "RWM" in d[0], d)
ok, d = case(60, "SUBMITTED")
check("an order unresolved for an hour no longer hides the symbol", not ok, d)
ok, d = case(None, "")
check("no order at all: the difference halts, as before", not ok and "RWM" in d[0], d)
other = sqlite3.connect(":memory:")
check("no orders table: nothing is in flight", st._in_flight(other, "LIVE") == set())

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
