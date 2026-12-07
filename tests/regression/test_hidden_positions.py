"""Every open position is monitored and reconciled, not one per slot (found 2026-12-07): on 11-30 three Runner orders
from 11-27 were recorded in slot 5 together (SSO, SPY, QLD); open_positions keeps only the last per slot, so the 15:55
sweep closed QLD and SSO/SPY were held a week with no stop, invisible to reconciliation."""
import runtime  # noqa: F401

import sqlite3
from datetime import datetime, timedelta, timezone

import killswitch as ks
import slot_trader as st
import slots

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok: FAILS.append(name)

c = sqlite3.connect(":memory:")
c.row_factory = sqlite3.Row
st.init(c)
today = datetime.now(timezone.utc).replace(microsecond=0)
old = (today - timedelta(days=7)).isoformat()
now = today.isoformat()
def row(at, slot, key, sym, action, q, px):
    c.execute("INSERT INTO slot_trades (at, mode, slot_id, strategy_key, version, symbol, action, quantity, price, atr, "
              "stop_plan, reason, signal_id) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
              (at, "LIVE", slot, key, 1, sym, action, q, px, 1.0, "[]", "t", f"{sym}{action}{at}"))
row(old, 1, "fx_a", "OVV", "OPEN", 0.3, 60.0)
row(old, 5, "intraday:twin_etf_runner", "SSO", "OPEN", 0.08, 62.0)
row(old, 5, "intraday:twin_etf_runner", "SPY", "OPEN", 0.007, 730.0)
row(old, 5, "intraday:twin_etf_runner", "QLD", "OPEN", 0.04, 120.0)
row(old, 5, "intraday:twin_etf_runner", "QLD", "CLOSE", 0.04, 121.0)
row(now, 3, "intraday:momentum_runner", "NVDA", "OPEN", 0.03, 180.0)
c.commit()

check("the one-per-slot view hides the two Runner positions (the defect)",
      sorted(p["symbol"] for p in st.open_positions(c, "LIVE").values()) == ["NVDA", "OVV"])
mp = sorted((s, p["symbol"]) for s, p in st._monitor_positions(c, {}, "LIVE"))
check("the monitor now sees every open position", mp == [(1, "OVV"), (3, "NVDA"), (5, "SPY"), (5, "SSO")], mp)

class Broker:
    def __init__(self, have): self.have = have
    def get_positions(self): return {s: {"quantity": q} for s, q in self.have.items()}
full = {"OVV": 0.3, "SSO": 0.08, "SPY": 0.007, "NVDA": 0.03}
check("reconciliation passes when the account holds them", st.reconcile(c, Broker(full), "LIVE", {})[0])
ok, diffs = st.reconcile(c, Broker({k: v for k, v in full.items() if k != "SSO"}), "LIVE", {})
check("reconciliation now catches a missing Runner position", not ok and any("SSO" in d for d in diffs), diffs)

# The monitor exits a Runner position opened on an earlier session at once, and leaves today's to the runner.
c.execute("CREATE TABLE prices (ticker TEXT, date TEXT, close REAL)")
exits = []
saved = (st._build, st._exit, slots.current, ks.global_engaged, st.reconcile, st.resolve_pending, st.split_adjust)
try:
    st._build = lambda conn, cfg, mode, provider: (Broker(full), None)
    st._exit = lambda conn, engine, mode, slot, pos, reason, rec, results: exits.append((pos["symbol"], reason))
    slots.current = lambda conn, cfg: {1: {"strategy_key": "fx_a", "version": 1}}
    ks.global_engaged = lambda *a, **k: None
    st.reconcile = lambda *a, **k: (True, [])
    st.resolve_pending = lambda *a, **k: []
    st.split_adjust = lambda *a, **k: []
    class Provider:
        def get(self, s): return {"price": 61.0, "high": 61.0}
    st.monitor(c, {}, "LIVE", Provider())
finally:
    st._build, st._exit, slots.current, ks.global_engaged, st.reconcile, st.resolve_pending, st.split_adjust = saved
stale = {s for s, r in exits if r.startswith("intraday position held past its session")}
check("SSO and SPY from an earlier session are sold at the first pass", stale == {"SSO", "SPY"}, exits)
check("today's Runner position is left to the runner (only the 15:55 sweep may close it)",
      all(r == "intraday safety sweep at 15:55 ET" for s, r in exits if s == "NVDA"), exits)

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
