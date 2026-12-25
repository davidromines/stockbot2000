"""
Which t is honest when trades overlap? (Stage AJ, docs/OVERLAP_T_PLAN.md; the rules there were fixed before the run.)

    --register   write the test down (experiment_registry, `overlap_t_v1`)
    --run        funds of random stocks with no skill, four ways to count the evidence, one chosen. Once.
    --report     the stored result

The four t's are pure functions on one fund's trades, so the rotation can use the chosen one on real paper funds.
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import hashlib
import json
import math
import sqlite3
import sys
from pathlib import Path
from statistics import NormalDist

import numpy as np
import pandas as pd

EXP = "overlap_t_v1"
METHODS = ("entry", "overlap", "daily", "blocks")
WINDOWS, HOLDS, PICKS = (60, 120, 250), (5, 21, 40, 60), (2, 5)
LEVELS, SLACK, EDGE = (0.05, 0.005), 1.5, 0.0010
SIMS, BLOCK, SEED, START, N_STOCKS = 4000, 10, 20261225, "2007-01-01", 1500


def _t(x) -> float:
    x = np.asarray(x, dtype=float)
    sd = x.std(ddof=1) if len(x) > 2 else 0.0
    return float(x.mean() / (sd / math.sqrt(len(x)))) if sd > 0 else float("nan")


def entry_t(rets: np.ndarray, start: np.ndarray) -> tuple:
    """Today's rule: every entry date is separate evidence. (t, None): judged against the normal curve, as it is live."""
    return _t([rets[start == d].mean() for d in np.unique(start)]), None


def overlap_t(rets: np.ndarray, start: np.ndarray, end: np.ndarray) -> tuple:
    """Entry dates weighted by how much of their holding time is shared. Degrees of freedom: the number of dates that
    would not overlap, less one. `end` is the first session no longer held."""
    d = np.unique(start)
    m = np.array([rets[start == x].mean() for x in d])
    e = np.array([end[start == x].mean() for x in d])
    held = np.maximum(e - d, 1)
    both = np.clip(np.minimum.outer(e, e) - np.maximum.outer(d, d), 0, None)
    k = np.minimum(both / np.sqrt(np.outer(held, held)), 1.0)
    np.fill_diagonal(k, 1.0)
    n, u = len(d), m - m.mean()
    df, var = n * n / k.sum() - 1, float(u @ k @ u) / n ** 2
    return (float(m.mean() / math.sqrt(var)) if var > 0 and df >= 1 else float("nan")), df


def daily_t(pnl: np.ndarray) -> tuple:
    """`pnl` is the profit of each session on everything held, first entry to now."""
    return _t(pnl), len(pnl) - 1


def blocks_t(pnl: np.ndarray, hold: float) -> tuple:
    """Stretches as long as the usual holding time, counted back from now; the short one left at the start is dropped."""
    L = max(int(round(hold)), 1)
    n = len(pnl) // L
    return (_t(pnl[len(pnl) - n * L:].reshape(n, L).sum(axis=1)) if n >= 3 else float("nan")), n - 1


def p_value(t: float, df: float | None) -> float:
    """Chance of a t this high with no skill. A record that cannot be measured has shown nothing: 1."""
    if t != t:
        return 1.0
    if df is None:
        return 1 - NormalDist().cdf(t)
    from forward_stats import t_pvalue_one_sided
    return t_pvalue_one_sided(t, df) if df > 0 else 1.0


def panel(conn) -> np.ndarray:
    """Daily returns (sessions x stocks) of a fixed random draw of stocks priced all the way, each one's own average removed."""
    days = [r[0] for r in conn.execute("SELECT date FROM prices WHERE ticker='SPY' AND date>=? ORDER BY date", (START,))]
    names = [r[0] for r in conn.execute(
        "SELECT p.ticker FROM prices p JOIN symbols s ON s.ticker=p.ticker WHERE p.date>=? AND s.security_type='common_stock' "
        "AND s.data_quality IS NULL GROUP BY p.ticker HAVING COUNT(*)>=? AND MIN(p.close)>=1 ORDER BY p.ticker",
        (START, int(len(days) * 0.99)))]
    rng = np.random.default_rng(SEED)
    names = sorted(rng.choice(names, min(N_STOCKS, len(names)), replace=False))
    parts = [pd.read_sql_query(f"SELECT ticker, date, close FROM prices WHERE date>=? AND ticker IN ({','.join('?' * len(b))})",
                               conn, params=[START, *b]) for b in (names[i:i + 300] for i in range(0, len(names), 300))]
    c = pd.concat(parts).pivot(index="date", columns="ticker", values="close").reindex(days).ffill()
    r = c.pct_change(fill_method=None).iloc[1:].fillna(0.0).clip(-0.5, 1.0).to_numpy(float)
    return r - r.mean(axis=0)


def fund(rng, W: int, hold: int, picks: int, n_stocks: int) -> tuple:
    """(entry session, first session no longer held, stock) of every trade of one random fund; the last ones are still open."""
    start = np.repeat(np.arange(0, W - 1, max(1, W // 40)), picks)
    length = rng.integers(max(1, math.ceil(hold / 2)), int(hold * 1.5) + 1, len(start))
    return start, np.minimum(start + length, W), rng.integers(0, n_stocks, len(start))


def measure(R: np.ndarray, start, end, stock, hold: float, edge: float = 0.0) -> dict:
    """The four p-values of one fund on the sessions `R` (rows) it lived through."""
    s = np.arange(len(R))[:, None]
    held = (s >= start) & (s < end)
    v = np.cumprod(1 + (R[:, stock] + edge) * held, axis=0)
    rets = v[-1] - 1
    pnl = np.diff(np.vstack([np.ones(len(stock)), v]), axis=0).sum(axis=1)
    return {"entry": p_value(*entry_t(rets, start)), "overlap": p_value(*overlap_t(rets, start, end)),
            "daily": p_value(*daily_t(pnl)), "blocks": p_value(*blocks_t(pnl, hold))}


def simulate(R: np.ndarray, sims: int = SIMS, shuffled: bool = True, edge: float = 0.0, windows=WINDOWS, holds=HOLDS,
             picks=PICKS) -> list:
    """One row per case and method: the share of funds under each level."""
    rng, T, out = np.random.default_rng(SEED), len(R), []
    for W in windows:
        for hold in holds:
            for k in picks:
                p = {m: [] for m in METHODS}
                for _ in range(sims):
                    if shuffled:
                        at = rng.integers(0, T, math.ceil(W / BLOCK))
                        days = ((at[:, None] + np.arange(BLOCK)) % T).ravel()[:W]
                    else:
                        days = rng.integers(0, T - W) + np.arange(W)
                    a, b, stock = fund(rng, W, hold, k, R.shape[1])
                    for m, x in measure(R[days], a, b, stock, hold, edge).items():
                        p[m].append(x)
                out += [{"window": W, "hold": hold, "picks": k, "method": m,
                         **{str(q): float(np.mean(np.array(p[m]) <= q)) for q in LEVELS}} for m in METHODS]
    return out


def choose(luck: list, skill: list) -> dict:
    """The rule in the plan: honest in every case at every level, then the most often right."""
    worst = {m: max(r[str(q)] / q for r in luck for q in LEVELS if r["method"] == m) for m in METHODS}
    power = {m: float(np.mean([r[str(LEVELS[1])] for r in skill if r["method"] == m])) for m in METHODS}
    honest = [m for m in METHODS if worst[m] <= SLACK]
    return {"worst": worst, "power": power, "honest": honest, "chosen": max(honest, key=power.get) if honest else None}


def register(conn) -> dict:
    import experiment_registry as er
    try:
        return er.get(conn, EXP)
    except er.RegistryError:
        pass
    latest = conn.execute("SELECT MAX(date) FROM prices WHERE ticker='SPY'").fetchone()[0]
    er.create(conn, EXP, "Some way of counting overlapping trades lets skill-less funds pass no more often than its bar says.",
              "claude (owner 2026-12-25: keep building; Stage AJ)",
              {"primary_metric": "share of skill-less funds that pass", "universe": f"{N_STOCKS} random common stocks priced throughout",
               "entry_rule": "random stocks on staggered dates", "exit_rule": "a random holding time around the stated one",
               "holding_period": list(HOLDS), "cost_assumptions": "none: the true profit is set to zero",
               "evaluation_period": f"{START} to {latest}, days reshuffled in runs of {BLOCK}", "data_version": f"prices to {latest}",
               "sample_size": f"{SIMS} funds a case, seed {SEED}", "stopping_rule": "one run", "holdout_policy": "no strategy is tested",
               "pass_rule": {"levels": LEVELS, "slack": SLACK, "edge": EDGE, "windows": WINDOWS, "holds": HOLDS, "picks": PICKS},
               "code": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:16]})
    er.register(conn, EXP)
    return er.get(conn, EXP)


def render(res: dict) -> str:
    c = res["choice"]
    L = ["Share of skill-less funds that pass, by record length and holding time (both in sessions).", ""]
    for q in LEVELS:
        L += [f"**Bar meant to let {q:.1%} through**", "", "| record | held | " + " | ".join(METHODS) + " |", "|---|---|" + "---:|" * len(METHODS)]
        for W in WINDOWS:
            for h in HOLDS:
                f = lambda m: max(r[str(q)] for r in res["luck"] if (r["window"], r["hold"], r["method"]) == (W, h, m))      # noqa: E731, B023
                L.append(f"| {W} | {h} | " + " | ".join(f"{f(m):.1%}" for m in METHODS) + " |")
        L.append("")
    L += ["| | " + " | ".join(METHODS) + " |", "|---|" + "---:|" * len(METHODS),
          "| worst case, times what the bar promises | " + " | ".join(f"{c['worst'][m]:.1f}x" for m in METHODS) + " |",
          f"| finds a real edge ({EDGE:.2%} a day) at the {LEVELS[1]:.1%} bar | " + " | ".join(f"{c['power'][m]:.0%}" for m in METHODS) + " |",
          "| honest | " + " | ".join("yes" if m in c["honest"] else "no" for m in METHODS) + " |", "", f"Chosen: **{c['chosen'] or 'none'}**"]
    return "\n".join(L)


def main(argv=None) -> int:
    import experiment_registry as er
    from universe import load_config
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for f in ("register", "run", "report"):
        ap.add_argument(f"--{f}", action="store_true")
    a = ap.parse_args(argv)
    runtime.be_nice()
    conn = sqlite3.connect(load_config()["database"]["market_data_path"], timeout=120)
    conn.row_factory = sqlite3.Row
    e = register(conn) if a.register or a.run else er.get(conn, EXP)
    if a.run:
        if e["status"] == er.COMPLETE:
            raise SystemExit(f"{EXP} is {e['status']}: it runs once")
        if e["status"] == er.REGISTERED:
            er.start(conn, EXP)
        R = panel(conn)
        res = {"stocks": R.shape[1], "sessions": R.shape[0], "luck": simulate(R), "skill": simulate(R, edge=EDGE),
               "real_days": simulate(R, sims=1000, shuffled=False)}
        res["choice"] = choose(res["luck"], res["skill"])
        er.complete(conn, EXP, res, f"honest: {', '.join(res['choice']['honest']) or 'none'}; chosen: {res['choice']['chosen'] or 'none'}")
        e = er.get(conn, EXP)
    print(f"{EXP}: {e['status']}")
    if e.get("results"):
        print(render(json.loads(e["results"]) if isinstance(e["results"], str) else e["results"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
