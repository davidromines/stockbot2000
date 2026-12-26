"""
The nightly profit rotation (owner 2026-12-08: "I want a system that will always find the next best model and move it
into the real money system"; rebuilt 2026-12-26, docs/ADDENDUM_I_OWNER_DIRECTIVE.md: "I do not want sitting in cash").

`profit_rotation.rule: contenders`, the rule in use. The rotation slots hold the best of the contender list (contenders.py:
every paper strategy that made money on each period it was measured on, with a stop and an exit limit):
  - every free slot is filled, best contender first, so no slot waits in cash for a stricter proof;
  - the slots hold different bets: one strategy per family (slots.max_per_family), no two with the same entry rule, none
    correlated above contenders.max_corr with another. These are given up, in that order from the last, before a slot is
    left empty;
  - a holder is released when it stops being a contender (it lost money on paper or with real money, or its fund closed) or
    falls below `keep_rank` on the list, and the slot goes to the next best the same night. Inside `keep_rank` it is never
    swapped for a slightly better one: forced selling on reassignment was the project's largest loss (October: 17 of 23
    exits, -3.30% each);
  - a strategy in `owner_keep` is released only when its paper or real-money record loses money.
At most `max_changes` holders are released a night. Every change is recorded in slot_assignments with its evidence.
Owner's definition of profitable: net > 0.00%. Nothing is compared with an index.

The two earlier rules, `closed` (closed paper trades above zero in both halves) and `honest` (open positions marked, and a
t above what luck reaches), are kept: the honest record is still computed and printed every night, and decides nothing.

    ./venv/bin/python profit_rotation.py            # the list and what tonight would change (writes nothing)
    ./venv/bin/python profit_rotation.py --apply    # record the changes (daily.sh [9k8])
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
                           WHERE r.version=? AND r.entry_date >= ? AND coalesce(p.family, '') != ?""",
                        (VERSION, s["since"], REPLICA_FAMILY)).fetchall()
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


def battery_block(conn, cfg, key: str) -> str | None:
    """Why the stress battery keeps `key` out of a slot, or None if it may enter. Whatever goes wrong here blocks the
    newcomer and nothing else: keeping and releasing holders must not depend on it."""
    try:
        import stress_gate as sg
        if not sg.settings(cfg)["block_newcomers"]:
            return None
        v, why, _ = sg.verdict(conn, key, _version(conn, key))
    except Exception as e:                                   # noqa: BLE001
        return f"stress battery unreadable ({type(e).__name__}: {e})"
    return None if v == "PASS" else "stress battery: not tested yet" if v is None else f"stress battery: {v} ({why})"


def _honest_as_rows(conn, cfg) -> tuple:
    """The honest record (open positions marked, >= 20 entry dates, the luck bar) in the shape plan() reads, and the
    board: its qualifiers, one per correlated group (owner 2026-12-23, market review #4: the honest record runs the
    rotation from 12-24)."""
    hp = honest_plan(conn, cfg)
    names = {r[0]: r[1] for r in conn.execute("SELECT run_id, coalesce(label, name) FROM paper_runs")}
    ev = {}
    for rid, r in hp["all"].items():
        nm = str(names.get(rid) or rid)
        ev[rid] = {**r, "name": nm.split(":")[0] if nm.startswith("Lab ") else nm[:40], "trades": r["closed"] + r["open"],
                   "days": r["dates"], "usd": 0.0}
    skipped = {r["key"] for r in hp["qualifiers"] if "skipped" in r["why"] or "blocked" in r["why"]}
    board = [ev[r["key"].split(":", 1)[1]] for r in hp["qualifiers"] if r["key"] not in skipped]
    return ev, board


# max_corr 0.9: the strategies all own US stocks, so 0.6-0.85 is what two unrelated ones measure; above 0.9 they are one bet.
CONTENDER = {"keep_rank": 100, "max_corr": 0.9, "owner_keep": [], "board": 25}


def _contender_cfg(cfg) -> dict:
    return {**CONTENDER, **(settings(cfg).get("contenders") or {})}


def _drop(r: dict | None, key: str, c: dict, n: int) -> str | None:
    """Why the holder `key` leaves its slot, or None while it stays."""
    if r is None:
        return "its paper fund is closed"
    if key in c["owner_keep"]:
        lost = [p for p in r["lost"] if p in ("paper", "live")]
        return "lost money on " + ", ".join(lost) if lost else None
    if not r["contender"]:
        return r["why"]
    return None if r["rank"] <= c["keep_rank"] else f"number {r['rank']} of {n} on the list (kept down to {c['keep_rank']})"


def _entry_rule(conn, r: dict) -> str:
    """The entry rule as text, so two strategies that buy the same names on the same days are seen to be one."""
    try:
        g = slots.genome_for(conn, r["key"], r["version"]) or {}
    except Exception:                                        # noqa: BLE001 — unreadable rules are a rule of their own
        g = {}
    return json.dumps(g["entry"], sort_keys=True) if g.get("entry") else r["key"]


def _measured_corr(conn, a: dict, b: dict, since: str, cache: dict) -> float | None:
    """Two contenders' correlation: weekly returns over history where measured, else their daily paper equity."""
    if a.get("source") and b.get("source") and _has(conn, "strategy_correlation"):
        r = conn.execute("SELECT corr FROM strategy_correlation WHERE (key_a=? AND key_b=?) OR (key_a=? AND key_b=?) LIMIT 1",
                         (a["source"], b["source"], b["source"], a["source"])).fetchone()
        if r and r[0] is not None:
            return float(r[0])
    for r in (a, b):
        if r["key"] not in cache:
            kind, name = r["key"].split(":", 1)
            cache[r["key"]] = _equity_returns(conn, name, since, pair=kind == "pair")
    return _corr(cache[a["key"]], cache[b["key"]])


def contender_plan(conn, cfg, rows: list | None = None) -> dict:
    """plan() under rule `contenders`: keep, release and fill from the contender list."""
    import contenders
    s, c = settings(cfg), _contender_cfg(cfg)
    rows = contenders.build(conn, cfg) if rows is None else rows
    by, good = {r["key"]: r for r in rows}, [r for r in rows if r["contender"]]
    held = {sl: h["strategy_key"] for sl, h in slots.current(conn, cfg).items() if h}
    rot = sorted(slots.rotation_slots(cfg))
    # No contender at all means the evidence could not be read, not that every strategy failed at once: change nothing.
    out = [(sl, held[sl], w) for sl in rot if sl in held and good and (w := _drop(by.get(held[sl]), held[sl], c, len(good)))]
    out.sort(key=lambda x: -((by.get(x[1]) or {}).get("rank") or len(rows) + 1))
    release = [(sl, k, f"profit rotation: {w}") for sl, k, w in out[:s["max_changes"]]]
    gone = {sl for sl, _, _ in release}
    keep = [(sl, held[sl]) for sl in rot if sl in held and sl not in gone]
    mine = [by[k] for sl, k in held.items() if sl not in gone and k in by]
    used = {k for k in held.values()}                        # a released strategy does not walk back in the same night
    cap, cache, rules = int(slots.settings(cfg)["max_per_family"]), {}, {}

    def rule(r):
        if r["key"] not in rules:
            rules[r["key"]] = _entry_rule(conn, r)
        return rules[r["key"]]

    def fits(r, level):                                      # level 0 = every test; each level gives up the last one left
        return ((level > 2 or rule(r) not in {rule(m) for m in mine})
                and (level > 1 or sum(m["family"] == r["family"] for m in mine) < cap)
                and (level > 0 or not any((x := _measured_corr(conn, r, m, s["since"], cache)) is not None
                                          and x > c["max_corr"] for m in mine)))
    assign = []
    for sl in (sl for sl in rot if sl not in held or sl in gone):
        # from the first keep_rank places, or the strategy would be released again tomorrow; past them only for an empty slot
        r = next((r for part in (good[:c["keep_rank"]], good) for level in range(4) for r in part
                  if r["key"] not in used and fits(r, level)), None)
        if r is None:
            break
        used.add(r["key"])
        mine.append(r)
        note = f"number {r['rank']} of {len(good)}, {r['checks']} checks, {r['score'] * 100:+.2f}% per 20 sessions in its worst period"
        assign.append((sl, r["key"], f"profit rotation (contenders): {_short(r['name'])} — {note}", {
            **r, "note": note, "evidence": {"rank": r["rank"], "of": len(good), "checks": r["checks"], "score": r["score"],
                                            "periods": {p: list(v) for p, v in r["measured"].items()}}}))
    return {"keep": keep, "release": release, "assign": assign, "board": good[:c["board"]], "evaluated": len(rows),
            "blocked": [], "rows": rows}


def _short(name) -> str:
    nm = str(name or "")
    return nm.split(":")[0] if nm.startswith("Lab ") else nm[:40]


def plan(conn, cfg) -> dict:
    """{"keep": [(slot, key)], "release": [(slot, key, why)], "assign": [(slot, key, why, row)], "board": [...],
    "blocked": [(key, why)]}.
    profit_rotation.rule: contenders (contender_plan), closed (closed paper trades, the original rule) or honest (the
    honest record and its luck bar, 12-24 to 12-26)."""
    s = settings(cfg)
    if s.get("rule") == "contenders":
        return contender_plan(conn, cfg)
    if s.get("rule") == "honest" and datetime.now(timezone.utc).date().isoformat() >= str(s.get("honest_from") or ""):
        ev, board = _honest_as_rows(conn, cfg)
    else:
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
        if r is not None and r.get("keeps", r["qualifies"]):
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
    mine_ = holding | {str(h["strategy_key"]) for h in held.values() if h}
    blocked = [(r["key"], w) for r in sorted(ev.values(), key=lambda r: -r["t"]) if r["qualifies"]
               and r["key"] not in mine_ and (w := battery_block(conn, cfg, r["key"]))]
    shut = {k for k, _ in blocked}
    pool = [r for r in board if r["key"] not in holding and r["key"] not in shut]
    if s.get("rule") == "honest" and pool:
        # the honest rule's diversity cap also holds against the holders it keeps (and the pinned paper slots), not only
        # among the candidates: a newcomer correlated above honest.max_corr with one of them is skipped
        cap_ = _honest_cfg(cfg)["max_corr"]
        mine = {k.split(":", 1)[1] for k in holding | {str((held.get(x) or {}).get("strategy_key") or "")
                                                       for x in held if x not in rot} if str(k).startswith("paper:")}
        rets = {rid: _equity_returns(conn, rid, s["since"]) for rid in mine}
        pool = [r for r in pool if not any((cc := _corr(_equity_returns(conn, r["key"].split(":", 1)[1], s["since"]),
                                                         rets[m])) is not None and cc > cap_ for m in rets)]
    for sl in free:                          # every free slot is filled; only RELEASES are limited per night
        if not pool:
            break
        r = pool.pop(0)
        assign.append((sl, r["key"], f"profit rotation ({s.get('rule', 'closed')}): {r['name']} — {r['trades']} trades "
                                     f"on {r['days']} days, {r['mean']:+.2f}% per trade, t {r['t']:.2f}", r))
    return {"keep": keep, "release": release, "assign": assign, "board": board, "evaluated": len(ev),
            "blocked": blocked}


def apply(conn, cfg, send=None) -> dict:
    p = plan(conn, cfg)
    at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    cap = float(slots.settings(cfg)["capital_per_slot"])
    for sl, key, why in p["release"]:
        conn.execute("INSERT INTO slot_assignments (at, slot_id, action, strategy_key, version, capital_usd, mode, reason) "
                     "VALUES (?,?,?,?,?,?,?,?)", (at, sl, "RELEASE", key, _version(conn, key), None, "LIVE", why))
    for sl, key, why, r in p["assign"]:
        ev = r.get("evidence") or {k: r[k] for k in ("trades", "days", "mean", "h1", "h2", "t", "usd")}
        conn.execute("INSERT INTO slot_assignments (at, slot_id, action, strategy_key, version, capital_usd, mode, reason, "
                     "evidence) VALUES (?,?,?,?,?,?,?,?,?)",
                     (at, sl, "ASSIGN", key, _version(conn, key), cap, "LIVE", why, json.dumps({"rotation": ev})))
    conn.commit()
    if "rows" in p:                                          # tonight's list, for the trader's next-best buying and the record
        import contenders
        contenders.record(conn, cfg, p["rows"])
    if p["release"] or p["assign"]:
        lines = [f"slot {sl}: {key} out ({why.replace('profit rotation: ', '')})" for sl, key, why in p["release"]]
        lines += [f"slot {sl}: in {_short(r['name'])} (" + (r.get("note") or f"{r['trades']} trades, {r['mean']:+.2f}%/trade") + ")"
                  for sl, _, _, r in p["assign"]]
        if send is None:
            import notify
            send = lambda body: notify.notify("Stockbot2000: profit rotation", body)   # noqa: E731
        try:
            send("\n".join(lines))
        except Exception:                                    # noqa: BLE001 — the record is written; a failed alert is logged
            print("profit rotation: notification failed")
    return p


# --- the honest record, in shadow (team review 2026-12-16, P2.1) ------------------------------------------------------
# The rotation above judges a model on CLOSED trades only. Take-profit rules close winners fast and keep losers open, so
# a closed-only record looks good and is not: three reviewers replayed the rule forward with open positions valued at
# the latest close and found about -0.84% per trade (one reviewer) to roughly zero. The honest record counts every
# position entered since `since`, closed or open (open ones at the latest stored close, less the fund's own average
# trade cost), needs >= honest.min_dates independent entry dates, and must clear the t that LUCK reaches when the best of
# N candidates is picked (forward_stats.luck_threshold, N = every candidate with a record; ~2,600 -> t ~4.1). Among
# qualifiers, one correlated above honest.max_corr (daily equity returns) with a better one is skipped.
# SHADOW: it is computed, stored (rotation_honest) and printed beside the live plan; it changes no slot. The owner
# decides after a week of it whether it should own the rotation.

HONEST = {"min_dates": 20, "max_corr": 0.7, "default_cost_pct": 0.30, "keep_rows": 50, "keep_ratio": 0.9}

# --- live replicas (team review 2026-12-16, P2.2) ------------------------------------------------------------------------
# A paper fund holds up to 20 names (research mode); the live slot holds k (4) and so buys a different set: of 24 live
# Lab buys, 14 were names the paper fund bought that day. Each holder and each qualifier gets a REPLICA fund: the same
# genome, its exits unchanged, holding k names (risk.max_open_positions = k, capital = k x the paper position size), so
# its record measures the basket live actually trades. Replicas are measurements, never candidates: the rotation and the
# honest record skip family 'replica'. Not replicated: names another slot holds are skipped live, and the live floors
# (market cap, beta cap, settled cash).
REPLICA_FAMILY = "replica"
REPLICA_SOURCE = "live_replica_v1"


def ensure_replicas(conn, cfg, keys: list, apply_: bool = True, limit: int = 40) -> list:
    """Open a k-name replica for each paper:<run_id> in `keys` that has none. Returns [(parent, replica run_id, status)]."""
    import league
    import migrate_league
    import paper_trading as pt
    k = int((((cfg.get("slots") or {}).get("basket")) or {}).get("k", 4))
    size = float(cfg["risk"]["position_size_usd"])
    have = {r[0]: r[1] for r in conn.execute("SELECT parent_key, strategy_key FROM league_strategies "
                                             "WHERE source_ref=?", (REPLICA_SOURCE,))} if _has(conn, "league_strategies") else {}
    out = []
    for parent in list(dict.fromkeys(keys))[:limit]:
        if not str(parent).startswith("paper:"):
            continue
        if parent in have:
            out.append((parent, have[parent], "already open"))
            continue
        run = conn.execute("SELECT run_id, name, label, strategy, family FROM paper_runs WHERE run_id=?",
                           (parent.split(":", 1)[1],)).fetchone()
        try:
            genome = json.loads(run["strategy"]) if run else None
        except (TypeError, ValueError):
            genome = None
        if not isinstance(genome, dict) or "entry" not in genome:
            out.append((parent, None, "not a genome fund: no replica"))
            continue
        if not apply_:
            out.append((parent, None, "would open"))
            continue
        genome.setdefault("risk", {})["max_open_positions"] = k
        name = f"Replica {k} names: {(run['label'] or run['name'])[:60]} [{parent[-6:]}]"
        pt.init(conn)
        rid = pt.start(conn, cfg, name=name, strategy=json.dumps(genome, sort_keys=True))
        conn.execute("UPDATE paper_runs SET capital_usd=?, cash_usd=?, label=?, family=? WHERE run_id=?",
                     (k * size, k * size, name[:60], REPLICA_FAMILY, rid))
        conn.commit()
        key = f"paper:{rid}"
        spec = migrate_league._paper_spec(dict(conn.execute("SELECT strategy, family, capital_usd FROM paper_runs "
                                                            "WHERE run_id=?", (rid,)).fetchone()))
        hyp = f"{REPLICA_SOURCE}: {parent} holding {k} names as the live basket does; a measurement, never a candidate"
        league.register(conn, key, name, spec, author="profit_rotation", source_kind="experiment",
                        source_ref=REPLICA_SOURCE, parent_key=parent, ancestry=[parent], hypothesis=hyp)
        league.transition(conn, key, "PAPER", hyp, actor="profit_rotation")
        out.append((parent, rid, "opened"))
    return out


def _has(conn, table: str) -> bool:
    return bool(conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone())


def _honest_cfg(cfg) -> dict:
    return {**HONEST, **(settings(cfg).get("honest") or {})}


def honest(conn, cfg) -> dict:
    """run_id -> the marked-to-market record of every open paper fund since `since`, with the verdict."""
    import paper_trading as pt
    from forward_stats import luck_threshold
    s, h = settings(cfg), _honest_cfg(cfg)
    closed = defaultdict(list)
    cost = defaultdict(list)
    for rid, d, net, c in conn.execute("""SELECT r.run_id, r.entry_date, r.net_pct, r.cost_pct FROM paper_trades_restated r
                                          JOIN paper_runs p ON p.run_id = r.run_id
                                          WHERE r.version=? AND r.entry_date >= ? AND p.status='open'
                                          AND coalesce(p.family, '') != ?""", (VERSION, s["since"], REPLICA_FAMILY)):
        closed[rid].append((str(d)[:10], float(net)))
        if c is not None:
            cost[rid].append(float(c))
    last = {}
    opened = defaultdict(list)
    for r in conn.execute("""SELECT q.* FROM paper_positions q JOIN paper_runs p ON p.run_id = q.run_id
                             WHERE p.status='open' AND q.entry_date >= ? AND coalesce(p.family, '') != ?""",
                          (s["since"], REPLICA_FAMILY)):
        pos = dict(r)
        tk = pos["ticker"]
        if tk not in last:
            x = conn.execute("SELECT close FROM prices WHERE ticker=? ORDER BY date DESC LIMIT 1", (tk,)).fetchone()
            last[tk] = float(x[0]) if x and x[0] else None
        e = pt._anchored(conn, pos)
        if last[tk] is None or not e:
            continue
        c = st.mean(cost[pos["run_id"]]) if cost.get(pos["run_id"]) else h["default_cost_pct"]
        opened[pos["run_id"]].append((str(pos["entry_date"])[:10], (last[tk] / e - 1) * 100 - c))
    runs = set(closed) | set(opened)
    bar = luck_threshold(max(len(runs), 1))
    out = {}
    for rid in runs:
        v = closed.get(rid, []) + opened.get(rid, [])
        days = sorted({d for d, _ in v})
        daily = defaultdict(list)
        for d, p in v:
            daily[d].append(p)
        dm = [st.mean(daily[d]) for d in days]
        t = (st.mean(dm) / (st.stdev(dm) / math.sqrt(len(dm)))) if len(dm) > 2 and st.stdev(dm) > 0 else 0.0
        mid = days[len(days) // 2]
        h1, h2 = [p for d, p in v if d < mid], [p for d, p in v if d >= mid]
        mean = st.mean(p for _, p in v)
        base = (len(days) >= h["min_dates"] and mean > 0 and bool(h1) and bool(h2) and st.mean(h1) > 0
                and st.mean(h2) > 0)
        q = base and t >= bar
        # A holder keeps its slot down to keep_ratio of the bar (a newcomer needs all of it): without the buffer a
        # strategy whose t sits at the bar would be released and re-assigned on alternate days, and forced selling
        # was the project's largest loss (owner 2026-12-23: "go ahead and build this").
        keeps = base and t >= bar * float(h["keep_ratio"])
        why = ("qualifies" if q else
               f"{len(days)} entry dates (needs {h['min_dates']})" if len(days) < h["min_dates"] else
               f"mean {mean:+.2f}% per trade with open positions marked" if mean <= 0 else
               "a half of its record is not above zero" if not (h1 and h2 and st.mean(h1) > 0 and st.mean(h2) > 0) else
               f"t {t:.2f} is inside what luck reaches among {len(runs):,} candidates ({bar:.2f})")
        out[rid] = {"key": f"paper:{rid}", "closed": len(closed.get(rid, [])), "open": len(opened.get(rid, [])),
                    "dates": len(days), "mean": mean, "h1": st.mean(h1) if h1 else None,
                    "h2": st.mean(h2) if h2 else None, "t": t, "bar": bar, "qualifies": q, "keeps": keeps,
                    "why": why}
    return out


def daily_record(conn, cfg) -> dict:
    """run_id -> (t, p) of each open paper fund's profit per session (Stage AJ2): the trades honest() counts, valued every
    day, so trades held together share their evidence instead of counting once per entry date. Costs fall on the first
    session, and a fund's daily profits add up to its trades' own total. SHADOW: nothing decides on it."""
    import numpy as np
    import pandas as pd
    import overlap_t as ot
    import paper_trading as pt
    s, h = settings(cfg), _honest_cfg(cfg)
    days = np.array([str(r[0])[:10] for r in conn.execute(
        "SELECT DISTINCT date FROM prices WHERE ticker='SPY' AND date >= ? ORDER BY date", (s["since"],))])
    trades, cost = defaultdict(list), defaultdict(list)      # (ticker, first session, session it was sold, entry, net %, cost %)
    where = "p.status='open' AND q.entry_date >= ? AND coalesce(p.family, '') != ?"
    for r in conn.execute(f"SELECT q.* FROM paper_trades_restated q JOIN paper_runs p ON p.run_id = q.run_id "
                          f"WHERE q.version=? AND {where}", (VERSION, s["since"], REPLICA_FAMILY)):
        # decided at the close of entry_date / exit_date, filled at the next session's open
        a, b = (int(np.searchsorted(days, str(r[c])[:10], side="right")) for c in ("entry_date", "exit_date"))
        c = float(r["cost_pct"]) if r["cost_pct"] is not None else 0.0
        if r["cost_pct"] is not None:
            cost[r["run_id"]].append(c)
        trades[r["run_id"]].append((r["ticker"], a, b, None, float(r["net_pct"]), c, float(r["entry_open_next"])))
    for r in conn.execute(f"SELECT q.* FROM paper_positions q JOIN paper_runs p ON p.run_id = q.run_id WHERE {where}",
                          (s["since"], REPLICA_FAMILY)):
        pos = dict(r)
        first = pos["fill_date"] if pos.get("fill_basis") == "next_open" and pos.get("fill_date") else pos["entry_date"]
        c = st.mean(cost[pos["run_id"]]) if cost.get(pos["run_id"]) else h["default_cost_pct"]
        trades[pos["run_id"]].append((pos["ticker"], int(np.searchsorted(days, str(first)[:10])), len(days),
                                      pt._anchored(conn, pos), None, c, None))
    names = sorted({x[0] for v in trades.values() for x in v})
    parts = [pd.read_sql_query(f"SELECT ticker, date, open, close FROM prices WHERE date >= ? AND ticker IN "
                               f"({','.join('?' * len(b))})", conn, params=[s["since"], *b])
             for b in (names[i:i + 500] for i in range(0, len(names), 500))]
    if not parts or not len(days):
        return {}
    px = pd.concat(parts)
    px["date"] = px["date"].str[:10]
    wide = px.drop_duplicates(["date", "ticker"]).pivot(index="date", columns="ticker")
    close = wide["close"].reindex(index=days, columns=names).ffill().to_numpy(float)
    opens = wide["open"].reindex(index=days, columns=names).to_numpy(float)
    col, step, out = {tk: j for j, tk in enumerate(names)}, np.arange(len(days))[:, None], {}
    for rid, v in trades.items():
        j, a, b = (np.array([f(x) for x in v]) for f in (lambda x: col[x[0]], lambda x: min(x[1], len(days) - 1),
                                                         lambda x: x[2]))
        paid = np.array([x[5] for x in v])
        fill = opens[a, j]                                   # today's adjusted series; the stored price where it has no open
        entry = np.array([x[3] or (f if f > 0 else x[6]) for x, f in zip(v, fill)], dtype=float)
        path = (close[:, j] / entry - 1) * 100 - paid
        path = np.where(np.isnan(path), -paid, path)
        net = np.array([np.nan if x[4] is None else x[4] for x in v], dtype=float)
        path = np.where(step < a, 0.0, np.where(step >= b, net, path))
        pnl = np.diff(np.vstack([np.zeros(len(v)), path]), axis=0).sum(axis=1)[a.min():]
        t, df = ot.daily_t(pnl)
        out[rid] = {"t_adj": None if t != t else t, "p_adj": ot.p_value(t, df), "sessions": len(pnl), "total": float(pnl.sum())}
    return out


def _equity_returns(conn, rid: str, since: str, pair: bool = False) -> dict:
    table, col = ("pair_fund_equity", "name") if pair else ("paper_equity", "run_id")
    if not _has(conn, table):
        return {}
    rows = conn.execute(f"SELECT date, equity_usd FROM {table} WHERE {col}=? AND date >= ? ORDER BY date",
                        (rid, since)).fetchall()
    return {str(rows[i][0])[:10]: rows[i][1] / rows[i - 1][1] - 1 for i in range(1, len(rows)) if rows[i - 1][1]}


def _corr(a: dict, b: dict) -> float | None:
    common = sorted(set(a) & set(b))
    if len(common) < 10:
        return None
    x, y = [a[d] for d in common], [b[d] for d in common]
    try:
        return st.correlation(x, y)
    except st.StatisticsError:
        return None


def honest_plan(conn, cfg) -> dict:
    """The shadow choice: the best honest qualifiers, one per correlated group, for the rotation slots; and every live
    holder's honest verdict."""
    s, h = settings(cfg), _honest_cfg(cfg)
    hv = honest(conn, cfg)
    ranked = sorted((r for r in hv.values() if r["qualifies"]), key=lambda r: -r["t"])
    held = slots.current(conn, cfg)
    mine = {h["strategy_key"] for h in held.values() if h}
    chosen, rets = [], {}
    for r in ranked:
        # before the correlation check, so a strategy the battery keeps out cannot also shut out one like it that passed
        if r["key"] not in mine and (w := battery_block(conn, cfg, r["key"])):
            r["why"] = f"qualifies; blocked: {w}"
            continue
        rid = r["key"].split(":", 1)[1]
        rets[rid] = _equity_returns(conn, rid, s["since"])
        if any((c := _corr(rets[rid], rets[o["key"].split(":", 1)[1]])) is not None and c > h["max_corr"]
               for o in chosen):
            r["why"] = "qualifies; skipped: correlated above the cap with a better qualifier"
            continue
        chosen.append(r)
        if len(chosen) >= len(slots.rotation_slots(cfg)):
            break
    holders = []
    for sl in sorted(slots.rotation_slots(cfg)):
        k = (held.get(sl) or {}).get("strategy_key")
        if k:
            holders.append((sl, k, hv.get(str(k).split(":", 1)[-1])))
    bar = next(iter(hv.values()))["bar"] if hv else None
    return {"evaluated": len(hv), "bar": bar, "qualifiers": ranked, "chosen": chosen, "holders": holders, "all": hv}


def by_day(hp: dict, cfg) -> list:
    """The funds with enough entry dates and a daily t, best first."""
    n = _honest_cfg(cfg)["min_dates"]
    return sorted((r for r in hp["all"].values() if r.get("t_adj") is not None and r["dates"] >= n), key=lambda r: r["p_adj"])


def render_by_day(hp: dict, cfg) -> str:
    """The same bar on the daily t. It allows for the length of the record, so it is a chance, not a t, that is compared."""
    ok, need = by_day(hp, cfg), 1 - st.NormalDist().cdf(hp["bar"] or 0)
    L = [f"COUNTED BY DAY (shadow; changes nothing) — trades held together share their evidence; same bar, a chance of "
         f"{need:.4%} without skill",
         f"  {sum(r['p_adj'] <= need for r in ok)} of {len(ok):,} funds clear it"]
    L += [f"  holder slot {sl}: {k} — t {r['t_adj']:+.2f} by day (t {r['t']:+.2f} by entry date), chance without skill "
          f"{r['p_adj']:.1%}" for sl, k, r in hp["holders"] if r and r.get("t_adj") is not None]
    L.append("  best five: " + "; ".join(f"{r['key']} t {r['t_adj']:+.2f} ({r['p_adj']:.1%})" for r in ok[:5]))
    return "\n".join(L)


def record_honest(conn, cfg, hp: dict) -> None:
    conn.execute("""CREATE TABLE IF NOT EXISTS rotation_honest (as_of TEXT, run_id TEXT, closed INTEGER, open INTEGER,
                    dates INTEGER, mean REAL, h1 REAL, h2 REAL, t REAL, bar REAL, qualifies INTEGER, chosen INTEGER,
                    holder_slot INTEGER, why TEXT, t_adj REAL, p_adj REAL, PRIMARY KEY (as_of, run_id))""")
    have = {r[1] for r in conn.execute("PRAGMA table_info(rotation_honest)")}
    for name in {"t_adj", "p_adj"} - have:                   # the daily t (Stage AJ2); nights before 2026-12-25 have none
        conn.execute(f"ALTER TABLE rotation_honest ADD COLUMN {name} REAL")
    as_of = datetime.now(timezone.utc).date().isoformat()
    chosen = {r["key"] for r in hp["chosen"]}
    hold = {k: sl for sl, k, _ in hp["holders"]}
    n = _honest_cfg(cfg)["keep_rows"]
    top = sorted(hp["all"].values(), key=lambda r: -r["t"])[:n] + by_day(hp, cfg)[:n]
    keep = {r["key"]: r for r in top} | {k: r for _, k, r in hp["holders"] if r}
    conn.executemany("INSERT OR REPLACE INTO rotation_honest (as_of, run_id, closed, open, dates, mean, h1, h2, t, bar, "
                     "qualifies, chosen, holder_slot, why, t_adj, p_adj) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                     [(as_of, k.split(":", 1)[1], r["closed"], r["open"], r["dates"], r["mean"], r["h1"], r["h2"],
                       r["t"], r["bar"], int(r["qualifies"]), int(k in chosen), hold.get(k), r["why"],
                       r.get("t_adj"), r.get("p_adj"))
                      for k, r in keep.items()])
    conn.commit()


def render_honest(hp: dict, live: bool = False) -> str:
    L = [f"HONEST RECORD ({'this rule runs the rotation' if live else 'shadow; changes nothing'}) — open positions marked at the latest close; >= 20 entry dates; "
         f"t must beat luck among {hp['evaluated']:,} candidates ({(hp['bar'] or 0):.2f})",
         f"  {len(hp['qualifiers'])} qualify; would hold: "
         + (", ".join(f"{r['key']} (t {r['t']:.2f}, {r['mean']:+.2f}%)" for r in hp["chosen"]) or "nothing (cash)")]
    for sl, k, r in hp["holders"]:
        L.append(f"  holder slot {sl}: {k} — " + (f"{r['closed']} closed + {r['open']} open on {r['dates']} dates, "
                                                    f"{r['mean']:+.2f}%/trade marked, t {r['t']:+.2f}: {r['why']}"
                                                    if r else "no record since the start date"))
    best = sorted(hp["all"].values(), key=lambda r: -r["t"])[:5]
    L.append("  best five by t: " + "; ".join(f"{r['key']} t {r['t']:+.2f} {r['mean']:+.2f}% {r['dates']}d"
                                               for r in best))
    return "\n".join(L)


def render_contenders(p: dict, cfg) -> str:
    import contenders
    c, rows = _contender_cfg(cfg), p["rows"]
    n = sum(r["contender"] for r in rows)
    L = [f"PROFIT ROTATION — slots {settings(cfg)['slots']} hold the best of the contender list; a holder stays down to "
         f"number {c['keep_rank']}",
         f"  {len(rows):,} paper strategies checked; {n:,} made money on every period measured"]
    L += [f"  keep   slot {sl}: {k}" for sl, k in p["keep"]]
    L += [f"  OUT    slot {sl}: {k} — {w}" for sl, k, w in p["release"]]
    L += [f"  IN     slot {sl}: {k} — {w}" for sl, k, w, _ in p["assign"]]
    return "\n".join(L) + "\n\n" + contenders.render(rows, c["board"])


def render(p: dict, cfg) -> str:
    if "rows" in p:
        return render_contenders(p, cfg)
    s = settings(cfg)
    L = [f"PROFIT ROTATION — slots {s['slots']} (own closed paper trades since {s['since']}, after costs; qualifies: "
         f">= {s['min_trades']} trades on >= {s['min_days']} days, above zero overall and in both halves)",
         f"  {p['evaluated']} paper strategies checked; {len(p['board'])} qualify"]
    L += [f"  keep   slot {sl}: {k}" for sl, k in p["keep"]]
    L += [f"  OUT    slot {sl}: {k} — {w}" for sl, k, w in p["release"]]
    L += [f"  IN     slot {sl}: {k} — {w}" for sl, k, w, _ in p["assign"]]
    L += [f"  BLOCKED {k} — qualifies, but {w}" for k, w in p.get("blocked", [])]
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
    try:                                                     # the shadow must never stop the live rotation
        hp = honest_plan(conn, cfg)
        try:
            for rid, d in daily_record(conn, cfg).items():
                if rid in hp["all"]:
                    hp["all"][rid].update(t_adj=d["t_adj"], p_adj=d["p_adj"])
            day = render_by_day(hp, cfg)
        except Exception as e:                               # noqa: BLE001
            day = f"COUNTED BY DAY: failed ({type(e).__name__}: {e})"
        if a.apply:
            record_honest(conn, cfg, hp)
        text += "\n\n" + render_honest(hp, live=settings(cfg).get("rule") == "honest") + "\n\n" + day
    except Exception as e:                                   # noqa: BLE001
        text += f"\n\nHONEST RECORD: failed ({type(e).__name__}: {e})"
    try:                                                     # holders first, then the qualifiers by rank
        keys = [k for _, k in p["keep"]] + [k for _, k, _, _ in p["assign"]] + [r["key"] for r in p["board"]]
        rep = ensure_replicas(conn, cfg, keys, apply_=a.apply)
        n_new = sum(1 for _, _, st_ in rep if st_ == "opened")
        text += (f"\n\nLIVE REPLICAS ({REPLICA_SOURCE}): {sum(1 for _, r, _ in rep if r)} open"
                 + (f", {n_new} opened tonight" if n_new else ""))
    except Exception as e:                                   # noqa: BLE001
        text += f"\n\nLIVE REPLICAS: failed ({type(e).__name__}: {e})"
    print(text)
    Path("data/profit_rotation.txt").write_text(text + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
