"""Market values in the past (found 2026-12-26). `prices` are adjusted for every later split and dividend, so NVDA's market
value in 2017 read $2B: later winners looked cheap, which is look-ahead. Pinned: a filing is valued at the price as traded
that day, kept in filing_prices; an old filing without one is unknown; a share count in thousands is not believed; a split
between two filings is neither a buyback nor an issue."""
import runtime  # noqa: F401
import sqlite3
import tempfile
from pathlib import Path

import pandas as pd

import value_metrics as vm

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok: FAILS.append(name)

c = sqlite3.connect(":memory:")
c.row_factory = sqlite3.Row
vm.init(c)
c.execute("CREATE TABLE prices (ticker TEXT, date TEXT, close REAL, volume REAL)")
c.execute("CREATE TABLE sec_filings (adsh TEXT, cik INTEGER, form TEXT, period TEXT, filed TEXT, ticker TEXT)")
c.execute("CREATE TABLE sec_facts (adsh TEXT, tag TEXT, ddate TEXT, qtrs INTEGER, value REAL)")
SH, NI, AS = vm.CHAINS["shares"][0], vm.CHAINS["net_income"][0], vm.CHAINS["assets"][0]
EQ, LI = vm.CHAINS["equity"][0], vm.CHAINS["liab"][0]

# WIN traded at $100 in 2017 and split 10-for-1 in 2021: stored near $10. REV is the reverse case, 1-for-20 in May 2017.
days = pd.bdate_range("2017-01-02", "2017-08-31").strftime("%Y-%m-%d")
part = pd.concat([
    pd.DataFrame({"ticker": "WIN", "date": days, "close": 100.0, "volume": 1e6, "split": 0.0}),
    pd.DataFrame({"ticker": "WIN", "date": ["2021-06-01"], "close": 200.0, "volume": 1e6, "split": 10.0}),
    pd.DataFrame({"ticker": "REV", "date": days, "close": [1.0 if d < "2017-05-15" else 20.0 for d in days], "volume": 1e6,
                  "split": [0.05 if d == "2017-05-15" else 0.0 for d in days]})])
folder = Path(tempfile.mkdtemp())
part.to_parquet(folder / "part_001.parquet")
c.executemany("INSERT INTO prices VALUES ('WIN', ?, 9.0, 1e7)", [(d,) for d in days])          # adjusted, dividends too
c.executemany("INSERT INTO prices VALUES ('OLD', ?, 5.0, 1e5)", [(d,) for d in days])          # never held as traded
new = pd.bdate_range("2026-10-01", "2026-11-13").strftime("%Y-%m-%d")
c.executemany("INSERT INTO prices VALUES ('NEW', ?, 4.0, 1e6)", [(d,) for d in new])
filings = [("W1", 1, "20170301", "WIN", 1e8), ("W2", 1, "20170601", "WIN", 1e8), ("R1", 2, "20170301", "REV", 2e8),
           ("R2", 2, "20170601", "REV", 1e7), ("O1", 3, "20170601", "OLD", 1e8), ("N1", 4, "20261112", "NEW", 1e8)]
for adsh, cik, filed, t, sh in filings:
    c.execute("INSERT INTO sec_filings VALUES (?,?,'10-Q',?,?,?)", (adsh, cik, filed, filed, t))
    for tag, q, v in ((SH, 0, sh), (NI, 1, 1e8), (AS, 0, 5e9), (EQ, 0, 1e9), (LI, 0, 4e9)):
        c.execute("INSERT INTO sec_facts VALUES (?,?,?,?,?)", (adsh, tag, filed, q, v))

priced, added = vm.load_traded(c, folder)
check("past filings are priced from the prices as traded", priced == 4, priced)
check("past splits are recorded", c.execute("SELECT COUNT(*) FROM splits").fetchone()[0] == 2 and added == 2, added)
check("a second load changes nothing", vm.load_traded(c, folder) == (4, 0))
vm.build(c)
f = {r["adsh"]: dict(r) for r in c.execute("SELECT * FROM fundamentals")}
check("the market value is price as traded x shares filed ($100 x 100M), not the adjusted $9", f["W1"]["market_cap"] == 1e10,
      f["W1"]["market_cap"])
check("book to market follows it", abs(f["W1"]["book_to_market"] - 0.1) < 1e-9, f["W1"]["book_to_market"])
check("an old filing without a price as traded has no market value", f["O1"]["market_cap"] is None
      and f["O1"]["earnings_yield"] is None, f["O1"]["market_cap"])
check("a 1-for-20 reverse split between filings is not a buyback", abs(f["R2"]["net_share_issuance"]) < 1e-9,
      f["R2"]["net_share_issuance"])
mk = vm._market_context(c, "WIN", "20170301")
seen = []
real, vm.compute = vm.compute, lambda *a, **k: (seen.append(a[3]), real(*a, **k))[1]
vm.build(c, limit=99)
vm.compute = real
check("the price level in the distress score is the traded one", mk["price"] == 9.0
      and [x["price"] for x in seen if x][-2:] == [100.0, 100.0], seen)

check("a new filing is priced from the stored prices", f["N1"]["market_cap"] == 4e8, f["N1"]["market_cap"])
c.execute("UPDATE prices SET close = close / 2, volume = volume * 2 WHERE ticker='NEW'")       # a later 2-for-1 split
vm.build(c, since="20261101")
check("...and that price is kept when a later split rewrites the past",
      c.execute("SELECT market_cap FROM fundamentals WHERE adsh='N1'").fetchone()[0] == 4e8)

# share counts
check("a count in thousands is not believed: a quarter of the company would trade every day", not vm._believable(1.5e7, 7.6e7))
check("a count a million times too high is not either", not vm._believable(1.2e13, 9e7) and not vm._believable(5.8e12, 2.4e7))
check("an ordinary company is", vm._believable(8e10, 5e8) and vm._believable(2e7, None) and vm._believable(3e9, 2e5))
c.execute("INSERT INTO filing_prices VALUES ('GRM', '20190501', 80.0, 7.6e7, 'as_traded')")
check("the next count the filing gives is used when the first is not believable",
      vm._market_cap(c, "GRM", "20190501", [189847.0, 189847000.0]) == 80.0 * 189847000.0)
check("none believable: unknown, never the wrong figure", vm._market_cap(c, "GRM", "20190501", [189847.0]) is None)

ch = vm.share_change
check("a real buyback and a real issue pass through", abs(ch(95, 100) - 0.95) < 1e-12 and abs(ch(120, 100) - 1.2) < 1e-12)
check("a 2-for-1 split is taken out", abs(ch(202, 100, 2.0) - 1.01) < 1e-12)
check("a company that restated the older count itself is left alone", abs(ch(101, 100, 2.0) - 1.01) < 1e-12)
check("thousands against ones is unknown", ch(1000, 1) is None and ch(1, 1000) is None and ch(None, 5) is None)
m = vm.compute({SH: {0: 5.0}, AS: {0: 10.0}, NI: {1: 1.0}}, {SH: {0: 100.0}, AS: {0: 10.0}, NI: {1: 1.0}}, split=0.05)
check("compute() takes the split out of share issuance", abs(m["net_share_issuance"]) < 1e-12, m.get("net_share_issuance"))

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
