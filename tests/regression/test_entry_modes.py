"""Owner 2026-12-08, "stop real money on swing": medium-term slots buy only in slots.entry_modes. In a mode left out, a
trade pass still runs stops and exits but buys nothing; the live config leaves LIVE out and keeps SIMULATION."""
import runtime  # noqa: F401
import sqlite3

import pandas as pd

import paper_trading as pt
import quotes as qt
import slot_trader as st
import slots
from universe import load_config

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok: FAILS.append(name)

GENOME = {"entry": {"op": "gt"}, "exit": {"op": "lt"}, "risk": {"stop_atr_multiple": 2.0, "max_hold_days": 20}}

def fixture():
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    c.execute("CREATE TABLE prices (ticker TEXT, date TEXT, open REAL, high REAL, low REAL, close REAL, volume REAL, "
              "source TEXT)")
    c.execute("CREATE TABLE features (ticker TEXT, date TEXT, atr_14 REAL, dollar_volume_20 REAL)")
    c.execute("CREATE TABLE fundamentals (ticker TEXT, filed TEXT, market_cap REAL)")
    for d in ("2026-09-22", "2026-09-23"):
        c.execute("INSERT INTO prices VALUES ('SPY', ?, 1,1,1,1,1,'t')", (d,))
    for t, atr in (("AAA", 2.0), ("BBB", 3.0)):
        c.execute("INSERT INTO features VALUES (?, '2026-09-23', ?, 5e7)", (t, atr))
        c.execute("INSERT INTO fundamentals VALUES (?, '2026-01-01', 5e9)", (t,))
    st.init(c)
    c.execute("INSERT INTO slot_assignments (at, slot_id, action, strategy_key, version, capital_usd, mode, reason) "
              "VALUES ('2026-09-23T00:00:00', 1, 'ASSIGN', 'fx_test', 1, 20.0, 'SIMULATION', 't')")
    c.commit()
    return c

slots.genome_for = lambda conn, k, v: GENOME
pt._genome_signals = lambda conn, cfg, g: (pd.DataFrame({"ticker": ["AAA", "BBB"]}), set())

check("absent setting: every mode may buy", st.entries_allowed({}, "LIVE") and st.entries_allowed(None, "SIMULATION"))
off = {"slots": {"entry_modes": ["SHADOW"]}}
check("a mode left out may not buy", not st.entries_allowed(off, "SIMULATION") and st.entries_allowed(off, "shadow"))

c = fixture()
r = st.trade(c, {}, "SIMULATION", qt.FixedQuotes({"AAA": 50.0, "BBB": 60.0}, conn=c))
check("allowed: the slot buys", any(x["action"] == "BUY" and x["status"] == "filled" for x in r), r)

r = st.trade(c, off, "SIMULATION", qt.FixedQuotes({"AAA": 45.0, "BBB": 60.0}, conn=c))
check("entries off: the held position is still stopped out", any(x["action"] == "CLOSE" and x["status"] == "filled"
                                                                for x in r), r)
check("entries off: nothing is bought, and the pass says why", not any(x["action"] == "BUY" for x in r)
      and any("entries are off" in str(x.get("reason")) for x in r), r)
check("entries off: the slot stays flat", 1 not in st.open_positions(c, "SIMULATION"))

live = load_config()
check("live config: every slot may buy with real money (owner 2026-12-26: no cash sitting idle)", st.entries_allowed(live, "LIVE")
      and all(st.entries_allowed(live, "LIVE", s_) for s_ in range(1, 11)))
check("live config: the SIMULATION slots keep trading on paper", st.entries_allowed(live, "SIMULATION"))

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
