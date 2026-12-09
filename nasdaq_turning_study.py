"""
Can the Nasdaq switching slot anticipate a momentum change instead of reacting to it? (owner 2026-12-09: "research on
the internet and academic papers ... make the change in anticipation of the momentum change"). Registered experiment
`nasdaq_turning_points_v1`; the rules below were written before any result.

The literature's best-supported answer is not a forecast but a FASTER signal read beside the slow one:
  Goulding, Harvey & Mazzoleni (2023), "Momentum Turning Points", Journal of Financial Economics 149: slow (12-month) and
  fast (1-month) time-series momentum; when they disagree the market is at a possible turning point ("Correction":
  slow long / fast short; "Rebound": slow short / fast long); an intermediate-speed blend beats either speed, and after a
  Rebound the fast signal is the better guide. Moving-average crosses (Zakamulin; Brock, Lakonishok & LeBaron 1992) earn
  mostly by sidestepping deep bear markets, with a weak edge after costs in recent decades.

RULES (QQQ = bull leg, PSQ = bear leg, signal on QQQ's close, trade at the next open):
  baseline   the live rule: QQQ while its 120-session return is positive, else PSQ; at most one switch per 20 sessions
  ghm_blend  monthly: slow (252-session) and fast (21-session) returns both up -> QQQ; both down -> PSQ; disagree -> cash
  ghm_state  monthly: PSQ only when slow and fast are both down (Bear); Bull, Correction and Rebound -> QQQ
  sma_50_200 daily: QQQ while its 50-day average is above its 200-day average, else PSQ
  sma_10_50  daily: QQQ while its 10-day average is above its 50-day average, else PSQ
Costs: the project's cost model, a round trip per leg switch, half per move into or out of cash; cash earns nothing.
Periods: 2007-2019 and 2020-latest, reported separately. Pass: a rule beats the baseline's CAGR in BOTH periods with a
CAGR above zero in both.

    ./run_bounded.sh ./venv/bin/python nasdaq_turning_study.py [--complete]
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import json
import sqlite3
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

import costs as costs_mod
import experiment_registry as er
from universe import load_config

EXPERIMENT = "nasdaq_turning_points_v1"
PERIODS = {"2007-2019": ("2007-01-01", "2019-12-31"), "2020-latest": ("2020-01-01", None)}
RULES = ("baseline", "ghm_blend", "ghm_state", "sma_50_200", "sma_10_50")
SPEC = {
    "universe": "QQQ (bull leg) and PSQ (bear leg), signal on QQQ's adjusted close",
    "entry_rule": "baseline roc120/min_hold 20; ghm_blend; ghm_state; sma_50_200; sma_10_50 (see module docstring)",
    "exit_rule": "the rule's next state; the slot holds one leg or cash",
    "holding_period": "until the rule's state changes",
    "cost_assumptions": "costs.CostModel round trip at $20M/day per leg switch, half per move into or out of cash",
    "evaluation_period": "2007-01-01..2019-12-31 and 2020-01-01..latest, separately",
    "primary_metric": "CAGR of $100 per period",
    "data_version": "prices table (adjusted daily open/close) as of the run",
    "stopping_rule": "one run, every rule reported",
    "sample_size": "every session in both periods",
    "holdout_policy": "no holdout beyond the period split; 4 rules against the baseline",
    "pass_rule": "beats the baseline's CAGR in both periods and is above zero in both",
}
HYPOTHESIS = ("A faster or blended momentum signal on QQQ (Goulding-Harvey-Mazzoleni slow/fast states, or a moving-average "
              "cross) switches the Nasdaq slot earlier and earns more than the live 120-session rule in both 2007-2019 "
              "and 2020-latest.")


def load(conn, start: str, end: str) -> pd.DataFrame:
    df = pd.read_sql_query('SELECT ticker, date, "open" AS open, close FROM prices WHERE ticker IN (\'QQQ\', \'PSQ\') '
                           'AND date BETWEEN ? AND ? AND close > 0', conn, params=(start, end))
    w = df.pivot(index="date", columns="ticker", values=["open", "close"])
    w.columns = [f"{a}_{b}" for a, b in w.columns]
    return w.dropna().sort_index()


def states(w: pd.DataFrame) -> dict:
    """Each rule's wanted holding per session ('QQQ' | 'PSQ' | None for cash), decided on that session's close."""
    c = w["close_QQQ"]
    slow, fast = c / c.shift(252) - 1, c / c.shift(21) - 1
    month_end = pd.Series(pd.to_datetime(w.index).to_period("M"), index=w.index)
    is_me = month_end != month_end.shift(-1)

    def monthly(fn):
        """The state decided at each month-end close, held until the next month-end; None (cash) before it exists."""
        vals, cur = [], None
        for a, b, me in zip(slow, fast, is_me):
            if me and not (np.isnan(a) or np.isnan(b)):
                cur = fn(a, b)
            vals.append(None if cur in (None, "CASH") else cur)
        return pd.Series(vals, index=w.index, dtype=object)

    out = {
        "ghm_blend": monthly(lambda a, b: "QQQ" if a > 0 and b > 0 else "PSQ" if a <= 0 and b <= 0 else "CASH"),
        "ghm_state": monthly(lambda a, b: "PSQ" if a <= 0 and b <= 0 else "QQQ"),
        "sma_50_200": pd.Series(np.where(c.rolling(50).mean() > c.rolling(200).mean(), "QQQ", "PSQ"), index=w.index)
                      .where(c.rolling(200).mean().notna()),
        "sma_10_50": pd.Series(np.where(c.rolling(10).mean() > c.rolling(50).mean(), "QQQ", "PSQ"), index=w.index)
                     .where(c.rolling(50).mean().notna()),
    }
    roc = c / c.shift(120) - 1                       # the live rule, with its 20-session minimum hold
    base, held, last = [], None, -10**9
    for i, r in enumerate(roc):
        want = None if np.isnan(r) else ("QQQ" if r > 0 else "PSQ")
        if want is not None and want != held and i - last >= 20:
            held, last = want, i
        base.append(held)
    out["baseline"] = pd.Series(base, index=w.index, dtype=object)
    return out


def simulate(w: pd.DataFrame, want: pd.Series, dates: pd.Index, cm, capital: float = 100.0) -> dict:
    """Hold what `want` said at the previous close, from this open; cash earns nothing."""
    want = want.reindex(w.index)
    o = {g: w[f"open_{g}"] for g in ("QQQ", "PSQ")}
    c = {g: w[f"close_{g}"] for g in ("QQQ", "PSQ")}
    idx = [w.index.get_loc(d) for d in dates]
    equity, held, shares, switches = capital, None, 0.0, 0
    curve = []
    for k in idx[1:]:
        tgt = want.iloc[k - 1]
        tgt = tgt if isinstance(tgt, str) else None
        if held is not None:
            equity = shares * o[held].iloc[k]
        if tgt != held:
            if held is not None:
                equity -= cm.round_trip(equity, dollar_volume=20_000_000, shares=shares) / (2 if tgt is None else 1)
            elif tgt is not None and switches > 0:
                equity -= cm.round_trip(equity, dollar_volume=20_000_000, shares=0) / 2
            switches += 1
            held = tgt
            shares = equity / o[held].iloc[k] if held else 0.0
        if held is not None:
            equity = shares * c[held].iloc[k]
        curve.append(equity)
    eq = np.array(curve)
    years = max((pd.Timestamp(dates[-1]) - pd.Timestamp(dates[0])).days / 365.25, 1e-9)
    return {"cagr": float((equity / capital) ** (1 / years) - 1) if equity > 0 else -1.0, "final": float(equity),
            "max_dd": float(np.max(1 - eq / np.maximum.accumulate(eq))), "switches": switches,
            "cash_share": float(np.mean([not isinstance(want.iloc[k - 1], str) for k in idx[1:]]))}


def run(conn, cfg) -> list:
    cm = costs_mod.CostModel(cfg)
    latest = conn.execute("SELECT MAX(date) FROM prices WHERE ticker='QQQ'").fetchone()[0]
    w = load(conn, "2005-01-01", latest)
    st = states(w)
    rows = []
    for label, (a, b) in PERIODS.items():
        dates = w.loc[a:(b or latest)].index
        for rule in RULES:
            rows.append({"rule": rule, "period": label, **simulate(w, st[rule], dates, cm)})
    return rows


def render(rows: list) -> tuple:
    by = {(r["rule"], r["period"]): r for r in rows}
    passed = [r for r in RULES if r != "baseline" and all(
        by[(r, p)]["cagr"] > by[("baseline", p)]["cagr"] and by[(r, p)]["cagr"] > 0 for p in PERIODS)]
    L = [f"# Nasdaq slot: anticipate or react — {date.today().isoformat()} (`{EXPERIMENT}`)", "",
         "QQQ (up) / PSQ (down) / cash, signal on QQQ's close, trade at the next open, after modelled costs.", "",
         "| rule | 2007-2019 CAGR | max DD | switches | 2020-latest CAGR | max DD | switches | in cash |",
         "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for r in RULES:
        a, b = by[(r, "2007-2019")], by[(r, "2020-latest")]
        L.append(f"| {r}{' (live)' if r == 'baseline' else ''} | {a['cagr']:+.1%} | {a['max_dd']:.0%} | {a['switches']} | "
                 f"{b['cagr']:+.1%} | {b['max_dd']:.0%} | {b['switches']} | {b['cash_share']:.0%} |")
    L += ["", f"Passes the registered rule (beats the live rule in both periods, above zero in both): "
              f"**{', '.join(passed) or 'none'}**"]
    return "\n".join(L), passed


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--complete", action="store_true")
    a = ap.parse_args(argv)
    cfg = load_config()
    conn = sqlite3.connect(cfg["database"]["market_data_path"], timeout=60)
    conn.row_factory = sqlite3.Row
    try:
        e = er.get(conn, EXPERIMENT)
    except Exception:                                            # noqa: BLE001
        e = None
    if not e:
        er.create(conn, EXPERIMENT, HYPOTHESIS, "Claude (owner request 2026-12-09)", SPEC)
        er.register(conn, EXPERIMENT)
    if er.get(conn, EXPERIMENT)["status"] == er.REGISTERED:
        er.start(conn, EXPERIMENT)
    rows = run(conn, cfg)
    text, passed = render(rows)
    print(text)
    Path(f"reports/nasdaq_turning_{date.today().isoformat()}.md").write_text(text + "\n")
    Path("data/nasdaq_turning.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    if a.complete:
        er.complete(conn, EXPERIMENT, {"rows": rows, "passed": passed},
                    f"passed: {', '.join(passed) or 'none'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
