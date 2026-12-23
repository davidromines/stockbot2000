"""Stage AF2, the market regime reading. Pinned: the four phases from the 12-month and 1-month returns; each signal +1 /
-1 only when its data exists; FRED values used only after their publication lag (no look-ahead); the score is the
plain mean of the signals present; the New York Fed recession mapping."""
import runtime  # noqa: F401
import sqlite3

import numpy as np
import pandas as pd

import market_regime as mr

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok: FAILS.append(name)

check("phases", (mr.state_of(0.1, 0.02), mr.state_of(0.1, -0.02), mr.state_of(-0.1, -0.02), mr.state_of(-0.1, 0.02))
      == ("Bull", "Correction", "Bear", "Rebound"))
check("New York Fed model: ~50% at a -0.82 point spread, lower as the curve steepens, ~85% deeply inverted",
      abs(mr.recession_probability(-0.82) - 0.5) < 0.01 and mr.recession_probability(0.76) < 0.2
      and mr.recession_probability(-2.4) > 0.8)

c = sqlite3.connect(":memory:")
c.execute("CREATE TABLE prices (ticker TEXT, date TEXT, close REAL)")
c.execute("CREATE TABLE features (ticker TEXT, date TEXT, price_above_sma200 REAL, dollar_volume_20 REAL)")
c.execute("CREATE TABLE symbols (ticker TEXT, security_type TEXT)")
c.execute("INSERT INTO symbols VALUES ('A', 'common_stock'), ('B', 'common_stock')")
days = pd.bdate_range("2018-01-01", "2021-12-31")
px = np.concatenate([np.linspace(100, 160, 600), np.linspace(160, 120, len(days) - 600)])     # up, then down
c.executemany("INSERT INTO prices VALUES ('SPY', ?, ?)", [(d.strftime("%Y-%m-%d"), float(p)) for d, p in zip(days, px)])
for d in days[-30:]:
    c.execute("INSERT INTO features VALUES ('A', ?, 1, 5e6), ('B', ?, 0, 5e6)", (d.strftime("%Y-%m-%d"),) * 2)
c.execute("CREATE TABLE rates (series TEXT, date TEXT, value REAL, source TEXT)")
for d in pd.bdate_range("2016-01-01", "2021-12-31"):
    v = 30.0 if d.strftime("%Y-%m-%d") == "2021-12-30" else 15.0   # a VIX spike on the second-to-last day
    c.execute("INSERT INTO rates VALUES ('VIXCLS', ?, ?, 'fred')", (d.strftime("%Y-%m-%d"), v))
c.commit()
d = mr.compute(c, "2020-01-01")
last = d.iloc[-1]
check("the up-then-down series ends in a down phase", last["state"] in ("Bear", "Correction"), last["state"])
check("trend signal follows SPY vs its 200-day average", last["s_trend"] == -1)
check("a signal with no data is absent, not counted (no credit series loaded)", np.isnan(last["s_credit"]))
check("breadth: half the liquid names above their 200-day average -> not above half -> risk off",
      last["breadth"] == 0.5 and last["s_breadth"] == -1)
check("FRED used after its 1-day lag: the 12-30 VIX spike shows on 12-31, not on 12-30",
      d.iloc[-2]["vix"] == 15.0 and last["vix"] == 30.0, (d.iloc[-2]["vix"], last["vix"]))
present = [last[f"s_{s}"] for s in mr.SIGNALS if not np.isnan(last[f"s_{s}"])]
check("score = the mean of the signals present", abs(last["score"] - np.mean(present)) < 1e-12)
mr.init(c)
n = mr.build(c, "2021-06-01")
check("build stores one row per session", c.execute("SELECT COUNT(*) FROM market_regime").fetchone()[0] == n and n > 100)
check("summary line", "Market regime" in mr.summary(mr.latest(c)))

# --- AF4 shadow decisions -------------------------------------------------------------------------------------------------
import json
import slots
c.execute("CREATE TABLE experiment_registry (experiment_id TEXT, version INTEGER, status TEXT, results TEXT)")
st_ = mr.latest(c)["state"]
lab_ = mr.latest(c)["label"]
c.execute("INSERT INTO experiment_registry VALUES ('regime_map_v1', 1, 'COMPLETE', ?)",
          (json.dumps({"verdicts": {"paper:fav": {"favor": [f"state={st_}"], "avoid": []},
                                    "paper:avo": {"favor": [], "avoid": [f"label={lab_}"]},
                                    "paper:none": {"favor": [], "avoid": []}}}),))
slots.current = lambda conn, cfg: {1: {"strategy_key": "paper:fav"}, 2: {"strategy_key": "paper:avo"},
                                   3: {"strategy_key": "paper:none"}, 4: {"strategy_key": "pair:x"}, 5: None}
rows = {r[1]: r for r in mr.shadow(c, {})}
check("favored regime: 1.25x; avoided: 0.75x; no preference: 1.0x; not in the map: 1.0x",
      (rows[1][6], rows[2][6], rows[3][6], rows[4][6]) == (1.25, 0.75, 1.0, 1.0)
      and rows[4][5] == "not mapped", {k: (v[5], v[6]) for k, v in rows.items()})
check("the book's volatility size is clipped to 0.5-1.5", all(0.5 <= r[7] <= 1.5 for r in rows.values()))
check("an empty slot is skipped; the log is stored", 5 not in rows
      and c.execute("SELECT COUNT(*) FROM regime_shadow").fetchone()[0] == 4)

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
