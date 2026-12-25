"""A switching fund whose second leg is cash (Stage AP: the metals). Pinned:
  - the month-end rules decide at a month's last close only, and wait until their lookback is full
  - out of the metal the fund's money does not move, and a switch trades one side
  - next_leg says what the replay holds one bar later; a second ETF (`also`) must agree, and a late bar in it gives None
  - the slot buys the metal, and in cash buys nothing and sells the metal
  - the accounts and the baselines count one leg; the battery reads nothing after `end` and starts when the lookback is full
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import sqlite3

import numpy as np
import pandas as pd

import accounting
import baselines
import costs
import erx_momentum as em
import migrate_league as ml
import pair_funds as pf
import slot_trader as st
import stress_battery as sb

FAILS = []
CFG = {"costs": {}, "slots": {"reentry_cooldown_sessions": 5}}


def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + ("" if ok else f"  [{detail}]"))
    if not ok:
        FAILS.append(name)


class CM:
    """A cent a dollar for the round trip, and a dollar a sale of shares."""
    def round_trip(self, e, dollar_volume=None, shares=None):
        return 0.01 * e + (1.0 if shares else 0.0)


# --- the rules ---
days = pd.bdate_range("2025-01-01", "2026-12-24")
up = pd.Series(100 * 1.001 ** np.arange(len(days)), index=days)
s = em.m_mom_month(up, 60)
on = s[s].index[0]
check("up over the lookback: held from the first month-end after it is full, not before",
      on == max(d for d in days if (d.year, d.month) == (on.year, on.month)) and days.get_loc(on) >= 60 and s[on:].all(), on)
dip = up.copy()
dip[(dip.index >= "2026-03-10") & (dip.index <= "2026-03-20")] = 1.0
check("a crash and recovery inside a month decides nothing", em.m_mom_month(dip, 60)["2026-02-01":"2026-05-15"].all())
fall = pd.Series(np.r_[up.iloc[:300], up.iloc[299] * 0.99 ** np.arange(1, len(days) - 299)], index=days)
for name, f in (("momentum", em.m_mom_month), ("average", em.m_sma_month)):
    f_ = f(fall, 60)
    off = f_[f_.shift(1, fill_value=False) & ~f_].index
    check(f"{name}: a fall is acted on once, at a month's last session",
          len(off) == 1 and days[days.get_loc(off[0]) + 1].month != off[0].month, off)
check("the search never picks them", em.METHODS["mom_month"][1] == () == em.METHODS["sma_month"][1])

# --- the replay ---
w = pd.DataFrame({"open_ERX": [100, 101, 102, 103, 104, 105.0], "close_ERX": [100, 101, 102, 103, 104, 105.0],
                  "open_ERY": 1.0, "close_ERY": 1.0}, index=days[:6])
flat = em.run_switch(w, pd.Series(False, index=w.index), CM(), cash=True)
check("in cash the money does not move", flat["final"] == 100.0 and flat["n_switches"] == 0, flat)
r = em.run_switch(w, pd.Series([False, False, True, True, True, True], index=w.index), CM(), cash=True)
check("cash to metal: one side, no shares sold", abs(r["final"] - 99.5 * 105 / 103) < 1e-9, r["final"])
r = em.run_switch(w, pd.Series([True, True, False, False, False, False], index=w.index), CM(), cash=True)
check("metal to cash: one side, shares sold", abs(r["final"] - (100 * 103 / 101 * 0.995 - 0.5)) < 1e-9, r["final"])


# --- the fund ---
def db(upto=None, also=None, short=None, method="mom_month", param=60, started=70):
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    c.execute("CREATE TABLE prices (ticker TEXT, date TEXT, open REAL, high REAL, low REAL, close REAL, volume REAL, source TEXT)")
    c.execute("CREATE TABLE features (ticker TEXT, date TEXT, atr_14 REAL, dollar_volume_20 REAL)")
    c.execute("CREATE TABLE symbols (ticker TEXT, instrument_type TEXT)")
    for t, px in (("GLD", fall), ("SPY", up), ("IEF", up if also != "falls" else 1e4 / up)):
        d = [(t, str(x)[:10], v, v, v, v, 1e6, "t") for x, v in px.iloc[:upto].items()]
        c.executemany("INSERT INTO prices VALUES (?,?,?,?,?,?,?,?)", d[:-1] if short == t else d)
        c.executemany("INSERT INTO features VALUES (?,?,?,5e8)", [(t, x[1], x[2] * 0.01) for x in d])
    pf.init(c)
    c.execute("INSERT INTO pair_funds (name,label,bull,bear,signal,method,param,min_hold,capital_usd,started_on,status,also) "
              "VALUES ('g','Gold','GLD','-','GLD',?,?,1,100.0,?,'open',?)", (method, param, str(days[started])[:10], "IEF" if also else None))
    c.commit()
    return c


agree = True
for k in range(71, len(days) - 1, 7):
    nl = pf.next_leg(db(k), CFG, "g")
    row = dict(db(k + 1).execute("SELECT * FROM pair_funds").fetchone())
    agree &= nl["leg"] == {"ERX": "GLD", "ERY": "-"}[pf.replay(db(k + 1), CFG, row)["held"]]
check("next_leg is what the replay holds one bar later", agree)
check("rising: the metal. After the fall: cash", pf.next_leg(db(250), CFG, "g")["leg"] == "GLD" and pf.next_leg(db(), CFG, "g")["leg"] == "-")
check("the second ETF agrees: the metal", pf.next_leg(db(250, "rises"), CFG, "g")["leg"] == "GLD")
check("the second ETF does not: cash", pf.next_leg(db(250, "falls"), CFG, "g")["leg"] == "-")
check("a late bar in either one: no signal", pf.next_leg(db(250, "rises", short="IEF"), CFG, "g") is None
      and pf.next_leg(db(250, "rises", short="GLD"), CFG, "g") is None)

g = {"pair": "g"}
buy, out = st._pair_signals(db(250), CFG, g)
check("the slot buys the metal", list(buy["ticker"]) == ["GLD"] and "GLD" not in out, (buy, out))
buy, out = st._pair_signals(db(), CFG, g)
check("in cash the slot buys nothing and sells the metal", not len(buy) and out == {"GLD"}, (buy, out))

# --- its marks ---
c = db()
pf.step(c, CFG)
e = c.execute("SELECT * FROM pair_fund_equity").fetchone()
check("marked in cash, and said in words", e["held"] == "-" and "holding cash" in pf.render(c), pf.render(c))
a = accounting.pair_funds(c, costs.CostModel(CFG))[0]
one = costs.CostModel(CFG).round_trip(a["gross_usd"] + 100, dollar_volume=20_000_000) / 2
start = bool(pf.bullish(dict(c.execute("SELECT * FROM pair_funds").fetchone()), pf.frame(c, {"bull": "GLD", "bear": "-", "signal": "GLD",
                                                                                      "also": None}, pf.WARM, "2026-12-24")).iloc[70])
check("accounts: no open position in cash; one side owed only if the first day was in the metal",
      a["open_positions"] == 0 and abs(a["costs_open"] - one * start) < 1e-9, a)
c = db(250)
pf.step(c, CFG)
a = accounting.pair_funds(c, costs.CostModel(CFG))[0]
check("accounts: one open position in the metal", a["open_positions"] == 1 and a["costs_open"] > 0, a)
b = [x for x in baselines.run(c, CFG) if x["kind"] == "pair"][0]
hold = fall.iloc[249] / fall.iloc[70] - 1
check("baselines: the second leg returns nothing", abs(b["matched_null"] - 100 * hold / 2) < 0.6 and "random_p50" in b, (b, hold))
spec = ml._pair_spec(dict(c.execute("SELECT * FROM pair_funds").fetchone()))
check("the league's record: the metal, else cash", spec["universe"] == ["GLD"] and "else cash" in spec["entry_rule"], spec)

# --- the battery ---
c = db(also="rises")
d = sb.pair_data(c, CFG, "g", "2025-01-02", end="2026-06-30")
check("the battery reads nothing after its end and starts when the lookback is full",
      str(d["dates"][-1])[:10] == "2026-06-30" and d["start"] == str(days[60])[:10] and d["lookbacks"] == {"lookback": 60}, (d["dates"][-1], d["start"]))
px = pd.Series(d["close"], index=d["dates"])
low = db(also="falls")
d2 = sb.pair_data(low, CFG, "g", "2025-01-02", end="2026-06-30")
check("and asks the second ETF", d["rule"](px, 60).any() and not d2["rule"](px, 60).any())
s_ = sb.sleeve(c, "6", "pair:g", 1)
check("unlooked: the battery stops before 2023", s_["end"] == "2022-12-31" and s_["kind"] == "timing" and s_["metal"], s_)
c.execute("INSERT INTO stress_battery (run_at, strategy_key, test, window_end) VALUES ('x', 'pair:g', 'verdict', '2026-12-24')")
check("looked: it may read all of it", sb.sleeve(c, "6", "pair:g", 1)["end"] == "2026-12-24")

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
