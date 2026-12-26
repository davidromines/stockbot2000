"""
Stage AG3/AG4 — the stress battery beside every slot decision (plan: docs/STRESS_BATTERY_PLAN.md).

Since the owner directive of 2026-12-26 (Stage AQ) the battery RANKS and does not bar: under profit_rotation.rule
`contenders` a PASS adds a check to a strategy's place in the list and a FAIL takes one away (contenders.judge), and this
module tests the best-placed contenders that have no verdict yet. `block_newcomers` (owner 2026-12-24) is off; while it is
on, the older rules give a slot only to a strategy whose newest battery is a PASS (profit_rotation.battery_block).

Every night, after the rotation has acted, this tests what has no verdict yet and records what the battery says about each
strategy the decision touched. It changes no slot itself.

    decision    who                                                            the battery would
    pinned      the holder of a slot the owner pinned                          keep it / flag it
    kept        a rotation holder that stays                                   keep it / flag it
    assigned    a strategy the rotation put in a slot tonight                  allow it / refuse it
    qualifies   clears the rotation's rule but holds no slot                   allow it / refuse it
    next        rule contenders: the best-placed contenders without a verdict   allow it / refuse it
                (`next_in_line`); the older rules: the closest behind the bar,
                enough dates, above zero in both halves, ranked by t
    released    left a slot tonight                                            (recorded only)

A strategy version is tested once, the first night it appears, at most `max_tests` a night (about six minutes for the
first and seconds for each one more: they share the price panels). Until then its verdict is "wait": it cannot enter.
Testing the next in line first means a newcomer usually has its verdict on the night it
qualifies. The sealed window stays sealed: a genome without its one look at 2023+ is tested to 2022-12-31.

    ./run_bounded.sh ./venv/bin/python stress_gate.py            # test the untested, record tonight (daily.sh [9k9])
    ./venv/bin/python stress_gate.py --report                    # the nights so far, and each strategy's paper record since
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import json
import logging
import sqlite3
import sys
from datetime import datetime, timezone

import profit_rotation as pr
import slots
import stress_battery as sb
from universe import load_config

DEFAULTS = {"block_newcomers": False, "next_in_line": 5, "max_tests": 6, "nights": 20}
HOLDERS = ("pinned", "kept")
log = logging.getLogger("stress_gate")


def settings(cfg: dict) -> dict:
    return {**DEFAULTS, **((cfg or {}).get("stress_gate") or {})}


def init(conn) -> None:
    conn.execute("""CREATE TABLE IF NOT EXISTS stress_gate_shadow (
        as_of TEXT NOT NULL, strategy_key TEXT NOT NULL, version INTEGER NOT NULL, slot INTEGER, decision TEXT NOT NULL,
        verdict TEXT, failures TEXT, tested_at TEXT, would TEXT, PRIMARY KEY (as_of, strategy_key, version))""")
    conn.commit()


def decisions(conn, cfg, as_of: str) -> list:
    """[(slot or None, key, version, decision)], holders first: everything tonight's decision touched."""
    rot, held = slots.rotation_slots(cfg), {sl: h for sl, h in slots.current(conn, cfg).items() if h}
    tonight = conn.execute("SELECT slot_id, action, strategy_key, version FROM slot_assignments WHERE substr(at, 1, 10)=? "
                           "ORDER BY id", (as_of,)).fetchall()
    new = {(sl, key) for sl, action, key, _ in tonight if action == "ASSIGN"}
    out = [(sl, h["strategy_key"], int(h["version"] or 1), "pinned" if sl not in rot else
            "assigned" if (sl, h["strategy_key"]) in new else "kept") for sl, h in sorted(held.items())]
    out.sort(key=lambda x: x[3] == "assigned")
    seen = {k for _, k, _, _ in out}
    if pr.settings(cfg).get("rule") == "contenders":
        out += [(None, key, ver, "next") for key, ver in _untested_contenders(conn, seen)[:settings(cfg)["next_in_line"]]]
    else:
        out += _behind_the_bar(conn, cfg, seen)
    seen = {k for _, k, _, _ in out}
    for sl, action, key, ver in tonight:
        if action == "RELEASE" and key not in seen:
            seen.add(key)
            out.append((sl, key, int(ver or 1), "released"))
    return out


def _untested_contenders(conn, seen: set) -> list:
    """The stored contender list's strategies without a battery verdict, best first. One that three nights could not test
    is passed over, so it cannot hold up the queue."""
    import contenders
    if not contenders.stored(conn, 1):
        return []
    stuck = {r[0] for r in conn.execute("SELECT strategy_key FROM stress_gate_shadow WHERE verdict IS NULL AND decision='next' "
                                        "GROUP BY 1 HAVING COUNT(DISTINCT as_of) >= 3")}
    return [(k, int(v)) for k, v in conn.execute(
        "SELECT strategy_key, version FROM contenders WHERE as_of=(SELECT MAX(as_of) FROM contenders) AND rank IS NOT NULL "
        "AND battery IS NULL ORDER BY rank").fetchall() if k not in seen | stuck and verdict(conn, k, int(v))[0] is None]


def _behind_the_bar(conn, cfg, seen: set) -> list:
    """The older rules' candidates: who qualifies without a slot, and who is closest behind."""
    out = []
    ranked = sorted((r for r in pr.honest(conn, cfg).values() if r["key"] not in seen), key=lambda r: -r["t"])
    need = pr._honest_cfg(cfg)["min_dates"]
    close = [r for r in ranked if not r["qualifies"] and r["dates"] >= need and r["mean"] > 0
             and (r["h1"] or 0) > 0 and (r["h2"] or 0) > 0]
    for what, rows in (("qualifies", [r for r in ranked if r["qualifies"]]),
                       ("next", close[:settings(cfg)["next_in_line"]])):
        out += [(None, r["key"], pr._version(conn, r["key"]), what) for r in rows]
    return out


def verdict(conn, key: str, version: int) -> tuple:
    """(verdict, failures, tested_at) of the newest stored battery, or Nones."""
    r = conn.execute("SELECT detail, run_at FROM stress_battery WHERE strategy_key=? AND version=? AND test='verdict' "
                     "ORDER BY run_at DESC LIMIT 1", (key, version)).fetchone()
    if not r:
        return None, None, None
    d = json.loads(r[0])
    return d["verdict"], ", ".join(d["failures"]), r[1]


def would(decision: str, v: str | None) -> str | None:
    if decision == "released":
        return None
    if v is None:
        return "wait"
    return ("keep" if v == "PASS" else "flag") if decision in HOLDERS else ("allow" if v == "PASS" else "refuse")


def record(conn, cfg, as_of: str | None = None, test=sb.run) -> list:
    """Test what has no verdict yet, then write one row per strategy for tonight. Returns the rows."""
    as_of = as_of or datetime.now(timezone.utc).date().isoformat()
    sb.init(conn)
    init(conn)
    ds = decisions(conn, cfg, as_of)
    todo = [d for d in ds if d[3] != "released" and not d[1].startswith("intraday:") and verdict(conn, d[1], d[2])[0] is None]
    todo = todo[:settings(cfg)["max_tests"]]
    failed = None
    if todo:
        try:
            test(conn, cfg, [sb.sleeve(conn, str(sl or what), key, ver) for sl, key, ver, what in todo])
        except Exception as e:                               # noqa: BLE001 — the decisions are recorded, then it is raised
            failed = e
    rows = []
    for sl, key, ver, what in ds:
        v, why, at = verdict(conn, key, ver)
        rows.append((as_of, key, ver, sl, what, v, why, at, would(what, v)))
    conn.execute("DELETE FROM stress_gate_shadow WHERE as_of=?", (as_of,))      # a rerun replaces its own night
    conn.executemany("INSERT INTO stress_gate_shadow VALUES (?,?,?,?,?,?,?,?,?)", rows)
    conn.commit()
    if failed:
        raise failed
    return rows


def queue(conn, cfg, n: int, test=sb.run) -> list:
    """Test the best-placed `n` contenders that have no verdict, between the nights (research_loop.py). No night is recorded."""
    sb.init(conn)
    init(conn)
    todo = [sb.sleeve(conn, "contender", k, v) for k, v in _untested_contenders(conn, set())[:n]]
    if not todo:
        return []
    try:
        return test(conn, cfg, todo)
    except Exception as e:                                   # noqa: BLE001 — one bad strategy must not hold up the rest
        log.warning(f"batch failed, one at a time: {type(e).__name__}: {e}")
    out = []
    for s in todo:
        try:
            out += test(conn, cfg, [s])
        except Exception as e:                               # noqa: BLE001
            log.warning(f"{s['key']}: {type(e).__name__}: {e}")
    return out


def _title(cfg) -> str:
    return "STRESS GATE (" + ("newcomers need a pass; holders only recorded)" if settings(cfg)["block_newcomers"] else
                              "a pass or a fail moves a strategy up or down the contender list; it bars none)"
                              if pr.settings(cfg).get("rule") == "contenders" else "shadow; changes nothing)")


def render(rows: list, nights: int, cfg: dict) -> str:
    L = [f"{_title(cfg)} — night {nights} of {settings(cfg)['nights']}"]
    for _, key, ver, sl, what, v, why, at, w in rows:
        L.append(f"  {f'slot {sl}' if sl else '':<7}{what:<10}{key} v{ver}: "
                 + ("not tested yet" if v is None else v + (f" ({why})" if why else "") + f", tested {at[:10]}")
                 + (f" -> {w}" if w else ""))
    return "\n".join(L)


def report(conn, cfg) -> str:
    """The nights so far; and for each strategy, its paper trades entered since the first night (open ones marked)."""
    init(conn)
    first, nights = conn.execute("SELECT MIN(as_of), COUNT(DISTINCT as_of) FROM stress_gate_shadow").fetchone()
    if not nights:
        return "STRESS GATE: no night recorded"
    since = pr.honest(conn, {**cfg, "profit_rotation": {**(cfg.get("profit_rotation") or {}), "since": first}})
    L = [f"{_title(cfg)} — {nights} of {settings(cfg)['nights']} nights since {first}", "",
         "| strategy | nights | as | verdict | would | paper trades since | mean per trade |", "|---|---:|---|---|---|---:|---:|"]
    for key, ver, n, what in conn.execute("SELECT strategy_key, version, COUNT(*), GROUP_CONCAT(DISTINCT decision) FROM "
                                          "stress_gate_shadow GROUP BY 1, 2 ORDER BY MIN(as_of), MIN(rowid)").fetchall():
        v, why, w = conn.execute("SELECT verdict, failures, would FROM stress_gate_shadow WHERE strategy_key=? AND version=? "
                                 "ORDER BY as_of DESC LIMIT 1", (key, ver)).fetchone()
        r = since.get(key.split(":", 1)[-1])
        L.append(f"| {key} v{ver} | {n} | {what} | {v or 'not tested'}{f' ({why})' if why else ''} | {w or '—'} | "
                 + (f"{r['closed'] + r['open']} | {r['mean']:+.2f}% |" if r else "0 | — |"))
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--queue", type=int, metavar="N", help="test the best-placed N untested contenders; records no night")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    runtime.be_nice()
    cfg = load_config()
    conn = sqlite3.connect(cfg["database"]["market_data_path"], timeout=120)
    conn.row_factory = sqlite3.Row
    if a.report:
        print(report(conn, cfg))
        return 0
    if a.queue:
        for s, r, _ in queue(conn, cfg, a.queue):
            print(s["key"], r["verdict"], ", ".join(r["failures"]))
        return 0
    rows = record(conn, cfg)
    print(render(rows, conn.execute("SELECT COUNT(DISTINCT as_of) FROM stress_gate_shadow").fetchone()[0], cfg))
    return 0


if __name__ == "__main__":
    sys.exit(main())
