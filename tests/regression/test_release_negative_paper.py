"""The 15% review's option B4 (prepared 2026-12-07): at the monthly review a holder whose own paper fund has >= N closed
trades and a negative net is released and not re-picked that day; between reviews, below N, or with a positive net it
keeps its slot; off when the setting is absent."""
import runtime  # noqa: F401
import json
import sqlite3

import slots
import strategy_diversity

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + ("" if ok else f"  ({detail})"))
    if not ok: FAILS.append(name)

def cfg(rule=True):
    rv = {"cadence": "monthly", "max_replacements": 0, "min_hold_sessions": 0, "switching_cost": 0.004,
          "se_multiple": 1.0, "se_fallback": 0.01}
    if rule:
        rv["release_negative_paper"] = {"min_closed_trades": 20}
    return {"slots": {"count": 3, "review": rv}, "ranking": {"evidence_mode": "backtest_first"}}

def row(key, score, closed, net):
    return {"strategy_key": key, "version": 1, "score": score, "eligible": True, "reasons": [], "passes_gate": True,
            "gate": None, "family": key, "forward_trades": closed, "score_se": 0.005, "risk_adj": score / 0.05,
            "sd_20": 0.05, "closed_trades": closed, "net_usd": net}

def db(days, holders):
    c = sqlite3.connect(":memory:")
    c.execute("CREATE TABLE prices (ticker TEXT, date TEXT, open REAL, high REAL, low REAL, close REAL, volume REAL)")
    for d in days:
        c.execute("INSERT INTO prices VALUES ('SPY',?,1,1,1,1,1)", (d,))
    slots.init(c)
    fp = slots.rules_fingerprint(cfg())
    for slot, key in holders.items():
        c.execute("INSERT INTO slot_assignments (at, slot_id, action, strategy_key, version, capital_usd, mode, reason, "
                  "evidence) VALUES ('2026-11-02T09:00:00+00:00',?,'ASSIGN',?,1,20,'LIVE','t',?)",
                  (slot, key, json.dumps({"rules": fp})))
    return c

strategy_diversity.lookup = lambda *a, **k: None
slots._idle_check = lambda conn, cfg, s: (lambda r: "")
NOV = [f"2026-11-{d:02d}" for d in (2, 3, 4, 5, 6, 9, 10)]
HOLD = {1: "loser", 2: "few", 3: "winner"}
ROWS = [row("loser", 0.03, 29, -10.4), row("few", 0.03, 12, -3.0), row("winner", 0.02, 25, 4.0),
        row("challenger", 0.01, 0, None)]
slots.assess = lambda conn, cfg: ROWS

slots._today = lambda: "2026-12-01"                      # the month's first session: the review
p = slots.plan(db(NOV, HOLD), cfg())
rel = {s_: why for s_, h, why in p["release"]}
check("the review releases a holder with >= 20 closed paper trades and a negative net", 1 in rel
      and "own paper record negative" in rel[1] and "29 closed trades" in rel[1], rel)
check("fewer than 20 closed trades: kept", 2 not in rel and 2 in p["keep"])
check("a positive paper record: kept", 3 not in rel and 3 in p["keep"])
check("the freed slot goes to a challenger, never back to the released strategy",
      [(a[0], a[1]["strategy_key"]) for a in p["assign"]] == [(1, "challenger")], p["assign"])

slots._today = lambda: "2026-11-11"                      # mid-month: not a review
p = slots.plan(db(NOV, HOLD), cfg())
check("between reviews the rule does nothing", not p["release"], p["release"])

slots._today = lambda: "2026-12-01"
p = slots.plan(db(NOV, HOLD), cfg(rule=False))
check("absent setting: off", not p["release"], p["release"])

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
