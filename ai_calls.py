"""
Claude's one-word call, BUY or WAIT, on the buys the slots propose (Stage AR2, docs/AI_CALL_PLAN.md). On paper: it changes no order.

Once each trading day, after the nightly run and before the open, a Claude session prints the cases, answers each one and stores the
answers. A case is a stock or fund a slot's strategy would buy at the next open: its last 30 daily bars as numbers, five facts, its place
in the year's range and its longer trend. An answer cannot be changed or added after the open, and never says what an order should do.

Judged on the closed trades of the paper fund behind the same strategy: the average of the BUY calls less that of the WAIT calls.
The first look is at 100 closed trades; until then the report only counts.

    ./venv/bin/python ai_calls.py --cases                # what to judge today
    ./venv/bin/python ai_calls.py --record answers.json  # [{"symbol": "XYZ", "call": "BUY", "why": "...", "risk": "..."}, ...]
    ./venv/bin/python ai_calls.py --report
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import datetime as dt
import json
import logging
import sqlite3
import sys
from zoneinfo import ZoneInfo

import pandas as pd

import features
import trading_calendar as tc

log = logging.getLogger("ai_calls")
NY = ZoneInfo("America/New_York")
BARS, FIRST_LOOK = 30, 100
PARTS = (("trend", lambda r: r.price_above_sma50 > 0.5 and r.golden_cross > 0.5), ("momentum", lambda r: r.macd_hist > 0),
         ("strength", lambda r: r.adx_14 > 25), ("volume", lambda r: r.vol_ratio > 1.5), ("shorter time frame", lambda r: r.stoch_k > r.stoch_d))


def init(conn) -> None:
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS ai_cases (
            as_of TEXT NOT NULL, strategy_key TEXT NOT NULL, version INTEGER NOT NULL, symbol TEXT NOT NULL, slot_id INTEGER NOT NULL,
            place INTEGER NOT NULL, at TEXT NOT NULL, PRIMARY KEY (as_of, strategy_key, version, symbol));
        CREATE TABLE IF NOT EXISTS ai_calls (
            as_of TEXT NOT NULL, symbol TEXT NOT NULL, call TEXT NOT NULL CHECK (call IN ('BUY','WAIT')), why TEXT NOT NULL,
            risk TEXT NOT NULL, model TEXT NOT NULL, at TEXT NOT NULL, PRIMARY KEY (as_of, symbol));
        CREATE TRIGGER IF NOT EXISTS ai_calls_no_edit BEFORE UPDATE ON ai_calls BEGIN SELECT RAISE(ABORT, 'a call is never edited'); END;
        CREATE TRIGGER IF NOT EXISTS ai_calls_no_delete BEFORE DELETE ON ai_calls BEGIN SELECT RAISE(ABORT, 'a call is never deleted'); END;
    """)
    conn.commit()


def as_of(conn) -> str | None:
    return conn.execute("SELECT MAX(date) FROM prices WHERE ticker='SPY'").fetchone()[0]


def too_late(day: str, now: dt.datetime | None = None) -> bool:
    """The session after `day` has opened: a call made now would know something about it."""
    opens = dt.datetime.combine(dt.date.fromisoformat(str(tc.next_session(dt.date.fromisoformat(day)))[:10]), dt.time(9, 30), NY)
    return (now or dt.datetime.now(NY)) >= opens


def proposals(conn, cfg) -> list:
    """(slot, strategy, version, symbol, place): the first names each slot's strategy would buy next and does not hold."""
    import slot_trader as st
    import slots
    n, out = int((cfg.get("ai_calls") or {}).get("per_slot", 4)), []
    held = {p["symbol"] for p in st.positions_list(conn, "LIVE")}
    for slot, h in sorted(slots.current(conn, cfg).items()):
        g = slots.genome_for(conn, h["strategy_key"], h["version"]) if h else None
        if not g:
            continue
        try:
            names = [t for t in st._signals(conn, cfg, g, slot)[0]["ticker"] if t not in held]
        except Exception as e:                                            # one strategy, not the day's calls
            log.warning(f"slot {slot} {h['strategy_key']}: {type(e).__name__}: {e}")
            continue
        out += [(slot, h["strategy_key"], h["version"], t, i + 1) for i, t in enumerate(names[:n])]
    return out


def case(conn, symbol: str, day: str) -> str | None:
    """One symbol as text: no name of the strategy that wants it, so that the call rests on the numbers."""
    p = pd.read_sql_query("SELECT ticker, date, open, high, low, close, volume FROM prices WHERE ticker=? AND date<=? ORDER BY date DESC LIMIT 420",
                          conn, params=(symbol, day)).iloc[::-1].reset_index(drop=True)
    if len(p) < 215 or p.date.iloc[-1] != day:
        return None
    f = features.compute_features_for_ticker(p)
    if f is None or f.empty or str(f.date.iloc[-1])[:10] != day:
        return None
    r, c = f.iloc[-1], p.close
    m50, m200 = features.sma(c, 50), features.sma(c, 200)
    facts = ", ".join(f"{n} {'yes' if ok(r) else 'no'}" for n, ok in PARTS)
    rows = [f"{b.date[5:]} {b.open:.2f} {b.high:.2f} {b.low:.2f} {b.close:.2f} {b.volume / 1e6:.2f} {b.close / b.open - 1:+.1%} "
            f"{b.high / max(b.open, b.close) - 1:.1%} {min(b.open, b.close) / b.low - 1:.1%}" for b in p.tail(BARS).itertuples()]
    return (f"## {symbol}\n{facts}\n"
            f"{c.iloc[-1] / p.high.tail(252).max() - 1:+.1%} from the 52-week high, {c.iloc[-1] / p.low.tail(252).min() - 1:+.1%} from the low; "
            f"{c.iloc[-1] / m50.iloc[-1] - 1:+.1%} from the 50-day average (which moved {m50.iloc[-1] / m50.iloc[-21] - 1:+.1%} in 20 days), "
            f"{c.iloc[-1] / m200.iloc[-1] - 1:+.1%} from the 200-day ({m200.iloc[-1] / m200.iloc[-21] - 1:+.1%}); ATR {r.atr_14 / c.iloc[-1]:.1%}\n"
            "date open high low close volume(M) body upper-wick lower-wick\n" + "\n".join(rows))


def cases(conn, cfg, want=None) -> str:
    """Today's cases as text, stored so that only they can be answered."""
    init(conn)
    day, at = as_of(conn), dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    if day is None or too_late(day):
        return f"Nothing to judge: the session after {day} has already opened."
    done = {r[0] for r in conn.execute("SELECT symbol FROM ai_calls WHERE as_of=?", (day,))}
    text, limit = {}, int((cfg.get("ai_calls") or {}).get("max_cases", 25))
    for slot, key, ver, sym, place in sorted(want if want is not None else proposals(conn, cfg), key=lambda x: (x[4], x[0])):
        if sym not in text and len(text) < limit:
            text[sym] = None if sym in done else case(conn, sym, day)
        if sym in text and (text[sym] or sym in done):
            conn.execute("INSERT OR IGNORE INTO ai_cases VALUES (?,?,?,?,?,?,?)", (day, key, ver, sym, slot, place, at))
    conn.commit()
    text = [x for x in text.values() if x]
    return f"{len(text)} cases after the close of {day}, to be bought at the next open.\n\n" + "\n\n".join(text)


def record(conn, answers: list, model: str = "claude", now=None) -> dict:
    """Store the answers to today's cases. Refused after the open; a second answer to the same case is ignored."""
    init(conn)
    day = as_of(conn)
    if day is None or too_late(day, now):
        return {"stored": 0, "refused": [f"the session after {day} has already opened"]}
    asked = {r[0] for r in conn.execute("SELECT symbol FROM ai_cases WHERE as_of=?", (day,))}
    n, bad = 0, []
    for a in answers:
        sym, call = str(a.get("symbol", "")).upper(), str(a.get("call", "")).upper()
        why, risk = (" ".join(str(a.get(k) or "").split())[:300] for k in ("why", "risk"))
        if sym not in asked or call not in ("BUY", "WAIT") or not why or not risk:
            bad.append(f"{sym or a}: " + ("not one of today's cases" if sym not in asked else "needs BUY or WAIT, a why and a risk"))
            continue
        n += conn.execute("INSERT OR IGNORE INTO ai_calls VALUES (?,?,?,?,?,?,?)",
                          (day, sym, call, why, risk, model, dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"))).rowcount
    conn.commit()
    return {"stored": n, "refused": bad}


def closed(conn) -> pd.DataFrame:
    """Every called case whose paper trade has closed: one row per strategy and symbol, result in percent."""
    init(conn)
    return pd.read_sql_query("""SELECT c.as_of, c.strategy_key, c.symbol, a.call, t.pnl_pct FROM ai_cases c
        JOIN ai_calls a ON a.as_of=c.as_of AND a.symbol=c.symbol
        JOIN paper_trades t ON 'paper:' || t.run_id = c.strategy_key AND t.ticker=c.symbol AND t.entry_date=c.as_of""", conn)


def report(conn) -> str:
    d = closed(conn)
    calls = dict(conn.execute("SELECT call, COUNT(*) FROM ai_calls GROUP BY call").fetchall())
    days = conn.execute("SELECT COUNT(DISTINCT as_of) FROM ai_calls").fetchone()[0]
    head = f"Claude's calls: {calls.get('BUY', 0)} BUY and {calls.get('WAIT', 0)} WAIT on {days} days; {len(d)} of their trades have closed."
    if len(d) < FIRST_LOOK:
        return f"{head}\nThe first look is at {FIRST_LOOK} closed trades (docs/AI_CALL_PLAN.md). Nothing is judged before that."
    m = d.groupby("call").pnl_pct.agg(["mean", "count"])
    if len(m) < 2:
        return f"{head}\nOnly one kind of call so far: there is nothing to compare."
    return (f"{head}\nBUY {m.loc['BUY', 'mean']:+.2f}% a trade ({m.loc['BUY', 'count']}), WAIT {m.loc['WAIT', 'mean']:+.2f}% ({m.loc['WAIT', 'count']}); "
            f"difference {m.loc['BUY', 'mean'] - m.loc['WAIT', 'mean']:+.2f} points, from {d.as_of.nunique()} separate days.")


def main(argv=None) -> int:
    from universe import load_config
    logging.basicConfig(level=logging.WARNING, format="%(asctime)s %(levelname)s %(message)s")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cases", action="store_true")
    ap.add_argument("--record", metavar="FILE")
    ap.add_argument("--model", default="claude")
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args(argv)
    cfg = load_config()
    conn = sqlite3.connect(cfg["database"]["market_data_path"], timeout=120)
    conn.row_factory = sqlite3.Row
    if a.cases:
        print(cases(conn, cfg))
    if a.record:
        with open(a.record) as fh:
            print(json.dumps(record(conn, json.load(fh), a.model)))
    if a.report:
        print(report(conn))
    return 0


if __name__ == "__main__":
    sys.exit(main())
