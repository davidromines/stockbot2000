"""
Real-money report for the owner-pinned strategies (owner 2026-12-08: "track all trades and create the report on friday
market close"; funding goes up if they are profitable, i.e. net > 0.00%).

Every number comes from the LIVE trade record (slot_trades: actual Robinhood fills) since the pins took effect, with
each open position marked at its last live 5-minute mark (slot_marks) and the account value from Robinhood's own
figure (trader_runs). Per strategy: closed trades, winners, realised dollars, open positions, unrealised dollars, net
dollars and net % of the slot's capital; then every trade, buy and sell, with its reason. No benchmark comparisons.

    ./venv/bin/python lab_live_report.py                 # print and write reports/lab_live_<date>.md
    ./venv/bin/python lab_live_report.py --send          # also send the summary to Telegram (cron: Fridays 21:20 UTC)
    ./venv/bin/python lab_live_report.py --since 2026-12-08
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

import slots
from universe import load_config

START = "2026-12-08"          # the day the five Lab strategies and the Nasdaq slot were pinned to real money


def trades(conn, keys: set, since: str) -> list:
    """OPEN/CLOSE pairs (by slot and symbol) for `keys` in LIVE since `since`; an unmatched OPEN is open."""
    rows = conn.execute("SELECT id, at, slot_id, strategy_key, symbol, action, quantity, price, reason FROM slot_trades "
                        "WHERE mode='LIVE' AND at >= ? ORDER BY id", (since,)).fetchall()
    opens, out = {}, []
    for r in rows:
        k = (r[2], r[4])
        if r[5] == "OPEN" and r[3] in keys:
            opens[k] = r
        elif r[5] == "CLOSE" and k in opens:
            o = opens.pop(k)
            out.append({"key": o[3], "slot": o[2], "symbol": o[4], "qty": o[6], "buy_at": o[1], "buy": o[7],
                        "sell_at": r[1], "sell": r[7], "reason": r[8], "usd": o[6] * (r[7] - o[7]), "open": False})
    for o in opens.values():
        m = conn.execute("SELECT price, at FROM slot_marks WHERE mode='LIVE' AND slot_id=? AND symbol=? AND at >= ? "
                         "AND price IS NOT NULL ORDER BY id DESC LIMIT 1", (o[2], o[4], o[1])).fetchone()
        px = m[0] if m else o[7]
        out.append({"key": o[3], "slot": o[2], "symbol": o[4], "qty": o[6], "buy_at": o[1], "buy": o[7],
                    "sell_at": m[1] if m else None, "sell": px, "reason": "open (last live mark)", "open": True,
                    "usd": o[6] * (px - o[7])})
    return out


def account(conn, since: str) -> tuple:
    first = conn.execute("SELECT equity FROM trader_runs WHERE mode='LIVE' AND equity IS NOT NULL AND at < ? "
                         "ORDER BY id DESC LIMIT 1", (since,)).fetchone()
    last = conn.execute("SELECT equity, at FROM trader_runs WHERE mode='LIVE' AND equity IS NOT NULL ORDER BY id DESC "
                        "LIMIT 1").fetchone()
    return (first[0] if first else None), (last[0] if last else None), (last[1] if last else None)


def build(conn, cfg, since: str = START) -> dict:
    # Every strategy that held an owner slot (pinned or profit rotation) since `since`: the current holders plus any the
    # rotation replaced, each reported on the slot it last held.
    owned = sorted(slots.owner_slots(cfg))
    held = {sl: h["strategy_key"] for sl, h in slots.current(conn, cfg).items() if h and sl in owned}
    for sl, key in conn.execute("SELECT slot_id, strategy_key FROM slot_assignments WHERE action='ASSIGN' AND at >= ? "
                                "ORDER BY id", (since,)).fetchall():
        if sl in owned and key not in held.values():
            held[f"{sl}*"] = key
    names = {k: (conn.execute("SELECT name FROM league_strategies WHERE strategy_key=? ORDER BY version LIMIT 1",
                              (k,)).fetchone() or [k])[0] for k in held.values()}
    cap = float(slots.settings(cfg)["capital_per_slot"])
    rows = trades(conn, set(held.values()), since)
    per = []
    for slot, key in sorted(held.items(), key=lambda x: (int(str(x[0]).rstrip("*")), str(x[0]))):
        t = [x for x in rows if x["key"] == key]
        closed = [x for x in t if not x["open"]]
        real = sum(x["usd"] for x in closed)
        unreal = sum(x["usd"] for x in t if x["open"])
        nm = str(names[key]); nm = nm.split(":")[0] if nm.startswith("Lab ") else nm      # "Lab 94f5c5", not its rule text
        per.append({"slot": slot, "key": key, "name": nm[:40], "closed": len(closed),
                    "winners": sum(1 for x in closed if x["usd"] > 0), "realised": real,
                    "open": sum(1 for x in t if x["open"]), "unrealised": unreal, "net": real + unreal,
                    "net_pct": (real + unreal) / cap * 100})
    a0, a1, at = account(conn, since)
    return {"since": since, "per": per, "trades": rows, "account": (a0, a1, at), "cap": cap}


def render(r: dict) -> str:
    a0, a1, at = r["account"]
    day = datetime.now(timezone.utc).date().isoformat()
    L = [f"# Real-money report — the pinned strategies, {r['since']} to {day}", ""]
    if a0 is not None and a1 is not None:
        L.append(f"Account (Robinhood's figure): ${a0:.2f} before -> ${a1:.2f} at {at[:16]} UTC ({a1 - a0:+.2f}).")
    L += ["", f"| slot | strategy | closed | winners | realised | open | unrealised | net | net % of ${r['cap']:.2f} |",
          "|---:|---|---:|---:|---:|---:|---:|---:|---:|"]
    for p in r["per"]:
        L.append(f"| {p['slot']} | {p['name']} | {p['closed']} | {p['winners']} | {p['realised']:+.2f} | {p['open']} | "
                 f"{p['unrealised']:+.2f} | **{p['net']:+.2f}** | {p['net_pct']:+.1f}% |")
    prof = [p for p in r["per"] if p["net"] > 0]
    L += ["", f"Profitable (net > $0.00): {len(prof)} of {len(r['per'])}"
              + (": " + ", ".join(p["name"] for p in prof) if prof else ""), "", "## Every trade", "",
          "| slot | symbol | bought (UTC) | buy | sold / marked (UTC) | sell | $ | reason |", "|---:|---|---|---:|---|---:|---:|---|"]
    for x in sorted(r["trades"], key=lambda x: x["buy_at"]):
        L.append(f"| {x['slot']} | {x['symbol']} | {x['buy_at'][:16]} | {x['buy']:.2f} | {(x['sell_at'] or '')[:16]} | "
                 f"{x['sell']:.2f} | {x['usd']:+.2f} | {x['reason'][:50]} |")
    if not r["trades"]:
        L.append("| | no trades yet | | | | | | |")
    return "\n".join(L)


def summary(r: dict) -> str:
    a0, a1, _ = r["account"]
    lines = [f"Pinned strategies, real money since {r['since']}:"]
    for p in r["per"]:
        lines.append(f"slot {p['slot']} {p['name'][:24]}: {p['net']:+.2f} ({p['closed']} closed, {p['open']} open)")
    if a0 is not None and a1 is not None:
        lines.append(f"Account: ${a0:.2f} -> ${a1:.2f} ({a1 - a0:+.2f})")
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--since", default=START)
    ap.add_argument("--send", action="store_true")
    a = ap.parse_args(argv)
    cfg = load_config()
    conn = sqlite3.connect(f"file:{cfg['database']['market_data_path']}?mode=ro", uri=True)
    r = build(conn, cfg, a.since)
    text = render(r)
    print(text)
    out = Path(f"reports/lab_live_{datetime.now(timezone.utc).date().isoformat()}.md")
    out.write_text(text + "\n")
    if a.send:
        import notify
        notify.notify("Stockbot2000: real-money report", summary(r) + f"\nFull report: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
