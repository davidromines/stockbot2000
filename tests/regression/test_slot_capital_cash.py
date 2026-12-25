"""Market review 2026-12-23 (owner "go"): a slot may carry its own capital (slots.capital_by_slot), and the Nasdaq slot
holds cash instead of the inverse ETF in the down state (slots.pair_cash_when_down; ghm_cash_v1 PASS)."""
import runtime  # noqa: F401
import sqlite3

import pair_funds
import slot_trader as st
import slots

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok: FAILS.append(name)

c = sqlite3.connect(":memory:")
slots.init(c)
for sl, key in ((1, "pair:nasdaq_ghm"), (2, "paper:a"), (3, "paper:f")):
    c.execute("INSERT INTO slot_assignments (at, slot_id, action, strategy_key, version, capital_usd, mode, reason) "
              "VALUES ('2026-12-23T00:00:00', ?, 'ASSIGN', ?, 1, 12.5, 'LIVE', 't')", (sl, key))
cfg = {"slots": {"count": 6, "capital_by_slot": {1: 25.0, 3: 25.0}}}
h = slots.current(c, cfg)
check("slots 1 and 3 carry $25, the rest their assigned $12.50",
      (h[1]["capital_usd"], h[2]["capital_usd"], h[3]["capital_usd"]) == (25.0, 12.5, 25.0),
      {k: v["capital_usd"] for k, v in h.items() if v})
check("no setting: unchanged", slots.current(c, {"slots": {"count": 6}})[1]["capital_usd"] == 12.5)

legs = {"bull": "QQQ", "bear": "PSQ"}
pair_funds.next_leg = lambda conn, cfg, name: {**legs, "leg": state["leg"]}
state = {"leg": "PSQ"}
CASH = {"slots": {"pair_cash_when_down": ["nasdaq_ghm"]}}
cands, exits = st._pair_signals(c, CASH, {"pair": "nasdaq_ghm"})
check("down state with the cash rule: nothing to buy, both legs are exits (a held QQQ is sold)",
      len(cands) == 0 and exits == {"QQQ", "PSQ"}, (list(cands["ticker"]), exits))
cands, exits = st._pair_signals(c, {}, {"pair": "nasdaq_ghm"})
check("without it: the inverse ETF as before", list(cands["ticker"]) == ["PSQ"] and exits == {"QQQ"})
state["leg"] = "QQQ"
cands, exits = st._pair_signals(c, CASH, {"pair": "nasdaq_ghm"})
check("up state: QQQ, the inverse leg an exit", list(cands["ticker"]) == ["QQQ"] and exits == {"PSQ"})

# --- slot 1 raised to $25 while it holds $12.50 of QQQ: resize in the entry pass ---------------------------------------
import quotes as qt
d = sqlite3.connect(":memory:")
d.row_factory = sqlite3.Row
d.execute("CREATE TABLE prices (ticker TEXT, date TEXT, open REAL, high REAL, low REAL, close REAL, volume REAL, source TEXT)")
d.execute("CREATE TABLE features (ticker TEXT, date TEXT, atr_14 REAL, dollar_volume_20 REAL)")
d.execute("CREATE TABLE fundamentals (ticker TEXT, filed TEXT, market_cap REAL)")
d.execute("CREATE TABLE risk_metrics (ticker TEXT, date TEXT, beta REAL, ivol REAL, alpha REAL)")
for dd in ("2026-12-21", "2026-12-22"):
    d.execute("INSERT INTO prices VALUES ('SPY', ?, 1,1,1,1,1,'t')", (dd,))
d.execute("INSERT INTO features VALUES ('QQQ', '2026-12-22', 10.0, 5e9)")
d.execute("INSERT INTO fundamentals VALUES ('QQQ', '2026-01-01', 3e11)")
d.execute("INSERT INTO risk_metrics VALUES ('QQQ', '2026-11-30', 1.0, 0.2, 0)")
st.init(d)
d.execute("INSERT INTO slot_assignments (at, slot_id, action, strategy_key, version, capital_usd, mode, reason) "
          "VALUES ('2026-12-10T00:00:00', 1, 'ASSIGN', 'pair:nasdaq_ghm', 1, 12.5, 'SIMULATION', 't')")
d.commit()
G1 = {"pair": "nasdaq_ghm", "risk": {"stop_atr_multiple": 10.0}, "exit": "switch", "k": 1}
_gf = slots.genome_for
slots.genome_for = lambda conn, k, v: G1
state["leg"] = "QQQ"
B = {"slots": {"basket": {"k": 4, "weighting": "inverse_vol", "min_dollars": 1.0, "modes": ["SIMULATION"]},
               "pinned": [{"slot": 1, "key": "pair:nasdaq_ghm", "version": 1}]}}
_sess = st._session
st._session = lambda conn: "2026-12-10"          # the lot was bought on an earlier session (as slot 1's QQQ on 12-10)
r = st.trade(d, B, "SIMULATION", qt.FixedQuotes({"QQQ": 600.0}, conn=d))
st._session = _sess
val = lambda: sum(float(p["quantity"]) * float(p["price"]) for p in st.positions_list(d, "SIMULATION"))   # noqa: E731
check("a single-ETF slot buys its whole capital (k = 1), not a quarter", abs(val() - 12.5) < 0.05, (val(), r))
B["slots"]["capital_by_slot"] = {1: 25.0}

# 2026-12-24: the lot was sold to resize, then the beta cap refused the new one. Ask first: a refused purchase sells nothing.
import killswitch
import regime_filter
def kept(name, why):
    r_ = st.trade(d, B, "SIMULATION", qt.FixedQuotes({"QQQ": 600.0}, conn=d))
    said = [str(x.get("reason")) for x in r_ if x.get("status") == "skipped" and x.get("symbol") == "QQQ"]
    check(name, not [x for x in r_ if x["action"] in ("BUY", "CLOSE")] and abs(val() - 12.5) < 0.05
          and any("kept, not resized" in x and why in x for x in said), (r_, val()))
B["slots"]["book"] = {"beta_cap": 0.05}
kept("the beta cap would refuse the $25: the $12.50 lot is kept", "above the 0.05 cap")
B["slots"].pop("book")
_rc = regime_filter.check
regime_filter.check = lambda *a, **kw: {"block": True, "reason": "market regime RISK_OFF"}
kept("the regime filter would refuse it: kept", "RISK_OFF")
regime_filter.check = _rc
_bp = st.bk.LedgerSimulatedBroker.get_buying_power
st.bk.LedgerSimulatedBroker.get_buying_power = lambda self: 1.0
kept("too little cash for a full lot: kept", "could be bought")
st.bk.LedgerSimulatedBroker.get_buying_power = _bp
_ll = st.risk_engine.load_limits
st.risk_engine.load_limits = lambda *a: {**_ll(*a), "max_orders_per_symbol_per_day": 1}
kept("the sale itself would use up the day's orders in the name: kept", "per-symbol order cap")
st.risk_engine.load_limits = _ll
_kc = killswitch.check
killswitch.check = lambda *a, **kw: killswitch.Verdict(trading_allowed=False, reasons=["daily loss limit"])
kept("a loss limit has stopped purchases: kept", "daily loss limit")
killswitch.check = _kc
_ss = st.ex.ExecutionEngine.snapshot
st.ex.ExecutionEngine.snapshot = lambda self: None
kept("the account cannot be read: kept", "could not be read")
st.ex.ExecutionEngine.snapshot = _ss

r = st.trade(d, B, "SIMULATION", qt.FixedQuotes({"QQQ": 600.0}, conn=d))
acts = [(x["action"], x.get("symbol")) for x in r if x["action"] in ("BUY", "CLOSE") and x["status"] == "filled"]
check("raised to $25: the $12.50 lot is sold and $25 bought in one pass", acts == [("CLOSE", "QQQ"), ("BUY", "QQQ")]
      and abs(val() - 25.0) < 0.05 and len(st.positions_list(d, "SIMULATION")) == 1, (acts, val()))
r = st.trade(d, B, "SIMULATION", qt.FixedQuotes({"QQQ": 600.0}, conn=d))
check("at its capital: nothing more", abs(val() - 25.0) < 0.05
      and not [x for x in r if x["action"] in ("BUY", "CLOSE") and x["status"] == "filled"], r)
slots.genome_for = _gf

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
