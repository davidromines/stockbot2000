"""Stale data (team review 2026-12-16, P1.6). On 12-16 the price top-up stored the newest bar for 318 of ~13,000 tickers;
the freshness gate failed and everything ran on the previous session's data anyway. Pinned: the freshness check measures
coverage of the most-traded tickers; new entries wait for today's check to pass (with freshness.gate_entries on); a
close-basis exit whose stored close is older than the last completed session is judged on the live price."""
import runtime  # noqa: F401
import os
import sqlite3
import sys
from datetime import datetime, timezone

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import freshness
import paper_trading as pt
import quotes as qt
import slot_trader as st
import slots

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok: FAILS.append(name)

TODAY = datetime.now(timezone.utc).date().isoformat()

# --- coverage and the day's verdict -------------------------------------------------------------------------------------
c = sqlite3.connect(":memory:")
c.execute("CREATE TABLE prices (ticker TEXT, date TEXT, open REAL, high REAL, low REAL, close REAL, volume REAL, source TEXT)")
c.execute("CREATE TABLE features (ticker TEXT, date TEXT, dollar_volume_20 REAL)")
for i in range(10):
    t = f"T{i}"
    c.execute("INSERT INTO features VALUES (?, '2026-12-14', ?)", (t, 1e9 - i))
    c.execute("INSERT INTO prices VALUES (?, '2026-12-14', 1,1,1,1,1,'t')", (t,))
    if i < 3:
        c.execute("INSERT INTO prices VALUES (?, '2026-12-15', 1,1,1,1,1,'t')", (t,))
check("coverage = share of the most-traded tickers holding the expected bar (3 of 10)",
      abs(freshness.coverage(c, "2026-12-15", {}) - 0.3) < 1e-9)
check("no earlier features: coverage cannot be measured (None, not 100%)", freshness.coverage(c, "2026-12-14", {}) is None)
for t in ("SPY", "QQQ", "IWM"):
    c.execute("INSERT INTO prices VALUES (?, '2026-12-14', 1,1,1,1,1,'t')", (t,))
    c.execute("INSERT INTO prices VALUES (?, '2026-12-15', 1,1,1,1,1,'t')", (t,))
cfg = {"backfill": {"reference_tickers": ["SPY", "QQQ", "IWM"]}, "freshness": {"min_coverage": 0.95}}
f = freshness.check(c, cfg, expected="2026-12-15")
check("reference ETFs current but 30% coverage: STALE (the 12-16 case)", not f.ok and "30%" in f.reason, f.reason)
ok, why = freshness.ready_today(c, today=f.checked_at[:10])
check("ready_today reports today's failed check", not ok and "failed" in why, why)
check("no check at all today is not ready (an outage before the daily run)",
      not freshness.ready_today(c, today="2099-01-01")[0])
for i in range(3, 10):
    c.execute("INSERT INTO prices VALUES (?, '2026-12-15', 1,1,1,1,1,'t')", (f"T{i}",))
f2 = freshness.check(c, cfg, expected="2026-12-15")
check("full coverage passes", f2.ok, f2.reason)
check("and the latest check of the day decides", freshness.ready_today(c, today=f2.checked_at[:10])[0])

# --- entries wait for a passing check ------------------------------------------------------------------------------------
GENOME = {"entry": {"op": "gt"}, "exit": {"op": "lt"}, "risk": {"stop_atr_multiple": 2.0, "max_hold_days": 20}}
slots.genome_for = lambda conn, k, v: GENOME
pt._genome_signals = lambda conn, cfg, g: (pd.DataFrame({"ticker": ["AAA"]}), set())


def fixture():
    d = sqlite3.connect(":memory:")
    d.row_factory = sqlite3.Row
    d.execute("CREATE TABLE prices (ticker TEXT, date TEXT, open REAL, high REAL, low REAL, close REAL, volume REAL, source TEXT)")
    d.execute("CREATE TABLE features (ticker TEXT, date TEXT, atr_14 REAL, dollar_volume_20 REAL)")
    d.execute("CREATE TABLE fundamentals (ticker TEXT, filed TEXT, market_cap REAL)")
    for dd in ("2026-09-22", "2026-09-23"):
        d.execute("INSERT INTO prices VALUES ('SPY', ?, 1,1,1,1,1,'t')", (dd,))
    d.execute("INSERT INTO features VALUES ('AAA', '2026-09-23', 1.0, 5e7)")
    d.execute("INSERT INTO fundamentals VALUES ('AAA', '2026-01-01', 5e9)")
    st.init(d)
    d.execute("INSERT INTO slot_assignments (at, slot_id, action, strategy_key, version, capital_usd, mode, reason) "
              "VALUES ('2026-09-23T00:00:00', 1, 'ASSIGN', 'fx_test', 1, 20.0, 'SIMULATION', 't')")
    d.commit()
    return d


GATED = {"freshness": {"gate_entries": True}}
d = fixture()
r = st.trade(d, GATED, "SIMULATION", qt.FixedQuotes({"AAA": 50.0}, conn=d))
check("gate on, no check today: no buy, and the reason says why",
      not [x for x in r if x["action"] == "BUY"] and any("no freshness check" in str(x.get("reason")) for x in r), r)
freshness.init(d)
d.execute("INSERT INTO freshness_log (checked_at, ok, reason) VALUES (?, 1, 'current')",
          (datetime.now(timezone.utc).isoformat(timespec="seconds"),))
d.commit()
r = st.trade(d, GATED, "SIMULATION", qt.FixedQuotes({"AAA": 50.0}, conn=d))
check("gate on, today's check passed: it buys", [x["symbol"] for x in r if x["action"] == "BUY"] == ["AAA"], r)
d2 = fixture()
r = st.trade(d2, {}, "SIMULATION", qt.FixedQuotes({"AAA": 50.0}, conn=d2))
check("gate off (the default for a config without it): unchanged behaviour",
      [x["symbol"] for x in r if x["action"] == "BUY"] == ["AAA"], r)

# --- a stale stored close is not used for exits --------------------------------------------------------------------------
st._expected_close = lambda conn: "2026-12-15"
st._last_close = lambda conn, sym, at: (100.0, 100.0, "2026-12-14")        # the stored close is a session old
st._plan_now = lambda conn, pos, cfg=None: [{"type": "atr", "atr_multiple": 2.0}]
st._sessions_held = lambda conn, at: 3
OWNER = {"slots": {"close_basis_exits": True, "pinned": [{"slot": 2, "key": "paper:x", "version": 1}]}}
pos = {"price": 100.0, "atr": 2.0, "at": "2026-12-10T14:35:00+00:00", "symbol": "AAA", "strategy_key": "paper:x",
       "version": 1}
v = st._verdict(None, OWNER, 2, pos, 95.0, 101.0, False)
check("stale stored close: the stop is judged on the live price (95 <= the 96 stop: sell)",
      v["exit"] and "stale" in v["reason"], v)
st._last_close = lambda conn, sym, at: (100.0, 100.0, "2026-12-15")
v = st._verdict(None, OWNER, 2, pos, 95.0, 101.0, False)
check("a current stored close is still what decides (100 is above the stop: hold until the close says otherwise)",
      not v["exit"], v)

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
