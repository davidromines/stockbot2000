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

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
