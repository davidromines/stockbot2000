"""
The two messages the owner gets: a daily and a weekly profit and loss report (Stage AH, 2026-12-24).

    day / week   the last account reading of the period minus the last one before it (live_equity)
    running      the latest reading minus the first one (2026-09-24)
    positions    daily: since bought; weekly: this week's change (live_pnl, marked at that day's last reading)

Position lines do not add up to the day's number: stocks sold that day are in the total, not in the list.

Money moved in or out is not profit. The account value is compared with the trade ledger at every session, and a jump the
trades do not explain (over cash_move_usd and cash_move_pct of the account) is taken out of the P&L and shown on its own
line. Smaller gaps are late marks and count as P&L.

--due is the cron entry, every 15 minutes: from send_at Pacific it sends the last session's report, and from Saturday the
finished week's, once each. A failed send is tried again on the next run; a holiday has no session, so no message.

    ./venv/bin/python pnl_report.py --daily [--day 2026-12-24]        # print
    ./venv/bin/python pnl_report.py --weekly --send                   # print and send a copy now
    ./venv/bin/python pnl_report.py --due
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import datetime as dt
import sqlite3
import sys
from zoneinfo import ZoneInfo

import live_pnl
import notify
import trading_calendar as tc
from universe import load_config


def readings(conn, cfg: dict, day: dt.date, mode: str = "LIVE") -> list:
    """The last account reading of each session up to `day`, oldest first: {day, at, equity, cash}, `cash` being the
    money that moved in or out since the reading before. Item 0 is the account's first reading, with day None."""
    c = cfg.get("pnl_report") or {}
    usd, pct = float(c.get("cash_move_usd", 5.0)), float(c.get("cash_move_pct", 3.0))
    rows = conn.execute("SELECT at, session, equity FROM live_equity ORDER BY at").fetchall()
    if not rows:
        return []
    last = {}
    for at, session, equity in rows:
        d = dt.date.fromisoformat(session)
        if d <= day and tc.is_session(d):          # weekend readings exist; they belong to no session
            last[d] = (at, float(equity))
    marks, tape = {}, conn.execute("SELECT at, slot_id, symbol, price FROM slot_marks WHERE mode=? AND price IS NOT NULL "
                                   "ORDER BY at, id", (mode,)).fetchall()
    out, i, before = [], 0, None
    for d, at, equity in [(None, rows[0][0], float(rows[0][2]))] + [(d, *last[d]) for d in sorted(last)]:
        while i < len(tape) and tape[i][0] <= at:
            marks[(tape[i][1], tape[i][2])] = float(tape[i][3])
            i += 1
        r = live_pnl.compute(conn, cfg, mode, until=at, marks=marks)
        unexplained = equity - r["closed_total"]["net"] - (r["open_gross"] or 0.0)
        jump = 0.0 if before is None else unexplained - before
        if abs(jump) <= max(usd, equity * pct / 100):
            jump = 0.0
        elif abs(jump - round(jump)) <= 0.10:      # transfers are whole dollars; the cents are late marks
            jump = float(round(jump))
        out.append({"day": d, "at": at, "equity": equity, "cash": round(jump, 2)})
        before = unexplained
    return out


def _positions(conn, cfg, end_at: str, start_at: str | None, mode: str) -> list:
    """[(symbol, P&L or None)] of what is held at `end_at`, best first: since bought, or since `start_at` when given.
    One line per symbol, whichever slots hold it; None when a part of it has no price."""
    held = live_pnl.compute(conn, cfg, mode, until=end_at)["open"]
    was = {}
    if start_at:
        was = {(p["slot"], p["symbol"], p["opened"]): p["gross"]
               for p in live_pnl.compute(conn, cfg, mode, until=start_at)["open"]}
    out = {}
    for p in held:
        prior = was.get((p["slot"], p["symbol"], p["opened"]), 0.0)
        g = None if p["gross"] is None or prior is None else p["gross"] - prior
        have = out.get(p["symbol"], 0.0)
        out[p["symbol"]] = None if g is None or have is None else have + g
    return sorted(out.items(), key=lambda x: (x[1] is None, -(x[1] or 0.0), x[0]))


def build(conn, cfg: dict, kind: str, day: dt.date, mode: str = "LIVE") -> dict:
    """The numbers of one report: `kind` daily for the session `day`, weekly for the week `day` falls in."""
    first = day
    if kind == "weekly":
        first = day - dt.timedelta(days=day.weekday())
        day = first + dt.timedelta(days=4)
    r = readings(conn, cfg, day, mode)
    out = {"kind": kind, "first": first, "last": day, "pnl": None}
    if not r:
        return {**out, "running": None, "positions": []}
    base = [x for x in r if x["day"] is None or x["day"] < first][-1]
    span = [x for x in r if x["day"] and x["day"] >= first]
    end = r[-1]
    out.update(since=dt.date.fromisoformat(r[0]["at"][:10]), as_of=end["day"],
               running=end["equity"] - r[0]["equity"] - sum(x["cash"] for x in r),
               running_cash=sum(x["cash"] for x in r))
    if span and (kind == "weekly" or end["day"] == day):
        cash = sum(x["cash"] for x in span)
        out.update(pnl=end["equity"] - base["equity"] - cash, cash=cash, last=end["day"],
                   # sessions with no reading in between are part of this number, so the label covers them
                   first=tc.next_session(base["day"]) if base["day"] else first)
    out["positions"] = _positions(conn, cfg, end["at"], base["at"] if kind == "weekly" else None, mode)
    return out


def money(x: float) -> str:
    x = round(x, 2) + 0.0
    return f"{'-' if x < 0 else '+'}${abs(x):,.2f}"


def _dot(x: float) -> str:
    x = round(x, 2)
    return notify.BUY_DOT if x > 0 else notify.SELL_DOT if x < 0 else notify.FLAT_DOT


def _date(d: dt.date, weekday: bool = False) -> str:
    return f"{d:%a} {d:%b} {d.day}" if weekday else f"{d:%b} {d.day}"


def render(r: dict) -> str:
    weekly = r["kind"] == "weekly"
    label = _date(r["first"], True) if r["first"] == r["last"] else f"{_date(r['first'])} - {_date(r['last'])}"
    out = ["WEEKLY P&L" if weekly else "DAILY P&L"]
    if r["pnl"] is None:
        out.append(f"{label}: no account reading")
    else:
        out.append(f"{_dot(r['pnl'])} {label}: {money(r['pnl'])}")
        if r["cash"]:
            out.append(f"Money {'added' if r['cash'] > 0 else 'taken out'}: ${abs(r['cash']):,.2f} (not counted as P&L)")
    if r["running"] is None:
        return "\n\n".join(out)
    late = "" if r["pnl"] is not None or not r["as_of"] else f" (as of {_date(r['as_of'])})"
    out.append(f"{_dot(r['running'])} Since {_date(r['since'])}: {money(r['running'])}{late}")
    if r["positions"]:
        out.append("\n".join([f"Positions ({'this week' if weekly else 'since bought'})"] +
                             [f"{notify.FLAT_DOT} {s} no price" if g is None else f"{_dot(g)} {s} {money(g)}"
                              for s, g in r["positions"]]))
    else:
        out.append("No open positions")
    return "\n\n".join(out)


def due(now: dt.datetime, cfg: dict) -> list:
    """[(kind, day)] whose sending time has come by `now`, sent or not: the last session before today, and the last
    week that ended with a session in it. `day` is the last session of the period."""
    c = cfg.get("pnl_report") or {}
    local = now.astimezone(ZoneInfo(c.get("timezone", "America/Los_Angeles")))
    today = local.date()
    if local.time() < dt.time.fromisoformat(c.get("send_at", "06:00")):
        today -= dt.timedelta(days=1)
    saturday = today - dt.timedelta(days=(today.weekday() - 5) % 7)
    return [("daily", tc.prev_session(today)), ("weekly", tc.prev_session(saturday))]


def send_due(conn, cfg: dict, now: dt.datetime | None = None) -> int:
    """Send what is due and not sent yet. Returns how many sends failed."""
    failed = 0
    for kind, day in due(now or dt.datetime.now(dt.timezone.utc), cfg):
        key = f"{kind} {day}"
        if notify.was_sent(key):
            continue
        ok = notify.send(render(build(conn, cfg, kind, day)))
        if ok:
            notify.mark_sent(key)
        failed += not ok
        print(f"{dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M}Z {key}: {'sent' if ok else 'NOT SENT, will retry'}")
    return failed


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    what = ap.add_mutually_exclusive_group(required=True)
    what.add_argument("--daily", action="store_true")
    what.add_argument("--weekly", action="store_true")
    what.add_argument("--due", action="store_true", help="send what is due and not sent yet (cron)")
    ap.add_argument("--day", type=dt.date.fromisoformat, help="default: the last report due")
    ap.add_argument("--send", action="store_true", help="also send it now; does not count as the scheduled one")
    ap.add_argument("--db")
    a = ap.parse_args(argv)
    cfg = load_config()
    conn = sqlite3.connect(f"file:{a.db or cfg['database']['market_data_path']}?mode=ro", uri=True, timeout=30)
    if a.due:
        return 1 if send_due(conn, cfg) else 0
    kind = "weekly" if a.weekly else "daily"
    text = render(build(conn, cfg, kind, a.day or dict(due(dt.datetime.now(dt.timezone.utc), cfg))[kind]))
    print(text)
    return 0 if not a.send or notify.send(text) else 1


if __name__ == "__main__":
    sys.exit(main())
