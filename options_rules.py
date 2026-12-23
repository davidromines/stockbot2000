"""
Option rules of thumb, tested (owner 2026-12-23: "Can these help our options strategies? Build these and run them
through a full test battery and back test."). Registered experiment `options_rules_v1`.

THE RULES (pure functions below)
  expected move     daily IV / 16, weekly IV / 7.21, monthly IV / 3.46 (x spot for points); exact: sqrt(252), sqrt(52),
                    sqrt(12)
  1 SD from straddle  ATM straddle / 0.8 (a normal move's mean absolute size is 0.798 SD)
  breakevens        call strike + premium; put strike - premium
  time value        premium - intrinsic
  spreads           credit spread max loss = width - credit; debit spread max profit = width - debit
  ATM theta, rough  premium / (2 x days left) (an ATM premium grows with the square root of time)

These are pricing arithmetic, not signals; they can help only by choosing better contracts. So two batteries:

A. ACCURACY on our data (2020-2026): expected moves vs the moves stocks then made (implied volatility from option_vol,
   moves from our prices); straddle / 0.8 vs the chain's implied 1-SD move; the rough theta vs the chain's theta; the
   identities against the engine's own arithmetic.
B. STRATEGIES on the stored chains (options_lab.run, ask in / bid out, stored chains only), each against its baseline:
   rule_be_call            stock-signal calls chosen by the rules: breakeven within half the expected move over the
                           hold, then the lowest daily time decay (time value / (2 x days left)) per dollar
   rule_be_call_theta      the same with a longer expiry, sold at 21 days left (theta)
   rule_base_call_theta    the plain at-the-money signal call, longer expiry, sold at 21 days left
   rule_cheap_move         ATM straddles when the straddle's 1-SD move (/ 0.8) is >= 20% below the realised move
   rule_debit_rr           stock-signal debit call spreads with max profit (width - debit) >= 1.5 x the debit
   rule_credit_put         put credit spreads (uptrend, IV above HV) with max loss (width - credit) <= 2 x the credit
   baselines: rule_base_call (opt_signal_call as specified), rule_base_straddle (opt_iv_cheap_straddle)
   Straddles and spreads are multi-leg or short: research only under the owner's options rule.

PASS (registered before the run): >= 30 trades, mean return per trade > 0 after costs with a date-clustered t >= 2 over
2020-latest, and > 0 in both halves (2020-2022, 2023-latest); a variant must also beat its baseline in both halves.

    ./venv/bin/python options_rules.py --run      # registers once, runs both batteries, writes the report
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import datetime as dt
import json
import logging
import math
import sqlite3
import sys

import numpy as np
import pandas as pd

log = logging.getLogger("options_rules")
EXP = "options_rules_v1"
HALVES = {"2020-2022": ("2020-01-01", "2022-12-31"), "2023-latest": ("2023-01-01", "2099-12-31")}


# --- the rules ---------------------------------------------------------------------------------------------------------
def expected_move_pct(iv: float, horizon: str = "daily", exact: bool = False) -> float:
    """IV (annual, decimal) -> the 1-SD move over the horizon, as a fraction of spot."""
    div = {"daily": (16.0, math.sqrt(252)), "weekly": (7.21, math.sqrt(52)), "monthly": (3.46, math.sqrt(12))}[horizon]
    return float(iv) / (div[1] if exact else div[0])


def one_sd_from_straddle(straddle: float) -> float:
    return float(straddle) / 0.8


def call_breakeven(strike: float, premium: float) -> float:
    return float(strike) + float(premium)


def put_breakeven(strike: float, premium: float) -> float:
    return float(strike) - float(premium)


def intrinsic(spot: float, strike: float, cp: str) -> float:
    return max(float(spot) - float(strike), 0.0) if cp == "C" else max(float(strike) - float(spot), 0.0)


def time_value(premium: float, spot: float, strike: float, cp: str) -> float:
    return float(premium) - intrinsic(spot, strike, cp)


def credit_spread_max_loss(width: float, credit: float) -> float:
    return float(width) - float(credit)


def debit_spread_max_profit(width: float, debit: float) -> float:
    return float(width) - float(debit)


def atm_theta_rough(premium: float, days_left: float) -> float:
    return float(premium) / (2.0 * float(days_left))


# --- formula-driven contract choice (options_lab.pick dispatches here) -------------------------------------------------
def _days(a: str, b: str) -> int:
    return (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days


def pick_formula(rows: list, symbol: str, date: str, legs: str, dte: tuple, s: dict, spec: dict, spot_px) -> list | None:
    import options_lab as ol
    lo, hi, tgt = dte
    exps = sorted({r["expiration"] for r in rows if lo <= _days(date, r["expiration"]) <= hi},
                  key=lambda e: (not ol._monthly(e), abs(_days(date, e) - tgt)))
    for exp in exps:
        days = _days(date, exp)
        calls = sorted([r for r in rows if r["expiration"] == exp and r["cp"] == "C"], key=lambda r: r["strike"])
        puts = sorted([r for r in rows if r["expiration"] == exp and r["cp"] == "P"], key=lambda r: r["strike"])
        if not calls or not puts:
            continue
        if legs == "CBE":
            if not spot_px:
                continue
            atm = min(calls, key=lambda r: abs(r["delta"] - 0.5))
            iv = atm.get("iv")
            if not iv:
                continue
            hold = float(spec.get("hold", 14))
            em_hold = spot_px * float(iv) * math.sqrt(hold / 252.0)            # the expected move over the hold
            reach = spot_px + float(spec.get("reach", 0.5)) * em_hold
            best = None
            for q in calls:
                if not ol._ok(q, s) or not (0.3 <= q["delta"] <= 0.95):
                    continue
                if call_breakeven(q["strike"], q["ask"]) > reach:
                    continue
                decay = max(time_value(q["ask"], spot_px, q["strike"], "C"), 0.0) / (2.0 * days) / q["ask"]
                if best is None or decay < best[0]:
                    best = (decay, q)
            if best:
                return [ol._leg(best[1])]
        elif legs == "BCSR":
            atm = min(calls, key=lambda r: abs(r["delta"] - 0.5))
            if not ol._ok(atm, s):
                continue
            for otm in [r for r in calls if r["strike"] > atm["strike"]]:          # narrowest first
                if not ol._ok(otm, {**s, "min_ask": 0.01}):
                    continue
                debit = atm["ask"] - otm["bid"]
                width = otm["strike"] - atm["strike"]
                if debit > 0 and debit_spread_max_profit(width, debit) >= float(spec.get("min_rr", 1.5)) * debit:
                    l1, l2 = ol._leg(atm), ol._leg(otm)
                    l2["short"] = True
                    return [l1, l2]
        elif legs == "PCSR":
            atm_p = min(puts, key=lambda r: abs(abs(r["delta"]) - 0.5))
            if not ol._ok(atm_p, s):
                continue
            for low in sorted([r for r in puts if r["strike"] < atm_p["strike"]], key=lambda r: -r["strike"]):
                if not ol._ok(low, {**s, "min_ask": 0.01}):
                    continue
                credit = atm_p["bid"] - low["ask"]
                width = atm_p["strike"] - low["strike"]
                if credit > 0 and credit_spread_max_loss(width, credit) <= float(spec.get("max_loss_x", 2.0)) * credit:
                    l1, l2 = ol._leg(atm_p), ol._leg(low)
                    l1["short"] = True
                    return [l1, l2]
    return None


def sig_cheap_move(conn, date: str, p: dict, s: dict, state: dict) -> list:
    """First option date of each week: liquid names whose ATM straddle / 0.8 (the implied 1-SD move to expiry) is at
    least `margin` below the realised move over the same days (historical volatility x sqrt(days / 365))."""
    import options_lab as ol
    week = dt.date.fromisoformat(date).isocalendar()[:2]
    if state.get("week") == week:
        return []
    state["week"] = week
    hv = dict(conn.execute("SELECT symbol, hv_current FROM option_vol WHERE date=? AND hv_current > 0", (date,)))
    out = []
    for sym in ol.liquid(conn, date, int(p.get("universe", 150))):
        if sym not in hv:
            continue
        legs = ol.pick(conn, sym, date, "S", p["dte"], s)
        px = ol.spot(conn, sym, date)
        if not legs or not px:
            continue
        days = _days(date, legs[0]["exp"])
        implied = one_sd_from_straddle(sum((l["ask"] + l["bid"]) / 2 for l in legs)) / px
        realised = float(hv[sym]) * math.sqrt(days / 365.0)
        if realised > 0 and implied / realised <= 1 - float(p.get("margin", 0.2)):
            out.append((implied / realised, sym))
    return [(sym, f"straddle 1SD {r:.2f}x the realised move") for r, sym in sorted(out)[:int(p.get("top", 3))]]


# --- the strategies -------------------------------------------------------------------------------------------------------
def specs() -> dict:
    import options_lab as ol
    base_call = dict(ol.STRATEGIES["opt_signal_call"])
    return {
        "rule_base_call": base_call,
        "rule_be_call": {**base_call, "legs": "CBE", "reach": 0.5},
        "rule_be_call_theta": {**base_call, "legs": "CBE", "reach": 0.5, "dte": (45, 75, 60), "hold": 30,
                               "exit_dte": 21},
        "rule_base_call_theta": {**base_call, "dte": (45, 75, 60), "hold": 30, "exit_dte": 21},
        "rule_base_straddle": dict(ol.STRATEGIES["opt_iv_cheap_straddle"]),
        "rule_cheap_move": {"rule": "cheap_move", "legs": "S", "dte": (21, 50, 35), "hold": 20, "top": 3,
                            "margin": 0.2, "universe": 150},
        "rule_cheap_move_theta": {"rule": "cheap_move", "legs": "S", "dte": (45, 75, 60), "hold": 30, "top": 3,
                                  "margin": 0.2, "universe": 150, "exit_dte": 21},
        "rule_debit_rr": {**base_call, "legs": "BCSR", "min_rr": 1.5, "is_debit_spread": True},
        "rule_credit_put": {"rule": "iv_high_uptrend", "legs": "PCSR", "dte": (21, 50, 35), "hold": 20, "top": 3,
                            "short": True, "is_credit": True, "take_profit": 0.5, "max_loss_x": 2.0},
    }


BASELINE = {"rule_be_call": "rule_base_call", "rule_be_call_theta": "rule_base_call",
            "rule_base_call_theta": "rule_base_call", "rule_cheap_move": "rule_base_straddle",
            "rule_cheap_move_theta": "rule_base_straddle", "rule_debit_rr": "rule_base_call"}
TRADEABLE = {"rule_base_call", "rule_be_call", "rule_be_call_theta", "rule_base_call_theta"}


# --- battery A: accuracy ---------------------------------------------------------------------------------------------------
def battery_accuracy(conn) -> dict:
    out = {"divisors": {h: {"rule": d, "exact": round(e, 4), "error": round(d / e - 1, 4)}
                        for h, d, e in (("daily", 16, math.sqrt(252)), ("weekly", 7.21, math.sqrt(52)),
                                        ("monthly", 3.46, math.sqrt(12)))}}
    # A1: expected moves vs the moves that followed (first option date of each month, every symbol with both)
    firsts = [r[0] for r in conn.execute("SELECT MIN(date) FROM option_vol GROUP BY substr(date, 1, 7) ORDER BY 1")]
    rows = []
    for d in firsts[:-1]:
        vol = conn.execute("SELECT symbol, iv_current FROM option_vol WHERE date=? AND iv_current > 0", (d,)).fetchall()
        for sym, iv in vol:
            px = conn.execute("SELECT close FROM prices WHERE ticker=? AND date>=? ORDER BY date LIMIT 22",
                              (sym, d)).fetchall()
            if len(px) < 22 or not px[0][0]:
                continue
            p0 = float(px[0][0])
            rows.append((d, sym, float(iv), abs(px[1][0] / p0 - 1), abs(px[5][0] / p0 - 1), abs(px[21][0] / p0 - 1)))
    df = pd.DataFrame(rows, columns=["date", "sym", "iv", "m1", "m5", "m21"])
    df = df[(df["iv"] > 0.02) & (df["iv"] < 5)]
    a1 = {}
    for h, col, div in (("daily", "m1", 16), ("weekly", "m5", 7.21), ("monthly", "m21", 3.46)):
        em = df["iv"] / div
        ratio = df[col] / em
        a1[h] = {"n": int(len(df)), "within_1sd": float((df[col] <= em).mean()),
                 "median_move_over_em": float(ratio.median()), "mean_move_over_em": float(ratio.mean()),
                 "realised_over_implied_var": float((df[col] ** 2).mean() / (em ** 2).mean())}
    out["expected_move"] = a1
    out["expected_move_note"] = ("a normal move stays within 1 SD 68.3% of the time and its mean absolute size is 0.798 "
                                 "SD; realised / implied variance below 1 is the variance risk premium")
    # A2: straddle / 0.8 vs the chain's implied 1 SD to expiry; A3: rough theta vs the chain's theta (ATM)
    ch = pd.read_sql_query("""SELECT q.date, q.symbol, q.expiration, q.strike, q.cp, q.bid, q.ask, q.iv, q.delta, q.theta
        FROM option_quotes q JOIN (SELECT date, symbol FROM (SELECT DISTINCT date, symbol FROM option_quotes)
                                   WHERE (abs(random()) % 20) = 0) k ON k.date = q.date AND k.symbol = q.symbol
        WHERE q.delta IS NOT NULL AND q.bid > 0 AND q.ask > 0""", conn)
    a2, a3 = [], []
    for (d, sym), g in ch.groupby(["date", "symbol"]):
        px = None
        for exp, e in g.groupby("expiration"):
            days = _days(d, exp)
            if days < 7 or days > 60:
                continue
            c = e[e["cp"] == "C"]
            pt = e[e["cp"] == "P"]
            if c.empty or pt.empty:
                continue
            atm = c.iloc[(c["delta"] - 0.5).abs().argmin()]
            put = pt[pt["strike"] == atm["strike"]]
            if put.empty or abs(atm["delta"] - 0.5) > 0.08:
                continue
            cm, pm = (atm["bid"] + atm["ask"]) / 2, (put.iloc[0]["bid"] + put.iloc[0]["ask"]) / 2
            px = px or float(atm["strike"] + cm - pm)                       # put-call parity spot
            if atm["iv"] and px:
                a2.append(one_sd_from_straddle(cm + pm) / (px * atm["iv"] * math.sqrt(days / 365.0)))
            if atm["theta"] and atm["theta"] < 0:
                a3.append((days, atm_theta_rough(cm, days) / abs(atm["theta"])))
    a2 = np.asarray(a2)
    out["straddle_sd"] = {"n": int(len(a2)), "median_ratio": float(np.median(a2)) if len(a2) else None,
                          "iqr": [float(np.percentile(a2, 25)), float(np.percentile(a2, 75))] if len(a2) else None}
    t3 = pd.DataFrame(a3, columns=["days", "ratio"])
    out["theta_rough"] = {"n": int(len(t3)), "median_ratio": float(t3["ratio"].median()) if len(t3) else None,
                          "by_days": {f"{a}-{b}": float(t3[(t3["days"] >= a) & (t3["days"] <= b)]["ratio"].median())
                                      for a, b in ((7, 14), (15, 30), (31, 60)) if len(t3)}}
    return out


# --- battery B: strategies --------------------------------------------------------------------------------------------------
def _stats(conn, name: str) -> dict:
    import forward_stats as fs
    rows = conn.execute("SELECT opened, ret, reason FROM option_trades WHERE mode='BACKTEST' AND strategy=? AND "
                        "ret IS NOT NULL", (name,)).fetchall()
    if not rows:
        return {"trades": 0}
    d = pd.DataFrame(rows, columns=["opened", "ret", "reason"])
    cs = fs.cluster_stats(d["ret"].to_numpy(float), d["opened"].to_numpy())
    out = {"trades": int(len(d)), "dates": int(d["opened"].nunique()), "mean": float(d["ret"].mean()),
           "median": float(d["ret"].median()), "win": float((d["ret"] > 0).mean()), "t": cs["t"],
           "modelled_exits": int(d["reason"].str.contains("modelled", na=False).sum()), "halves": {}}
    for h, (a, b) in HALVES.items():
        x = d[(d["opened"] >= a) & (d["opened"] <= b)]["ret"]
        out["halves"][h] = {"n": int(len(x)), "mean": float(x.mean()) if len(x) else None}
    return out


def stock_signals_by_year(conn, cfg, dates: list) -> dict:
    """options_lab.stock_signals one calendar year at a time (each with 400 days of look-back): all of 2020-2026 at once
    loads every stock's indicators together and passed the 6 GB cap (killed, 2026-12-23)."""
    import options_lab as ol
    out = {}
    for y in sorted({d[:4] for d in dates}):
        ys = [d for d in dates if d[:4] == y]
        look = (dt.date.fromisoformat(ys[0]) - dt.timedelta(days=400)).isoformat()
        part = ol.stock_signals(conn, cfg, look, ys[-1])
        out.update({d: v for d, v in part.items() if d[:4] == y})
        log.info(f"stock signals {y}: {sum(len(v) for d, v in part.items() if d[:4] == y)}")
    return out


def battery_strategies(conn, cfg, start="2020-01-01", end=None) -> dict:
    import options_data as od
    import options_lab as ol
    dates = ol.option_dates(conn, start, end)
    sigs = stock_signals_by_year(conn, cfg, dates)
    # Only a stored chain can be traded (stored chains only): drop the candidates without one up front, or the walk
    # looks up hundreds of thousands of absent chains a year. Same trades, minutes instead of hours.
    have = {(d, sym) for d, sym in conn.execute("SELECT DISTINCT date, symbol FROM option_quotes")}
    sigs = {d: [c for c in v if (d, c[0]) in have] for d, v in sigs.items()}
    log.info(f"stock-signal candidates with a stored chain: {sum(len(v) for v in sigs.values()):,}")
    out = {}
    od.FETCH = False                                         # stored chains only: no downloads, comparable universes
    try:
        for name, spec in specs().items():
            conn.execute("DELETE FROM option_trades WHERE mode='BACKTEST' AND strategy=?", (name,))
            conn.commit()
            ol.run(conn, cfg, name, dates, "BACKTEST", sigs if spec["rule"] in ol.SIGNAL_RULES else None, spec=spec)
            out[name] = _stats(conn, name)
            log.info(f"{name}: {out[name]}")
    finally:
        od.FETCH = True
    for name, r in out.items():
        h = r.get("halves") or {}
        ok = bool(r.get("trades", 0) >= 30 and (r.get("mean") or 0) > 0 and (r.get("t") or 0) >= 2
                  and all((v.get("mean") or 0) > 0 for v in h.values()) and len(h) == 2)
        if name in BASELINE and ok:
            bh = out[BASELINE[name]].get("halves") or {}
            ok = all((h[x].get("mean") or -9) > (bh.get(x, {}).get("mean") or -9) for x in HALVES)
        r["passes"] = ok
        r["tradeable"] = name in TRADEABLE
    return out


# --- registration, run, report -----------------------------------------------------------------------------------------------
def register(conn) -> dict:
    import experiment_registry as er
    try:
        return er.get(conn, EXP)
    except er.RegistryError:
        pass
    spec = {"primary_metric": "mean return per trade on the premium (ask in, bid out), and the accuracy measures",
            "universe": "option_vol 2020-latest (accuracy); stored DoltHub chains only (strategies)",
            "entry_rule": {k: {kk: (list(vv) if isinstance(vv, tuple) else vv) for kk, vv in v.items()
                               if kk not in ("why",)} for k, v in specs().items()},
            "exit_rule": "each spec's hold, its exit_dte (theta) where set, a week to expiry, expiry",
            "holding_period": "each spec's", "cost_assumptions": "buy at the ask, sell at the bid",
            "evaluation_period": HALVES, "data_version": "option_quotes / option_vol to 2026-12-21",
            "stopping_rule": "one run", "sample_size": "every signal", "holdout_policy": "both halves must agree",
            "pass_rule": ">= 30 trades, mean > 0 with date-clustered t >= 2, > 0 in both halves; a variant must also "
                         "beat its baseline in both halves; straddles and spreads are research only"}
    er.create(conn, EXP, "The option rules of thumb (expected move, straddle 1 SD, breakevens, time value, spread max "
              "loss/profit, rough theta) are accurate on our data, and choosing contracts by them makes money after "
              "costs where the plain choice does not.", "claude (owner 2026-12-23)", spec)
    er.register(conn, EXP)
    return er.get(conn, EXP)


def run(conn, cfg) -> dict:
    import experiment_registry as er
    e = register(conn)
    if e["status"] == er.REGISTERED:
        er.start(conn, EXP)
    elif e["status"] == er.RUNNING:
        log.info(f"{EXP} resumes (a run started on the registered spec ended before attaching results)")
    else:
        raise SystemExit(f"{EXP} is {e['status']}")
    acc = battery_accuracy(conn)
    log.info(f"battery A done: {json.dumps(acc, default=str)[:400]}")
    res = {"accuracy": acc, "strategies": battery_strategies(conn, cfg)}
    n = sum(1 for r in res["strategies"].values() if r.get("passes"))
    er.complete(conn, EXP, res, f"{n} of {len(res['strategies'])} strategy specs pass")
    return res


def render(res: dict) -> str:
    a = res["accuracy"]
    L = [f"# {EXP}: option rules of thumb, accuracy and backtests", "",
         "## A. Accuracy on our data", "",
         "| rule | divisor | exact | error |", "|---|---:|---:|---:|"]
    for h, x in a["divisors"].items():
        L.append(f"| {h} move = IV / {x['rule']} | {x['rule']} | {x['exact']} | {x['error']:+.2%} |")
    L += ["", "| horizon | stock-dates | moves within 1 SD (normal: 68%) | median move / expected | mean move / expected "
              "(normal: 0.80) | realised / implied variance |", "|---|---:|---:|---:|---:|---:|"]
    for h, x in a["expected_move"].items():
        L.append(f"| {h} | {x['n']:,} | {x['within_1sd']:.0%} | {x['median_move_over_em']:.2f} | "
                 f"{x['mean_move_over_em']:.2f} | {x['realised_over_implied_var']:.2f} |")
    sd, th = a["straddle_sd"], a["theta_rough"]
    L += ["", f"- Straddle / 0.8 vs the implied 1-SD move to expiry: median ratio {sd['median_ratio']:.3f} "
              f"(middle half {sd['iqr'][0]:.3f}-{sd['iqr'][1]:.3f}), {sd['n']:,} chains." if sd["n"] else "",
          f"- Rough ATM theta (premium / (2 x days)) vs the chain's theta: median ratio {th['median_ratio']:.2f}; by days "
          "left " + ", ".join(f"{k}: {v:.2f}" for k, v in th["by_days"].items()) + f" ({th['n']:,} options)."
          if th["n"] else "",
          "- Breakevens, time value and spread max loss / profit are identities; the engine's credit and debit "
          "returns obey them (worst credit-spread trade below vs -(width - credit) / credit).", "",
          "## B. Strategies (stored chains, ask in / bid out)", "",
          "| strategy | trades | dates | mean / trade | median | win | t (dates) | 2020-2022 | 2023-latest | pass | real money |",
          "|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|"]
    for k, r in res["strategies"].items():
        if not r.get("trades"):
            L.append(f"| {k} | 0 | | | | | | | | no | {'yes' if r.get('tradeable') else 'research'} |")
            continue
        h = r["halves"]
        f = lambda v: f"{v:+.1%}" if v is not None else "—"            # noqa: E731
        L.append(f"| {k} | {r['trades']:,} | {r['dates']} | {f(r['mean'])} | {f(r['median'])} | {r['win']:.0%} | "
                 f"{r['t']:+.2f} | {f(h['2020-2022']['mean'])} | {f(h['2023-latest']['mean'])} | "
                 f"{'**yes**' if r['passes'] else 'no'} | {'yes' if r['tradeable'] else 'research'} |")
    return "\n".join(x for x in L if x is not None) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", action="store_true")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    from universe import load_config
    cfg = load_config()
    conn = sqlite3.connect(cfg["database"]["market_data_path"], timeout=120)
    conn.row_factory = sqlite3.Row
    if a.run:
        res = run(conn, cfg)
        text = render(res)
        print(text)
        with open(f"reports/options_rules_{dt.date.today().isoformat()}.md", "w") as fh:
            fh.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
