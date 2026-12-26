"""Stage AL: the second-market check (second_market.py). Strategies built to work everywhere, in a few names only or in one size
only get that verdict; the sums are checked by hand; what is not a stock ETF stays out; nothing is measured twice."""
import runtime  # noqa: F401
import sqlite3
import numpy as np
import pandas as pd

import second_market as sm
import simulator

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if not ok else ""))
    if not ok: FAILS.append(name)


class CM:                                                            # 0.2% a round trip
    def round_trip(self, usd, dollar_volume=None, shares=None): return np.zeros(np.shape(shares)) + 0.002 * usd


# --- the sums ---------------------------------------------------------------------------------------------------------
A = lambda *x: np.array(x)                                           # noqa: E731
s, n = sm.ahead(A(0, 0, 2), A(.10, .04, .5), A(0, 0, 1), A(.01, .03, .9), 3)
check("ahead: each pick less the mean random return of its date; a date without random names is left out",
      n == 2 and abs(s - (.08 + .02)) < 1e-12, (s, n))
H = sm.halves(["AAA", "BBB", "CCC"])
check("halves depend on the name alone", (sm.halves(["CCC", "ZZZ", "AAA"])[[2, 0]] == H[[0, 2]]).all() and H.shape == (3, sm.HALVES))
check("...and are halves", 0.45 < sm.halves([f"T{i}" for i in range(400)]).mean() < 0.55)

# --- genomes: 60 stocks, three years -------------------------------------------------------------------------------------
days, T = pd.bdate_range("2016-01-04", periods=750), 60
D = len(days)


def frame(who, seed=7):
    """A signal at bar k lifts the five sessions after it, but only for the names in `who`."""
    r = np.random.default_rng(seed)
    x = r.random((T, D))
    oo = r.normal(0, 0.004, (T, D))
    for k in range(D - 12):
        oo[:, k + 1:k + 6] += 0.006 * ((x[:, k] > 0.9) & who)[:, None]
    o = 50 * np.cumprod(np.concatenate([np.ones((T, 1)), 1 + oo[:, :-1]], axis=1), axis=1)
    c = np.concatenate([o[:, 1:], o[:, -1:]], axis=1)
    return pd.DataFrame({"ticker": np.repeat([f"T{i:02d}" for i in range(T)], D), "date": np.tile(days, T), "open": o.ravel(),
                         "close": c.ravel(), "atr_14": c.ravel() * 0.02, "dollar_volume_20": np.repeat(1e6 * (1 + np.arange(T)), D),
                         "sig": x.ravel()})


G = {"entry": {"op": "gt", "args": [{"col": "sig"}, {"const": 0.9}]}, "exit": {"op": "lt", "args": [{"col": "close"}, {"const": 0}]},
     "risk": {"stop_atr_multiple": 20.0, "max_hold_days": 5}}
i = np.arange(T)


def go(who, df=None, split=True):
    p = simulator.Panel(frame(who) if df is None else df, max_hold=10)
    return p, sm.measure_panel(G, p, CM(), 20.0, np.random.default_rng(5), split)


p, m = go(i >= 0)
v = sm.judge({"us": m})
check("an edge in every company holds", v["verdict"] == "HOLDS" and set(v["tests"]) == {"names", "size"}, v)
r = simulator.simulate(G, p, CM(), 20.0)
check("...its net is the simulator's own", abs(m["all"][2] - r["pnl_series"].sum() / 20) < 1e-9 and m["all"][1] == r["n_trades"])
check("...both sides together are all its trades", m["large"][1] + m["small"][1] == r["n_trades"], (m["large"], m["small"]))
check("...the panel is left as it was found", "_pool" not in p.df)
check("...the heavily traded half is the upper half", m["large"][1] / r["n_trades"] > 0.4)
v = sm.judge({"us": go(np.isin(i, (3, 40)))[1]})
check("an edge in two companies out of sixty fails the halves", "names" in v["failures"] and v["tests"]["names"]["value"] < 0.95, v)
v = sm.judge({"us": go(i < 30)[1]})
check("an edge in the lightly traded half only fails on size", "size" in v["failures"] and v["tests"]["size"]["small"] > 0.01
      and v["tests"]["size"]["large"] < 0, v["tests"])
whole = frame(i >= 0)
cut = pd.Timestamp(days[400])
parts = [go(None, d.reset_index(drop=True))[1] for d in (whole[whole["date"] < cut], whole[whole["date"] >= cut])]
both = sm.add(parts)
check("chunks of years add up", both["all"][1] == parts[0]["all"][1] + parts[1]["all"][1] and both["names"].shape == (sm.HALVES, 2)
      and np.allclose(both["names"], parts[0]["names"] + parts[1]["names"]) and sm.add([]) is None)
none = {**G, "entry": {"op": "gt", "args": [{"col": "sig"}, {"const": 2}]}}
check("a strategy that never trades there is not measured", sm.measure_panel(none, p, CM(), 20.0, np.random.default_rng(1)) is None
      and sm.judge({"us": None})["verdict"] == "NOT MEASURED")

# --- the other markets ------------------------------------------------------------------------------------------------
us = {"all": A(9., 100, 9), "names": np.tile(A(4., 50), (sm.HALVES, 1)), "large": A(4., 50, 4), "small": A(5., 50, 5)}
f = lambda ahead, n, net: {"all": A(ahead, n, net)}                  # noqa: E731
check("foreign: ahead of random names but losing money fails", sm.judge({"us": us, "foreign": f(2., 40, -1.)})["failures"] == ["foreign"])
check("etfs: making money but behind random names fails", sm.judge({"us": us, "etfs": f(-1., 40, 3.)})["failures"] == ["etfs"])
x = sm.judge({"us": us, "foreign": f(-2., 29, -2.), "etfs": f(1., 30, 1.)})
check("fewer than 30 trades decides nothing", x["verdict"] == "HOLDS" and "foreign" not in x["tests"] and "etfs" in x["tests"], x)
won = {k: (2., 1.) for k in sm.INDEXES[:4]} | {k: (1., 2.) for k in sm.INDEXES[4:]}
check("the timing rule needs four of six indexes", sm.judge({"indexes": won})["verdict"] == "HOLDS"
      and sm.judge({"indexes": won | {"SPY": (0., 1.)}})["failures"] == ["indexes"])
out_ = ["ProShares UltraPro QQQ", "Direxion Daily Semiconductor Bull 3X Shares", "iShares 20+ Year Treasury Bond ETF", "SPDR Gold Shares",
        "JPMorgan Equity Premium Income ETF", "iShares Bitcoin Trust", "ProShares Short S&P500", "Vanguard Total Bond Market ETF",
        "Invesco DB Commodity Index Tracking Fund", "GraniteShares 2x Long NVDA Daily ETF"]
in_ = ["SPDR S&P 500 ETF Trust", "iShares MSCI Emerging Markets ETF", "Vanguard Information Technology ETF", "iShares Russell 2000 ETF",
       "VanEck Semiconductor ETF", "Invesco QQQ Trust, Series 1", "SPDR S&P Regional Banking ETF", "iShares MSCI Brazil ETF"]
check("leveraged, bond, option, commodity and crypto funds are out", all(sm.NOT_STOCKS.search(x) for x in out_),
      [x for x in out_ if not sm.NOT_STOCKS.search(x)])
check("stock funds are in", not any(sm.NOT_STOCKS.search(x) for x in in_), [x for x in in_ if sm.NOT_STOCKS.search(x)])
check("a rule that reads statements is not run where there are none", sm.price_only(G)
      and not sm.price_only({"entry": {"op": "gt", "args": [{"col": "earnings_yield"}, {"const": 0}]}}))

# --- the basket -------------------------------------------------------------------------------------------------------
names = [f"N{k}" for k in range(20)]
rng = np.random.default_rng(2)
pools, cap = [], {}
for q in range(40):
    d = f"2015-{q:03d}"
    ret = rng.normal(0, 0.01, 20)
    cap |= {(nm, d): 1e9 * (k + 1) for k, nm in enumerate(names)}
    for k in (q % 10, 10 + q % 10):                                  # one small, one large, each 5% ahead
        pools.append((names[k], d, ret[k] + 0.05, names, ret))
m = sm.measure_pools(pools, cap)
v = sm.judge({"us": m})
check("basket: every holding is compared with what it could have bought that day", m["all"][1] == 80 and v["verdict"] == "HOLDS"
      and abs(m["all"][0] - sum(p_[2] - p_[4].mean() for p_ in pools)) < 1e-9, v)
check("basket: large and small by market value, half each", m["large"][1] == m["small"][1] == 40, (m["large"], m["small"]))
cap.pop(("N0", "2015-000"))
check("basket: a company of unknown size is in neither half", sm.measure_pools(pools, cap)["small"][1] == 39)

# --- the record -------------------------------------------------------------------------------------------------------
c = sqlite3.connect(":memory:")
c.row_factory = sqlite3.Row
S = [{"key": f"paper:{k}", "version": 1, "slot": "passed", "kind": "genome", "genome": G, "start": "2007-01-01", "end": "2022-12-31"}
     for k in "abcdefgh"]
sm.candidates = lambda conn, cfg: S
sm.measure = lambda conn, cfg, items: {s["key"]: {"us": us if s["key"] != "paper:b" else None} for s in items}
todo = sm.untested(c, {})
check("a night measures at most six", [s["key"] for s in todo] == [s["key"] for s in S[:6]])
sm.run(c, {}, todo)
check("nothing is measured twice, not even what could not be measured", [s["key"] for s in sm.untested(c, {})] == ["paper:g", "paper:h"])
got = {r["strategy_key"]: r["passes"] for r in c.execute("SELECT * FROM second_market WHERE test='verdict'")}
check("not measured is stored as unknown, not as a pass", got["paper:a"] == 1 and got["paper:b"] is None, got)
S[0] = {**S[0], "version": 2}
check("a new version is measured again", sm.untested(c, {})[0]["key"] == "paper:a")
import contenders
contenders.init(c)
c.execute("INSERT INTO contenders (as_of, strategy_key, version, rank) VALUES ('2026-12-28', 'paper:h', 1, 1)")
check("the best-placed contender is measured first, as many as asked for", [s["key"] for s in sm.untested(c, {}, 2)] == ["paper:h", "paper:a"])
txt = sm.render(sm.stored(c))
check("the page shows every strategy and its verdict", txt.count("| passed |") == 6 and txt.count("NOT MEASURED") == 1
      and "100% of halves" in txt, txt)
import backup
check("the table is in the backup", "second_market" in backup.TABLES)

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
