"""
claude_research.py: a strategy with a source and a valid rule is added and becomes a registered strategy; one without a source, with a column
that does not exist, or with a rule already held is refused; one that needs data we lack is kept with the reason; the brief names the open
kinds and the topics already searched. In-memory database.
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import json
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import backup
import claude_research as cr
import knowledge_extract as ke
import knowledge_factory as kf
import strategy_objects as so

FAILS = []


def check(name, ok, detail=""):
    print(f"  {'ok  ' if ok else 'FAIL'}  {name}" + ("" if ok else f"  [{str(detail)[:300]}]"))
    if not ok:
        FAILS.append(name)


C = sqlite3.connect(":memory:")
C.row_factory = sqlite3.Row
C.execute("CREATE TABLE prices (ticker TEXT, date TEXT, close REAL)")
C.execute("INSERT INTO prices VALUES ('SPY','2026-12-24',1)")
N = {"op": "lt", "args": [{"col": "close"}, {"const": 0}]}


def rule(col, q=0.9):
    return {"entry": {"op": "gt", "args": [{"op": "rank", "args": [{"col": col}]}, {"const": q}]}, "exit": N,
            "risk": {"stop_atr_multiple": 3.0, "max_hold_days": 40}}


def found(name, g, **k):
    return {"name": name, "title": "A paper", "url": "https://www.example.org/p/1?utm=x", "source_type": "ACADEMIC_PAPER", "entry_rules": "buy the top tenth",
            "exit_rules": "after 40 days", "holding_period": "40 days", "family": "MOMENTUM", "claim": "1% a month", "genome": g, **k}


print("WHAT COMES IN")
r = dict(cr.add(C, [found("Good", rule("roc_10")), found("Industry", rule("ind_ret_126") if "ind_ret_126" in cr.own_names()["industry_cols"]
                                                          else rule(cr.own_names()["industry_cols"][0])),
                    found("No source", rule("rsi_14"), url=""), found("No such column", rule("fil_magic")), found("Odd kind", rule("adx_14"), source_type="BLOG"),
                    found("Same rule", rule("roc_10"), url="https://example.org/p/2"), found("Options", None), found("Futures", None, needs="futures prices")]))
check("a sourced, valid rule is added, one on an industry column too", r["Good"] == r["Industry"] == "added", r)
check("no source, a column that does not exist or an unknown kind of source is refused",
      all(r[k].startswith("refused") for k in ("No source", "No such column", "Odd kind")), r)
check("a rule already held is refused", "exactly this rule" in r["Same rule"], r["Same rule"])
check("no rule needs a reason, and is then kept", r["Options"].startswith("refused") and r["Futures"] == "kept, no rule", r)
again = dict(cr.add(C, [found("good!", rule("roc_10", 0.8), url="http://example.org/p/1/")]))
check("the same name from the same page is one strategy", "already in the library" in again["good!"], again)

print("WHERE IT GOES")
check("DeepSeek is not paid to translate it again", ke.pending(C) == [])
kf.init(C)
so.init(C)
keys = kf.reproduce(C)
check("both become registered strategies", len(keys) == 2, keys)
g = so.genome(C, keys[0], 1)
check("with the rule as written", g["risk"]["stop_atr_multiple"] == 3.0 and '"rank"' in json.dumps(g["entry"]), g)
ended = dict(cr.how_they_ended(C))
check("the job can see how each one ended", ended["Futures"].startswith("no rule") and ended["Good"] not in (None, "waiting to be registered"), ended)

print("THE BRIEF")
cr.note(C, "overnight returns", "two papers", 2)
b = cr.brief(C)
check("it holds the rule format, the open kinds and the topics searched", all(x in b for x in ("NODE", "STILL OPEN", "overnight returns (2 added)", "pat_", "Good:")), b[:300])
check("it is short enough to read every day", len(b) < 24000, len(b))
check("the log is backed up", "claude_research_log" in backup.GROUPS["forward"], [k for k in backup.GROUPS])

print("\n  ALL PASS" if not FAILS else f"\n  {len(FAILS)} FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
