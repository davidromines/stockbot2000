"""Stage AP: the precious metals rules, their test, the way into the slot, and the slot (metals.py, docs/METALS_PLAN.md).
Run: ./venv/bin/python tests/regression/test_metals.py"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import runtime  # noqa: E402,F401
import json  # noqa: E402
import sqlite3  # noqa: E402

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import metals as mt  # noqa: E402
import pair_funds as pf  # noqa: E402
import slot_trader as st  # noqa: E402
import slots  # noqa: E402
import stress_battery as sb  # noqa: E402
from universe import load_config  # noqa: E402

failed = 0


def check(name, ok, detail=""):
    global failed
    failed += not ok
    print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"  {detail}" if not ok else ""))


class CM:
    def round_trip(self, e, dollar_volume=None, shares=None):
        return 0.002 * np.asarray(e) * np.ones_like(np.asarray(dollar_volume, dtype=float))


class Free:
    def round_trip(self, e, dollar_volume=None, shares=None):
        return 0.0 * np.asarray(dollar_volume, dtype=float)


days = pd.bdate_range("2005-01-03", "2024-06-28")
rng = np.random.default_rng(3)


def db(change_from=None):
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    c.execute("CREATE TABLE prices (ticker TEXT, date TEXT, open REAL, high REAL, low REAL, close REAL, volume REAL, source TEXT)")
    c.execute("CREATE TABLE features (ticker TEXT, date TEXT, atr_14 REAL, dollar_volume_20 REAL)")
    r = np.random.default_rng(3)
    for t, first in (("GLD", 0), ("SLV", 330), ("PPLT", 1300), ("IEF", 0), ("SPY", 0)):
        d = days[first:]
        p = 100 * np.exp(np.cumsum(0.0004 * np.sin(np.arange(len(d)) / 200) + r.normal(0, 0.008, len(d))))
        if change_from:
            p = np.where(d >= change_from, p * 3, p)
        c.executemany("INSERT INTO prices VALUES (?,?,?,?,?,?,1e7,'t')",
                      [(t, str(x)[:10], v * 0.999, v * 1.01, v * 0.99, v) for x, v in zip(d, p)])
        c.executemany("INSERT INTO features VALUES (?,?,?,1e9)", [(t, str(x)[:10], v * 0.01) for x, v in zip(d, p)])
    return c


# --- the funds ---
c = db()
check("the seven open once, at the newest bar", mt.open_funds(c) == list(mt.RULES) and mt.open_funds(c) == [] and
      {tuple(r) for r in c.execute("SELECT bear, started_on, status, min_hold FROM pair_funds")} == {("-", "2024-06-28", "open", 1)})
check("each trades today: a metal or cash", all((pf.next_leg(c, {"costs": {}}, n) or {}).get("leg") in (mt.RULES[n][1], "-") for n in mt.RULES))

# --- the test ---
a = {n: mt.score(c, CM(), n) for n in mt.RULES}
late = db("2023-01-01")
check("nothing from 2023 on is read", all(json.dumps(mt.score(late, CM(), n)) == json.dumps(a[n]) for n in mt.RULES))
moved = mt.score(db("2022-06-01"), CM(), "gold_mom12")
check("and what is before it is", moved["2018-2022"]["net"] != a["gold_mom12"]["2018-2022"]["net"]
      and moved["2008-2017"] == a["gold_mom12"]["2008-2017"])
check("a rule starts when its lookback is full", a["platinum_mom12"]["2008-2017"]["from"] == str(days[1300 + 253])[:10]
      and a["gold_mom12"]["2008-2017"]["from"][:7] == "2008-01", a["platinum_mom12"]["2008-2017"]["from"])
f = mt.fund("gold_mom12")
w = pf.frame(c, f, pf.WARM, mt.LAST)
want, o = pf.bullish(f, w).to_numpy(), w["open_ERX"].to_numpy()
i = [k for k in range(252, len(w) - 2) if "2018-01-01" <= str(w.index[k + 1])[:10] <= "2022-12-31"]
by_hand = np.prod([1 + want[k] * (o[k + 2] / o[k + 1] - 1) for k in i]) ** (252 / len(i)) - 1
got = mt.score(c, Free(), "gold_mom12")["2018-2022"]
check("bought at the next open, held to the open after: the return by hand", abs(got["net"] - by_hand) < 1e-9 and got["days"] == len(i), (got, by_hand))
check("trading costs lower it", a["gold_mom12"]["2018-2022"]["net"] < got["net"] or got["trades"] == 0)

# --- the way into the slot ---
good = {"net": 0.05, "random": 0.01, "ahead": 0.04, "t": 1.0, "p": 0.2, "invested": 0.5, "trades": 1.0, "needed": 0.1, "from": "2008-01-02"}
res = {n: {w: dict(good) for w in mt.WINDOWS} for n in mt.RULES}
res["gold_mom24"]["2008-2017"]["net"] = -0.01
verdict = mt.bk.judge(res)
check("the bar: a p of 0.2 does not pass", not any(v["pass"] for v in verdict.values()))
mt.store(c, res, verdict)
check("the record reads back", mt.stored(c)[1]["gold_ghm"]["pass"] is False and set(mt.stored(c)[0]) == set(mt.RULES))


def put(name, v, end="2022-12-31", at="a"):
    sb.init(c)
    c.execute("INSERT INTO stress_battery (run_at, strategy_key, version, slot, window_start, window_end, test, passes, detail) "
              "VALUES (?,?,1,'metals','2008-01-02',?,'verdict',?,?)",
              (at, mt.key(name), end, int(v == "PASS"), json.dumps({"verdict": v, "failures": [] if v == "PASS" else ["permutation"]})))


check("no battery, no candidate", mt.candidate(c) is None)
try:
    mt.look(c, {})
    check("no candidate: no look", False)
except SystemExit as e:
    check("no candidate: no look", "no rule may look" in str(e), e)
for n, v in (("gold_mom24", "PASS"), ("gold_ma36", "FAIL"), ("gold_mom12", "PASS"), ("silver_mom12", "PASS")):
    put(n, v)
check("the first in order that made money in both windows and passed", mt.candidate(c) == "gold_mom12", mt.candidate(c))
asked = []
real, sb.run = sb.run, lambda conn, cfg, items, exp=None: asked.append(items) or put(items[0]["key"][5:], "FAIL", items[0]["end"], "b")
check("the look is that rule's, on data to today", mt.look(c, {}) == "gold_mom12" and [(s["key"], s["end"]) for s in asked[0]] ==
      [("pair:gold_mom12", "2024-06-28")], asked)
try:
    mt.look(c, {})
    check("no second look, for it or any other", False)
except SystemExit as e:
    check("no second look, for it or any other", "spent" in str(e) and len(asked) == 1, e)
sb.run = real
check("the look does not change the candidate's record to 2022", mt.battery(c, "gold_mom12", False)["verdict"] == "PASS"
      and mt.battery(c, "gold_mom12", True)["verdict"] == "FAIL")
text = mt.render(c, {"slots": {"metals": {"slot": 6, "holder": None}}})
check("the report says all of it", "0 of 7 pass" in text and "gold_mom12, FAIL" in text and "The slot holds: **nothing**" in text, text)

# --- the slot ---
CFG = {"slots": {"count": 6, "pinned": [{"slot": 1, "key": "pair:x"}], "metals": {"slot": 6, "holder": None}, "entry_modes": ["SIMULATION"]},
       "profit_rotation": {"enabled": True, "slots": [2, 6]}}
check("empty: set aside, in cash, and nobody else may fill it", slots.metals_slot(CFG) == {6} and 6 in slots.reserved(CFG)
      and 6 not in slots.pinned(CFG) and slots.rotation_slots(CFG) == {2})
CFG["slots"]["metals"]["holder"] = "pair:gold_mom12"
s = sqlite3.connect(":memory:")
s.row_factory = sqlite3.Row
check("held: it is assigned like a pin and may buy for real", (6, "pair:gold_mom12") in slots.apply_pins(s, CFG)
      and slots.current(s, CFG)[6]["strategy_key"] == "pair:gold_mom12" and st.entries_allowed(CFG, "LIVE", 6))
check("no metals slot in the config: nothing changes", slots.metals_slot({}) == set() and slots.pinned({}) == {})
live = load_config()["slots"]
holder = live["metals"]["holder"]
check("live config: slot 6, held by a metals rule or empty, each rule with the 10x stop its battery ran with",
      live["metals"]["slot"] == 6 and (holder is None or holder in {mt.key(n) for n in mt.RULES})
      and all(live["stop_overrides"].get(f"{mt.key(n)}@v1") == 10.0 for n in mt.RULES))

print("\n  ALL PASS" if not failed else f"\n  {failed} FAILED")
sys.exit(bool(failed))
