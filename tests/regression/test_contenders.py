"""Stage AQ1 (owner 2026-12-26, Addendum I: "if it has a positive P&L it's good, add it to the list"): a paper strategy is
a contender when it made money on every period it was measured on and has a stop and an exit limit; a failed battery or
second-market check moves it down and never off; a short paper record counts for as much as it is long.
Run: ./venv/bin/python tests/regression/test_contenders.py"""
import json
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import runtime  # noqa: E402,F401
import contenders as ct  # noqa: E402
import profit_rotation as pr  # noqa: E402
import slots  # noqa: E402

FAILS = []


def check(name, ok, detail=""):
    print(f"  {'ok  ' if ok else 'FAIL'}  {name}" + (f"   {detail}" if detail != "" else ""))
    if not ok:
        FAILS.append(name)


S = ct.settings({})
GOOD = {"history": (0.01, 200), "validation": (0.02, 100), "unseen": (0.015, 90), "hold": 20}

print("THE VERDICT")
v = ct.judge(GOOD, S, True, True)
check("money on every period, a stop and a limit: a contender", v["contender"] and v["checks"] == 3, v["checks"])
check("the score is its worst period per 20 sessions", abs(v["score"] - 0.01) < 1e-12, v["score"])
check("anything above 0% is enough", ct.judge({"history": (0.0001, 200), "hold": 20}, S, True, True)["contender"])
v = ct.judge({**GOOD, "validation": (-0.001, 100)}, S, True, True)
check("one losing period keeps it off", not v["contender"] and v["why"] == "lost money on validation", v["why"])
check("no price stop, or no exit limit, keeps it off", ct.judge(GOOD, S, False, True)["why"] == "no price stop"
      and ct.judge(GOOD, S, True, False)["why"] == "no exit limit")
v = ct.judge(GOOD, S, True, True, battery=False, second=False)
check("two failed checks move it down and leave it on the list", v["contender"] and v["checks"] == 1, v["checks"])
check("passed checks move it up", ct.judge(GOOD, S, True, True, battery=True, second=True)["checks"] == 5)
check("still ahead with every dead company a total loss: one more",
      ct.judge({**GOOD, "zero": (0.001, 200)}, S, True, True)["checks"] == 4)
check("nothing measured is not a contender", ct.judge({}, S, True, True)["why"] == "nothing measured yet")
v = ct.judge({"history": (0.01, 25), "hold": 20}, S, True, True)
check("too few trades in all is said so", not v["contender"] and v["why"].startswith("25 trades"), v["why"])

print("THE PAPER AND LIVE RECORDS")
v = ct.judge({**GOOD, "paper": (-0.12, 10)}, S, True, True)
check("ten bad paper days: still listed, scored below its backtest", v["contender"] and v["score"] < 0, round(v["score"], 4))
check("... and weighted by length", abs(v["score"] - (-0.12 * 10 + 0.015 * 60) / 70) < 1e-12)
check("twenty losing paper days take it off", ct.judge({**GOOD, "paper": (-0.01, 20)}, S, True, True)["why"] == "lost money on paper")
check("ten losing live trades take it off", ct.judge({**GOOD, "live": (-0.01, 10)}, S, True, True)["why"] == "lost money on live")
check("nine do not", ct.judge({**GOOD, "live": (-0.01, 9)}, S, True, True)["contender"])
a = ct.judge({"history": (0.01, 200), "hold": 40}, S, True, True)["score"]
b = ct.judge({"history": (0.01, 200), "hold": 40, "scaled": ("history",)}, S, True, True)["score"]
check("a period already per 20 sessions is not scaled again", abs(a - 0.005) < 1e-12 and abs(b - 0.01) < 1e-12, (a, b))

print("STOPS AND LIMITS")
check("an ATR stop and a time limit", ct.exits_of({"entry": 1, "risk": {"stop_atr_multiple": 3, "max_hold_days": 20}}) == (True, True))
check("no stop is seen", ct.exits_of({"entry": 1, "risk": {"max_hold_days": 20}}) == (False, True))
check("no rules at all", ct.exits_of(None) == (False, False))

print("THE LIST, FROM A DATABASE")
c = sqlite3.connect(":memory:")
c.row_factory = sqlite3.Row
slots.init(c)
c.executescript("""
DROP TABLE IF EXISTS strategy_metrics; DROP TABLE IF EXISTS slot_trades;
CREATE TABLE IF NOT EXISTS paper_runs (run_id TEXT, name TEXT, label TEXT, family TEXT, status TEXT, strategy TEXT);
CREATE TABLE IF NOT EXISTS survivorship_backtests (strategy_key TEXT, version INTEGER, mode TEXT, per_trade REAL, trades INTEGER,
                                     avg_hold_days REAL, computed_at TEXT);
CREATE TABLE IF NOT EXISTS strategy_metrics (id INTEGER PRIMARY KEY, strategy_key TEXT, version INTEGER, phase TEXT, net_usd REAL, trades INTEGER);
CREATE TABLE IF NOT EXISTS holdout_results (strategy_key TEXT, version INTEGER, per_trade REAL, trades INTEGER);
CREATE TABLE IF NOT EXISTS stress_battery (run_at TEXT, strategy_key TEXT, version INTEGER, test TEXT, passes INTEGER, detail TEXT,
                             window_start TEXT, window_end TEXT);
CREATE TABLE IF NOT EXISTS second_market (run_at TEXT, strategy_key TEXT, version INTEGER, test TEXT, passes INTEGER);
CREATE TABLE IF NOT EXISTS prices (ticker TEXT, date TEXT, close REAL);
CREATE TABLE IF NOT EXISTS pair_funds (name TEXT, label TEXT, status TEXT);
CREATE TABLE IF NOT EXISTS pair_fund_equity (name TEXT, date TEXT, equity_usd REAL);
CREATE TABLE IF NOT EXISTS slot_trades (id INTEGER PRIMARY KEY, mode TEXT, slot_id INTEGER, symbol TEXT, action TEXT, price REAL,
                          strategy_key TEXT, reason TEXT, at TEXT);
""")
RISK = {"stop_atr_multiple": 3, "max_hold_days": 20}
G = {k: {"entry": k, "exit": k, "risk": RISK} for k in ("aa", "bb", "cc", "dd")}
G["dd"] = {"entry": "dd", "exit": "dd", "risk": {"max_hold_days": 20}}
for k in G:
    c.execute("INSERT INTO paper_runs VALUES (?,?,?,?,?,?)", (k, f"name {k}", None, "kf_x", "open", json.dumps(G[k])))
    c.execute("INSERT INTO factory_paper_link VALUES (?,?,?,?)", (f"fx_{k}", 1, k, "2026-10-01"))
    c.execute("INSERT INTO survivorship_backtests VALUES (?,?,?,?,?,?,?)", (f"fx_{k}", 1, "as_is", 0.02, 100, 20, "2026-01-01"))
c.execute("INSERT INTO paper_runs VALUES ('rr','replica',NULL,'replica','open','{}')")
c.execute("INSERT INTO paper_runs VALUES ('mm','the score model',NULL,'model','open','model')")
c.execute("INSERT INTO strategy_metrics (strategy_key, version, phase, net_usd, trades) VALUES ('fx_bb',1,'validation',20,100)")
c.execute("INSERT INTO strategy_metrics (strategy_key, version, phase, net_usd, trades) VALUES ('fx_cc',1,'validation',-20,100)")
c.execute("INSERT INTO stress_battery VALUES ('2026-12-24','paper:aa',1,'verdict',0,'{}',NULL,NULL)")
c.executemany("INSERT INTO prices VALUES ('SPY',?,1)", [(f"2018-{m:02d}-{d:02d}",) for m in range(1, 13) for d in range(1, 21)])
c.execute("INSERT INTO pair_funds VALUES ('gold','Gold or cash','open')")
c.execute("INSERT INTO stress_battery VALUES ('2026-12-24','pair:gold',1,'verdict',1,?,'2018-01-01','2018-12-31')",
          (json.dumps({"net": 0.24, "trades": 6}),))
c.executemany("INSERT INTO slot_trades (mode, slot_id, symbol, action, price, strategy_key, reason, at) VALUES (?,?,?,?,?,?,?,?)", [
    ("LIVE", 2, "AAA", "OPEN", 10, "paper:bb", "", "2026-12-01"), ("LIVE", 2, "BBB", "OPEN", 10, "paper:bb", "", "2026-12-01"),
    ("LIVE", 2, "AAA", "CLOSE", 11, "paper:bb", "", "2026-12-05"), ("LIVE", 2, "BBB", "CLOSE", 9.5, "paper:bb", "", "2026-12-05")])
CFG = {"risk": {"position_size_usd": 20, "stop_loss_type": "atr", "stop_loss_atr_multiple": 2.0, "stop_loss_fixed_pct": 8.0}, "slots": {"count": 3}, "labeling": {"horizon_days": 5}, "profit_rotation": {"since": "2026-09-28"}}
pr.honest = lambda conn, cfg: {"aa": {"mean": 1.5, "dates": 5}}
rows = {r["key"]: r for r in ct.build(c, CFG)}
check("replicas are never listed; the pair fund is", set(rows) == {"paper:aa", "paper:bb", "paper:cc", "paper:dd", "paper:mm", "pair:gold"}, set(rows))
check("the score model: its stop and limit are paper_trading's, and no slot can trade it",
      ct.exits_of(ct.rules_of(c, CFG, "paper:mm", 1)[0]) == (True, True) and ct.rules_of(c, CFG, "paper:mm", 1)[1] is False
      and ct.rules_of(c, CFG, "paper:aa", 1)[1] is True and rows["paper:mm"]["why"] == "nothing measured yet", rows["paper:mm"]["why"])
check("good numbers do not list a kind no slot can trade", ct.judge(
    {"history": (0.02, 500), "hold": 20}, ct.settings(CFG), True, True, tradable=False)["why"] == "the slots cannot trade this kind")
check("dollars on $20 trades become a fraction", abs(rows["paper:bb"]["ev"]["validation"][0] - 0.01) < 1e-12)
check("the paper mean, in per cent, becomes a fraction", rows["paper:aa"]["ev"]["paper"] == (0.015, 5))
check("live trades of one slot are kept apart by symbol",
      [round(x, 3) for x, _ in ct.live_record(c)["paper:bb"]] == [0.1, -0.05])
check("a two-way fund's months stand for its trades", rows["pair:gold"]["ev"]["history"] == (0.24 * 20 / 240, 12),
      rows["pair:gold"]["ev"]["history"])
check("the loser and the one without a stop are off", rows["paper:cc"]["why"] == "lost money on validation"
      and rows["paper:dd"]["why"] == "no price stop", (rows["paper:cc"]["why"], rows["paper:dd"]["why"]))
check("a failed battery: on the list, last", rows["paper:bb"]["rank"] == 1 and rows["paper:aa"]["rank"] == 2,
      {k: r["rank"] for k, r in rows.items()})

lst = ct.build(c, CFG)
ct.record(c, CFG, lst, "2026-12-26")
ct.record(c, CFG, lst, "2026-12-26")
check("a rerun replaces its own night", c.execute("SELECT COUNT(*) FROM contenders").fetchone()[0] == 2)
check("stored() gives the newest list, best first", ct.stored(c) == [("paper:bb", 1), ("paper:aa", 1)], ct.stored(c))
check("... cut to a length", ct.stored(c, 1) == [("paper:bb", 1)])
check("the page and the audit print", "name bb" in ct.render(lst) and "paper:dd" in ct.audit(c, CFG, lst))
check("no list yet: empty, no error", ct.stored(sqlite3.connect(":memory:")) == [])

print("\n  ALL PASS" if not FAILS else f"\n  {len(FAILS)} FAILURE(S): {FAILS}")
raise SystemExit(1 if FAILS else 0)
