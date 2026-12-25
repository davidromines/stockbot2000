"""Owner-pinned slots (2026-12-08: the Nasdaq and Energy switching funds into real-money slots 1 and 4). A pin replaces
the holder once and is idempotent; the ranking never releases, replaces or refills a pinned slot; a pinned slot may buy
where swing entries are off, and never takes a stand-in."""
import runtime  # noqa: F401
import sqlite3

import pandas as pd

import paper_trading as pt
import quotes as qt
import slot_trader as st
import slots
import strategy_diversity
from universe import load_config

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok: FAILS.append(name)

PIN = {"slots": {"count": 3, "capital_per_slot": 20.0, "entry_modes": ["SHADOW"],
                 "pinned": [{"slot": 1, "key": "pair:nasdaq_1x", "version": 1}]}}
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
    for slot, key in ((1, "fx_old"), (2, "fx_swing")):
        c.execute("INSERT INTO slot_assignments (at, slot_id, action, strategy_key, version, capital_usd, mode, reason) "
                  "VALUES ('2026-09-23T00:00:00', ?, 'ASSIGN', ?, 1, 20.0, 'LIVE', 't')", (slot, key))
    c.commit()
    return c

check("pinned() reads the config", slots.pinned(PIN) == {1: ("pair:nasdaq_1x", 1, "pinned by the owner")})
check("reserved() = Runner slots plus pinned slots",
      slots.reserved({**PIN, "intraday": {"stage": "LIVE", "slots": [3]}}) == {1, 3})

c = fixture()
done = slots.apply_pins(c, PIN)
cur = slots.current(c, PIN)
check("the pin replaces the old holder", done == [(1, "pair:nasdaq_1x")] and cur[1]["strategy_key"] == "pair:nasdaq_1x")
check("the old holder was released first", c.execute("SELECT COUNT(*) FROM slot_assignments WHERE action='RELEASE' "
                                                     "AND strategy_key='fx_old'").fetchone()[0] == 1)
check("applying again changes nothing", slots.apply_pins(c, PIN) == [] and
      c.execute("SELECT COUNT(*) FROM slot_assignments").fetchone()[0] == 4)
check("the other slot is untouched", cur[2]["strategy_key"] == "fx_swing")

# The ranking leaves a pinned slot alone even though the pinned strategy is not eligible (not even in the pool).
strategy_diversity.lookup = lambda *a, **k: None
slots._idle_check = lambda conn, cfg, s: (lambda r: "")
slots.assess = lambda conn, cfg: [{"strategy_key": "fx_swing", "version": 1, "score": 0.02, "eligible": True,
                                   "reasons": [], "passes_gate": True, "gate": None, "family": "a", "forward_trades": 0,
                                   "score_se": 0.005, "risk_adj": 0.4, "sd_20": 0.05},
                                  {"strategy_key": "fx_star", "version": 1, "score": 0.09, "eligible": True,
                                   "reasons": [], "passes_gate": True, "gate": None, "family": "b", "forward_trades": 0,
                                   "score_se": 0.005, "risk_adj": 1.8, "sd_20": 0.05}]
p = slots.plan(c, PIN)
check("plan never releases the pinned slot", 1 not in {s_ for s_, _, _ in p["release"]}, p["release"])
check("plan never assigns into the pinned slot", 1 not in {s_ for s_, _, _ in p["assign"]}, p["assign"])

check("entries off in this mode, but the pinned slot may buy",
      st.entries_allowed(PIN, "LIVE", 1) and not st.entries_allowed(PIN, "LIVE", 2) and not st.entries_allowed(PIN, "LIVE"))

# A trade pass with swing entries off: the pinned slot buys its own candidate, the swing slot buys nothing.
slots.genome_for = lambda conn, k, v: GENOME
pt._genome_signals = lambda conn, cfg, g: (pd.DataFrame({"ticker": ["AAA", "BBB"]}), set())
r = st.trade(c, PIN, "SIMULATION", qt.FixedQuotes({"AAA": 50.0, "BBB": 60.0}, conn=c))
buys = [x for x in r if x["action"] == "BUY" and x["status"] == "filled"]
check("the pinned slot buys", [x["slot"] for x in buys] == [1], r)
check("the swing slot is told entries are off", any("entries are off" in str(x.get("reason")) and "2" in str(x["slot"])
                                                    for x in r), r)

# No candidate for the pinned slot: no stand-in may fill it.
c2 = fixture()
slots.apply_pins(c2, PIN)
called = []
saved = st._standin
st._standin = lambda *a, **k: called.append(a[4]) or None
pt._genome_signals = lambda conn, cfg, g: (pd.DataFrame({"ticker": []}), set())
try:
    st.trade(c2, PIN, "SIMULATION", qt.FixedQuotes({"AAA": 50.0}, conn=c2))
finally:
    st._standin = saved
check("a pinned slot with no signal never asks for a stand-in", 1 not in called, called)

live = load_config()
check("live config (12-25): Nasdaq GHM pinned to slot 1, the factor basket to slot 3; slots 2, 4, 5 the rotation's; 6 for metals",
      {s_: k for s_, (k, v, w) in slots.pinned(live).items() if s_ != 6} == {1: "pair:nasdaq_ghm", 3: "paper:589c667aa545"}
      and slots.rotation_slots(live) == {2, 4, 5} and slots.metals_slot(live) == {6})
check("live config: every pinned slot may buy in LIVE", all(st.entries_allowed(live, "LIVE", s_) for s_ in range(1, 7)))
check("live config: 6 slots of $12.50, slots 1 and 3 $25 (market review 12-23)", slots.settings(live)["count"] == 6
      and slots.settings(live)["capital_per_slot"] == 12.5 and slots.settings(live)["capital_by_slot"] == {1: 25.0, 3: 25.0})
check("live config: stock Runner retired (OFF, its v0 test failed 12-12); twin Runner in SHADOW (scan and log, no orders)",
      live["intraday"]["stage"] == "OFF" and live["intraday_twin"]["stage"] == "SHADOW")

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
