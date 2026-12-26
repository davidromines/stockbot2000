"""The nightly profit rotation (owner 2026-12-08): models qualify on their own closed paper trades (enough trades and
days, above zero overall and in both halves); a holder that stops qualifying is replaced by the next best; a holder
that still qualifies is never swapped; empty slots are filled; releases per night are capped; rotation slots behave like
pinned ones (LIVE buys, own stops)."""
import runtime  # noqa: F401
import sqlite3

import profit_rotation as pr
import slot_trader as st
import slots
from universe import load_config

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok: FAILS.append(name)

CFG = {"slots": {"count": 4, "capital_per_slot": 12.5, "entry_modes": ["SHADOW"]},
       "profit_rotation": {"enabled": True, "slots": [2, 3, 4], "since": "2026-09-28", "min_trades": 30, "min_days": 10,
                           "max_changes": 2}}
c = sqlite3.connect(":memory:")
c.row_factory = sqlite3.Row
slots.init(c)
c.execute("CREATE TABLE paper_runs (run_id TEXT, name TEXT, label TEXT, family TEXT, status TEXT)")
c.execute("CREATE TABLE paper_trades_restated (version TEXT, run_id TEXT, entry_date TEXT, net_pct REAL, net_usd REAL)")
c.execute("CREATE TABLE IF NOT EXISTS league_strategies (strategy_key TEXT, version INTEGER, name TEXT)")
days = [f"2026-10-{d:02d}" for d in range(1, 31)]
def fund(rid, first, second, n_per_day=2, status="open", start="2026-10-01"):
    c.execute("INSERT INTO paper_runs VALUES (?,?,?,?,?)", (rid, f"Lab {rid}: (rule)", None, "lab_search", status))
    for i, d in enumerate(x for x in days if x >= start):
        for _ in range(n_per_day):
            pct = first if i < 15 else second
            c.execute("INSERT INTO paper_trades_restated VALUES ('v2_next_open',?,?,?,?)", (rid, d, pct, pct / 5))
fund("aaa", 2.0, 2.5)                 # strong and steady
fund("bbb", 1.0, 1.2)                 # good
fund("ccc", 3.0, -2.0)                # was good, now losing in the second half: stops qualifying
fund("ddd", 1.5, 1.4)                 # the next best
fund("eee", 0.5, 0.6, n_per_day=1, start="2026-10-25")   # too few trades and days
fund("fff", 4.0, 4.0, status="closed")                    # closed fund
c.execute("INSERT INTO paper_trades_restated VALUES ('v2_next_open','aaa','2026-09-24',50.0,10.0)")  # replay: ignored
for sl, k in ((2, "paper:aaa"), (3, "paper:ccc")):
    c.execute("INSERT INTO slot_assignments (at, slot_id, action, strategy_key, version, capital_usd, mode, reason) "
              "VALUES ('2026-10-01T00:00:00', ?, 'ASSIGN', ?, 1, 12.5, 'LIVE', 't')", (sl, k))
c.commit()

ev = pr.evaluate(c, CFG)
check("a steady model qualifies", ev["aaa"]["qualifies"] and ev["aaa"]["trades"] == 60, ev["aaa"])
check("entries before `since` are left out", ev["aaa"]["mean"] < 3, ev["aaa"]["mean"])
check("a model losing in its second half does not qualify", not ev["ccc"]["qualifies"] and "half" in ev["ccc"]["why"])
check("too few trades does not qualify", not ev["eee"]["qualifies"] and "trades" in ev["eee"]["why"], ev["eee"]["why"])
check("a closed fund does not qualify", not ev["fff"]["qualifies"])
check("the name drops the rule text", ev["aaa"]["name"] == "Lab aaa")

p = pr.plan(c, CFG)
check("a qualifying holder is kept", (2, "paper:aaa") in p["keep"], p["keep"])
check("a holder that stopped qualifying is released", [(s_, k) for s_, k, _ in p["release"]] == [(3, "paper:ccc")])
assigned = {s_: k for s_, k, _, _ in p["assign"]}
check("its slot and the empty slot get the next best, by consistency, never a held one",
      set(assigned) == {3, 4} and set(assigned.values()) == {"paper:ddd", "paper:bbb"} and "paper:aaa" not in assigned.values(),
      assigned)

sent = []
pr.apply(c, CFG, send=sent.append)
cur = slots.current(c, CFG)
check("apply records the changes", cur[3]["strategy_key"] in ("paper:ddd", "paper:bbb") and cur[4] is not None, cur)
check("the owner is told what changed", len(sent) == 1 and "out" in sent[0] and "in " in sent[0], sent)
check("the next night changes nothing", pr.apply(c, CFG, send=sent.append)["release"] == [] and len(sent) == 1)

cap = {**CFG, "profit_rotation": {**CFG["profit_rotation"], "max_changes": 1}}
c2 = sqlite3.connect(":memory:"); c2.row_factory = sqlite3.Row
slots.init(c2)
for stmt in ("CREATE TABLE paper_runs (run_id TEXT, name TEXT, label TEXT, family TEXT, status TEXT)",
             "CREATE TABLE paper_trades_restated (version TEXT, run_id TEXT, entry_date TEXT, net_pct REAL, net_usd REAL)"):
    c2.execute(stmt)
c, saved = c2, c
fund("x1", -1.0, -1.0); fund("x2", -1.0, -1.0); fund("ok", 2.0, 2.0)
for sl, k in ((2, "paper:x1"), (3, "paper:x2")):
    c2.execute("INSERT INTO slot_assignments (at, slot_id, action, strategy_key, version, capital_usd, mode, reason) "
               "VALUES ('2026-10-01T00:00:00', ?, 'ASSIGN', ?, 1, 12.5, 'LIVE', 't')", (sl, k))
c2.commit()
p2 = pr.plan(c2, cap)
check("releases per night are capped", len(p2["release"]) == 1 and (3, "paper:x2") in p2["keep"], p2)

check("rotation slots behave like pinned ones", slots.owner_slots(CFG) == {2, 3, 4} and slots.reserved(CFG) >= {2, 3, 4}
      and st.entries_allowed(CFG, "LIVE", 3) and not st.entries_allowed(CFG, "LIVE", 1))
check("disabled: no rotation slots", slots.rotation_slots({"profit_rotation": {"enabled": False, "slots": [2]}}) == set())
live = load_config()
check("live config (owner 12-26): the contender rule fills all ten slots; only the factor basket keeps its slot while it makes money",
      slots.rotation_slots(live) == set(range(1, 11)) and not slots.pinned(live)
      and live["profit_rotation"].get("rule") == "contenders"
      and live["profit_rotation"]["contenders"]["owner_keep"] == ["paper:589c667aa545"])

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
