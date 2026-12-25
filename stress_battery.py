"""
Stage AG — the stress battery: six tests that a strategy holding real money has to survive, one verdict per sleeve
(owner 2026-12-24; plan and pass rules: docs/STRESS_BATTERY_PLAN.md). robustness.py runs most of them, but only the
factory pipeline calls it: no sleeve that trades real money had been through it.

    1 permutation  its picks against random names on the same dates (stock pickers) or its calendar shifted (timing
                   rules), 1,000 runs                                              beats >= 95% of the runs
    2 costs        costs x2; every buy filled BUY_GAP worse than the open          net > 0 in both
    3 delay        every entry, then every exit, one session late                  net > 0 in both
    4 plateau      each constant, lookback, stop and hold at 0.8, 0.9, 1.1, 1.2    >= 75% of the variants net > 0, and none
                                                                                   at 0.8 / 1.2 below half the base net
                                                                                   (stock pickers: net per trade)
    5 regimes      each calendar year; each market_regime at entry                 >= 60% of the years net > 0, no regime
                                                                                   of >= 20 trades below -1% a trade
    6 live vs sim  live trades against the same trades in the paper record         reported, decides nothing

THREE ADAPTERS measure a sleeve and one judge applies the rules:
  genome   a Lab holder or factory strategy: every signal it gives on the tradeable universe (simulator.simulate), in
           chunks of years to fit memory
  timing   the Nasdaq GHM slot as it trades: QQQ or cash with the 10x ATR stop (risk_sweep.pair_with_stop)
  basket   the published-factor basket: conviction.backtest, monthly. Its slot's 10x ATR stop is not in that backtest

NET is the sum of returns on a constant stake (per trade; per session for the timing rule; per review for the basket),
so a long compounding run cannot hide a bad year. The cliff rule compares a stock picker's variants PER TRADE: a tighter
setting trades less, which is not a cliff. A variant that never trades nets 0 and counts as a failure. Prices are survivors-only for the genomes and the basket: the null
carries the same bias, the other tests are flattered by it.

THE SEALED WINDOW (2023 -> today) stays sealed: a genome that has not had its one look there (holdout_results) is
measured to 2022-12-31 only.

    ./run_bounded.sh ./venv/bin/python stress_battery.py --register        # list the sleeves and freeze them
    ./run_bounded.sh ./venv/bin/python stress_battery.py --run --write     # the registered run, once
    ./venv/bin/python stress_battery.py --report                           # the newest stored verdicts
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import copy
import hashlib
import json
import logging
import sqlite3
import sys
from datetime import date, datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

import genome as gn

log = logging.getLogger("stress_battery")
ROOT = Path(__file__).resolve().parent
EXP = "stress_battery_v1"
RUNS, SEED = 1000, 20261224
FACTORS = (0.8, 1.2, 0.9, 1.1)                  # the outer pair first: a rounded duplicate keeps the wider label
BUY_GAP = 0.004                                 # live buys at the open filled ~0.4% worse than the open (audit D2)
RULES = {"permutation_share": 0.95, "plateau_share": 0.75, "cliff": 0.5, "year_share": 0.60, "regime_min_trades": 20,
         "regime_floor": -0.01}
TESTS = ("permutation", "costs", "delay", "plateau", "regimes")      # the five that decide
START, SEALED = "2007-01-01", "2023-01-01"
CHUNKS = [("2007-01-01", "2009-12-31"), ("2010-01-01", "2013-12-31"), ("2014-01-01", "2016-12-31"),
          ("2017-01-01", "2019-12-31"), ("2020-01-01", "2022-12-31"), (SEALED, None)]
BINARY = {"obv_rising", "price_above_sma50", "price_above_sma200", "golden_cross"}      # 0/1 columns: 0.5 is no setting
MAX_TRADES, POOL, POOL_BLOCK = 100_000, 400, 200_000
MIN_SHIFT = 21                                  # sessions: a smaller shift is the same calendar


# --- the nulls --------------------------------------------------------------------------------------------------------
def null_sums(rng, runs: int, groups) -> np.ndarray:
    """`runs` random totals. Each group is (the returns that could have been drawn, how many the strategy drew)."""
    out = np.zeros(runs)
    for pool, n in groups:
        m = len(pool)
        if not m or not n:
            continue
        if n >= m:                                                   # it bought everything on offer: no choice to test
            out += pool.sum() * n / m
        elif n * 20 <= m or n == 1:
            out += pool[rng.integers(m, size=(runs, n))].sum(axis=1)
        else:                                                        # without replacement
            out += pool[rng.random((runs, m)).argpartition(n - 1, axis=1)[:, :n]].sum(axis=1)
    return out


# --- adapter 1: genomes -----------------------------------------------------------------------------------------------
def _name(node: dict) -> str:
    if "const" in node:
        return f"{node['const']:g}"
    if "col" in node:
        return node["col"]
    return f"{node['op']}({', '.join(_name(a) for a in node.get('args', []))}" + (f", {node['n']}" if "n" in node else "") + ")"


def _scaled(c: float, f: float, op: str, other: dict) -> float:
    """A constant times `f`. Against a rank it is a share of names, so the share the rule selects is scaled:
    rank > 0.90 (the top 10%) at 1.2 is the top 12%, never the impossible rank > 1.08."""
    if other.get("op") == "rank" and 0 < c < 1:
        return 1 - (1 - c) * f if op in ("gt", "crosses_above") else c * f
    return c * f


def genome_variants(g: dict, max_hold: int = 60) -> list:
    """[(setting, factor, genome)]: every constant, lookback, stop, target and hold, one at a time."""
    out = []

    def walk(side, node, path):
        args = node.get("args", [])
        for i, a in enumerate(args):
            c = a.get("const")
            other = args[1 - i] if len(args) == 2 else {}
            if c and not (c == 0.5 and other.get("col") in BINARY):
                for f in FACTORS:
                    v = copy.deepcopy(g)
                    t = v[side]
                    for p in path:
                        t = t["args"][p]
                    t["args"][i]["const"] = _scaled(float(c), f, node["op"], other)
                    out.append((f"{side}: {_name(node)}", f, v))
            walk(side, a, path + [i])
        if "n" in node:
            seen = {int(node["n"])}
            for f in FACTORS:
                n = max(int(round(node["n"] * f)), 1)
                if n not in seen:
                    seen.add(n)
                    v = copy.deepcopy(g)
                    t = v[side]
                    for p in path:
                        t = t["args"][p]
                    t["n"] = n
                    out.append((f"{side}: {_name(node)} lookback", f, v))

    walk("entry", g["entry"], [])
    walk("exit", g["exit"], [])
    for k in ("stop_atr_multiple", "trailing_atr_multiple", "take_profit_pct", "max_hold_days"):
        x = g["risk"].get(k)
        seen = {x}
        for f in FACTORS if x else ():
            y = float(x) * f
            if k == "max_hold_days":
                y = max(int(round(y)), 1)
                if y > max_hold:
                    continue
            if y not in seen:
                seen.add(y)
                v = copy.deepcopy(g)
                v["risk"][k] = y
                out.append((k, f, v))
    return out


def random_pool(g: dict, panel, idx: np.ndarray, day: np.ndarray, cm, size: float, rng) -> tuple:
    """(panel rows, net returns) of random names on every date of the picks `idx`, under the strategy's own exits.
    `day` is each panel row's date as a number."""
    import simulator
    order, n = np.argsort(day, kind="stable"), int(day.max()) + 1
    lo = np.searchsorted(day[order], np.arange(n + 1))
    picks = np.bincount(day[idx], minlength=n)
    rows = []
    for d in np.flatnonzero(picks):
        m, want = lo[d + 1] - lo[d], max(POOL, 4 * picks[d])
        rows.append(order[lo[d]:lo[d + 1]] if m <= want else order[lo[d] + rng.choice(m, want, replace=False)])
    rows = np.sort(np.concatenate(rows))
    got = []
    try:
        for i in range(0, len(rows), POOL_BLOCK):
            mask = np.zeros(panel.n, dtype="int8")
            mask[rows[i:i + POOL_BLOCK]] = 1
            panel.df["_pool"] = mask
            p = simulator.simulate({**g, "entry": {"op": "gt", "args": [{"col": "_pool"}, {"const": 0.5}]}}, panel, cm, size)
            got.append((p["entry_rows"], p["pnl_series"] / size))
    finally:
        panel.df.drop(columns=["_pool"], inplace=True, errors="ignore")
    return np.concatenate([a for a, _ in got]), np.concatenate([b for _, b in got])


def measure_genome(g: dict, panel, cm, size: float, rng, runs: int = RUNS, cap: int = MAX_TRADES) -> dict:
    """Everything the judge needs from one panel (one chunk of years); merge() adds the chunks up."""
    import simulator
    df = panel.df
    on = lambda c: {"op": "gt", "args": [{"col": c}, {"const": 0.5}]}      # noqa: E731
    base_sides, what = {"entry": "_en", "exit": "_ex"}, "the same names on random signal dates"
    for side, col in base_sides.items():                             # the two rules once, not once per variant
        df[col] = gn._as_bool(gn.evaluate(g[side], df)).astype("int8")
    bound = {**g, "entry": on("_en"), "exit": on("_ex")}

    def sim(gg):
        r = simulator.simulate(gg, panel, cm, size, max_entries=cap)
        n = r["n_trades"]
        return r, (float(np.sum(r["pnl_series"])) / size * (r["n_signals"] / n if r["entries_capped"] else 1) if n else 0.0)

    counts = {}

    def count(name, r):
        counts[name] = r["n_signals"] if r["entries_capped"] else r["n_trades"]

    try:
        r, net = sim(bound)
        nets = {"base": net}
        count("base", r)
        for name, f, v in genome_variants(g, panel.max_hold):
            for side, col in base_sides.items():
                if v[side] == g[side]:
                    v[side] = on(col)
            r_, nets[(name, f)] = sim(v)
            count((name, f), r_)
        late = {**bound, "entry": {"op": "gt", "args": [{"op": "lag", "args": [{"col": "_en"}], "n": 1}, {"const": 0.5}]}}
        nets["entry_delay"] = sim(late)[1]
        n = r["n_trades"]
        empty = pd.DataFrame({"ticker": pd.Series(dtype=str), "entry_date": pd.Series(dtype="datetime64[ns]"),
                              "ret": pd.Series(dtype=float)})
        if not n:
            return {"trades": empty, "counts": counts, "nets": {**nets, "costs_x2": 0.0, "buy_gap": 0.0, "exit_delay": 0.0},
                    "real": 0.0, "null": np.zeros(runs), "literal_real": 0.0, "literal": np.zeros(runs), "literal_what": what}
        w = r["n_signals"] / n if r["entries_capped"] else 1
        cost, gross = r["costs_series"] / size, r["exit_price"] / r["entry_price"]
        ret, idx = gross - 1 - cost, r["entry_rows"]
        nets["costs_x2"] = float((ret - cost).sum()) * w
        nets["buy_gap"] = float((gross / (1 + BUY_GAP) - 1 - cost).sum()) * w
        px = panel.open_at(idx, r["exit_offset"] + 1)
        px = np.where(np.isfinite(px) & (px > 0), px, r["exit_price"])
        nets["exit_delay"] = float((px / r["entry_price"] - 1 - cost).sum()) * w

        # The null: on each date it bought, the same exits applied to random names of that date's tradeable list.
        day = pd.factorize(panel.dates, sort=True)[0]
        prow, pret = random_pool(bound, panel, idx, day, cm, size, rng)

        def against(code):
            """(the strategy's total, `runs` random totals) with picks and pool matched on `code` (date or ticker)."""
            o = np.argsort(code[prow], kind="stable")
            keys, at = np.unique(code[prow][o], return_index=True)
            pools = dict(zip(keys.tolist(), np.split(pret[o], at[1:])))
            c, n_ = np.unique(code[idx], return_counts=True)
            have = np.isin(code[idx], keys)
            return float(ret[have].sum()), null_sums(rng, runs, [(pools[k], q) for k, q in zip(c.tolist(), n_) if k in pools])

        real, null = against(day)
        lreal, lit = against(panel.ticker_codes)
        return {"trades": pd.DataFrame({"ticker": df["ticker"].astype(str).to_numpy()[idx],
                                        "entry_date": pd.to_datetime(panel.dates[idx]), "ret": ret}),
                "nets": nets, "counts": counts, "real": real, "null": null, "literal_real": lreal, "literal": lit, "literal_what": what}
    finally:
        df.drop(columns=["_en", "_ex"], inplace=True, errors="ignore")


def merge(ms: list) -> dict:
    """The chunks of one genome as one measurement."""
    nets, counts = {}, {}
    for m in ms:
        for tot, part in ((nets, m["nets"]), (counts, m["counts"])):
            for k, v in part.items():
                tot[k] = tot.get(k, 0) + v
    return {"trades": pd.concat([m["trades"] for m in ms], ignore_index=True), "nets": nets, "counts": counts,
            **{k: sum(m[k] for m in ms) for k in ("real", "null", "literal_real", "literal")},
            "literal_what": ms[0]["literal_what"]}


# --- adapter 2: the timing rule (Nasdaq GHM) --------------------------------------------------------------------------
def pair_data(conn, cfg, name: str = "nasdaq_ghm", start: str = "2007-07-01", etf: str | None = None,
              end: str | None = None) -> dict:
    """`etf`: the same rule and settings on another ETF (second_market.py). Nothing after `end` is loaded."""
    import pair_funds as pf
    from erx_momentum import METHODS
    from risk_sweep import GHMCASH_STOP
    f = dict(conn.execute("SELECT * FROM pair_funds WHERE name=?", (name,)).fetchone())
    if etf:
        f |= {"signal": etf, "bull": etf, "bear": etf}
    latest = conn.execute("SELECT MAX(date) FROM prices WHERE ticker=?", (f["signal"],)).fetchone()[0]
    w = pf.frame(conn, f, pf.WARM, min(end or latest, latest))
    a = pd.read_sql_query("SELECT date, atr_14 FROM features WHERE ticker=?", conn, params=(f["bull"],))
    atr = a.assign(date=a["date"].astype(str).str[:10]).set_index("date")["atr_14"]
    if f["bull"] != f["signal"]:
        raise ValueError(f"{name}: the timing adapter covers a rule on the ETF it holds")
    rule, looks = METHODS[f["method"]][0], {"slow lookback": f["param"], "fast lookback": 21}
    if f["method"] != "ghm_state":
        looks = {"lookback": f["param"]}
    if f["bear"] == pf.CASH:
        start = max(start, str(w.index[f["param"]])[:10])                    # a fund younger than its lookback starts when it is full
    if f["bear"] == pf.CASH and f["also"]:
        one, second = rule, w["close_also"].set_axis(pd.to_datetime(w.index))
        rule = lambda px, *a: one(px, *a) & one(second, *a)                                                           # noqa: E731
    return {"dates": pd.to_datetime(w.index), "open": w["open_ERX"].to_numpy(float), "close": w["close_ERX"].to_numpy(float),
            "atr": atr.reindex([str(d)[:10] for d in w.index]).to_numpy(float), "start": start, "ticker": f["bull"],
            "rule": rule, "lookbacks": looks,
            "stop": GHMCASH_STOP, "cooldown": int((cfg.get("slots") or {}).get("reentry_cooldown_sessions") or 0)}


def measure_timing(d: dict, cm, rng, runs: int = RUNS) -> dict:
    from risk_sweep import pair_with_stop
    dates = d["dates"]
    idx = np.flatnonzero(dates >= pd.Timestamp(d["start"])).tolist()

    def state(close, lb):
        return np.asarray(d["rule"](pd.Series(close, index=dates), *lb.values()), dtype=bool)

    def trade(want, o=d["open"], c=d["close"], atr=d["atr"], stop=d["stop"], cool=d["cooldown"]):
        r = pair_with_stop(idx, want, {"ERX": o}, {"ERX": c}, {"ERX": atr}, cm, cool, stop, bear=False, detail=True)
        r["sessions"] = np.diff(np.concatenate([[100.0], r["curve"]])) / np.concatenate([[100.0], r["curve"][:-1]])
        return r, float(r["sessions"].sum())

    want = state(d["close"], d["lookbacks"])
    r, net = trade(want)
    o, last = d["open"], idx[-1]
    sp = r["spells"]                                                 # (leg, bar bought, bar sold, gross, cost)
    nets = {"base": net, "costs_x2": net - sum(s[4] for s in sp), "buy_gap": net - BUY_GAP * len(sp),
            "entry_delay": net - sum(o[s[1] + 1] / o[s[1]] - 1 for s in sp if s[1] < last),
            "exit_delay": net + sum(o[s[2] + 1] / o[s[2]] - 1 for s in sp if s[2] is not None and s[2] < last)}
    for k, v in d["lookbacks"].items():
        for f in FACTORS:
            nets[(k, f)] = trade(state(d["close"], {**d["lookbacks"], k: int(round(v * f))}))[1]
    for f in FACTORS:
        nets[("stop", f)] = trade(want, stop=d["stop"] * f)[1]
    seen = {d["cooldown"]}
    for f in FACTORS:
        n = int(round(d["cooldown"] * f))
        if n not in seen:
            seen.add(n)
            nets[("cooldown", f)] = trade(want, cool=n)[1]

    # The null: the same calendar of ins and outs, started somewhere else (a circular shift keeps every block whole).
    first = idx[0]
    offs = np.arange(MIN_SHIFT, len(idx) - MIN_SHIFT)
    null = []
    for k in rng.choice(offs, size=runs, replace=runs > len(offs)):
        w = want.copy()
        w[first:] = np.roll(want[first:], k)
        null.append(trade(w)[1])
    # The post's literal version: the ETF's sessions in random order, the rule rerun on that history.
    prev = np.concatenate([[d["open"][0]], d["close"][:-1]])
    gap, day, wide, lit = d["open"] / prev, d["close"] / d["open"], d["atr"] / d["close"], []
    for _ in range(runs):
        p = rng.permutation(len(gap))
        c = d["open"][0] * np.cumprod(gap[p] * day[p])
        lit.append(trade(state(c, d["lookbacks"]), o=c / day[p], c=c, atr=wide[p] * c)[1])
    sess = pd.Series(r["sessions"], index=dates[idx[1:]])
    yearly = sess.groupby(sess.index.year).sum()
    return {"trades": pd.DataFrame({"ticker": d["ticker"], "entry_date": [dates[s[1]] for s in sp],
                                    "ret": [s[3] - s[4] for s in sp]}),
            "nets": nets, "real": net, "null": np.asarray(null), "literal_real": net, "literal": np.asarray(lit),
            "literal_what": "the ETF's sessions in random order", "yearly": yearly[yearly != 0]}      # 0: a year in cash


# --- adapter 3: the factor basket -------------------------------------------------------------------------------------
def closes(conn, tickers: list, days: list) -> pd.DataFrame:
    """Unfiltered closes, days x tickers (NaN: no bar that day)."""
    parts = []
    for i in range(0, len(tickers), 400):
        t = tickers[i:i + 400]
        parts += conn.execute(f"SELECT ticker, date, close FROM prices WHERE ticker IN ({','.join('?' * len(t))}) AND date "
                              f"IN ({','.join('?' * len(days))}) AND close > 0", (*t, *days)).fetchall()
    x = pd.DataFrame([tuple(p) for p in parts], columns=["ticker", "date", "close"])
    return x.pivot(index="date", columns="ticker", values="close").reindex(index=days, columns=tickers)


def measure_basket(conn, cfg, df: pd.DataFrame, screen: dict, args: dict, start: str, end: str, rng, runs: int = RUNS,
                   px=closes) -> dict:
    """`df`: conviction's weekly panel before 12-1 momentum is added. `px(conn, tickers, days)` is replaced in tests."""
    import conviction as cv

    def book(panel, sc=screen, **kw):
        r = cv.backtest(conn, cfg, screen.get("name", "basket"), start, end, df=panel, screen=sc, **{**args, **kw})
        m = r["equity"]["equity"].pct_change().dropna()
        return r, m, float(m.sum())

    base_df = cv.add_mom_12_1(df)
    r, months, net = book(base_df)
    k, sp = args["n_hold"], r["spells"]                              # each holding is 1/k of the book
    nets = {"base": net, "costs_x2": net - sum(s[4] for s in sp) / k, "buy_gap": net - BUY_GAP * len(sp) / k}
    for name, f, kw in [("names held", f, {"n_hold": int(round(k * f))}) for f in FACTORS] + \
                       [("buy the top share", f, {"entry_pct": 1 - (1 - args["entry_pct"]) * f}) for f in FACTORS] + \
                       [("keep the top share", f, {"exit_pct": 1 - (1 - args["exit_pct"]) * f}) for f in FACTORS]:
        nets[(name, f)] = book(base_df, **kw)[2]
    seen = {screen.get("min_factors")}
    for f in FACTORS if screen.get("min_factors") else ():
        n = int(round(screen["min_factors"] * f))
        if n not in seen and n <= len(screen["requires"]):
            seen.add(n)
            nets[("factors needed", f)] = book(base_df, sc={**screen, "min_factors": n})[2]
    for name, kw in (("momentum lookback", "slow"), ("momentum skip", "fast")):
        for f in FACTORS:
            nets[(name, f)] = book(cv.add_mom_12_1(df, **{kw: int(round({"slow": 365, "fast": 30}[kw] * f))}))[2]

    reviews = list(r["equity"].index)
    at = {d: i for i, d in enumerate(reviews)}
    last = len(reviews) - 1
    can = {}                                                         # review -> every name it could have bought
    for d in {s[1] for s in sp}:
        day = cv.scoreable(base_df[base_df["date"] == d], screen)
        can[d] = day.loc[screen["score"](day).notna(), "ticker"].astype(str).tolist()
    names = sorted({t for v in can.values() for t in v} | {s[0] for s in sp})
    iso = [str(d)[:10] for d in reviews]
    P = px(conn, names, iso).ffill().to_numpy(float)                 # no bar: its last price, never $0
    P1 = px(conn, names, [_next_session(d) for d in iso]).to_numpy(float)      # NaN: that trade is left as it was
    col = {t: i for i, t in enumerate(names)}
    entry, exit_ = 0.0, 0.0
    groups, pools, lit, lit_real = [], [], [], 0.0
    for t, d0, d1, gross, cost in sp:
        i, j, c = at[d0], last if d1 is None else at[d1], col[t]
        if np.isfinite(P1[i, c]) and np.isfinite(P[i, c]):
            entry += (1 + gross) * (P[i, c] / P1[i, c] - 1)
        if d1 is not None and np.isfinite(P1[j, c]) and np.isfinite(P[j, c]):
            exit_ += (1 + gross) * (P1[j, c] / P[j, c] - 1)
        cs = [col[x] for x in can[d0]]
        pool = P[j, cs] / P[i, cs] - 1 - cost
        groups.append((pool[np.isfinite(pool)], 1))
        pools.append((t, d0, gross - cost, can[d0], pool))
        if j > i:                                                    # the same name, the same length, another start
            q = P[j - i:, c] / P[:len(P) - (j - i), c] - 1 - cost
            lit.append((q[np.isfinite(q)], 1))
            lit_real += gross - cost
    nets["entry_delay"], nets["exit_delay"] = net + entry / k, net + exit_ / k
    yearly = months.groupby(months.index.year).sum()
    return {"trades": pd.DataFrame([{"ticker": s[0], "entry_date": s[1], "ret": s[3] - s[4]} for s in sp]),
            "nets": nets, "real": sum(s[3] - s[4] for s in sp) / k, "null": null_sums(rng, runs, groups) / k,
            "literal_real": lit_real / k, "literal": null_sums(rng, runs, lit) / k,
            "literal_what": "the same names held from random dates", "yearly": yearly[yearly != 0], "pools": pools}


def _next_session(day: str) -> str:
    import trading_calendar as tc
    return str(tc.next_session(day))[:10]


# --- the judge --------------------------------------------------------------------------------------------------------
def judge(m: dict, tagged: pd.DataFrame, rules: dict = RULES) -> dict:
    """{"tests": {name: {"pass", "value", ...}}, "failures": [...], "verdict"}. `tagged`: the trades with the regime of the
    session before entry (regime_map.tag). A test that cannot be run is not a pass."""
    t, nets = m["trades"], m["nets"]
    if t.empty:
        return {"tests": {}, "failures": ["no trades"], "verdict": "FAIL"}
    base = nets["base"]
    out = {}
    beats = float(np.mean(m["real"] > m["null"]))
    out["permutation"] = {"pass": beats >= rules["permutation_share"], "value": beats, "real": m["real"],
                          "null_mean": float(np.mean(m["null"])), "null_p95": float(np.percentile(m["null"], 95)),
                          "literal_beats": float(np.mean(m["literal_real"] > m["literal"])),
                          "literal_what": m["literal_what"]}
    out["costs"] = {"pass": nets["costs_x2"] > 0 and nets["buy_gap"] > 0, "value": min(nets["costs_x2"], nets["buy_gap"]),
                    "costs_x2": nets["costs_x2"], "buy_gap": nets["buy_gap"]}
    out["delay"] = {"pass": nets["entry_delay"] > 0 and nets["exit_delay"] > 0,
                    "value": min(nets["entry_delay"], nets["exit_delay"]), "entry": nets["entry_delay"],
                    "exit": nets["exit_delay"]}
    var = {k: v for k, v in nets.items() if isinstance(k, tuple)}
    share = float(np.mean([v > 0 for v in var.values()])) if var else None
    n = m.get("counts")
    each = lambda k: nets[k] / max(n[k], 1) if n else nets[k]         # noqa: E731 — per trade for a stock picker
    cliffs = [f"{k} x{f:g}" for k, f in var if f in (0.8, 1.2) and each((k, f)) < rules["cliff"] * each("base")]
    out["plateau"] = {"pass": bool(var) and base > 0 and share >= rules["plateau_share"] and not cliffs, "value": share,
                      "variants": len(var), "cliffs": cliffs, "per_trade": bool(n),
                      "base": each("base"), "nets": {f"{k} x{f:g}": round(each((k, f)), 5) for k, f in var}}
    yearly = m.get("yearly")
    if yearly is None:
        yearly = t.groupby(t["entry_date"].dt.year)["ret"].sum()
    ys = float((yearly > 0).mean())
    reg, bad = {}, []
    for dim in ("state", "label"):
        for v, g in tagged.groupby(dim):
            reg[v] = {"trades": int(len(g)), "mean": float(g["ret"].mean())}
            if len(g) >= rules["regime_min_trades"] and g["ret"].mean() < rules["regime_floor"]:
                bad.append(v)
    out["regimes"] = {"pass": bool(reg) and ys >= rules["year_share"] and not bad, "value": ys, "years": int(len(yearly)),
                      "losing_years": [int(y) for y in yearly.index[yearly <= 0]], "by_regime": reg, "bad_regimes": bad}
    fails = [k for k in TESTS if not out[k]["pass"]]
    return {"tests": out, "failures": fails, "verdict": "FAIL" if fails else "PASS", "net": base, "trades": int(len(t)),
            "per_trade": float(t["ret"].mean())}


# --- test 6: live against its own paper record ------------------------------------------------------------------------
def live_vs_sim(conn, key: str) -> dict:
    """Every live purchase of `key` against the same stock bought the same day in its paper record (its own fund, or the
    small replica the rotation opened), and the price 30 minutes after a 10:00 buy. Reported; decides nothing."""
    import live_feedback as lf
    runs = [key.split(":", 1)[1]] if key.startswith("paper:") else []
    runs += [r[0].split(":", 1)[1] for r in conn.execute("SELECT strategy_key FROM league_strategies WHERE parent_key=?",
                                                         (key,)) if str(r[0]).startswith("paper:")]
    paper = {}
    for rid in runs:
        for r in conn.execute("SELECT ticker, COALESCE(fill_date, entry_date), entry_price, exit_price FROM paper_trades "
                              "WHERE run_id=? UNION ALL SELECT ticker, COALESCE(fill_date, entry_date), entry_price, NULL "
                              "FROM paper_positions WHERE run_id=?", (rid, rid)):
            paper.setdefault((r[0], str(r[1])[:10]), (r[2], r[3]))
    buys = [t for t in lf.trades(conn, "LIVE") if t["strategy_key"] == key and t["action"] == "OPEN"]
    gaps, later = [], []
    for b in buys:
        day = str(b["at"])[:10]
        p = paper.get((b["symbol"], day))
        if p and p[0]:
            gaps.append(b["fill"] / p[0] - 1)
        q = [conn.execute("SELECT open FROM minute_bars WHERE ticker=? AND ts BETWEEN ? AND ? ORDER BY ts LIMIT 1",
                          (b["symbol"], f"{day} {x}", f"{day} {y}")).fetchone() for x, y in (("10:00", "10:05"), ("10:30", "10:35"))]
        if all(x and x[0] for x in q):
            later.append(q[1][0] / q[0][0] - 1)
    diff = []
    for r in lf.round_trips(conn, "LIVE"):
        p = paper.get((r["symbol"], str(r["opened"])[:10])) if r["strategy_key"] == key else None
        if p and p[0] and p[1]:
            diff.append(r["gross_return"] - (p[1] / p[0] - 1))
    mean = lambda x: float(np.mean(x)) if x else None                 # noqa: E731
    return {"buys": len(buys), "matched_buys": len(gaps), "fill_gap": mean(gaps), "closed_matched": len(diff),
            "live_minus_paper": mean(diff), "trails": bool(diff) and mean(diff) < -BUY_GAP, "wait_30_min": mean(later),
            "wait_30_min_n": len(later)}


def pooled_gap(conn) -> dict:
    """Every live swing purchase against that day's opening price, by when it was placed (10:00 ET since 12-23)."""
    from zoneinfo import ZoneInfo
    import forward_stats as fs
    out = {"open": ([], []), "10:00": ([], [])}
    for at, sym, px in conn.execute("SELECT at, symbol, price FROM slot_trades WHERE mode='LIVE' AND action='OPEN' AND price > 0 "
                                    "AND strategy_key NOT LIKE 'intraday:%' AND COALESCE(reason,'') NOT LIKE 'corporate action%'"):
        ny = datetime.fromisoformat(str(at)).astimezone(ZoneInfo("America/New_York"))
        o = conn.execute("SELECT open FROM prices WHERE ticker=? AND date=?", (sym, ny.date().isoformat())).fetchone()
        if not o or not o[0] or abs(px / o[0] - 1) > 0.25:           # no bar yet, or a split restated the open
            continue
        k = "open" if ny.strftime("%H:%M") < "09:50" else "10:00" if ny.strftime("%H:%M") < "10:30" else None
        if k:
            out[k][0].append(px / o[0] - 1)
            out[k][1].append(ny.date().isoformat())
    return {k: {"n": len(x), "mean": float(np.mean(x)) if x else None,
                "t": fs.cluster_stats(x, d)["t"] if len(set(d)) > 2 else None} for k, (x, d) in out.items()}


# --- the sleeves, the record, the registered run ----------------------------------------------------------------------
def init(conn) -> None:
    conn.execute("""CREATE TABLE IF NOT EXISTS stress_battery (
        run_at TEXT NOT NULL, experiment TEXT, strategy_key TEXT NOT NULL, version INTEGER, slot TEXT,
        window_start TEXT, window_end TEXT, test TEXT NOT NULL, passes INTEGER, value REAL, detail TEXT,
        PRIMARY KEY (run_at, strategy_key, test))""")
    conn.commit()


def store(conn, run_at: str, s: dict, res: dict, live: dict, experiment: str | None = None) -> None:
    """One row per test, one for the live comparison and one verdict (value = tests failed). Append-only."""
    init(conn)
    rows = [(k, int(bool(x["pass"])), x["value"], x) for k, x in res["tests"].items()]
    rows += [("live", None, live.get("live_minus_paper"), live),
             ("verdict", int(res["verdict"] == "PASS"), len(res["failures"]),
              {k: res.get(k) for k in ("verdict", "failures", "net", "trades", "per_trade")})]
    conn.executemany("INSERT INTO stress_battery VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                     [(run_at, experiment, s["key"], s["version"], s["slot"], s["start"], s["end"], k, p, v,
                       json.dumps(x, default=float)) for k, p, v, x in rows])
    conn.commit()


def sleeve(conn, slot: str, key: str, version) -> dict:
    """What the battery needs to know about one strategy: {key, version, slot, kind, genome, start, end}."""
    import holdout
    import strategy_objects as so
    latest = conn.execute("SELECT MAX(date) FROM prices WHERE ticker='SPY'").fetchone()[0]
    s = {"key": key, "version": int(version or 1), "slot": slot, "genome": None, "start": START, "end": latest}
    if key.startswith("pair:"):
        import pair_funds as pf
        s |= {"kind": "timing", "start": "2007-07-01"}
        pf.init(conn)
        f = conn.execute("SELECT bear FROM pair_funds WHERE name=?", (key.split(":", 1)[1],)).fetchone()
        if f and f[0] == pf.CASH:                                        # a metal or cash (metals.py)
            init(conn)
            looked = conn.execute("SELECT 1 FROM stress_battery WHERE strategy_key=? AND window_end>=?", (key, SEALED)).fetchone()
            s |= {"metal": True, "end": latest if looked else "2022-12-31"}      # only metals.py --look spends the look at 2023+
        return s
    raw = conn.execute("SELECT strategy FROM paper_runs WHERE run_id=?", (key.split(":", 1)[-1],)).fetchone()
    try:
        g = json.loads(raw[0]) if raw else so.genome(conn, key, s["version"])
    except (TypeError, ValueError):
        g = None
    g = g if isinstance(g, dict) else {}
    # the basket adapter measures the published-factor screen and no other conviction fund
    s["kind"] = "basket" if g.get("conviction") == "published_four" else "genome" if g.get("entry") else "unsupported"
    if s["kind"] == "genome":
        s["genome"] = g
        if not holdout.result(conn, key, s["version"]):
            s["end"] = "2022-12-31"                                  # its one look at 2023+ is not spent here
    return s


def sleeves(conn, cfg) -> list:
    """Every sleeve that holds real money, then the rotation's qualifiers."""
    import profit_rotation as pr
    import slots
    todo = [(str(sl), h["strategy_key"], h["version"]) for sl, h in sorted(slots.current(conn, cfg).items()) if h]
    todo += [("qualifier", r["key"], pr._version(conn, r["key"])) for r in pr.honest(conn, cfg).values() if r["qualifies"]]
    out, seen = [], set()
    for slot, key, ver in todo:
        if key in seen or key.startswith("intraday:"):
            continue
        seen.add(key)
        out.append(sleeve(conn, slot, key, ver))
    return out


def measure_genomes(conn, cfg, items: list) -> dict:
    """{key: measurement}: every genome on one panel per chunk of years."""
    import gc
    import costs
    import factory_pipeline as fp
    import storage
    cm, size, parts = costs.CostModel(cfg), float(cfg["risk"]["position_size_usd"]), {s["key"]: [] for s in items}
    rng = {s["key"]: np.random.default_rng(SEED) for s in items}
    for a, b in CHUNKS:
        todo = [s for s in items if s["end"] >= a]
        if not todo:
            continue
        gs = [s["genome"] for s in todo]
        p = fp.panel(conn, cfg, (a, b or todo[0]["end"]), any(fp._needs_fund({}, g) for g in gs), cols=storage.columns_read(gs))
        if p is None:
            continue
        for s in todo:
            parts[s["key"]].append(measure_genome(s["genome"], p, cm, size, rng[s["key"]]))
            log.info(f"{s['key']} {a[:4]}: {len(parts[s['key']][-1]['trades']):,} trades")
        fp._PANELS.clear()
        del p
        gc.collect()
    return {k: merge(v) for k, v in parts.items() if v}


def measure(conn, cfg, items: list) -> dict:
    import conviction as cv
    import costs
    out = measure_genomes(conn, cfg, [s for s in items if s["kind"] == "genome"])
    for s in items:
        rng = np.random.default_rng(SEED)
        if s["kind"] == "timing":
            out[s["key"]] = measure_timing(pair_data(conn, cfg, s["key"].split(":", 1)[1], s["start"], end=s["end"]),
                                           costs.CostModel(cfg), rng)
        elif s["kind"] == "basket":
            df = cv._load_panel(conn, cfg, "2005-12-01", s["end"])
            out[s["key"]] = measure_basket(conn, cfg, df, cv.RESEARCH_SCREENS["published_four"], cv.PUB_ARGS, s["start"],
                                           s["end"], rng)
            del df
        log.info(f"{s['key']} measured")
    return out


def run(conn, cfg, items: list, experiment: str | None = None) -> list:
    """Measure, judge and store every item; [(sleeve, result, live)]."""
    import regime_map
    run_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    ms, out = measure(conn, cfg, items), []
    for s in items:
        m = ms.get(s["key"])
        res = judge(m, regime_map.tag(conn, m["trades"])) if m else \
            {"tests": {}, "failures": ["cannot be tested"], "verdict": "FAIL"}
        if m and len(m["trades"]):
            s = {**s, "start": str(m["trades"]["entry_date"].min())[:10]}        # where its data actually begins
        live = live_vs_sim(conn, s["key"])
        store(conn, run_at, s, res, live, experiment)
        out.append((s, res, live))
    return out


def register(conn, cfg) -> dict:
    import experiment_registry as er
    try:
        return er.get(conn, EXP)
    except er.RegistryError:
        pass
    items = sleeves(conn, cfg)
    spec = {"primary_metric": "tests failed of the five that decide", "universe": "genomes and basket: survivors-only prices "
            "above the tradeable floors; timing rule: its ETF", "entry_rule": {s["key"]: s for s in items},
            "exit_rule": "each strategy's own", "holding_period": "each strategy's own",
            "cost_assumptions": f"costs.CostModel; stressed x2 and with every buy {BUY_GAP:.1%} worse than the open",
            "evaluation_period": f"{START} to the newest bar; to 2022-12-31 for a genome without its sealed look",
            "data_version": f"prices to {items[0]['end'] if items else '?'}", "stopping_rule": "one run",
            "sample_size": f"{len(items)} sleeves, {RUNS} permutations, seed {SEED}", "holdout_policy": "2023+ only where the "
            "one look was already spent", "pass_rule": RULES, "factors": sorted(FACTORS),
            "code": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:16]}
    er.create(conn, EXP, "Every strategy holding real money survives permutation, worse costs, a session's delay, its own "
              "settings moved 20% and every year and regime since 2007.", "claude (owner 2026-12-24: stress battery)", spec)
    er.register(conn, EXP)
    return er.get(conn, EXP)


def render(rows: list, gap: dict | None = None) -> str:
    mark = lambda r, k: "—" if k not in r["tests"] else "pass" if r["tests"][k]["pass"] else "**FAIL**"      # noqa: E731
    pct = lambda x: "—" if x is None else f"{x:+.2%}"                                                       # noqa: E731
    L = [f"# Stress battery, {date.today().isoformat()}", "", "Five tests decide; one failure is a FAIL. Rules fixed before the run: "
         "`docs/STRESS_BATTERY_PLAN.md`.", "", "| slot | strategy | window | trades | per trade | " + " | ".join(TESTS) +
         " | verdict |", "|---|---|---|---:|---:|" + "---|" * (len(TESTS) + 1)]
    for s, r, _ in rows:
        L.append(f"| {s['slot']} | {s['key']} | {s['start'][:4]}–{s['end'][:7]} | {r.get('trades', 0):,} | {pct(r.get('per_trade'))} | "
                 + " | ".join(mark(r, k) for k in TESTS) + f" | **{r['verdict']}** ({len(r['failures'])}) |")
    for s, r, live in rows:
        L += ["", f"## Slot {s['slot']}: {s['key']}", ""]
        t = r["tests"]
        if not t:
            L.append(f"Not measured: {', '.join(r['failures'])}.")
            continue
        p, c, d, q, y = (t[k] for k in TESTS)
        n = r["net"]
        of = lambda x: f"{x / n:.0%} of the base" if n > 0 else f"{x:+.2f}"                                  # noqa: E731
        L += [f"- **permutation**: beats {p['value']:.1%} of {RUNS:,} random versions (needs {RULES['permutation_share']:.0%}). "
              f"Reported only: {p['literal_beats']:.1%} against {p['literal_what']}",
              f"- **costs**: x2 leaves {of(c['costs_x2'])}; buys filled {BUY_GAP:.1%} worse leave {of(c['buy_gap'])}",
              f"- **delay**: entries a session late leave {of(d['entry'])}, exits {of(d['exit'])}",
              f"- **plateau**: {q['value']:.0%} of {q['variants']} variants make money; "
              + (f"cliffs: {', '.join(q['cliffs'][:6])}" + (f" and {len(q['cliffs']) - 6} more" if len(q["cliffs"]) > 6 else "")
                 if q["cliffs"] else "no cliff"),
              f"- **regimes**: {y['value']:.0%} of {y['years']} years made money (losing: "
              f"{', '.join(map(str, y['losing_years'])) or 'none'}); "
              + ", ".join(f"{k} {pct(v['mean'])} ({v['trades']:,})" for k, v in y["by_regime"].items()),
              f"- **live**: {live['buys']} buys, "
              + (f"{live['matched_buys']} also in its paper record, filled {pct(live['fill_gap'])} from it"
                 if live["matched_buys"] else "none matched to its paper record")
              + (f"; {live['closed_matched']} closed trades returned {pct(live['live_minus_paper'])} against paper"
                 if live["closed_matched"] else "; no closed trade to compare")
              + (" — **trails**" if live["trails"] else "")]
    if gap:
        L += ["", "## Live fills against the day's open, all sleeves", "", "| placed | buys | mean | t (by date) |", "|---|---:|---:|---:|"]
        L += [f"| {k} | {v['n']} | {pct(v['mean'])} | " + (f"{v['t']:.1f} |" if v["t"] is not None else "— |") for k, v in gap.items()]
    return "\n".join(L) + "\n"


def stored(conn) -> list:
    """Every strategy's newest battery, in the shape render() reads."""
    init(conn)
    by = {}
    for r in conn.execute("SELECT * FROM stress_battery b WHERE run_at=(SELECT MAX(run_at) FROM stress_battery WHERE "
                          "strategy_key=b.strategy_key) ORDER BY rowid"):
        s, res, live = by.setdefault(r["strategy_key"], ({"key": r["strategy_key"], "slot": r["slot"], "start": r["window_start"],
                                                          "end": r["window_end"]}, {"tests": {}}, {}))
        x = json.loads(r["detail"])
        (res if r["test"] == "verdict" else live if r["test"] == "live" else res["tests"].setdefault(r["test"], {})).update(x)
    return list(by.values())


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for f in ("register", "run", "report", "write"):
        ap.add_argument(f"--{f}", action="store_true")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    runtime.be_nice()
    from universe import load_config
    import experiment_registry as er
    cfg = load_config()
    conn = sqlite3.connect(cfg["database"]["market_data_path"], timeout=120)
    conn.row_factory = sqlite3.Row
    if a.register or a.run:
        e = register(conn, cfg)
        items = list(json.loads(e["spec"])["entry_rule"].values())   # exactly the registered sleeves
        print(f"{EXP}: {e['status']}, {len(items)} sleeves: " + ", ".join(f"{s['slot']} {s['key']} ({s['kind']}, to {s['end']})"
                                                                          for s in items))
        if a.run:
            if e["status"] != er.REGISTERED:
                raise SystemExit(f"{EXP} is {e['status']}: it runs once")
            er.start(conn, EXP)
            rows = run(conn, cfg, items, EXP)
            er.complete(conn, EXP, {s["key"]: {"verdict": r["verdict"], "failures": r["failures"]} for s, r, _ in rows},
                        f"{sum(r['verdict'] == 'PASS' for _, r, _ in rows)} of {len(rows)} sleeves pass all five tests")
    if a.run or a.report:
        text = render(stored(conn), pooled_gap(conn))
        print(text)
        if a.write:
            p = ROOT / "reports" / f"stress_battery_{date.today().isoformat()}.md"
            p.write_text(text)
            print(p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
