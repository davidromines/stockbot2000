"""
What every company told the SEC and when: 8-K items, late notices, share sales, tender offers, takeovers (Stage AQ15).

    filing_events(kind, cik, day)     one row per company, kind and day
    filing_events_read(cik, upto)     the companies read, and the day their filings are complete to

`kind` is an 8-K item in today's numbering ('2.02' = results, '5.02' = an officer or director comes or goes; the numbers used
before 2004-08-23 are translated), '8-K' for the report itself, or one of the names in FORMS. `day` is the first day whose close
could know it: the day of acceptance before 4 PM New York, else the day after; the day after the filing date when no time is given.

The past comes from the SEC's bulk file of every company's filing list (1.6 GB; --load reads it and does not keep it). Each night
the companies named in the daily index are asked one by one.

    ./venv/bin/python filing_events.py --load submissions.zip   # every company that has reports here or is in the dead-company set
    ./venv/bin/python filing_events.py --daily --days 7         # nightly
    ./venv/bin/python filing_events.py                          # what is stored
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import datetime as dt
import json
import logging
import sys
import zipfile
from zoneinfo import ZoneInfo

log = logging.getLogger("filing_events")
NEW_YORK, CLOSE = ZoneInfo("America/New_York"), 16
RENUMBERED = "2004-08-23"
OLD_ITEMS = {"1": "5.01", "2": "2.01", "3": "1.03", "4": "4.01", "5": "8.01", "6": "5.02", "9": "7.01", "12": "2.02"}
SKIP = {"9.01", "7", ""}                                                   # exhibits
FORMS = {"NT 10-K": "late", "NT 10-Q": "late", "424B5": "sale", "SC TO-I": "tender", "SC 14D9": "deal", "DEFM14A": "deal", "PREM14A": "deal",
         "SC 13E3": "deal", "PREC14A": "contest", "DEFC14A": "contest"}    # first filings; an amendment (/A) is not the event


def init(conn):
    conn.execute("CREATE TABLE IF NOT EXISTS filing_events (kind TEXT, cik INTEGER, day TEXT, PRIMARY KEY (kind, cik, day)) WITHOUT ROWID")
    conn.execute("CREATE TABLE IF NOT EXISTS filing_events_read (cik INTEGER PRIMARY KEY, upto TEXT)")


def known(accepted: str, filed: str) -> str:
    """The first day whose close could know a filing. `accepted` is UTC; midnight, there or in New York (every filing before the
    middle of 2002), means that no time was kept."""
    day = dt.date.fromisoformat(filed)
    at = dt.datetime.fromisoformat(accepted[:19]).replace(tzinfo=dt.timezone.utc).astimezone(NEW_YORK) if accepted else None
    if at is None or accepted[11:19] == "00:00:00" or at.time() == dt.time(0):
        return (day + dt.timedelta(days=1)).isoformat()
    return max(day, at.date() + dt.timedelta(days=at.hour >= CLOSE)).isoformat()


def kinds(form: str, items: str, filed: str) -> set:
    if form != "8-K":
        return {FORMS[form]} if form in FORMS else set()
    codes = {x.strip() for x in (items or "").split(",")} - SKIP
    return {"8-K"} | ({OLD_ITEMS[c] for c in codes if c in OLD_ITEMS} if filed < RENUMBERED else {c for c in codes if "." in c})


def events(filings: dict) -> set:
    """(kind, day) in one filing list as the SEC gives it: a dict of equally long columns."""
    return {(k, known(at, filed)) for form, items, filed, at in zip(filings["form"], filings["items"], filings["filingDate"],
                                                                     filings["acceptanceDateTime"]) for k in kinds(form, items, filed)}


def store(conn, cik: int, got: set, upto: str) -> int:
    n = conn.executemany("INSERT OR IGNORE INTO filing_events VALUES (?,?,?)", [(k, cik, d) for k, d in sorted(got)]).rowcount
    conn.execute("INSERT INTO filing_events_read VALUES (?,?) ON CONFLICT(cik) DO UPDATE SET upto=MAX(upto, excluded.upto)", (cik, upto))
    return max(n, 0)


def companies(conn) -> set:
    """Those with reports here, and the dead ones that stand in for the missing past."""
    out = {int(r[0]) for r in conn.execute("SELECT DISTINCT cik FROM sec_filings WHERE cik IS NOT NULL")}
    try:
        import survivorship_backtest as sb
        out |= set(sb.dead_ciks().values())
    except OSError:
        log.warning("no list of dead companies here: only those with reports")
    return out


def load(conn, path: str, only=None) -> int:
    """Every wanted company in the bulk file. It is complete to the day before the file was made."""
    init(conn)
    n = done = 0
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        made = dt.date(*max(i.date_time for i in z.infolist())[:3])
        upto = (made - dt.timedelta(days=1)).isoformat()
        for cik in sorted(only or companies(conn)):
            name = f"CIK{cik:010d}.json"
            if name not in names:
                continue
            f = json.loads(z.read(name))["filings"]
            got = events(f["recent"])
            for more in f["files"]:
                if more["name"] in names:
                    got |= events(json.loads(z.read(more["name"])))
            n += store(conn, cik, got, upto)
            done += 1
            if done % 1000 == 0:
                conn.commit()
                log.info(f"{done:,} companies, {n:,} events")
    conn.commit()
    log.info(f"{done:,} companies, {n:,} events, complete to {upto}")
    return n


def filers(text: str) -> set:
    """The companies with a wanted form in one daily form index."""
    out = set()
    for line in text.splitlines():
        parts = line.split()
        if len(parts) > 4 and parts[-3].isdigit() and any(line.startswith(f + "  ") for f in ("8-K", *FORMS)):
            out.add(int(parts[-3]))
    return out


def daily(conn, days: int = 7, get=None, get_json=None, today: dt.date | None = None) -> int:
    """Ask again for each company that filed since it was last read, and for each one that has reports but was never read."""
    import edgar_financials as ef
    import requests
    init(conn)
    get, get_json, today = get or ef.get_text, get_json or ef.get_json, today or dt.date.today()
    read, ours = dict(conn.execute("SELECT cik, upto FROM filing_events_read")), companies(conn)
    if not read:
        log.warning("nothing read yet: run --load with the SEC's bulk file first")
        return 0
    ask, seen = set(), []
    for i in range(days, -1, -1):
        d = (today - dt.timedelta(days=i)).isoformat()
        if dt.date.fromisoformat(d).weekday() < 5:
            try:
                text = get(ef._index_url(d))
            except (OSError, requests.RequestException) as e:
                log.info(f"{d}: {type(e).__name__}")
                continue
            if text:                                                       # none: a holiday, or not out yet
                ask |= {c for c in filers(text) & ours if read.get(c, "") < d}
                seen.append(d)
    listed = {r[0] for r in conn.execute("SELECT DISTINCT cik FROM sec_filings WHERE ticker IS NOT NULL")}
    n = 0
    for cik in sorted(ask | (listed - set(read))):
        try:
            f = (get_json(ef.SUBMISSIONS.format(cik=cik)) or {}).get("filings")
            if not f:
                continue
            got = events(f["recent"])
            if cik not in read:
                for more in f["files"]:
                    got |= events(get_json("https://data.sec.gov/submissions/" + more["name"]))
        except (OSError, requests.RequestException) as e:
            log.info(f"{cik}: {type(e).__name__}")
            continue
        n += store(conn, cik, got, max(seen, default=(today - dt.timedelta(days=1)).isoformat()))
        conn.commit()
    return n


def main(argv=None) -> int:
    import storage
    from universe import load_config
    logging.basicConfig(level=logging.INFO, format="%(levelname)s:%(name)s:%(message)s")
    a = argparse.ArgumentParser(description="8-K items and other filings that are events")
    a.add_argument("--load", metavar="ZIP")
    a.add_argument("--daily", action="store_true")
    a.add_argument("--days", type=int, default=7)
    a = a.parse_args(argv)
    conn = storage.connect(load_config()["database"]["market_data_path"])
    init(conn)
    if a.load:
        load(conn, a.load)
    if a.daily:
        log.info(f"{daily(conn, a.days):,} new events")
    for k, n, c, lo, hi in conn.execute("SELECT kind, COUNT(*), COUNT(DISTINCT cik), MIN(day), MAX(day) FROM filing_events GROUP BY kind ORDER BY 2 DESC"):
        print(f"{k:<8}{n:>10,} of {c:>6,} companies  {lo} to {hi}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
