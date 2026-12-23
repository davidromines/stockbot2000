"""options_rules (owner 2026-12-23): the rules of thumb and the formula-driven contract choice."""
import runtime  # noqa: F401
import math

import options_rules as orl

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok: FAILS.append(name)

check("expected moves: IV / 16, / 7.21, / 3.46, within 1% of the exact square roots",
      abs(orl.expected_move_pct(0.32) - 0.02) < 1e-12 and abs(orl.expected_move_pct(0.32, "daily", exact=True)
          / orl.expected_move_pct(0.32) - 16 / math.sqrt(252)) < 1e-12
      and abs(7.21 / math.sqrt(52) - 1) < 0.001 and abs(3.46 / math.sqrt(12) - 1) < 0.002)
check("1 SD from the straddle", orl.one_sd_from_straddle(8.0) == 10.0)
check("breakevens", orl.call_breakeven(100, 3) == 103 and orl.put_breakeven(100, 3) == 97)
check("time value = premium - intrinsic (ITM call, OTM put)", orl.time_value(12, 110, 100, "C") == 2
      and orl.time_value(1.5, 110, 100, "P") == 1.5)
check("spreads: credit max loss = width - credit; debit max profit = width - debit",
      orl.credit_spread_max_loss(5, 1.5) == 3.5 and orl.debit_spread_max_profit(5, 2) == 3)
check("rough ATM theta = premium / (2 x days)", orl.atm_theta_rough(6.0, 15) == 0.2)

S = {"min_ask": 0.05, "max_spread_frac": 0.5}
def q(k, cp, bid, ask, delta, iv=0.3, exp="2026-02-20"):
    return {"expiration": exp, "strike": k, "cp": cp, "bid": bid, "ask": ask, "delta": delta, "iv": iv}
rows = [q(90, "C", 11.0, 11.2, 0.85), q(100, "C", 3.9, 4.1, 0.5), q(110, "C", 0.9, 1.0, 0.2),
        q(90, "P", 0.8, 0.9, -0.15), q(100, "P", 3.9, 4.1, -0.5), q(105, "P", 6.6, 6.8, -0.7), q(95, "P", 2.0, 2.1, -0.35)]
legs = orl.pick_formula(rows, "X", "2026-01-16", "CBE", (21, 60, 35), S, {"hold": 14, "reach": 0.5}, 100.0)
# expected move over 14 sessions = 100 x 0.3 x sqrt(14/252) = 7.07; reach = 103.5; ATM breakeven 104.1 > reach; the
# 90 call: breakeven 101.2, time value 1.2 -> chosen
check("CBE: the call whose breakeven is within half the expected move, with the least daily decay", legs
      and legs[0]["strike"] == 90, legs)
d = orl.pick_formula(rows, "X", "2026-01-16", "BCSR", (21, 60, 35), S, {"min_rr": 1.5}, 100.0)
check("BCSR: long ATM, short the nearest strike whose max profit (width - debit) >= 1.5 x debit",
      d and d[0]["strike"] == 100 and d[1]["strike"] == 110 and d[1].get("short"), d)
c = orl.pick_formula(rows, "X", "2026-01-16", "PCSR", (21, 60, 35), S, {"max_loss_x": 2.0}, 100.0)
check("PCSR: short ATM put, long the nearest lower put whose max loss (width - credit) <= 2 x credit",
      c and c[0]["strike"] == 100 and c[0].get("short") and c[1]["strike"] == 95, c)

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
