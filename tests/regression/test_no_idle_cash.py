"""
Regression test for the no-idle-cash trading rules (Stage AQ3; owner directive 2026-12-26: "I do not want sitting in
cash"), through the REAL ExecutionEngine, RiskEngine and kill switches in SIMULATION.

Pinned: slots are shares of the live account; a slot whose strategy has nothing to buy, or cannot spend all its money,
buys from the next best contenders in order until the money is spent; a position outlives its slot's change of strategy
and leaves by its own stop; a pass stops at max_buys_per_pass and the next one carries on; a refusal about the account
ends the pass; a small slot buys fewer names instead of none; with every new setting absent nothing changes.

Plain script, no pytest, like the other tests in tests/regression.
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import os
import sqlite3
import sys

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import paper_trading as pt
import quotes as qt
import slot_trader as st
import slots

FAILS = []


def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + ("" if ok else f"  [{detail}]"))
    if not ok:
        FAILS.append(name)


NAMES = [f"{a}{b}" for a in "ABCDEF" for b in "XYZW"]            # 24 names at $20, ATR 1, beta 1
PICKS = {}                                                     # strategy key -> its candidates, set by each case
RULES = {}                                                     # strategy key -> extra genome keys


def fixture(assign, equity=None, contenders_=()):
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    c.execute("CREATE TABLE prices (ticker TEXT, date TEXT, open REAL, high REAL, low REAL, close REAL, volume REAL, source TEXT)")
    c.execute("CREATE TABLE features (ticker TEXT, date TEXT, atr_14 REAL, dollar_volume_20 REAL)")
    c.execute("CREATE TABLE fundamentals (ticker TEXT, filed TEXT, market_cap REAL)")
    c.execute("CREATE TABLE risk_metrics (ticker TEXT, date TEXT, beta REAL, ivol REAL, alpha REAL)")
    for d in ("2026-09-22", "2026-09-23"):
        c.execute("INSERT INTO prices VALUES ('SPY', ?, 1,1,1,1,1,'t')", (d,))
    for t in NAMES:
        c.execute("INSERT INTO features VALUES (?, '2026-09-23', 1.0, 5e7)", (t,))
        c.execute("INSERT INTO fundamentals VALUES (?, '2026-01-01', 5e9)", (t,))
        c.execute("INSERT INTO risk_metrics VALUES (?, '2026-09-30', 1.0, 0.3, 0)", (t,))
    st.init(c)
    for slot, key in assign.items():
        c.execute("INSERT INTO slot_assignments (at, slot_id, action, strategy_key, version, capital_usd, mode, reason) "
                  "VALUES ('2026-09-23T00:00:00', ?, 'ASSIGN', ?, 1, 20.0, 'SIMULATION', 't')", (slot, key))
    if equity:
        c.execute("CREATE TABLE IF NOT EXISTS live_equity (at TEXT, session TEXT, equity REAL, buying_power REAL)")
        c.execute("INSERT INTO live_equity (at, session, equity, buying_power) VALUES ('2026-09-23T20:00:00', '2026-09-23', ?, ?)",
                  (equity, equity))
    import contenders
    contenders.init(c)
    for i, key in enumerate(contenders_, 1):
        c.execute("INSERT INTO contenders (as_of, strategy_key, version, rank) VALUES ('2026-09-23', ?, 1, ?)", (key, i))
    c.commit()
    return c


slots.genome_for = lambda conn, k, v: {"key": k, "entry": {"op": "gt"}, "exit": {"op": "lt"},
                                       "risk": {"stop_atr_multiple": 2.0, "max_hold_days": 20}, **RULES.get(k, {})}
pt._genome_signals = lambda conn, cfg, g: (pd.DataFrame({"ticker": PICKS.get(g["key"], [])}), set())
quotes = {t: 20.0 for t in NAMES}


def cfg_of(count=1, **over):
    s = {"count": count, "capital_per_slot": 20.0, "fill_idle": True, "run_off": True,
         "basket": {"k": 4, "weighting": "inverse_vol", "min_dollars": 1.0, "modes": ["SIMULATION"]}, **over}
    return {"slots": s, "profit_rotation": {"enabled": True, "rule": "contenders", "slots": list(range(1, count + 1))}}


def run(c, cfg, prices=quotes):
    return st.trade(c, cfg, "SIMULATION", qt.FixedQuotes(prices, conn=c))


def held(c):
    out = {}
    for p in st.positions_list(c, "SIMULATION"):
        out.setdefault(p["slot_id"], {})[p["symbol"]] = (p["strategy_key"], round(float(p["quantity"]) * float(p["price"]), 2))
    return out


# --- sizes -------------------------------------------------------------------------------------------------------------
SHARE = {"fraction": 0.98, "weights": {3: 2}}
c = fixture({}, equity=1000.0)
got = slots.slot_capital(c, {"slots": {"count": 10, "share_of_account": SHARE}})
check("ten slots of a $1,000 account: nine of $89.09 and slot 3 twice that", len(got) == 10 and got[1] == 89.09
      and got[3] == 178.18 and abs(sum(got.values()) - 980) < 0.1, got)
check("not configured, or no account reading yet: the fixed size applies", slots.slot_capital(c, {"slots": {"count": 10}}) == {}
      and slots.slot_capital(fixture({}), {"slots": {"count": 10, "share_of_account": SHARE}}) == {})

# --- the next best spends what the holder cannot -------------------------------------------------------------------------
PICKS.update(own=["AX"], second=["AX", "BX", "BY"], third=["CX", "CY", "CZ"], fourth=["DX"])
c = fixture({1: "own"}, contenders_=["own", "second", "third", "fourth"])
run(c, cfg_of())
h = held(c)[1]
check("the slot's own strategy buys first, then the next best contenders in rank order",
      {t: k for t, (k, _d) in h.items()} == {"AX": "own", "BX": "second", "BY": "second", "CX": "third"}, h)
check("the slot's money is spent", abs(sum(d for _k, d in h.values()) - 20.0) < 0.1, h)
c2 = fixture({1: "own"}, contenders_=["own", "second", "third", "fourth"])
run(c2, cfg_of(fill_idle=False))
check("switched off: a rotation slot buys only its own strategy's name, as before", set(held(c2)[1]) == {"AX"}, held(c2))

PICKS["own"] = []
c = fixture({1: "own", 2: "third"}, contenders_=["second", "fourth"])
run(c, cfg_of(2))
h = held(c)
check("a strategy with nothing to buy leaves no slot idle, and no name is bought twice",
      len(h.get(1, {})) == 4 and not set(h[1]) & set(h[2]), h)

# --- a one-fund slot in cash ----------------------------------------------------------------------------------------------
RULES["fund"] = {"k": 1}
PICKS.update(fund=[], second=["BX", "BY", "BZ", "BW"])
c = fixture({1: "fund"}, contenders_=["second"])
run(c, cfg_of())
h = held(c)[1]
check("a one-fund slot whose fund is in cash holds the next best as a basket, not one name", len(h) == 4
      and abs(sum(d for _k, d in h.values()) - 20) < 0.1, h)

# --- a change of strategy leaves positions to their own exits ---------------------------------------------------------------
PICKS.update(old=["AX", "AY"], new=["BX", "BY", "BZ", "BW"])
for on in (True, False):
    c = fixture({1: "old"})
    run(c, cfg_of(run_off=on))
    c.execute("INSERT INTO slot_assignments (at, slot_id, action, strategy_key, version, capital_usd, mode, reason) "
              "VALUES ('2026-09-24T00:00:00', 1, 'ASSIGN', 'new', 1, 20.0, 'SIMULATION', 't')")
    c.commit()
    run(c, cfg_of(run_off=on))
    h = held(c)[1]
    if on:
        check("run_off: the old strategy's names stay, and the new one buys only with the money left",
              {"AX", "AY", "BX", "BY"} == set(h) and h["AX"][0] == "old", h)
        r = st.monitor(c, cfg_of(), "SIMULATION", qt.FixedQuotes({**quotes, "AX": 17.0}, conn=c))
        check("...and each leaves at its own stop", [x["symbol"] for x in r if x["action"] == "CLOSE"] == ["AX"], r)
        c.execute("INSERT INTO slot_assignments (at, slot_id, action, strategy_key, version, capital_usd, mode, reason) "
                  "VALUES ('2026-09-25T00:00:00', 1, 'RELEASE', 'new', 1, 0, 'SIMULATION', 't')")
        c.commit()
        r = st.monitor(c, cfg_of(), "SIMULATION", qt.FixedQuotes({**quotes, "AY": 17.0}, conn=c))
        check("...also in a slot that holds nothing any more", [x["symbol"] for x in r if x["action"] == "CLOSE"] == ["AY"], r)
    else:
        check("switched off: they are sold at the change, as before", not {"AX", "AY"} & set(h), h)

# --- pacing ---------------------------------------------------------------------------------------------------------------
PICKS.update(own=["AX", "AY", "AZ", "AW"], other=["BX", "BY", "BZ", "BW"])
c = fixture({1: "own", 2: "other"})
cfg = cfg_of(2, max_buys_per_pass=5)
r1 = run(c, cfg)
check("a pass stops at max_buys_per_pass and says so", sum(len(v) for v in held(c).values()) == 5
      and str(r1[-1]["reason"]).startswith(st.MORE_TO_BUY), r1[-1])
run(c, cfg)
check("the next pass buys the rest", sum(len(v) for v in held(c).values()) == 8, held(c))

# --- refusals ---------------------------------------------------------------------------------------------------------------
check("a daily-cap, position-cap or cash refusal is the account's, a price refusal the stock's",
      all(st._account_level([x]) for x in ("daily order cap reached (20/20)", "24 positions open, at the cap of 24",
                                           "not enough settled cash", "sized down to $0.40, below the $1 minimum worth trading"))
      and not st._account_level(["price $3.10 is under the $5 floor"]))
PICKS.update(own=["AX", "AY"], second=["BX", "BY"])
c = fixture({1: "own"}, contenders_=["second"])
run(c, cfg_of(), {k: (2.0 if k == "AX" else v) for k, v in quotes.items() if k != "AY"})
check("a name under the price floor, or without a quote, costs nothing: the next best buys instead",
      set(held(c)[1]) == {"BX", "BY"}, held(c))

# --- a small slot ------------------------------------------------------------------------------------------------------------
PICKS["own"] = ["AX", "AY", "AZ", "AW"]
c = fixture({1: "own"}, equity=20.0)
run(c, cfg_of(10, share_of_account={"fraction": 1.0}))
h = held(c).get(1, {})
check("a $2 slot buys one or two names of at least $1 each, not none", 1 <= len(h) <= 2
      and all(d >= 0.99 for _k, d in h.values()), h)

print("\n  ALL PASS" if not FAILS else f"\n  {len(FAILS)} FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
