"""
Daily breadth of our own liquid common stocks: how many rose, fell, made a one-year high or a one-year low, and what share
stands above its 200-day average. The fund rules built on breadth read it (Stage AQ11, etf_rules.py: Zweig's thrust,
McClellan's oscillator, new highs against new lows).

A stock counts on a day when it traded $1 million a day over the last 20 sessions. Rows are worked out again for the last
days asked for and replaced; nothing else is touched.

    ./venv/bin/python market_breadth.py --build            # the last 30 days (nightly)
    ./venv/bin/python market_breadth.py --build --all      # from 2005 on, once
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import datetime as dt
import logging
import sys

import pandas as pd

log = logging.getLogger("market_breadth")
START, CHUNK, YEAR, LIQUID = "2005-01-03", 300, 252, 1e6
COLS = ("stocks", "rising", "falling", "highs", "lows", "above200")


def init(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS market_breadth (date TEXT PRIMARY KEY, stocks INTEGER, rising INTEGER, falling INTEGER, "
                 "highs INTEGER, lows INTEGER, above200 INTEGER)")


def count(bars: pd.DataFrame) -> pd.DataFrame:
    """Per date, the stocks in each state. `bars`: ticker, date, close, volume in date order within each ticker."""
    c = bars.pivot(index="date", columns="ticker", values="close").sort_index()
    v = bars.pivot(index="date", columns="ticker", values="volume").sort_index()
    prev = c.shift(1)
    on = ((c * v).rolling(20).mean() >= LIQUID) & c.notna() & prev.notna()
    top, low = c.rolling(YEAR).max(), c.rolling(YEAR).min()
    return pd.DataFrame({"stocks": on.sum(axis=1), "rising": (on & (c > prev)).sum(axis=1), "falling": (on & (c < prev)).sum(axis=1),
                         "highs": (on & (c >= top)).sum(axis=1), "lows": (on & (c <= low)).sum(axis=1),
                         "above200": (on & (c > c.rolling(200).mean())).sum(axis=1)})


def build(conn, start: str) -> int:
    init(conn)
    read = str(dt.date.fromisoformat(start) - dt.timedelta(days=400))
    names = [r[0] for r in conn.execute("SELECT ticker FROM symbols WHERE security_type='common_stock' ORDER BY ticker")]
    total = None
    for i in range(0, len(names), CHUNK):
        part = names[i:i + CHUNK]
        bars = pd.read_sql_query(f"SELECT ticker, date, close, volume FROM prices WHERE ticker IN ({','.join('?' * len(part))}) AND date>=?",
                                 conn, params=[*part, read])
        if len(bars):
            n = count(bars)
            total = n if total is None else total.add(n, fill_value=0)
    if total is None:
        return 0
    total = total[(total.index >= start) & (total["stocks"] >= 1)].astype(int)
    conn.executemany("INSERT INTO market_breadth (date, stocks, rising, falling, highs, lows, above200) VALUES (?,?,?,?,?,?,?) "
                     "ON CONFLICT(date) DO UPDATE SET " + ", ".join(f"{x}=excluded.{x}" for x in COLS),
                     [(str(d)[:10], *map(int, r)) for d, r in zip(total.index, total[list(COLS)].to_numpy())])
    conn.commit()
    return len(total)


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
        n = build(conn, START if a.all else str(dt.date.today() - dt.timedelta(days=30)))
        log.info(f"{n} days written")
    for r in conn.execute("SELECT * FROM market_breadth ORDER BY date DESC LIMIT 3"):
        print(dict(zip(("date", *COLS), r)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
