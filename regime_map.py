"""
Stage AF3 — which strategies do well or badly in which market regime (registered experiment `regime_map_v1`, plan:
docs/MARKET_REGIME_PLAN.md). Measured, never assumed: our own data already showed that a plain "bear market: stop
buying" rule would have cost the stock strategies money, and that SPY's next month was no worse in risk-off periods,
only more volatile.

WHAT IS MEASURED
  strategies  the live Lab holders (rotation slots), one representative per strategy style (the best-ranked factory
              strategy of each listed family), the factor basket, and the index sleeve (QQQ)
  trades      every trade the simulator takes on 2006-2026 (same costs, next-open fills, gap-through-stop as every
              backtest; survivors-only prices), run in chunks to fit memory; the factor basket from its monthly reviews;
              QQQ as non-overlapping 21-session holds
  regime      market_regime on the session BEFORE the entry fill (what was known when the decision was made): the
              phase (Bull / Correction / Bear / Rebound) and the label (risk_on / neutral / risk_off)

PASS RULE (registered before the run): a strategy gets a regime preference for regime R — "favor" or "avoid" — only if
its mean net return per trade entered in R differs from its mean outside R with the same sign and a date-clustered
|t| >= 2 in BOTH halves, 2006-2016 and 2017-2026. Everything else: no preference (trade it the same in every regime).

    ./venv/bin/python regime_map.py --run       # registers (once), runs, records the verdicts
    ./venv/bin/python regime_map.py --report
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import json
import logging
import sqlite3
import sys
from datetime import date

import numpy as np
import pandas as pd

log = logging.getLogger("regime_map")
EXP = "regime_map_v1"
HALVES = {"2006-2016": ("2006-01-01", "2016-12-31"), "2017-2026": ("2017-01-01", "2099-12-31")}
CHUNKS = [("2006-01-01", "2009-12-31"), ("2010-01-01", "2013-12-31"), ("2014-01-01", "2016-12-31"),
          ("2017-01-01", "2019-12-31"), ("2020-01-01", "2022-12-31"), ("2023-01-01", None)]
FAMILIES = ("kf_value", "quality_roa", "momentum_9_1", "earnings_surprise", "fcf_to_price", "kf_reversal",
            "rsi_reversion", "bollinger_reversion", "kf_low_volatility", "debt_reduction")
REGIMES = {"state": ("Bull", "Correction", "Bear", "Rebound"), "label": ("risk_on", "neutral", "risk_off")}
T_BAR = 2.0


def strategies(conn, cfg) -> list:
    """[(key, version, genome, group)]: the rotation holders and one representative per family in FAMILIES."""
    import ranking
    import slots
    import strategy_objects as so
    out = []
    held = slots.current(conn, cfg)
    for sl in sorted(slots.rotation_slots(cfg)):
        k = str((held.get(sl) or {}).get("strategy_key") or "")
        if k.startswith("paper:"):
            raw = conn.execute("SELECT strategy FROM paper_runs WHERE run_id=?", (k.split(":", 1)[1],)).fetchone()
            try:
                g = json.loads(raw[0]) if raw else None
            except (TypeError, ValueError):
                g = None
            if isinstance(g, dict) and g.get("entry"):
                out.append((k, 1, g, f"slot {sl} holder"))
    seen = set()
    for r in ranking.rank(conn, cfg):
        k, fam = str(r["strategy_key"]), r.get("family")
        if not k.startswith("fx_") or not r.get("passes_gate") or fam not in FAMILIES or fam in seen:
            continue
        g = so.genome(conn, k, r["version"])
        if g and g.get("entry"):
            out.append((k, int(r["version"]), g, fam))
            seen.add(fam)
    return out


def register(conn, strats: list) -> dict:
    import experiment_registry as er
    try:
        return er.get(conn, EXP)
    except er.RegistryError:
        pass
    spec = {"primary_metric": "mean net return per trade by the regime on the session before entry",
            "universe": "survivors-only prices, the tradeable universe and floors of every backtest",
            "entry_rule": {k: grp for k, _, _, grp in strats} | {"factor_basket": "published_four monthly",
                                                                  "QQQ": "21-session holds"},
            "exit_rule": "each strategy's own", "holding_period": "each strategy's own",
            "cost_assumptions": "costs.CostModel, next-open fills", "evaluation_period": HALVES,
            "data_version": "market_regime built 2026-12-23 (FRED VIXCLS, BAA10Y, T10Y3M, ICSA, NFCI; SPY; breadth)",
            "stopping_rule": "one run", "sample_size": "every trade", "holdout_policy": "both halves must agree",
            "regimes": REGIMES, "pass_rule": f"same-sign difference (in regime vs outside) with date-clustered |t| >= "
                                             f"{T_BAR:g} in both halves -> favor / avoid; else no preference"}
    er.create(conn, EXP, "Some strategies earn clearly more, or less, per trade in some market regimes, consistently in "
              "2006-2016 and 2017-2026.", "claude (owner 2026-12-23: build the regime engine)", spec)
    er.register(conn, EXP)
    return er.get(conn, EXP)


def stock_trades(conn, cfg, strats: list) -> pd.DataFrame:
    """Every simulated trade of every stock strategy, chunk by chunk: key, entry_date, ret (net / position size)."""
    import gc
    import costs as costs_mod
    import factory_pipeline as fp
    import simulator
    import storage
    end_all = conn.execute("SELECT MAX(date) FROM prices WHERE ticker='SPY'").fetchone()[0]
    size = float(cfg["risk"]["position_size_usd"])
    cm = costs_mod.CostModel(cfg)
    rows = []
    for a, b in CHUNKS:
        b = b or end_all
        genomes = [g for _, _, g, _ in strats]
        need = any(fp._needs_fund({}, g) for g in genomes)
        p = fp.panel(conn, cfg, (a, b), need, cols=storage.columns_read(genomes))
        if p is None:
            continue
        for k, _, g, _ in strats:
            try:
                r = simulator.simulate(g, p, cm, size, max_entries=100000)
                tf = simulator.trades_frame(r, p)
            except Exception as e:                           # noqa: BLE001 — one strategy, not the run
                log.warning(f"{k} {a}: {type(e).__name__}: {e}")
                continue
            if len(tf):
                rows.append(pd.DataFrame({"key": k, "entry_date": pd.to_datetime(tf["entry_date"]),
                                          "ret": tf["net_pnl_usd"].to_numpy(float) / size}))
        del p
        gc.collect()
        log.info(f"chunk {a}..{b} done")
    return pd.concat(rows, ignore_index=True) if rows else pd.DataFrame(columns=["key", "entry_date", "ret"])


def basket_trades(conn, cfg) -> pd.DataFrame:
    """The factor basket's monthly review-to-review returns (the published_four backtest's equity), dated at the review."""
    import conviction as cv
    end = conn.execute("SELECT MAX(date) FROM prices WHERE ticker='SPY'").fetchone()[0]
    df = cv.add_mom_12_1(cv._load_panel(conn, cfg, "2005-12-01", end))
    r = cv.backtest(conn, cfg, "published_four", "2006-01-01", end, df=df, **cv.PUB_ARGS)
    eq = r["equity"]["equity"]
    ret = eq.pct_change().shift(-1).dropna()                 # the return over the month that follows each review
    return pd.DataFrame({"key": "factor_basket", "entry_date": pd.to_datetime(ret.index), "ret": ret.to_numpy(float)})


def index_trades(conn, ticker: str = "QQQ") -> pd.DataFrame:
    s = pd.read_sql_query("SELECT date, close FROM prices WHERE ticker=? AND date >= '2006-01-01' ORDER BY date", conn,
                          params=(ticker,))
    px = pd.Series(s["close"].to_numpy(float), index=pd.to_datetime(s["date"]))
    starts = px.index[::21]
    fwd = (px.shift(-21) / px - 1).reindex(starts).dropna()
    return pd.DataFrame({"key": ticker, "entry_date": fwd.index, "ret": fwd.to_numpy(float)})


def tag(conn, trades: pd.DataFrame) -> pd.DataFrame:
    """Each trade with the regime of the session BEFORE its entry (known at the decision)."""
    reg = pd.read_sql_query("SELECT date, state, label FROM market_regime ORDER BY date", conn)
    reg["date"] = pd.to_datetime(reg["date"])
    t = trades.sort_values("entry_date").copy()
    # one date unit on both sides: a table that starts from an empty chunk arrives in another, and merge_asof refuses it
    t["decide"] = (t["entry_date"] - pd.Timedelta(days=1)).astype(reg["date"].dtype)
    out = pd.merge_asof(t, reg.rename(columns={"date": "rdate"}), left_on="decide", right_on="rdate",
                        direction="backward")
    return out.dropna(subset=["state", "label"])


def verdicts(tagged: pd.DataFrame) -> dict:
    """{key: {"rows": [...], "favor": [...], "avoid": [...]}} by the registered rule."""
    import forward_stats as fs
    out = {}
    for key, g in tagged.groupby("key"):
        rows, favor, avoid = [], [], []
        for dim, values in REGIMES.items():
            for v in values:
                signs, ok = [], True
                for half, (a, b) in HALVES.items():
                    h = g[(g["entry_date"] >= a) & (g["entry_date"] <= b)]
                    inside, outside = h[h[dim] == v], h[h[dim] != v]
                    if len(inside) < 10 or len(outside) < 10:
                        ok = False
                        rows.append({"dim": dim, "regime": v, "half": half, "n_in": int(len(inside))})
                        continue
                    # difference of means over the two date-clustered standard errors (trades on one day move together)
                    se = [fs.cluster_stats(x["ret"].to_numpy(), x["entry_date"].dt.strftime("%Y-%m-%d").to_numpy())["se"]
                          for x in (inside, outside)]
                    diff = float(inside["ret"].mean() - outside["ret"].mean())
                    den = float(np.sqrt(np.nansum(np.square(se)))) if all(x == x for x in se) else float("nan")
                    t = diff / den if den and den == den else float("nan")
                    rows.append({"dim": dim, "regime": v, "half": half, "n_in": int(len(inside)),
                                 "dates_in": int(inside["entry_date"].nunique()), "mean_in": float(inside["ret"].mean()),
                                 "mean_out": float(outside["ret"].mean()), "diff": diff, "t": t})
                    signs.append(np.sign(diff) if (t == t and abs(t) >= T_BAR) else 0)
                if ok and len(signs) == 2 and signs[0] == signs[1] != 0:
                    (favor if signs[0] > 0 else avoid).append(f"{dim}={v}")
        out[key] = {"rows": rows, "favor": favor, "avoid": avoid, "trades": int(len(g))}
    return out


def run(conn, cfg) -> dict:
    import experiment_registry as er
    strats = strategies(conn, cfg)
    e = register(conn, strats)
    if e["status"] != er.REGISTERED:
        raise SystemExit(f"{EXP} is {e['status']}")
    er.start(conn, EXP)
    keys = set(json.loads(e["spec"])["entry_rule"])
    strats = [s for s in strats if s[0] in keys]             # exactly the registered set
    trades = pd.concat([stock_trades(conn, cfg, strats), basket_trades(conn, cfg), index_trades(conn)],
                       ignore_index=True)
    v = verdicts(tag(conn, trades))
    groups = {k: grp for k, _, _, grp in strats} | {"factor_basket": "factor basket", "QQQ": "index sleeve"}
    summary = {k: {"group": groups.get(k, k), "trades": x["trades"], "favor": x["favor"], "avoid": x["avoid"]}
               for k, x in v.items()}
    er.complete(conn, EXP, {"verdicts": summary, "rows": {k: x["rows"] for k, x in v.items()}},
                f"{sum(1 for x in summary.values() if x['favor'] or x['avoid'])} of {len(summary)} strategies have a "
                "regime preference")
    return {"summary": summary, "rows": {k: x["rows"] for k, x in v.items()}}


def render(res: dict) -> str:
    L = [f"# {EXP}: strategy results by market regime (2006-2016 and 2017-2026 must agree)", "",
         "Mean net return per trade entered in each regime vs outside it; a preference needs a same-sign difference "
         f"with date-clustered |t| >= {T_BAR:g} in both halves.", "",
         "| strategy | group | trades | favor | avoid |", "|---|---|---:|---|---|"]
    for k, x in sorted(res["summary"].items(), key=lambda kv: kv[1]["group"]):
        L.append(f"| {k[:36]} | {x['group']} | {x['trades']:,} | {', '.join(x['favor']) or '—'} | "
                 f"{', '.join(x['avoid']) or '—'} |")
    L += ["", "## Mean net return per trade by phase (both halves)", "",
          "| strategy | half | Bull | Correction | Bear | Rebound |", "|---|---|---:|---:|---:|---:|"]
    for k, rows in sorted(res["rows"].items()):
        for half in HALVES:
            cells = {r["regime"]: r for r in rows if r["dim"] == "state" and r["half"] == half and "mean_in" in r}
            L.append(f"| {k[:30]} | {half} | " + " | ".join(
                f"{cells[s]['mean_in']:+.2%} (n {cells[s]['n_in']})" if s in cells else "—" for s in REGIMES["state"])
                + " |")
    return "\n".join(L) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--report", action="store_true")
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
        with open(f"reports/regime_map_{date.today().isoformat()}.md", "w") as fh:
            fh.write(text)
    elif a.report:
        import experiment_registry as er
        e = er.get(conn, EXP)
        print(render(json.loads(e["results"]) | {"summary": json.loads(e["results"])["verdicts"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
