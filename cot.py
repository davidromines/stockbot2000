"""
Commitments of Traders: how much of each futures market the hedging companies and the large speculators hold (Stage AQ11).

The CFTC publishes every Friday afternoon what each group held on Tuesday. Stored in `rates` as a share of all open contracts,
long less short: COT_<market>_COMM for the hedgers (commercials), COT_<market>_SPEC for the large speculators. The date is the
Tuesday; etf_rules.py reads a number six days later, the Monday after it came out. After the shutdowns of 2013, 2018-19 and 2025 some
reports came out weeks late and are dated as if on time: a small error in those weeks.

    ./venv/bin/python cot.py --load          # this year (nightly)
    ./venv/bin/python cot.py --load --all    # every year since 2002, once
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import csv
import datetime as dt
import io
import logging
import sys
import zipfile

log = logging.getLogger("cot")
URL = "https://www.cftc.gov/files/dea/history/deacot{year}.zip"
FIRST = 2002
# contract code -> our name, and the fund that follows that market
MARKETS = {"13874A": ("ES", "SPY"), "209742": ("NQ", "QQQ"), "088691": ("GC", "GLD"), "084691": ("SI", "SLV"), "067651": ("CL", "USO"),
           "023651": ("NG", "UNG"), "002602": ("ZC", "CORN"), "085692": ("HG", "CPER"), "020601": ("ZB", "TLT"), "043602": ("ZN", "IEF"),
           "099741": ("6E", "FXE"), "097741": ("6J", "FXY"), "098662": ("DX", "UUP")}
SERIES = {f"COT_{m}_{who}": 6 for m, _ in MARKETS.values() for who in ("COMM", "SPEC")}      # name -> days until it can be read


def parse(raw: bytes) -> list:
    """(series, date, value) of one yearly archive."""
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        rows = list(csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]), "latin-1")))
    at = {name.strip(): i for i, name in enumerate(rows[0])}
    col = {k: at[v] for k, v in {"day": "As of Date in Form YYYY-MM-DD", "code": "CFTC Contract Market Code", "open": "Open Interest (All)",
                                 "sl": "Noncommercial Positions-Long (All)", "ss": "Noncommercial Positions-Short (All)",
                                 "cl": "Commercial Positions-Long (All)", "cs": "Commercial Positions-Short (All)"}.items()}
    out = []
    for r in rows[1:]:
        m = MARKETS.get(r[col["code"]].strip()) if len(r) > max(col.values()) else None
        if m is None:
            continue
        n = {k: float(r[col[k]].strip() or 0) for k in ("open", "sl", "ss", "cl", "cs")}
        if n["open"] > 0:
            day = r[col["day"]].strip()
            out += [(f"COT_{m[0]}_COMM", day, (n["cl"] - n["cs"]) / n["open"]), (f"COT_{m[0]}_SPEC", day, (n["sl"] - n["ss"]) / n["open"])]
    return out


def _get(year: int) -> bytes:
    import requests
    r = requests.get(URL.format(year=year), headers={"User-Agent": "Mozilla/5.0"}, timeout=90)
    r.raise_for_status()
    return r.content


def load(conn, years, get=_get) -> int:
    import regimes
    regimes.init(conn)
    n = 0
    for y in years:
        try:
            rows = parse(get(y))
        except (OSError, KeyError, zipfile.BadZipFile) as e:              # requests' errors are OSErrors; one year, not the run
            log.warning(f"{y}: {type(e).__name__}: {e}")
            continue
        with conn:
            conn.executemany("INSERT INTO rates (series, date, value, source) VALUES (?,?,?,'CFTC') "
                             "ON CONFLICT(series, date) DO UPDATE SET value=excluded.value, source=excluded.source", rows)
        n += len(rows)
    return n


def main(argv=None) -> int:
    import storage
    from universe import load_config
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--load", action="store_true")
    a.add_argument("--all", action="store_true")
    a = a.parse_args(argv)
    conn = storage.connect(load_config()["database"]["market_data_path"])
    if a.load:
        today = dt.date.today()
        log.info(f"{load(conn, range(FIRST if a.all else (today - dt.timedelta(days=14)).year, today.year + 1)):,} numbers")
    for r in conn.execute("SELECT series, COUNT(*), MIN(date), MAX(date) FROM rates WHERE series LIKE 'COT_%_COMM' GROUP BY series"):
        print(*r)
    return 0


if __name__ == "__main__":
    sys.exit(main())
