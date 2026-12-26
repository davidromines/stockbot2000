"""
etf_rules.py: published ETF rules through one engine. No rule sees the future (a rule's past answers do not change when later days
are added); a decision is traded at the next open; stops, the time limit and the cooldown work; FRED numbers count only once they
could be read; the paper fund makes the trades the backtest makes; a rule that made money reaches paper and one that lost does
not; a slot gets its funds and exits. In-memory database, made-up prices.
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import datetime as dt
import json
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import numpy as np
import pandas as pd

import contenders
import cot
import etf_rules as er
import holdout
import league
import paper_trading as pt
import rotation
import rotation_funds as rf
import slot_trader as st
import stop_plans
import strategy_objects as so
import trading_calendar as tc

FAILS = []
CFG = {"risk": {"position_size_usd": 20.0, "max_open_positions": 5}, "paper": {"positions": 20}, "costs": {"enabled": False}}


def check(name, ok, detail=""):
    print(f"  {'ok  ' if ok else 'FAIL'}  {name}" + ("" if ok else f"  [{str(detail)[:300]}]"))
    if not ok:
        FAILS.append(name)


NEW = [n for n, r in er.RULES.items() if r["tickers"] is er.new_listings]  # the rules on companies new to the market
FIXED = [n for n, r in er.RULES.items() if not callable(r["tickers"]) and not r["more"]]     # test_fund_navs, _index_members, _fund_payout have the rest
TICKERS = sorted({t for n in FIXED for t in er.RULES[n]["tickers"]})
DAYS = [str(d)[:10] for d in tc.sessions(dt.date(2015, 1, 2), dt.date(2019, 12, 31))]


def market(conn, seed=1):
    rng = np.random.default_rng(seed)
    conn.execute("CREATE TABLE prices (ticker TEXT, date TEXT, open REAL, high REAL, low REAL, close REAL, volume REAL)")
    conn.execute("CREATE TABLE rates (series TEXT, date TEXT, value REAL)")
    for t in TICKERS:
        c = 50 * np.exp(np.cumsum(rng.normal(0.0003, 0.013, len(DAYS))))
        o = c * np.exp(rng.normal(0, 0.004, len(DAYS)))
        hi, lo = np.maximum(o, c) * (1 + rng.random(len(DAYS)) * .006), np.minimum(o, c) * (1 - rng.random(len(DAYS)) * .006)
        conn.executemany("INSERT INTO prices VALUES (?,?,?,?,?,?,1e7)", zip([t] * len(DAYS), DAYS, o.tolist(), hi.tolist(), lo.tolist(), c.tolist()))
    for s, mid, sd in (("VIXCLS", 18, 3), ("VXVCLS", 19, 2), ("BAA10Y", 2.5, .3), ("T10Y3M", .5, 1), ("DGS3MO", 1, .1)):
        conn.executemany("INSERT INTO rates VALUES (?,?,?)", [(s, d, float(mid + rng.normal(0, sd))) for d in DAYS])
    conn.execute("CREATE TABLE market_breadth (date TEXT PRIMARY KEY, stocks INTEGER, rising INTEGER, falling INTEGER, highs INTEGER, "
                 "lows INTEGER, above200 INTEGER)")
    swing = np.sin(np.arange(len(DAYS)) / 40)                              # slow waves, so that every breadth rule finds its moment
    for i, d in enumerate(DAYS):
        up = int(np.clip(500 + 330 * np.sin(i / 9) * abs(swing[i]) + rng.normal(0, 30), 20, 960))
        conn.execute("INSERT INTO market_breadth VALUES (?,?,?,?,?,?,?)", (d, 1000, up, 980 - up, int(50 + 45 * swing[i]), int(50 - 45 * swing[i]),
                                                                          int(500 + 420 * swing[i])))
    d, end = dt.date(2014, 1, 4), dt.date(2019, 12, 31)
    while d <= end:
        conn.execute("INSERT INTO rates VALUES ('ICSA', ?, ?)", (d.isoformat(), float(300 + rng.normal(0, 20))))
        conn.execute("INSERT INTO rates VALUES ('WALCL', ?, ?)", (d.isoformat(), float(4000 + rng.normal(0, 200))))
        conn.executemany("INSERT INTO rates VALUES (?,?,?)", [(x, d.isoformat(), float(rng.normal(0.05, 0.1))) for x in cot.SERIES])
        d += dt.timedelta(days=7)


C = sqlite3.connect(":memory:")
C.row_factory = sqlite3.Row
market(C)

print("EVERY RULE")
P, HALF = er.load(C, TICKERS, DAYS[0], DAYS[-1]), DAYS[-180]
SHORT = er.load(C, TICKERS, DAYS[0], HALF)
late, idle, wrong = [], [], []
for n in FIXED:
    a, b = er.wants(P, n), er.wants(SHORT, n)
    if not np.allclose(a.loc[:HALF].to_numpy() > 0, b.to_numpy() > 0):
        late.append(n)
    if not (a > 0).any(axis=None):
        idle.append(n)
    if a.iloc[: er.RULES[n]["warm"] - 1].to_numpy().any():
        wrong.append(n)
check(f"no answer changes when later days are added ({len(FIXED)} rules)", not late, late)
check("every rule holds something at some time", not idle, idle)
check("no rule holds anything before its funds have enough history", not wrong, wrong)
check("every rule names its source and says what it does", all(r["source"] and r["says"] and r["k"] >= 1 for r in er.RULES.values()))
check("no fund is asked for more places than it has", all(er.RULES[n]["k"] <= len(er.RULES[n]["tickers"]) for n in FIXED))

print("COMPANIES NEW TO THE MARKET")
C.execute("CREATE TABLE symbols (ticker TEXT, name TEXT, security_type TEXT, data_quality TEXT)")


def lists(ticker, day, path, name="Some Company", volume=1e7, kind="common_stock"):
    i = DAYS.index(day)
    C.execute("INSERT INTO symbols VALUES (?,?,?,NULL)", (ticker, name, kind))
    C.executemany("INSERT INTO prices VALUES (?,?,?,?,?,?,?)", [(ticker, d, x * .995, x * 1.01, x * .98, x, volume) for d, x in zip(DAYS[i:], path)])


wave = 20 + 3 * np.sin(np.arange(400) / 12) + np.arange(400) * .02
first = "2016-03-01"
lists("NEWA", first, wave), lists("NEWB", "2016-03-08", wave), lists("NEWC", "2019-06-03", wave)
lists("FLAT", first, 10 + np.arange(400) * .001), lists("PENY", first, wave / 10), lists("THIN", first, wave, volume=1e3)
lists("BLNK", first, wave, name="Blank Acquisition Corp"), lists("FUND", first, wave, kind="etf"), lists("OLDY", DAYS[0], wave)
listed = er.new_listings(C, DAYS[0], DAYS[-1])
check("counted: real companies whose first trade we have; not a shell, a penny stock, one nobody trades, a fund or an old one",
      listed == ["NEWA", "NEWB", "NEWC"], listed)
at = DAYS.index(first) + 9
check("a listing is known after its tenth session, not before",
      er.new_listings(C, DAYS[0], DAYS[at - 1]) == [] and er.new_listings(C, DAYS[0], DAYS[at]) == ["NEWA"])
for n in NEW:
    p = er.load_for(C, n, DAYS[0], DAYS[-1])
    w = er.wants(p, n)
    sim = er.simulate(p, w, er.RULES[n]["k"], DAYS[1], DAYS[-1])
    cut = DAYS[DAYS.index(first) + {"quiet_period_end": 22, "new_issue_breakout": 92}[n]]
    early = er.wants(er.load_for(C, n, DAYS[0], cut), n)
    check(f"{n}: buys each of them, {sim['n_trades']} trades", {x["ticker"] for x in sim["trades"]} == {"NEWA", "NEWB", "NEWC"})
    check("  no answer changes when later days are added", np.allclose(w.loc[:cut, early.columns], early) and (early > 0).any(axis=None))
    now = er.current(C, er.params(n), cut)["holdings"]
    check("  the live reading is the tested one", now and now == list(early.iloc[-1][early.iloc[-1] > 0].sort_values(ascending=False).index), now)
q = er.wants(er.load_for(C, "quiet_period_end", DAYS[0], DAYS[-1]), "quiet_period_end")["NEWA"]
days = [(dt.date.fromisoformat(d) - dt.date.fromisoformat(first)).days for d in q.index[q > 0]]
check("held from day 19 to day 35 after the first trade", days[0] >= 19 and days[-1] <= 35 and len(days) >= 10, days)

print("THE CALENDAR AND THE FIGURES")
i = P.dates.index("2018-08-30")
check("the session before the last of the month sees it coming", P.left[i] == 0 and P.next[i] == dt.date(2018, 8, 31))
check("the month ends on its last session", P.month_end[P.dates.index("2018-08-31")] and not P.month_end[i])
check("the session before a holiday", P.before_holiday[P.dates.index("2018-07-02")] and not P.before_holiday[P.dates.index("2018-07-03")],
      [d for d, x in zip(P.dates, P.before_holiday) if x][:5])
v = P.known("VIXCLS")
raw = dict(C.execute("SELECT date, value FROM rates WHERE series='VIXCLS'").fetchall())
check("a daily figure counts one session late", v.iloc[i] == raw[P.dates[i - 1]])
claims = dict(C.execute("SELECT date, value FROM rates WHERE series='ICSA'").fetchall())
seen = P.known("ICSA").iloc[i]
check("weekly claims count seven days late", seen == claims[max(d for d in claims if d <= "2018-08-23")])
gone = er.Panel(P.o, P.h, P.l, P.c, {"VIXCLS": pd.Series([10.0], index=["2016-01-04"])}).known("VIXCLS")
check("an old figure is unknown, not carried", gone["2016-01-08"] == 10 and np.isnan(gone["2016-03-01"]))

print("THE ENGINE")
idx = DAYS[:60]
flat = pd.DataFrame({"SPY": 100.0, "AAA": 100.0}, index=idx)


def panel(close):
    return er.Panel(close.shift(1).fillna(100.0), close + 1, close - 1, close)


w = pd.DataFrame({"AAA": 0.0}, index=idx)
w.iloc[20:30] = 1.0
up = flat.copy()
up["AAA"] = 100 + np.arange(60.0)
s = er.simulate(panel(up), w, 1, idx[1], idx[-1], bps=0)
t = s["trades"][0]
check("bought at the open after the first yes, sold at the open after the first no",
      s["n_trades"] == 1 and (t["entry_date"], t["exit_date"]) == (idx[21], idx[31]) and abs(t["ret_net"] - (130 / 120 - 1)) < 1e-9, t)
check("the money follows the trade", abs(s["equity"].iloc[-1] - 130 / 120) < 1e-9, s["equity"].iloc[-1])
fee = er.simulate(panel(up), w, 1, idx[1], idx[-1], bps=5)
check("5 bp a side", abs(fee["trades"][0]["ret_net"] - (130 / 120 * 0.9995 / 1.0005 - 1)) < 1e-9 and fee["mean_net"] < fee["mean_gross"])
on = pd.DataFrame({"AAA": 1.0}, index=idx)
drop = flat.copy()
drop.loc[idx[30]:, "AAA"] = 60.0
s = er.simulate(panel(drop), on, 1, idx[1], idx[-1], bps=0)
check("a close through the stop sells at the next open, then five sessions of rest",
      s["trades"][0]["why"] == "stop" and s["trades"][0]["exit_date"] == idx[31] and s["trades"][1]["entry_date"] == idx[37],
      [(x["why"], x["entry_date"], x["exit_date"]) for x in s["trades"]] + [idx[31], idx[37]])
long = pd.DataFrame({"SPY": 100.0, "AAA": 100.0}, index=DAYS[:400])
s = er.simulate(panel(long), pd.DataFrame({"AAA": 1.0}, index=DAYS[:400]), 1, DAYS[1], DAYS[399], bps=0)
check("252 sessions at most", s["trades"][0]["why"] == "time" and DAYS.index(s["trades"][0]["exit_date"]) - DAYS.index(s["trades"][0]["entry_date"]) == 252)
two = pd.DataFrame({"AAA": 1.0, "SPY": 2.0}, index=idx)
s = er.simulate(panel(flat), two, 1, idx[1], idx[-1], bps=0)
check("with one place the first choice gets it", {x["ticker"] for x in s["trades"]} == {"SPY"})
s = er.simulate(panel(flat), pd.DataFrame(0.0, index=idx, columns=["AAA"]), 1, idx[1], idx[-1])
check("a rule that never buys has no trades and no profit", s["n_trades"] == 0 and s["mean_net"] == 0 and s["cagr"] == 0)

print("PAPER MAKES THE SAME TRADES")
so.init(C), league.init(C), pt.init(C), holdout.init(C)
cost = __import__("costs").CostModel(CFG)
FROM = DAYS.index("2019-01-31")
for name in ("connors_rsi2", "country_momentum", "turn_of_month"):
    q = er.params(name)
    rid = pt.start(C, CFG, name, strategy=json.dumps(er.genome(q)))
    C.execute("UPDATE paper_runs SET started_on=? WHERE run_id=?", (DAYS[FROM], rid))
    for d in DAYS[FROM: FROM + 160]:
        pt._rotation_step(C, CFG, dict(C.execute("SELECT * FROM paper_runs WHERE run_id=?", (rid,)).fetchone()), d, cost)
    got = {(r[0], r[1], r[2], round(r[3], 4), r[4]) for r in C.execute(
        "SELECT ticker, fill_date, exit_fill_date, pnl_pct, exit_reason FROM paper_trades WHERE run_id=?", (rid,))}
    p = er.load(C, er.RULES[name]["tickers"], DAYS[0], DAYS[FROM + 159])
    sim = er.simulate(p, er.wants(p, name), er.RULES[name]["k"], DAYS[FROM + 1], DAYS[FROM + 159])
    want = {(x["ticker"], x["entry_date"], x["exit_date"], round(x["ret_gross"] * 100, 4), x["why"]) for x in sim["trades"] if x["why"] != "window ended"}
    check(f"{name}: {len(want)} trades, the same in both", got == want and len(want) >= 2, (sorted(got - want)[:2], sorted(want - got)[:2]))
    held = [dict(r) for r in C.execute("SELECT * FROM paper_positions WHERE run_id=?", (rid,))]
    check("  open positions carry a stop below their price", all(0 < x["stop_price"] < x["entry_price"] for x in held))
    check("  nothing dated before the fund began", C.execute("SELECT MIN(date) FROM paper_equity WHERE run_id=?", (rid,)).fetchone()[0] > DAYS[FROM])

print("THROUGH THE TESTS TO PAPER")
rf.WINDOWS.update(backtest=(DAYS[260], DAYS[600]), validation=(DAYS[601], DAYS[900]))
rf.UNSEEN = DAYS[901]
real = er.simulate


def fake(mean, cagr=0.05):
    return lambda p, w, k, a, b, bps=5.0: real(p, w, k, a, b) | {"mean_net": mean, "mean_gross": mean, "cagr": cagr, "n_trades": 40}


er.simulate = fake(0.004)
good = er.run(C, CFG, ["golden_cross"])[0]
er.simulate = fake(-0.001)
bad = er.run(C, CFG, ["macd_12_26_9"])[0]
er.simulate = fake(0.001, cagr=-0.02)
half = er.run(C, CFG, ["aroon_25"])[0]
er.simulate = real
check("a rule that made money is on paper", good["state"] == "PAPER", good)
check("one that lost is rejected, its later data unread", bad["state"] == "REJECTED" and holdout.result(C, bad["key"], 1) is None, bad)
check("so is one whose trades average a gain while the money shrinks", half["state"] == "REJECTED", half)
check("a tested rule is not tested again", er.run(C, CFG, ["golden_cross", "macd_12_26_9"]) == [])
label = C.execute("SELECT r.label, r.family FROM paper_runs r JOIN factory_paper_link l ON l.run_id=r.run_id WHERE l.strategy_key=?",
                  (good["key"],)).fetchone()
check("the paper fund is named after the rule", tuple(label) == ("ETF rule: golden cross", "etf_rule_trend"), tuple(label))
check("the report prints", "golden_cross" in er.report(C) and "not run" in er.report(C))
ev = contenders._factory(C, CFG)[(good["key"], 1)]
check("the contender list reads its history, 2020-2022 and later results",
      all(abs(ev[x][0] - 0.004) < 1e-9 for x in ("history", "validation", "unseen")), ev)

print("IN A SLOT")
g = rf.genome(er.params("country_momentum"))
cands, exits = st._rotation_signals(C, g)
now = er.current(C, er.params("country_momentum"))["holdings"]
check("the slot buys what the rule wants, best first", list(cands["ticker"]) == now and len(now) == 4, (list(cands["ticker"]), now))
check("and sells what it no longer wants", "XLF" in exits and now[0] not in exits)
check("its stop plan is valid", stop_plans.validate(stop_plans.from_genome(g))[0])
check("rotation.current passes a rule on", rotation.current(C, er.params("halloween"))["holdings"] == ["SPY"])

print("\n  ALL PASS" if not FAILS else f"\n  {len(FAILS)} FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
