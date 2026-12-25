"""The honest record (team review 2026-12-16, P2.1), in shadow beside the profit rotation. Pinned: open positions count,
valued at the latest close less the fund's own trade cost (a take-profit rule that closes winners and keeps losers no
longer looks good); >= 20 independent entry dates; the t must beat luck among every candidate; a qualifier correlated
above the cap with a better one is skipped; it writes its own table and never a slot assignment."""
import runtime  # noqa: F401
import sqlite3
from datetime import date, timedelta

import profit_rotation as pr
import slots

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok: FAILS.append(name)

c = sqlite3.connect(":memory:")
c.row_factory = sqlite3.Row
c.executescript("""
CREATE TABLE paper_runs (run_id TEXT, name TEXT, status TEXT, label TEXT, family TEXT);
CREATE TABLE paper_trades_restated (version TEXT, run_id TEXT, ticker TEXT, entry_date TEXT, net_pct REAL, cost_pct REAL,
                                    net_usd REAL);
CREATE TABLE paper_positions (run_id TEXT, ticker TEXT, entry_date TEXT, entry_price REAL, shares REAL, stop_price REAL,
                              days_held INTEGER, fill_basis TEXT, fill_date TEXT);
CREATE TABLE prices (ticker TEXT, date TEXT, open REAL, close REAL);
CREATE TABLE paper_equity (run_id TEXT, date TEXT, equity_usd REAL);
""")
D = [(date(2026, 10, 1) + timedelta(days=i)).isoformat() for i in range(40)]
for d in D:
    c.execute("INSERT INTO prices VALUES ('LOS', ?, 10, 10)", (d,))
c.execute("INSERT INTO prices VALUES ('LOS', '2026-12-16', 5, 5)")             # the open losers are down 50%
import random
random.seed(1)
for rid in ("win", "twin", "tp", "few", "noise"):
    c.execute("INSERT INTO paper_runs VALUES (?, ?, 'open', ?, 'f')", (rid, rid, rid))
for i, d in enumerate(D):
    for rid, v in (("win", 2.0 + 0.1 * (i % 3)), ("twin", 2.0 + 0.1 * (i % 3)), ("noise", random.gauss(0, 3))):
        c.execute("INSERT INTO paper_trades_restated VALUES ('v2_next_open', ?, 'X', ?, ?, 0.2, 1)", (rid, d, v))
    c.execute("INSERT INTO paper_trades_restated VALUES ('v2_next_open', 'tp', 'X', ?, 3.0, 0.2, 1)", (d,))
    c.execute("INSERT INTO paper_positions VALUES ('tp', 'LOS', ?, 10, 1, 0, 1, NULL, NULL)", (d,))
    for rid in ("win", "twin", "noise"):                      # win and twin move together
        c.execute("INSERT INTO paper_equity VALUES (?, ?, ?)", (rid, d, 100 + i + (i % 4) * (0.5 if rid != "noise" else -1)))
for d in D[:5]:
    c.execute("INSERT INTO paper_trades_restated VALUES ('v2_next_open', 'few', 'X', ?, 9.0, 0.2, 1)", (d,))
c.commit()

cfg = {"profit_rotation": {"enabled": True, "since": "2026-09-28", "slots": [2, 3]}}
hv = pr.honest(c, cfg)
check("closed-only, 'tp' looks good (+3% on every trade); marked with its open losers it does not",
      hv["tp"]["mean"] < 0 and hv["tp"]["open"] == 40 and not hv["tp"]["qualifies"], hv["tp"])
check("open positions carry the fund's own trade cost", abs(hv["tp"]["mean"] - ((3.0 + (-50 - 0.2)) / 2)) < 1e-6,
      hv["tp"]["mean"])
check("5 entry dates is not a record", not hv["few"]["qualifies"] and "entry dates" in hv["few"]["why"])
from forward_stats import luck_threshold
check("the luck bar is for every candidate (5 here)", abs(hv["win"]["bar"] - luck_threshold(5)) < 1e-9)
check("a steady winner qualifies", hv["win"]["qualifies"], hv["win"])
check("noise does not", not hv["noise"]["qualifies"], hv["noise"])

slots.current = lambda conn, cfg: {2: {"strategy_key": "paper:tp"}}
hp = pr.honest_plan(c, cfg)
check("of two correlated qualifiers, one is chosen", [r["key"] for r in hp["chosen"]] in (["paper:win"], ["paper:twin"]),
      [r["key"] for r in hp["chosen"]])
check("the other is marked as skipped for correlation",
      any("correlated" in r["why"] for r in hp["qualifiers"]), [r["why"] for r in hp["qualifiers"]])
check("every holder gets its honest verdict", hp["holders"][0][:2] == (2, "paper:tp")
      and not hp["holders"][0][2]["qualifies"])
c.execute("CREATE TABLE slot_assignments (id INTEGER PRIMARY KEY, slot_id INTEGER)")
pr.record_honest(c, cfg, hp)
check("recorded in rotation_honest", c.execute("SELECT COUNT(*) FROM rotation_honest").fetchone()[0] == 5)
check("and never a slot assignment", c.execute("SELECT COUNT(*) FROM slot_assignments").fetchone()[0] == 0)
check("the report says whether the rule is live", "changes nothing" in pr.render_honest(hp)
      and "runs the rotation" in pr.render_honest(hp, live=True))

# --- the same trades counted by day (Stage AJ2, shadow) ---------------------------------------------------------------------
d = sqlite3.connect(":memory:")
d.row_factory = sqlite3.Row
d.executescript("""
CREATE TABLE paper_runs (run_id TEXT, name TEXT, status TEXT, label TEXT, family TEXT);
CREATE TABLE paper_trades_restated (version TEXT, run_id TEXT, ticker TEXT, entry_date TEXT, exit_date TEXT, entry_open_next REAL,
                                    exit_open_next REAL, net_pct REAL, cost_pct REAL);
CREATE TABLE paper_positions (run_id TEXT, ticker TEXT, entry_date TEXT, entry_price REAL, shares REAL, stop_price REAL,
                              days_held INTEGER, fill_basis TEXT, fill_date TEXT);
CREATE TABLE prices (ticker TEXT, date TEXT, open REAL, close REAL);
CREATE TABLE paper_equity (run_id TEXT, date TEXT, equity_usd REAL);
""")
up = [100 * 1.01 ** i for i in range(40)]                      # opens at yesterday's close, gains 1% by the close
for i, x in enumerate(D):
    d.execute("INSERT INTO prices VALUES ('SPY', ?, 1, 1)", (x,))
    d.execute("INSERT INTO prices VALUES ('UP', ?, ?, ?)", (x, up[i - 1] if i else 100, up[i]))
    # split 2 for 1 after the trade was restated: the stored prices are twice today's series
    d.execute("INSERT INTO prices VALUES ('SPL', ?, 50, 50)", (x,))
for rid in ("f", "g"):
    d.execute("INSERT INTO paper_runs VALUES (?, ?, 'open', ?, 'x')", (rid, rid, rid))
# decided on day 2 and day 5: bought at the open of day 3, sold at the open of day 6
d.execute("INSERT INTO paper_trades_restated VALUES ('v2_next_open', 'f', 'UP', ?, ?, ?, ?, ?, 0.2)",
          (D[2], D[5], up[2], up[5], (up[5] / up[2] - 1) * 100 - 0.2))
d.execute("INSERT INTO paper_positions VALUES ('f', 'UP', ?, ?, 1, 0, 1, 'next_open', ?)", (D[9], up[9], D[10]))
d.execute("INSERT INTO paper_trades_restated VALUES ('v2_next_open', 'g', 'SPL', ?, ?, 100, 100, -0.2, 0.2)", (D[2], D[20]))
seen = {}
import overlap_t as ot
_t0 = ot.daily_t
ot.daily_t = lambda pnl: (seen.setdefault(len(seen), pnl), _t0(pnl))[1]
rec = pr.daily_record(d, cfg)
ot.daily_t = _t0
pf, pg = seen[0], seen[1]
hv2 = pr.honest(d, cfg)
check("a fund's daily profits add up to what the honest record counts, open trades and costs included",
      abs(rec["f"]["total"] - hv2["f"]["mean"] * 2) < 1e-9, (rec["f"], hv2["f"]["mean"]))
check("the record starts at the first fill, costs on that day", len(pf) == 37 and abs(pf[0] - (1 - 0.2)) < 1e-9, list(pf[:3]))
check("nothing is earned after the sale at the open and before the next purchase", abs(pf[3]) < 1e-9 and abs(pf[4]) < 1e-9
      and abs(pf[7] - (1 - 0.2)) < 1e-9, list(pf[:9]))
check("a split after the restatement does not show as a loss and a gain", abs(pg[0] + 0.2) < 1e-9 and abs(pg[1:]).max() < 1e-9, list(pg))
hp["all"]["win"].update(t_adj=1.25, p_adj=0.11)
c.execute("DROP TABLE rotation_honest")                        # a table from before the daily t
c.execute("""CREATE TABLE rotation_honest (as_of TEXT, run_id TEXT, closed INTEGER, open INTEGER, dates INTEGER, mean REAL,
             h1 REAL, h2 REAL, t REAL, bar REAL, qualifies INTEGER, chosen INTEGER, holder_slot INTEGER, why TEXT,
             PRIMARY KEY (as_of, run_id))""")
c.execute("INSERT INTO rotation_honest (as_of, run_id, t) VALUES ('2026-12-24', 'win', 5)")
pr.record_honest(c, cfg, hp)
got = {(r["as_of"] == "2026-12-24", r["run_id"]): (r["t"], r["t_adj"], r["p_adj"]) for r in c.execute("SELECT * FROM rotation_honest")}
check("the daily t is stored beside the live one; older nights keep theirs", got[(True, "win")] == (5, None, None)
      and got[(False, "win")][1:] == (1.25, 0.11) and got[(False, "noise")][1] is None, got)
txt = pr.render_by_day(hp, cfg)
check("the page says it changes nothing and how many clear the bar", "changes nothing" in txt and "0 of 1 funds" in txt, txt)

# --- the honest record runs the rotation (owner 2026-12-23, from 12-24) ----------------------------------------------------
c.execute("CREATE TABLE IF NOT EXISTS slot_assignments (id INTEGER PRIMARY KEY, slot_id INTEGER, at TEXT, action TEXT, "
          "strategy_key TEXT, version INTEGER, capital_usd REAL, mode TEXT, reason TEXT, evidence TEXT)")
slots.current = lambda conn, cfg: {2: {"strategy_key": "paper:tp"}, 3: {"strategy_key": "paper:win"}}
HC = {"profit_rotation": {"enabled": True, "since": "2026-09-28", "slots": [2, 3], "rule": "honest",
                          "honest_from": "2000-01-01", "min_trades": 1, "min_days": 1, "max_changes": 2}}
p = pr.plan(c, HC)
check("honest rule: a holder that clears the bar keeps its slot", (3, "paper:win") in p["keep"], p["keep"])
check("one that does not (closed-only it looks good) is released", [x[1] for x in p["release"]] == ["paper:tp"], p["release"])
check("its slot goes to the next honest qualifier not in a correlated group with a holder",
      not p["assign"] or p["assign"][0][1] not in ("paper:win", "paper:twin"), p["assign"])
p2 = pr.plan(c, {"profit_rotation": {**HC["profit_rotation"], "honest_from": "2999-01-01"}})
check("before honest_from the closed-trade rule still decides (tp's +3% closed trades keep it)",
      (2, "paper:tp") in p2["keep"], p2)

# the buffer: a holder keeps its slot down to 90% of the bar; a newcomer needs the full bar
r0 = pr.honest(c, cfg)["win"]
check("keeps is looser than qualifies (keep_ratio 0.9)", r0["keeps"] or not r0["qualifies"])
_h = pr.honest
pr.honest = lambda conn, cfg: {k: ({**v, "qualifies": False, "keeps": True, "why": "t just under the bar"}
                                   if k == "win" else v) for k, v in _h(conn, cfg).items()}
p3 = pr.plan(c, HC)
check("a holder just under the bar (inside the buffer) keeps its slot", (3, "paper:win") in p3["keep"], p3["keep"])
check("...but is not a candidate for a free slot", "paper:win" not in [x[1] for x in p3["assign"]])
pr.honest = _h

# --- live replicas (P2.2) -------------------------------------------------------------------------------------------------
import json
import league
import paper_trading as pt
r2 = sqlite3.connect(":memory:")
r2.row_factory = sqlite3.Row
r2.execute("CREATE TABLE prices (ticker TEXT, date TEXT, open REAL, close REAL)")
r2.execute("INSERT INTO prices VALUES ('SPY', '2026-12-16', 1, 1)")
pt.init(r2)
league.init(r2)
G = {"entry": {"op": "gt", "a": "rsi_14", "b": 70}, "exit": {"op": "lt", "a": "rsi_14", "b": 30},
     "risk": {"stop_atr_multiple": 3.0, "max_open_positions": 20}}
RC = {"risk": {"position_size_usd": 20, "max_open_positions": 24}, "paper": {"positions": 20},
      "slots": {"basket": {"k": 4}}, "profit_rotation": {"enabled": True, "since": "2026-09-28", "slots": [2]}}
parent = pt.start(r2, RC, "Lab abc", strategy=json.dumps(G))
model = pt.start(r2, RC, "classifier", strategy="model")
rep = pr.ensure_replicas(r2, RC, [f"paper:{parent}", f"paper:{model}", f"paper:{parent}"])
check("one replica per genome fund (a duplicate key opens nothing more; the classifier is not a genome)",
      [x[2] for x in rep] == ["opened", "not a genome fund: no replica"], rep)
row = r2.execute("SELECT * FROM paper_runs WHERE run_id=?", (rep[0][1],)).fetchone()
g = json.loads(row["strategy"])
check("the replica holds 4 names, with capital for exactly 4 at the paper position size",
      g["risk"]["max_open_positions"] == 4 and row["capital_usd"] == 80 and row["family"] == "replica", dict(row))
check("its exits and stop are the parent's", g["exit"] == G["exit"] and g["risk"]["stop_atr_multiple"] == 3.0)
check("registered with the parent as its ancestor",
      r2.execute("SELECT parent_key FROM league_strategies WHERE strategy_key=?", (f"paper:{rep[0][1]}",)).fetchone()[0]
      == f"paper:{parent}")
check("a second night opens nothing new", pr.ensure_replicas(r2, RC, [f"paper:{parent}"])[0][2] == "already open")
check("a dry run writes nothing", pr.ensure_replicas(r2, RC, [f"paper:{model}"], apply_=False)[0][2]
      == "not a genome fund: no replica" and r2.execute("SELECT COUNT(*) FROM paper_runs").fetchone()[0] == 3)
import slots as _sl
check("replicas are never slot candidates (research-only source)",
      "live_replica_v1" in _sl.settings({}).get("research_only_sources", []))

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
