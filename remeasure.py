"""
Measure strategies again after the data they were measured on turned out wrong, or after a rule that rejected them was
removed. Nothing is lost: every row that is replaced is first copied to `superseded_results`, with the reason.

A correction names the columns that changed. Every strategy that reads one and got past its tests is run again on the
same windows with the same rules: 2016-2019, 2020-2022, 2016-2019 with the companies that died, and 2023 on. The last one
is not a second look: the rules are the same and nothing is chosen from it; the first look was at wrong numbers. The
stress battery and the second market start over by themselves (stress_gate.py, second_market.py), best contenders first.

A strategy that was rejected comes back as a NEW VERSION of itself (league.py: a rejected row is never revived) and goes
through the pipeline again: those rejected on the wrong numbers, and those that made money on both windows but were
rejected as FRAGILE, a rule the owner removed on 2026-12-26 (Addendum I).

    ./run_bounded.sh ./venv/bin/python remeasure.py --run [--name investors] [--limit N]     # resumable
    ./run_bounded.sh ./venv/bin/python remeasure.py --reopen [--name investors] [--limit N]  # resumable
    ./venv/bin/python remeasure.py --report
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import json
import logging
import sqlite3
import sys
from datetime import datetime, timezone

import storage

log = logging.getLogger("remeasure")
CORRECTIONS = {
    "market_values": {
        "columns": {"market_cap", "book_to_market", "earnings_yield", "fcf_to_price", "sales_to_price", "fcf_yield", "altman_z",
                    "chs_distress", "net_share_issuance", "piotroski_f", "composite", "n_signals"},
        "why": "past market values knew about later splits (docs/FINDINGS.md, 2026-12-26)"},
    "investors": {
        "prefixes": ("inst_", "guru_"),
        "why": "252 stocks in the 13F reports stood under another company (docs/FINDINGS.md, 2026-12-26)"},
    "filings": {
        "prefixes": ("fil_", "ind_", "sue"),
        "columns": {*storage.FUNDAMENTAL_PANEL_COLS, "composite", "evt_13d", "evt_spin"},
        "why": "about 300 companies, Alphabet and Exxon Mobil among them, had no reports or only the newest (docs/FINDINGS.md, 2026-12-26)"},
}
CHUNK = 60          # strategies on one panel: the best contenders are finished before the rest is started
VERDICTS = ("stress_battery", "second_market")


def init(conn) -> None:
    conn.execute("""CREATE TABLE IF NOT EXISTS superseded_results (
        id INTEGER PRIMARY KEY AUTOINCREMENT, correction TEXT NOT NULL, source TEXT NOT NULL, strategy_key TEXT NOT NULL,
        version INTEGER, row TEXT NOT NULL, at TEXT NOT NULL)""")
    conn.execute("CREATE INDEX IF NOT EXISTS ix_superseded ON superseded_results(correction, strategy_key, version)")
    conn.commit()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _has(conn, table: str) -> bool:
    return conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone() is not None


def _states(conn) -> dict:
    import league
    return {(r[0], int(r[1])): league.canonical(r[2]) for r in conn.execute(
        "SELECT s.strategy_key, s.version, s.to_state FROM league_state s JOIN (SELECT MAX(id) mid FROM league_state "
        "GROUP BY strategy_key, version) m ON m.mid = s.id").fetchall()}


def affected(conn, name: str, states) -> list:
    """[(key, version, genome, needs the attached panel)] that read a corrected column, the best contenders first."""
    import contenders
    import factory_pipeline as fp
    import strategy_objects as so
    fix, now, out = CORRECTIONS[name], _states(conn), []
    cols, prefixes = fix.get("columns", set()), fix.get("prefixes", ())
    for key, ver in conn.execute("SELECT strategy_key, version FROM strategy_meta").fetchall():
        if now.get((key, int(ver))) not in states:
            continue
        g = so.genome(conn, key, ver)
        read = storage.columns_read([g]) if g and g.get("entry") else set()
        if read & cols or any(c.startswith(prefixes) for c in read if prefixes):
            out.append((key, int(ver), g, fp._needs_fund(so.meta(conn, key, ver) or {}, g)))
    place = {tuple(x): i for i, x in enumerate(contenders.stored(conn, 100000))} if _has(conn, "contenders") else {}
    link = {(r[0], int(r[1])): f"paper:{r[2]}" for r in conn.execute("SELECT strategy_key, version, run_id FROM factory_paper_link")} \
        if _has(conn, "factory_paper_link") else {}
    return sorted(out, key=lambda s: min(place.get((s[0], s[1]), 10**6), place.get((link.get((s[0], s[1])), 1), 10**6)))


def archive(conn, name: str, items: list) -> str:
    """Copy the rows about to be replaced; take the battery and second-market verdicts off the table so they are made again.
    Once per strategy. Returns the time of the first copy: a result older than that is not yet corrected."""
    init(conn)
    done = {(r[0], int(r[1])) for r in conn.execute("SELECT strategy_key, version FROM superseded_results WHERE correction=? AND "
                                                     "source='started'", (name,))}
    now = _now()

    def copy(source, key, ver, rows):
        conn.executemany("INSERT INTO superseded_results (correction, source, strategy_key, version, row, at) VALUES (?,?,?,?,?,?)",
                         [(name, source, key, ver, json.dumps(r, default=str), now) for r in rows])

    def rows_of(table, key, ver):
        cur = conn.execute(f"SELECT * FROM {table} WHERE strategy_key=? AND version=?", (key, ver))
        cols = [c[0] for c in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()]

    link = _has(conn, "factory_paper_link")
    for key, ver, *_ in items:
        if (key, ver) in done:
            continue
        for table in ("survivorship_backtests", "holdout_results"):
            if _has(conn, table):
                copy(table, key, ver, rows_of(table, key, ver))
        funds = [(f"paper:{r[0]}", 1) for r in conn.execute("SELECT run_id FROM factory_paper_link WHERE strategy_key=? AND version=?",
                                                              (key, ver))] if link else []
        for table in VERDICTS:
            if not _has(conn, table):
                continue
            for k, v in [(key, ver)] + funds:
                copy(table, k, v, rows_of(table, k, v))
                conn.execute(f"DELETE FROM {table} WHERE strategy_key=? AND version=?", (k, v))
        copy("started", key, ver, [{"why": CORRECTIONS[name]["why"]}])
    conn.commit()
    return conn.execute("SELECT MIN(at) FROM superseded_results WHERE correction=? AND source='started'", (name,)).fetchone()[0]


def _measured(conn, name: str, phase: str) -> set:
    return {(r[0], int(r[1])) for r in conn.execute("SELECT strategy_key, version FROM strategy_metrics WHERE phase=? AND detail LIKE ?",
                                                     (phase, f'%"correction": "{name}"%'))}


def windows(conn, cfg, name: str, items: list) -> int:
    """The two pipeline windows again: new rows in strategy_metrics, whose newest row counts."""
    import costs as costs_mod
    import factory_pipeline as fp
    import simulator
    import strategy_objects as so
    f = cfg["factory"]
    size, cap, cm, n = float(cfg["risk"]["position_size_usd"]), int(f.get("max_entries_per_backtest", 5000)), costs_mod.CostModel(cfg), 0
    for phase, w in (("backtest", tuple(f["backtest_window"])), ("validation", tuple(f["validation_window"]))):
        have = _measured(conn, name, phase)
        todo = [s for s in items if (s[0], s[1]) not in have]
        if not todo:
            continue
        p = fp.panel(conn, cfg, w, any(s[3] for s in todo), cols=storage.columns_read([s[2] for s in todo]))
        for key, ver, g, _ in todo:
            try:
                r = simulator.simulate(g, p, cm, size, max_entries=cap)
            except Exception as e:                            # noqa: BLE001 — one strategy, not the run
                log.warning(f"{key} v{ver} {phase}: {type(e).__name__}: {e}")
                continue
            m = fp._metrics(r)
            so.record_metrics(conn, key, ver, phase, window=json.dumps(w), **m, survivorship_status="SURVIVORSHIP_LIMITED",
                              detail={"correction": name})
            conn.commit()
            n += 1
            log.info(f"{key} v{ver} {phase}: {m['trades']} trades, net ${m['net_usd']:+.2f}")
    fp._PANELS.clear()
    return n


def unseen(conn, cfg, name: str, items: list, since: str) -> int:
    """2023 on again, for a strategy that had its look at the wrong numbers."""
    import factory_pipeline as fp
    import holdout
    holdout.init(conn)
    old = {(r[0], int(r[1])) for r in conn.execute("SELECT strategy_key, version FROM holdout_results WHERE evaluated_at < ?", (since,))}
    todo = [s for s in items if (s[0], s[1]) in old]
    if not todo:
        return 0
    end, n = conn.execute("SELECT MAX(date) FROM prices WHERE ticker='SPY'").fetchone()[0], 0
    p = fp.panel(conn, cfg, (holdout.START, end), any(s[3] for s in todo), cols=storage.columns_read([s[2] for s in todo]))
    for key, ver, g, _ in todo:
        try:
            r = holdout.evaluate(conn, cfg, key, ver, p, end, genome=g, correction=name)
        except Exception as e:                                # noqa: BLE001
            log.warning(f"{key} v{ver} unseen: {type(e).__name__}: {e}")
            continue
        n += 1
        log.info(f"{key} v{ver} unseen: {r['trades']} trades, net ${r['net_usd']:+.2f}")
    fp._PANELS.clear()
    return n


def run(conn, cfg, name: str = "market_values", limit: int | None = None) -> dict:
    """Every affected strategy that is past its tests, CHUNK at a time."""
    import gc
    import holdout
    import survivorship_backtest as sb
    items = affected(conn, name, holdout.PASSED)[:limit]
    most = int(cfg["factory"].get("max_columns_per_panel", 40))
    since, out = archive(conn, name, items), {"strategies": len(items), "windows": 0, "dead_companies": 0, "unseen": 0}
    parts = [g for i in range(0, len(items), CHUNK) for g in sb.batches(items[i:i + CHUNK], most)]
    for n, part in enumerate(parts, 1):
        out["windows"] += windows(conn, cfg, name, part)
        gc.collect()
        out["dead_companies"] += sb.run(conn, cfg, only=part, since=since)["rows_written"]
        gc.collect()
        out["unseen"] += unseen(conn, cfg, name, part, since)
        gc.collect()
        log.info(f"{sum(len(g) for g in parts[:n])} of {len(items)} strategies measured again")
    return out


def rejected(conn, name: str) -> list:
    """[(key, version, why)] to try again: rejected on the wrong numbers, or only for being FRAGILE. A version whose rules
    another version of the strategy already carries (tested, or waiting for its test) is left out."""
    import strategy_objects as so
    now = _states(conn)
    out = [(k, v, CORRECTIONS[name]["why"]) for k, v, *_ in affected(conn, name, ("REJECTED",))]
    have = {(k, v) for k, v, _ in out}
    for (key, ver), st in sorted(now.items()):
        if st != "REJECTED" or (key, ver) in have:
            continue
        r = conn.execute("SELECT reason FROM strategy_decisions WHERE strategy_key=? AND version=? ORDER BY id DESC LIMIT 1",
                         (key, ver)).fetchone()
        if r and str(r[0]).startswith("FRAGILE"):
            out.append((key, ver, "made money on both windows, rejected only as FRAGILE (Addendum I)"))

    def carried(key, ver):
        g = so.genome(conn, key, ver)
        return any(k == key and v != ver and (st != "REJECTED" or v > ver) and so.genome(conn, k, v) == g for (k, v), st in now.items())
    return [x for x in out if not carried(x[0], x[1])]


def again(conn, key: str, ver: int, why: str) -> int:
    """Register the same rules as the next version. Returns its number."""
    import strategy_objects as so
    m = so.meta(conn, key, ver)
    name = conn.execute("SELECT name FROM league_strategies WHERE strategy_key=? AND version=?", (key, ver)).fetchone()[0]
    obj = {**{f: m.get(f) for f in so.META_FIELDS}, "strategy_key": key, "name": name, "genome": so.genome(conn, key, ver),
           "data_requirements": list(m.get("data_requirements") or []) + [f"again after v{ver}"]}
    got = so.register(conn, obj, author="remeasure")
    if got["new"]:
        so.decide(conn, key, got["version"], "RESEARCH_MORE", f"version {ver} again: {why}")
    return got["version"]


def reopen(conn, cfg, name: str = "market_values", limit: int | None = None) -> dict:
    """The rejected ones once more through the pipeline, and those an interrupted run left registered."""
    import collections
    import factory_pipeline as fp
    init(conn)
    todo = [(k, again(conn, k, v, why)) for k, v, why in rejected(conn, name)[:limit]]
    now = _states(conn)
    left = [(r[0], int(r[1])) for r in conn.execute("SELECT strategy_key, version FROM league_strategies WHERE author='remeasure'")]
    todo = [x for x in dict.fromkeys(left + todo) if now.get(x) == "DISCOVERED"][:limit]
    ends = collections.Counter()
    for i in range(0, len(todo), CHUNK):
        ends.update(fp.batch(conn, cfg, todo[i:i + CHUNK]).values())
    return dict(ends)


def report(conn, name: str = "market_values") -> str:
    """What the correction changed: how many still make money in each period, and the mean before and after."""
    init(conn)
    size, L = 20.0, [f"{CORRECTIONS[name]['why']}", f"{'period':<30}{'measured':>9}{'made money before':>19}{'after':>7}{'mean before':>13}{'after':>9}"]

    def line(label, pairs):
        if pairs:
            a, b = [x for x, _ in pairs], [y for _, y in pairs]
            L.append(f"{label:<30}{len(pairs):>9}{sum(x > 0 for x in a):>19}{sum(y > 0 for y in b):>7}{sum(a) / len(a):>+13.2%}{sum(b) / len(b):>+9.2%}")
    started = {(r[0], int(r[1])) for r in conn.execute("SELECT strategy_key, version FROM superseded_results WHERE correction=? AND "
                                                        "source='started'", (name,))}
    for phase, label in (("backtest", "2016-2019"), ("validation", "2020-2022")):
        pairs = []
        for key, ver in started:
            r = conn.execute("SELECT net_usd, trades, detail FROM strategy_metrics WHERE strategy_key=? AND version=? AND phase=? AND trades > 0 "
                             "ORDER BY id", (key, ver, phase)).fetchall()
            old, new = [x for x in r if name not in (x[2] or "")], [x for x in r if name in (x[2] or "")]
            if old and new:
                pairs.append((old[-1][0] / old[-1][1] / size, new[-1][0] / new[-1][1] / size))
        line(label, pairs)
    old = {}
    for src, key, ver, row in conn.execute("SELECT source, strategy_key, version, row FROM superseded_results WHERE correction=? AND source IN "
                                           "('survivorship_backtests', 'holdout_results') ORDER BY id", (name,)):
        d = json.loads(row)
        if d.get("per_trade") is not None and d.get("mode") in (None, "zero"):
            old[(src, key, ver)] = float(d["per_trade"])
    since = conn.execute("SELECT MIN(at) FROM superseded_results WHERE correction=?", (name,)).fetchone()[0]
    for src, label, q in (("survivorship_backtests", "2016-2019, failures at zero", "SELECT strategy_key, version, per_trade FROM survivorship_backtests "
                           "WHERE mode='zero' AND computed_at >= ? AND per_trade IS NOT NULL"),
                          ("holdout_results", "2023 on", "SELECT strategy_key, version, per_trade FROM holdout_results WHERE evaluated_at >= ? "
                           "AND per_trade IS NOT NULL")):
        if since and _has(conn, src):
            line(label, [(old[(src, k, v)], float(x)) for k, v, x in conn.execute(q, (since,)) if (src, k, v) in old])
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--reopen", action="store_true")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--name", choices=sorted(CORRECTIONS), default="market_values", help="which correction")
    ap.add_argument("--limit", type=int)
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", force=True)
    from universe import load_config
    cfg = load_config()
    conn = sqlite3.connect(cfg["database"]["market_data_path"], timeout=120)
    conn.row_factory = sqlite3.Row
    if a.run:
        print(run(conn, cfg, a.name, a.limit))
    if a.reopen:
        print(reopen(conn, cfg, a.name, a.limit))
    if a.report or a.run:
        print(report(conn, a.name))
    return 0


if __name__ == "__main__":
    sys.exit(main())
