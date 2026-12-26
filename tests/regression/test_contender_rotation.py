"""Rule `contenders` of the nightly rotation (owner 2026-12-26, "I do not want sitting in cash"): every rotation slot holds
one of the best contenders; a holder that loses money or falls below keep_rank is replaced the same night; the slots hold
different bets, and that preference is given up before a slot is left empty; owner_keep holds while it makes money."""
import runtime  # noqa: F401
import json
import sqlite3

import contenders
import profit_rotation as pr
import slots

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok: FAILS.append(name)

CFG = {"slots": {"count": 5, "capital_per_slot": 10, "max_per_family": 1, "entry_modes": ["LIVE"]},
       "profit_rotation": {"enabled": True, "rule": "contenders", "slots": [1, 2, 3, 4, 5], "since": "2026-09-28", "max_changes": 3,
                           "contenders": {"keep_rank": 6, "max_corr": 0.9, "owner_keep": ["paper:mine"]}}}

def db(held=()):
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    slots.init(c)
    c.execute("CREATE TABLE paper_equity (run_id TEXT, date TEXT, equity_usd REAL)")
    c.execute("CREATE TABLE IF NOT EXISTS league_strategies (strategy_key TEXT, version INTEGER, name TEXT)")
    for sl, k in held:
        c.execute("INSERT INTO slot_assignments (at, slot_id, action, strategy_key, version, capital_usd, mode, reason) "
                  "VALUES ('2026-12-01T00:00:00', ?, 'ASSIGN', ?, 1, 10, 'LIVE', 't')", (sl, k))
    c.commit()
    return c

ENTRY = {}
pr.slots.genome_for = lambda conn, key, ver: {"entry": ENTRY.get(key, key)}

def row(key, family, rank, contender=True, why=None, lost=()):
    return {"key": f"paper:{key}", "version": 1, "source": None, "name": f"strategy {key}", "family": family, "ev": {}, "lost": list(lost),
            "contender": contender, "why": why or ("contender" if contender else "lost money on " + ", ".join(lost)), "checks": 5,
            "score": 0.01, "measured": {"history": (0.02, 100)}, "hold": 20, "battery": None, "second": None,
            "rank": rank if contender else None}

ROWS = [row("a", "f1", 1), row("a2", "f1", 2), row("b", "f2", 3), row("c", "f3", 4), row("d", "f4", 5), row("e", "f5", 6), row("low", "f6", 7),
        row("mine", "f7", None, False, lost=("history",)), row("bad", "f8", None, False, lost=("live",))]
got = lambda p: {sl: k.split(":")[1] for sl, k, _, _ in p["assign"]}      # noqa: E731

p = pr.contender_plan(db(), CFG, ROWS)
check("every free slot is filled, best first, one per family", got(p) == {1: "a", 2: "b", 3: "c", 4: "d", 5: "e"}, got(p))

p = pr.contender_plan(db([(1, "paper:bad"), (2, "paper:low"), (3, "paper:mine"), (4, "paper:d"), (5, "paper:closed")]), CFG, ROWS)
out = {sl: w for sl, _, w in p["release"]}
check("a holder that lost money, one below keep_rank and one whose fund closed are released", set(out) == {1, 2, 5}
      and "lost money on live" in out[1] and "number 7" in out[2] and "closed" in out[5], out)
check("a good holder stays, and owner_keep stays while its own record is not negative",
      {(3, "paper:mine"), (4, "paper:d")} == set(p["keep"]), p["keep"])
check("their slots are filled the same night", got(p) == {1: "a", 2: "b", 5: "c"}, got(p))

p = pr.contender_plan(db([(3, "paper:mine")]), CFG, [r if r["key"] != "paper:mine" else {**r, "lost": ["paper"]} for r in ROWS])
check("owner_keep is released once its paper record loses money", [sl for sl, _, _ in p["release"]] == [3], p["release"])

one = {**CFG, "profit_rotation": {**CFG["profit_rotation"], "max_changes": 1}}
p = pr.contender_plan(db([(1, "paper:bad"), (2, "paper:low")]), one, ROWS)
check("at most max_changes releases a night, the worst first", [(sl, k) for sl, k, _ in p["release"]] == [(1, "paper:bad")]
      and (2, "paper:low") in p["keep"], p["release"])

ENTRY.update({"paper:a": "same", "paper:b": "same"})
check("two strategies with the same entry rule do not both get in", "b" not in got(pr.contender_plan(db(), CFG, ROWS)).values()
      or list(got(pr.contender_plan(db(), CFG, ROWS)).values()).index("b") == 4, got(pr.contender_plan(db(), CFG, ROWS)))
ENTRY.clear()

c = db()
for i in range(30):
    for k, x in (("a", 1 + 0.01 * (i % 3)), ("b", 5 + 0.05 * (i % 3)), ("c", 3 + 0.01 * (i % 7))):
        c.execute("INSERT INTO paper_equity VALUES (?,?,?)", (k, f"2026-11-{i + 1:02d}", x))
two = {**CFG, "slots": {**CFG["slots"], "count": 2}, "profit_rotation": {**CFG["profit_rotation"], "slots": [1, 2]}}
check("a strategy that moves with one already chosen is passed over", got(pr.contender_plan(c, two, ROWS)) == {1: "a", 2: "c"},
      got(pr.contender_plan(c, two, ROWS)))

few = [row("a", "f1", 1), row("a2", "f1", 2), row("a3", "f1", 3)]
check("the preference for different bets is dropped before a slot stays empty", got(pr.contender_plan(db(), two, few)) == {1: "a", 2: "a2"},
      got(pr.contender_plan(db(), two, few)))

p = pr.contender_plan(db([(1, "paper:a")]), CFG, [row("a", "f1", None, False, lost=("paper",))])
check("no contender at all is a reading fault: nothing is released", p["release"] == [] and p["keep"] == [(1, "paper:a")], p)

c, sent = db([(1, "paper:bad")]), []
contenders.build = lambda conn, cfg: ROWS
p = pr.apply(c, CFG, send=sent.append)
h = slots.current(c, CFG)
check("apply records it with the evidence, stores the list and logs one line per change",
      h[1]["strategy_key"] == "paper:a" and all(h.values()) and contenders.stored(c)[0] == ("paper:a", 1)
      and json.loads(c.execute("SELECT evidence FROM slot_assignments WHERE strategy_key='paper:a'").fetchone()[0])["rotation"]["rank"] == 1
      and len(sent) == 1 and "number 1 of 7" in sent[0], (h, sent))
check("the next night changes nothing", (lambda q: not q["release"] and not q["assign"])(pr.apply(c, CFG, send=sent.append)))
check("the report shows the changes and the list", "IN     slot 1" in pr.render(p, CFG) and "CONTENDERS" in pr.render(p, CFG))

print("\n  ALL PASS" if not FAILS else f"\n  {len(FAILS)} FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
