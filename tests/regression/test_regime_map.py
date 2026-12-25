"""Stage AF3, regime_map_v1's rule. Pinned: each trade takes the regime of the session BEFORE its entry; a preference
needs the same-sign difference with |t| >= 2 in both halves; a difference in one half only is no preference."""
import runtime  # noqa: F401
import sqlite3

import numpy as np
import pandas as pd

import regime_map as rm

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok: FAILS.append(name)

c = sqlite3.connect(":memory:")
c.execute("CREATE TABLE market_regime (date TEXT, state TEXT, label TEXT)")
days = pd.bdate_range("2006-01-02", "2026-06-30")
rng = np.random.default_rng(5)
st = np.where((days.month % 4) == 0, "Bear", "Bull")         # every fourth month a Bear phase
c.executemany("INSERT INTO market_regime VALUES (?,?,?)",
              [(d.strftime("%Y-%m-%d"), s_, "risk_off" if s_ == "Bear" else "risk_on") for d, s_ in zip(days, st)])
c.commit()
check("a trade takes the regime of the session before its entry (05-01 entry: decided on Friday 04-28, a Bear month)",
      rm.tag(c, pd.DataFrame({"key": ["x"], "entry_date": [pd.Timestamp("2006-05-01")], "ret": [0.0]}))
      .iloc[0]["state"] == "Bear")
mixed = pd.concat([pd.DataFrame({"entry_date": pd.Series(dtype="datetime64[ns]")}),         # a first chunk with no trades
                   pd.DataFrame({"entry_date": pd.Series([pd.Timestamp("2006-05-01")]).astype("datetime64[us]")})])
mixed["entry_date"] = mixed["entry_date"].astype("datetime64[ns]")
check("entry dates in another unit are tagged the same", rm.tag(c, mixed.assign(key="x", ret=0.0)).iloc[0]["state"] == "Bear")
rows = []
for d, s_ in zip(days[::2], st[::2]):
    rows.append(("bad_in_bear", d, (-0.02 if s_ == "Bear" else 0.01) + rng.normal(0, 0.01)))
    rows.append(("noise", d, rng.normal(0, 0.02)))
    late = d.year >= 2017
    rows.append(("one_half", d, ((-0.03 if s_ == "Bear" else 0.0) if late else 0.0) + rng.normal(0, 0.01)))
t = pd.DataFrame(rows, columns=["key", "entry_date", "ret"])
v = rm.verdicts(rm.tag(c, t))
check("worse in Bear in both halves: avoid Bear (and favor Bull)", "state=Bear" in v["bad_in_bear"]["avoid"]
      and "state=Bull" in v["bad_in_bear"]["favor"], v["bad_in_bear"]["avoid"])
check("noise: no preference", not v["noise"]["favor"] and not v["noise"]["avoid"], (v["noise"]["favor"], v["noise"]["avoid"]))
check("a difference in one half only: no preference", not v["one_half"]["avoid"], v["one_half"]["avoid"])

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
