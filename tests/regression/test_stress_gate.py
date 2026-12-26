"""Stage AG3: the stress battery beside each night's slot decisions, in shadow (stress_gate.py). Pinned: who is recorded and
as what, what the battery would say of each, a version is tested once, it changes no slot itself, (AG4) with block_newcomers on
a newcomer needs a PASS, and (AQ, the live setting) the best-placed contenders without a verdict are tested and none barred."""
import runtime  # noqa: F401
import json
import sqlite3
from pathlib import Path

import backup
import profit_rotation as pr
import slots
import stress_battery as sb
import stress_gate as sg

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok: FAILS.append(name)


c = sqlite3.connect(":memory:")
c.row_factory = sqlite3.Row
slots.init(c)
c.executescript("""
CREATE TABLE paper_runs (run_id TEXT, strategy TEXT);
CREATE TABLE prices (ticker TEXT, date TEXT);
CREATE TABLE holdout_results (strategy_key TEXT, version INTEGER);
INSERT INTO prices VALUES ('SPY', '2026-12-23');
INSERT INTO paper_runs VALUES ('basket', '{"conviction": "published_four"}'), ('value', '{"conviction": "deep_value"}');
""")
DAY = "2026-12-28"
for at, sl, action, key in (("2026-12-01T00:00:00", 1, "ASSIGN", "pair:nasdaq_ghm"), ("2026-12-01T00:00:00", 2, "ASSIGN", "paper:old"),
                            ("2026-12-01T00:00:00", 4, "ASSIGN", "paper:bad"), (f"{DAY}T07:40:00", 4, "RELEASE", "paper:bad"),
                            (f"{DAY}T07:40:00", 4, "ASSIGN", "paper:new")):
    c.execute("INSERT INTO slot_assignments (at, slot_id, action, strategy_key, version, mode, reason) VALUES (?,?,?,?,1,'LIVE','x')",
              (at, sl, action, key))
c.commit()


def rec(key, t, q=False, dates=30, mean=1.0, h1=1.0, h2=1.0):
    return {"key": f"paper:{key}", "t": t, "qualifies": q, "dates": dates, "mean": mean, "h1": h1, "h2": h2, "closed": 9, "open": 1}


HV = [rec("old", 5, True), rec("new", 4.5, True), rec("spare", 4.4, True), rec("near", 3.9), rec("nearer", 4.0), rec("third", 3.0),
      rec("young", 12, dates=3), rec("lost_half", 3.95, h2=-0.1), rec("no_half", 3.95, h1=None), rec("bad", 2.0)]
since = []
pr.honest = lambda conn, cfg: since.append(pr.settings(cfg)["since"]) or {r["key"].split(":")[1]: dict(r) for r in HV}
cfg = {"slots": {"count": 6}, "profit_rotation": {"enabled": True, "slots": [2, 4, 5, 6], "since": "2026-09-28"},
       "stress_gate": {"next_in_line": 2, "max_tests": 4}}

ds = sg.decisions(c, cfg, DAY)
check("holders, tonight's newcomer, qualifiers, the next two by t, tonight's release",
      [(x[0], x[1].split(":")[1], x[3]) for x in ds] ==
      [(1, "nasdaq_ghm", "pinned"), (2, "old", "kept"), (4, "new", "assigned"), (None, "spare", "qualifies"),
       (None, "nearer", "next"), (None, "near", "next"), (4, "bad", "released")], ds)
check("a night without changes has no newcomer and no release",
      {x[3] for x in sg.decisions(c, cfg, "2026-12-29")} == {"pinned", "kept", "qualifies", "next"})

asked = []
def fake(conn, cfg_, items):
    """Passes 'old' and 'spare', fails the rest."""
    asked.append([s["key"] for s in items])
    for s in items:
        ok = s["key"] in ("paper:old", "paper:spare")
        sb.store(conn, f"{DAY}T08:00:00", s, {"tests": {}, "failures": [] if ok else ["permutation"],
                                              "verdict": "PASS" if ok else "FAIL"}, {})


before = [tuple(r) for r in c.execute("SELECT * FROM slot_assignments")]
rows = {r[1].split(":")[1]: r for r in sg.record(c, cfg, DAY, test=fake)}
check("at most max_tests a night, holders and the newcomer first",
      asked == [["pair:nasdaq_ghm", "paper:old", "paper:new", "paper:spare"]], asked)
check("a holder that fails is flagged, one that passes is kept", (rows["nasdaq_ghm"][8], rows["old"][8]) == ("flag", "keep"))
check("a newcomer that fails is refused, one that passes is allowed", (rows["new"][8], rows["spare"][8]) == ("refuse", "allow"))
check("an untested one waits, with no verdict", rows["near"][5] is None and rows["near"][8] == "wait")
check("a release is recorded without a say", rows["bad"][4] == "released" and rows["bad"][8] is None)
check("no slot was changed", before == [tuple(r) for r in c.execute("SELECT * FROM slot_assignments")])
sg.record(c, cfg, DAY, test=fake)
check("a rerun tests only what is untested, never a release", asked[1:] == [["paper:nearer", "paper:near"]], asked)
check("...and replaces its own night", c.execute("SELECT COUNT(*) FROM stress_gate_shadow").fetchone()[0] == 7)
sg.record(c, cfg, "2026-12-29", test=fake)
check("the next night has nothing left to test", len(asked) == 2)
c.execute("UPDATE stress_battery SET version=2 WHERE strategy_key='paper:old'")
check("a verdict belongs to one version", sg.verdict(c, "paper:old", 1)[0] is None and sg.verdict(c, "paper:old", 2)[0] == "PASS")
c.execute("UPDATE stress_battery SET version=1 WHERE strategy_key='paper:old'")


def broken(conn, cfg_, items): raise RuntimeError("no panel")
HV.append(rec("fresh", 4.2, True))
try:
    sg.record(c, cfg, "2026-12-30", test=broken)
    raised = False
except RuntimeError:
    raised = True
check("a battery that breaks is an error, after the night is recorded", raised and c.execute(
    "SELECT would FROM stress_gate_shadow WHERE as_of='2026-12-30' AND strategy_key='paper:fresh'").fetchone()[0] == "wait")

text = sg.report(c, cfg)
check("the report counts the nights and reads paper trades from the first of them", "3 of 20 nights since 2026-12-28" in text
      and since[-1] == DAY and "| paper:new v1 | 3 | assigned" in text and "| 10 | +1.00% |" in text, text)
check("the night reads back in words", "slot 1 pinned    pair:nasdaq_ghm v1: FAIL (permutation)" in sg.render(
    sg.record(c, cfg, DAY, test=fake), 1, cfg))

# --- the battery measures only what it has an adapter for ---------------------------------------------------------------
check("the factor basket is a basket; another conviction fund is not measured as one",
      (sb.sleeve(c, "3", "paper:basket", 1)["kind"], sb.sleeve(c, "3", "paper:value", 1)["kind"]) == ("basket", "unsupported"))
check("every strategy's newest battery is reported, not only the last night's", len(sb.stored(c)) == 7, len(sb.stored(c)))

# --- AG4: a newcomer needs a PASS (owner 2026-12-24) ---------------------------------------------------------------------
c.executescript("""CREATE TABLE paper_equity (run_id TEXT, date TEXT, equity_usd REAL);
                   ALTER TABLE paper_runs ADD COLUMN name TEXT; ALTER TABLE paper_runs ADD COLUMN label TEXT;""")
c.execute("DELETE FROM slot_assignments WHERE substr(at, 1, 10)=?", (DAY,))      # slots 1, 2 and 4 held, 5 and 6 empty
ON = {**cfg, "profit_rotation": {**cfg["profit_rotation"], "rule": "honest", "honest_from": "2000-01-01"},
      "stress_gate": {**cfg["stress_gate"], "block_newcomers": True}}
OFF = {**ON, "stress_gate": cfg["stress_gate"]}
live = {"old": rec("old", 5, True), "new": rec("new", 4.5, True), "spare": rec("spare", 4.4, True),
        "unseen": rec("unseen", 4.3, True), "bad": rec("bad", 2.0)}
for r in live.values():
    r.update(keeps=r["qualifies"], bar=4.1, why="qualifies" if r["qualifies"] else "t under the bar")
pr.honest = lambda conn, cfg: {k: dict(r) for k, r in live.items()}
names = lambda p, what: [x[1].split(":")[1] for x in p[what]]                    # noqa: E731
p = pr.plan(c, ON)
check("the one newcomer that passed is let in; the failed and the untested are not", names(p, "assign") == ["spare"], p["assign"])
check("...and the report says why", dict(p["blocked"]) == {"paper:new": "stress battery: FAIL (permutation)",
      "paper:unseen": "stress battery: not tested yet"} and "BLOCKED paper:new" in pr.render(p, ON), p["blocked"])
check("switched off, the rotation's own rule decides", names(pr.plan(c, OFF), "assign") == ["new", "spare", "unseen"]
      and not pr.plan(c, OFF)["blocked"])
c.execute("UPDATE stress_battery SET detail=replace(detail, 'PASS', 'FAIL') WHERE strategy_key='paper:old'")
p = pr.plan(c, ON)
check("a holder that fails the battery keeps its slot; one that fails the rotation's rule still leaves",
      p["keep"] == [(2, "paper:old")] and names(p, "release") == ["bad"], (p["keep"], p["release"]))
walk = [100 + i + (i % 4) * 0.5 for i in range(30)]
for rid in ("new", "spare"):                                                     # the same daily returns
    c.executemany("INSERT INTO paper_equity VALUES (?,?,?)", [(rid, f"2026-11-{i + 1:02d}", v) for i, v in enumerate(walk)])
check("a blocked strategy does not shut out one correlated with it that passed", names(pr.plan(c, ON), "assign") == ["spare"]
      and names(pr.plan(c, OFF), "assign") == ["new", "unseen"], pr.plan(c, ON)["assign"])
c.execute("ALTER TABLE stress_battery RENAME TO gone")
p = pr.plan(c, ON)
check("if the verdicts cannot be read, no newcomer enters and holders are handled as before",
      not p["assign"] and names(p, "release") == ["bad"] and p["keep"] == [(2, "paper:old")] and len(p["blocked"]) == 3, p["blocked"])
c.execute("ALTER TABLE gone RENAME TO stress_battery")
from universe import load_config
check("config.yaml (owner 12-26): the battery ranks, it bars nobody", sg.settings(load_config())["block_newcomers"] is False)

# --- AQ: under the contender rule the queue is the list's best-placed strategies without a verdict -----------------------
RANKED = {**cfg, "profit_rotation": {**cfg["profit_rotation"], "rule": "contenders"},
          "stress_gate": {"block_newcomers": False, "next_in_line": 2}}
queue = lambda: [k.split(":")[1] for _, k, _, what in sg.decisions(c, RANKED, DAY) if what == "next"]   # noqa: E731
check("no contender list yet: nothing is queued", queue() == [])
import contenders
contenders.init(c)
for day, rows in (("2026-12-25", [("yesterday", 1, None)]),
                  (DAY, [("spare", 1, 1), ("fresh1", 2, None), ("old", 3, None), ("fresh2", 4, None), ("fresh3", 5, None),
                         ("money_loser", None, None)])):
    for k, rank, bat in rows:
        c.execute("INSERT INTO contenders (as_of, strategy_key, version, rank, battery) VALUES (?,?,1,?,?)", (day, f"paper:{k}", rank, bat))
check("tested: tonight's list, best first; not a holder, not one with a verdict, not one that lost money",
      queue() == ["fresh1", "fresh2"], queue())
for d in ("2026-12-21", "2026-12-22", "2026-12-23"):
    c.execute("INSERT INTO stress_gate_shadow (as_of, strategy_key, version, decision) VALUES (?, 'paper:fresh1', 1, 'next')", (d,))
check("one that three nights could not test lets the next one through", queue() == ["fresh2", "fresh3"], queue())

# --- AQ7: between the nights the research loop tests the next in line; no night is recorded ------------------------------
nights = c.execute("SELECT COUNT(*) FROM stress_gate_shadow").fetchone()[0]
sg.sb.sleeve = lambda conn, slot, key, ver, **k: {"key": key, "version": ver, "slot": slot}
tried = []
def one_bad(conn, cfg, items):
    tried.append([s["key"] for s in items])
    if any(s["key"] == "paper:fresh2" for s in items): raise ValueError("a rule that cannot be run")
    return [(s, {"verdict": "PASS"}, None) for s in items]
got = sg.queue(c, RANKED, 3, test=one_bad)
check("the queue takes the best-placed without a verdict, and one that cannot be tested does not hold up the rest",
      tried == [["paper:fresh2", "paper:fresh3"], ["paper:fresh2"], ["paper:fresh3"]] and [s["key"] for s, _, _ in got] == ["paper:fresh3"], (tried, got))
check("the queue records no night", c.execute("SELECT COUNT(*) FROM stress_gate_shadow").fetchone()[0] == nights)
check("nothing waiting: nothing is run", sg.queue(sqlite3.connect(":memory:"), RANKED, 3, test=one_bad) == [] and len(tried) == 3)

src = Path(sg.__file__).read_text()
check("the gate imports no broker, execution or trader", not any(w in src for w in ("import execution", "import broker", "robinhood",
                                                                                    "slot_trader", "risk_engine")))
check("the trader, the risk engine and the owner's pins do not read it", not any("stress_gate" in Path(sg.__file__).with_name(f).read_text()
                                       for f in ("slots.py", "slot_trader.py", "risk_engine.py")))
check("the table is backed up", "stress_gate_shadow" in json.dumps(backup.GROUPS))

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
