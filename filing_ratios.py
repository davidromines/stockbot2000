"""
Growth, trailing-year figures and yields from the filings, compared with the SAME period a year earlier. Stage AQ9c.

value_metrics compares each filing with the one BEFORE it, so its growth columns set a 10-K's full year against a 10-Q's
quarter (docs/FINDINGS.md, 2026-12-26). Every past result reads those columns, so they stay as they are and correct ones
live here, one row per filing in `filing_ratios`:

- Growth is worked out inside one filing: it carries this period and the same period a year earlier.
- A trailing year is the last 10-K's year, plus this year to date, less last year to the same date.
- Missing stays missing: a company that reports no dividend has no dividend yield, not a yield of zero.

attach() puts them on a panel as `fil_<name>` columns, from the first session each filing could be traded on
(sec_filings.first_tradeable), for at most MAX_AGE days. Yields use the company's market value at the filing, like the
other value columns.

    ./venv/bin/python filing_ratios.py --build                    # filings that have no row yet
    ./venv/bin/python filing_ratios.py --build --since 2026-08-01 # and these again: a filing's facts can be corrected
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import logging
import sqlite3
from datetime import date

import numpy as np
import pandas as pd

import storage
from universe import load_config
from value_metrics import CHAINS

log = logging.getLogger("filing_ratios")
PREFIX = "fil_"
MAX_AGE = 200              # days a filing speaks for its company; the next one is due after about 90
BEFORE = 500               # days of earlier filings a filing is worked out from
YEAR = (350, 380)          # days between a period and the same period a year earlier (52- and 53-week years)

TAGS = {k: CHAINS[k] for k in ("revenue", "op_income", "net_income", "gross_profit", "ocf", "capex", "equity", "assets",
                               "assets_cur", "liab", "liab_cur", "cash", "lt_debt")}
TAGS |= {"eps": ["EarningsPerShareDiluted", "EarningsPerShareBasic"],
         "dividends": ["PaymentsOfDividendsCommonStock", "PaymentsOfDividends"],
         "buybacks": ["PaymentsForRepurchaseOfCommonStock"],
         "st_debt": ["DebtCurrent", "LongTermDebtCurrent", "ShortTermBorrowings"],
         "receivables": ["AccountsReceivableNetCurrent"], "property": ["PropertyPlantAndEquipmentNet"],
         "sga": ["SellingGeneralAndAdministrativeExpense"], "cogs": CHAINS["cogs"], "depreciation": CHAINS["dep_amort"]}
ALL_TAGS = sorted({t for v in TAGS.values() for t in v})

GROWTH = ["rev_growth", "eps_growth", "ni_growth", "op_growth", "div_growth", "margin_change", "rev_accel", "eps_accel"]
RATIOS = ["margin", "fcf_margin", "roic", "current", "mscore"]
DOLLARS = ["y_revenue", "y_op_income", "y_net_income", "y_fcf", "y_dividends", "y_buybacks", "net_debt", "ncav"]
STORED = GROWTH + RATIOS + DOLLARS
# Worked out on the panel from the dollars above and the market value.
PRICED = {"ebit_ev": ("y_op_income", "net_debt"), "sales_yield": ("y_revenue",), "div_yield": ("y_dividends",),
          "payout_yield": ("y_dividends", "y_buybacks"), "ncav_yield": ("ncav",), "peg": ("y_net_income", "eps_growth"),
          "rule40": ("rev_growth", "fcf_margin"), "age": ()}
NO_PRICE = ("rule40", "age")        # these need no market value
WHAT = {"rev_growth": "revenue against the same period a year earlier", "eps_growth": "the same for earnings per share",
        "ni_growth": "the same for net income", "op_growth": "the same for operating income", "div_growth": "the same for dividends paid",
        "margin_change": "operating margin less its value a year earlier", "rev_accel": "revenue growth less the last filing's",
        "eps_accel": "earnings growth less the last filing's", "margin": "trailing operating income / revenue",
        "fcf_margin": "trailing free cash flow / revenue", "roic": "trailing operating income / (equity + net debt)",
        "current": "current assets / current liabilities", "mscore": "Beneish's earnings-manipulation score of the last 10-K, below -1.78 is clean", "ebit_ev": "trailing operating income / (market value + net debt)",
        "sales_yield": "trailing revenue / market value", "div_yield": "trailing dividends / market value",
        "payout_yield": "trailing dividends and buybacks / market value", "ncav_yield": "(current assets - all liabilities) / market value",
        "peg": "price/earnings over earnings growth in percent", "rule40": "revenue growth + free cash flow margin",
        "age": "days since the filing"}
COLS = [PREFIX + c for c in GROWTH + RATIOS + list(PRICED)]


def init(conn) -> None:
    conn.execute(f"CREATE TABLE IF NOT EXISTS filing_ratios (adsh TEXT PRIMARY KEY, cik INTEGER NOT NULL, period TEXT, "
                 f"{', '.join(c + ' REAL' for c in STORED)}) WITHOUT ROWID")
    have = {r[1] for r in conn.execute("PRAGMA table_info(filing_ratios)")}
    for c in STORED:                              # a ratio added later
        if c not in have:
            conn.execute(f"ALTER TABLE filing_ratios ADD COLUMN {c} REAL")
    conn.commit()


# --- one filing ---------------------------------------------------------------------------------------------------------

def _day(s: str) -> int:
    return date(int(s[:4]), int(s[4:6]), int(s[6:8])).toordinal()


def _facts(conn, adsh: str) -> dict:
    """{(tag, quarters): {day the period ends: value}}"""
    out: dict = {}
    for tag, ddate, q, v in conn.execute(
            f"SELECT tag, ddate, qtrs, value FROM sec_facts WHERE adsh=? AND tag IN ({','.join('?' * len(ALL_TAGS))})", (adsh, *ALL_TAGS)):
        try:
            out.setdefault((tag, q), {})[_day(ddate)] = v
        except ValueError:                       # an impossible date in the filing itself
            continue
    return out


def pair(facts: dict, key: str, q: int, end: int):
    """(this period, the same period a year earlier) for one quantity over q quarters; None where the filing has none."""
    best = (None, None)
    for tag in TAGS[key]:
        got = facts.get((tag, q))
        days = [d for d in got or () if abs(d - end) <= 45]
        if not days:
            continue
        now = max(days)
        before = [d for d in got if YEAR[0] <= now - d <= YEAR[1]]
        was = got[min(before, key=lambda d: abs(now - d - 365))] if before else None
        if was is not None:
            return got[now], was
        if best[0] is None:
            best = (got[now], None)
    return best


def grew(now, was):
    """Growth over a positive base. From a loss there is no growth rate."""
    return now / was - 1 if now is not None and was is not None and was > 0 else None


def over(a, b):
    return a / b if a is not None and b is not None and b > 0 else None


def mscore(facts: dict, end: int):
    """Beneish (1999): eight changes between this 10-K's year and the last one, all in the same filing. Receivables, gross margin, sales
    and accruals must be there; he sets the four side ratios to 1, no change, where a company does not report them."""
    flow = lambda k: pair(facts, k, 4, end)                                                 # noqa: E731
    stock = lambda k: pair(facts, k, 0, end)                                                # noqa: E731
    ratio = lambda a, b: a / b if a is not None and b is not None and b > 0 else None       # noqa: E731
    sales, rec, assets, cost, gross = flow("revenue"), stock("receivables"), stock("assets"), flow("cogs"), flow("gross_profit")
    profit, cash = flow("net_income")[0], flow("ocf")[0]
    if None in (*sales, *rec, *assets, profit, cash) or min(*sales, *assets, rec[1]) <= 0:
        return None
    margin = [g if g is not None else s - c if c is not None else None for g, s, c in zip(gross, sales, cost)]
    if None in margin or min(margin) <= 0:
        return None
    cur, prop, dep, sga, liab, debt = (f(k) for f, k in ((stock, "assets_cur"), (stock, "property"), (flow, "depreciation"), (flow, "sga"),
                                                         (stock, "liab_cur"), (stock, "lt_debt")))
    side = lambda f: [f(i) for i in (0, 1)]                                                 # noqa: E731
    change = lambda v: v[0] / v[1] if None not in v and v[1] > 0 else 1.0                    # noqa: E731
    soft = side(lambda i: 1 - (cur[i] + prop[i]) / assets[i] if None not in (cur[i], prop[i]) else None)
    wear = side(lambda i: ratio(dep[i], dep[i] + prop[i]) if None not in (dep[i], prop[i]) else None)
    owed = side(lambda i: (liab[i] + debt[i]) / assets[i] if None not in (liab[i], debt[i]) else None)
    return (-4.84 + 0.920 * (rec[0] / sales[0]) / (rec[1] / sales[1]) + 0.528 * (margin[1] / sales[1]) / (margin[0] / sales[0])
            + 0.404 * change(soft) + 0.892 * sales[0] / sales[1] + 0.115 * change(wear[::-1])
            - 0.172 * change(side(lambda i: ratio(sga[i], sales[i]))) + 4.679 * (profit - cash) / assets[0] - 0.327 * change(owed))


def ratios(facts: dict, form: str, period: str, years: dict) -> dict:
    """Every STORED value of one filing except the two *_accel. `years` holds the company's last full year of each quantity,
    {key: (value, day it ended)}, and is brought up to date by a 10-K."""
    end, annual = _day(period), form.startswith("10-K")
    out = dict.fromkeys(STORED)

    def period_pair(key):
        for q in ((4,) if annual else (1, 2, 3)):
            p = pair(facts, key, q, end)
            if p[0] is not None:
                return p
        return None, None

    def trailing(key):
        if annual:
            v = pair(facts, key, 4, end)[0]
            if v is not None:
                years[key] = (v, end)
            return v
        last = years.get(key)
        for q in (3, 2, 1):                       # the year to date is the longest flow a 10-Q reports
            now, was = pair(facts, key, q, end)
            if now is not None:
                fits = last and was is not None and abs((end - last[1]) - q * 91) <= 30
                return last[0] + now - was if fits else None
        return None

    def balance(key):
        return pair(facts, key, 0, end)[0]

    rev, op = period_pair("revenue"), period_pair("op_income")
    out["rev_growth"], out["op_growth"] = grew(*rev), grew(*op)
    out["eps_growth"], out["ni_growth"] = grew(*period_pair("eps")), grew(*period_pair("net_income"))
    out["div_growth"] = grew(*next((p for p in (pair(facts, "dividends", q, end) for q in ((4,) if annual else (3, 2, 1))) if p[0] is not None), (None, None)))
    m1, m0 = over(op[0], rev[0]), over(op[1], rev[1])
    out["margin_change"] = m1 - m0 if m1 is not None and m0 is not None else None
    for key in ("revenue", "op_income", "net_income", "dividends", "buybacks"):
        out["y_" + key] = trailing(key)
    ocf, capex = trailing("ocf"), trailing("capex")
    out["y_fcf"] = ocf - capex if ocf is not None and capex is not None else None
    out["margin"], out["fcf_margin"] = over(out["y_op_income"], out["y_revenue"]), over(out["y_fcf"], out["y_revenue"])
    cash, debts, equity = balance("cash"), [x for x in (balance("lt_debt"), balance("st_debt")) if x is not None], balance("equity")
    cur, liab = balance("assets_cur"), balance("liab")
    if liab is None and equity is not None and balance("assets") is not None:
        liab = balance("assets") - equity         # many companies report no total
    if cash is not None and debts:
        out["net_debt"] = sum(debts) - cash
        out["roic"] = over(out["y_op_income"], equity + out["net_debt"] if equity is not None else None)
    out["current"] = over(cur, balance("liab_cur"))
    if annual:                                    # a 10-Q compares with the last year end, not with a year ago: the 10-K's score stands
        years["mscore"] = (mscore(facts, end), end)
    said, day = years.get("mscore", (None, 0))
    out["mscore"] = said if end - day <= 300 else None
    out["ncav"] = cur - liab if cur is not None and liab is not None else None
    return {k: v if v is None or np.isfinite(v) else None for k, v in out.items()}


def company(conn, filings: list) -> list:
    """[(adsh, period, values)] of one company's filings [(adsh, form, period, filed)], oldest filed first."""
    years, before, rows = {}, None, []
    for adsh, form, period, _ in filings:
        try:
            r = ratios(_facts(conn, adsh), form, period, years)
        except ValueError:                        # no usable period
            continue
        if before and period > before[0]:
            for a, g in (("rev_accel", "rev_growth"), ("eps_accel", "eps_growth")):
                if r[g] is not None and before[1][g] is not None:
                    r[a] = r[g] - before[1][g]
        if before is None or period > before[0]:
            before = (period, r)
        rows.append((adsh, period, r))
    return rows


def build(conn, since: str | None = None, limit: int | None = None) -> int:
    """Work out the filings that have no row, and those filed since `since` again. Each starts from the
    company's filings of the BEFORE days before it, because a trailing year needs the last 10-K."""
    init(conn)
    have = {r[0] for r in conn.execute("SELECT adsh FROM filing_ratios")}
    since = (since or "99999999").replace("-", "")
    todo: dict = {}
    for cik, adsh, form, period, filed in conn.execute(
            "SELECT cik, adsh, form, period, filed FROM sec_filings WHERE period IS NOT NULL AND form LIKE '10-%' ORDER BY cik, filed, period"):
        todo.setdefault(cik, []).append((adsh, form, period, filed))
    wanted = {k: v for k, v in todo.items() if any(a not in have or f >= since for a, _, _, f in v)}
    log.info(f"{len(wanted):,} companies with filings to work out")
    out, n = [], 0
    sql = f"INSERT OR REPLACE INTO filing_ratios (adsh, cik, period, {', '.join(STORED)}) VALUES ({','.join('?' * (3 + len(STORED)))})"

    def flush():
        with conn:                                # short writes: other jobs share this database
            conn.executemany(sql, out)
        out.clear()
    for i, (cik, filings) in enumerate(list(wanted.items())[:limit]):
        new = {a: _day(f) for a, _, _, f in filings if a not in have or f >= since}
        first = min(new.values()) - BEFORE
        for adsh, period, r in company(conn, [x for x in filings if _day(x[3]) >= first]):
            if adsh in new:
                out.append((adsh, cik, period, *(r[c] for c in STORED)))
                n += 1
        if len(out) >= 5000:
            flush()
        if i % 2000 == 1999:
            log.info(f"  {i + 1:,} companies, {n:,} filings")
    flush()
    log.info(f"{n:,} filings written")
    return n


# --- on a panel ---------------------------------------------------------------------------------------------------------

def _load(conn, ids: list, by: str, cols: list) -> pd.DataFrame:
    parts = [pd.DataFrame()]
    for i in range(0, len(ids), 900):
        part = ids[i:i + 900]
        parts.append(pd.read_sql_query(
            f"SELECT f.{by} AS id, f.first_tradeable AS day, {', '.join(('CAST(r.period AS INTEGER) AS period', *('r.' + c for c in cols)))} FROM sec_filings f "
            f"JOIN filing_ratios r ON r.adsh = f.adsh WHERE f.{by} IN ({','.join('?' * len(part))}) AND f.first_tradeable IS NOT NULL",
            conn, params=part))
    x = pd.concat([p for p in parts if len(p)], ignore_index=True) if any(len(p) for p in parts) else pd.DataFrame(columns=["id", "day", "period", *cols])
    x = x.astype({"period": "int64", **{c: "float32" for c in cols}})
    x = x.sort_values(["id", "day", "period"], ignore_index=True)
    return x[x["period"] >= x.groupby("id")["period"].cummax()]           # a late amendment of an old period says nothing new


def attach(conn, df: pd.DataFrame, cols, cik: dict | None = None) -> pd.DataFrame:
    """Add `fil_` columns to a (ticker, date) frame. `cik` maps a panel's names to companies when they are not tickers
    (the dead companies)."""
    cols = sorted(c for c in cols if c.startswith(PREFIX))
    unknown = [c for c in cols if c not in COLS]
    if unknown:
        raise KeyError(f"no filing column {unknown}")
    if df.empty or not cols:
        return df.assign(**{c: np.full(len(df), np.nan, dtype="float32") for c in cols})
    want = {c[len(PREFIX):] for c in cols}
    read = sorted({x for c in want for x in PRICED.get(c, (c,))})        # only what the asked columns need: a panel has millions of rows
    code, names = pd.factorize(df["ticker"])
    names = [str(n) for n in names]
    ids, by = (names, "ticker") if cik is None else ([cik.get(n) for n in names], "cik")
    facts = _load(conn, sorted({i for i in ids if i is not None}), by, read)
    where = {}
    for k, i in enumerate(ids):
        where.setdefault(i, []).append(k)
    facts = facts.assign(code=facts["id"].map(where)).explode("code")
    facts = facts.assign(code=facts["code"].astype("int64"), day=pd.to_datetime(facts["day"]).astype("datetime64[ns]"))
    left = pd.DataFrame({"code": code.astype("int64"), "date": pd.to_datetime(df["date"]).to_numpy().astype("datetime64[ns]"), "row": np.arange(len(df))})
    m = pd.merge_asof(left.sort_values("date", kind="stable"), facts.drop(columns=["id", "period"]).sort_values("day", kind="stable"),
                      left_on="date", right_on="day", by="code", tolerance=pd.Timedelta(days=MAX_AGE)).sort_values("row", ignore_index=True)
    if want & (set(PRICED) - set(NO_PRICE)):
        cap = df["market_cap"] if "market_cap" in df.columns else storage.attach_fundamentals(
            conn, df[["ticker", "date"]].reset_index(drop=True), ("market_cap",), ("market_cap",))["market_cap"]
        cap = pd.Series(np.asarray(cap, dtype="float64"))
        cap = cap.where(cap > 0)
        if "ebit_ev" in want:
            ev = cap + m["net_debt"]
            m["ebit_ev"] = m["y_op_income"] / ev.where(ev > 0)
        if "payout_yield" in want:
            m["payout_yield"] = m[["y_dividends", "y_buybacks"]].sum(axis=1, min_count=1) / cap
        if "peg" in want:
            m["peg"] = cap / m["y_net_income"].where(m["y_net_income"] > 0) / (100 * m["eps_growth"].where(m["eps_growth"] > 0))
        for name, dollars in (("sales_yield", "y_revenue"), ("div_yield", "y_dividends"), ("ncav_yield", "ncav")):
            if name in want:
                m[name] = m[dollars] / cap
    if "rule40" in want:
        m["rule40"] = m["rev_growth"] + m["fcf_margin"]
    if "age" in want:
        m["age"] = (m["date"] - m["day"]).dt.days
    return df.assign(**{c: m[c[len(PREFIX):]].to_numpy(dtype="float32") for c in cols})


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--since", help="work out filings since this day again")
    ap.add_argument("--limit", type=int)
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    conn = sqlite3.connect(load_config()["database"]["market_data_path"], timeout=120)
    if a.build:
        build(conn, a.since, a.limit)
    try:
        n = conn.execute("SELECT COUNT(*) FROM filing_ratios").fetchone()[0]
        print(f"  {n:,} filings")
        for c in STORED if n else ():
            print(f"    {c:<14}{conn.execute(f'SELECT COUNT({c}) FROM filing_ratios').fetchone()[0] / n:>6.0%}")
    except sqlite3.OperationalError:
        print("  not built yet: --build")
    conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
