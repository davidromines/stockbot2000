"""
Stage AO: outside data sources beyond prices and filings (owner 2026-12-24). The store, the command line and the rules;
one loader per source is in external_sources.py. Settings: config.yaml `external_data`. Plan: docs/EXTERNAL_DATA.md.

POINT IN TIME. Every value carries `known_at`, the first day it may be used, and `basis`, how that day was set:
    assumed   history loaded in one go: observation date + the source's usual publication lag (settings)
    seen      collected as it came out: the day this machine first read it
A changed value is a revision: a new row, never an edit, so a past date still reads what was known then. History loaded in
one go holds TODAY'S revised figures: `assumed` rows of a revised series (GDP, payrolls) are not what was known then.
Read through `as_of()`, never the table directly.

Research only. Nothing here feeds the ranking, a slot or an order; a source reaches those through a registered test
(Stage AQ). A source without its key is skipped and said so. Keys come from the environment or .env, never from code.

    ./venv/bin/python external_data.py --probe                  # one real answer per source, nothing stored
    ./run_bounded.sh ./venv/bin/python external_data.py --backfill [--source cftc,bls]
    ./venv/bin/python external_data.py --daily                  # daily.sh [11c]
    ./venv/bin/python external_data.py --status | --usage
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import json
import logging
import os
import re
import sqlite3
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

log = logging.getLogger("external_data")
ROOT = Path(__file__).resolve().parent
TABLES = ("ext_series", "ext_snapshots", "ext_prices", "ext_earnings", "ext_news", "f13_quarter", "cusip_map",
          "filing_phrases", "ext_done", "ext_load_log")


class SourceError(RuntimeError):
    """A source failed. The text never holds the address: some addresses carry a key."""


class Skipped(Exception):
    """A source that cannot run yet (no key, nothing chosen): not a failure."""


def init(conn) -> None:
    for sql in (
        """CREATE TABLE IF NOT EXISTS ext_series (source TEXT NOT NULL, series TEXT NOT NULL, date TEXT NOT NULL,
            known_at TEXT NOT NULL, value REAL NOT NULL, basis TEXT NOT NULL,
            PRIMARY KEY (source, series, date, known_at)) WITHOUT ROWID""",
        """CREATE TABLE IF NOT EXISTS ext_snapshots (source TEXT NOT NULL, item TEXT NOT NULL, at TEXT NOT NULL,
            label TEXT, price REAL, bid REAL, ask REAL, volume REAL, open_interest REAL, extra TEXT,
            PRIMARY KEY (source, item, at)) WITHOUT ROWID""",
        """CREATE TABLE IF NOT EXISTS ext_prices (source TEXT NOT NULL, ticker TEXT NOT NULL, date TEXT NOT NULL,
            close REAL NOT NULL, adj_close REAL, volume REAL, fetched_at TEXT NOT NULL,
            PRIMARY KEY (source, ticker, date)) WITHOUT ROWID""",
        """CREATE TABLE IF NOT EXISTS ext_earnings (source TEXT NOT NULL, ticker TEXT NOT NULL, year INTEGER NOT NULL,
            quarter INTEGER NOT NULL, known_at TEXT NOT NULL, date TEXT, hour TEXT, eps_estimate REAL, eps_actual REAL,
            revenue_estimate REAL, revenue_actual REAL,
            PRIMARY KEY (source, ticker, year, quarter, known_at)) WITHOUT ROWID""",
        """CREATE TABLE IF NOT EXISTS ext_news (source TEXT NOT NULL, id TEXT NOT NULL, ticker TEXT NOT NULL,
            published_at TEXT NOT NULL, headline TEXT NOT NULL, url TEXT, PRIMARY KEY (source, id, ticker)) WITHOUT ROWID""",
        """CREATE TABLE IF NOT EXISTS f13_quarter (period TEXT NOT NULL, cusip TEXT NOT NULL, known_at TEXT NOT NULL,
            issuer TEXT, holders INTEGER NOT NULL, shares REAL NOT NULL, value_usd REAL NOT NULL,
            PRIMARY KEY (period, cusip)) WITHOUT ROWID""",
        """CREATE TABLE IF NOT EXISTS cusip_map (cusip TEXT PRIMARY KEY, ticker TEXT, figi TEXT, name TEXT,
            security_type TEXT, mapped_at TEXT NOT NULL)""",
        """CREATE TABLE IF NOT EXISTS filing_phrases (phrase TEXT NOT NULL, accession TEXT NOT NULL, cik INTEGER NOT NULL,
            form TEXT, filed TEXT NOT NULL, known_at TEXT NOT NULL, company TEXT,
            PRIMARY KEY (phrase, accession, cik)) WITHOUT ROWID""",
        "CREATE TABLE IF NOT EXISTS ext_done (source TEXT NOT NULL, part TEXT NOT NULL, rows INTEGER NOT NULL, at TEXT NOT NULL, "
        "PRIMARY KEY (source, part)) WITHOUT ROWID",
        "CREATE TABLE IF NOT EXISTS ext_load_log (source TEXT NOT NULL, at TEXT NOT NULL, state TEXT NOT NULL, "
        "rows INTEGER NOT NULL, note TEXT, PRIMARY KEY (source, at)) WITHOUT ROWID",
    ):
        conn.execute(sql)
    conn.commit()


# --- keys and the network -----------------------------------------------------------------------------------------------
def key(name: str, env_file: Path | None = None) -> str | None:
    """A key from the environment, else from .env (NAME=value lines). None when it is not set."""
    if os.environ.get(name):
        return os.environ[name].strip()
    path = env_file or ROOT / ".env"
    if path.exists():
        for line in path.read_text().splitlines():
            k, _, v = line.partition("=")
            if k.strip().removeprefix("export ").strip() == name and v.strip():
                return v.strip().strip("'\"")
    return None


def need(name: str) -> str:
    v = key(name)
    if not v:
        raise Skipped(f"{name} is not set")
    return v


class Web:
    """Polite requests: a pause between calls, a wait on 429 and 5xx, and errors that never show the address."""

    def __init__(self, pause: float = 0.5, session=None, sleep=time.sleep):
        import requests
        self.s = session or requests.Session()
        self.s.headers.update({"User-Agent": "stockbot2000 research (personal, read-only)"})
        self.pause, self.sleep = pause, sleep

    def get(self, url: str, params=None, headers=None, body=None, form=None, tries: int = 4, stream: bool = False):
        host = re.sub(r"^https?://([^/]+).*", r"\1", url)
        why = "no answer"
        for i in range(tries):
            self.sleep(self.pause)
            wait = 2 ** (i + 1)
            try:
                r = (self.s.post(url, headers=headers, data=form, timeout=120) if form is not None
                     else self.s.post(url, params=params, headers=headers, json=body, timeout=60) if body is not None
                     else self.s.get(url, params=params, headers=headers, timeout=120, stream=stream))
            except Exception as e:                              # noqa: BLE001 — network: retry, name the kind only
                why = type(e).__name__
            else:
                if r.status_code == 200:
                    return r
                why = f"HTTP {r.status_code}"
                if r.status_code != 429 and r.status_code < 500:
                    break
                after = str(r.headers.get("Retry-After", ""))
                wait = min(120, int(after)) if after.isdigit() else wait
            if i + 1 < tries:
                self.sleep(wait)
        raise SourceError(f"{host}: {why}")

    def json(self, url: str, **kw):
        r = self.get(url, **kw)
        try:
            return r.json()
        except ValueError:
            raise SourceError(re.sub(r"^https?://([^/]+).*", r"\1", url) + ": the answer is not JSON") from None


class Run:
    """What a loader is given: the database, the web, the settings, today, and whether to load the whole history."""

    def __init__(self, conn, cfg: dict, web: Web | None = None, full: bool = False, today: str | None = None):
        self.conn, self.cfg, self.full = conn, cfg, full
        self.web = web or Web()
        self.today = today or datetime.now(timezone.utc).date().isoformat()
        self.at = datetime.now(timezone.utc).isoformat(timespec="seconds")

    def since(self, days: int) -> str:
        """Start of the window asked for: the configured start for a full load, else `days` back."""
        return str(self.cfg["start"]) if self.full else plus(self.today, -days)

    def done(self, source: str, part: str) -> bool:
        return self.conn.execute("SELECT 1 FROM ext_done WHERE source=? AND part=?", (source, part)).fetchone() is not None

    def mark(self, source: str, part: str, rows: int) -> None:
        self.conn.execute("INSERT INTO ext_done VALUES (?,?,?,?) ON CONFLICT (source, part) DO UPDATE SET rows=excluded.rows, "
                          "at=excluded.at", (source, part, rows, self.at))
        self.conn.commit()


# --- storing and reading ------------------------------------------------------------------------------------------------
def plus(day: str, days: int) -> str:
    return (date.fromisoformat(day) + timedelta(days=days)).isoformat()


def number(x) -> float | None:
    """A number, or None for anything a source writes when it has none. Never zero for a missing value."""
    try:
        v = float(str(x).replace(",", ""))
    except (TypeError, ValueError):
        return None
    return v if v == v and abs(v) != float("inf") else None


def store(run: Run, source: str, rows: list, lag: int) -> int:
    """(series, date, value) into ext_series. First load of a series: known `lag` days after each date (assumed). After
    that, a new date or a changed value is known from today, when this machine first read it. Returns rows added."""
    latest: dict = {}
    for s in {r[0] for r in rows}:
        for d, v in run.conn.execute("SELECT date, value FROM ext_series WHERE source=? AND series=? ORDER BY date, known_at",
                                     (source, s)):
            latest.setdefault(s, {})[d] = v
    held = {s: max(d) for s, d in latest.items()}
    batch: dict = {}
    for s, d, v in rows:
        v = number(v)
        date.fromisoformat(d)                                   # a malformed date stops the source, not a silent row
        if v is not None:
            batch[(s, d)] = v
    out = []
    for (s, d), v in batch.items():
        old = latest.get(s, {}).get(d)
        if old is not None and abs(old - v) <= 1e-9 * max(1.0, abs(old)):
            continue
        assumed = plus(d, lag)
        if old is None and (s not in held or d < held[s]):       # history: a first load, or an older gap filled in
            out.append((source, s, d, assumed, v, "assumed"))
        else:
            out.append((source, s, d, run.today, v, "seen"))
    run.conn.executemany("INSERT INTO ext_series VALUES (?,?,?,?,?,?) ON CONFLICT (source, series, date, known_at) "
                         "DO UPDATE SET value=excluded.value, basis=excluded.basis", out)
    run.conn.commit()
    return len(out)


def as_of(conn, source: str, series: str, day: str, seen_only: bool = False) -> list:
    """[(date, value)] exactly as it stood on `day`: only values known by then, the last revision known by then.
    `seen_only` leaves out history whose publication day was assumed."""
    out: dict = {}
    for d, v in conn.execute("SELECT date, value FROM ext_series WHERE source=? AND series=? AND known_at<=? "
                             "AND (basis='seen' OR ?=0) ORDER BY date, known_at", (source, series, day, int(seen_only))):
        out[d] = v
    return sorted(out.items())


def snapshot(run: Run, source: str, rows: list) -> int:
    """(item, label, price, bid, ask, volume, open_interest, extra) once a day; a second run that day replaces the first."""
    run.conn.executemany(
        "INSERT INTO ext_snapshots VALUES (?,?,?,?,?,?,?,?,?,?) ON CONFLICT (source, item, at) DO UPDATE SET "
        "label=excluded.label, price=excluded.price, bid=excluded.bid, ask=excluded.ask, volume=excluded.volume, "
        "open_interest=excluded.open_interest, extra=excluded.extra",
        [(source, r[0], run.today, r[1], *(number(x) for x in r[2:7]), json.dumps(r[7]) if r[7] else None) for r in rows])
    run.conn.commit()
    return len(rows)


def prices(run: Run, source: str, rows: list) -> int:
    """(ticker, date, close, adj_close, volume) of finished days, for checking `prices` against. Never merged into it."""
    good = [(source, t, d, number(c), number(a), number(v), run.at) for t, d, c, a, v in rows
            if d < run.today and (number(c) or 0) > 0]
    run.conn.executemany("INSERT INTO ext_prices VALUES (?,?,?,?,?,?,?) ON CONFLICT (source, ticker, date) DO UPDATE SET "
                         "close=excluded.close, adj_close=excluded.adj_close, volume=excluded.volume, "
                         "fetched_at=excluded.fetched_at", good)
    run.conn.commit()
    return len(good)


# --- running ------------------------------------------------------------------------------------------------------------
def settings(cfg: dict | None = None) -> dict:
    if cfg is None:
        from universe import load_config
        cfg = load_config()
    return cfg["external_data"]


def load(conn, names: list, cfg: dict, full: bool = False, web: Web | None = None, today: str | None = None) -> dict:
    """Each source on its own: one that fails is logged and the rest go on. {source: (state, rows, note)}"""
    from external_sources import SOURCES
    init(conn)
    out = {}
    for n in names:
        run = Run(conn, cfg, web, full, today)
        try:
            rows = SOURCES[n](run)
            res = ("ok", rows, "") if rows is not None else ("ok", 0, "")
        except Skipped as e:
            res = ("skipped", 0, str(e))
        except SourceError as e:
            res = ("failed", 0, str(e))
        except Exception as e:                                   # noqa: BLE001 — one source, not the run
            res = ("failed", 0, f"{type(e).__name__} while reading the answer")
            log.debug("details", exc_info=True)
        conn.rollback()
        conn.execute("INSERT OR REPLACE INTO ext_load_log VALUES (?,?,?,?,?)",
                     (n, datetime.now(timezone.utc).isoformat(timespec="microseconds"), *res))
        conn.commit()
        out[n] = res
        log.info(f"{n}: {res[0]}, {res[1]} rows{' — ' + res[2] if res[2] else ''}")
    return out


def broken(conn, nights: int) -> list:
    """Sources whose last `nights` runs all failed. One bad night is the source's; several in a row are ours to fix."""
    out = []
    for (n,) in conn.execute("SELECT DISTINCT source FROM ext_load_log ORDER BY source").fetchall():
        last = [r[0] for r in conn.execute("SELECT state FROM ext_load_log WHERE source=? ORDER BY at DESC LIMIT ?", (n, nights))]
        if len(last) == nights and set(last) == {"failed"}:
            out.append(n)
    return out


def usage(root: Path = ROOT) -> dict:
    """{table: [files that read it]}: what Stage AP still has to connect. The loaders themselves do not count."""
    own = {"external_data.py", "external_sources.py", "data_dictionary.py", "backup.py"}
    files = [p for p in sorted(root.glob("*.py")) if p.name not in own]
    text = {p.name: p.read_text(errors="replace") for p in files}
    return {t: [n for n, s in text.items() if re.search(rf"\b{t}\b", s)] for t in TABLES if t not in ("ext_done", "ext_load_log")}


def main(argv=None) -> int:
    from external_sources import SOURCES
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--probe", action="store_true", help="read each source into memory and report; stores nothing")
    ap.add_argument("--backfill", action="store_true")
    ap.add_argument("--daily", action="store_true")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--usage", action="store_true", help="which modules read each new table")
    ap.add_argument("--source", help="comma-separated; default: all")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    from universe import load_config
    whole = load_config()
    cfg, names = settings(whole), a.source.split(",") if a.source else list(SOURCES)
    unknown = [n for n in names if n not in SOURCES]
    if unknown:
        ap.error(f"unknown source: {', '.join(unknown)}")
    if a.usage:
        for t, f in usage().items():
            print(f"  {t:<16} {', '.join(f) if f else 'NOT USED YET'}")
        return 0
    if a.probe:
        conn = sqlite3.connect(":memory:")
        res = load(conn, [n for n in names if n != "openfigi"], {**cfg, "probe": True})
        for n, (state, rows, note) in res.items():
            print(f"  {n:<16} {state:<8} {rows:>7} rows  {note}")
        return 1 if any(r[0] == "failed" or (r[0] == "ok" and not r[1]) for r in res.values()) else 0
    import storage
    conn = storage.connect(whole["database"]["market_data_path"])
    init(conn)
    if a.backfill or a.daily:
        res = load(conn, names, cfg, full=a.backfill)
        bad = [n for n, r in res.items() if r[0] == "failed"]
        if a.backfill:
            return 1 if bad else 0
        stuck = broken(conn, int(cfg["fail_after_nights"]))
        if stuck:
            log.error(f"failing for {cfg['fail_after_nights']} nights: {', '.join(stuck)}")
        return 1 if stuck else 0
    if a.status:
        for n in names:
            r = conn.execute("SELECT at, state, rows, note FROM ext_load_log WHERE source=? ORDER BY at DESC LIMIT 1", (n,)).fetchone()
            print(f"  {n:<16} " + (f"{r[0][:16]}  {r[1]:<8} {r[2]:>7} rows  {r[3] or ''}" if r else "never run"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
