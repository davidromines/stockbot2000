"""
REGRESSION: point-in-time provenance, and the ticker map that hid 212 large caps.

Three properties, all of which failed silently before being measured.

1. **A filed DATE is not an acceptance TIME.** The SEC stamps `filed` on a
   17:30 cutoff, not the 16:00 close, so 139,593 filings accepted in the 16:00
   hour carry the same filed date despite being untradeable that day. The first
   tradeable session must come from the acceptance timestamp and the real
   session calendar.

2. **Comparisons must replicate the step the real code performs.** Comparing
   `first_tradeable` against raw `filed + LAG_DAYS` reported 3,996 of 20,000
   filings as look-ahead. The pipeline snaps to the next SESSION via
   merge_asof, and against that the true figure is 2 — both SEC data oddities.
   Two false alarms in one day came from comparisons that skipped a step.

3. **212 issuers were mapped to preferred or warrant series.** JPMorgan as
   JPM-PM, Wells Fargo as WFC-PZ, AT&T as T-PC. JPM had 11,723 price bars and
   ZERO fundamental rows, so the conviction screens did not rank it poorly —
   they could not see it. A remap must never invent a security: BRK-A and BRK-B
   are both real common stock.

Run:  PYTHONPATH=. venv/bin/python tests/regression/test_pit_provenance.py
"""
import runtime  # noqa: F401
import sqlite3
import tempfile

import fix_ticker_map as ftm
import industry
import pit_facts

fails = []


def check(name, cond, detail=""):
    print(f"  {'PASS' if cond else 'FAIL'}  {name}" + (f"  — {detail}" if detail and not cond else ""))
    if not cond:
        fails.append(name)


conn = sqlite3.connect(tempfile.mktemp(suffix=".db"))
conn.row_factory = sqlite3.Row
conn.executescript("""
CREATE TABLE prices (ticker TEXT, date TEXT);
CREATE TABLE symbols (ticker TEXT, security_type TEXT);
CREATE TABLE sec_filings (adsh TEXT, cik INT, name TEXT, sic TEXT, form TEXT,
    period TEXT, filed TEXT, accepted TEXT, prevrpt INT, ticker TEXT,
    first_tradeable TEXT);
""")
# Sessions: Thu 2026-01-08, Fri 09, Mon 12 (weekend gap), Tue 13.
for d in ("2026-01-08", "2026-01-09", "2026-01-12", "2026-01-13"):
    conn.execute("INSERT INTO prices VALUES ('SPY', ?)", (d,))
conn.commit()

# --- the acceptance-time rule ----------------------------------------------
cases = [
    ("2026-01-09 06:15:00.0", "2026-01-09", "before the open trades that session"),
    ("2026-01-09 09:29:00.0", "2026-01-09", "one minute before the bell still counts"),
    ("2026-01-09 09:31:00.0", "2026-01-12", "after the open waits for the next session"),
    ("2026-01-09 16:30:00.0", "2026-01-12", "after the close waits, and skips the weekend"),
    ("2026-01-09 21:00:00.0", "2026-01-12", "late evening waits"),
]
for accepted, expect, why in cases:
    got = pit_facts.first_tradeable_session(conn, accepted)
    check(f"{why}", got == expect, f"accepted {accepted[:16]} -> {got}, expected {expect}")

check("a weekend gap is crossed using real sessions, not weekday arithmetic",
      pit_facts.first_tradeable_session(conn, "2026-01-09 17:00:00.0") == "2026-01-12",
      "holidays must be handled by observation, never by assumption")
check("an unparsable stamp returns None rather than a guess",
      pit_facts.first_tradeable_session(conn, "") is None)
check("a malformed stamp returns None",
      pit_facts.first_tradeable_session(conn, "not-a-date-at-all") is None)

# --- annotate, then the knowable query --------------------------------------
rows = [("a1", 1, "AAA CORP", "6021", "10-K", "20251231", "2026-01-09 16:30:00.0", 0, "AAA"),
        ("a2", 1, "AAA CORP", "6021", "10-K/A", "20251231", "2026-01-12 08:00:00.0", 0, "AAA"),
        ("b1", 2, "BBB INC", "7372", "10-Q", "20250930", "2026-01-08 07:00:00.0", 1, "BBB")]
for r in rows:
    conn.execute("INSERT INTO sec_filings (adsh,cik,name,sic,form,period,accepted,"
                 "prevrpt,ticker) VALUES (?,?,?,?,?,?,?,?,?)", r)
conn.commit()
pit_facts.annotate(conn)

k = pit_facts.knowable(conn, "2026-01-09")
check("only filings tradeable by the date are returned",
      {x["adsh"] for x in k} == {"b1"},
      f"{sorted(x['adsh'] for x in k)} — a1 was accepted after the close")
k2 = pit_facts.knowable(conn, "2026-01-12")
check("later dates see more", {x["adsh"] for x in k2} == {"a1", "a2", "b1"})

check("a SUPERSEDED filing is included by default",
      any(x["adsh"] == "b1" for x in pit_facts.knowable(conn, "2026-01-12")),
      "it is what the market had at the time; excluding it substitutes what we "
      "now believe for what was known")
check("superseded filings can be excluded deliberately",
      all(x["adsh"] != "b1" for x in
          pit_facts.knowable(conn, "2026-01-12", include_superseded=False)))

# --- industry classification is point-in-time -------------------------------
c1 = industry.classify_as_of(conn, "AAA", "2026-01-12")
check("SIC 6021 classifies as finance", c1["division"] == "finance", str(c1))
check("finance is flagged for special accounting", bool(c1["special_accounting"]))
check("SIC 7372 classifies as services",
      industry.classify_as_of(conn, "BBB", "2026-01-12")["division"] == "services")
check("an unclassified ticker reports unknown, never a default bucket",
      industry.classify_as_of(conn, "ZZZ", "2026-01-12")["division"] == "unknown",
      "a silent default would rank a company against peers it has nothing to do with")
check("a classification is not visible before its filing was tradeable",
      industry.classify_as_of(conn, "AAA", "2026-01-08")["sic"] is None)
check("an unclassified ticker has no peers rather than a fallback group",
      industry.peers(conn, "ZZZ", "2026-01-12") == [])

check("division_of refuses to guess on junk input",
      industry.division_of("banana")[0] == "unknown"
      and industry.division_of(None)[0] == "unknown")

# --- the ticker remap is narrow --------------------------------------------
conn.executescript("""
INSERT INTO symbols VALUES ('JPM','common_stock');
INSERT INTO symbols VALUES ('JPM-PM','preferred');
INSERT INTO symbols VALUES ('BRK-A','common_stock');
INSERT INTO symbols VALUES ('BRK-B','common_stock');
INSERT INTO symbols VALUES ('ORPH','common_stock');
INSERT INTO sec_filings (adsh,ticker,name) VALUES ('c1','JPM-PM','J P MORGAN');
INSERT INTO sec_filings (adsh,ticker,name) VALUES ('c2','BRK-A','BERKSHIRE');
INSERT INTO sec_filings (adsh,ticker,name) VALUES ('c3','ORPH-PX','ORPHAN PFD');
""")
conn.commit()
p = {x["from"]: x["to"] for x in ftm.plan(conn)}
check("a preferred series IS remapped to its common stock",
      p.get("JPM-PM") == "JPM", str(p))
check("BRK-A is NOT remapped — both classes are real common stock",
      "BRK-A" not in p,
      "mapping it to 'BRK' would invent a security that does not trade")
check("a dashed ticker whose base is common stock remaps",
      p.get("ORPH-PX") == "ORPH")

# --- the same defect without a dash (2026-12-26): Alphabet stood under GOOGN ----------
import fundamental_features
import sec_fundamentals
import storage
import sue_features
import value_metrics

db = storage.connect(tempfile.mktemp(suffix=".db"))
storage.init_db(db); sec_fundamentals.init(db); value_metrics.init(db); fundamental_features.init(db); sue_features.init(db)
db.execute("INSERT INTO prices (ticker, date, open, high, low, close, volume) VALUES ('SPY','2026-12-23',1,1,1,1,1)")
pit_facts.annotate(db)                                             # adds its own columns
if "ticker_raw" not in {r[1] for r in db.execute("PRAGMA table_info(sec_filings)")}:
    db.execute("ALTER TABLE sec_filings ADD COLUMN ticker_raw TEXT")
SEC = {1: ["GOOGL", "GOOG", "GOOGN"], 2: ["KMI"], 3: ["EP"], 4: ["NEW"], 5: ["CMCSA", "CCZ"], 6: ["FUND"], 7: ["AA", "AB"], 8: ["TOOK"]}
kinds = {"GOOGL": "common_stock", "GOOG": "common_stock", "GOOGN": "preferred", "KMI": "common_stock", "EP": "common_stock",
         "NEW": "common_stock", "OLD": "common_stock", "CMCSA": "common_stock", "CCZ": "common_stock", "FUND": "etf",
         "TOOK": "common_stock", "WAS": "common_stock", "AA": "common_stock", "AB": "common_stock", "AAPL": "common_stock"}
for t, kind in kinds.items():
    db.execute("INSERT INTO symbols (ticker, security_type, first_seen, last_seen) VALUES (?,?,'2026-01-01','2026-12-23')", (t, kind))
size = {"GOOGL": 30, "GOOG": 20, "KMI": 5, "EP": 1, "NEW": 4, "CMCSA": 50, "CCZ": 1, "AA": 10, "AB": 9, "AAPL": 99}
for t, v in size.items():
    for d in ("2026-12-22", "2026-12-23"):
        db.execute("INSERT INTO prices (ticker, date, open, high, low, close, volume) VALUES (?,?,1,1,1,1,?)", (t, d, v))
db.execute("INSERT INTO prices (ticker, date, open, high, low, close, volume) VALUES ('NEW','2026-06-01',1,1,1,1,4)")
db.execute("INSERT INTO prices (ticker, date, open, high, low, close, volume) VALUES ('TOOK','2012-05-01',1,1,1,1,4)")
db.execute("INSERT INTO prices (ticker, date, open, high, low, close, volume) VALUES ('WAS','2026-10-30',1,1,1,1,4)")
FILED = [("g1", 1, "20240201", "GOOGN"), ("g2", 1, "20250201", "GOOGN"), ("k1", 2, "20240201", "EP"), ("e1", 3, "20240201", "EP"),
         ("n1", 4, "20240201", "OLD"), ("n2", 4, "20260801", "OLD"), ("c1", 5, "20240201", "CCZ"), ("f1", 6, "20240201", "OLDF"),
         ("a1", 7, "20240201", "AB"), ("z1", 9, "20240201", "GONE"),
         ("m1", 8, "20250301", "WAS"), ("m2", 8, "20261101", "WAS"), ("m3", 10, "20250301", "TOOK")]
for adsh, cik, filed, t in FILED:
    db.execute("INSERT INTO sec_filings (adsh, cik, form, period, filed, ticker) VALUES (?,?,'10-K',?,?,?)", (adsh, cik, filed, filed, t))
db.commit()

pick = sec_fundamentals.choose_tickers(db, SEC)
check("the common stock is picked, and of two classes the one traded most", pick[1] == "GOOGL" and pick[5] == "CMCSA", str(pick))
check("a class already in use stays while the other does not trade twice as much", pick[7] == "AB", str(pick))
dry = ftm.apply(db, dry_run=True, listed=SEC)
check("a dry run changes nothing", dry["updated"] == 0 and db.execute("SELECT ticker FROM sec_filings WHERE adsh='g1'").fetchone()[0] == "GOOGN")
ftm.apply(db, dry_run=False, listed=SEC)
now = dict(db.execute("SELECT adsh, ticker FROM sec_filings").fetchall())
check("a company under one of its preferred shares moves to its common stock", now["g1"] == now["g2"] == "GOOGL", str(now))
check("a company under a ticker another company has now moves, the other company stays", now["k1"] == "KMI" and now["e1"] == "EP", str(now))
check("after a new ticker only the filings since its first price move", now["n1"] == "OLD" and now["n2"] == "NEW", str(now))
check("a ticker taken over in a merger counts from the merger", (now["m1"], now["m2"], now["m3"]) == ("WAS", "TOOK", "TOOK"), str(now))
check("a fund, a class in use and a company the SEC no longer lists stay", (now["f1"], now["a1"], now["z1"]) == ("OLDF", "AB", "GONE"), str(now))
check("the first ticker is kept for undoing", db.execute("SELECT ticker_raw FROM sec_filings WHERE adsh='g1'").fetchone()[0] == "GOOGN")
check("a second run finds nothing", ftm.apply(db, dry_run=False, listed=SEC)["updated"] == 0)
check("without the SEC's list only the dash rule runs", ftm.apply(db, dry_run=True)["candidates"] == 0)

db.execute("INSERT INTO fundamentals (ticker, adsh, filed) VALUES ('GOOGN','g1','2024-02-01')")
db.commit()
check("the columns made from a moved filing are worked out again", ftm.again(db) == 1)
check("and nothing is left under the old ticker", db.execute("SELECT COUNT(*) FROM fundamentals WHERE ticker='GOOGN'").fetchone()[0] == 0)
check("a second time there is nothing to do", ftm.again(db) == 0)

# A holding company with a new number: the old reports are found by their figures (Exxon Mobil, 2026).
hc = sqlite3.connect(":memory:")
storage.init_db(hc)
sec_fundamentals.init(hc)
hc.execute("CREATE TABLE edgar_events (adsh TEXT, cik INTEGER, ticker TEXT, form TEXT, item TEXT, filed TEXT, accepted TEXT)")
hc.executemany("INSERT INTO symbols (ticker, security_type, first_seen, last_seen) VALUES (?, 'common_stock', '2010-01-01', '2026-01-01')", [("BIG",), ("LONE",)])
hc.executemany("INSERT INTO prices (ticker, date, close) VALUES (?, '2010-01-04', 10)", [("BIG",), ("LONE",)])
FIGURES = {(f"Tag{i}", "20230630", 1): 1e6 + i for i in range(25)} | {("Assets", "20230630", 0): 5e8, ("NetIncomeLoss", "20230630", 1): 3e7}
OTHER = {k: v + 7e5 for k, v in FIGURES.items()} | {("Assets", "20230630", 0): 9e8}
THIRD = {k: v + 3e5 for k, v in FIGURES.items()} | {("Assets", "20230630", 0): 9e8}
for adsh, cik, filed, t, figures in (("o1", 10, "20230801", None, FIGURES), ("o2", 10, "20240801", None, {}), ("o0", 10, "20230201", None, {("Assets", "20221231", 0): 4e8}), ("s1", 20, "20240301", "BIG", {("Assets", "20231231", 0): 2e5}),
                                     ("r1", 20, "20240805", "BIG", FIGURES), ("x1", 30, "20230802", None, OTHER), ("l1", 40, "20240806", "LONE", THIRD)):
    hc.execute("INSERT INTO sec_filings (adsh, cik, form, period, filed, ticker) VALUES (?,?,'10-Q',?,?,?)", (adsh, cik, filed, filed, t))
    hc.executemany("INSERT INTO sec_facts (adsh, tag, ddate, qtrs, value) VALUES (?,?,?,?,?)", [(adsh, *k, v) for k, v in figures.items()])
hc.execute("INSERT INTO edgar_events (adsh, cik, ticker, filed) VALUES ('e1', 10, NULL, '2023-05-01')")
hc.commit()
rows = ftm.earlier_numbers(hc)
found = {r["to"]: r["cik"] for r in rows}
check("the old number is found by equal figures, past the shell's own report", found.get("BIG") == 10 and rows[0]["before"] == "20240805", str(rows))
ftm.join(hc, [r for r in rows if r["to"] == "BIG"])
now = dict(hc.execute("SELECT adsh, ticker FROM sec_filings").fetchall())
check("its reports come under the ticker and the shell's leave it", (now["o1"], now["o2"], now["s1"], now["r1"], now["x1"]) == ("BIG", "BIG", None, "BIG", None), str(now))
check("its events come with them", hc.execute("SELECT ticker FROM edgar_events").fetchone()[0] == "BIG")
check("a second look finds nothing new for it", "BIG" not in {r["to"] for r in ftm.earlier_numbers(hc)})
check("a figure given in millions equals the one in thousands", ftm._equal(30502e6, 30501894e3) and not ftm._equal(30502e6, 30493e6) and not ftm._equal(3e6, 2.7e6))
check("one equal figure among many that differ proves nothing", "LONE" not in found, str(rows))


res = ftm.apply(conn, dry_run=True)
check("a dry run changes nothing", res["updated"] == 0
      and conn.execute("SELECT ticker FROM sec_filings WHERE adsh='c1'"
                       ).fetchone()[0] == "JPM-PM")

ftm.apply(conn, dry_run=False)
check("applying the repair rewrites the ticker",
      conn.execute("SELECT ticker FROM sec_filings WHERE adsh='c1'").fetchone()[0] == "JPM")
check("the original is preserved for audit",
      conn.execute("SELECT ticker_raw FROM sec_filings WHERE adsh='c1'"
                   ).fetchone()[0] == "JPM-PM")
check("BRK-A is untouched by the repair",
      conn.execute("SELECT ticker FROM sec_filings WHERE adsh='c2'").fetchone()[0] == "BRK-A")

ftm.apply(conn, dry_run=False)
check("re-running does not overwrite the audit trail",
      conn.execute("SELECT ticker_raw FROM sec_filings WHERE adsh='c1'"
                   ).fetchone()[0] == "JPM-PM",
      "a second run must not record the repaired value as the original")

print()
print(f"  RESULT: {'PASS' if not fails else 'FAIL — ' + ', '.join(fails)}")
raise SystemExit(0 if not fails else 1)
