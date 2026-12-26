"""
Regression tests for jkp_rules.py: fifteen rules, each tested once. Papers that give the same trades share one test, a rule
stops at the first period it loses money on, and an unfinished run is never written down as a result.
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import copy
import json
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import factory_pipeline as fp
import holdout
import jkp_rules as jk
import knowledge_factory as kf
import league
import strategy_objects as so
import survivorship_backtest as sbt
import universe

FAILS = []
CFG = universe.load_config()


def check(name, ok, detail=""):
    print(f"  {'ok  ' if ok else 'FAIL'} {name}" + ("" if ok else f" — {detail}"))
    if not ok:
        FAILS.append(name)


def genome(i, hold=126, exit_=None):
    return {"entry": {"op": "gt", "args": [{"col": "roc_10"}, {"const": float(i)}]}, "exit": exit_ or {"op": "lt", "args": [{"col": "close"}, {"const": 0}]},
            "risk": {"stop_atr_multiple": 3.0, "max_hold_days": hold, "take_profit_pct": None, "trailing_atr_multiple": None}}


def db():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("CREATE TABLE prices (ticker TEXT, date TEXT, close REAL)")
    conn.execute("INSERT INTO prices VALUES ('SPY', '2026-12-24', 1)")
    import knowledge_extract as ke
    import knowledge_library as kl
    kl.init(conn)
    ke.init(conn)
    so.init(conn)
    kf.init(conn)
    holdout.init(conn)
    sbt.init(conn)
    cols = {r[1] for r in conn.execute("PRAGMA table_info(knowledge_translations)")}
    need = [r[1] for r in conn.execute("PRAGMA table_info(knowledge_entries)") if r[3] and r[4] is None and r[1] != "entry_id"]
    for i, (name, (eid, others)) in enumerate(jk.RULES.items()):
        for j, e in enumerate([eid] + others):
            g = genome(i, 126 if j == 0 else 252, None if j != 1 else {"op": "lt", "args": [{"const": 0}, {"const": 0}]})
            conn.execute(f"INSERT INTO knowledge_entries (entry_id{''.join(', ' + c for c in need)}) VALUES (?{', ?' * len(need)})",
                         (jk.entry(e), *["x"] * len(need)))
            row = {"entry_id": jk.entry(e), "family": "MOMENTUM", "genome": json.dumps(g), "machine_translatable": "PARTIAL",
                   "data_available": "YES", "translation_confidence": 0.7, "prompt_version": "t", "translated_at": "2026-12-26"}
            row = {k: v for k, v in row.items() if k in cols}
            for r in conn.execute("PRAGMA table_info(knowledge_translations)"):
                if r[3] and r[4] is None and r[1] not in row:
                    row[r[1]] = "x"
            conn.execute(f"INSERT INTO knowledge_translations ({','.join(row)}) VALUES ({','.join('?' * len(row))})", tuple(row.values()))
    conn.commit()
    return conn


print("the same rule")
a = genome(1)
check("time limits over the simulator's ceiling are the same", jk.same_trades(a, genome(1, 252)))
check("two ways of writing no exit are the same", jk.same_trades(a, genome(1, 126, {"op": "lt", "args": [{"const": 0}, {"const": 0}]})))
check("a shorter time limit is not", not jk.same_trades(a, genome(1, 21)))
check("another entry is not", not jk.same_trades(a, genome(2)))
check("a real exit rule is not", not jk.same_trades(a, genome(1, 126, {"op": "lt", "args": [{"col": "rsi_14"}, {"const": 30}]})))
b = copy.deepcopy(a)
b["risk"]["stop_atr_multiple"] = 2.0
check("another stop is not", not jk.same_trades(a, b))
check("fifteen rules, 24 papers", len(jk.RULES) == 15 and sum(1 + len(o) for _, o in jk.RULES.values()) == 24)

print("registering")
conn = db()
e = jk.register(conn, CFG)
check("the test is written down before it runs", e["status"] == "REGISTERED" and len(json.loads(e["spec"])["entry_rule"]) == 15)
check("registering twice is one test", jk.register(conn, CFG)["registered_at"] == e["registered_at"])
keys = jk.strategies(conn)
check("one strategy a rule", len(set(keys.values())) == 15)
n = conn.execute("SELECT COUNT(*) FROM knowledge_reproductions").fetchone()[0]
check("the other papers point at it", n == 24, n)
check("so the research loop has nothing left to register", kf.reproduce(conn) == [])
check("asking again changes nothing", jk.strategies(conn) == keys and jk.known(conn) == keys)

print("the run")
names = list(jk.RULES)
seen = {}


def metric(key, phase, per, trades):
    so.record_metrics(conn, *key, phase, window="[]", net_usd=per * trades * float(CFG["risk"]["position_size_usd"]), trades=trades)


def fake_batch(conn, cfg, todo, done=None):
    seen["batch"] = list(todo)
    for k in todo:
        i = names.index(next(n for n, v in keys.items() if v == k))
        if i == 14:                                    # broke: no verdict at all
            continue
        so.decide(conn, *k, "PROMOTE", "t", to_state=league.SPECIFIED)
        if i == 13:                                    # too few trades
            metric(k, "backtest", 0.01, 5)
            fp._reject(conn, *k, "sample", "5 trades", decision="INSUFFICIENT_SAMPLE")
            continue
        metric(k, "backtest", -0.01 if i < 5 else 0.01, 500)
        if i < 5:
            fp._reject(conn, *k, "backtest", "lost")
            continue
        so.decide(conn, *k, "PROMOTE", "t", to_state=league.BACKTESTED)
        metric(k, "validation", -0.01 if i < 8 else 0.02, 400)
        if i < 8:
            fp._reject(conn, *k, "validation", "lost")
        else:
            so.decide(conn, *k, "PROMOTE", "t", to_state=league.VALIDATED)


def fake_dead(conn, cfg, only=None, refill=False):
    seen["dead"] = [(k, v) for k, v, _, _ in only]
    for k, v in seen["dead"]:
        i = names.index(next(n for n, x in keys.items() if x == (k, v)))
        for mode in ("as_is", "zero"):
            conn.execute("INSERT OR IGNORE INTO survivorship_backtests (strategy_key, version, mode, generator, window, trades, net_usd, per_trade, avg_hold_days, computed_at) "
                         "VALUES (?,?,?,?,?,?,?,?,?,?)", (k, v, mode, "g", "w", 900, 1.0, -0.001 if i == 8 else 0.008, 20, "2026-12-26"))


def fake_look(conn, cfg, limit=None, only=None):
    seen["look"] = list(only)
    for k, v in only:
        i = names.index(next(n for n, x in keys.items() if x == (k, v)))
        conn.execute("INSERT OR IGNORE INTO holdout_results (strategy_key, version, window_start, window_end, trades, net_usd, per_trade, evaluated_at) VALUES (?,?,?,?,?,?,?,?)",
                     (k, v, holdout.START, "2026-12-24", 700, 1.0, -0.002 if i == 9 else 0.006, "2026-12-26"))


jk.fp.batch, sbt.run, holdout.run = fake_batch, fake_dead, fake_look
v = jk.run(conn, CFG)
check("all fifteen go into the first window", len(seen["batch"]) == 15)
check("only what made money on both windows meets the dead companies", seen["dead"] == [keys[n] for n in names[8:13]], seen["dead"])
check("only what survived that gets the one look", seen["look"] == [keys[n] for n in names[9:13]], seen["look"])
check("a loss anywhere ends it", [v[names[i]]["why"] for i in (0, 5, 8, 9)] ==
      ["lost money on 2016-2019", "lost money on 2020-2022", "lost money on with dead companies", "lost money on 2023 on"], [v[names[i]]["why"] for i in (0, 5, 8, 9)])
check("made money on all four: a pass", [n for n in names if v[n]["pass"]] == names[10:13], [n for n in names if v[n]["pass"]])
check("too few trades is said as such", v[names[13]]["why"] == "stopped: 5 trades", v[names[13]]["why"])
check("a rule that broke is not finished, not failed", v[names[14]]["why"] == "not finished")
text = jk.render(conn, CFG)
check("the report counts them", "**3 of 15 made money on every period.**" in text and text.count("**contender**") == 3)
check("and says which rules are only near the paper", all(f"| {n} * |" in text for n in jk.PROXY))
jk.run(conn, CFG)
check("a second run only takes up what is open", seen["batch"] == [keys[names[14]]], seen["batch"])

print("\n  ALL PASS" if not FAILS else f"\n  {len(FAILS)} FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
