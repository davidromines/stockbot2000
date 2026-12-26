"""
remeasure.py: strategies whose results rest on corrected data are measured again, the old rows are kept, an interrupted
run carries on where it stopped, and rejected strategies come back once, as a new version. In-memory only.
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import json
import sqlite3

import factory_pipeline as fp
import holdout
import league
import remeasure as rm
import simulator
import strategy_objects as so
import survivorship_backtest as sb

FAILS = []
OLD = "2026-12-01T00:00:00+00:00"


def check(name, ok, detail=""):
    print(f"  {'ok  ' if ok else 'FAIL'} {name} {detail}")
    if not ok:
        FAILS.append(name)


c = sqlite3.connect(":memory:")
c.row_factory = sqlite3.Row
so.init(c), holdout.init(c), sb.init(c)
c.executescript("""CREATE TABLE prices (ticker TEXT, date TEXT); INSERT INTO prices VALUES ('SPY', '2026-12-24');
CREATE TABLE factory_paper_link (strategy_key TEXT, version INTEGER, run_id TEXT);
CREATE TABLE stress_battery (strategy_key TEXT, version INTEGER, verdict TEXT);
CREATE TABLE second_market (strategy_key TEXT, version INTEGER, verdict TEXT);
CREATE TABLE contenders (as_of TEXT, strategy_key TEXT, version INTEGER, rank INTEGER);""")


def make(key, col, hold=20, decision=None):
    g = {"entry": {"op": "gt", "args": [{"op": "rank", "args": [{"col": col}]}, {"const": 0.8}]},
         "exit": {"op": "lt", "args": [{"col": "close"}, {"const": 0.0}]}, "risk": {"max_hold_days": hold, "stop_atr_multiple": 3.0}}
    v = so.register(c, {"strategy_key": key, "name": key, "family": "f", "league": "value", "source": "factory_template",
                        "genome": g, "data_requirements": ["prices"]})["version"]
    if decision:
        so.decide(c, key, v, "REJECT", decision, to_state="REJECTED")
    return v




calls = []


def fake_sim(g, p, cm, size, max_entries=None):
    calls.append(p)
    return {"net_pnl_usd": 30.0, "gross_pnl_usd": 31.0, "costs_usd": 1.0, "n_trades": 100, "win_rate": 0.6}


simulator.simulate = fake_sim
fp.panel = lambda conn, cfg, w, need, cols=None: (tuple(w), frozenset(cols or ()))
cfg = {"factory": {"backtest_window": ["2016-01-01", "2019-12-31"], "validation_window": ["2020-01-01", "2022-12-31"]},
       "risk": {"position_size_usd": 20.0}, "costs": {}}
import costs                                                  # noqa: E402
costs.CostModel = lambda cfg: None

# --- which strategies -------------------------------------------------------------------------------------------------
for k, col in (("fx_a", "earnings_yield"), ("fx_b", "book_to_market"), ("fx_c", "rsi_14")):
    make(k, col)
c.execute("INSERT INTO factory_paper_link VALUES ('fx_b', 1, 'run_b')")
c.execute("INSERT INTO contenders VALUES ('2026-12-26', 'paper:run_b', 1, 1)")
got = rm.affected(c, "market_values", ("DISCOVERED",))
check("only strategies that read a corrected column", {x[0] for x in got} == {"fx_a", "fx_b"}, str([x[0] for x in got]))
check("the best contender first, also when it is listed as its paper fund", got[0][0] == "fx_b")
make("fx_i", "inst_best_holders")
check("a correction can name its columns by how they begin", [x[0] for x in rm.affected(c, "investors", ("DISCOVERED",))] == ["fx_i"])
check("and a strategy that reads none of them is not in it", {x[0] for x in rm.affected(c, "filings", ("DISCOVERED",))} == {"fx_a", "fx_b"})
check("a state that was not asked for is left out", rm.affected(c, "market_values", ("PAPER",)) == [])

# --- the old rows are kept --------------------------------------------------------------------------------------------
win = json.dumps(["2016-01-01", "2019-12-31"])
for k in ("fx_a", "fx_b", "fx_c"):
    so.record_metrics(c, k, 1, "backtest", net_usd=80.0, trades=100)
    so.record_metrics(c, k, 1, "validation", net_usd=-20.0, trades=100)
    c.execute("INSERT INTO survivorship_backtests (strategy_key, version, mode, generator, window, trades, per_trade, computed_at) "
              "VALUES (?, 1, 'zero', 'g', ?, 100, 0.04, ?)", (k, win, OLD))
    c.execute("INSERT INTO holdout_results (strategy_key, version, window_start, window_end, trades, net_usd, per_trade, evaluated_at) "
              "VALUES (?, 1, '2023-01-01', '2026-12-01', 50, 40, 0.04, ?)", (k, OLD))
c.executemany("INSERT INTO stress_battery VALUES (?, 1, 'PASS')", [("fx_a",), ("paper:run_b",), ("fx_c",)])
c.execute("INSERT INTO second_market VALUES ('fx_a', 1, 'HOLDS')")
c.commit()
since = rm.archive(c, "market_values", got)
kept = {(r[0], r[1]) for r in c.execute("SELECT source, strategy_key FROM superseded_results")}
check("dead-company and unseen rows copied", {("survivorship_backtests", "fx_a"), ("holdout_results", "fx_b")} <= kept)
check("battery and second-market verdicts copied, the paper fund's too",
      {("stress_battery", "fx_a"), ("stress_battery", "paper:run_b"), ("second_market", "fx_a")} <= kept)
check("those verdicts are open again; an unaffected one stays",
      [r[0] for r in c.execute("SELECT strategy_key FROM stress_battery")] == ["fx_c"]
      and c.execute("SELECT COUNT(*) FROM second_market").fetchone()[0] == 0)
n = c.execute("SELECT COUNT(*) FROM superseded_results").fetchone()[0]
c.execute("INSERT INTO stress_battery VALUES ('fx_a', 1, 'FAIL')")
check("a second call copies nothing and leaves the new verdicts", rm.archive(c, "market_values", got) == since
      and c.execute("SELECT COUNT(*) FROM superseded_results").fetchone()[0] == n
      and c.execute("SELECT verdict FROM stress_battery WHERE strategy_key='fx_a'").fetchone()[0] == "FAIL")

# --- the windows ------------------------------------------------------------------------------------------------------
check("both windows are measured again", rm.windows(c, cfg, "market_values", got) == 4 and len(calls) == 4)
check("the newest row is the corrected one, the old one is still there",
      so.latest_metrics(c, "fx_a", 1, "validation")["net_usd"] == 30.0
      and c.execute("SELECT COUNT(*) FROM strategy_metrics WHERE strategy_key='fx_a' AND phase='validation'").fetchone()[0] == 2)
check("an interrupted run does not repeat them", rm.windows(c, cfg, "market_values", got) == 0 and len(calls) == 4)

# --- the companies that died ------------------------------------------------------------------------------------------
W = ("2016-01-01", "2019-12-31")
check("a row from before the correction counts as not done", ("fx_a", 1, "zero") in sb._done(c, "g", W)
      and ("fx_a", 1, "zero") not in sb._done(c, "g", W, since=since))

# --- the unseen window ------------------------------------------------------------------------------------------------
import inspect                                                # noqa: E402
try:
    holdout.evaluate(c, cfg, "fx_a", 1, None, "2026-12-24", genome={"entry": {}})
    second = True
except RuntimeError:
    second = False
check("without a correction a second look is still refused", not second)
seen = []
real = holdout.evaluate
holdout.evaluate = lambda conn, cfg, k, v, p, end, genome=None, correction=None: seen.append((k, correction)) or \
    conn.execute("UPDATE holdout_results SET per_trade=0.01, evaluated_at=? WHERE strategy_key=?", (rm._now() + "z", k)) and \
    {"trades": 5, "net_usd": 1.0}
check("2023 on is measured again for those that had their look", rm.unseen(c, cfg, "market_values", got, since) == 2
      and seen == [("fx_b", "market_values"), ("fx_a", "market_values")], str(seen))
check("and only once", rm.unseen(c, cfg, "market_values", got, since) == 0)
holdout.evaluate = real
check("the corrected look replaces the row", "INSERT {'OR REPLACE ' if correction else ''}" in inspect.getsource(holdout.evaluate))

txt = rm.report(c)
check("the report sets before beside after", "2016-2019" in txt and "2023 on" in txt and "+20.00%" not in txt.split("2023 on")[1], "\n" + txt)

# --- rejected strategies ----------------------------------------------------------------------------------------------
make("fx_frag", "rsi_14", decision="FRAGILE: cost_stress")
make("fx_wrong", "altman_z", decision="net $-3 on 2016")
make("fx_lost", "rsi_14", decision="net $-3 on 2016")
make("fx_two", "rsi_14", hold=5, decision="FRAGILE: cost_stress")
make("fx_two", "rsi_14", hold=10)                             # a later version with other rules does not stand in for it
back = {(k, v) for k, v, _ in rm.rejected(c, "market_values")}
check("back: rejected as FRAGILE, or on wrong numbers; not one that simply lost",
      back == {("fx_frag", 1), ("fx_wrong", 1), ("fx_two", 1)}, str(back))
tested = []
fp.batch = lambda conn, cfg, items, done=None: tested.extend(items) or {x: "PAPER" for x in items}
rm.reopen(c, cfg)
check("each becomes the next version with the same rules", set(tested) == {("fx_frag", 2), ("fx_wrong", 2), ("fx_two", 3)}
      and so.genome(c, "fx_two", 3) == so.genome(c, "fx_two", 1), str(tested))
check("the rejected version stays rejected", league.state(c, "fx_frag", 1) == "REJECTED")
check("a second call registers nothing new", rm.rejected(c, "market_values") == [])
tested.clear()
rm.reopen(c, cfg)
check("one that an interrupted run left untested is tested", len(tested) == 3)

import backup                                                 # noqa: E402
check("the old results are in the backup", any("superseded_results" in g for g in backup.GROUPS.values()))

print("\n  ALL PASS" if not FAILS else f"\n  {len(FAILS)} FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
