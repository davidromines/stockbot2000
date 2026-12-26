"""
Earnings-skip rule and stop widths, backtested (Stage AD3.5 / AD3.6). Two registered experiments, one run.
Research only: a passing result changes nothing live — a live stop or entry rule changes only through AD6's evidence
gate and the owner.

THE STRATEGIES (frozen into both specs at registration, genome and all, so a later slot or ranking change cannot change
what was tested): the medium-term slot holders with an entry rule, plus the ranking's top TOP strategies that pass its
gate, are not search strategies and have an entry rule — what can hold a slot at the monthly review.

DATA: the ranking's own basis — the factory backtest window (config factory.backtest_window), real panel plus the
synthetic dead companies (`as_is`, survivorship_backtest's loaders), next-open fills, costs.CostModel, exits priced off
unfiltered closes, at most CAP entries per strategy (uniform sample). Every signal is an independent trade in the
simulator, so a rule that only REMOVES entries is exactly the baseline's trade list minus those entries: the
comparison is paired by construction.

1. `earnings_skip_v1` (AD3.5). The study (earnings_study.py, 2026-10-19) found 5-session windows across an 8-K 2.02
   announcement have 1.64x the dispersion of control windows and no higher mean. Rule tested: skip an entry when the
   stock reports within N sessions of the fill (the fill session counts as the first; an announcement after 16:00 New
   York time belongs to the next session). Primary N = 5; N = 3 and 10 reported, not deciding. Strategies whose rule
   reads earnings columns (storage.SUE_COLS) are excluded — they are ABOUT the report.
   Report dates come from edgar_events (8-K item 2.02), which covers ~400-565 tickers a year in 2016-2019, so the test
   runs on COVERED ticker-years only (>= COVER_MIN reports that calendar year): elsewhere the rule could not bind and
   would only dilute the comparison. Robustness: a point-in-time PREDICTED date (the last known report + PRED_DAYS
   calendar days), since a live rule reads a calendar published in advance and the actual date is a mild look-ahead.
   PASS iff all four hold (written before any result):
     a. per-trade Sharpe (mean / sd of net return per trade, covered trades) is higher with the rule in a majority of
        the strategies that have >= MIN_REMOVED removed trades;
     b. the mean over those strategies of the removed trades' mean net return is <= that of the kept trades' (the
        rule does not throw away the better trades);
     c. pooled over those strategies, (a)'s mean Sharpe change is > 0 in a majority of calendar years;
     d. the predicted-date version also satisfies (a).
2. `stop_width_slots_v1` (AD3.6). Cells: stop_atr_multiple in STOPS, each strategy's own entry, hold, exit and
   take-profit unchanged. Per strategy and cell, paired by trade (same entries): ADOPTABLE iff the change in net return
   per trade is > 0 with a date-clustered t >= T_NEED (about a Bonferroni 5% across the five cells) AND > 0 in a
   majority of calendar years. The 2026-09-24 sweep (`stop_width`) found tighter stops did worse on rising_200, so
   "nothing adoptable" is a live possibility and is a result.

    ./venv/bin/python risk_sweep.py --register                     # freezes the strategies; prints them
    ./run_bounded.sh ./venv/bin/python risk_sweep.py --run         # resumable per strategy (data/risk_sweep.jsonl)
    ./venv/bin/python risk_sweep.py --report [--write]             # verdicts; completes both experiments when done

3. `slot_stops_v1` (owner 2026-12-11): tighter stops for the real-money slot holders — see the section above main().
    ./run_bounded.sh ./venv/bin/python risk_sweep.py --slots --run   # registers first; resumable (data/slot_stops.jsonl)
    ./venv/bin/python risk_sweep.py --slots --report --write
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import gc
import json
import logging
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from universe import load_config

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("risk_sweep")

ROOT = Path(__file__).resolve().parent
EXP_EARN = "earnings_skip_v1"
EXP_STOP = "stop_width_slots_v1"
STOPS = (1.5, 2.0, 3.0, 4.0, 6.0)
SKIP_N = (3, 5, 10)
PRIMARY_N = 5
TOP = 20
CAP = 20000
COVER_MIN = 3
PRED_DAYS = 91
MIN_REMOVED = 30
T_NEED = 2.58
SINK = ROOT / "data" / "risk_sweep.jsonl"


# --- the strategies ------------------------------------------------------------------

def candidates(conn, cfg, top: int = TOP) -> dict:
    """name -> {key, version, genome}: medium-term slot holders with an entry rule, then the ranking's top `top`."""
    import ranking
    import slots
    out = {}

    def add(key, ver):
        name = f"{key}@v{ver}"
        if name in out or ranking.from_search(conn, key):
            return False
        try:
            g = slots.genome_for(conn, key, ver)
        except Exception:                                          # noqa: BLE001
            return False
        if not g or not g.get("entry") or not isinstance(g.get("risk"), dict):
            return False
        out[name] = {"key": key, "version": int(ver), "genome": g}
        return True

    for _, h in sorted(slots.current(conn, cfg).items()):
        if h and not str(h["strategy_key"]).startswith("intraday:"):
            add(h["strategy_key"], h["version"])
    n = 0
    for r in ranking.rank(conn, cfg):
        if n >= top:
            break
        if r["passes_gate"] and add(r["strategy_key"], r["version"]):
            n += 1
    return out


def about_earnings(genome: dict) -> bool:
    import storage
    return bool(storage.columns_read([genome]) & set(storage.SUE_COLS))


def with_stop(genome: dict, mult: float) -> dict:
    g = json.loads(json.dumps(genome))
    g.setdefault("risk", {})["stop_atr_multiple"] = float(mult)
    return g


# --- report dates ----------------------------------------------------------------------

def report_sessions(events: pd.DataFrame, sessions: np.ndarray) -> dict:
    """ticker -> sorted session indices of each report's reaction session (earnings_study's convention)."""
    out = {}
    for t, g in events.groupby("ticker"):
        idx = np.searchsorted(sessions, g["day"].to_numpy().astype(str))
        same = (idx < len(sessions)) & (sessions[np.minimum(idx, len(sessions) - 1)] == g["day"].to_numpy().astype(str))
        idx = idx + (g["after_close"].to_numpy().astype(bool) & same)
        idx = idx[idx < len(sessions)]
        if idx.size:
            out[str(t)] = np.unique(idx)
    return out


def covered(events: pd.DataFrame, min_reports: int = COVER_MIN) -> set:
    """{(ticker, year)} with at least `min_reports` reports that calendar year."""
    y = events.assign(year=events["day"].astype(str).str[:4])
    n = y.groupby(["ticker", "year"]).size()
    return {(str(t), str(yr)) for (t, yr), k in n.items() if k >= min_reports}


def skip_mask(tickers, sig, rep: dict, n: int) -> np.ndarray:
    """True where a report session R satisfies sig+1 <= R <= sig+n (the fill session is the first of n)."""
    out = np.zeros(len(sig), dtype=bool)
    for i, (t, s) in enumerate(zip(tickers, sig)):
        r = rep.get(t)
        if r is None or s < 0:
            continue
        j = np.searchsorted(r, s + 1)
        out[i] = j < len(r) and r[j] <= s + n
    return out


def predicted_mask(tickers, sig, rep: dict, sessions: np.ndarray, n: int, days: int = PRED_DAYS) -> np.ndarray:
    """The point-in-time version: the next report is predicted as the last report on or before the signal + `days`."""
    out = np.zeros(len(sig), dtype=bool)
    for i, (t, s) in enumerate(zip(tickers, sig)):
        r = rep.get(t)
        if r is None or s < 0:
            continue
        j = np.searchsorted(r, s, side="right") - 1
        if j < 0:
            continue
        p_day = (date.fromisoformat(str(sessions[r[j]])[:10]) + timedelta(days=days)).isoformat()
        p = int(np.searchsorted(sessions, p_day))
        out[i] = s + 1 <= p <= s + n
    return out


# --- statistics (pure; tested) ----------------------------------------------------------

def sharpe(x) -> float:
    x = np.asarray(x, dtype=float)
    if len(x) < 3:
        return float("nan")
    sd = float(x.std(ddof=1))
    return float(x.mean() / sd) if sd > 0 else float("nan")


def earn_summary(ret, years, cov, masks: dict) -> dict:
    """Per strategy: covered trades' baseline vs each rule (`masks`: label -> removed mask)."""
    ret, years, cov = np.asarray(ret, float), np.asarray(years).astype(str), np.asarray(cov, bool)
    out = {"covered": int(cov.sum()), "base_mean": float(ret[cov].mean()) if cov.any() else None,
           "base_sharpe": sharpe(ret[cov]), "rules": {}}
    for label, m in masks.items():
        rem, kept = cov & np.asarray(m, bool), cov & ~np.asarray(m, bool)
        by_year = {}
        for y in sorted(set(years[cov])):
            b, k = cov & (years == y), kept & (years == y)
            by_year[y] = sharpe(ret[k]) - sharpe(ret[b])
        out["rules"][label] = {"removed": int(rem.sum()), "kept": int(kept.sum()),
                               "removed_mean": float(ret[rem].mean()) if rem.any() else None,
                               "kept_mean": float(ret[kept].mean()) if kept.any() else None,
                               "removed_sd": float(ret[rem].std(ddof=1)) if rem.sum() > 2 else None,
                               "kept_sd": float(ret[kept].std(ddof=1)) if kept.sum() > 2 else None,
                               "d_sharpe": sharpe(ret[kept]) - sharpe(ret[cov]), "d_sharpe_by_year": by_year}
    return out


def stop_summary(base_ret, cell_ret, dates, years) -> dict:
    """A stop cell against the strategy as it is, paired by trade."""
    import forward_stats as fs
    d = np.asarray(cell_ret, float) - np.asarray(base_ret, float)
    years = np.asarray(years).astype(str)
    cs = fs.cluster_stats(d, pd.Series(dates).astype(str).to_numpy()) if len(d) > 2 else {"t": float("nan")}
    by_year = {y: float(d[years == y].mean()) for y in sorted(set(years))}
    return {"n": int(len(d)), "mean": float(np.mean(cell_ret)) if len(d) else None, "d_mean": float(d.mean()) if len(d) else None,
            "t": cs.get("t"), "dates": cs.get("clusters"), "d_by_year": by_year,
            "sharpe": sharpe(cell_ret), "d_sharpe": sharpe(cell_ret) - sharpe(base_ret)}


def earn_verdict(rows: list, primary: str = f"skip{PRIMARY_N}", pred: str = f"pred{PRIMARY_N}") -> dict:
    """The pre-registered PASS rule over the per-strategy earnings summaries."""
    use = [r for r in rows if r["rules"].get(primary, {}).get("removed", 0) >= MIN_REMOVED]
    if not use:
        return {"strategies": 0, "call": "NO DATA", "a": False, "b": False, "c": False, "d": False}
    ds = [r["rules"][primary]["d_sharpe"] for r in use]
    a = sum(1 for x in ds if x == x and x > 0) * 2 > len(use)
    rm = [r["rules"][primary]["removed_mean"] for r in use]
    km = [r["rules"][primary]["kept_mean"] for r in use]
    b = float(np.mean(rm)) <= float(np.mean(km))
    years = sorted({y for r in use for y in r["rules"][primary]["d_sharpe_by_year"]})
    yv = {y: np.nanmean([r["rules"][primary]["d_sharpe_by_year"].get(y, np.nan) for r in use]) for y in years}
    c = sum(1 for v in yv.values() if v == v and v > 0) * 2 > len(yv) if yv else False
    pu = [r for r in use if pred in r["rules"]]
    pd_ = [r["rules"][pred]["d_sharpe"] for r in pu]
    d = bool(pu) and sum(1 for x in pd_ if x == x and x > 0) * 2 > len(pu)
    return {"strategies": len(use), "a": a, "b": b, "c": c, "d": d,
            "mean_d_sharpe": float(np.nanmean(ds)), "removed_mean": float(np.mean(rm)), "kept_mean": float(np.mean(km)),
            "year_d_sharpe": {y: float(v) for y, v in yv.items()},
            "call": "PASS: worth a paper rule for non-earnings strategies" if (a and b and c and d) else "FAIL"}


def stop_verdict(s: dict) -> bool:
    by = [v for v in s["d_by_year"].values() if v == v]
    return (s["d_mean"] or 0) > 0 and (s["t"] or 0) >= T_NEED and sum(1 for v in by if v > 0) * 2 > len(by)


# --- the run --------------------------------------------------------------------------------

def spec(strategies: dict, window, which: str) -> dict:
    common = {
        "universe": "config universe.tradeable_types with risk.min_price and risk.min_dollar_volume floors, plus the "
                    "synthetic dead companies (as_is) — the ranking's basis",
        "entry_rule": {k: v["genome"] for k, v in strategies.items()},
        "holding_period": "each strategy's own max_hold_days",
        "cost_assumptions": "costs.CostModel(config); next-open fills; exits priced off unfiltered closes",
        "evaluation_period": list(window),
        "data_version": "market_data.db at run time; current synthetic build (survivorship_backtest.generator)",
        "stopping_rule": "each strategy computed once; one evaluation when all are done",
        "sample_size": f"all signals, at most {CAP:,} entries per strategy (uniform sample)",
        "holdout_policy": "factory backtest window only; the 2023-today unseen window and the sealed holdout untouched",
    }
    if which == "earn":
        return {**common, "primary_metric": "change in per-trade Sharpe (mean/sd of net return) on covered ticker-years "
                                            f"when entries within {PRIMARY_N} sessions of an 8-K 2.02 report are skipped",
                "exit_rule": {"skip_n": list(SKIP_N), "primary_n": PRIMARY_N, "covered_min_reports": COVER_MIN,
                              "predicted_days": PRED_DAYS, "min_removed": MIN_REMOVED,
                              "fixed": "each strategy's own exits; strategies reading SUE columns excluded"},
                "pass_rule": "a: Sharpe up in a majority of strategies; b: removed trades' mean <= kept; c: pooled change "
                             "> 0 in a majority of years; d: the predicted-date version satisfies a"}
    return {**common, "primary_metric": "change in net return per trade against the strategy as it is, paired by trade",
            "exit_rule": {"stop_atr_multiple": list(STOPS), "fixed": "each strategy's own entry, hold, exit, take-profit"},
            "adoption_rule": f"d_mean > 0 with date-clustered t >= {T_NEED} AND > 0 in a majority of years"}


def register(conn, cfg) -> dict:
    """Both experiments with the same frozen strategies; afterwards read them back."""
    import experiment_registry as er
    import survivorship_backtest as sb
    window = sb.window_of(cfg)
    try:
        return json.loads(er.get(conn, EXP_STOP)["spec"])["entry_rule"]
    except er.RegistryError:
        pass
    strategies = candidates(conn, cfg)
    if not strategies:
        raise SystemExit("no strategy with an entry rule to test")
    er.create(conn, EXP_EARN, "Skipping entries within 5 sessions of an earnings report raises non-earnings strategies' "
              "per-trade Sharpe without dropping their better trades, in most strategies and most years, with actual and "
              "predicted report dates. Fails if any of the four conditions fails.", "Claude (owner 'keep building', "
              "2026-10-20)", spec(strategies, window, "earn"))
    er.register(conn, EXP_EARN)
    er.create(conn, EXP_STOP, "A different ATR stop multiple raises a slot candidate's net return per trade, by more than "
              "noise across five cells and in most years. Fails for a strategy if no cell does.", "Claude (owner 'keep "
              "building', 2026-10-20)", spec(strategies, window, "stop"))
    er.register(conn, EXP_STOP)
    return {k: v["genome"] for k, v in strategies.items()}


def _done(sink: Path = SINK) -> set:
    if not sink.exists():
        return set()
    return {json.loads(x)["strategy"] for x in sink.read_text().splitlines() if x.strip()}


def run(conn, cfg, strategies: dict, sink: Path = SINK) -> int:
    import costs as costs_mod
    import earnings_study
    import experiment_registry as er
    import simulator
    import storage
    import survivorship_backtest as sb
    for e in (EXP_EARN, EXP_STOP):
        if er.get(conn, e)["status"] == er.REGISTERED:
            er.start(conn, e)
    window = sb.window_of(cfg)
    done = _done(sink)
    todo = {k: g for k, g in strategies.items() if k not in done}
    if not todo:
        return 0
    size = float(cfg["risk"]["position_size_usd"])
    cm = costs_mod.CostModel(cfg)
    sessions = np.array([str(r[0])[:10] for r in conn.execute("SELECT date FROM prices WHERE ticker='SPY' ORDER BY date")])
    ev = earnings_study.events(conn, str(int(window[0][:4]) - 1) + "-01-01", str(int(window[1][:4]) + 1) + "-12-31")
    rep = report_sessions(ev, sessions)
    cov = covered(ev)
    wrote = 0
    for fund in (False, True):                           # one real panel at a time keeps memory bounded
        group = {k: g for k, g in todo.items() if storage.needs_panel(g) == fund}
        if not group:
            continue
        need = storage.columns_read(list(group.values()))
        real, real_ex = sb._real(conn, cfg, window, fund, need if fund else None, sb.SIM_COLS | need)
        srows, sex = sb.synthetic_frames(conn, cfg, window, "as_is", fundamentals=fund, extras=need)
        df, ex = sb._combine(real, sb._trim(srows, sb.SIM_COLS | need)), sb._combine(real_ex, sex)
        del real, real_ex, srows, sex
        gc.collect()
        panel = simulator.Panel(df, exit_prices=ex)
        del df, ex
        gc.collect()
        tick_all = panel.df["ticker"].astype(str).to_numpy()
        for name, g in group.items():
            base = simulator.simulate(g, panel, cm, size, max_entries=CAP)
            n = int(base["n_trades"])
            row = {"strategy": name, "trades": n, "signals": int(base.get("n_signals") or 0),
                   "stop": float(g["risk"].get("stop_atr_multiple", 2.0)), "about_earnings": about_earnings(g)}
            if n:
                idx = np.asarray(base["entry_rows"], dtype=int)
                ret = np.asarray(base["pnl_series"], float) / size
                dts = np.asarray(pd.to_datetime(panel.dates[idx]).strftime("%Y-%m-%d"), dtype=str)
                yrs = np.array([d[:4] for d in dts])
                tk = tick_all[idx]
                row.update({"base_mean": float(ret.mean()), "base_sharpe": sharpe(ret)})
                if not row["about_earnings"]:
                    sig = np.searchsorted(sessions, dts)
                    sig = np.where((sig < len(sessions)) & (sessions[np.minimum(sig, len(sessions) - 1)] == dts), sig, -1)
                    cv = np.array([(t, y) in cov for t, y in zip(tk, yrs)])
                    masks = {f"skip{k}": skip_mask(tk, sig, rep, k) for k in SKIP_N}
                    masks[f"pred{PRIMARY_N}"] = predicted_mask(tk, sig, rep, sessions, PRIMARY_N)
                    row["earn"] = earn_summary(ret, yrs, cv, masks)
                row["stops"] = {}
                for m in STOPS:
                    r = simulator.simulate(with_stop(g, m), panel, cm, size, max_entries=CAP)
                    if not np.array_equal(np.asarray(r["entry_rows"], dtype=int), idx):
                        log.warning(f"{name} stop {m}: entries differ from the baseline; cell skipped")
                        continue
                    row["stops"][str(m)] = stop_summary(ret, np.asarray(r["pnl_series"], float) / size, dts, yrs)
            with sink.open("a") as fh:
                fh.write(json.dumps(row, default=float) + "\n")
            wrote += 1
            log.info(f"{name}: {n:,} trades; base {row.get('base_mean', 0):+.3%}/trade")
        del panel, tick_all
        gc.collect()
    return wrote


def rows(sink: Path = SINK) -> list:
    return [json.loads(x) for x in sink.read_text().splitlines() if x.strip()] if sink.exists() else []


def render(rs: list, n_strategies: int) -> str:
    L = [f"# Earnings skip and stop widths — {date.today().isoformat()} (Stage AD3.5 / AD3.6)", "",
         f"{len(rs)} of {n_strategies} strategies computed. Backtest window, real plus synthetic dead companies (as_is), "
         "next-open fills, net of costs. Research only: nothing live changes from this.", ""]
    er_ = [r["earn"] for r in rs if r.get("earn")]
    v = earn_verdict(er_)
    L += [f"## {EXP_EARN}: skip entries within {PRIMARY_N} sessions of a report — **{v['call']}**", "",
          f"Strategies with >= {MIN_REMOVED} removed trades: {v['strategies']}. Conditions: "
          f"a {'yes' if v['a'] else 'no'} · b {'yes' if v['b'] else 'no'} · c {'yes' if v['c'] else 'no'} · "
          f"d {'yes' if v['d'] else 'no'}.", ""]
    if v["strategies"]:
        L += [f"Mean Sharpe change {v['mean_d_sharpe']:+.4f}; removed trades {v['removed_mean']:+.3%} vs kept "
              f"{v['kept_mean']:+.3%} per trade; by year: " + ", ".join(f"{y} {x:+.4f}" for y, x in v["year_d_sharpe"].items()), ""]
    L += ["| strategy | covered | " + " | ".join(f"{k} removed / dSharpe" for k in [f"skip{n}" for n in SKIP_N] + [f"pred{PRIMARY_N}"])
          + " |", "|---|---:|" + "---:|" * (len(SKIP_N) + 1)]
    for r in rs:
        e = r.get("earn")
        if not e:
            continue
        cells = [f"{e['rules'][k]['removed']} / {e['rules'][k]['d_sharpe']:+.4f}" for k in
                 [f"skip{n}" for n in SKIP_N] + [f"pred{PRIMARY_N}"]]
        L.append(f"| {r['strategy']} | {e['covered']} | " + " | ".join(cells) + " |")
    L += ["", f"## {EXP_STOP}: ATR stop multiple", "",
          f"Cell = change in net return per trade against the strategy as it is (paired, date-clustered t); adoptable "
          f"needs t >= {T_NEED} and a gain in most years.", "",
          "| strategy | own stop | base/trade | " + " | ".join(f"{m}x" for m in STOPS) + " | adoptable |",
          "|---|---:|---:|" + "---:|" * len(STOPS) + "---|"]
    adopt = []
    for r in rs:
        if not r.get("stops"):
            continue
        cells, ok = [], []
        for m in STOPS:
            s = r["stops"].get(str(m))
            cells.append(f"{s['d_mean']:+.3%} (t {s['t']:+.1f})" if s and s.get("t") == s.get("t") else "—")
            if s and stop_verdict(s):
                ok.append(f"{m}x")
        if ok:
            adopt.append(f"{r['strategy']}: {', '.join(ok)}")
        L.append(f"| {r['strategy']} | {r['stop']:g} | {r.get('base_mean', 0):+.3%} | " + " | ".join(cells)
                 + f" | {', '.join(ok) or 'none'} |")
    L += ["", "Adoptable: " + ("; ".join(adopt) if adopt else "none"), "",
          "Caveats: one window (2016-2019) with synthetic dead companies; report dates exist for a minority of tickers, so "
          "the earnings test covers those ticker-years only; a stop change is a different strategy and would need its own "
          "paper record before any live use."]
    return "\n".join(L) + "\n"


# --- slot_stops_v1: tighter stops for the real-money slot holders (owner 2026-12-11) -------------------------------
#
# The owner: "the best way to profit is to minimize losses" — "run it". Each profit-rotation slot holder's own stop
# against tighter rules that cut losses sooner, everything else (entry, take-profit, time limit, exit rule) unchanged:
#   atr2 / atr1.5   the ATR stop at 2x / 1.5x instead of the strategy's own multiple (all holders' own are 2.5x-5x)
#   cap8 / cap5     the own stop, but never more than 8% / 5% below the entry (the tighter of the two)
#   trail2          the own stop plus a trailing stop 2x ATR below the highest close since entry
# Three evidence sets, written before any result:
#   2016-2019  the factory backtest window (inside the Lab's search years: the holders were evolved there)
#   2020-2022  the Lab's validation window
#   forward    each holder's own closed paper trades since 2026-09-28, replayed on the adjusted daily series with the
#              tighter rule applied before the trade's real exit (next-open fills, the trade's own costs)
# The sealed window (2023-) is not read by the backtests. ADOPTABLE for a slot iff the change in net return per trade
# is > 0 in BOTH backtest windows, with a pooled date-clustered t >= T_NEED, AND not below zero on the forward trades.
# Research only: nothing live changes; a stop change is the owner's decision.
EXP_SLOT = "slot_stops_v1"
SLOT_SINK = ROOT / "data" / "slot_stops.jsonl"
SLOT_WINDOWS = {"2016-2019": ("2016-01-01", "2019-12-31"), "2020-2022": ("2020-01-01", "2022-12-31")}
SLOT_CELLS = {"atr2": {"stop_atr_multiple": 2.0}, "atr1.5": {"stop_atr_multiple": 1.5}, "cap8": {"cap": 0.08},
              "cap5": {"cap": 0.05}, "trail2": {"trailing_atr_multiple": 2.0}}
FORWARD_FROM = "2026-09-28"


def slot_holders(conn, cfg) -> dict:
    """{strategy_key: genome} for the profit-rotation slots' current holders."""
    import slots
    rot = set((cfg.get("profit_rotation") or {}).get("slots") or [])
    out = {}
    for sl, h in sorted(slots.current(conn, cfg).items()):
        if sl in rot and h and str(h["strategy_key"]).startswith("paper:"):
            g = slots.genome_for(conn, h["strategy_key"], int(h["version"]))
            if g and g.get("entry"):
                out[h["strategy_key"]] = {"slot": sl, "genome": g}
    return out


def with_cell(genome: dict, cell: str, cells: dict = SLOT_CELLS) -> dict:
    """The genome with one cell's rule applied. A cap becomes the simulator's per-trade stop column (`stop_pct_col`,
    tightest of it and the ATR stop wins), read from a constant column the panel carries (`cap_column`)."""
    g = json.loads(json.dumps(genome))
    rule, risk = cells[cell], g.setdefault("risk", {})
    if "cap" in rule:
        risk["stop_pct_col"] = cap_column(rule["cap"])
    else:
        risk.update(rule)
    return g


def cap_column(cap: float) -> str:
    return f"_cap_{int(round(cap * 100))}"


def loss_stats(ret, reasons=None) -> dict:
    """What a loss-minimiser looks at, beside the mean: how often a trade is stopped, the average losing trade, the 5th
    percentile trade."""
    r = np.asarray(ret, float)
    if not len(r):
        return {}
    out = {"mean": float(r.mean()), "win_rate": float((r > 0).mean()),
           "avg_loss": float(r[r < 0].mean()) if (r < 0).any() else 0.0, "p5": float(np.percentile(r, 5))}
    if reasons is not None:
        out["stopped"] = float(np.isin(np.asarray(reasons).astype(str), ["stop_loss", "trailing_stop"]).mean())
    return out


def replay(path: pd.DataFrame, entry_px: float, atr: float, cell: str):
    """A paper trade's exit under a tighter rule: `path` holds the sessions from the entry fill through the trade's real
    exit decision (date, open, close; the real exit fill is the open after the last row). The first close at or below
    the rule's level exits at the next session's open; otherwise the real exit stands. Returns the exit price, or None
    to keep the real exit."""
    rule = SLOT_CELLS[cell]
    closes, opens = path["close"].to_numpy(float), path["open"].to_numpy(float)
    if "cap" in rule:
        level = np.full(len(closes), entry_px * (1 - rule["cap"]))
    elif not (atr == atr and atr > 0):
        return None
    elif "stop_atr_multiple" in rule:
        level = np.full(len(closes), entry_px - rule["stop_atr_multiple"] * atr)
    else:
        level = np.fmax.accumulate(np.fmax(closes, entry_px)) - rule["trailing_atr_multiple"] * atr
    hit = np.flatnonzero(closes <= level)
    if not len(hit) or hit[0] + 1 >= len(closes):
        return None                                   # never breached, or breached on the real exit's own decision day
    return float(opens[hit[0] + 1])


def forward(conn, run_id: str, since: str = FORWARD_FROM) -> dict:
    """Each cell against the trades as they happened, paired by trade (see `replay`)."""
    import forward_stats as fs
    trades = conn.execute("SELECT ticker, entry_date, exit_date, entry_price, shares, costs_usd FROM paper_trades "
                          "WHERE run_id=? AND exit_date>=? AND exit_date IS NOT NULL AND entry_price>0 AND shares>0",
                          (run_id, since)).fetchall()
    base, cells, dates = [], {c: [] for c in SLOT_CELLS}, []
    for t in trades:
        tk, ed, xd = t[0], str(t[1])[:10], str(t[2])[:10]
        px = pd.read_sql_query('SELECT date, "open" AS open, close FROM prices WHERE ticker=? AND date>? ORDER BY date '
                               "LIMIT 400", conn, params=(tk, ed))
        px["date"] = px["date"].astype(str).str[:10]
        if px.empty or not (px["date"] > xd).any():
            continue                                  # the real exit has not filled in the stored series yet
        path = px[px["date"] <= xd]
        exit_fill = float(px.loc[px["date"] > xd, "open"].iloc[0])
        entry_px = float(path["open"].iloc[0]) if len(path) else float("nan")
        if not (entry_px > 0) or not (exit_fill > 0):
            continue
        a = conn.execute("SELECT atr_14 FROM features WHERE ticker=? AND date<=? ORDER BY date DESC LIMIT 1", (tk, ed)).fetchone()
        atr = float(a[0]) if a and a[0] is not None else float("nan")
        cost = float(t[5] or 0) / (float(t[3]) * float(t[4]))
        base.append(exit_fill / entry_px - 1 - cost)
        for c in SLOT_CELLS:
            x = replay(path, entry_px, atr, c)
            cells[c].append((x if x else exit_fill) / entry_px - 1 - cost)
        dates.append(ed)
    out = {"trades": len(base), "base": loss_stats(base)}
    for c, v in cells.items():
        d = np.asarray(v) - np.asarray(base)
        cs = fs.cluster_stats(d, np.asarray(dates)) if len(d) > 2 else {}
        out[c] = {**loss_stats(v), "d_mean": float(d.mean()) if len(d) else None, "t": cs.get("t"),
                  "changed": int((d != 0).sum())}
    return out


def slot_spec(holders: dict) -> dict:
    return {"universe": "config universe.tradeable_types with the risk floors, plus the synthetic dead companies (as_is)",
            "entry_rule": {k: v["genome"] for k, v in holders.items()},
            "exit_rule": {"cells": SLOT_CELLS, "fixed": "each strategy's own entry, take-profit, time limit and exit rule"},
            "holding_period": "each strategy's own max_hold_days",
            "cost_assumptions": "costs.CostModel(config); next-open fills; exits priced off unfiltered closes; forward "
                                "replay uses each paper trade's own recorded costs",
            "evaluation_period": {**SLOT_WINDOWS, "forward": f"closed paper trades with exit_date >= {FORWARD_FROM}"},
            "primary_metric": "change in net return per trade against the strategy's own stop, paired by trade",
            "data_version": "market_data.db at run time; current synthetic build",
            "stopping_rule": "one run; every cell reported",
            "sample_size": f"all signals, at most {CAP:,} entries per strategy per window (uniform sample)",
            "holdout_policy": "the sealed window (2023-) is not read by the backtests",
            "pass_rule": f"per slot and cell: d_mean > 0 in both backtest windows, pooled date-clustered t >= {T_NEED}, "
                         "and forward d_mean >= 0"}


def slot_register(conn, cfg) -> dict:
    import experiment_registry as er
    try:
        return json.loads(er.get(conn, EXP_SLOT)["spec"])["entry_rule"]
    except er.RegistryError:
        pass
    holders = slot_holders(conn, cfg)
    if not holders:
        raise SystemExit("no profit-rotation holder with an entry rule")
    er.create(conn, EXP_SLOT, "A tighter stop (2x or 1.5x ATR, an 8% or 5% loss cap, or a 2x ATR trailing stop) raises "
              "a real-money slot holder's net return per trade in 2016-2019 and 2020-2022 and does not lower it on the "
              "holder's own forward paper trades. Fails for a slot if no rule does.", "Claude (owner 2026-12-11: "
              "'minimize losses' / 'run it')", slot_spec(holders))
    er.register(conn, EXP_SLOT)
    return {k: v["genome"] for k, v in holders.items()}


def slot_run(conn, cfg, holders: dict, sink: Path = SLOT_SINK, cells: dict = SLOT_CELLS, exp: str = EXP_SLOT) -> int:
    """Both backtest windows (one panel at a time), then the forward replay. Resumable per (strategy, window)."""
    import costs as costs_mod
    import experiment_registry as er
    import simulator
    import storage
    import survivorship_backtest as sb
    if er.get(conn, exp)["status"] == er.REGISTERED:
        er.start(conn, exp)
    done = {(r["strategy"], r["window"]) for r in rows(sink)}
    size, cm, wrote = float(cfg["risk"]["position_size_usd"]), costs_mod.CostModel(cfg), 0
    for wname, window in SLOT_WINDOWS.items():
        todo = {k: g for k, g in holders.items() if (k, wname) not in done}
        if not todo:
            continue
        need = storage.columns_read(list(todo.values()))
        fund = any(storage.needs_panel(g) for g in todo.values())
        real, real_ex = sb._real(conn, cfg, window, fund, need if fund else None, sb.SIM_COLS | need)
        srows, sex = sb.synthetic_frames(conn, cfg, window, "as_is", fundamentals=fund, extras=need)
        df, ex = sb._combine(real, sb._trim(srows, sb.SIM_COLS | need)), sb._combine(real_ex, sex)
        del real, real_ex, srows, sex
        gc.collect()
        for c in cells.values():
            if "cap" in c:
                df[cap_column(c["cap"])] = -c["cap"]
        panel = simulator.Panel(df, exit_prices=ex)
        del df, ex
        gc.collect()
        for name, g in todo.items():
            base = simulator.simulate(g, panel, cm, size, max_entries=CAP)
            row = {"strategy": name, "window": wname, "trades": int(base["n_trades"]),
                   "own_stop": float(g["risk"].get("stop_atr_multiple", 2.0)), "cells": {}}
            if base["n_trades"]:
                idx = np.asarray(base["entry_rows"], dtype=int)
                ret = np.asarray(base["pnl_series"], float) / size
                dts = np.asarray(pd.to_datetime(panel.dates[idx]).strftime("%Y-%m-%d"), dtype=str)
                yrs = np.array([d[:4] for d in dts])
                row["base"] = loss_stats(ret, base["exit_reason"])
                for c in cells:
                    r = simulator.simulate(with_cell(g, c, cells), panel, cm, size, max_entries=CAP)
                    if not np.array_equal(np.asarray(r["entry_rows"], dtype=int), idx):
                        log.warning(f"{name} {wname} {c}: entries differ from the baseline; cell skipped")
                        continue
                    cr = np.asarray(r["pnl_series"], float) / size
                    row["cells"][c] = {**stop_summary(ret, cr, dts, yrs), **loss_stats(cr, r["exit_reason"]),
                                       "agg": date_sums(cr - ret, dts)}
            with sink.open("a") as fh:
                fh.write(json.dumps(row, default=float) + "\n")
            wrote += 1
            log.info(f"{name} {wname}: {row['trades']:,} trades")
        del panel
        gc.collect()
    for name, g in holders.items():
        if (name, "forward") not in done:
            fw = forward(conn, name.split(":", 1)[1]) if cells is SLOT_CELLS else forward_wide(conn, name.split(":", 1)[1], g, cells)
            row = {"strategy": name, "window": "forward", **fw}
            with sink.open("a") as fh:
                fh.write(json.dumps(row, default=float) + "\n")
            wrote += 1
    return wrote


def date_sums(d, dates) -> dict:
    """{entry date: [sum of d, trades]}: enough to pool a date-clustered t across windows without storing every trade."""
    g = pd.DataFrame({"d": np.asarray(d, float), "date": np.asarray(dates).astype(str)}).groupby("date")["d"]
    return {k: [float(a), int(b)] for k, a, b in zip(g.sum().index, g.sum().to_numpy(), g.size().to_numpy())}


def clustered_t(agg: dict):
    """forward_stats.cluster_stats' CR1 t from per-date sums and counts."""
    if len(agg) < 3:
        return None
    S = np.array([v[0] for v in agg.values()], float)
    N = np.array([v[1] for v in agg.values()], float)
    n, G = N.sum(), len(S)
    m = S.sum() / n
    var = (G / (G - 1)) * float(((S - N * m) ** 2).sum()) / n ** 2
    return float(m / np.sqrt(var)) if var > 0 else None


def slot_verdicts(rs: list, holders: dict, cells: dict = SLOT_CELLS) -> dict:
    """{strategy: {cell: {...per-window figures, pooled t and mean, adoptable}}} by the registered pass rule."""
    by = {(r["strategy"], r["window"]): r for r in rs}
    out = {}
    for name in holders:
        out[name] = {}
        for c in cells:
            w = {wn: (by.get((name, wn)) or {}).get("cells", {}).get(c) for wn in SLOT_WINDOWS}
            fw = (by.get((name, "forward")) or {}).get(c) or {}
            agg = {}
            for wn in SLOT_WINDOWS:
                agg.update((w[wn] or {}).get("agg") or {})
            t = clustered_t(agg)
            ok = (all(w[wn] and (w[wn].get("d_mean") or 0) > 0 for wn in SLOT_WINDOWS) and (t or 0) >= T_NEED
                  and fw.get("d_mean") is not None and fw["d_mean"] >= 0)
            n = sum(v[1] for v in agg.values())
            out[name][c] = {"windows": {wn: (w[wn] or {}).get("d_mean") for wn in SLOT_WINDOWS}, "t": t,
                            "pooled": sum(v[0] for v in agg.values()) / n if n else None,
                            "forward": fw.get("d_mean"), "adoptable": bool(ok)}
    return out


def slot_render(rs: list, holders: dict, cells: dict = SLOT_CELLS, exp: str = EXP_SLOT,
                title: str = "Tighter stops for the real-money slots", what: str = "tighter rules") -> str:
    by = {(r["strategy"], r["window"]): r for r in rs}
    v = slot_verdicts(rs, holders, cells)
    L = [f"# {title} — {date.today().isoformat()} (`{exp}`)", "",
         f"Each slot holder's own stop against {what}; everything else unchanged. Net return per trade after costs, "
         "next-open fills; backtests include the synthetic dead companies; forward = the holder's own paper trades since "
         f"{FORWARD_FROM}, replayed. Adoptable = better in both backtest windows (pooled t >= {T_NEED}) and not worse "
         "forward. Research only: nothing live changed.", ""]
    for name, h in holders.items():
        L += [f"## {name} (own stop {float(h['risk'].get('stop_atr_multiple', 2.0)):g}x ATR)", "",
              "| rule | 2016-2019 /trade | stopped | avg loss | 2020-2022 /trade | stopped | avg loss | forward /trade "
              "| avg loss | change vs own (16-19 / 20-22 / fwd) | adoptable |", "|---|" + "---:|" * 9 + "---|---|"]
        def cellrow(label, a, b, f, chg="", ok=""):
            fmt = lambda x, k, p=True: (f"{x[k]:+.2%}" if p else f"{x[k]:.0%}") if x and x.get(k) is not None else "—"
            return (f"| {label} | {fmt(a, 'mean')} | {fmt(a, 'stopped', False)} | {fmt(a, 'avg_loss')} | {fmt(b, 'mean')} | "
                    f"{fmt(b, 'stopped', False)} | {fmt(b, 'avg_loss')} | {fmt(f, 'mean')} | {fmt(f, 'avg_loss')} | {chg} | {ok} |")
        A, B, F = (by.get((name, wn)) or {} for wn in ("2016-2019", "2020-2022", "forward"))
        L.append(cellrow("own stop", A.get("base"), B.get("base"), F.get("base")))
        for c in cells:
            x = v[name][c]
            ch = " / ".join(f"{y:+.2%}" if y is not None else "—" for y in [*x["windows"].values(), x["forward"]])
            L.append(cellrow(c, (A.get("cells") or {}).get(c), (B.get("cells") or {}).get(c), F.get(c),
                             ch + (f" (t {x['t']:+.1f})" if x["t"] is not None else ""), "**yes**" if x["adoptable"] else "no"))
        L.append("")
    adopt = [f"{n}: {c}" for n, cs in v.items() for c, x in cs.items() if x["adoptable"]]
    L += ["Adoptable: " + ("; ".join(adopt) if adopt else "none"), ""]
    return "\n".join(L)


# --- slot_stops_wide_v1: wider stops for the same holders, and the Nasdaq slot's stop (owner 2026-12-12) --------------
#
# The owner: "our goal is to maximize profits. make a recommendation and implement it." slot_stops_v1 found every
# tighter stop worse; this tests the other direction with the same evidence and the same pass rule, written before any
# result. Holders: the five profit-rotation holders frozen in slot_stops_v1. Cells: the ATR stop at 6x / 8x / 10x
# (wider than every holder's own 2.5x-5x; live needs a price stop, so "no stop" is not a cell). Forward: a trade whose
# real exit was its own stop is followed on past it under the simulator's rules (the wider stop, the take-profit, the
# strategy's exit rule on that stock's own series, the time limit), next-open fills, its own costs; a trade not yet
# resolved is marked at the last close. Other trades cannot change. Pass rule as slot_stops_v1; the RECOMMENDED cell
# per slot is the adoptable one with the largest pooled gain per trade.
# The Nasdaq slot (pair:nasdaq_ghm): the slot's ATR stop (3x today) against 6x / 8x / 10x, with the slot's 5-session
# re-entry cooldown after a stop, on the same periods that chose the rule (nasdaq_turning_points_v1: 2007-07..2019 and
# 2020..latest); "none" (the fund's own record) is shown for reference only. A multiple is adoptable iff its CAGR beats
# 3x in both periods; RECOMMENDED = the adoptable one with the highest lower-of-the-two CAGR.
EXP_WIDE = "slot_stops_wide_v1"
WIDE_SINK = ROOT / "data" / "slot_stops_wide.jsonl"
WIDE_CELLS = {"atr6": {"stop_atr_multiple": 6.0}, "atr8": {"stop_atr_multiple": 8.0}, "atr10": {"stop_atr_multiple": 10.0}}
PAIR_STOPS = (None, 3.0, 6.0, 8.0, 10.0)
PAIR_PERIODS = {"2007-2019": ("2007-07-01", "2019-12-31"), "2020-latest": ("2020-01-01", None)}


def continue_trade(frame: pd.DataFrame, exit_sig: np.ndarray, fill: int, entry_px: float, stop_px: float,
                   tp_pct, max_hold: int) -> tuple:
    """The simulator's exit for a trade filled at row `fill` of a one-stock frame (date-sorted, `open`/`close`): the first
    of bars fill..fill+max_hold-1 whose close breaches the stop, reaches the take-profit or carries the exit signal, else
    the last of them; the exit fills at the next bar's open. (price, resolved): unresolved = the exit bar is not stored
    yet, marked at the last close."""
    closes, opens = frame["close"].to_numpy(float), frame["open"].to_numpy(float)
    last = min(fill + max_hold - 1, len(closes) - 1)
    for k in range(fill, last + 1):
        c = closes[k]
        if c <= stop_px or (tp_pct and c >= entry_px * (1 + float(tp_pct) / 100)) or bool(exit_sig[k]) \
                or k == fill + max_hold - 1:
            return (float(opens[k + 1]), True) if k + 1 < len(opens) else (float(c), False)
    return float(closes[last]), False


def forward_wide(conn, run_id: str, genome: dict, cells: dict, since: str = FORWARD_FROM) -> dict:
    """Each wider-stop cell against the holder's closed paper trades since `since`, paired by trade (see the section
    note): only trades whose real exit was their own stop can change."""
    import forward_stats as fs
    import genome as gn
    import storage
    risk = genome.get("risk") or {}
    hold, tp = int(risk.get("max_hold_days", 20)), risk.get("take_profit_pct")
    need = sorted(storage.columns_read([{"entry": genome["exit"], "exit": genome["exit"]}]) - {"close", "ticker", "date"})
    trades = conn.execute("SELECT ticker, entry_date, exit_date, entry_price, shares, costs_usd, exit_reason FROM "
                          "paper_trades WHERE run_id=? AND exit_date>=? AND exit_date IS NOT NULL AND entry_price>0 "
                          "AND shares>0", (run_id, since)).fetchall()
    base, cells_r, dates, unresolved, changed = [], {c: [] for c in cells}, [], {c: 0 for c in cells}, 0
    for t in trades:
        tk, ed, xd = t[0], str(t[1])[:10], str(t[2])[:10]
        cols = ", ".join(f"f.{c}" for c in dict.fromkeys(["atr_14"] + need))
        fr = pd.read_sql_query(f'SELECT p.date, p."open" AS open, p.close, {cols} FROM prices p LEFT JOIN features f '
                               "ON f.ticker=p.ticker AND f.date=p.date WHERE p.ticker=? AND p.date>=date(?, '-120 days') "
                               "ORDER BY p.date", conn, params=(tk, ed))
        fr["date"] = fr["date"].astype(str).str[:10]
        after = np.flatnonzero(fr["date"].to_numpy() > ed)
        xfill = np.flatnonzero(fr["date"].to_numpy() > xd)
        if not len(after) or not len(xfill):
            continue
        f0 = int(after[0])
        entry_px, exit_fill = float(fr["open"].iloc[f0]), float(fr["open"].iloc[xfill[0]])
        if not (entry_px > 0 and exit_fill > 0):
            continue
        cost = float(t[5] or 0) / (float(t[3]) * float(t[4]))
        b = exit_fill / entry_px - 1 - cost
        base.append(b)
        dates.append(ed)
        atr_row = fr.loc[fr["date"] <= ed, "atr_14"]
        atr = float(atr_row.iloc[-1]) if len(atr_row) and atr_row.iloc[-1] == atr_row.iloc[-1] else float("nan")
        if t[6] != "stop_loss" or not (atr > 0):
            for c in cells:
                cells_r[c].append(b)
            continue
        changed += 1
        sig = gn._as_bool(gn.evaluate(genome["exit"], fr.assign(ticker=tk))).to_numpy()
        for c, rule in cells.items():
            px, ok = continue_trade(fr, sig, f0, entry_px, entry_px - float(rule["stop_atr_multiple"]) * atr, tp, hold)
            unresolved[c] += 0 if ok else 1
            cells_r[c].append(px / entry_px - 1 - cost)
    out = {"trades": len(base), "stopped_trades": changed, "base": loss_stats(base)}
    for c, v in cells_r.items():
        d = np.asarray(v) - np.asarray(base)
        cs = fs.cluster_stats(d, np.asarray(dates)) if len(d) > 2 else {}
        out[c] = {**loss_stats(v), "d_mean": float(d.mean()) if len(d) else None, "t": cs.get("t"),
                  "changed": int((d != 0).sum()), "unresolved": unresolved[c]}
    return out


def pair_stop_run(conn, cfg, name: str = "nasdaq_ghm") -> list:
    """The pair slot with each ATR stop (None = the fund's own record): fills at the next open, the stop judged on the
    held leg's close against entry - k x ATR(entry day), a stopped leg not re-bought for the cooldown, costs as
    nasdaq_turning_points_v1 (a round trip per switch, half per move into or out of cash)."""
    import costs as costs_mod
    from erx_momentum import METHODS
    from pair_momentum import load_pair
    f = dict(zip(*[[d[0] for d in conn.execute("SELECT * FROM pair_funds LIMIT 0").description],
                   conn.execute("SELECT * FROM pair_funds WHERE name=?", (name,)).fetchone()]))
    cm = costs_mod.CostModel(cfg)
    cool = int((cfg.get("slots") or {}).get("reentry_cooldown_sessions") or 0)
    latest = conn.execute("SELECT MAX(date) FROM prices WHERE ticker=?", (f["signal"],)).fetchone()[0]
    w = load_pair(conn, f["bull"], f["bear"], f["signal"], "2005-01-01", latest)
    want = METHODS[f["method"]][0](w["close_XLE"], f["param"]).reindex(w.index)
    atr = {}
    for leg, t in (("ERX", f["bull"]), ("ERY", f["bear"])):
        a = pd.read_sql_query("SELECT date, atr_14 FROM features WHERE ticker=?", conn, params=(t,))
        atr[leg] = a.assign(date=a["date"].astype(str).str[:10]).set_index("date")["atr_14"].reindex(
            [str(d)[:10] for d in w.index]).to_numpy(float)
    o = {g: w[f"open_{g}"].to_numpy(float) for g in ("ERX", "ERY")}
    c = {g: w[f"close_{g}"].to_numpy(float) for g in ("ERX", "ERY")}
    wv = want.to_numpy()
    out = []
    for pname, (a, b) in PAIR_PERIODS.items():
        idx = [w.index.get_loc(d) for d in w.loc[a:(b or latest)].index]
        for km in PAIR_STOPS:
            out.append({"period": pname, "stop": km, **pair_with_stop(idx, wv, o, c, atr, cm, cool, km)})
    return out


def pair_with_stop(idx: list, want, o: dict, c: dict, atr: dict, cm, cool: int, km, bear: bool = True,
                   detail: bool = False) -> dict:
    """One period of the pair slot with an ATR stop of `km` x ATR (None: no stop). `want[k]` True = the bull leg ('ERX')
    from the open after bar k, else the bear leg ('ERY'), or cash when `bear` is False. A leg sold on a stop is not
    bought back for `cool` sessions; the slot waits in cash (cash earns nothing here). `detail` adds the
    equity curve and every holding: (leg, bar bought, bar sold or None if still held, gross return, cost per $ staked)."""
    spells, bought, paid = [], None, 0.0

    def sold(k):
        spells.append((held, bought, k, o[held][k] / o[held][bought] - 1, paid + half(eq, sh) / eq))

    eq, held, sh, stop_px, pending, blocked, stops, switches, curve = 100.0, None, 0.0, None, False, {}, 0, 0, []
    half = lambda e, n: cm.round_trip(e, dollar_volume=20_000_000, shares=n) / 2      # noqa: E731 — one leg's cost
    for k in idx[1:]:
        tgt = "ERX" if bool(want[k - 1]) else ("ERY" if bear else None)
        if held:
            eq = sh * o[held][k]                       # marked at this open
        if pending:                                    # the stop fired at the last close: sell at this open
            sold(k)
            eq -= half(eq, sh)
            blocked[held], held, pending = k + cool, None, False
            stops += 1
        if held and held != tgt:                       # the fund switches: sell this leg
            sold(k)
            eq -= half(eq, sh)
            held = None
            switches += 1
        if tgt and held is None and blocked.get(tgt, -1) <= k:  # buy the leg the rule wants, unless it is cooling off
            bought, paid = k, half(eq, 0) / eq
            eq -= half(eq, 0)
            held, sh = tgt, eq / o[tgt][k]
            a_ = atr[tgt][k - 1]
            stop_px = o[tgt][k] - km * a_ if km and a_ == a_ and a_ > 0 else None
        if held:
            eq = sh * c[held][k]
            pending = stop_px is not None and c[held][k] <= stop_px
        curve.append(eq)
    eqs = np.asarray(curve)
    years = max(len(idx) / 252, 1e-9)
    out = {"cagr": float((eq / 100) ** (1 / years) - 1) if eq > 0 else -1.0, "final": float(eq),
           "max_dd": float(np.max(1 - eqs / np.maximum.accumulate(eqs))) if len(eqs) else 0.0,
           "stops": stops, "switches": switches}
    if detail:
        if held:                                       # still held: marked at the last close, not sold
            spells.append((held, bought, None, c[held][idx[-1]] / o[held][bought] - 1, paid))
        out |= {"curve": eqs, "spells": spells}
    return out


def pair_verdict(prs: list) -> dict:
    """Adoptable = CAGR above the 3x stop's in both periods; recommended = the adoptable one with the best worse period."""
    by = {(r["period"], r["stop"]): r for r in prs}
    cur = {p: by[(p, 3.0)]["cagr"] for p in PAIR_PERIODS}
    ok = [k for k in PAIR_STOPS if k and k != 3.0 and all(by[(p, k)]["cagr"] > cur[p] for p in PAIR_PERIODS)]
    best = max(ok, key=lambda k: min(by[(p, k)]["cagr"] for p in PAIR_PERIODS)) if ok else None
    return {"adoptable": ok, "recommended": best}


def wide_recommend(v: dict) -> dict:
    """{strategy: cell}: per slot, the adoptable cell with the largest pooled gain per trade."""
    out = {}
    for name, cs in v.items():
        ok = {c: x for c, x in cs.items() if x["adoptable"]}
        if ok:
            out[name] = max(ok, key=lambda c: ok[c]["pooled"] or 0)
    return out


def wide_register(conn, cfg) -> dict:
    """slot_stops_v1's frozen holders, registered again under the wider cells."""
    import experiment_registry as er
    try:
        return json.loads(er.get(conn, EXP_WIDE)["spec"])["entry_rule"]
    except er.RegistryError:
        pass
    holders = json.loads(er.get(conn, EXP_SLOT)["spec"])["entry_rule"]
    spec = slot_spec({k: {"genome": g} for k, g in holders.items()})
    spec["exit_rule"] = {"cells": WIDE_CELLS, "fixed": "each strategy's own entry, take-profit, time limit and exit rule",
                         "pair": {"strategy": "pair:nasdaq_ghm", "stops": list(PAIR_STOPS), "periods": PAIR_PERIODS}}
    spec["pass_rule"] += ("; recommended = the adoptable cell with the largest pooled gain per trade. Nasdaq slot: CAGR "
                          "above the 3x stop's in both periods; recommended = the adoptable stop with the best worse period")
    er.create(conn, EXP_WIDE, "A wider ATR stop (6x, 8x or 10x) raises a real-money slot holder's net return per trade in "
              "2016-2019 and 2020-2022 without lowering it on its own paper trades, and a wider stop raises the Nasdaq "
              "slot's CAGR in both periods. Fails for a slot if no width does.", "Claude (owner 2026-12-12: 'maximize "
              "profits. make a recommendation and implement it')", spec)
    er.register(conn, EXP_WIDE)
    return holders


def pair_render(prs: list) -> str:
    v = pair_verdict(prs)
    L = ["## pair:nasdaq_ghm (the slot's ATR stop; 3x today)", "",
         "| stop | 2007-2019 CAGR | max DD | stops | 2020-latest CAGR | max DD | stops |", "|---|---:|---:|---:|---:|---:|---:|"]
    by = {(r["period"], r["stop"]): r for r in prs}
    for k in PAIR_STOPS:
        a, b = by[("2007-2019", k)], by[("2020-latest", k)]
        lab = "none (fund's own record, reference)" if k is None else f"{k:g}x" + (" (today)" if k == 3.0 else "")
        L.append(f"| {lab} | {a['cagr']:+.1%} | {a['max_dd']:.0%} | {a['stops']} | {b['cagr']:+.1%} | {b['max_dd']:.0%} | {b['stops']} |")
    L += ["", f"Adoptable: {', '.join(f'{k:g}x' for k in v['adoptable']) or 'none'}; recommended: "
              f"{(str(v['recommended']) + 'x') if v['recommended'] else 'keep 3x'}", ""]
    return "\n".join(L)


# --- ghm_cash_v1: the Nasdaq slot's down state in cash instead of PSQ (team review 2026-12-16, P3.1) -----------------
#
# The slot holds QQQ when the Goulding-Harvey-Mazzoleni state is up and PSQ (1x inverse) when it is down. Two reviewers
# found PSQ lost on average in the down-state months (-0.72% / -1.95% a month) and QQQ-or-cash compounding faster, on 17
# down months (thin). Registered before the run, on the periods that chose the rule (nasdaq_turning_points_v1) and with
# the slot as it trades (the live 10x ATR stop, the 5-session re-entry cooldown, costs as there). Cash earns nothing
# here (conservative: a T-bill yield would only help cash). Passes iff cash's CAGR beats PSQ's in BOTH periods AND its
# max drawdown is no worse in either. Buy-and-hold QQQ is shown for reference only.
EXP_GHMCASH = "ghm_cash_v1"
GHMCASH_STOP = 10.0


def ghm_cash_register(conn) -> None:
    import experiment_registry as er
    try:
        er.get(conn, EXP_GHMCASH)
        return
    except er.RegistryError:
        pass
    spec = {"primary_metric": "CAGR of the slot, and its max drawdown", "universe": "QQQ, PSQ (pair fund nasdaq_ghm)",
            "entry_rule": "erx_momentum.m_ghm_state(QQQ, 252): QQQ when up; down: PSQ (today) vs cash (the variant)",
            "exit_rule": f"the slot's {GHMCASH_STOP:g}x ATR stop with the re-entry cooldown",
            "holding_period": "until the state or the stop changes it", "cost_assumptions": "costs.CostModel, half a "
            "round trip per leg bought or sold", "evaluation_period": PAIR_PERIODS, "data_version": "prices 2026-12-17",
            "stopping_rule": "one run", "sample_size": "every session of both periods", "holdout_policy": "none sealed: "
            "the periods that chose the rule", "pass_rule": "cash CAGR > PSQ CAGR in both periods AND cash max drawdown "
            "<= PSQ max drawdown in both"}
    er.create(conn, EXP_GHMCASH, "In the Nasdaq slot's down state, holding cash instead of PSQ raises the slot's CAGR "
              "in both 2007-2019 and 2020-latest without a deeper drawdown.", "claude (team review 2026-12-16 P3.1)", spec)
    er.register(conn, EXP_GHMCASH)


def ghm_cash_run(conn, cfg, name: str = "nasdaq_ghm") -> list:
    import costs as costs_mod
    from erx_momentum import METHODS
    from pair_momentum import load_pair
    f = dict(zip(*[[d[0] for d in conn.execute("SELECT * FROM pair_funds LIMIT 0").description],
                   conn.execute("SELECT * FROM pair_funds WHERE name=?", (name,)).fetchone()]))
    cm = costs_mod.CostModel(cfg)
    cool = int((cfg.get("slots") or {}).get("reentry_cooldown_sessions") or 0)
    latest = conn.execute("SELECT MAX(date) FROM prices WHERE ticker=?", (f["signal"],)).fetchone()[0]
    w = load_pair(conn, f["bull"], f["bear"], f["signal"], "2005-01-01", latest)
    want = METHODS[f["method"]][0](w["close_XLE"], f["param"]).reindex(w.index).to_numpy()
    atr = {}
    for leg, t in (("ERX", f["bull"]), ("ERY", f["bear"])):
        a = pd.read_sql_query("SELECT date, atr_14 FROM features WHERE ticker=?", conn, params=(t,))
        atr[leg] = a.assign(date=a["date"].astype(str).str[:10]).set_index("date")["atr_14"].reindex(
            [str(d)[:10] for d in w.index]).to_numpy(float)
    o = {g: w[f"open_{g}"].to_numpy(float) for g in ("ERX", "ERY")}
    c = {g: w[f"close_{g}"].to_numpy(float) for g in ("ERX", "ERY")}
    out = []
    for pname, (a, b) in PAIR_PERIODS.items():
        idx = [w.index.get_loc(d) for d in w.loc[a:(b or latest)].index]
        down = int(sum(1 for k in idx if not bool(want[k])))
        for variant, bear in (("psq", True), ("cash", False)):
            out.append({"period": pname, "variant": variant, "down_sessions": down,
                        **pair_with_stop(idx, want, o, c, atr, cm, cool, GHMCASH_STOP, bear=bear)})
        hold = np.ones(len(want), dtype=bool)
        out.append({"period": pname, "variant": "qqq_hold", "down_sessions": 0,
                    **pair_with_stop(idx, hold, o, c, atr, cm, cool, None)})
    return out


def ghm_cash_verdict(rs: list) -> dict:
    by = {(r["period"], r["variant"]): r for r in rs}
    per = {p: {"cagr_gain": by[(p, "cash")]["cagr"] - by[(p, "psq")]["cagr"],
               "dd_change": by[(p, "cash")]["max_dd"] - by[(p, "psq")]["max_dd"]} for p in PAIR_PERIODS}
    ok = all(v["cagr_gain"] > 0 and v["dd_change"] <= 0 for v in per.values())
    return {"periods": per, "passes": ok}


def ghm_cash_render(rs: list) -> str:
    v = ghm_cash_verdict(rs)
    by = {(r["period"], r["variant"]): r for r in rs}
    L = [f"# {EXP_GHMCASH}: the Nasdaq slot's down state in cash instead of PSQ", "",
         f"The slot as it trades ({GHMCASH_STOP:g}x ATR stop, re-entry cooldown, costs); cash earns nothing here. "
         "Pass rule (registered before the run): cash's CAGR above PSQ's in both periods and its max drawdown no worse.", "",
         "| period | down-state sessions | QQQ-or-PSQ (today) CAGR / max DD | QQQ-or-cash CAGR / max DD | QQQ held (reference) |",
         "|---|---:|---:|---:|---:|"]
    for p in PAIR_PERIODS:
        a, b, h = by[(p, "psq")], by[(p, "cash")], by[(p, "qqq_hold")]
        L.append(f"| {p} | {a['down_sessions']} | {a['cagr']:+.1%} / {a['max_dd']:.0%} | {b['cagr']:+.1%} / "
                 f"{b['max_dd']:.0%} | {h['cagr']:+.1%} / {h['max_dd']:.0%} |")
    L += ["", f"**Verdict: {'PASS' if v['passes'] else 'FAIL'}** — " + "; ".join(
        f"{p}: CAGR {x['cagr_gain']:+.1%}, max DD {x['dd_change']:+.1%}" for p, x in v["periods"].items()), ""]
    return "\n".join(L)


# --- entry_time_v1: buy at 10:00 ET instead of the open? (market review 2026-12-23 #7) ----------------------------------
#
# Live orders go in at the first pass after the open (~09:35 ET), where fills measured ~0.4% worse than the open price
# (audit D2, inconclusive). Registered before the run: every filled LIVE order with stored minute bars that morning,
# its fill against the 10:00 ET price (the open of the 10:00 bar, else the nearest bar up to 10:05). Buys: saving =
# (fill - price at 10:00) / fill; sells: saving = (price at 10:00 - fill) / fill. Passes iff the mean buy saving is > 0
# with a date-clustered t >= 2 over >= 100 buys; sells reported beside it, deciding nothing.
EXP_ENTRY = "entry_time_v1"


def entry_time_register(conn) -> None:
    import experiment_registry as er
    try:
        er.get(conn, EXP_ENTRY)
        return
    except er.RegistryError:
        pass
    spec = {"primary_metric": "mean (fill - 10:00 ET price) / fill on LIVE buys", "universe": "every filled LIVE order "
            "with stored minute bars that day", "entry_rule": "the 10:00 ET minute bar's open (nearest bar to 10:05)",
            "exit_rule": "sells reported the same way, deciding nothing", "holding_period": "n/a",
            "cost_assumptions": "actual fills", "evaluation_period": "2026-09-24 to the newest minute bar",
            "data_version": "minute_bars 2026-12-23", "stopping_rule": "one run", "sample_size": ">= 100 buys",
            "holdout_policy": "none", "pass_rule": "mean buy saving > 0 AND date-clustered t >= 2 over >= 100 buys"}
    er.create(conn, EXP_ENTRY, "Buying at 10:00 ET instead of at the open gets cheaper fills on the live account's buys.",
              "claude (market review 2026-12-23 #7)", spec)
    er.register(conn, EXP_ENTRY)


def entry_time_run(conn) -> dict:
    import forward_stats as fs
    rows = conn.execute("SELECT symbol, side, created_at, avg_fill_price FROM orders WHERE mode='LIVE' AND "
                        "state='FILLED' AND avg_fill_price > 0").fetchall()
    out = {"BUY": ([], []), "SELL": ([], [])}
    from datetime import datetime as _dt
    from zoneinfo import ZoneInfo
    ny = ZoneInfo("America/New_York")
    for sym, side, at, px in rows:
        day = _dt.fromisoformat(str(at).replace("Z", "+00:00")).astimezone(ny).date().isoformat()
        r = conn.execute("SELECT open FROM minute_bars WHERE ticker=? AND ts >= ? AND ts <= ? ORDER BY ts LIMIT 1",
                         (sym, f"{day} 10:00", f"{day} 10:05")).fetchone()
        if not r or not r[0] or side not in out:
            continue
        p10, fill = float(r[0]), float(px)
        out[side][0].append((fill - p10) / fill if side == "BUY" else (p10 - fill) / fill)
        out[side][1].append(day)
    res = {}
    for side, (x, d) in out.items():
        if len(x) > 2:
            cs = fs.cluster_stats(np.asarray(x), np.asarray(d))
            res[side] = {"n": len(x), "dates": cs["clusters"], "mean": float(np.mean(x)), "t": cs["t"],
                         "share_cheaper": float(np.mean(np.asarray(x) > 0))}
        else:
            res[side] = {"n": len(x)}
    b = res.get("BUY") or {}
    res["passes"] = bool(b.get("n", 0) >= 100 and b.get("mean", 0) > 0 and (b.get("t") or 0) >= 2)
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for f in ("register", "run", "report", "write"):
        ap.add_argument(f"--{f}", action="store_true")
    ap.add_argument("--slots", action="store_true", help="slot_stops_v1 instead (with --register / --run / --report)")
    ap.add_argument("--wide", action="store_true", help="slot_stops_wide_v1 instead (with --run / --report / --write)")
    ap.add_argument("--ghm-cash", action="store_true", help=f"{EXP_GHMCASH} (with --register / --run / --write)")
    ap.add_argument("--entry-time", action="store_true", help=f"{EXP_ENTRY} (with --run)")
    a = ap.parse_args(argv)
    cfg = load_config()
    runtime.be_nice()
    import sqlite3
    conn = sqlite3.connect(cfg["database"]["market_data_path"], timeout=120)
    conn.row_factory = sqlite3.Row
    if a.entry_time:
        import experiment_registry as er
        entry_time_register(conn)
        if a.run and er.get(conn, EXP_ENTRY)["status"] == er.REGISTERED:
            er.start(conn, EXP_ENTRY)
            res = entry_time_run(conn)
            print(json.dumps(res, indent=2))
            er.complete(conn, EXP_ENTRY, res, "PASS" if res["passes"] else "FAIL")
        return 0
    if a.ghm_cash:
        import experiment_registry as er
        ghm_cash_register(conn)
        if a.run:
            rs = ghm_cash_run(conn, cfg)
            text = ghm_cash_render(rs)
            print(text)
            if a.write:
                (ROOT / "reports" / f"ghm_cash_{date.today().isoformat()}.md").write_text(text)
            if er.get(conn, EXP_GHMCASH)["status"] == er.REGISTERED:
                er.start(conn, EXP_GHMCASH)
                v = ghm_cash_verdict(rs)
                er.complete(conn, EXP_GHMCASH, {"rows": rs, "verdict": v}, "PASS" if v["passes"] else "FAIL")
        return 0
    if a.wide:
        holders = wide_register(conn, cfg)
        pair_sink = ROOT / "data" / "slot_stops_wide_pair.json"
        if a.run:
            print(f"computed {slot_run(conn, cfg, holders, WIDE_SINK, WIDE_CELLS, EXP_WIDE)} rows")
            pair_sink.write_text(json.dumps(pair_stop_run(conn, cfg), default=float))
        rs = [r for r in rows(WIDE_SINK) if r["strategy"] in holders]
        prs = json.loads(pair_sink.read_text()) if pair_sink.exists() else []
        if (a.report or a.write) and prs:
            v = slot_verdicts(rs, holders, WIDE_CELLS)
            rec, prec = wide_recommend(v), pair_verdict(prs)
            text = (slot_render(rs, holders, WIDE_CELLS, EXP_WIDE, "Wider stops for the real-money slots", "wider ATR stops")
                    + "\n" + pair_render(prs) + "\nRecommended: " + ("; ".join(f"{k}: {c}" for k, c in rec.items()) or
                    "no change for the Lab holders") + f"; pair:nasdaq_ghm: {prec['recommended'] or 'keep 3x'}\n")
            print(text)
            if a.write:
                (ROOT / "reports" / f"slot_stops_wide_{date.today().isoformat()}.md").write_text(text)
            import experiment_registry as er
            if len(rs) == len(holders) * (len(SLOT_WINDOWS) + 1) and er.get(conn, EXP_WIDE)["status"] == er.RUNNING:
                er.complete(conn, EXP_WIDE, {"verdicts": v, "recommended": rec, "pair": prec},
                            "recommended: " + (", ".join(f"{k} {c}" for k, c in rec.items()) or "none")
                            + f"; nasdaq_ghm: {prec['recommended'] or 'keep 3x'}")
        return 0
    if a.slots:
        holders = slot_register(conn, cfg)
        if a.run:
            print(f"computed {slot_run(conn, cfg, holders)} rows")
        rs = [r for r in rows(SLOT_SINK) if r["strategy"] in holders]
        if a.report or a.write:
            text = slot_render(rs, {k: g for k, g in holders.items()})
            print(text)
            if a.write:
                (ROOT / "reports" / f"slot_stops_{date.today().isoformat()}.md").write_text(text)
            import experiment_registry as er
            if len(rs) == len(holders) * (len(SLOT_WINDOWS) + 1) and er.get(conn, EXP_SLOT)["status"] == er.RUNNING:
                v = slot_verdicts(rs, holders)
                adopt = [f"{n}: {c}" for n, cs in v.items() for c, x in cs.items() if x["adoptable"]]
                er.complete(conn, EXP_SLOT, {"verdicts": v}, "adoptable: " + (", ".join(adopt) or "none"))
        return 0
    strategies = register(conn, cfg)
    if a.register:
        print(f"{len(strategies)} strategies frozen:")
        for k in strategies:
            print("  " + k)
    if a.run:
        print(f"computed {run(conn, cfg, strategies)} strategies")
    if a.report or a.write or not (a.register or a.run):
        rs = [r for r in rows() if r["strategy"] in strategies]
        text = render(rs, len(strategies))
        print(text)
        if a.write:
            (ROOT / "reports" / f"risk_sweep_{date.today().isoformat()}.md").write_text(text)
        if len(rs) == len(strategies):
            import experiment_registry as er
            v = earn_verdict([r["earn"] for r in rs if r.get("earn")])
            adopt = [f"{r['strategy']}: {m}x" for r in rs for m in STOPS
                     if (r.get("stops") or {}).get(str(m)) and stop_verdict(r["stops"][str(m)])]
            for e, res, concl in ((EXP_EARN, v, v["call"]),
                                  (EXP_STOP, {"adoptable": adopt}, "adoptable: " + (", ".join(adopt) or "none"))):
                if er.get(conn, e)["status"] == er.RUNNING:
                    er.complete(conn, e, res, concl)
    return 0


if __name__ == "__main__":
    sys.exit(main())
