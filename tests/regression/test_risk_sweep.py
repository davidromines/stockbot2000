"""risk_sweep (Stage AD3.5 / AD3.6): report sessions, the skip masks' boundaries, coverage, the predicted-date mask, and
the two pre-registered verdict rules."""
import runtime  # noqa: F401
import numpy as np
import pandas as pd

import risk_sweep as rs

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + ("" if ok else f"  ({detail})"))
    if not ok: FAILS.append(name)


sessions = np.array(pd.bdate_range("2017-01-02", "2017-12-29").strftime("%Y-%m-%d"), dtype=str)
pos = {d: i for i, d in enumerate(sessions)}
ev = pd.DataFrame({"ticker": ["AAA", "AAA", "AAA", "BBB", "AAA"],
                   "day": ["2017-03-01", "2017-03-04", "2017-06-01", "2017-03-01", "2017-09-01"],
                   "after_close": [False, False, True, False, False]})
rep = rs.report_sessions(ev, sessions)
check("a report before the open belongs to its own session", pos["2017-03-01"] in rep["AAA"], rep["AAA"])
check("a weekend date maps to the next session (Saturday 03-04 -> Monday 03-06)", pos["2017-03-06"] in rep["AAA"])
check("after the close: the next session (06-01 -> 06-02)", pos["2017-06-02"] in rep["AAA"] and pos["2017-06-01"] not in rep["AAA"])
cov = rs.covered(ev)
check("covered = at least 3 reports in the year", ("AAA", "2017") in cov and ("BBB", "2017") not in cov, cov)

R = pos["2017-06-02"]
sig = np.array([R - 1, R - 5, R - 6, R, -1])
m = rs.skip_mask(["AAA"] * 5, sig, rep, 5)
check("skip N=5: fill on the report session is skipped (signal the day before)", m[0])
check("...a report on the 5th session from the fill is skipped", m[1])
check("...the 6th is not", not m[2])
check("...a signal ON the report session is not (the reaction is already in its price)", not m[3])
check("...an unmapped signal is never skipped", not m[4])
check("a ticker without report data is never skipped", not rs.skip_mask(["ZZZ"], np.array([R - 1]), rep, 5)[0])

# predicted: the last report on or before the signal + 91 calendar days
last = pos["2017-06-02"]
p_day = (pd.Timestamp("2017-06-02") + pd.Timedelta(days=91)).strftime("%Y-%m-%d")     # 2017-09-01, a Friday
P = int(np.searchsorted(sessions, p_day))
pm = rs.predicted_mask(["AAA", "AAA", "AAA"], np.array([P - 1, P - 6, last + 1]), rep, sessions, 5)
check("predicted date: skipped just before the predicted session, not 6 sessions before", pm[0] and not pm[1], pm)
check("predicted date uses only reports on or before the signal (none ahead = no prediction from the future)",
      not rs.predicted_mask(["AAA"], np.array([pos["2017-01-03"]]), rep, sessions, 5)[0])

# earn_summary / earn_verdict
rng = np.random.default_rng(0)
alt = np.where(np.arange(400) % 2 == 0, 1.0, -1.0)                      # deterministic +/- spread, balanced in every year
ret = 0.004 + 0.05 * alt
years = np.array(["2016"] * 100 + ["2017"] * 100 + ["2018"] * 100 + ["2019"] * 100)
cov_ = np.ones(400, bool)
removed = np.zeros(400, bool)
removed[::5] = True                                                      # 20 a year, alternating signs among them
ret_bad = ret.copy()
ret_bad[removed] = -0.005 + 0.15 * np.where(np.arange(removed.sum()) % 2 == 0, 1.0, -1.0)   # lower mean, 3x dispersion
s_good = rs.earn_summary(ret_bad, years, cov_, {"skip5": removed, "pred5": removed})
check("summary: the rule removes 80 and keeps 320", s_good["rules"]["skip5"]["removed"] == 80
      and s_good["rules"]["skip5"]["kept"] == 320)
check("summary: dropping high-dispersion, low-mean trades raises the Sharpe", s_good["rules"]["skip5"]["d_sharpe"] > 0)
v = rs.earn_verdict([s_good] * 3)
check("verdict PASS when all four conditions hold", v["call"].startswith("PASS") and v["a"] and v["b"] and v["c"] and v["d"], v)
ret_good = ret.copy()
ret_good[removed] = 0.03 + 0.02 * np.where(np.arange(removed.sum()) % 2 == 0, 1.0, -1.0)   # the best trades
s_bad = rs.earn_summary(ret_good, years, cov_, {"skip5": removed, "pred5": removed})
v2 = rs.earn_verdict([s_bad] * 3)
check("verdict FAIL when the rule throws away the better trades (b)", v2["call"] == "FAIL" and not v2["b"], v2)
v3 = rs.earn_verdict([rs.earn_summary(ret_bad, years, cov_, {"skip5": removed, "pred5": np.zeros(400, bool)})] * 3)
check("verdict FAIL when the predicted-date version does not agree (d)", v3["call"] == "FAIL" and not v3["d"], v3)
few = np.zeros(400, bool)
few[:10] = True
check("strategies with fewer than MIN_REMOVED removed trades do not vote",
      rs.earn_verdict([rs.earn_summary(ret, years, cov_, {"skip5": few, "pred5": few})])["call"] == "NO DATA")

# stop_summary / stop_verdict (paired by trade)
dates = np.repeat(pd.bdate_range("2016-01-04", periods=200).strftime("%Y-%m-%d"), 2)
yrs = np.array([d[:4] for d in dates])
base = rng.normal(0.002, 0.04, 400)
better = base + 0.004 + rng.normal(0, 0.002, 400)
s = rs.stop_summary(base, better, dates, yrs)
check("stop cell: a consistent +0.4%/trade gain is adoptable", rs.stop_verdict(s) and s["t"] > rs.T_NEED, s)
noise = base + rng.normal(0, 0.03, 400)
check("stop cell: noise is not adoptable", not rs.stop_verdict(rs.stop_summary(base, noise, dates, yrs)))

g = {"entry": {"op": "gt", "args": [{"col": "rsi_14"}, {"const": 50}]}, "risk": {"stop_atr_multiple": 3.0, "max_hold_days": 20}}
g2 = rs.with_stop(g, 1.5)
check("with_stop changes only the stop multiple and leaves the original untouched",
      g2["risk"] == {"stop_atr_multiple": 1.5, "max_hold_days": 20} and g["risk"]["stop_atr_multiple"] == 3.0)
check("about_earnings: a rule reading sue is about earnings; rsi is not",
      rs.about_earnings({"entry": {"col": "sue"}}) and not rs.about_earnings(g))

# --- slot_stops_v1 (owner 2026-12-11) ---
import forward_stats as fs
path = pd.DataFrame({"date": ["d1", "d2", "d3", "d4"], "open": [100, 99, 93, 96], "close": [98, 94, 95, 97]})
check("cap5: the first close 5% below entry exits at the next open", rs.replay(path, 100.0, 2.0, "cap5") == 93.0)
check("cap8: never breached -> the real exit stands", rs.replay(path, 100.0, 2.0, "cap8") is None)
check("atr2: entry - 2x ATR = 96; first close <= 96 is d2 -> next open", rs.replay(path, 100.0, 2.0, "atr2") == 93.0)
check("a breach on the real exit's own decision day keeps the real exit",
      rs.replay(pd.DataFrame({"date": ["a", "b"], "open": [100, 99], "close": [99, 90]}), 100.0, 2.0, "cap5") is None)
up = pd.DataFrame({"date": list("abcd"), "open": [100, 109, 111, 104], "close": [108, 112, 105, 106]})
check("trail2: 2x ATR below the highest close (112 - 4 = 108); 105 breaches -> next open",
      rs.replay(up, 100.0, 2.0, "trail2") == 104.0)
check("an ATR rule without an ATR keeps the real exit", rs.replay(path, 100.0, float("nan"), "atr2") is None)
gc_ = rs.with_cell(g, "cap5")
check("with_cell: a cap is a per-trade stop column; the ATR stop and the original stay as they were",
      gc_["risk"]["stop_pct_col"] == rs.cap_column(0.05) and gc_["risk"]["stop_atr_multiple"] == 3.0
      and "stop_pct_col" not in g["risk"] and rs.with_cell(g, "trail2")["risk"]["trailing_atr_multiple"] == 2.0)
rng2 = np.random.default_rng(3)
dd = rng2.normal(0.001, 0.02, 600)
dts2 = np.array([f"2017-{1 + i % 12:02d}-{1 + i % 27:02d}" for i in range(600)])
check("clustered_t from per-date sums equals forward_stats.cluster_stats",
      abs(rs.clustered_t(rs.date_sums(dd, dts2)) - fs.cluster_stats(dd, dts2)["t"]) < 1e-9)
ls = rs.loss_stats([0.05, -0.02, -0.10, 0.01], ["exit_rule", "stop_loss", "trailing_stop", "take_profit"])
check("loss_stats: mean, avg loss, share stopped", abs(ls["mean"] + 0.015) < 1e-12 and abs(ls["avg_loss"] + 0.06) < 1e-12
      and ls["stopped"] == 0.5)
H = {"k": {"risk": {"stop_atr_multiple": 3.0}}}
cell = lambda dm, agg: {"d_mean": dm, "agg": agg, "mean": 0.0}
good_agg = {f"2017-01-{i:02d}": [0.01, 1] for i in range(1, 29)}
rows_ = [{"strategy": "k", "window": "2016-2019", "cells": {"cap5": cell(0.01, good_agg)}},
         {"strategy": "k", "window": "2020-2022", "cells": {"cap5": cell(0.01, {f"2021-01-{i:02d}": [0.012, 1] for i in range(1, 29)})}},
         {"strategy": "k", "window": "forward", "cap5": {"d_mean": 0.0}}]
v = rs.slot_verdicts(rows_, H)["k"]
check("adoptable: better in both windows with a strong pooled t and not worse forward", v["cap5"]["adoptable"])
rows_[2]["cap5"]["d_mean"] = -0.001
check("not adoptable when the forward trades get worse", not rs.slot_verdicts(rows_, H)["k"]["cap5"]["adoptable"])
rows_[2]["cap5"]["d_mean"] = 0.0
rows_[1]["cells"]["cap5"]["d_mean"] = -0.001
check("not adoptable when one backtest window gets worse", not rs.slot_verdicts(rows_, H)["k"]["cap5"]["adoptable"])

# --- slot_stops_wide_v1 (owner 2026-12-12) ---
fr = pd.DataFrame({"open": [100, 100, 95, 90, 92, 99, 104], "close": [100, 96, 91, 93, 98, 103, 104]})
nosig = np.zeros(7, bool)
check("continue_trade: a wider stop (85) is not hit; the take-profit (+3% = 103) fires on bar 5 -> bar 6 open",
      rs.continue_trade(fr, nosig, 1, 100.0, 85.0, 3.0, 20) == (104.0, True))
check("continue_trade: the stop fires first when breached (close 91 <= 92) -> next open",
      rs.continue_trade(fr, nosig, 1, 100.0, 92.0, 3.0, 20) == (90.0, True))
sig = nosig.copy(); sig[3] = True
check("continue_trade: the strategy's exit signal on bar 3 -> bar 4 open", rs.continue_trade(fr, sig, 1, 100.0, 85.0, None, 20) == (92.0, True))
check("continue_trade: the time limit exits after max_hold bars", rs.continue_trade(fr, nosig, 1, 100.0, 85.0, None, 2) == (90.0, True))
check("continue_trade: an exit bar not stored yet is marked at the last close, unresolved",
      rs.continue_trade(fr, nosig, 1, 100.0, 85.0, None, 50) == (104.0, False))
check("with_cell over the wider cells sets the ATR multiple", rs.with_cell(g, "atr8", rs.WIDE_CELLS)["risk"]["stop_atr_multiple"] == 8.0)

class CM:
    def round_trip(self, e, dollar_volume=None, shares=0): return 0.0
n = 12
cx = np.array([100, 100, 90, 95, 100, 105, 110, 110, 110, 110, 110, 110], float)
o = {"ERX": np.r_[100.0, cx[:-1]], "ERY": np.full(n, 50.0)}                 # each open = the previous close
c = {"ERX": cx, "ERY": np.full(n, 50.0)}
atr2 = {"ERX": np.full(n, 2.0), "ERY": np.full(n, 1.0)}
want = np.ones(n, bool)
r_none = rs.pair_with_stop(list(range(n)), want, o, c, atr2, CM(), 3, None)
r_3x = rs.pair_with_stop(list(range(n)), want, o, c, atr2, CM(), 3, 3.0)
check("pair: no stop holds through the dip", r_none["stops"] == 0)
check("pair: a 3x stop (94) fires on the 90 close, sells at the next open (90), waits 3 sessions, buys back at 105",
      r_3x["stops"] == 1 and abs(r_3x["final"] - 90 * 110 / 105) < 1e-9 and abs(r_none["final"] - 110) < 1e-9, (r_3x, r_none))
prs = [{"period": p_, "stop": k, "cagr": cg} for p_, vals in (("2007-2019", {None: .12, 3.0: .10, 6.0: .11, 8.0: .115, 10.0: .09}),
                                                              ("2020-latest", {None: .13, 3.0: .08, 6.0: .12, 8.0: .10, 10.0: .14}))
       for k, cg in vals.items()]
pv = rs.pair_verdict(prs)
check("pair verdict: adoptable = above 3x in both periods; recommended = the best worse period", pv == {"adoptable": [6.0, 8.0], "recommended": 6.0}, pv)
vv = {"s": {"atr6": {"adoptable": True, "pooled": 0.001}, "atr8": {"adoptable": True, "pooled": 0.003},
            "atr10": {"adoptable": False, "pooled": 0.01}}, "t": {"atr6": {"adoptable": False, "pooled": 0.1}}}
check("wide_recommend: the adoptable cell with the largest pooled gain; none when nothing passes",
      rs.wide_recommend(vv) == {"s": "atr8"})

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
