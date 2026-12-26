"""
HOW a strategy makes its money (Addendum I, point 4). For each possible real-money strategy, from its own simulated trades
since 2007: how often it wins, how large its wins and losses are, how long it holds, how its trades end, in which years and
which market it earns, how much of the profit comes from a few large winners, and what each condition of its entry rule
adds. Measurement only: nothing here decides whether a strategy is good.

2023 on is left out for a strategy that has not had its one look at it (holdout.py), as in the stress battery.
Kept in `strategy_how`, one row a strategy; a row is made again after `KEEP_DAYS`.

    ./run_bounded.sh ./venv/bin/python how_it_earns.py --run [--limit 15]
    ./venv/bin/python how_it_earns.py --report [--limit 30] [--write]     # reports/how_strategies_earn.md
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import json
import logging
import sqlite3
import sys
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd

log = logging.getLogger("how")
KEEP_DAYS, TOP, MAX_CONDITIONS = 90, 0.05, 6
ENDS = {"stop_loss": "stop", "trailing_stop": "trailing stop", "take_profit": "profit target", "exit_rule": "exit rule",
        "max_hold": "time limit"}


def init(conn) -> None:
    conn.execute("""CREATE TABLE IF NOT EXISTS strategy_how (
        strategy_key TEXT NOT NULL, version INTEGER NOT NULL, as_of TEXT NOT NULL, trades INTEGER, profile TEXT NOT NULL,
        PRIMARY KEY (strategy_key, version))""")
    conn.commit()


def conditions(entry: dict) -> list:
    """The parts joined by AND at the top of an entry rule."""
    if entry.get("op") != "and":
        return [entry]
    return [c for a in entry["args"] for c in conditions(a)]


def without(entry: dict) -> list:
    """[(the condition in words, the rule without it)], empty when there is only one."""
    import functools
    import genome as gn
    cs = conditions(entry)
    if not 1 < len(cs) <= MAX_CONDITIONS:
        return []
    both = lambda a, b: {"op": "and", "args": [a, b]}         # noqa: E731
    return [(gn.describe(c), functools.reduce(both, cs[:i] + cs[i + 1:])) for i, c in enumerate(cs)]


def one_panel(g: dict, panel, cm, size: float, cap: int) -> tuple:
    """(its trades as a table, {condition left out: [trades, sum of returns]}) on one stretch of years."""
    import simulator
    r = simulator.simulate(g, panel, cm, size, max_entries=cap)
    f = simulator.trades_frame(r, panel)
    if len(f):
        f = pd.DataFrame({"entry_date": pd.to_datetime(f["entry_date"]), "ticker": f["ticker"], "ret": f["net_pnl_usd"] / size,
                          "held": np.asarray(r["exit_offset"]) - 1, "end": f["exit_reason"]})
    parts = {}
    for name, entry in without(g["entry"]):
        q = simulator.simulate({**g, "entry": entry}, panel, cm, size, max_entries=cap)
        parts[name] = [q["n_trades"], float(np.sum(q["pnl_series"])) / size]
    return f, parts


def profile(t: pd.DataFrame, parts: dict | None = None, tagged: pd.DataFrame | None = None) -> dict:
    """The figures. Returns are fractions of the money put into a trade, after costs."""
    r = t["ret"].to_numpy()
    win, loss, total = r[r > 0], r[r <= 0], float(r.sum())
    best = np.sort(r)[::-1][:max(1, int(round(len(r) * TOP)))]
    by = lambda g: {str(k): {"trades": int(len(x)), "per_trade": float(x["ret"].mean()), "sum": float(x["ret"].sum())} for k, x in g}   # noqa: E731
    p = {"trades": int(len(t)), "per_trade": float(r.mean()), "median": float(np.median(r)), "win_rate": float((r > 0).mean()),
         "win": float(win.mean()) if len(win) else None, "loss": float(loss.mean()) if len(loss) else None,
         "held": float(t["held"].median()), "names": int(t["ticker"].nunique()), "first": str(t["entry_date"].min())[:10],
         "last": str(t["entry_date"].max())[:10], "without_best": float((total - best.sum()) / max(1, len(r) - len(best))),
         "ends": by(t.groupby("end")), "years": by(t.groupby(t["entry_date"].dt.year)), "conditions": {}}
    p["regimes"] = by(tagged.groupby("state")) if tagged is not None and len(tagged) else {}
    for name, (n, s) in (parts or {}).items():
        if n:
            p["conditions"][name] = {"trades": int(n), "per_trade": s / n, "adds": p["per_trade"] - s / n}
    return p


def words(p: dict) -> str:
    """The profile in plain English."""
    if p["win"] is None or p["loss"] is None:
        shape = f"It won {p['win_rate']:.0%} of its trades."
    else:
        why = ("often and with larger wins than losses" if p["win_rate"] > .5 and p["win"] > -p["loss"] else
               "by winning often; its losses are the larger ones" if p["win_rate"] > .5 else
               "with few but larger wins")
        shape = (f"It earns {why}: {p['win_rate']:.0%} of trades win, a win is {p['win']:+.1%} and a loss {p['loss']:+.1%} on average.")
    if p["per_trade"] <= 0:
        shape = "It lost money. " + shape.replace("It earns ", "It wins ", 1)
    L = [f"{p['per_trade']:+.2%} a trade over {p['trades']:,} trades, held {p['held']:.0f} sessions.", shape]
    good = sum(y["sum"] > 0 for y in p["years"].values())
    L.append(f"Money made in {good} of {len(p['years'])} years.")
    L.append(f"Without its best {TOP:.0%} of trades it makes {p['without_best']:+.2%} a trade.")
    e = {k: v for k, v in p["ends"].items() if v["trades"] >= 0.02 * p["trades"]}
    L.append("Trades end by " + ", ".join(f"{ENDS.get(k, k)} {v['trades'] / p['trades']:.0%} ({v['per_trade']:+.1%})" for k, v in
                                       sorted(e.items(), key=lambda x: -x[1]["trades"])) + ".")
    if len(p["regimes"]) > 1:
        r = sorted(((k, v) for k, v in p["regimes"].items() if v["trades"] >= 30), key=lambda x: -x[1]["per_trade"])
        if len(r) > 1:
            L.append(f"Best market: {r[0][0]} ({r[0][1]['per_trade']:+.2%} a trade); worst: {r[-1][0]} ({r[-1][1]['per_trade']:+.2%}).")
    if p["conditions"]:
        c = sorted(p["conditions"].items(), key=lambda x: -x[1]["adds"])
        L.append("What each condition adds to a trade: " + "; ".join(f"`{k}` {v['adds']:+.2%}" for k, v in c) + ".")
    return " ".join(L)


def measure(conn, cfg, items: list) -> dict:
    """{(key, version): profile} for stress_battery.sleeve() items that are rules on stocks."""
    import gc
    import costs
    import factory_pipeline as fp
    import regime_map
    import storage
    from stress_battery import CHUNKS, MAX_TRADES
    cm, size = costs.CostModel(cfg), float(cfg["risk"]["position_size_usd"])
    frames, parts = {(s["key"], s["version"]): [] for s in items}, {(s["key"], s["version"]): {} for s in items}
    for a, b in CHUNKS:
        todo = [s for s in items if s["end"] >= a]
        if not todo:
            continue
        gs = [s["genome"] for s in todo]
        p = fp.panel(conn, cfg, (a, b or todo[0]["end"]), any(fp._needs_fund({}, g) for g in gs), cols=storage.columns_read(gs))
        if p is None:
            continue
        for s in todo:
            k = (s["key"], s["version"])
            f, q = one_panel(s["genome"], p, cm, size, MAX_TRADES)
            if len(f):
                frames[k].append(f)
            for name, (n, tot) in q.items():
                x = parts[k].setdefault(name, [0, 0.0])
                x[0], x[1] = x[0] + n, x[1] + tot
        fp._PANELS.clear()
        del p
        gc.collect()
    out = {}
    for k, fs in frames.items():
        if fs:
            t = pd.concat(fs, ignore_index=True)
            out[k] = profile(t, parts[k], regime_map.tag(conn, t))
    return out


def waiting(conn, limit: int) -> list:
    """The best contenders without a fresh profile, as stress_battery.sleeve() items."""
    import contenders
    import stress_battery as sb
    init(conn)
    old = (datetime.now(timezone.utc) - timedelta(days=KEEP_DAYS)).isoformat()
    have = {(r[0], int(r[1])) for r in conn.execute("SELECT strategy_key, version FROM strategy_how WHERE as_of >= ?", (old,))}
    out = []
    for key, ver in contenders.stored(conn):
        if (key, ver) in have:
            continue
        s = sb.sleeve(conn, "contender", key, ver)
        if s["kind"] == "genome":
            out.append(s)
        if len(out) >= limit:
            break
    return out


def run(conn, cfg, limit: int = 15) -> int:
    init(conn)
    items = waiting(conn, limit)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    got = measure(conn, cfg, items) if items else {}
    for s in items:                                           # no trades: stored too, or it would be tried every time
        k = (s["key"], s["version"])
        p = got.get(k) or {"trades": 0}
        conn.execute("INSERT OR REPLACE INTO strategy_how VALUES (?,?,?,?,?)", (*k, now, p["trades"], json.dumps(p)))
    conn.commit()
    return len(items)


def of(conn, key: str, ver: int) -> dict | None:
    init(conn)
    r = conn.execute("SELECT profile FROM strategy_how WHERE strategy_key=? AND version=? AND trades > 0", (key, ver)).fetchone()
    return json.loads(r[0]) if r else None


def render(conn, limit: int = 30) -> str:
    import contenders
    names = {(r[0], int(r[1])): r[2] for r in conn.execute("SELECT strategy_key, version, name FROM contenders")} \
        if contenders.stored(conn, 1) else {}
    L, n = ["# How the best contenders make their money", "",
            "From each strategy's own simulated trades since 2007, after costs, bought at the next open. History, not a forecast.", ""], 0
    for i, (key, ver) in enumerate(contenders.stored(conn), 1):
        p = of(conn, key, ver)
        if p:
            L += [f"**{i}. {names.get((key, ver)) or key}** (`{key}` v{ver}, {p['first'][:4]}-{p['last'][:4]})  ", words(p), ""]
            n += 1
        if n >= limit:
            break
    return "\n".join(L if n else L + ["Nothing measured yet."])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--limit", type=int)
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s", force=True)
    from universe import load_config
    cfg = load_config()
    conn = sqlite3.connect(cfg["database"]["market_data_path"], timeout=120)
    conn.row_factory = sqlite3.Row
    if a.run:
        print(run(conn, cfg, a.limit or 15), "strategies measured")
    if a.report or a.write or not a.run:
        txt = render(conn, a.limit or 30)
        if a.write:
            from pathlib import Path
            Path("reports/how_strategies_earn.md").write_text(txt + "\n")
        print(txt if not a.write else "reports/how_strategies_earn.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
