"""
ETF rotation as strategies in the tournament (owner, 2026-09-27: sector / ETF rotation).

A DECLARED grid, fixed here before any result: universe {sectors, assets} x lookback
{63, 126, 252 sessions} x top_k {1, 3}, always with the absolute-momentum filter (step
into SHY when momentum is not positive) — 12 variants. Each is a strategy object like
every other and goes through the same gates, measured by rotation.backtest (next-open
fills, 5 bp a side):

    backtest   2006-2019    net per trade > 0, else REJECTED
    validation 2020-2022    net per trade > 0, else REJECTED
    unseen     2023 -> today  one look, stored in holdout_results (the ranking gates on it)

Survivors are enrolled in paper trading (a paper fund whose strategy is the rotation
rule — paper_trading._rotation_step) and ranked by ranking.py from these results; a slot
holding one trades the fund's top ETF (slot_trader._rotation_signals). The factory
pipeline's §28 perturbation suite does not apply to a monthly ETF rule; the lookback
grid is its parameter check, and every variant's result is kept.

    ./venv/bin/python rotation_funds.py --run
    ./venv/bin/python rotation_funds.py --report
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import datetime as dt
import itertools
import json
import logging
import sqlite3
import sys

import league
import strategy_objects as so

log = logging.getLogger("rotation_funds")
ACTOR = "rotation_funds"
GRID = {"universe": ["sectors", "assets"], "lookback": [63, 126, 252], "top_k": [1, 3]}
WINDOWS = {"backtest": ("2006-01-01", "2019-12-31"), "validation": ("2020-01-01", "2022-12-31")}
UNSEEN = "2023-01-01"
SIZE = 20.0


def variants() -> list:
    return [{"universe": u, "lookback": lb, "top_k": k, "abs_filter": True}
            for u, lb, k in itertools.product(GRID["universe"], GRID["lookback"], GRID["top_k"])]


def genome(p: dict) -> dict:
    if p.get("rule"):
        import etf_rules
        return etf_rules.genome(p)
    # A 3 x ATR price stop for the live plan (a plan needs one); no time exit that would
    # close a position the fund still holds — max hold far beyond a month's rebalance.
    return {"rotation": p, "risk": {"stop_atr_multiple": 3.0, "max_hold_days": 252}}


def name(p: dict) -> str:
    return describe(p)["name"]


def describe(p: dict) -> dict:
    """Name, family and hypothesis, for a momentum variant or a published rule (etf_rules.py)."""
    if p.get("rule"):
        import etf_rules
        return etf_rules.describe(p)
    return {"name": _variant_name(p), "family": f"etf_rotation_{p['universe']}",
            "hypothesis": "Relative + absolute momentum across ETFs (Faber 2007; Antonacci 2014)."}


def _variant_name(p: dict) -> str:
    return (f"ETF Rotation {p['universe']} {p['lookback']}d top{p['top_k']}"
            + (" +cash" if p["abs_filter"] else ""))


def _metrics(bt: dict) -> dict:
    n = bt["n_trades"]
    return {"trades": n, "net_usd": bt["mean_net"] * n * SIZE, "gross_usd": bt["mean_gross"] * n * SIZE,
            "costs_usd": (bt["mean_gross"] - bt["mean_net"]) * n * SIZE, "win_rate": bt["win_rate"],
            "return_pct": bt["cagr"] * 100, "max_drawdown_pct": bt["max_drawdown"] * 100}


def avg_hold(bt: dict, close) -> float | None:
    """Average holding period in sessions from a rotation backtest's trades."""
    idx = {d: i for i, d in enumerate(close.index)}
    spans = [idx[t["exit_date"]] - idx[t["entry_date"]] for t in bt.get("trades", [])
             if t["entry_date"] in idx and t["exit_date"] in idx]
    return sum(spans) / len(spans) if spans else None


def record_holds(conn) -> int:
    """Measured average hold for every registered rotation variant (2006 -> today)."""
    import hold_period
    import rotation
    end = conn.execute("SELECT MAX(date) FROM prices WHERE ticker='SPY'").fetchone()[0]
    tickers = sorted(set(sum(rotation.UNIVERSES.values(), [])))
    close, open_ = rotation.load(conn, tickers, "2004-01-01", end)
    n = 0
    for p in variants():
        key = so.key_for("etf_rotation", p)
        for (ver,) in conn.execute("SELECT version FROM league_strategies WHERE strategy_key=?", (key,)).fetchall():
            h = avg_hold(rotation.backtest(close, open_, p, "2006-01-01", end), close)
            if h:
                hold_period.record(conn, key, ver, h, "rotation backtest 2006-today")
                n += 1
    conn.commit()
    return n


def _made_money(bt: dict) -> bool:
    """Above zero per trade and for the whole window."""
    return bool(bt["n_trades"]) and bt["mean_net"] > 0 and bt["cagr"] > 0


def evaluate(conn, cfg, p: dict, close, open_, end: str, backtest=None) -> dict:
    """Register one variant and take it through backtest -> validation -> unseen -> paper. `backtest(start, end)` measures a
    published rule (etf_rules.simulate); without it, the momentum ranking."""
    import holdout
    import rotation
    backtest = backtest or (lambda a, b: rotation.backtest(close, open_, p, a, b))
    key, says, stop = so.key_for("etf_rotation", p), describe(p), genome(p)["risk"]["stop_atr_multiple"]
    obj = {"strategy_key": key, **says, "league": "etf_macro", "genome": genome(p), "parameters": p, "source": "etf_rotation",
           "source_ref": "etf_rules" if p.get("rule") else "rotation_funds", "data_requirements": ["prices"]}
    reg = so.register(conn, obj, author=ACTOR)
    ver = reg["version"]
    st = league.canonical(league.state(conn, key, ver))
    out = {"key": key, "name": name(p)}
    if st != league.DISCOVERED:
        out["state"] = st
        return out
    so.decide(conn, key, ver, "PROMOTE", f"rotation rule specified with a {stop:g} x ATR stop", to_state=league.SPECIFIED)
    res = {}
    for phase, (a, b) in WINDOWS.items():
        bt = backtest(a, b)
        m = _metrics(bt)
        so.record_metrics(conn, key, ver, phase, window=json.dumps([a, b]), **m,
                          detail={"cagr": bt["cagr"], "benchmark_cagr": bt["benchmark_cagr"]})
        res[phase] = bt
        out[phase] = bt["mean_net"]
    import hold_period
    hold_period.record(conn, key, ver, avg_hold(res["backtest"], close), "rotation backtest")
    so.decide(conn, key, ver, "PROMOTE", f"backtested: {res['backtest']['n_trades']} trades",
              to_state=league.BACKTESTED, evidence=_metrics(res["backtest"]))
    if not _made_money(res["backtest"]):
        so.decide(conn, key, ver, "REJECT", f"backtest net {res['backtest']['mean_net']:+.3%}/trade",
                  to_state=league.REJECTED)
        out["state"] = "REJECTED"
        return out
    if not _made_money(res["validation"]):
        so.decide(conn, key, ver, "REJECT", f"validation net {res['validation']['mean_net']:+.3%}/trade",
                  to_state=league.REJECTED)
        out["state"] = "REJECTED"
        return out
    so.decide(conn, key, ver, "PROMOTE", "validated out of sample", to_state=league.VALIDATED,
              classification="PROFITABLE", evidence=_metrics(res["validation"]))
    # One look at the unseen window, stored exactly as holdout.py stores it.
    holdout.init(conn)
    if not holdout.result(conn, key, ver):
        u = backtest(UNSEEN, end)
        n = u["n_trades"]
        spy = close["SPY"].dropna()
        spy = spy[(spy.index >= UNSEEN) & (spy.index <= end)]
        conn.execute("INSERT INTO holdout_results (strategy_key, version, window_start, window_end, trades, gross_usd, "
                     "costs_usd, net_usd, per_trade, win_rate, excess_vs_null_usd, gap_loss_usd, evaluated_at) "
                     "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                     (key, ver, UNSEEN, end, n, u["mean_gross"] * n * SIZE,
                      (u["mean_gross"] - u["mean_net"]) * n * SIZE, u["mean_net"] * n * SIZE,
                      u["mean_net"] if n else None, u["win_rate"], None, 0.0,
                      dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")))
        out["unseen"] = u["mean_net"]
        out["unseen_cagr"], out["spy_cagr"] = u["cagr"], u["benchmark_cagr"]
    so.decide(conn, key, ver, "PROMOTE", "a published ETF rule at its published setting" if p.get("rule") else
              "monthly ETF rule: the lookback grid is its parameter check",
              to_state=league.PROMISING, classification="PROMISING")
    import factory_pipeline as fp
    fp.enroll(conn, cfg, key, ver, so.meta(conn, key, ver) or {}, genome(p))
    out["state"] = "PAPER"
    return out


def run(conn, cfg) -> list:
    import rotation
    end = conn.execute("SELECT MAX(date) FROM prices WHERE ticker='SPY'").fetchone()[0]
    tickers = sorted(set(sum(rotation.UNIVERSES.values(), [])))
    close, open_ = rotation.load(conn, tickers, "2004-01-01", end)
    out = [evaluate(conn, cfg, p, close, open_, end) for p in variants()]
    conn.commit()
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--holds", action="store_true", help="record measured average holds")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    from universe import load_config
    cfg = load_config()
    conn = sqlite3.connect(cfg["database"]["market_data_path"], timeout=120)
    conn.row_factory = sqlite3.Row
    if a.holds:
        print(f"holds recorded for {record_holds(conn)} variants")
    if a.run:
        for r in run(conn, cfg):
            print(f"  {r['name']:<42} {r.get('state', ''):<10} "
                  + " ".join(f"{k} {r[k]:+.2%}" for k in ("backtest", "validation", "unseen") if r.get(k) is not None)
                  + (f"  (unseen CAGR {r['unseen_cagr']:+.1%} vs SPY {r['spy_cagr']:+.1%})" if "unseen_cagr" in r else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
