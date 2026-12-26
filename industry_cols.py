"""
Columns about a stock's industry and about the whole market (Stage AQ11). Names start with `ind_`; every one is the same for all
stocks of an industry, or for all stocks, on a day.

    ind_mom6         the industry's average 6-month return (Moskowitz and Grinblatt 1999)
    ind_big5         the 5-day return of its most traded third (Lo and MacKinlay 1990; Hou 2007)
    ind_dvmed        its median dollars traded a day: a stock below it is one of the small ones
    ind_mkt24        SPY's 24-month return        ) the crash switch of Daniel and Moskowitz 2016
    ind_mktvol       SPY's yearly volatility over 126 sessions )
    ind_value_gap    how much wider than its 5-year average the gap is between cheap and dear stocks (Asness et al. 2000)

An industry is a two-digit SIC group with at least five liquid stocks, taken from the newest filing that could be read on the day.
The industry averages come from living companies only; the dead ones read the same averages.

    ./venv/bin/python industry_cols.py --build          # the last 30 days (nightly)
    ./venv/bin/python industry_cols.py --build --all    # from 2005 on, once
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import datetime as dt
import logging
import sys

import numpy as np
import pandas as pd

log = logging.getLogger("industry_cols")
PREFIX = "ind_"
GROUP = ["mom6", "big5", "dvmed"]
MARKET = ["mkt24", "mktvol", "value_gap"]
COLS = [PREFIX + c for c in GROUP + MARKET]
START, CHUNK, LIQUID, FEWEST = "2005-01-03", 400, 1e6, 5
GAP_YEARS, GAP_LEAST = 60, 24                   # months in the average gap, and the fewest that count


def init(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS industry_daily (date TEXT, grp INTEGER, stocks INTEGER, mom6 REAL, big5 REAL, dvmed REAL, "
                 "PRIMARY KEY (date, grp)) WITHOUT ROWID")
    conn.execute("CREATE TABLE IF NOT EXISTS value_gap (date TEXT PRIMARY KEY, gap REAL)")


def groups(conn, by: str = "ticker") -> pd.DataFrame:
    """(id, day, grp): each company's industry from the day a filing could be read."""
    x = pd.read_sql_query(f"SELECT {by} AS id, first_tradeable AS day, CAST(sic AS INTEGER)/100 AS grp FROM sec_filings "
                          f"WHERE sic IS NOT NULL AND first_tradeable IS NOT NULL AND {by} IS NOT NULL ORDER BY {by}, first_tradeable", conn)
    x = x[(x["grp"] != x.groupby("id")["grp"].shift(1))]                    # only where it changes
    return x.assign(day=pd.to_datetime(x["day"]).astype("datetime64[ns]"), grp=x["grp"].astype("float32"))


def _with_group(code, date, g: pd.DataFrame) -> np.ndarray:
    left = pd.DataFrame({"code": code, "date": date, "row": np.arange(len(code))}).sort_values("date", kind="stable")
    m = pd.merge_asof(left, g.sort_values("day", kind="stable"), left_on="date", right_on="day", by="code")
    return m.sort_values("row")["grp"].to_numpy()


def build(conn, start: str) -> int:
    init(conn)
    read = str(dt.date.fromisoformat(start) - dt.timedelta(days=230))
    names = [r[0] for r in conn.execute("SELECT ticker FROM symbols WHERE security_type='common_stock' AND data_quality IS NULL ORDER BY ticker")]
    g, parts = groups(conn), []
    for i in range(0, len(names), CHUNK):
        part = names[i:i + CHUNK]
        q = pd.read_sql_query(f"SELECT ticker, date, close, volume FROM prices WHERE ticker IN ({','.join('?' * len(part))}) AND date>=? "
                              "ORDER BY ticker, date", conn, params=[*part, read])
        if q.empty:
            continue
        c, by = q["close"], q["ticker"]
        q["r126"] = (c / c.groupby(by).shift(126) - 1).clip(-0.95, 3)
        q["r5"] = (c / c.groupby(by).shift(5) - 1).clip(-0.95, 3)
        q["dv"] = (c * q["volume"]).groupby(by).rolling(20).mean().to_numpy()
        q = q[(q["date"] >= start) & (q["dv"] >= LIQUID)].reset_index(drop=True)
        at = {t: k for k, t in enumerate(part)}
        gg = g[g["id"].isin(at)]
        q["grp"] = _with_group(q["ticker"].map(at).astype("int64").to_numpy(), pd.to_datetime(q["date"]).to_numpy().astype("datetime64[ns]"),
                               gg.assign(code=gg["id"].map(at).astype("int64")).drop(columns="id"))
        parts.append(q.dropna(subset=["grp"])[["date", "grp", "r126", "r5", "dv"]].astype({"r126": "float32", "r5": "float32", "dv": "float32"}))
    if not parts:
        return 0
    x = pd.concat(parts, ignore_index=True)
    k = [x["date"], x["grp"]]
    x["big"] = x["r5"].where(x["dv"].groupby(k).rank(pct=True) > 2 / 3)
    t = x.groupby(["date", "grp"]).agg(stocks=("dv", "size"), mom6=("r126", "mean"), big5=("big", "mean"), dvmed=("dv", "median")).reset_index()
    t = t[t["stocks"] >= FEWEST]
    num = lambda v: None if v != v else float(v)                            # noqa: E731
    with conn:
        conn.executemany("INSERT OR REPLACE INTO industry_daily VALUES (?,?,?,?,?,?)",
                         [(d, int(a), int(n), num(m), num(b), num(v)) for d, a, n, m, b, v in t.itertuples(index=False)])
    return len(t)


def build_gap(conn) -> int:
    """The gap at each month's last session: log of the book-to-market of the cheap tenth over the dear tenth."""
    init(conn)
    have = {r[0] for r in conn.execute("SELECT date FROM value_gap")}
    ends = [r[0] for r in conn.execute("SELECT MAX(date) FROM prices WHERE ticker='SPY' AND date>='2009-06-01' GROUP BY substr(date,1,7) ORDER BY 1")][:-1]
    n = 0
    for d in ends:
        if d in have:
            continue
        b = np.array([r[0] for r in conn.execute("SELECT book_to_market FROM daily_fundamentals WHERE date=? AND book_to_market>0", (d,))])
        if len(b) >= 200:
            conn.execute("INSERT INTO value_gap VALUES (?,?)", (d, float(np.log(np.quantile(b, 0.9) / np.quantile(b, 0.1)))))
            n += 1
    conn.commit()
    return n


# --- on a panel -----------------------------------------------------------------------------------------------------------
def _market(conn, cols: list) -> pd.DataFrame:
    """One row a session: the market's own numbers."""
    q = pd.read_sql_query("SELECT date, close FROM prices WHERE ticker='SPY' ORDER BY date", conn)
    c = pd.Series(q["close"].to_numpy(float), index=pd.to_datetime(q["date"]).to_numpy().astype("datetime64[ns]"))
    out = pd.DataFrame({"mkt24": c / c.shift(504) - 1, "mktvol": np.log(c).diff().rolling(126).std() * 252 ** 0.5}, index=c.index)
    if "value_gap" in cols:
        g = pd.read_sql_query("SELECT date, gap FROM value_gap ORDER BY date", conn)
        s = pd.Series(g["gap"].to_numpy(float), index=pd.to_datetime(g["date"]).to_numpy().astype("datetime64[ns]"))
        s = s - s.shift(1).rolling(GAP_YEARS, min_periods=GAP_LEAST).mean()
        out["value_gap"] = s.reindex(out.index).ffill(limit=45)
    return out[cols]


def attach(conn, df: pd.DataFrame, cols, cik: dict | None = None) -> pd.DataFrame:
    """Add `ind_` columns to a (ticker, date) frame. `cik`: company numbers when the names are not tickers (the dead companies)."""
    cols = sorted(c for c in cols if c.startswith(PREFIX))
    unknown = [c for c in cols if c not in COLS]
    if unknown:
        raise KeyError(f"no industry column {unknown}")
    if df.empty or not cols:
        return df.assign(**{c: np.full(len(df), np.nan, dtype="float32") for c in cols})
    init(conn)
    want = [c[len(PREFIX):] for c in cols]
    date = pd.to_datetime(df["date"]).to_numpy().astype("datetime64[ns]")
    out = {}
    if set(want) & set(MARKET):
        m = _market(conn, [c for c in want if c in MARKET])
        at = m.index.get_indexer(date)
        for c in m.columns:
            out[PREFIX + c] = np.where(at >= 0, m[c].to_numpy()[at], np.nan).astype("float32")
    mine = [c for c in want if c in GROUP]
    if mine:
        code, names = pd.factorize(df["ticker"])
        g = groups(conn, "ticker" if cik is None else "cik")
        where: dict = {}
        for k, n in enumerate(names):
            i = str(n) if cik is None else cik.get(str(n))
            if i is not None:
                where.setdefault(i, []).append(k)
        g = g[g["id"].isin(where)]
        g = g.assign(code=g["id"].map(where)).explode("code").drop(columns="id")
        grp = _with_group(code.astype("int64"), date, g.assign(code=g["code"].astype("int64")))
        lo, hi = str(df["date"].min())[:10], str(df["date"].max())[:10]
        t = pd.read_sql_query(f"SELECT date, grp, {', '.join(mine)} FROM industry_daily WHERE date BETWEEN ? AND ?", conn, params=(lo, hi))
        t = t.assign(date=pd.to_datetime(t["date"]).astype("datetime64[ns]"), grp=t["grp"].astype("float64"))
        m = pd.DataFrame({"date": date, "grp": grp.astype("float64")}).merge(t, on=["date", "grp"], how="left")
        for c in mine:
            out[PREFIX + c] = m[c].to_numpy(dtype="float32")
    return df.assign(**out)


def main(argv=None) -> int:
    import storage
    from universe import load_config
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    a = argparse.ArgumentParser()
    a.add_argument("--build", action="store_true")
    a.add_argument("--all", action="store_true")
    a = a.parse_args(argv)
    conn = storage.connect(load_config()["database"]["market_data_path"])
    if a.build:
        log.info(f"{build(conn, START if a.all else str(dt.date.today() - dt.timedelta(days=30))):,} industry days, {build_gap(conn)} month ends")
    init(conn)
    print(*conn.execute("SELECT COUNT(*), MIN(date), MAX(date) FROM industry_daily").fetchone(),
          *conn.execute("SELECT COUNT(*), MIN(date), MAX(date) FROM value_gap").fetchone())
    return 0


if __name__ == "__main__":
    sys.exit(main())
