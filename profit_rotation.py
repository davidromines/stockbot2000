"""
The nightly profit rotation (owner 2026-12-08: "I want a system that will always find the next best model and move it
into the real money system").

Every night, after the paper step and the next-open restatement, every paper strategy is checked on its OWN closed
paper trades since `since` (next-open fills, after modelled costs, paper_trades_restated). A model QUALIFIES when it has
at least `min_trades` closed trades on at least `min_days` separate entry days and its mean net return per trade is
above zero over the whole record AND in each half of it (by entry day). Qualifiers are ranked by the date-clustered t of
their daily mean (consistent profit first, not one lucky trade).

The rotation slots (profit_rotation.slots) hold the best qualifiers:
  - a holder that no longer qualifies is released (its positions are sold at the next live pass) and the slot goes to
    the best qualifier not already held;
  - an empty slot is filled the same way;
  - a holder that still qualifies is never swapped for a slightly better model: forced selling on reassignment was the
    project's largest loss (October: 17 of 23 exits, -3.30% each).
At most `max_changes` slots change a night. Every change is recorded in slot_assignments and sent to the owner.
Owner's definition of profitable: net > 0.00% (no benchmark).

    ./venv/bin/python profit_rotation.py            # the leaderboard and what tonight would change (writes nothing)
    ./venv/bin/python profit_rotation.py --apply    # record the changes and notify (daily.sh [9k8])
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import json
import math
import sqlite3
import statistics as st
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import slots
from universe import load_config

VERSION = "v2_next_open"
DEFAULTS = {"enabled": False, "slots": [], "since": "2026-09-28", "min_trades": 30, "min_days": 10, "max_changes": 2}


def settings(cfg: dict) -> dict:
    return {**DEFAULTS, **((cfg or {}).get("profit_rotation") or {})}


def evaluate(conn, cfg) -> dict:
    """run_id -> the record and verdict of every paper fund with closed restated trades since `since`."""
    s = settings(cfg)
    rows = conn.execute("""SELECT r.run_id, r.entry_date, r.net_pct, r.net_usd, p.family, coalesce(p.label, p.name),
                                  p.status FROM paper_trades_restated r JOIN paper_runs p ON p.run_id = r.run_id
                           WHERE r.version=? AND r.entry_date >= ?""", (VERSION, s["since"])).fetchall()
    by = defaultdict(list)
    meta = {}
    for rid, d, pct, usd, fam, name, status in rows:
        by[rid].append((d, float(pct), float(usd or 0)))
        meta[rid] = (fam, name, status)
    out = {}
    for rid, v in by.items():
        days = sorted({d for d, _, _ in v})
        mean = st.mean(p for _, p, _ in v)
        mid = days[len(days) // 2]
        h1 = [p for d, p, _ in v if d < mid]
        h2 = [p for d, p, _ in v if d >= mid]
        daily = defaultdict(list)
        for d, p, _ in v:
            daily[d].append(p)
        dm = [st.mean(x) for x in daily.values()]
        t = (st.mean(dm) / (st.stdev(dm) / math.sqrt(len(dm)))) if len(dm) > 2 and st.stdev(dm) > 0 else 0.0
        q = (meta[rid][2] == "open" and len(v) >= s["min_trades"] and len(days) >= s["min_days"] and mean > 0
             and bool(h1) and bool(h2) and st.mean(h1) > 0 and st.mean(h2) > 0)
        why = ("qualifies" if q else
               "fund closed" if meta[rid][2] != "open" else
               f"{len(v)} trades (needs {s['min_trades']})" if len(v) < s["min_trades"] else
               f"{len(days)} days (needs {s['min_days']})" if len(days) < s["min_days"] else
               f"mean {mean:+.2f}% per trade" if mean <= 0 else "a half of its record is not above zero")
        nm = str(meta[rid][1] or rid)
        out[rid] = {"key": f"paper:{rid}", "name": nm.split(":")[0] if nm.startswith("Lab ") else nm[:40],
                    "family": meta[rid][0], "trades": len(v), "days": len(days), "mean": mean,
                    "h1": st.mean(h1) if h1 else None, "h2": st.mean(h2) if h2 else None, "t": t,
                    "usd": sum(u for _, _, u in v), "qualifies": q, "why": why}
    return out


def _version(conn, key: str) -> int:
    r = conn.execute("SELECT MIN(version) FROM league_strategies WHERE strategy_key=?", (key,)).fetchone()
    return int(r[0]) if r and r[0] is not None else 1


def plan(conn, cfg) -> dict:
    """{"keep": [(slot, key)], "release": [(slot, key, why)], "assign": [(slot, key, why, row)], "board": [...]}."""
    s = settings(cfg)
    ev = evaluate(conn, cfg)
    board = sorted((r for r in ev.values() if r["qualifies"]), key=lambda r: -r["t"])
    held = slots.current(conn, cfg)
    rot = sorted(slots.rotation_slots(cfg))
    keep, release, assign = [], [], []
    holding = set()
    for sl in rot:
        h = held.get(sl)
        if not h:
            continue
        r = ev.get(str(h["strategy_key"]).split(":", 1)[-1]) if str(h["strategy_key"]).startswith("paper:") else None
        if r is not None and r["qualifies"]:
            keep.append((sl, h["strategy_key"]))
            holding.add(h["strategy_key"])
        else:
            release.append((sl, h["strategy_key"], f"profit rotation: {r['why'] if r else 'no paper record'}"))
    release = release[:s["max_changes"]]
    released = {sl for sl, _, _ in release}
    keep += [(sl, held[sl]["strategy_key"]) for sl in rot if held.get(sl) and sl not in released
             and (sl, held[sl]["strategy_key"]) not in keep]
    holding |= {k for _, k in keep}
    free = [sl for sl in rot if not held.get(sl) or sl in released]
    pool = [r for r in board if r["key"] not in holding]
    for sl in free:                          # every free slot is filled; only RELEASES are limited per night
        if not pool:
            break
        r = pool.pop(0)
        assign.append((sl, r["key"], f"profit rotation: {r['name']} — {r['trades']} trades on {r['days']} days, "
                                     f"{r['mean']:+.2f}% per trade, both halves above zero", r))
    return {"keep": keep, "release": release, "assign": assign, "board": board, "evaluated": len(ev)}


def apply(conn, cfg, send=None) -> dict:
    p = plan(conn, cfg)
    at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    cap = float(slots.settings(cfg)["capital_per_slot"])
    for sl, key, why in p["release"]:
        conn.execute("INSERT INTO slot_assignments (at, slot_id, action, strategy_key, version, capital_usd, mode, reason) "
                     "VALUES (?,?,?,?,?,?,?,?)", (at, sl, "RELEASE", key, _version(conn, key), None, "LIVE", why))
    for sl, key, why, r in p["assign"]:
        ev = {k: r[k] for k in ("trades", "days", "mean", "h1", "h2", "t", "usd")}
        conn.execute("INSERT INTO slot_assignments (at, slot_id, action, strategy_key, version, capital_usd, mode, reason, "
                     "evidence) VALUES (?,?,?,?,?,?,?,?,?)",
                     (at, sl, "ASSIGN", key, _version(conn, key), cap, "LIVE", why, json.dumps({"rotation": ev})))
    conn.commit()
    if p["release"] or p["assign"]:
        lines = [f"slot {sl}: {key} out ({why.replace('profit rotation: ', '')})" for sl, key, why in p["release"]]
        lines += [f"slot {sl}: in {r['name']} ({r['trades']} trades, {r['mean']:+.2f}%/trade)" for sl, _, _, r in p["assign"]]
        if send is None:
            import notify
            send = lambda body: notify.notify("Stockbot2000: profit rotation", body)   # noqa: E731
        try:
            send("\n".join(lines))
        except Exception:                                    # noqa: BLE001 — the record is written; a failed alert is logged
            print("profit rotation: notification failed")
    return p


def render(p: dict, cfg) -> str:
    s = settings(cfg)
    L = [f"PROFIT ROTATION — slots {s['slots']} (own closed paper trades since {s['since']}, after costs; qualifies: "
         f">= {s['min_trades']} trades on >= {s['min_days']} days, above zero overall and in both halves)",
         f"  {p['evaluated']} paper strategies checked; {len(p['board'])} qualify"]
    L += [f"  keep   slot {sl}: {k}" for sl, k in p["keep"]]
    L += [f"  OUT    slot {sl}: {k} — {w}" for sl, k, w in p["release"]]
    L += [f"  IN     slot {sl}: {k} — {w}" for sl, k, w, _ in p["assign"]]
    L.append("  next best (qualifying, ranked by consistency):")
    held = {k for _, k in p["keep"]} | {k for _, k, _, _ in p["assign"]}
    for r in p["board"][:15]:
        L.append(f"    {'*' if r['key'] in held else ' '} {r['name'][:28]:<28} t {r['t']:+5.2f}  {r['mean']:+6.2f}%/trade  "
                 f"{r['trades']:>4} trades  {r['days']:>3} days  halves {r['h1']:+.2f}/{r['h2']:+.2f}")
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args(argv)
    cfg = load_config()
    if not settings(cfg)["enabled"]:
        print("profit rotation is off (config.yaml profit_rotation.enabled)")
        return 0
    conn = sqlite3.connect(cfg["database"]["market_data_path"], timeout=120)
    conn.row_factory = sqlite3.Row
    p = apply(conn, cfg) if a.apply else plan(conn, cfg)
    text = render(p, cfg)
    print(text)
    Path("data/profit_rotation.txt").write_text(text + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
