"""
Stops for the switching-fund slots (owner 2026-12-08: "analyze how their stop losses are built and if changing the
trailing stop loss and regular stop loss would improve profitability"). Registered experiment `pair_stop_study_v1`.

HOW THE STOPS ARE BUILT TODAY
------------------------------
The paper funds (pair_funds.py) have NO stop: each is fully invested in one leg of a bull/bear ETF pair, switching when
its signal ETF's rate of change over `param` sessions changes sign (at most once every `min_hold` sessions), signal at
the close, trade at the next open. A real-money slot must have a price stop (Addendum A §15), so the slot adds one:
entry - 3 x ATR(14) of the leg at entry (slots.pair_risk), fixed below the entry, lifted to 6 x ATR by
slots.wide_stop (owner 12-07). After a stop the slot waits slots.reentry_cooldown_sessions (5), then buys whatever leg
the fund holds. A fund switch sells the old leg and buys the new one at the next open.

WHAT THIS MEASURES
------------------
That slot, day by day on real ETF bars: no stop (the fund as recorded), fixed stops entry - m x ATR, and trailing stops
highest high since entry - m x ATR(entry), m in 2..8; a stop fills at the stop or at the open if the day opened below
it (the live monitor checks every 5 minutes; daily lows stand in for that). Costs: the project's cost model, one round
trip per fund switch (as run_switch) and half a round trip per stop exit and per re-entry. Periods: 2010-2019 (where
each fund's rule was chosen) and 2020 to the latest bar, reported separately. The no-stop variant must reproduce
erx_momentum.run_switch to the cent, or the study stops.

    ./run_bounded.sh ./venv/bin/python pair_stop_study.py            # run, print, write the report
    ./run_bounded.sh ./venv/bin/python pair_stop_study.py --complete # also record the result in the registry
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
from erx_momentum import METHODS, run_switch
from pair_momentum import load_pair
from universe import load_config

EXPERIMENT = "pair_stop_study_v1"
FUNDS = ("nasdaq_1x", "energy_2x")
PERIODS = {"2010-2019": ("2010-01-01", "2019-12-31"), "2020-latest": ("2020-01-01", None)}
LIVE = ("fixed", 6.0)
VARIANTS = [("none", None)] + [("fixed", m) for m in (2.0, 3.0, 4.0, 6.0, 8.0)] + \
           [("trailing", m) for m in (2.0, 3.0, 4.0, 6.0, 8.0)]
COOLDOWN = 5
SPEC = {
    "universe": "the two owner-pinned switching funds: nasdaq_1x (QQQ/PSQ on QQQ roc 120, min_hold 20) and energy_2x "
                "(ERX/ERY on XLE roc 40, min_hold 10), their registered rules unchanged",
    "entry_rule": "the slot holds the fund's leg from the next open after the signal close; after a stop it waits 5 "
                  "sessions, then buys the fund's current leg",
    "exit_rule": "the fund's switch (next open), or the variant's stop: none; fixed entry - m*ATR14(entry); trailing "
                 "highest high since entry - m*ATR14(entry); m in {2,3,4,6,8}; fill at the stop, or the open if below",
    "holding_period": "until the fund switches or the stop fires",
    "cost_assumptions": "costs.CostModel round trip at $20M/day per fund switch (as erx_momentum.run_switch), half a "
                        "round trip per stop exit and per re-entry",
    "evaluation_period": "2010-01-01..2019-12-31 and 2020-01-01..latest bar, each reported separately",
    "primary_metric": "CAGR of a $100 slot per period",
    "data_version": "prices table (adjusted daily OHLC), as of the run",
    "stopping_rule": "one run over the full grid; every variant reported",
    "sample_size": "every session in both periods",
    "holdout_policy": "no holdout beyond the period split; 11 variants x 2 funds are looked at, so a pass is a lead",
    "pass_rule": "a variant is adoptable for a fund if its CAGR beats the live setting (fixed 6x ATR) in BOTH periods "
                 "and its max drawdown is no more than 5 points worse in either",
}
HYPOTHESIS = ("For the two pinned switching-fund slots, a different stop (fixed or trailing, 2-8 x ATR) earns more than "
              "the live fixed 6x ATR stop in both 2010-2019 and 2020-latest.")


def load(conn, bull: str, bear: str, sig: str, start: str, end: str) -> pd.DataFrame:
    tick = tuple({bull, bear, sig})
    df = pd.read_sql_query(f'SELECT ticker, date, "open" AS open, high, low, close FROM prices WHERE ticker IN '
                           f'({",".join("?" * len(tick))}) AND date BETWEEN ? AND ? AND close > 0', conn,
                           params=(*tick, start, end))
    w = df.pivot(index="date", columns="ticker", values=["open", "high", "low", "close"])
    w.columns = [f"{a}_{b}" for a, b in w.columns]
    return w.dropna().sort_index()


def atr14(w: pd.DataFrame, leg: str) -> pd.Series:
    h, l, c = w[f"high_{leg}"], w[f"low_{leg}"], w[f"close_{leg}"]
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    return tr.rolling(14).mean()


def simulate(w: pd.DataFrame, dates: pd.Index, bull: str, bear: str, bullish: pd.Series, min_hold: int, cm,
             kind: str, mult: float | None, cooldown: int = COOLDOWN, capital: float = 100.0) -> dict:
    """The slot over `dates` (a period's sessions). w holds the full history, so ATR is never warming up at the period
    start; the fund's leg follows run_switch's rules exactly from the period's first session; the stop is layered on."""
    atr_full = {g: atr14(w, g) for g in (bull, bear)}
    w = w.reindex(dates)
    want = bullish.reindex(w.index).ffill().fillna(False).to_numpy().astype(bool)
    o = {g: w[f"open_{g}"].to_numpy() for g in (bull, bear)}
    hi = {g: w[f"high_{g}"].to_numpy() for g in (bull, bear)}
    lo = {g: w[f"low_{g}"].to_numpy() for g in (bull, bear)}
    c = {g: w[f"close_{g}"].to_numpy() for g in (bull, bear)}
    atr = {g: atr_full[g].reindex(dates).to_numpy() for g in (bull, bear)}
    fund, last_switch = None, -10**9
    equity, held, shares = capital, None, 0.0
    stop = high = a_entry = None
    wait_until, stops, switches, first = 0, 0, 0, True
    curve = []
    half = lambda: cm.round_trip(equity, dollar_volume=20_000_000, shares=shares) / 2   # noqa: E731
    for i in range(1, len(w)):
        target = bull if want[i - 1] else bear
        switched = False
        if target != fund and (i - last_switch) >= min_hold:
            switched, fund, last_switch = fund is not None, target, i
        if held is not None:
            equity = shares * o[held][i]
        if held is not None and held != fund:                 # the fund switched: sell, then buy the new leg below
            equity -= 2 * half()
            switches += 1
            held, shares = None, 0.0
            buy_cost_paid = True
        else:
            buy_cost_paid = False
        if held is None and i >= wait_until and fund is not None and o[fund][i] > 0:
            if not first and not buy_cost_paid:
                equity -= half()
            held, first = fund, False
            shares = equity / o[held][i]
            a_entry = atr[held][i - 1]
            stop = None if kind == "none" or not np.isfinite(a_entry) else o[held][i] - mult * a_entry
            high = o[held][i]
        if held is not None and stop is not None:
            if kind == "trailing":
                stop = max(stop, high - mult * a_entry)
            if lo[held][i] <= stop:
                px = min(o[held][i], stop)
                equity = shares * px
                equity -= half()
                stops += 1
                held, shares, stop = None, 0.0, None
                wait_until = i + 1 + cooldown
            else:
                high = max(high, hi[held][i])
        if held is not None:
            equity = shares * c[held][i]
        curve.append(equity)
    eq = np.array(curve, dtype="float64")
    years = max((pd.Timestamp(w.index[-1]) - pd.Timestamp(w.index[0])).days / 365.25, 1e-9)
    return {"final": float(equity), "cagr": float((equity / capital) ** (1 / years) - 1) if equity > 0 else -1.0,
            "max_dd": float(np.max(1 - eq / np.maximum.accumulate(eq))) if eq.size else 0.0,
            "switches": switches, "stops": stops}


def run(conn, cfg) -> list:
    cm = costs_mod.CostModel(cfg)
    latest = conn.execute("SELECT MAX(date) FROM prices WHERE ticker='SPY'").fetchone()[0]
    out = []
    for name in FUNDS:
        r = dict(conn.execute("SELECT * FROM pair_funds WHERE name=?", (name,)).fetchone())
        fn, _ = METHODS[r["method"]]
        warm = load(conn, r["bull"], r["bear"], r["signal"], "2005-01-01", latest)
        bullish = fn(warm[f"close_{r['signal']}"], r["param"])
        for label, (start, end) in PERIODS.items():
            # The no-stop slot must be the fund: same legs, same switches, same costs as run_switch.
            pw = load_pair(conn, r["bull"], r["bear"], r["signal"], start, end or latest)
            ref = run_switch(pw, bullish.reindex(pw.index), cm, min_hold=int(r["min_hold"]))
            base = simulate(warm, pw.index, r["bull"], r["bear"], bullish, int(r["min_hold"]), cm, "none", None)
            if abs(base["final"] - ref["final"]) > 0.01 or base["switches"] != ref["n_switches"]:
                raise SystemExit(f"{name} {label}: no-stop slot {base['final']:.2f}/{base['switches']} does not "
                                 f"reproduce run_switch {ref['final']:.2f}/{ref['n_switches']}")
            for kind, mult in VARIANTS:
                s = simulate(warm, pw.index, r["bull"], r["bear"], bullish, int(r["min_hold"]), cm, kind, mult)
                out.append({"fund": name, "period": label, "kind": kind, "mult": mult, **s})
    return out


def verdicts(rows: list) -> dict:
    by = {(r["fund"], r["period"], r["kind"], r["mult"]): r for r in rows}
    res = {}
    for f in FUNDS:
        ok = []
        for kind, mult in VARIANTS:
            if (kind, mult) == LIVE:
                continue
            good = all(by[(f, p, kind, mult)]["cagr"] > by[(f, p, *LIVE)]["cagr"] and
                       by[(f, p, kind, mult)]["max_dd"] <= by[(f, p, *LIVE)]["max_dd"] + 0.05 for p in PERIODS)
            if good:
                ok.append(f"{kind} {mult:g}x" if mult else kind)
        res[f] = ok
    return res


def render(rows: list, v: dict) -> str:
    L = [f"# Switching-fund slot stops — {date.today().isoformat()} (`{EXPERIMENT}`)", "",
         "A $100 slot following each fund's leg, with the stop varied. Fund switches at the next open; a stop fills at the "
         "stop (or the open if below); 5 sessions' wait after a stop; costs as the cost model. Live setting: fixed 6x ATR.",
         ""]
    for f in FUNDS:
        L += [f"## {f}", "", "| stop | 2010-2019 CAGR | max DD | stops | 2020-latest CAGR | max DD | stops |",
              "|---|---:|---:|---:|---:|---:|---:|"]
        for kind, mult in VARIANTS:
            a = next(r for r in rows if r["fund"] == f and r["period"] == "2010-2019" and r["kind"] == kind and r["mult"] == mult)
            b = next(r for r in rows if r["fund"] == f and r["period"] == "2020-latest" and r["kind"] == kind and r["mult"] == mult)
            tag = (f"{kind} {mult:g}x" if mult else "none (the fund)") + (" **(live)**" if (kind, mult) == LIVE else "")
            L.append(f"| {tag} | {a['cagr']:+.1%} | {a['max_dd']:.0%} | {a['stops']} | {b['cagr']:+.1%} | "
                     f"{b['max_dd']:.0%} | {b['stops']} |")
        L += ["", f"Adoptable under the registered rule (beats fixed 6x in both periods, drawdown no more than 5 points "
                  f"worse): **{', '.join(v[f]) or 'none'}**", ""]
    L.append("Caveats: 11 variants x 2 funds were looked at, so an adoptable cell is a lead, not proof; daily lows stand in "
             "for 5-minute monitoring (fills at the stop are slightly optimistic); each fund's rule was itself chosen on "
             "2010-2019.")
    return "\n".join(L)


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
        er.create(conn, EXPERIMENT, HYPOTHESIS, "Claude (owner request 2026-12-08)", SPEC)
        er.register(conn, EXPERIMENT)
    if er.get(conn, EXPERIMENT)["status"] == er.REGISTERED:
        er.start(conn, EXPERIMENT)           # REGISTERED -> RUNNING; complete() needs RUNNING
    rows = run(conn, cfg)
    v = verdicts(rows)
    text = render(rows, v)
    print(text)
    Path("reports").mkdir(exist_ok=True)
    Path(f"reports/pair_stop_study_{date.today().isoformat()}.md").write_text(text + "\n")
    with open("data/pair_stop_study.jsonl", "w") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")
    if a.complete:
        er.complete(conn, EXPERIMENT, {"rows": rows, "adoptable": v},
                    "; ".join(f"{f}: {', '.join(x) or 'no variant beats fixed 6x in both periods'}" for f, x in v.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
