"""Stage AP2: the publishers' files are read as FRED republishes them; the comparison finds a difference; the regime engine
is unchanged until the owner switches; after it no FRED row is read, and Baa is missing rather than carried on. No network."""
import runtime  # noqa: F401  — must precede numpy/pandas
import json
import sqlite3
import sys

import numpy as np
import pandas as pd

import external_data as xd
import market_regime as mr
import publisher_rates as pr
import regimes
from universe import load_config

FAILS = []


def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


class Answer:
    status_code, headers = 200, {}

    def __init__(self, text):
        self.text = text

    def json(self):
        return json.loads(self.text)


class Session:
    def __init__(self, a):
        self.a, self.headers, self.asked = a, {}, []

    def get(self, url, params=None, headers=None, **_):
        self.asked.append((url, params))
        return Answer(next(v for k, v in self.a.items() if k in url))

    def post(self, url, data=None, **_):
        return self.get(url, data)


CFG = load_config()
FILES = {"home.treasury.gov": 'Date,"1 Mo","3 Mo","10 Yr"\n12/23/2026,3.7,3.60,4.15\n12/22/2026,3.7,,4.10\n',
         "cboe.com": "DATE,OPEN,HIGH,LOW,CLOSE\n12/22/2026,15,16,14,15.250000\n12/24/2026,15,16,14,99\n",
         "chicagofed.org": "\ufeffFriday_of_Week,NFCI,ANFCI\n12/18/2026,-0.52,-0.4\n",
         "doleta.gov": "<r539cyNational><week><weekEnded>12/19/2026</weekEnded><InitialClaims_NSA>264,267</InitialClaims_NSA>"
                       "<InitialClaims_SF>110</InitialClaims_SF><InitialClaims_SA>193,000</InitialClaims_SA></week></r539cyNational>"}
web = Session(FILES)
c = sqlite3.connect(":memory:")
res = xd.load(c, ["treasury_yields", "cboe", "nfci", "claims"], CFG["external_data"], web=xd.Web(0, web, lambda _: None), today="2026-12-24")
check("all four files are read", all(r[0] == "ok" for r in res.values()), res)
v = {s: dict(zip(pr.newest(c, s)["date"], pr.newest(c, s)["value"])) for s in pr.FROM}
check("Treasury: 3-month and the spread; a blank stays missing", v["DGS3MO"] == {"2026-12-23": 3.6} and v["T10Y3M"] == {"2026-12-23": 0.55}, v)
check("Cboe: the close; today's unfinished day is left out", v["VIXCLS"] == {"2026-12-22": 15.25}, v)
check("claims: the seasonally adjusted number, not the raw one", v["ICSA"] == {"2026-12-19": 193000.0}, v)
check("Chicago Fed: NFCI by its Friday", v["NFCI"] == {"2026-12-18": -0.52}, v)
bad = xd.load(c, ["claims"], CFG["external_data"], web=xd.Web(0, Session({"doleta": "<html><br>form"}), lambda _: None))["claims"]
check("a web page in place of the claims file is a failure", bad[0] == "failed", bad)

# --- both ways over the same made-up market -------------------------------------------------------------------------------
c = sqlite3.connect(":memory:")
regimes.init(c)
xd.init(c)
rng = np.random.default_rng(7)
days = pd.bdate_range("2019-01-01", "2026-12-23")
spy = 300 * np.exp(np.cumsum(rng.normal(0.0003, 0.01, len(days))))
c.execute("CREATE TABLE prices (ticker TEXT, date TEXT, close REAL)")
c.execute("CREATE TABLE features (ticker TEXT, date TEXT, price_above_sma200 INTEGER, dollar_volume_20 REAL)")
c.execute("CREATE TABLE symbols (ticker TEXT, security_type TEXT)")
hyg, ief = 80 * np.exp(np.cumsum(rng.normal(0, 0.004, len(days)))), 90 * np.exp(np.cumsum(rng.normal(0, 0.003, len(days))))
for t, x in (("SPY", spy), ("HYG", hyg), ("IEF", ief)):
    c.executemany("INSERT INTO prices VALUES (?,?,?)", [(t, str(d.date()), float(p)) for d, p in zip(days, x)])
fri, sat = pd.date_range("2019-01-04", "2026-12-18", freq="W-FRI"), pd.date_range("2019-01-05", "2026-12-19", freq="W-SAT")
made = {"DGS3MO": (days, 2 + rng.normal(0, .3, len(days))), "T10Y3M": (days, rng.normal(0.3, .8, len(days))),
        "VIXCLS": (days, 18 + rng.normal(0, 4, len(days))), "ICSA": (sat, 220000 + 1000 * rng.integers(-20, 20, len(sat))),
        "NFCI": (fri, rng.normal(-.3, .3, len(fri))), "BAA10Y": (days, 2 + np.cumsum(rng.normal(0, .02, len(days))))}
for s, (d, x) in made.items():
    x = np.round(x, 2 if s != "NFCI" else 5)
    c.executemany("INSERT INTO rates VALUES (?,?,?,'fred')", [(s, str(a.date()), float(b)) for a, b in zip(d, x)])
    if s in pr.FROM:
        c.executemany("INSERT INTO ext_series VALUES (?,?,?,?,?,'assumed')",
                      [(pr.FROM[s], s, str(a.date()), str(a.date()), float(b)) for a, b in zip(d, x)])
c.commit()
rows = {r["series"]: r for r in pr.compare_series(c)}
check("equal copies are called the same; Baa has no publisher", all(rows[s]["verdict"] == "same" for s in pr.FROM) and
      rows["BAA10Y"]["verdict"] == "no free publisher", rows)
s = pr.compare_signals(c, "2021-01-01")
check("the four covered signals agree on every session", all(s["signals"][k]["agree"] == 1.0 and s["signals"][k]["lost"] == 0
                                                            for k in ("vix", "curve", "claims", "fci")), s)
check("credit is missing after the switch, and the label changes on some days", s["signals"]["credit"]["agree"] is None and
      s["signals"]["credit"]["lost"] == s["sessions"] and 0.5 < s["label_agree"] < 1, s)
check("the HYG/IEF stand-in is measured, not used", s["credit_stand_in"]["sessions"] > 1000, s["credit_stand_in"])
old = mr.compute(c, "2025-01-01")
check("nothing changes until the switch: the default reads FRED's copy", old["s_credit"].notna().all() and
      old["vix"].iloc[-1] == mr._series(c, "VIXCLS", pd.DatetimeIndex([days[-1]])).iloc[0])
c.execute("INSERT INTO ext_series VALUES ('cboe','VIXCLS','2026-12-01','2026-12-20',88,'seen')")
check("a difference is found", {r["series"]: r for r in pr.compare_series(c)}["VIXCLS"]["different"] == 1)
check("the publisher's revision is the value used", float(pr.newest(c, "VIXCLS").set_index("date").loc["2026-12-01", "value"]) == 88)

on = {**CFG, "regimes": {**CFG["regimes"], "series_from": "publishers"}}
check("the setting is fred today", CFG["regimes"]["series_from"] == "fred")
check("FRED's rows cannot be removed while they are read", pr.remove_fred(c, CFG, yes=True).startswith("refused") and sum(pr.fred_rows(c).values()) > 0)
check("after the switch it first only says what it would delete", "would delete" in pr.remove_fred(c, on) and sum(pr.fred_rows(c).values()) > 0)
keep = pr.load
pr.load = lambda *a, **k: {"treasury_yields": "ok"}
regimes.fetch_fred = lambda *_: (_ for _ in ()).throw(AssertionError("FRED was asked"))
r = regimes.load_rates(c, on)
check("the 3-month rate then comes from the Treasury, FRED never asked", r["source"] == "treasury" and r["rows"] == len(days), r)
pr.load = lambda *a, **k: {"treasury_yields": "failed: home.treasury.gov: HTTP 500"}
irx, regimes.fetch_irx = regimes.fetch_irx, lambda: pd.DataFrame({"date": ["2026-12-23"], "value": [3.5]})
check("when the Treasury fails, the ^IRX fallback as before", regimes.load_rates(c, on)["source"] == "yfinance_^IRX")
regimes.fetch_irx, pr.load = irx, keep
pr.remove_fred(c, on, yes=True)
after = mr.compute(c, "2025-01-01", publishers=True)
check("with every FRED row gone the engine still reads, without credit", pr.fred_rows(c) == {} and after["s_vix"].notna().all() and
      after["s_credit"].isna().all())

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
sys.exit(1 if FAILS else 0)
