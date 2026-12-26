"""
Who joined and left the S&P 500, 400 and 600 and the Nasdaq-100, and who was in the Dow (Stage AQ16). Funds that copy an index must buy
what joins and sell what leaves, whatever the price; the rules in etf_rules.py trade around that, and pick from the Dow once a year.

The changes come from the lists on Wikipedia, read once a night through its API: the day a change took effect, both companies, the
reason, and the day of the announcement (from the press release the entry cites). `held` is our ticker for the company: the same
ticker with prices in the weeks before and a name in common, or else the one company that reported under that very name then. A company
that has since disappeared has no prices here, so `held` is empty and a test misses it: those thrown out of an index and later bankrupt
among them. The S&P 500 list is good from 2007, the 400 from 2012, the 600 only from 2020. The Dow's members stand in
config/index_members.yaml.

    ./venv/bin/python index_members.py --daily      # read the lists again (nightly)
    ./venv/bin/python index_members.py              # what is on file
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import datetime as dt
import html
import logging
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

log = logging.getLogger("index_members")
API = "https://en.wikipedia.org/w/api.php"
PAGES = {"sp500": "Historical components of the S&P 500", "sp400": "List of S&P 400 companies", "sp600": "List of S&P 600 companies",
         "ndx": "Historical components of the Nasdaq-100"}
SIZE = {"sp500": 3, "sp400": 2, "sp600": 1}
DOW, MEMBERS = "Historical components of the Dow Jones Industrial Average", Path(__file__).parent / "config" / "index_members.yaml"
KEEP = 0.95                                              # a list that shrank below this share of what we hold is a damaged page
AHEAD = 60                                               # days an announcement may come before the change
BARS, BEFORE = 20, 60                                    # sessions with a price that a company needs in the days before its change
SMALL = re.compile(r"market.cap|representative", re.I)
GONE = re.compile(r"acqui|merg|bankrupt|chapter 11|taken private|purchased|bought|buyout|spun|spin.?off|delist|liquidat", re.I)
LEGAL = {"inc", "incorporated", "corp", "corporation", "co", "cos", "company", "companies", "the", "plc", "ltd", "limited", "class", "common",
         "stock", "ordinary", "shares", "sa", "nv", "ag", "lp", "llc", "and", "of", "com", "new", "de", "a", "b", "c"}
PLAIN = LEGAL | {"group", "holdings", "holding", "trust", "international", "technologies", "industries", "financial", "energy", "american",
                 "national", "first", "united", "general", "resources", "systems", "health", "pharmaceuticals", "properties", "partners", "global", "bancorp", "services", "city"}
FILED_FROM, FILED_ALL = "2010-07-01", "2011-08-31"       # reports are on file from 2009 for the largest companies, from mid-2011 for all
NAMED = 400                                              # days a name counts after a report under it


def init(conn) -> None:
    conn.execute("CREATE TABLE IF NOT EXISTS index_changes (index_name TEXT, effective TEXT, side TEXT, ticker TEXT, name TEXT, reason TEXT, "
                 "announced TEXT, held TEXT, PRIMARY KEY (index_name, effective, side, ticker)) WITHOUT ROWID")


def page(title: str, get=None) -> str:
    """The source text of one Wikipedia article."""
    if get is None:
        import requests

        import edgar_events
        get = lambda t: requests.get(API, timeout=60, headers={"User-Agent": edgar_events.UA}, params={         # noqa: E731
            "action": "parse", "page": t, "prop": "wikitext", "format": "json", "redirects": 1}).json()
    return get(title).get("parse", {}).get("wikitext", {}).get("*", "")


# --- one list ---------------------------------------------------------------------------------------------------------------
def day(s) -> str | None:
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    for f in ("%B %d, %Y", "%b %d, %Y", "%Y-%m-%d", "%Y%m%d", "%d %B %Y"):
        try:
            return dt.datetime.strptime(s, f).date().isoformat()
        except ValueError:
            pass
    return None


def table(text: str) -> list:
    """The rows of the table called "changes", each a list of (text, what its references say). A cell that spans rows is repeated."""
    named = {}
    for m in re.finditer(r'<ref\s+name\s*=\s*"?([^">/]+?)"?\s*>(.*?)</ref>', text, re.S):
        named.setdefault(m.group(1).strip(), m.group(2))
    i = text.find('id="changes"')
    if i < 0:
        return []
    body = text[i:text.find("\n|}", i)]
    kept = []

    def put(m):                                                      # references aside: they hold the characters that part cells
        n = re.match(r'<ref\s+name\s*=\s*"?([^">/]+?)"?\s*/>', m.group(0))
        kept.append(named.get(n.group(1).strip(), "") if n else m.group(0))
        return f"\x00{len(kept) - 1}\x00"
    body = re.sub(r"<ref[^>]*/>|<ref.*?</ref>", put, body, flags=re.S)
    body = re.sub(r"<!--.*?-->", "", body, flags=re.S)
    while re.search(r"\{\{[^{}]*\}\}", body):
        body = re.sub(r"\{\{[^{}]*\}\}", "", body)
    body = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", body)
    out, over = [], {}
    for r in re.split(r"\n\|-[^\n]*", body)[1:]:
        cells = re.split(r"\n\s*\||\|\|", r)[1:]
        if not cells or re.search(r"\n\s*!", r):
            continue
        row, c = [], 0
        while cells or c in over:
            if c in over:
                cell, n = over.pop(c)
            else:
                raw = cells.pop(0)
                m = re.match(r"((?:\s*[\w-]+\s*=\s*(?:\"[^\"]*\"|'[^']*'|[^\s|]+))+)\s*\|(.*)", raw, re.S)
                span = re.search(r'rowspan\s*=\s*"?(\d+)', m.group(1)) if m else None
                raw, n = (m.group(2) if m else raw), int(span.group(1)) if span else 1
                said = " ".join(kept[int(x)] for x in re.findall("\x00(\\d+)\x00", raw))
                said_not = re.sub("\x00\\d+\x00", "", raw)
                cell = (re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>|'{2,}", " ", said_not))).strip(" |"), said)
            if n > 1:
                over[c] = (cell, n - 1)
            row.append(cell)
            c += 1
        out.append(row)
    return out


def announced(said: str, effective: str) -> str | None:
    """The day of the press release a reference names; unknown when it cannot be right."""
    for s in re.findall(r"/announcements/(\d{8})", said) + re.findall(r"\bdate\s*=\s*([^|}]+)", said):
        d = day(s)
        if d and dt.date.fromisoformat(effective) - dt.timedelta(days=AHEAD) <= dt.date.fromisoformat(d) <= dt.date.fromisoformat(effective):
            return d
    return None


def changes(text: str) -> list:
    """[(effective, side, ticker, name, reason, announced)] of one article."""
    out = []
    for row in table(text):
        if len(row) < 6 or not day(row[0][0]):
            continue
        eff = day(row[0][0])
        known = announced(" ".join(x[1] for x in row), eff)
        for side, k in (("in", 1), ("out", 3)):
            t = re.match(r"[A-Z]{1,5}(-[A-Z])?(?![A-Z])", row[k][0].upper().replace(".", "-"))      # "UAA/UA", "VSCO (now VSXY)"
            if t:
                out.append((eff, side, t.group(0), row[k + 1][0], row[5][0], known))
    return out


# --- which of our stocks that is --------------------------------------------------------------------------------------------
def words(name: str) -> tuple:
    w = re.findall(r"[a-z0-9]+", re.sub(r"[.'’]", "", html.unescape(name or "").split(" - ")[0].lower().replace("&", " and ")))
    return tuple(w[:-1] if len(w) > 1 and w[-1] == "stock" else w)


def core(name: str, plain=PLAIN) -> tuple:
    """The words of a name that tell one company from another; all of its words when there are none."""
    w = words(name)
    return tuple(x for x in w if x not in plain) or w


def alike(a: str, b: str) -> bool:
    """A telling word in common, or one name run together ("Mc Donalds", "McDonald's")."""
    x, y = set(core(a)), set(core(b))
    p, q = "".join(words(a)), "".join(words(b))
    return bool(x & y) or (min(len(p), len(q)) >= 4 and (p.startswith(q) or q.startswith(p)))


class Ours:
    """Our stocks by ticker and by every name they filed under, with the first and last report under it."""

    def __init__(self, conn):
        self.conn, self.names, self.by = conn, {}, {}
        for t, n in conn.execute("SELECT ticker, name FROM symbols WHERE data_quality IS NULL AND security_type IN ('common_stock','adr')").fetchall():
            self.names[t] = [n or ""]
        if conn.execute("SELECT 1 FROM sqlite_master WHERE name='sec_filings'").fetchone():
            for t, n, a, b in conn.execute("SELECT ticker, name, MIN(filed), MAX(filed) FROM sec_filings WHERE ticker IS NOT NULL AND name IS NOT NULL GROUP BY 1, 2"):
                if t in self.names:
                    self.names[t].append(n)
                    self.by.setdefault(core(n, LEGAL), []).append((t, day(a), day(b)))

    def traded(self, t: str, eff: str) -> bool:
        a = str(dt.date.fromisoformat(eff) - dt.timedelta(days=BEFORE))
        return self.conn.execute("SELECT COUNT(*) FROM prices WHERE ticker=? AND date>=? AND date<?", (t, a, eff)).fetchone()[0] >= BARS

    def find(self, ticker: str, name: str, eff: str) -> str | None:
        """The stock with this ticker and a name in common, or else the only one that reported under this very name at the time."""
        if any(alike(name, n) for n in self.names.get(ticker, [])) and self.traded(ticker, eff):
            return ticker
        since = str(dt.date.fromisoformat(max(eff, FILED_FROM)) - dt.timedelta(days=NAMED))
        same = {t for t, a, b in self.by.get(core(name, LEGAL), ()) if a <= max(eff, FILED_ALL) and b >= since}
        same = [t for t in sorted(same) if self.traded(t, eff)]
        return same[0] if len(same) == 1 else None


def store(conn, index: str, rows: list, ours) -> bool:
    """The list as it is now. A page that lost entries is not believed."""
    had = conn.execute("SELECT COUNT(*) FROM index_changes WHERE index_name=?", (index,)).fetchone()[0]
    new = {(index, *r[:3]): (index, *r, ours.find(r[2], r[3], r[0])) for r in rows}
    if len(new) < max(1, KEEP * had):
        log.warning(f"{index}: {len(new)} changes on the page, {had} on file: kept what we have")
        return False
    conn.execute("DELETE FROM index_changes WHERE index_name=?", (index,))
    conn.executemany("INSERT INTO index_changes VALUES (?,?,?,?,?,?,?,?)", new.values())
    conn.commit()
    return True


def daily(conn, get=None) -> int:
    init(conn)
    ours, bad = Ours(conn), 0
    for index, title in PAGES.items():
        rows = changes(page(title, get))
        ok = store(conn, index, rows, ours)
        bad += not ok
        log.info(f"{index}: {len(rows):,} changes, newest {max((r[0] for r in rows), default='-')}")
    listed = [d for d in map(day, re.findall(r"^==\s*([A-Z][a-z]+ \d+, \d{4})\s*==", page(DOW, get), re.M)) if d]
    newest = max(d for d, _ in dow())
    if not listed or max(listed) > newest:
        log.warning(f"the Dow's list names {max(listed, default='nothing')}, config/index_members.yaml ends at {newest}: add the change there")
        bad += 1
    return 1 if bad else 0


# --- what a rule reads ------------------------------------------------------------------------------------------------------
def dow(path=MEMBERS) -> list:
    """[(date, members from that day on)], oldest first."""
    q = yaml.safe_load(Path(path).read_text())["dow"]
    now = set(q["members"])
    out = [(str(q["start"]), frozenset(now))]
    for x in q["changes"]:
        assert set(x["out"]) <= now and not set(x["in"]) & now, f"the Dow's change of {x['date']} does not fit the members before it"
        now = now - set(x["out"]) | set(x["in"])
        out.append((str(x["date"]), frozenset(now)))
    return out


def moves(conn, start: str, end: str) -> pd.DataFrame:
    """Every change between the two dates that is one of our stocks, with where the company went (`to`: up, down, out of all four lists,
    or gone: bought, merged, bankrupt), and the price it stood at before the change as traded then."""
    init(conn)
    q = pd.read_sql_query("SELECT * FROM index_changes WHERE effective>=? AND effective<=? ORDER BY effective, index_name, ticker", conn, params=(start, end))
    came = {(r.ticker, r.effective): r.index_name for r in q[(q["side"] == "in") & q["index_name"].isin(SIZE)].itertuples()}
    to = []
    for r in q.itertuples():
        other = came.get((r.ticker, r.effective)) if r.side == "out" and r.index_name in SIZE else None
        why = r.reason or ""
        to.append(None if r.side == "in" else ("up" if SIZE[other] > SIZE[r.index_name] else "down") if other else
                  "gone" if GONE.search(why) and not SMALL.search(why) else "out")
    q["to"] = to
    return q[q["held"].notna()].reset_index(drop=True)


def movers(*want, side="out"):
    """A `tickers` function for etf_rules: our stocks with such a change between the dates, or soon after them."""
    def names(conn, start, end):
        q = moves(conn, start, str(dt.date.fromisoformat(end[:10]) + dt.timedelta(days=AHEAD)))
        return sorted(set(q.loc[(q["side"] == side) & q["index_name"].isin(want), "held"]))
    return names


def changed(conn, dates, names) -> pd.DataFrame:
    """`moves` between the dates and soon after them, for the rules (`p.more`), with the price as traded just before: before the day a
    company leaves, on the day it was announced to join."""
    import value_metrics
    q = moves(conn, dates[0], str(dt.date.fromisoformat(dates[-1]) + dt.timedelta(days=AHEAD)))
    q = q[q["held"].isin(set(names))].reset_index(drop=True)
    price = []
    for r in q.itertuples():
        upto = min(dates[-1] + "~", r.announced + "~" if r.side == "in" and isinstance(r.announced, str) else r.effective)
        x = conn.execute("SELECT date, close FROM prices WHERE ticker=? AND date<? ORDER BY date DESC LIMIT 1", (r.held, upto)).fetchone()
        price.append(x[1] * value_metrics._split_factor(conn, r.held, x[0]) if x else np.nan)
    return q.assign(price=price)


def dow_tickers(conn, start: str, end: str) -> list:
    m = dow()
    ever = set().union(*(s for (d, s), nxt in zip(m, [*[x[0] for x in m[1:]], "9999"]) if d <= end and nxt > start))
    return sorted(t for t in ever if "." not in t)


def dow_facts(conn, dates, names) -> dict:
    """At the last close of each year: who was in the Dow, the yearly dividend against the price, and the price as traded then."""
    import value_metrics
    last = [d for d, n in zip(dates, [*dates[1:], None]) if (n[:4] if n else _next(d)[:4]) != d[:4]]
    m = dow()
    who = pd.DataFrame(False, index=last, columns=names)
    for d in last:
        now = [s for a, s in m if a <= _next(d)]
        for t in now[-1] if now else ():
            if t in who.columns:
                who.loc[d, t] = True
    paid, price = who.astype(float) * np.nan, who.astype(float) * np.nan
    has = conn.execute("SELECT 1 FROM sqlite_master WHERE name='splits'").fetchone()
    for t in names:
        div = conn.execute("SELECT date, amount, yield, recorded_at FROM dividends WHERE ticker=? AND amount>0 AND yield>0 ORDER BY date", (t,)).fetchall()
        cut = conn.execute("SELECT date, ratio FROM splits WHERE ticker=? AND ratio>0", (t,)).fetchall() if has else []
        for d in last:
            now = conn.execute("SELECT close FROM prices WHERE ticker=? AND date=?", (t, d)).fetchone()
            past = [x for x in div if x[0] <= d][-5:]
            if not now:
                continue
            if not past:                                             # never paid: the close is not marked down for past payments
                later = [x for x in div if x[0] > d]
                price.loc[d, t] = float(np.prod([now[0], *[1 / (1 - x[2]) for x in later]])) * value_metrics._split_factor(conn, t, d)
                continue
            ex, amount, share, noted = past[-1]
            amount /= float(np.prod([r for when, r in cut if when > str(noted)[:10]]))        # stored before a split: in the old, larger shares
            before = conn.execute("SELECT close FROM prices WHERE ticker=? AND date<? ORDER BY date DESC LIMIT 1", (t, ex)).fetchone()
            if not before:
                continue
            raw = amount / share * now[0] / before[0] * (1 - share)
            price.loc[d, t] = raw * value_metrics._split_factor(conn, t, d)
            gap = np.median(np.diff([dt.date.fromisoformat(x[0]).toordinal() for x in past])) if len(past) > 2 else np.nan
            if gap == gap and dt.date.fromisoformat(d).toordinal() - dt.date.fromisoformat(ex).toordinal() <= 1.6 * gap:
                paid.loc[d, t] = amount * max(1, round(365 / gap)) / raw
    return {"in": who, "yield": paid, "price": price}


def _next(d: str) -> str:
    import trading_calendar as tc
    return str(tc.next_session(dt.date.fromisoformat(d)))[:10]


def report(conn) -> str:
    init(conn)
    out = [f"{'list':<8}{'changes':>9}{'from':>12}{'newest':>12}{'announced':>11}{'our stock':>11}"]
    for r in conn.execute("SELECT index_name, COUNT(*), MIN(effective), MAX(effective), SUM(announced IS NOT NULL), SUM(held IS NOT NULL) FROM index_changes "
                          "GROUP BY 1 ORDER BY 1"):
        out.append(f"{r[0]:<8}{r[1]:>9,}{r[2]:>12}{r[3]:>12}{r[4]:>11,}{r[5]:>11,}")
    q = pd.read_sql_query("SELECT * FROM index_changes WHERE side='out'", conn)
    if len(q):
        left = q[~q["reason"].str.contains(GONE, na=False)]
        out.append(f"left a list without being bought: {len(left):,}, of which {left['held'].isna().sum():,} have no prices here")
    return "\n".join(out)


def main(argv=None) -> int:
    import storage
    from universe import load_config
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--daily", action="store_true")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    conn = storage.connect(load_config()["database"]["market_data_path"])
    got = daily(conn) if a.daily else 0
    print(report(conn))
    return got


if __name__ == "__main__":
    sys.exit(main())
