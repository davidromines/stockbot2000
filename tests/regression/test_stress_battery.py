"""Stage AG1: the stress battery (stress_battery.py). Strategies built to pass, or to fail one named test, get that verdict
from every adapter; the null, the delays and the variants are checked against sums done by hand."""
import runtime  # noqa: F401
import json
import sqlite3
import numpy as np
import pandas as pd

import conviction as cv
import simulator
import stress_battery as sb

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok: FAILS.append(name)


class CM:                                                            # 0.2% a round trip
    def __init__(self, cfg=None): pass
    def round_trip(self, usd, dollar_volume=None, shares=None): return np.zeros(np.shape(shares)) + 0.002 * usd


# --- the null ---------------------------------------------------------------------------------------------------------
rng = np.random.default_rng(1)
pool = np.arange(10.0)
x = sb.null_sums(rng, 4000, [(pool, 5), (pool, 1), (np.array([]), 3)])
check("null: the average draw is the pool's mean times the picks", abs(x.mean() - 27) < 0.3, x.mean())
check("null: half the pool without replacement stays in range", sb.null_sums(rng, 2000, [(pool, 5)]).max() <= 35)
check("null: buying everything on offer leaves nothing to test", set(sb.null_sums(rng, 5, [(pool, 10)])) == {45.0})

# --- genomes: 60 stocks, five years, each strategy reading its own column ------------------------------------------------
days = pd.bdate_range("2016-01-04", periods=1250)
T, D = 60, len(days)
g_ = np.random.default_rng(7)
sig = {k: g_.random((T, D)) for k in ("edge", "noise", "quick", "narrow", "thin")}


def frame(drift=0.0, only=None):
    """Opens and closes. A signal at bar k moves the open-to-open returns that follow it (k+1 is the buy)."""
    oo = g_.normal(drift, 0.004, (T, D))                             # return from open[k] to open[k+1]
    use = lambda n: only is None or only == n                        # noqa: E731
    for k in range(D - 12):
        if use("edge"):
            oo[:, k + 1:k + 7] += 0.006 * (sig["edge"][:, k] > 0.72)[:, None]
        if use("quick"):
            oo[:, k + 1] += 0.03 * (sig["quick"][:, k] > 0.95)       # the whole move is the first session
            oo[:, k + 2:k + 7] -= 0.004 * (sig["quick"][:, k] > 0.95)[:, None]
        if use("narrow"):
            w = sig["narrow"][:, k]
            oo[:, k + 1:k + 7] += np.where((w > 0.60) & (w < 0.63), 0.01, np.where((w > 0.45) & (w <= 0.60), -0.01, 0))[:, None]
        if use("thin"):
            oo[:, k + 1:k + 7] += 0.0004 * (sig["thin"][:, k] > 0.72)[:, None]
    o = 50 * np.cumprod(np.concatenate([np.ones((T, 1)), 1 + oo[:, :-1]], axis=1), axis=1)
    c = np.concatenate([o[:, 1:], o[:, -1:]], axis=1) * (1 + g_.normal(0, 0.0005, (T, D)))
    df = pd.DataFrame({"ticker": np.repeat([f"T{i:02d}" for i in range(T)], D), "date": np.tile(days, T), "open": o.ravel(),
                       "close": c.ravel(), "atr_14": c.ravel() * 0.02, "dollar_volume_20": 5e7})
    for n, v in sig.items():
        df[n] = v.ravel()
    return df


def genome(col, at, **risk):
    return {"entry": {"op": "gt", "args": [{"col": col}, {"const": at}]},
            "exit": {"op": "lt", "args": [{"col": "close"}, {"const": 0}]},
            "risk": {"stop_atr_multiple": 20.0, "max_hold_days": 5, **risk}}


labels = pd.DataFrame({"date": pd.bdate_range("2004-01-01", "2024-12-31").strftime("%Y-%m-%d")})
labels["state"] = np.where(np.arange(len(labels)) // 60 % 2, "Bull", "Bear")
labels["label"] = np.where(np.arange(len(labels)) // 90 % 2, "risk_on", "risk_off")
db = sqlite3.connect(":memory:")
db.row_factory = sqlite3.Row
labels.to_sql("market_regime", db, index=False)
import regime_map

def verdict(m): return sb.judge(m, regime_map.tag(db, m["trades"]))


def battery(col, at, df=None, runs=200, **risk):
    p = simulator.Panel(frame(only=col) if df is None else df, max_hold=10)
    g = genome(col, at, **risk)
    m = sb.measure_genome(g, p, CM(), 20.0, np.random.default_rng(5), runs=runs)
    return g, p, m, verdict(m)


g, p, m, v = battery("edge", 0.80)
check("genome: a steady edge passes all five", v["verdict"] == "PASS", (v["failures"], v["tests"]["plateau"]["cliffs"]))
r = simulator.simulate(g, p, CM(), 20.0)
check("...its base net is the simulator's own", abs(m["nets"]["base"] - r["pnl_series"].sum() / 20) < 1e-9)
check("...costs x2 takes the cost once more", abs(m["nets"]["base"] - m["nets"]["costs_x2"] - 0.002 * r["n_trades"]) < 1e-9)
o = p.open
hand = [(o[i + k + 1] if i + k + 1 < p.n and p.ticker_codes[i + k + 1] == p.ticker_codes[i] else x) / e - 1 - 0.002
        for i, k, e, x in zip(r["entry_rows"], r["exit_offset"], r["entry_price"], r["exit_price"])]
check("...the exit delay sells at the open one session later", abs(sum(hand) - m["nets"]["exit_delay"]) < 1e-3,
      (sum(hand), m["nets"]["exit_delay"]))
q = p.df.assign(edge=p.df.groupby("ticker", observed=True)["edge"].shift(1))
late = simulator.simulate(g, simulator.Panel(q, max_hold=10), CM(), 20.0)["pnl_series"].sum() / 20
check("...the entry delay acts on yesterday's signal", abs(late - m["nets"]["entry_delay"]) < 1e-9)
check("...the panel is left as it was found", not {"_en", "_ex", "_pool"} & set(p.df.columns))
halves = [sb.measure_genome(g, simulator.Panel(p.df[p.df["date"].between(a, b)].copy(), max_hold=10), CM(), 20.0,
                            np.random.default_rng(5), runs=200) for a, b in (("2016", "2018-06-30"), ("2018-07-01", "2022"))]
mm = sb.merge(halves)
check("chunks add up", len(mm["trades"]) == sum(len(h["trades"]) for h in halves) and len(mm["null"]) == 200
      and abs(mm["nets"]["base"] - sum(h["nets"]["base"] for h in halves)) < 1e-12)

_, _, m, v = battery("noise", 0.80, df=frame(drift=0.002, only="none"))
check("genome: a rising market alone fails the permutation test and no other", m["nets"]["base"] > 0
      and v["failures"] == ["permutation"], (m["nets"]["base"], v["failures"]))
_, _, m, v = battery("quick", 0.95, max_hold_days=3)
check("genome: an edge gone after one session fails the delay test", "delay" in v["failures"] and "permutation" not in v["failures"]
      and v["tests"]["delay"]["entry"] < 0, v["failures"])
_, _, m, v = battery("narrow", 0.60)
check("genome: a setting that works at one value only fails the plateau", "plateau" in v["failures"]
      and any("x0.8" in c for c in v["tests"]["plateau"]["cliffs"]), v["tests"]["plateau"]["cliffs"])
_, _, m, v = battery("thin", 0.80)
check("genome: an edge thinner than the fill gap fails the cost test and no other", v["failures"] == ["costs"] and m["nets"]["base"] > 0,
      (v["failures"], m["nets"]["base"]))

# --- variants ---------------------------------------------------------------------------------------------------------
tree = {"entry": {"op": "and", "args": [
            {"op": "gt", "args": [{"op": "rank", "args": [{"col": "roc_20"}]}, {"const": 0.9}]},
            {"op": "gt", "args": [{"col": "golden_cross"}, {"const": 0.5}]},
            {"op": "lt", "args": [{"op": "ts_mean", "args": [{"col": "rsi_14"}], "n": 3}, {"const": 30}]}]},
        "exit": {"op": "gt", "args": [{"col": "rsi_14"}, {"const": 70}]},
        "risk": {"stop_atr_multiple": 2.0, "take_profit_pct": None, "max_hold_days": 55}}
before = json.dumps(tree)
vs = sb.genome_variants(tree, max_hold=60)
key = {(n, f): v for n, f, v in vs}
names = {n for n, _ in key}
check("variants leave the genome alone", json.dumps(tree) == before)
check("a 0/1 column's 0.5 is not a setting", not any("golden_cross" in n for n in names), names)
rk = [v["entry"]["args"][0]["args"][1]["const"] for (n, f), v in key.items() if "rank" in n and f == 1.2]
check("a rank threshold scales the share it selects (top 10% -> top 12%)", len(rk) == 1 and abs(rk[0] - 0.88) < 1e-9, rk)
ns = [v["entry"]["args"][2]["args"][0]["n"] for (n, f), v in key.items() if n.endswith("lookback")]
check("a 3-bar lookback has two variants, 2 and 4", sorted(ns) == [2, 4], ns)
check("a hold past the panel's limit is left out", [f for (n, f) in key if n == "max_hold_days"] == [0.8, 0.9])
check("no variant of a target that is not set", "take_profit_pct" not in names)

# --- the timing rule --------------------------------------------------------------------------------------------------
def timing(oo, rule, lb, stop=None, runs=150):
    n = len(oo)
    d = pd.bdate_range("2008-01-01", periods=n)
    o = 100 * np.cumprod(np.concatenate([[1.0], 1 + oo[:-1]]))
    c = np.concatenate([o[1:], o[-1:]])
    dd = {"dates": pd.to_datetime(d), "open": o, "close": c, "atr": c * 0.02, "start": "2008-06-02", "ticker": "QQQ",
          "rule": rule, "lookbacks": lb, "stop": stop or 10.0, "cooldown": 5}
    return dd, sb.measure_timing(dd, CM(), np.random.default_rng(3), runs=runs)


tr = np.random.default_rng(11)
n = 2600
block = np.repeat(tr.random(n // 65) > 0.4, 65)
trend = np.where(block, 0.0025, -0.0025) + tr.normal(0, 0.004, n)
mom = lambda s, slow: s.pct_change(slow) > 0                         # noqa: E731
d, m = timing(trend, mom, {"slow lookback": 15})
v = verdict(m)
check("timing: momentum in a trending series passes", v["verdict"] == "PASS", (v["failures"], v["tests"]))
sp = m["trades"]
check("timing: one trade per holding, all in the ETF", len(sp) > 10 and set(sp["ticker"]) == {"QQQ"}, len(sp))
check("timing: costs x2 takes less than the base, the fill gap more than costs", m["nets"]["base"] > m["nets"]["costs_x2"]
      and abs(m["nets"]["base"] - m["nets"]["buy_gap"] - sb.BUY_GAP * len(sp)) < 1e-9)
_, m = timing(tr.normal(0.0006, 0.004, n), mom, {"slow lookback": 15})
v = verdict(m)
check("timing: a drifting series without trends fails the permutation test", "permutation" in v["failures"], v["tests"]["permutation"])

# --- the basket -------------------------------------------------------------------------------------------------------
cv.costs_mod.CostModel = CM
wk = pd.date_range("2014-01-01", "2020-12-30", freq="W-WED")
br = np.random.default_rng(3)


def basket(skill):
    rows, px = [], {}
    for i in range(80):
        f, p_ = i / 79, 20.0
        for w in wk:
            p_ *= 1 + 0.004 * ((f if skill else 0.75) - 0.3) + br.normal(0, 0.01)
            px[(f"T{i:02d}", str(w)[:10])] = p_
            q = f if skill else br.random()
            rows.append({"ticker": f"T{i:02d}", "date": w, "close": p_, "fcf_to_price": q, "earnings_yield": q,
                         "piotroski_f": 9 * q, "market_cap": 1e9})

    def prices(conn, tickers, ds):                                   # the next session closes where the review did
        prev = {str(w + pd.Timedelta(days=1))[:10]: str(w)[:10] for w in wk}
        return pd.DataFrame({t: [px.get((t, prev.get(d_, d_)), np.nan) for d_ in ds] for t in tickers}, index=ds)

    sc = {**cv.RESEARCH_SCREENS["published_four"], "name": "published_four"}
    return sb.measure_basket(None, {}, pd.DataFrame(rows), sc, cv.PUB_ARGS, "2015-01-01", "2020-12-31",
                             np.random.default_rng(3), runs=200, px=prices)


m = basket(True)
v = verdict(m)
check("basket: factors that know the future pass", v["verdict"] == "PASS", (v["failures"], v["tests"]))
check("basket: a delay to an identical price changes nothing", abs(m["nets"]["entry_delay"] - m["nets"]["base"]) < 1e-9
      and abs(m["nets"]["exit_delay"] - m["nets"]["base"]) < 1e-9)
m = basket(False)
v = verdict(m)
check("basket: random factors in a rising market make money and fail the permutation test", m["nets"]["base"] > 0
      and "permutation" in v["failures"], (m["nets"]["base"], v["failures"]))

# --- the judge, rule by rule --------------------------------------------------------------------------------------------
def made(**kw):
    t = pd.DataFrame({"ticker": "A", "entry_date": pd.to_datetime([f"{y}-06-0{d}" for y in range(2010, 2020) for d in (1, 2, 3)]),
                      "ret": 0.01})
    base = {"trades": t, "nets": {"base": 1.0, "costs_x2": 0.5, "buy_gap": 0.5, "entry_delay": 0.5, "exit_delay": 0.5,
                                  **{("a", f): 0.8 for f in sb.FACTORS}},
            "real": 1.0, "null": np.linspace(-1, 0.9, 100), "literal_real": 1.0, "literal": np.zeros(100), "literal_what": "x"}
    base["nets"].update(kw.pop("nets", {}))
    return {**base, **kw}


def fails(m, tagged=None):
    return sb.judge(m, m["trades"].assign(state="Bull", label="risk_on") if tagged is None else tagged)["failures"]


check("judge: the clean case passes", fails(made()) == [], fails(made()))
check("judge: beating 94% of the runs is not enough", fails(made(null=np.r_[np.zeros(94), np.full(6, 2.0)])) == ["permutation"])
check("judge: 95% is", fails(made(null=np.r_[np.zeros(95), np.full(5, 2.0)])) == [])
check("judge: a tie with the null does not count as a win", fails(made(null=np.ones(100))) == ["permutation"])
for k, t in (("costs_x2", "costs"), ("buy_gap", "costs"), ("entry_delay", "delay"), ("exit_delay", "delay")):
    check(f"judge: {k} at zero fails {t}", fails(made(nets={k: 0.0})) == [t])
check("judge: x1.2 below half the base is a cliff", fails(made(nets={("a", 1.2): 0.49})) == ["plateau"])
check("judge: x1.1 below half is not", fails(made(nets={("a", 1.1): 0.49})) == [])
check("judge: two of four variants losing fails", fails(made(nets={("a", 1.1): -0.1, ("a", 0.9): -0.1})) == ["plateau"])
per = {"base": 100, **{("a", f): 100 for f in sb.FACTORS}}
check("judge: a stock picker's variant that trades a quarter as often for the same gain each is no cliff",
      fails(made(nets={("a", 1.2): 0.25}, counts={**per, ("a", 1.2): 25})) == [])
check("judge: ...and one that trades three times as often for a third of the gain each is",
      fails(made(nets={("a", 0.8): 1.0}, counts={**per, ("a", 0.8): 300})) == ["plateau"])
check("judge: ...and one that never trades is", fails(made(nets={("a", 1.2): 0.0}, counts={**per, ("a", 1.2): 0})) == ["plateau"])
t = made()["trades"]
six = t.assign(ret=np.where(t["entry_date"].dt.year < 2016, 0.01, -0.001))
five = t.assign(ret=np.where(t["entry_date"].dt.year < 2015, 0.01, -0.001))
check("judge: 6 of 10 years pass, 5 fail", fails(made(trades=six)) == [] and fails(made(trades=five)) == ["regimes"])
tag = lambda m_, k: m_["trades"].assign(ret=[-0.02] * k + [0.05] * (30 - k), state=["Bear"] * k + ["Bull"] * (30 - k),  # noqa: E731
                                        label="neutral")
check("judge: a regime of 20 trades at -2% fails, one of 19 does not", fails(made(), tag(made(), 20)) == ["regimes"]
      and fails(made(), tag(made(), 19)) == [])
check("judge: no regime data is not a pass", fails(made(), made()["trades"].assign(state="x", label="y").iloc[:0]) == ["regimes"])
check("judge: no trades is a failure", sb.judge(made(trades=t.iloc[:0]), t.iloc[:0])["verdict"] == "FAIL")

# --- live against paper -----------------------------------------------------------------------------------------------
db.executescript("""
CREATE TABLE slot_trades (id INTEGER PRIMARY KEY, mode TEXT, at TEXT, slot_id INT, strategy_key TEXT, symbol TEXT, action TEXT,
  quantity REAL, price REAL, signal_id TEXT, reason TEXT, asset_type TEXT);
CREATE TABLE orders (signal_id TEXT, mode TEXT, created_at TEXT, quote_price REAL);
CREATE TABLE slot_marks (mode TEXT, symbol TEXT, at TEXT, price REAL, slot_id INT, strategy_key TEXT);
CREATE TABLE league_strategies (strategy_key TEXT, parent_key TEXT);
CREATE TABLE paper_trades (run_id TEXT, ticker TEXT, entry_date TEXT, fill_date TEXT, entry_price REAL, exit_price REAL);
CREATE TABLE paper_positions (run_id TEXT, ticker TEXT, entry_date TEXT, fill_date TEXT, entry_price REAL);
CREATE TABLE minute_bars (ticker TEXT, ts TEXT, open REAL);
CREATE TABLE prices (ticker TEXT, date TEXT, open REAL);
INSERT INTO league_strategies VALUES ('paper:small','paper:big');
INSERT INTO paper_trades VALUES ('big','AAA','2026-12-01','2026-12-02',100,110);
INSERT INTO paper_positions VALUES ('small','BBB','2026-12-02','2026-12-03',50);
INSERT INTO minute_bars VALUES ('AAA','2026-12-02 10:01',100),('AAA','2026-12-02 10:30',99);
INSERT INTO prices VALUES ('AAA','2026-12-02',100),('BBB','2026-12-03',50),('CCC','2026-12-03',10);
INSERT INTO slot_trades (mode,at,slot_id,strategy_key,symbol,action,quantity,price,reason) VALUES
 ('LIVE','2026-12-02T14:35:00+00:00',2,'paper:big','AAA','OPEN',1,101,'x'),
 ('LIVE','2026-12-03T15:01:00+00:00',2,'paper:big','BBB','OPEN',1,51,'x'),
 ('LIVE','2026-12-03T15:01:00+00:00',5,'paper:other','CCC','OPEN',1,20,'x'),
 ('LIVE','2026-12-08T14:35:00+00:00',2,'paper:big','AAA','CLOSE',1,106.05,'x');
""")
lv = sb.live_vs_sim(db, "paper:big")
check("live: both buys matched, one in the strategy's own fund and one in its replica", (lv["buys"], lv["matched_buys"]) == (2, 2), lv)
check("live: the fill gap", abs(lv["fill_gap"] - 0.015) < 1e-9, lv["fill_gap"])
check("live: +5% live against +10% on paper trails", abs(lv["live_minus_paper"] + 0.05) < 1e-9 and lv["trails"], lv)
check("live: waiting 30 minutes would have paid 1% less", abs(lv["wait_30_min"] + 0.01) < 1e-9 and lv["wait_30_min_n"] == 1, lv)
check("live: a strategy without a paper record says so", sb.live_vs_sim(db, "pair:x")["matched_buys"] == 0)
gap = sb.pooled_gap(db)
check("pooled gap: split by time of day, a restated open left out", gap["open"]["n"] == 1 and gap["10:00"]["n"] == 1
      and abs(gap["10:00"]["mean"] - 0.02) < 1e-9, gap)

# --- the record -------------------------------------------------------------------------------------------------------
s = {"key": "paper:big", "version": 1, "slot": "2", "start": "2007-01-01", "end": "2022-12-31"}
res = verdict(made(null=np.ones(100)))
sb.store(db, "2026-12-24T00:00:00+00:00", s, res, lv)
sb.store(db, "2026-12-23T00:00:00+00:00", s, verdict(made()), lv)
got = db.execute("SELECT test, passes, value FROM stress_battery WHERE run_at LIKE '2026-12-24%'").fetchall()
check("stored: a row per test, the live comparison and the verdict", len(got) == 7
      and {r["test"]: r["passes"] for r in got}["verdict"] == 0, [tuple(r) for r in got])
back = sb.stored(db)
check("the newest run reads back with its verdict", len(back) == 1 and back[0][1]["failures"] == ["permutation"], back)
text = sb.render(back, gap)
check("the report names the failure", "**FAIL** (1)" in text and "| 2 | paper:big |" in text and "beats 0.0%" in text, text[:900])
import backup
check("the table is backed up", any("stress_battery" in json.dumps(g_, default=str) for g_ in [backup.GROUPS]))

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
