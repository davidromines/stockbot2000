"""
Repair issuer tickers pointing at preferred series. Phase 9, item 24.

THE DEFECT
----------
`sec_filings.ticker` comes from a CIK->ticker map that, for 212 issuers,
selected a PREFERRED or WARRANT series rather than the common stock. The list
is a who's-who of large caps:

    J P MORGAN CHASE -> JPM-PM        WELLS FARGO -> WFC-PZ
    AT&T            -> T-PC           FORD MOTOR  -> F-PD
    METLIFE         -> MET-PF         SIMON PROPERTY -> SPG-PJ

The consequence is not cosmetic. The conviction screens need price AND
fundamentals under the same ticker. JPM has 11,723 price bars and **zero**
fundamental rows; JPM-PM has 69 fundamental rows and 1,295 price bars. So
JPMorgan, Wells Fargo, AT&T, Ford and MetLife are not ranked poorly by the
fundamental screens — they are **invisible to them**.

That makes this a second, independent cause of the "why does the daily book
never recommend an S&P 500 name" result from 2026-09-14. That investigation
found value ranks were size ranks in disguise and fixed it. This is a separate
mechanism sitting underneath: a slice of the largest companies in the market,
concentrated in financials, could not be screened at all.

THE RULE, AND WHY IT IS NARROW
--------------------------------
A dash does not always mean "preferred". BRK-A and BRK-B are both genuine
common stock, and mapping either to "BRK" would invent a security. So a remap
happens only when BOTH hold:

    the base ticker exists in `symbols` AND is common_stock
    the dashed ticker is NOT itself common_stock

260 of 305 dashed tickers satisfy that; the other 45 are left alone. Being
unable to fix 45 is a better outcome than inventing one wrong mapping, because
a wrong mapping attaches one company's financials to another company's prices
and nothing downstream would ever notice.

The original value is preserved in `ticker_raw` so the repair is auditable and
reversible.

THE SAME DEFECT WITHOUT A DASH (2026-12-26)
-------------------------------------------
Nasdaq names carry no dash: Alphabet stood under GOOGN, Super Micro under SMCIP,
Bristol-Myers under CELG-RI. 193 tradeable companies were still missing.
`by_company` goes by the SEC's list of each company's tickers instead of by the
spelling. A company that changed its ticker keeps its older filings under the
old one, where the older prices are, unless the old one is another company's now.
A company that took over another one's ticker in a merger gets it from then on.

A NEW NUMBER FOR THE SAME COMPANY (2026-12-26)
----------------------------------------------
A new holding company gets a new SEC number: Disney in 2019, Cigna in 2018, Exxon
Mobil in 2026. The reports before it stood under no ticker at all, so Exxon Mobil
had one report and 64 years of prices. `earlier_numbers` finds the old number by the
figures: the first report under the new one repeats those of the year before, to the
dollar. Names do not decide: the new Six Flags carries on Cedar Fair's accounts.
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import datetime as dt
import logging

import sec_fundamentals
import storage
from universe import load_config

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("tickermap")


def plan(conn) -> list:
    """Reads only. Every candidate remap, with the evidence for it."""
    out = []
    for r in conn.execute("SELECT DISTINCT ticker FROM sec_filings "
                          "WHERE ticker LIKE '%-%'"):
        dashed = r[0]
        base = dashed.split("-")[0]
        b = conn.execute("SELECT security_type FROM symbols WHERE ticker=?",
                         (base,)).fetchone()
        d = conn.execute("SELECT security_type FROM symbols WHERE ticker=?",
                         (dashed,)).fetchone()
        base_common = bool(b and b[0] == "common_stock")
        dashed_common = bool(d and d[0] == "common_stock")
        if base_common and not dashed_common:
            n = conn.execute("SELECT COUNT(*) FROM sec_filings WHERE ticker=?",
                             (dashed,)).fetchone()[0]
            out.append({"from": dashed, "to": base, "filings": n,
                        "dashed_type": (d[0] if d else "not listed")})
    return sorted(out, key=lambda x: -x["filings"])


def by_company(conn, listed: dict) -> list:
    """Reads only. The filings that stand under another ticker than the one sec_fundamentals.choose_tickers picks."""
    kind = dict(conn.execute("SELECT ticker, security_type FROM symbols"))
    owner = {t: cik for cik, names in listed.items() for t in names}
    want, out = sec_fundamentals.choose_tickers(conn, listed), []
    for cik, was, n in conn.execute("SELECT cik, ticker, COUNT(*) FROM sec_filings WHERE ticker IS NOT NULL GROUP BY 1, 2").fetchall():
        to = want.get(cik)
        if to is None or to == was or kind.get(to) != "common_stock":
            continue
        since = "0"
        if kind.get(was) == "common_stock" and owner.get(was) in (None, cik):         # the older prices may stand under the old one only
            first = conn.execute("SELECT MIN(date) FROM prices WHERE ticker=?", (to,)).fetchone()[0]
            if conn.execute("SELECT 1 FROM sec_filings WHERE ticker=? AND cik<>?", (to, cik)).fetchone():     # a merger: the ticker was another company's
                first = conn.execute("SELECT date(MAX(date), '+1 day') FROM prices WHERE ticker=?", (was,)).fetchone()[0] or first
            since = (first or "9999-12-31").replace("-", "")
            n = conn.execute("SELECT COUNT(*) FROM sec_filings WHERE cik=? AND ticker=? AND filed>=?", (cik, was, since)).fetchone()[0]
        if n:
            out.append({"from": was, "to": to, "filings": n, "dashed_type": kind.get(was, "not listed"), "cik": cik, "since": since})
    return sorted(out, key=lambda x: -x["filings"])


SAME, OF = 6, 0.7             # equal figures that prove it, and of the figures both reports hold
REAL = 20                     # figures of $100,000 or more in a company's first real report
KEYS = ("Assets", "NetIncomeLoss", "StockholdersEquity", "Liabilities", "Revenues", "ProfitLoss", "RetainedEarningsAccumulatedDeficit")


def _equal(a: float, b: float) -> bool:
    """The same figure, also when one report gives it in thousands and the other in millions."""
    if a == b:
        return True
    unit = max(next((u for u in (1e6, 1e5, 1e3) if x % u == 0), 1) for x in (a, b))
    return abs(a - b) <= unit <= 0.01 * abs(a)


def earlier_numbers(conn, days: int | None = None) -> list:
    """Reads only. [{cik, new, to, since, before, filings, same, both}]: reports without a ticker, filed under the number a listed company had before.
    `days`: only companies whose first report is that new (the nightly look); without it every company, which reads 190,000 reports."""
    new = "0" if days is None else (dt.date.today() - dt.timedelta(days=days)).strftime("%Y%m%d")
    old = "0" if days is None else (dt.date.today() - dt.timedelta(days=days + 500)).strftime("%Y%m%d")
    start = dict(conn.execute("SELECT ticker, MIN(date) FROM prices GROUP BY ticker"))
    common = {r[0] for r in conn.execute("SELECT ticker FROM symbols WHERE security_type='common_stock'")}
    facts = lambda adsh: {(t, d, q): v for t, d, q, v in conn.execute(                                       # noqa: E731
        "SELECT tag, ddate, qtrs, value FROM sec_facts WHERE adsh=?", (adsh,)) if v and abs(v) >= 1e5}
    loose = {}
    for cik, adsh, filed in conn.execute("SELECT cik, adsh, filed FROM sec_filings WHERE ticker IS NULL AND filed>=? ORDER BY cik, filed DESC", (old,)):
        loose.setdefault(cik, []).append((filed, adsh))
    marks = ",".join("?" * len(KEYS))
    index = {}
    for cik, fs in loose.items():
        for filed, adsh in fs:
            for t, d, q, v in conn.execute(f"SELECT tag, ddate, qtrs, value FROM sec_facts WHERE adsh=? AND tag IN ({marks})", (adsh, *KEYS)):
                if v and abs(v) >= 1e5:
                    index.setdefault((t, d, q, f"{v:.2e}"), set()).add(cik)
    todo = {}
    for t, cik, filed in conn.execute("SELECT ticker, cik, MIN(filed) FROM sec_filings WHERE ticker IS NOT NULL AND filed IS NOT NULL GROUP BY 1, 2 ORDER BY 3 DESC"):
        todo[t] = (cik, filed)                                                      # the oldest number of each ticker
    out, known = [], {(t, cik) for t, (cik, _) in todo.items()}
    while todo:
        found = {}
        for t, (cik, first) in todo.items():
            if t not in common or first < new or start.get(t, "9999").replace("-", "") >= first:
                continue
            mine, real = {}, []                                                     # a shell made for a merger reports next to nothing before it
            for adsh, filed in conn.execute("SELECT adsh, filed FROM sec_filings WHERE cik=? AND filed>=? ORDER BY filed LIMIT 12", (cik, first)).fetchall():
                f = facts(adsh)
                if len(f) >= REAL:
                    real.append(filed)
                    mine = {**f, **mine}
                if len(real) == 2:
                    break
            first = real[0] if real else first
            year_before = (dt.datetime.strptime(first, "%Y%m%d") - dt.timedelta(days=120)).strftime("%Y%m%d")   # the merger may be in the newest figures
            near = {}
            for (tag, d, q), v in mine.items():
                for c in index.get((tag, d, q, f"{v:.2e}"), ()) if tag in KEYS else ():
                    near[c] = near.get(c, 0) + 1
            best = None
            for c in sorted((c for c in near if (t, c) not in known), key=near.get, reverse=True)[:5]:
                theirs = {}
                for filed, adsh in loose[c]:
                    if filed <= first and len(theirs) < 2000:
                        for k, v in facts(adsh).items():
                            theirs.setdefault(k, set()).add(v)
                both = [k for k in mine if k in theirs]
                same = sum(any(_equal(mine[k], v) for v in theirs[k]) for k in both)
                past = [k for k in both if k[1] < year_before]
                was = sum(any(_equal(mine[k], v) for v in theirs[k]) for k in past)
                if was >= SAME and was * len(both) > same * len(past):
                    same, both = was, past
                if same >= SAME and same >= OF * len(both) and (best is None or same > best["same"]):
                    fs = [r[0] for r in conn.execute("SELECT filed FROM sec_filings WHERE cik=? AND ticker IS NULL AND filed<?", (c, first))]
                    if fs:
                        best = {"cik": c, "new": cik, "to": t, "from": "(none)", "since": "0", "before": first, "filings": len(fs), "same": same, "both": len(both),
                                "oldest": min(fs), "dashed_type": f"earlier number {c}"}
            if best:
                out.append(best)
                known.add((t, best["cik"]))
                found[t] = (best["cik"], best.pop("oldest"))
        todo = found
    taken = {}
    for r in out:
        taken.setdefault(r["cik"], []).append(r)
    return sorted((max(x, key=lambda r: r["same"]) for x in taken.values()), key=lambda r: -r["filings"])


def again(conn, ciks=()) -> int:
    """Work out again what stands under a ticker its filing no longer has, and `ciks`. Returns the companies. Resumable: they are found by comparing."""
    import fundamental_features
    import sue_features
    import value_metrics
    q = "FROM fundamentals f JOIN sec_filings s ON s.adsh=f.adsh WHERE s.ticker IS NOT f.ticker"
    ciks = sorted({r[0] for r in conn.execute(f"SELECT DISTINCT s.cik {q}")} | set(ciks))
    if not ciks:
        return 0
    old = [r[0] for r in conn.execute(f"SELECT DISTINCT f.ticker {q}")]
    ph = ",".join("?" * len(ciks))
    names = sorted({r[0] for r in conn.execute(f"SELECT DISTINCT ticker FROM sec_filings WHERE ticker IS NOT NULL AND cik IN ({ph})", ciks)} | set(old))
    value_metrics.load_traded(conn)                                                 # the closes as traded under the new ticker, or no market value
    value_metrics.build(conn, ciks=ciks)
    conn.execute("DELETE FROM fundamentals WHERE EXISTS (SELECT 1 FROM sec_filings s WHERE s.adsh=fundamentals.adsh AND s.ticker IS NOT fundamentals.ticker)")
    for table in ("daily_fundamentals", "daily_sue"):
        if conn.execute("SELECT 1 FROM sqlite_master WHERE name=?", (table,)).fetchone():
            conn.executemany(f"DELETE FROM {table} WHERE ticker=?", [(t,) for t in old])
    fundamental_features.build(conn, tickers=names)
    sue_features.build(conn, tickers=names)
    conn.commit()
    return len(ciks)


def join(conn, rows: list) -> int:
    """Give the reports of `earlier_numbers` and the 8-K events of those numbers to the ticker. ticker_raw '' marks them and keeps the loaders from
    taking them away again. What the new number filed before its first real report is a shell's and loses the ticker."""
    n = 0
    events = conn.execute("SELECT 1 FROM sqlite_master WHERE name='edgar_events'").fetchone()
    for r in rows:
        n += conn.execute("UPDATE sec_filings SET ticker=?, ticker_raw=COALESCE(ticker_raw, '') WHERE cik=? AND ticker IS NULL AND filed<?",
                          (r["to"], r["cik"], r["before"])).rowcount
        n += conn.execute("UPDATE sec_filings SET ticker=NULL, ticker_raw=COALESCE(ticker_raw, ticker) WHERE cik=? AND ticker=? AND filed<?",
                          (r["new"], r["to"], r["before"])).rowcount
        if events:
            conn.execute("UPDATE edgar_events SET ticker=? WHERE cik=? AND filed<?", (r["to"], r["cik"], f"{r['before'][:4]}-{r['before'][4:6]}-{r['before'][6:]}"))
    conn.commit()
    return n


def apply(conn, dry_run: bool = True, listed: dict | None = None, days: int | None = 400) -> dict:
    rows = plan(conn)
    mine = by_company(conn, listed) if listed else []
    if dry_run:
        early = earlier_numbers(conn, days)
        return {"candidates": len(rows) + len(mine) + len(early), "updated": 0, "rows": rows + mine + early, "ciks": []}

    have = {r[1] for r in conn.execute("PRAGMA table_info(sec_filings)")}
    if "ticker_raw" not in have:
        conn.execute("ALTER TABLE sec_filings ADD COLUMN ticker_raw TEXT")
        conn.commit()
        log.info("added sec_filings.ticker_raw")

    n = 0
    for r in rows:
        # ticker_raw is set only once: re-running must not overwrite the true
        # original with an already-repaired value and destroy the audit trail.
        cur = conn.execute(
            "UPDATE sec_filings SET ticker_raw = COALESCE(ticker_raw, ticker), "
            "ticker = ? WHERE ticker = ?", (r["to"], r["from"]))
        n += cur.rowcount
    mine = by_company(conn, listed) if listed else []
    for r in mine:
        n += conn.execute("UPDATE sec_filings SET ticker_raw=COALESCE(ticker_raw, ticker), ticker=? WHERE cik=? AND ticker=? AND filed>=?",
                          (r["to"], r["cik"], r["from"], r["since"])).rowcount
    conn.commit()
    early = earlier_numbers(conn, days)
    n += join(conn, early)
    return {"candidates": len(rows) + len(mine) + len(early), "updated": n, "rows": rows + mine + early, "ciks": [r[k] for r in early for k in ("cik", "new")]}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--all", action="store_true", help="look for an earlier number of every company, not only of those new this year")
    a = ap.parse_args()
    cfg = load_config(); runtime.be_nice()
    conn = storage.connect(cfg["database"]["market_data_path"])
    try:
        listed = sec_fundamentals.listed_tickers()
    except Exception as e:
        log.warning(f"SEC ticker list unavailable ({e}): only the tickers with a dash are looked at")
        listed = None
    res = apply(conn, dry_run=not a.run, listed=listed, days=None if a.all else 400)

    print(f"\n  ISSUER TICKER REPAIR{'' if a.run else '  (DRY RUN)'}")
    print(f"  {res['candidates']} tickers point at another share of the company")
    print("  " + "-" * 70)
    print(f"  {'from':<12}{'to':<10}{'filings':>9}   dashed security type")
    for r in res["rows"][:20]:
        print(f"  {r['from']:<12}{r['to']:<10}{r['filings']:>9}   {r['dashed_type']}")
    if len(res["rows"]) > 20:
        print(f"  ... and {len(res['rows']) - 20} more")
    print("  " + "-" * 70)
    if a.run:
        print(f"  updated {res['updated']:,} filing rows; originals kept in "
              f"ticker_raw")
        print(f"  {again(conn, res["ciks"]):,} companies worked out again under the right ticker")
    else:
        print("  Re-run with --run to apply. 45 ambiguous cases are left alone:")
        print("  BRK-A and BRK-B are both real common stock, and inventing one")
        print("  wrong mapping attaches one company's financials to another")
        print("  company's prices where nothing downstream would notice.")
    conn.close(); return 0


if __name__ == "__main__":
    raise SystemExit(main())
