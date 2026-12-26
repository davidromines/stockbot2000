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
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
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


def again(conn) -> int:
    """Work out again what stands under a ticker its filing no longer has. Returns the companies. Resumable: they are found by comparing."""
    import fundamental_features
    import sue_features
    import value_metrics
    q = "FROM fundamentals f JOIN sec_filings s ON s.adsh=f.adsh WHERE s.ticker<>f.ticker"
    ciks = [r[0] for r in conn.execute(f"SELECT DISTINCT s.cik {q}")]
    if not ciks:
        return 0
    old = [r[0] for r in conn.execute(f"SELECT DISTINCT f.ticker {q}")]
    ph = ",".join("?" * len(ciks))
    names = sorted({r[0] for r in conn.execute(f"SELECT DISTINCT ticker FROM sec_filings WHERE ticker IS NOT NULL AND cik IN ({ph})", ciks)} | set(old))
    value_metrics.build(conn, ciks=ciks)
    conn.execute("DELETE FROM fundamentals WHERE EXISTS (SELECT 1 FROM sec_filings s WHERE s.adsh=fundamentals.adsh AND s.ticker<>fundamentals.ticker)")
    for table in ("daily_fundamentals", "daily_sue"):
        if conn.execute("SELECT 1 FROM sqlite_master WHERE name=?", (table,)).fetchone():
            conn.executemany(f"DELETE FROM {table} WHERE ticker=?", [(t,) for t in old])
    fundamental_features.build(conn, tickers=names)
    sue_features.build(conn, tickers=names)
    conn.commit()
    return len(ciks)


def apply(conn, dry_run: bool = True, listed: dict | None = None) -> dict:
    rows = plan(conn)
    mine = by_company(conn, listed) if listed else []
    if dry_run:
        return {"candidates": len(rows) + len(mine), "updated": 0, "rows": rows + mine}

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
    return {"candidates": len(rows) + len(mine), "updated": n, "rows": rows + mine}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", action="store_true")
    a = ap.parse_args()
    cfg = load_config(); runtime.be_nice()
    conn = storage.connect(cfg["database"]["market_data_path"])
    try:
        listed = sec_fundamentals.listed_tickers()
    except Exception as e:
        log.warning(f"SEC ticker list unavailable ({e}): only the tickers with a dash are looked at")
        listed = None
    res = apply(conn, dry_run=not a.run, listed=listed)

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
        print(f"  {again(conn):,} companies worked out again under the right ticker")
    else:
        print("  Re-run with --run to apply. 45 ambiguous cases are left alone:")
        print("  BRK-A and BRK-B are both real common stock, and inventing one")
        print("  wrong mapping attaches one company's financials to another")
        print("  company's prices where nothing downstream would notice.")
    conn.close(); return 0


if __name__ == "__main__":
    raise SystemExit(main())
