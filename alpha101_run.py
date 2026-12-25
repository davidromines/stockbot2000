"""
The one registered test of the 50 formulas (Stage AI2, docs/ALPHA101_PLAN.md; every rule there was fixed before the run).

Each session: the 20 best scores, bought at the next open, sold at the open five sessions later. A fifth of the money goes
into each day's picks. The yardstick is a random pick from the stocks the formula could score that day, bought and sold at
the same opens: the average over all of them, so no dice. Both pay the cost model and a buy 0.4% worse than the open.

    prices     the 15 formulas that keep their picks when a stock's unit changes read our adjusted prices. The other 35 read
               prices as traded (as_traded.py); a split starts the stock's history afresh, so no window mixes two units
    stocks     common stock and the synthetic dead companies, $5 AS TRADED and $1M a day; no price as traded = not bought
    returns    from adjusted opens. No open on the way out: the last close. A five-session gain counts for at most +100%, for
               the picks and the random names alike: beyond that it is usually a wrong price
    evidence   the difference in value every day, one observation a day (overlap_t: counting trades lets luck through)
    PASS       net above zero and ahead of random in both windows, and p <= 0.05 in 2020-2022 after Holm over all formulas

Every formula is written to `alpha_trials`, by number and hash. Research only: a PASS fills no slot.

    ./venv/bin/python alpha101_run.py --register
    ./run_bounded.sh ./venv/bin/python alpha101_run.py --run --write      # once
    ./venv/bin/python alpha101_run.py --report
    ... --real      the same on real companies only (`alpha101_real_v1`), added after the first result: about half of the first run's
                    extreme picks were synthetic companies, whose generated prices cannot hold a real pattern. The survivors flatter
                    it, so it can show that nothing was missed, never that a formula works: no PASS comes from it
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import hashlib
import json
import logging
import sqlite3
import sys
from datetime import date
from pathlib import Path

import numpy as np

import alpha101 as al
import overlap_t as ot

log = logging.getLogger("alpha101_run")
ROOT = Path(__file__).resolve().parent
EXP, REAL, KIND = "alpha101_v1", "alpha101_real_v1", "formula"
WINDOWS = {"2016-2019": ("2016-01-01", "2019-12-31"), "2020-2022": ("2020-01-01", "2022-12-31")}
DECIDES, HOLD, CAP, BUY_GAP, P_MAX = "2020-2022", 5, 1.0, 0.004, 0.05       # BUY_GAP: stress_battery.BUY_GAP
SAFE = (1, 2, 6, 7, 14, 19, 21, 26, 30, 33, 35, 38, 43, 85, 99)             # alpha101 --units, 2016: at least 95% stays


# --- the two sets of prices -----------------------------------------------------------------------------------------------
def panels(p: al.Panel, m: dict, own: np.ndarray, floor: float, dv_min: float) -> tuple:
    """(adjusted, as traded, live, dollar volume), one list of stocks to buy for both. `m`: as_traded.matrices; `own`: the
    columns whose prices need no correction (the synthetic companies). In the second panel every split opens a new column:
    a missing bar would not do, because delay and delta read only the two ends. `live`: each stock's column on each day."""
    c = p.f["close"]
    close, volume = np.where(own, c, m["close"]), np.where(own, p.f["volume"], m["volume"])
    dv = al.ts_sum(close * volume, 20) / 20
    with np.errstate(all="ignore"):
        ok = (close >= floor) & (dv >= dv_min) & np.isfinite(c)
        unit = close / c
        ret = c / al.delay(c, 1) - 1
    unit = np.where(np.isfinite(unit), unit, np.nan)
    live, width = np.tile(np.arange(len(p.tickers)), (len(p.dates), 1)), len(p.tickers)
    for i, j in np.argwhere(~own & (np.nan_to_num(m["split"]) > 0)):                 # oldest first
        live[i:, j] = width
        width += 1

    def spread(x, empty):
        out = np.full((len(x), width), empty)
        np.put_along_axis(out, live, x, axis=1)
        return out

    f = {k: p.f[k] * unit for k in ("open", "high", "low", "close")} | {"volume": volume, "returns": np.where(np.isfinite(ret), ret, np.nan)}
    raw = al.Panel(p.dates, range(width), {k: spread(v, np.nan) for k, v in f.items()}, spread(ok, False))
    return al.Panel(p.dates, p.tickers, p.f, ok), raw, live, dv


# --- the trades -------------------------------------------------------------------------------------------------------------
def paths(p: al.Panel, cost: np.ndarray, first: int, hold: int = HOLD) -> tuple:
    """(what a dollar bought at the open after day `first` + i in stock j gains on each of its `hold` days, whether it could be
    bought): arrays days x hold x stocks and days x stocks. Costs are paid on the first day. The last buy is sold in the panel."""
    o, c = p.f["open"], p.f["close"]
    last = np.full_like(c, np.nan)                                    # the last close on or before each day
    row = np.full(c.shape[1], np.nan)
    for i in range(len(c)):
        row = np.where(np.isfinite(c[i]), c[i], row)
        last[i] = row
    n = len(p.dates) - 1 - hold - first
    gain, can = np.zeros((n, hold, c.shape[1]), dtype="float32"), np.zeros((n, c.shape[1]), dtype=bool)
    for k in range(n):
        i = first + k + 1
        buy = o[i]
        can[k] = np.isfinite(buy) & (buy > 0) & np.isfinite(cost[i - 1])
        with np.errstate(all="ignore"):
            v = np.stack([np.minimum(np.where(np.isfinite(o[i + s]), o[i + s], last[i + s - 1]) / buy, 1 + CAP) if s else
                          np.ones(len(buy)) for s in range(hold + 1)])
        g = np.diff(v, axis=0)
        g[0] -= cost[i - 1]
        gain[k] = np.where(can[k], g, 0.0)
    return gain, can


def trade(s: np.ndarray, tie: np.ndarray, gain: np.ndarray, can: np.ndarray, first: int, k: int = al.TOP_K) -> dict:
    """One formula's picks against the average stock it scored: per trade, and the difference in value day by day."""
    n, hold = gain.shape[:2]
    mine, rand, ahead, days, names = [], [], np.zeros(n + hold), np.zeros(n + hold), set()
    for d in range(n):
        x = al.picks(s[first + d], tie[first + d], k)
        x = x[can[d, x]] if len(x) == k else x[:0]
        if not len(x):
            continue
        a = gain[d][:, x].mean(axis=1, dtype="float64")
        b = gain[d][:, np.isfinite(s[first + d]) & can[d]].mean(axis=1, dtype="float64")
        mine.append(a.sum())
        rand.append(b.sum())
        ahead[d:d + hold] += (a - b) / hold
        days[d:d + hold] = 1
        names.update(x.tolist())
    if not mine:
        return {"days": 0, "net": float("nan"), "random": float("nan"), "ahead": float("nan"), "t": float("nan"), "p": 1.0, "stocks": 0}
    t, df = ot.daily_t(ahead[days > 0])
    return {"days": len(mine), "net": float(np.mean(mine)), "random": float(np.mean(rand)),
            "ahead": float(np.mean(mine) - np.mean(rand)), "t": float(t), "p": float(ot.p_value(t, df)) if t == t else 1.0,
            "stocks": len(names)}


def judge(res: dict) -> dict:
    """{number: {window: trade()}} -> {number: {"p_holm", "pass"}}."""
    import forward_stats as fs
    adj = dict(zip(res, fs.holm([r[DECIDES]["p"] for r in res.values()])))
    return {n: {"p_holm": adj[n], "pass": bool(adj[n] <= P_MAX and all(w["net"] > 0 and w["ahead"] > 0 for w in r.values()))}
            for n, r in res.items()}


def run(conn, cfg, formulas: dict, synthetic: bool = True) -> dict:
    import as_traded
    import costs
    import survivorship_backtest as sb
    cm, risk, res = costs.CostModel(cfg), cfg["risk"], {n: {} for n in formulas}
    for w, (a, b) in WINDOWS.items():
        p = al.load_panel(conn, cfg, a, b, synthetic)
        assert p.dates[-1] <= b
        own = np.array([t.startswith(sb.PREFIX) for t in p.tickers])
        adj, raw, live, dv = panels(p, as_traded.matrices(p.dates, p.tickers), own, float(risk["min_price"]),
                                    float(risk["min_dollar_volume"]))
        first = next(i for i, d in enumerate(p.dates) if d >= a)
        cost = np.where(np.isfinite(dv), cm.round_trip(1.0, dv) + BUY_GAP, np.nan)
        gain, can = paths(p, cost, first)
        tie = al.tiebreak(p)
        log.info(f"{w}: {len(gain)} buying days, {adj.eligible[first:].sum(axis=1).mean():,.0f} stocks a day, "
                 f"{own.sum()} dead companies, {(gain.sum(axis=1)[can] >= CAP - 0.02).mean():.4%} of gains at the cap")
        for n, f in formulas.items():
            s = al.score(f, adj) if n in SAFE else np.take_along_axis(al.score(f, raw), live, axis=1)
            res[n][w] = trade(s, tie, gain, can, first)
            log.info(f"{w} #{n}: " + ", ".join(f"{k} {v:.4g}" for k, v in res[n][w].items()))
    return res


# --- the record --------------------------------------------------------------------------------------------------------------
def register(conn, formulas: dict, exp: str = EXP) -> dict:
    import experiment_registry as er
    try:
        return er.get(conn, exp)
    except er.RegistryError:
        pass
    latest = conn.execute("SELECT MAX(date) FROM prices WHERE ticker='SPY'").fetchone()[0]
    er.create(conn, exp, "At least one of the 50 price-and-volume formulas of Kakushadze (2016), bought long only at the next open, makes "
              "money and beats random names after its publication.", "claude (owner 2026-12-24: 101 formulas)",
              {"primary_metric": "daily value of the picks less the average scored stock, one observation a day",
               "universe": f"US common stock{'' if exp == REAL else ' and synthetic dead companies'}, $5 as traded, $1M a day",
               "entry_rule": {str(n): al.fingerprint(f) for n, f in formulas.items()} | {"adjusted_prices": list(SAFE), "top": al.TOP_K},
               "exit_rule": f"the open {HOLD} sessions later", "holding_period": f"{HOLD} sessions",
               "cost_assumptions": f"costs.CostModel and every buy {BUY_GAP:.1%} worse than the open", "evaluation_period": WINDOWS,
               "data_version": f"prices to {latest}; as-traded prices pulled 2026-12-25", "sample_size": f"{len(formulas)} formulas",
               "stopping_rule": "one run", "holdout_policy": "2023+ is not read",
               "pass_rule": f"net > 0 and ahead of random in both windows; Holm p <= {P_MAX} in {DECIDES}"
               + ("; a check on alpha101_v1, survivors only: meeting it is a lead, not a PASS" if exp == REAL else ""), "cap": CAP,
               "code": {f: hashlib.sha256((ROOT / f).read_bytes()).hexdigest()[:16] for f in ("alpha101_run.py", "alpha101.py", "as_traded.py")}})
    er.register(conn, exp)
    return er.get(conn, exp)


def store(conn, res: dict, verdict: dict, formulas: dict, exp: str = EXP) -> None:
    import alpha_bench as ab
    ab.init(conn)
    for n, r in res.items():
        for w, m in r.items():
            ab.trial(conn, exp, f"alpha101:{n}", KIND, HOLD, w, "as adjusted" if n in SAFE else "as traded",
                     {**m, "formula": al.fingerprint(formulas[n])} | (verdict[n] if w == DECIDES else {}))
    conn.commit()


def stored(conn, exp: str = EXP) -> tuple:
    res, verdict = {}, {}
    for sid, w, m in conn.execute("SELECT signal_id, window, metrics FROM alpha_trials WHERE experiment=? ORDER BY id", (exp,)):
        n, m = int(sid.split(":")[1]), json.loads(m)
        res.setdefault(n, {})[w] = m
        if w == DECIDES:
            verdict[n] = {k: m[k] for k in ("p_holm", "pass")}
    return res, verdict


def render(res: dict, verdict: dict, exp: str = EXP) -> str:
    pct = lambda x: "—" if x is None or x != x else f"{x:+.2%}"                                                       # noqa: E731
    won = [n for n in res if verdict[n]["pass"]]
    both = [n for n, r in res.items() if all(w["ahead"] > 0 for w in r.values())]
    paid = [n for n, r in res.items() if all(w["net"] > 0 for w in r.values())]
    L = [f"# 101 Formulaic Alphas{', real companies only' if exp == REAL else ''}, {date.today().isoformat()}", "",
         f"**{len(won)} of {len(res)} {'meet the rule (survivors only: a lead, not a PASS)' if exp == REAL else 'pass'}** ({', '.join(f'#{n}' for n in won) or 'none'}). Ahead of random names in both windows: {len(both)}. "
         f"Net above zero in both: {len(paid)}. Rules: `docs/ALPHA101_PLAN.md`.", "",
         "Per trade of five sessions, after costs. *Ahead* = less the average stock the formula could score that day.", "",
         "| # | prices | " + " | ".join(f"net {w} | ahead | t" for w in WINDOWS) + " | p, corrected | |",
         "|---:|---|" + "---:|" * (3 * len(WINDOWS) + 1) + "---|"]
    for n in sorted(res, key=lambda n: (verdict[n]["p_holm"], res[n][DECIDES]["p"])):
        cells = " | ".join(f"{pct(m['net'])} | {pct(m['ahead'])} | {m['t']:.1f}" for m in (res[n][w] for w in WINDOWS))
        L.append(f"| {n} | {'adjusted' if n in SAFE else 'as traded'} | {cells} | {verdict[n]['p_holm']:.2f} | "
                 f"{'PASS' if verdict[n]['pass'] else ''} |")
    return "\n".join(L) + "\n"


def main(argv=None) -> int:
    import experiment_registry as er
    from universe import load_config
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for f in ("register", "run", "report", "write", "real"):
        ap.add_argument(f"--{f}", action="store_true")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    runtime.be_nice()
    cfg, formulas, exp = load_config(), al.load_formulas(), REAL if a.real else EXP
    conn = sqlite3.connect(cfg["database"]["market_data_path"], timeout=120)
    conn.row_factory = sqlite3.Row
    if a.register or a.run:
        if len(formulas) != 50:
            raise SystemExit(f"{len(formulas)} formulas in {al.FORMULAS}: run alpha101.py --import first")
        e = register(conn, formulas, exp)
        print(f"{exp}: {e['status']}")
        if a.run:
            if e["status"] == er.COMPLETE:
                raise SystemExit(f"{exp} is {e['status']}: it runs once")
            rule = json.loads(e["spec"])["entry_rule"]
            if {str(n): al.fingerprint(f) for n, f in formulas.items()} != {k: v for k, v in rule.items() if k.isdigit()}:
                raise SystemExit("the formula file is not the registered one")
            if e["status"] == er.REGISTERED:
                er.start(conn, exp)
            res = run(conn, cfg, formulas, exp == EXP)
            verdict = judge(res)
            store(conn, res, verdict, formulas, exp)
            won = [n for n, v in verdict.items() if v["pass"]]
            er.complete(conn, exp, {"passed": won, "formulas": len(res)}, f"{len(won)} of {len(res)} pass")
    if a.run or a.report:
        text = render(*stored(conn, exp), exp)
        print(text)
        if a.write:
            f = ROOT / "reports" / f"{exp.rsplit('_', 1)[0]}_{date.today().isoformat()}.md"
            f.write_text(text)
            print(f)
    return 0


if __name__ == "__main__":
    sys.exit(main())
