"""The published shortlist (shortlist.py). Pinned: who may be a candidate, how picks and the frozen list are chosen, that it
is registered before the battery and runs once, and that only trades entered after the freeze count."""
import runtime  # noqa: F401
import json
import sqlite3
from pathlib import Path

import backup
import profit_rotation as pr
import shortlist as sl
import stress_battery as sb

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok: FAILS.append(name)


c = sqlite3.connect(":memory:")
c.row_factory = sqlite3.Row
c.executescript("""
CREATE TABLE holdout_results (strategy_key TEXT, version INTEGER, trades INTEGER, net_usd REAL, excess_vs_null_usd REAL);
CREATE TABLE strategy_meta (strategy_key TEXT, version INTEGER, family TEXT, source TEXT);
CREATE TABLE strategy_provenance (strategy_key TEXT, version INTEGER, origin_kind TEXT);
CREATE TABLE factory_paper_link (strategy_key TEXT, version INTEGER, run_id TEXT);
CREATE TABLE paper_runs (run_id TEXT, strategy TEXT, status TEXT);
CREATE TABLE league_strategies (strategy_key TEXT, version INTEGER, name TEXT);
CREATE TABLE strategy_metrics (id INTEGER PRIMARY KEY, strategy_key TEXT, version INTEGER, phase TEXT, window TEXT, trades INTEGER,
                               excess_vs_null_usd REAL);
CREATE TABLE paper_equity (run_id TEXT, date TEXT, equity_usd REAL);
CREATE TABLE prices (ticker TEXT, date TEXT);
INSERT INTO prices VALUES ('SPY', '2026-12-24');
""")


def add(key, cols, margins=(1.0, 1.0, 1.0), net=5.0, origin="TEMPLATE", source="factory_template", family="x", status="open", hold=5):
    entry = {"op": "and", "args": [{"col": x} for x in cols]}
    c.execute("INSERT INTO holdout_results VALUES (?,1,10,?,?)", (key, net, None if margins[2] is None else margins[2] * 10))
    c.execute("INSERT INTO strategy_meta VALUES (?,1,?,?)", (key, family, source))
    c.execute("INSERT INTO strategy_provenance VALUES (?,1,?)", (key, origin))
    c.execute("INSERT INTO factory_paper_link VALUES (?,1,?)", (key, "r_" + key))
    c.execute("INSERT INTO league_strategies VALUES (?,1,?)", (key, "name " + key))
    c.execute("INSERT INTO paper_runs VALUES (?,?,?)", ("r_" + key, json.dumps({"entry": entry, "exit": {}, "risk": {"h": hold}}), status))
    for phase, window, m in (("backtest", "2016-2019", margins[0]), ("validation", "2020-2022", margins[1])):
        if m is not None:
            c.execute("INSERT INTO strategy_metrics (strategy_key, version, phase, window, trades, excess_vs_null_usd) "
                      "VALUES (?,1,?,?,10,?)", (key, phase, window, m * 10))


add("roa_best", ["roa"], (3, 4, 5))
add("roa_again", ["roa", "log_dollar_volume"], (2, 9, 9), hold=9)      # same signal columns: the filter does not count
add("roa_gp", ["roa", "gross_profitability"], (1, 9, 9))
add("rsi", ["rsi_14"], (2.5, 9, 9))
add("mom", ["close"], (0.5, 9, 9), family="kf_momentum")
add("lowvol", ["close"], (0.4, 9, 9), family="kf_low_volatility", hold=7)
add("twin", ["close"], (0.3, 9, 9), family="kf_reversal", hold=7)      # the same rule as lowvol under another title
add("bred", ["sue"], origin="MACHINE")
add("ours", ["sue"], family="analog_top")
add("mixed", ["sue"], source="hybrid")
add("closed", ["sue"], status="closed")
add("loser", ["sue"], net=-1)
add("one_bad", ["sue"], (1, -0.1, 1))
add("unknown", ["sue"], (1, None, 1))
add("no_null", ["sue"], (1, 1, None))
add("odd", ["rs_126"])
c.commit()

cands = sl.candidates(c)
got = [x["source_key"] for x in cands]
check("candidates: written from a paper, looked at once, above random picks in all three periods; best first",
      got == ["roa_best", "rsi", "roa_again", "roa_gp", "mom", "lowvol", "twin"], got)
picks = sl.pick(cands)
got = [x["source_key"] for x in picks]
check("two per type at most, the second on other columns; a rule already taken is dropped",
      got == ["roa_best", "rsi", "roa_gp", "mom", "lowvol"], got)
check("the type is what the rule reads", {x["source_key"]: x["type"] for x in picks} ==
      {"roa_best": "profitability", "roa_gp": "profitability", "rsi": "oversold", "mom": "momentum", "lowvol": "low volatility"})
check("value read together with price is its own type", sl.kind({"close", "book_to_market"}, "kf_value") == "value with momentum")

many = [{"key": str(i), "type": f"t{i % 8}", "margin_usd": 20.0 - i} for i in range(16)]
got = [x["key"] for x in sl.choose(many, {str(i) for i in range(16)} - {"0"})]
check("the list: the best passer of every type, then the seconds, ten at most",
      got == ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10"], got)

e = sl.register(c)
check("registered once, before any test", e["status"] == "REGISTERED" and sl.register(c)["version"] == 1
      and not c.execute("SELECT 1 FROM sqlite_master WHERE name='stress_battery'").fetchone())
seen = []


def battery(conn, cfg, items, experiment):
    seen.extend(items)
    return [(s, {"verdict": "FAIL" if s["key"].endswith("rsi") else "PASS", "failures": [], "tests": {}}, {}) for s in items]


sb.sleeve = lambda conn, slot, key, ver: {"key": key, "version": ver, "slot": slot, "kind": "genome", "genome": {}, "start": "2007-01-01",
                                          "end": "2022-12-31"}
add("late", ["sue"], (9, 9, 9))                                        # arrives after the registration


def dies(conn, cfg, items, experiment):
    raise RuntimeError("half way")


try:
    sl.run(c, {}, e, dies)
except RuntimeError:
    pass
e = sl.register(c)
check("a run that dies freezes nothing, and may go again", e["status"] == "RUNNING"
      and not c.execute("SELECT 1 FROM shortlist").fetchone())
rows = sl.run(c, {}, e, battery)
check("the battery sees exactly the registered picks, to the newest bar", [s["key"] for s in seen] == [p["key"] for p in picks]
      and {s["end"] for s in seen} == {"2026-12-24"})
frozen = [r[0] for r in c.execute("SELECT strategy_key FROM shortlist ORDER BY rank")]
check("the passers are frozen in order", frozen == ["paper:r_roa_best", "paper:r_mom", "paper:r_lowvol", "paper:r_roa_gp"], frozen)
try:
    sl.run(c, {}, sl.register(c), battery)
    check("it runs once", False)
except SystemExit:
    check("it runs once", True)

c.execute("UPDATE shortlist SET frozen_on='2026-12-25'")
since = []
good = {"dates": 25, "closed": 20, "open": 6, "mean": 1.0, "h1": 1.0, "h2": 1.0, "t": 3.0}
pr.honest = lambda conn, cfg: since.append(cfg["profit_rotation"]["since"]) or {
    "r_roa_best": good, "r_mom": {**good, "dates": 19}, "r_lowvol": {**good, "h2": -0.1}, "r_rsi": good}
for i, x in enumerate((100, 101, 100.5, 102)):
    c.execute("INSERT INTO paper_equity VALUES ('r_roa_best', ?, ?)", (f"2026-12-{25 + i}", x))
rows = sl.record(c, {"profit_rotation": {"since": "2026-09-28"}}, "2027-02-01")
check("only trades entered after the freeze count", since == ["2026-12-26"], since)
check("the bar is for the length of the list, not for every fund", 2.0 < rows[0]["bar"] < 2.6, rows[0]["bar"])
check("clears: 20 entry dates, above zero in both halves, over the bar; nobody off the list",
      [(r["key"], bool(r["clears"])) for r in rows] == [("paper:r_roa_best", True), ("paper:r_mom", False), ("paper:r_lowvol", False),
                                                        ("paper:r_roa_gp", False)])
check("the daily t is kept beside it", rows[0]["days"] == 3 and rows[0]["t_daily"] and rows[1]["t_daily"] is None)
sl.record(c, {}, "2027-02-01")
check("a rerun replaces its own night", c.execute("SELECT COUNT(*) FROM shortlist_nights").fetchone()[0] == 4)
check("render", "t 2." in sl.render(rows) and sl.render([]) == "SHORTLIST: nothing frozen")
saved = Path(backup.__file__).read_text()
check("both tables are backed up", '"shortlist"' in saved and '"shortlist_nights"' in saved)

print("FAILED: " + ", ".join(FAILS) if FAILS else "all pass")
raise SystemExit(1 if FAILS else 0)
