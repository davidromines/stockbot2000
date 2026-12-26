"""Share volume columns: as traded, no knowledge of later splits, share counts from the day a filing could be read."""
import runtime  # noqa: F401
import sqlite3

import numpy as np
import pandas as pd

import genome
import storage
import volume_cols as vc

FAILS = []


def check(name, ok, detail=""):
    print(f"  {'ok  ' if ok else 'FAIL'}  {name}" + (f"  {detail}" if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


conn = sqlite3.connect(":memory:")
conn.executescript("""
CREATE TABLE prices (ticker TEXT, date TEXT, close REAL, volume INTEGER, PRIMARY KEY (ticker, date));
CREATE TABLE splits (ticker TEXT, date TEXT, ratio REAL, recorded_at TEXT);
CREATE TABLE fundamentals (ticker TEXT, adsh TEXT, filed TEXT, period TEXT, market_cap REAL);
CREATE TABLE filing_prices (ticker TEXT, filed TEXT, close REAL);
CREATE TABLE sec_filings (adsh TEXT, first_tradeable TEXT);
""")
days = pd.bdate_range("2018-01-01", periods=400).strftime("%Y-%m-%d").tolist()
# A splits 10 for 1 on day 300: the stored volume before it is ten times what was traded. B never splits. Both trade 1,000 a day
# as traded before the split, of 100,000 shares. A trades 10,000 a day afterwards, of 1,000,000.
conn.executemany("INSERT INTO prices VALUES (?,?,?,?)", [("A", d, 10.0, 10_000) for d in days] + [("B", d, 10.0, 1_000) for d in days])
conn.execute("INSERT INTO splits VALUES ('A', ?, 10.0, '')", (days[300],))
for t, close in (("A", 100.0), ("B", 10.0)):
    for k in (200, 290):
        f = days[k].replace("-", "")
        conn.execute("INSERT INTO fundamentals VALUES (?,?,?,?,?)", (t, f"{t}{k}", f, f, 100_000 * close))
        conn.execute("INSERT INTO filing_prices VALUES (?,?,?)", (t, f, close))
        conn.execute("INSERT INTO sec_filings VALUES (?,?)", (f"{t}{k}", days[k + 1]))
panel = pd.DataFrame([(t, d) for t in "BA" for d in days], columns=["ticker", "date"])
g = vc.attach(conn, panel, vc.COLS)
a, b = g[g["ticker"] == "A"].reset_index(drop=True), g[g["ticker"] == "B"].reset_index(drop=True)
check("volume is what was traded that day, before and after a split",
      a["shr_volume"][299] == 1000 and a["shr_volume"][300] == 10_000 and b["shr_volume"][299] == 1000, a["shr_volume"][298:302].tolist())
check("turnover is the same through a split", np.allclose(a["shr_turn21"][201:400], 0.01) and np.allclose(b["shr_turn21"][201:400], 0.01),
      a["shr_turn21"][296:304].tolist())
check("no share count before the filing could be read", np.isnan(a["shr_turn21"][200]) and a["shr_turn21"][201] > 0)
check("a window that is not full is unknown", np.isnan(b["shr_turn252"][250]) and np.isfinite(b["shr_turn252"][251]))

conn.execute("UPDATE prices SET volume=5000 WHERE ticker='B' AND date=?", (days[350],))
g = vc.attach(conn, panel, ["shr_high50", "shr_turnchg", "shr_turnvar"])
b = g[g["ticker"] == "B"].reset_index(drop=True)
check("the busiest day of 50 reads 1, an ordinary one 0", b["shr_high50"][350] == 1 and b["shr_high50"][349] == 0, b["shr_high50"][349:352].tolist())
check("change and unevenness come from volume alone", b["shr_turnchg"][350] > 0 and b["shr_turnvar"][350] > 0 and b["shr_turnvar"][349] == 0)

dead = pd.DataFrame({"ticker": "~x", "date": days[:300], "market_cap": [np.nan] * 100 + [1e6] * 200})
d = vc.attach_bars(dead, dead.assign(close=10.0, volume=500), ["shr_turn21", "shr_volume"])
check("a dead company: dollars traded over its market value", np.isnan(d["shr_turn21"][99]) and np.isclose(d["shr_turn21"][100], 0.005) and d["shr_volume"][5] == 500)
try:
    vc.attach(conn, panel, ["shr_nothing"])
    check("an unknown column stops the run", False)
except KeyError:
    check("an unknown column stops the run", True)
rule = {"entry": {"op": "lt", "args": [{"op": "rank", "args": [{"col": "shr_turn126"}]}, {"const": 0.1}]}}
check("the loader attaches them for a rule that reads them", storage.needs_panel(rule) and storage.own_columns(["shr_turn126", "close"]) == ["shr_turn126"])
check("and the rule stops when they are missing", "shr_" in genome.OWN_COLUMNS)
print("\n  ALL PASS" if not FAILS else f"\n  {len(FAILS)} FAILED")
raise SystemExit(1 if FAILS else 0)
