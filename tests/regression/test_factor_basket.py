"""The factor basket in a real-money slot (owner 2026-12-17: "give factor a basket"). Pinned: the paper fund reviews
monthly, holds at most 10, sells a holding that drops below the 60th percentile or can no longer be scored (as
published_basket_v1 tested it); the slot mirrors the fund's holdings, 10 names at equal weight (not the global 4 by
inverse volatility), carries the wide conviction stop, sells when the fund sells, and takes no stand-ins."""
import runtime  # noqa: F401
import json
import sqlite3

import pandas as pd

import conviction as cv
import costs as costs_mod
import paper_trading as pt
import quotes as qt
import slot_trader as st
import slots

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok: FAILS.append(name)

NAMES = [f"N{i:03d}" for i in range(200)]
cfg = {"risk": {"position_size_usd": 20, "max_open_positions": 24, "min_price": 0, "min_dollar_volume": 0},
       "costs": {}, "universe": {}}


def panel_for(day, drop=()):
    rows = [{"ticker": t, "date": pd.Timestamp(day), "close": 10.0, "fcf_to_price": i, "earnings_yield": i,
             "piotroski_f": i, "market_cap": 1e9} for i, t in enumerate(NAMES) if t not in drop]
    return pd.DataFrame(rows)


# --- the paper fund ------------------------------------------------------------------------------------------------------
c = sqlite3.connect(":memory:")
c.row_factory = sqlite3.Row
c.execute("CREATE TABLE prices (ticker TEXT, date TEXT, open REAL, close REAL)")
c.execute("INSERT INTO prices VALUES ('SPY', '2026-12-16', 1, 1)")
pt.init(c)
rid = pt.start(c, cfg, "factor", strategy=json.dumps(cv.FACTOR_FUND, sort_keys=True))
c.execute("UPDATE paper_runs SET capital_usd=200, cash_usd=200 WHERE run_id=?", (rid,))
c.commit()
state = {"drop": ()}
cv._load_panel = lambda conn, cfg, a, b: panel_for(b, state["drop"])
cv.mom_12_1_asof = lambda conn, tickers, day: {t: 0.1 * int(t[1:]) for t in tickers}
prices = {t: 10.0 for t in NAMES}
cm = costs_mod.CostModel({"costs": {}})
run = lambda: dict(c.execute("SELECT * FROM paper_runs WHERE run_id=?", (rid,)).fetchone())   # noqa: E731
held = lambda: {r[0] for r in c.execute("SELECT ticker FROM paper_positions WHERE run_id=?", (rid,))}   # noqa: E731

pt._conviction_step(c, cfg, run(), "2026-12-16", prices, {}, cm)
h1 = held()
check("first review: 10 names, the best scores (a research screen the paper engine accepts)",
      h1 == set(NAMES[-10:]), sorted(h1))
state["drop"] = (NAMES[-1],)
pt._conviction_step(c, cfg, run(), "2026-12-23", prices, {}, cm)
check("monthly: no review again in the same month", held() == h1)
pt._conviction_step(c, cfg, run(), "2027-01-06", prices, {}, cm)
check("next month: a holding that can no longer be scored is sold", NAMES[-1] not in held(), sorted(held()))
check("...and recorded as a closed paper trade",
      c.execute("SELECT COUNT(*) FROM paper_trades WHERE run_id=? AND ticker=?", (rid, NAMES[-1])).fetchone()[0] == 1)

# --- the slot ------------------------------------------------------------------------------------------------------------
import leagues
leagues.fund_ref = lambda conn, key, version: ("paper", key.split(":", 1)[1])
g = slots.genome_for(c, f"paper:{rid}", 1)
check("the slot's rules: mirror the fund, 10 names, equal weight, a wide stop",
      g["conviction"] == rid and g["k"] == 10 and g["weighting"] == "equal"
      and g["risk"] == slots.pair_risk("conviction_risk", {"slots": {"conviction_risk": {"stop_atr_multiple": 10.0}}}),
      g)
cands, exits = st._conviction_fund_signals(c, g)
check("candidates are the fund's holdings; the exit fires when the fund no longer holds a name",
      set(cands["ticker"]) == held() and NAMES[-1] in exits and next(iter(held())) not in exits)
check("its basket size is its own k", st._slot_k({"k": 4}, g) == 10 and st._slot_k({"k": 4}, {}) == 4)

# a full entry pass through the real engine in SIMULATION
c.execute("CREATE TABLE features (ticker TEXT, date TEXT, atr_14 REAL, dollar_volume_20 REAL)")
c.execute("CREATE TABLE fundamentals (ticker TEXT, filed TEXT, market_cap REAL)")
c.execute("CREATE TABLE risk_metrics (ticker TEXT, date TEXT, beta REAL, ivol REAL, alpha REAL)")
c.execute("INSERT INTO prices VALUES ('SPY', '2026-12-15', 1, 1)")
for t in NAMES:
    c.execute("INSERT INTO features VALUES (?, '2026-12-16', 0.5, 5e7)", (t,))
    c.execute("INSERT INTO fundamentals VALUES (?, '2026-01-01', 5e9)", (t,))
    c.execute("INSERT INTO risk_metrics VALUES (?, '2026-11-30', 1.0, 0.3, 0)", (t,))
st.init(c)
c.execute("INSERT INTO slot_assignments (at, slot_id, action, strategy_key, version, capital_usd, mode, reason) "
          "VALUES ('2026-12-16T00:00:00', 7, 'ASSIGN', ?, 1, 12.5, 'SIMULATION', 't')", (f"paper:{rid}",))
c.commit()
_gf = slots.genome_for
slots.genome_for = lambda conn, k, v: g
BASKET = {"slots": {"basket": {"k": 4, "weighting": "inverse_vol", "min_dollars": 1.0, "modes": ["SIMULATION"]}}}
r = st.trade(c, BASKET, "SIMULATION", qt.FixedQuotes({t: 10.0 for t in NAMES}, conn=c))
buys = [x for x in r if x["action"] == "BUY" and x["status"] == "filled"]
pos = st.positions_list(c, "SIMULATION")
spent = {p["symbol"]: float(p["quantity"]) * float(p["price"]) for p in pos}
check("the slot buys the fund's holdings, up to 10 of them", len(buys) == len(held()) and set(spent) <= held(),
      [b["symbol"] for b in buys])
check("equal weight: $12.50 / 10 = $1.25 each", all(abs(v - 1.25) < 0.02 for v in spent.values()), spent)
check("no stand-ins for it", g.get("conviction") and not [x for x in r if "stand-in" in str(x.get("reason", ""))])
slots.genome_for = _gf

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
