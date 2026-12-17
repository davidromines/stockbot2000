"""The holders' one look at the sealed window (team review 2026-12-16, P2.3). Pinned: the experiment is registered
(locked) over today's rotation holders with its pass rule before any look; a dry call registers and runs nothing; a
second registration reuses the first; a strategy version that already had its look is refused."""
import runtime  # noqa: F401
import json
import sqlite3

import experiment_registry as er
import holdout
import slots

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok: FAILS.append(name)

c = sqlite3.connect(":memory:")
c.row_factory = sqlite3.Row
c.execute("CREATE TABLE prices (ticker TEXT, date TEXT, close REAL)")
c.execute("INSERT INTO prices VALUES ('SPY', '2026-12-16', 1)")
c.execute("CREATE TABLE paper_runs (run_id TEXT, strategy TEXT)")
c.execute("CREATE TABLE league_strategies (strategy_key TEXT, version INTEGER)")
G = {"entry": {"op": "gt"}, "exit": {"op": "lt"}, "risk": {"stop_atr_multiple": 3}}
for rid in ("aaa", "bbb"):
    c.execute("INSERT INTO paper_runs VALUES (?, ?)", (rid, json.dumps(G)))
c.execute("INSERT INTO paper_runs VALUES ('mdl', 'model')")
cfg = {"profit_rotation": {"enabled": True, "slots": [2, 3, 4]}}
slots.current = lambda conn, cfg: {2: {"strategy_key": "paper:aaa"}, 3: {"strategy_key": "paper:mdl"},
                                   4: {"strategy_key": "paper:bbb"}, 1: {"strategy_key": "pair:nasdaq_ghm"}}
hs = holdout.holders(c, cfg)
check("holders: the rotation slots held by genome funds", [(sl, k) for sl, k, _, _ in hs]
      == [(2, "paper:aaa"), (4, "paper:bbb")], hs)
out = holdout.sealed_holders(c, cfg, apply_=False)
e = er.get(c, holdout.SEALED_EXP)
check("registered (locked) before any look, nothing evaluated", e["status"] == er.REGISTERED
      and out["holders"] == ["paper:aaa", "paper:bbb"]
      and c.execute("SELECT COUNT(*) FROM holdout_results").fetchone()[0] == 0, (e["status"], out))
spec = json.loads(e["spec"])
check("the pass rule and the one-look policy are in the locked spec",
      spec["pass_rule"] == holdout.SEALED_PASS and "one look" in spec["stopping_rule"])
slots.current = lambda conn, cfg: {2: {"strategy_key": "paper:bbb"}}
check("a later call reuses the registered holders (the sample does not move)",
      holdout.sealed_holders(c, cfg, apply_=False)["holders"] == ["paper:aaa", "paper:bbb"])
c.execute("INSERT INTO holdout_results (strategy_key, version, window_start, window_end, evaluated_at) "
          "VALUES ('paper:aaa', 1, '2023-01-01', '2026-12-16', 't')")
try:
    holdout.evaluate(c, {"risk": {"position_size_usd": 20}}, "paper:aaa", 1, None, "2026-12-16", genome=G)
    check("a second look is refused", False)
except RuntimeError:
    check("a second look is refused", True)

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
