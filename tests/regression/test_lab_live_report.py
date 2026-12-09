"""lab_live_report.py: per pinned strategy, real fills only — closed trades paired by slot and symbol, open positions at
their last live mark, trades before the start date and of unpinned strategies left out (owner 2026-12-08)."""
import runtime  # noqa: F401
import sqlite3

import lab_live_report as llr
import slot_trader as st

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok: FAILS.append(name)

CFG = {"slots": {"count": 3, "capital_per_slot": 12.5,
                 "pinned": [{"slot": 2, "key": "paper:aaa", "version": 1}, {"slot": 3, "key": "paper:bbb", "version": 1}]}}
c = sqlite3.connect(":memory:")
st.init(c)
c.execute("CREATE TABLE IF NOT EXISTS league_strategies (strategy_key TEXT, version INTEGER, name TEXT)")
cols = [(r[1], r[3]) for r in c.execute("PRAGMA table_info(league_strategies)")]      # (name, not null)
for key, name in (("paper:aaa", "Lab aaa: (rank(roc_10) > 0.4)"), ("paper:bbb", "Lab bbb")):
    row = {cn: ("x" if nn else None) for cn, nn in cols}
    row.update({"strategy_key": key, "version": 1, "name": name})
    c.execute(f"INSERT INTO league_strategies ({','.join(row)}) VALUES ({','.join('?' * len(row))})", list(row.values()))
c.execute("CREATE TABLE IF NOT EXISTS trader_runs (id INTEGER PRIMARY KEY AUTOINCREMENT, at TEXT, mode TEXT, equity REAL)")
tcols = [(r[1], r[3]) for r in c.execute("PRAGMA table_info(trader_runs)") if r[1] != "id"]
for at, eq in (("2026-12-07T21:00:00", 76.0), ("2026-12-11T20:59:00", 78.5)):
    row = {cn: ("ok" if nn else None) for cn, nn in tcols}
    row.update({"at": at, "mode": "LIVE", "equity": eq})
    c.execute(f"INSERT INTO trader_runs ({','.join(row)}) VALUES ({','.join('?' * len(row))})", list(row.values()))
def t(at, slot, key, sym, action, q, px, why="t"):
    c.execute("INSERT INTO slot_trades (at, mode, slot_id, strategy_key, version, symbol, action, quantity, price, atr, "
              "stop_plan, reason, signal_id) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
              (at, "LIVE", slot, key, 1, sym, action, q, px, 1.0, "[]", why, f"{sym}{action}{at}"))
t("2026-12-04T15:00:00", 2, "paper:aaa", "OLD", "OPEN", 1.0, 10.0)            # before the start: left out
t("2026-12-08T14:35:00", 2, "paper:aaa", "AAA", "OPEN", 1.0, 3.0)
t("2026-12-09T15:00:00", 2, "paper:aaa", "AAA", "CLOSE", 1.0, 3.3, "take profit")
t("2026-12-08T14:36:00", 2, "paper:aaa", "BBB", "OPEN", 1.0, 3.0)            # still open, marked below
t("2026-12-08T14:37:00", 3, "paper:bbb", "CCC", "OPEN", 2.0, 2.0)
t("2026-12-10T15:00:00", 3, "paper:bbb", "CCC", "CLOSE", 2.0, 1.8, "stop breached: 1.8 <= 1.85")
t("2026-12-08T14:38:00", 5, "intraday:momentum_runner", "NVDA", "OPEN", 0.03, 180.0)   # not pinned: left out
for sl, k in ((2, "paper:aaa"), (3, "paper:bbb")):                        # what apply_pins records
    c.execute("INSERT INTO slot_assignments (at, slot_id, action, strategy_key, version, capital_usd, mode, reason) "
              "VALUES ('2026-12-08T04:00:00', ?, 'ASSIGN', ?, 1, 12.5, 'LIVE', 'pin')", (sl, k))
c.execute("INSERT INTO slot_marks (at, mode, slot_id, symbol, price, high, stop, verdict) VALUES "
          "('2026-12-11T20:59:00','LIVE',2,'BBB',2.9,3.1,2.5,'within plan')")
c.commit()

r = llr.build(c, CFG, "2026-12-08")
per = {p["key"]: p for p in r["per"]}
a = per["paper:aaa"]; b = per["paper:bbb"]
check("closed trade paired by slot and symbol: +$0.30", a["closed"] == 1 and abs(a["realised"] - 0.30) < 1e-9, a)
check("open position marked at its last live mark: -$0.10", a["open"] == 1 and abs(a["unrealised"] + 0.10) < 1e-9, a)
check("net and % of the $12.50 slot", abs(a["net"] - 0.20) < 1e-9 and abs(a["net_pct"] - 1.6) < 1e-9, a)
check("a stopped trade counts as a loss: -$0.40, no winner", abs(b["net"] + 0.40) < 1e-9 and b["winners"] == 0, b)
check("trades before the start and of unpinned strategies are left out",
      {x["symbol"] for x in r["trades"]} == {"AAA", "BBB", "CCC"}, r["trades"])
check("the account figure is Robinhood's, before and latest", r["account"][:2] == (76.0, 78.5), r["account"])
text = llr.render(r)
check("the report lists every trade and says which strategies are profitable",
      "Profitable (net > $0.00): 1 of 2: Lab aaa" in text and "| 3 | CCC |" in text, text)
check("the Telegram summary is short and per strategy", llr.summary(r).count("slot ") == 2)

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
