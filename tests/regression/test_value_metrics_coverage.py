"""Fundamental coverage (owner 2026-12-23: "why can't we score all of them? fix it"). Pinned: a 10-Q's year-to-date
cash flow is annualised (free-cash-flow yield and the F-score's cash tests exist for Q2 / Q3 filings); a daily
incremental build still compares each company's first filing in the window with its filing before the window."""
import runtime  # noqa: F401
import sqlite3

import value_metrics as vm

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok: FAILS.append(name)

ocf_tag, capex_tag = vm.CHAINS["ocf"][0], vm.CHAINS["capex"][0]
ni_tag, assets_tag = vm.CHAINS["net_income"][0], vm.CHAINS["assets"][0]
q3 = {ocf_tag: {3: 900.0}, capex_tag: {3: 300.0}, ni_tag: {1: 200.0, 3: 600.0}, assets_tag: {0: 10000.0}}
check("a 9-month year-to-date flow is annualised x 4/3", abs(vm._annual(q3, "ocf") - 1200.0) < 1e-9)
check("a quarter is still x 4, and the year is the year", vm._annual(q3, "net_income") == 800.0
      and vm._annual({ni_tag: {4: 5.0, 1: 1.0}}, "net_income") == 5.0)
m = vm.compute(q3, None, market_cap=20000.0)
check("Q3 10-Q: free-cash-flow yield exists ((900 - 300) x 4/3 / 20,000)", m.get("fcf_to_price") is not None
      and abs(m["fcf_to_price"] - 0.04) < 1e-9, m.get("fcf_to_price"))
prev = {ni_tag: {1: 150.0}, assets_tag: {0: 9000.0}}
full = vm._piotroski(q3, prev, {})
noc = vm._piotroski({k: v for k, v in q3.items() if k != ocf_tag}, prev, {})
check("the F-score counts operating cash flow from a year-to-date figure (2 more points than without it)",
      full is not None and noc is not None and full - noc == 2, (full, noc))

# an incremental build sees the filing before its window
c = sqlite3.connect(":memory:")
c.row_factory = sqlite3.Row
c.execute("CREATE TABLE sec_filings (adsh TEXT, cik INTEGER, name TEXT, sic TEXT, form TEXT, period TEXT, fy TEXT, "
          "fp TEXT, filed TEXT, ticker TEXT, accepted TEXT, prevrpt INTEGER, detail TEXT, first_tradeable TEXT, "
          "ticker_raw TEXT)")
c.execute("CREATE TABLE sec_facts (adsh TEXT, tag TEXT, ddate TEXT, qtrs INTEGER, value REAL)")
c.execute("CREATE TABLE prices (ticker TEXT, date TEXT, close REAL, volume REAL)")
for adsh, filed, ni in (("A1", "20260430", 150.0), ("A2", "20260729", 200.0)):
    c.execute("INSERT INTO sec_filings (adsh, cik, form, period, filed, ticker) VALUES (?, 7, '10-Q', ?, ?, 'KO')",
              (adsh, filed, filed))
    for tag, q, v in ((ni_tag, 1, ni), (assets_tag, 0, 10000.0), (ocf_tag, 2 if adsh == "A2" else 1, 500.0)):
        c.execute("INSERT INTO sec_facts VALUES (?, ?, ?, ?, ?)", (adsh, tag, filed, q, v))
c.commit()
vm.build(c, since="20260601")
r = c.execute("SELECT piotroski_f, cash_roa FROM fundamentals WHERE adsh='A2'").fetchone()
check("a daily build (since 06-01) still compares with the April filing: the F-score exists", r and r[0] is not None,
      tuple(r) if r else None)
check("...and Q2's year-to-date operating cash flow is used", r and r[1] is not None)

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
