"""
Does a strategy also work where it was not found? (Stage AL, docs/SECOND_MARKET_PLAN.md; the rules there were fixed before the
first run.) The stress battery asks whether a strategy beats random picks on the whole US list. This asks where:

    names      200 random halves of the company list: ahead of random names of the same half in at least 95% of them. An
               edge that lives in a few companies fails
    size       the heavily traded and the lightly traded half of each day's list (the basket: large and small companies)
    foreign    foreign companies listed here (ADRs), which no search has ever read        } rules on prices alone: there are
    etfs       stock ETFs, without leveraged, bond, option and commodity funds            } almost no statements for these
    indexes    the Nasdaq timing rule, unchanged, on six other index ETFs: ahead of the average shifted calendar on four

"Ahead" is per trade, after costs, against random names bought on the same dates under the same exits. A test with fewer than
`min_trades` trades is not measured and decides nothing. HOLDS = the first test that applies passed and none measured failed.
Shadow: it changes no slot. A genome that has not had its one look at 2023+ is measured to 2022-12-31, as in the battery.

    ./run_bounded.sh ./venv/bin/python second_market.py --register     # list the strategies and freeze them
    ./run_bounded.sh ./venv/bin/python second_market.py --run --write  # the registered run, once
    ./run_bounded.sh ./venv/bin/python second_market.py                # nightly: holders and battery passes not yet measured
    ./venv/bin/python second_market.py --report
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import gc
import hashlib
import json
import logging
import re
import sqlite3
import sys
import zlib
from datetime import date, datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

import stress_battery as sb

log = logging.getLogger("second_market")
ROOT = Path(__file__).resolve().parent
EXP, SEED, HALVES, MAX_NIGHT = "second_market_v1", 20261226, 200, 6
RULES = {"names_share": 0.95, "min_trades": 30, "indexes_ahead": 4}
MARKETS = {"foreign": "adr", "etfs": "etf"}
INDEXES = ("SPY", "DIA", "IWM", "MDY", "EFA", "EEM")
TESTS = ("names", "size", "foreign", "etfs", "indexes")
NOT_STOCKS = re.compile(
    r"\b\d(\.\d+)?x\b|leveraged|inverse|\bbear\b|microsectors|t-rex|tradr|direxion daily|ultra-?(pro|short)?\b|proshares short|"
    r"bond|treasur|\bt?-?bills?\b|muni|tax-free|tax-exempt|fixed income|duration|maturity|\bloans?\b|\bclo\b|credit|debt|aggregate|"
    r"money market|floating|corporate|mortgage|\bmbs\b|\btips\b|inflation|cash|sofr|preferred|high yield etf|"
    r"bitcoin|ether|crypto|solana|\bxrp\b|\bvix\b|volatility index|buffer|defined outcome|income|option|covered call|premium|"
    r"currency|dollar|\byen\b|franc\b|sterling|euro trust|\bgold\b|silver|\boil\b|\bgas\b|commodit|copper|platinum|palladium|"
    r"corn\b|wheat|soybean|sugar|carbon|managed futures|macro", re.I)


# --- the measurement: sums that add up over chunks of years -------------------------------------------------------------
def halves(names) -> np.ndarray:
    """names x HALVES: which random halves each name belongs to. Depends on the name alone, so every chunk agrees."""
    return np.array([np.random.default_rng([SEED, zlib.crc32(str(n).encode())]).random(HALVES) < 0.5 for n in names])


def ahead(day, ret, pday, pret, n_days: int) -> tuple:
    """(sum over picks of the return less the mean random return of its date, picks counted). No random name that date: left out."""
    n = np.bincount(pday, minlength=n_days)
    mean = np.divide(np.bincount(pday, weights=pret, minlength=n_days), n, out=np.zeros(n_days), where=n > 0)
    ok = n[day] > 0
    return float((ret[ok] - mean[day[ok]]).sum()), int(ok.sum())


def compare(day, name, big, ret, pday, pname, pbig, pret, names, split: bool = True) -> dict:
    """Picks against random names on the same dates: all together, by random halves of `names` and by size. `day`, `name`:
    numbers; `big`: True, False or, where the size is unknown, None."""
    D = int(max(day.max(), pday.max())) + 1
    s, n = ahead(day, ret, pday, pret, D)
    out = {"all": np.array([s, n, ret.sum()])}
    if split:
        H = halves(names)
        out["names"] = np.array([ahead(day[H[name, i]], ret[H[name, i]], pday[H[pname, i]], pret[H[pname, i]], D)
                                 for i in range(HALVES)])
        for k, v in (("large", True), ("small", False)):
            a, b = big == v, pbig == v
            s, n = ahead(day[a], ret[a], pday[b], pret[b], D)
            out[k] = np.array([s, n, ret[a].sum()])
    return out


def add(ms: list) -> dict | None:
    return {k: sum(m[k] for m in ms) for k in ms[0]} if ms else None


def measure_panel(g: dict, panel, cm, size: float, rng, split: bool = True) -> dict | None:
    """One genome on one panel. None: it never traded there."""
    import simulator
    r = simulator.simulate(g, panel, cm, size, max_entries=sb.MAX_TRADES)
    if not r["n_trades"]:
        return None
    day = pd.factorize(panel.dates, sort=True)[0]
    idx, ret = r["entry_rows"], r["exit_price"] / r["entry_price"] - 1 - r["costs_series"] / size
    prow, pret = sb.random_pool(g, panel, idx, day, cm, size, rng)
    dv = pd.Series(panel.df["dollar_volume_20"].to_numpy(float))
    big = (dv >= dv.groupby(day).transform("median")).to_numpy()
    codes, names = pd.factorize(panel.df["ticker"].astype(str))
    return compare(day[idx], codes[idx], big[idx], ret, day[prow], codes[prow], big[prow], pret, names, split)


def measure_pools(pools: list, cap: dict) -> dict:
    """The factor basket: one group per holding, against every name it could have bought at that review (measure_basket's
    `pools`). `cap[(ticker, date)]` is the market value; large = above the median of that review's list."""
    P = [(i, t, d, r, n, float(x)) for i, (t, d, r, names, pool) in enumerate(pools) for n, x in zip(names, pool) if np.isfinite(x)]
    mid = {i: np.nanmedian([cap.get((n, d), np.nan) for n in names]) for i, (_, d, _, names, _) in enumerate(pools)}

    def big(t, d, i):
        c = cap.get((t, d), np.nan)
        return None if c != c or mid[i] != mid[i] else bool(c >= mid[i])

    names = sorted({p[4] for p in P} | {p[0] for p in pools})
    at = {n: i for i, n in enumerate(names)}
    return compare(np.arange(len(pools)), np.array([at[p[0]] for p in pools]),
                   np.array([big(p[0], p[1], i) for i, p in enumerate(pools)], dtype=object), np.array([p[2] for p in pools], float),
                   np.array([p[0] for p in P]), np.array([at[p[4]] for p in P]),
                   np.array([big(p[4], p[2], p[0]) for p in P], dtype=object), np.array([p[5] for p in P]), names)


def judge(m: dict, rules: dict = RULES) -> dict:
    """`m`: {"us": compare(), "foreign": ..., "etfs": ..., "indexes": {etf: (rule, average shifted calendar)}}, any of them absent."""
    out, least = {}, rules["min_trades"]
    us = m.get("us")
    if us is not None and us["all"][1] >= least:
        s, n = us["names"].T
        share = float(np.mean(s[n > 0] > 0)) if (n > 0).any() else 0.0
        out["names"] = {"pass": share >= rules["names_share"], "value": share, "trades": int(us["all"][1]),
                        "ahead": float(us["all"][0] / us["all"][1])}
        sides = {k: us[k] for k in ("large", "small")}
        if all(v[1] >= least for v in sides.values()):
            x = {k: float(v[0] / v[1]) for k, v in sides.items()}
            out["size"] = {"pass": min(x.values()) > 0, "value": min(x.values()), **x, "trades": {k: int(v[1]) for k, v in sides.items()}}
    for k in MARKETS:
        if m.get(k) is not None and m[k]["all"][1] >= least:
            s, n, net = m[k]["all"]
            out[k] = {"pass": bool(s > 0 and net > 0), "value": float(s / n), "per_trade": float(net / n), "trades": int(n)}
    if m.get("indexes"):
        won = [k for k, (real, null) in m["indexes"].items() if real > null]
        out["indexes"] = {"pass": len(won) >= rules["indexes_ahead"], "value": len(won), "ahead_on": won,
                          "net": {k: [round(float(x), 4) for x in v] for k, v in m["indexes"].items()}}
    fails = [k for k in TESTS if k in out and not out[k]["pass"]]
    measured = "names" in out or "indexes" in out
    return {"tests": out, "failures": fails, "verdict": "NOT MEASURED" if not measured else "FAILS" if fails else "HOLDS"}


# --- the data ---------------------------------------------------------------------------------------------------------
def price_only(g: dict) -> bool:
    """True when the rules read prices and nothing about the company, so they work on a foreign share or a fund too."""
    import storage
    return not any(c in storage.PANEL_COLS or (c.startswith(tuple(storage.OWN)) and not c.startswith("pat_")) for c in storage.columns_read([g]))


def other_panel(conn, cfg, kind: str, a: str, b: str, cols: set):
    """The simulation panel of one of MARKETS above the same floors, or None."""
    import factory_pipeline as fp
    import simulator
    import storage
    df = storage.load_training_frame(conn, fp.FEATURE_COLS, types=[kind], start_date=a, end_date=b,
                                     min_price=cfg["risk"].get("min_price"), min_dollar_volume=cfg["risk"].get("min_dollar_volume"),
                                     include_liquidity=True, include_open=True)
    if kind == "etf":
        bad = {t for t, n in conn.execute("SELECT ticker, name FROM symbols WHERE security_type='etf'") if not n or NOT_STOCKS.search(n)}
        df = df[~df["ticker"].astype(str).isin(bad)]
        df["ticker"] = df["ticker"].cat.remove_unused_categories()
    if df.empty:
        return None
    df = storage.attach_own(conn, df[[c for c in df.columns if c in fp.SIM_COLS | set(cols)]], cols)
    end = (date.fromisoformat(b) + pd.Timedelta(days=fp.EXIT_MARGIN_DAYS)).isoformat()[:10]
    return simulator.Panel(df, exit_prices=storage.load_exit_prices(conn, df["ticker"].astype(str).unique(), a, end))


def measure(conn, cfg, items: list) -> dict:
    """{key: what judge() reads}."""
    import conviction as cv
    import costs
    import factory_pipeline as fp
    import storage
    cm, size = costs.CostModel(cfg), float(cfg["risk"]["position_size_usd"])
    gs = [s for s in items if s["kind"] == "genome"]
    got = {(s["key"], k): [] for s in gs for k in ("us", *MARKETS)}
    rng = {s["key"]: np.random.default_rng(SEED) for s in gs}

    def each(p, k, todo):
        for s in todo if p is not None else ():
            x = measure_panel(s["genome"], p, cm, size, rng[s["key"]], split=k == "us")
            got[(s["key"], k)] += [x] if x else []
            log.info(f"{k} {s['key']}: {int(x['all'][1]) if x else 0:,} trades")

    for a, b in sb.CHUNKS:
        todo = [s for s in gs if s["end"] >= a]
        if not todo:
            continue
        g = [s["genome"] for s in todo]
        b = b or todo[0]["end"]
        each(fp.panel(conn, cfg, (a, b), any(fp._needs_fund({}, x) for x in g), cols=storage.columns_read(g)), "us", todo)
        fp._PANELS.clear()
        gc.collect()
        todo = [s for s in todo if price_only(s["genome"])]
        for k, kind in MARKETS.items() if todo else ():
            each(other_panel(conn, cfg, kind, a, b, storage.columns_read([s["genome"] for s in todo])), k, todo)
            gc.collect()
        log.info(f"{a[:4]} done")
    out = {s["key"]: {k: add(got[(s["key"], k)]) for k in ("us", *MARKETS)} for s in gs}
    for s in items:
        r = np.random.default_rng(SEED)
        if s["kind"] == "timing":
            name = s["key"].split(":", 1)[1]
            res = {t: sb.measure_timing(sb.pair_data(conn, cfg, name, s["start"], etf=t), cm, r, runs=HALVES) for t in INDEXES}
            out[s["key"]] = {"indexes": {t: (m["real"], float(m["null"].mean())) for t, m in res.items()}}
        elif s["kind"] == "basket":
            df = cv._load_panel(conn, cfg, "2005-12-01", s["end"])
            m = sb.measure_basket(conn, cfg, df, cv.RESEARCH_SCREENS["published_four"], cv.PUB_ARGS, s["start"], s["end"], r, runs=1)
            cap = dict(zip(zip(df["ticker"].astype(str), df["date"]), df["market_cap"].astype(float)))
            out[s["key"]] = {"us": measure_pools(m["pools"], cap)}
    return out


# --- who, the record, the registered run ------------------------------------------------------------------------------
def init(conn) -> None:
    conn.execute("""CREATE TABLE IF NOT EXISTS second_market (
        run_at TEXT NOT NULL, experiment TEXT, strategy_key TEXT NOT NULL, version INTEGER, slot TEXT,
        window_start TEXT, window_end TEXT, test TEXT NOT NULL, passes INTEGER, value REAL, detail TEXT,
        PRIMARY KEY (run_at, strategy_key, test))""")
    conn.commit()


def candidates(conn, cfg) -> list:
    """Every strategy holding a slot, then every one whose newest battery is a PASS."""
    import profit_rotation as pr
    import slots
    sb.init(conn)
    todo = [(str(sl), h["strategy_key"], h["version"]) for sl, h in sorted(slots.current(conn, cfg).items()) if h]
    todo += [("passed", r["strategy_key"], r["version"]) for r in conn.execute(
        "SELECT strategy_key, version, passes FROM stress_battery b WHERE test='verdict' AND run_at=(SELECT MAX(run_at) FROM "
        "stress_battery WHERE strategy_key=b.strategy_key AND test='verdict') ORDER BY strategy_key") if r["passes"]
             and r["version"] == pr._version(conn, r["strategy_key"])]
    out = []
    for slot, key, ver in todo:
        if key not in {s["key"] for s in out} and not key.startswith("intraday:"):
            out.append(sb.sleeve(conn, slot, key, ver))
    return [s for s in out if s["kind"] != "unsupported" and not s.get("metal")]          # stock indexes are no second market for gold


def run(conn, cfg, items: list, experiment: str | None = None) -> list:
    """Measure, judge and store; [(sleeve, result)]."""
    init(conn)
    run_at, ms, out = datetime.now(timezone.utc).isoformat(timespec="seconds"), measure(conn, cfg, items), []
    for s in items:
        r = judge(ms[s["key"]])
        rows = [(k, int(x["pass"]), x["value"], x) for k, x in r["tests"].items()]
        rows.append(("verdict", None if r["verdict"] == "NOT MEASURED" else int(r["verdict"] == "HOLDS"), len(r["failures"]),
                     {k: r[k] for k in ("verdict", "failures")}))
        conn.executemany("INSERT INTO second_market VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                         [(run_at, experiment, s["key"], s["version"], s["slot"], s["start"], s["end"], k, p, v,
                           json.dumps(x, default=float)) for k, p, v, x in rows])
        conn.commit()
        out.append((s, r))
    return out


def untested(conn, cfg, n: int = MAX_NIGHT) -> list:
    init(conn)
    done = {tuple(r) for r in conn.execute("SELECT strategy_key, version FROM second_market WHERE test='verdict'")}
    todo = [s for s in candidates(conn, cfg) if (s["key"], s["version"]) not in done]
    import contenders
    place = {k: i for i, (k, _) in enumerate(contenders.stored(conn, 100000))}         # the best-placed contenders first
    return sorted(todo, key=lambda s: (s["slot"] == "passed", place.get(s["key"], len(place))))[:n]


def register(conn, cfg) -> dict:
    import experiment_registry as er
    try:
        return er.get(conn, EXP)
    except er.RegistryError:
        pass
    items = candidates(conn, cfg)
    latest = conn.execute("SELECT MAX(date) FROM prices WHERE ticker='SPY'").fetchone()[0]
    er.create(conn, EXP, "Strategies that hold real money or passed the stress battery also work in random halves of the company "
              "list, in both size halves, on foreign companies, on stock ETFs and (the timing rule) on other indexes.",
              "claude (owner 2026-12-25: second-market check)",
              {"primary_metric": "return per trade ahead of random names on the same dates", "universe": "US common stocks; ADRs; stock "
               "ETFs; " + ", ".join(INDEXES), "entry_rule": {s["key"]: s for s in items}, "exit_rule": "each strategy's own",
               "holding_period": "each strategy's own", "cost_assumptions": "costs.CostModel",
               "evaluation_period": f"{sb.START} to {latest}; to 2022-12-31 for a genome without its sealed look",
               "data_version": f"prices to {latest}", "sample_size": f"{len(items)} strategies, {HALVES} halves, seed {SEED}",
               "stopping_rule": "one run", "holdout_policy": "2023+ only where the one look was already spent", "pass_rule": RULES,
               "code": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:16]})
    er.register(conn, EXP)
    return er.get(conn, EXP)


def render(rows: list) -> str:
    pct = lambda x: f"{x:+.2%}"                                                                                  # noqa: E731
    say = {"names": lambda x: f"{x['value']:.0%} of halves, {pct(x['ahead'])}",
           "size": lambda x: f"large {pct(x['large'])}, small {pct(x['small'])}",
           "foreign": lambda x: f"{pct(x['value'])}, net {pct(x['per_trade'])} ({x['trades']:,})",
           "etfs": lambda x: f"{pct(x['value'])}, net {pct(x['per_trade'])} ({x['trades']:,})",
           "indexes": lambda x: f"ahead on {x['value']} of {len(x['net'])}"}
    L = [f"# Second-market check, {date.today().isoformat()}", "", "Return per trade ahead of random names bought on the same dates, "
         "after costs. **Bold** fails its rule; — was not measured. Rules: `docs/SECOND_MARKET_PLAN.md`.", "",
         "| slot | strategy | to | " + " | ".join(TESTS) + " | verdict |", "|---|---|---|" + "---|" * (len(TESTS) + 1)]
    for s, r in rows:
        cell = lambda k: "—" if k not in r["tests"] else say[k](r["tests"][k]) if r["tests"][k]["pass"] else \
            f"**{say[k](r['tests'][k])}**"                                                                     # noqa: E731, B023
        L.append(f"| {s['slot']} | {s['key']} | {s['end'][:7]} | " + " | ".join(cell(k) for k in TESTS) + f" | {r['verdict']} |")
    L += ["", "`net` is the return per trade after costs, with the number of trades. The factor basket (slot 3) is counted per "
          "company held, months at a time, so its figure is not comparable with the others."]
    return "\n".join(L) + "\n"


def stored(conn) -> list:
    init(conn)
    by = {}
    for r in conn.execute("SELECT * FROM second_market b WHERE run_at=(SELECT MAX(run_at) FROM second_market WHERE "
                          "strategy_key=b.strategy_key) ORDER BY rowid"):
        s, res = by.setdefault(r["strategy_key"], ({"key": r["strategy_key"], "slot": r["slot"], "end": r["window_end"]}, {"tests": {}}))
        x = json.loads(r["detail"])
        (res if r["test"] == "verdict" else res["tests"].setdefault(r["test"], {})).update(x)
    return list(by.values())


def main(argv=None) -> int:
    import experiment_registry as er
    from universe import load_config
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for f in ("register", "run", "report", "write"):
        ap.add_argument(f"--{f}", action="store_true")
    ap.add_argument("--limit", type=int, default=MAX_NIGHT, help="without another option: measure this many that have no verdict")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    runtime.be_nice()
    cfg = load_config()
    conn = sqlite3.connect(cfg["database"]["market_data_path"], timeout=120)
    conn.row_factory = sqlite3.Row
    if a.register or a.run:
        e = register(conn, cfg)
        items = list(json.loads(e["spec"])["entry_rule"].values())           # exactly the registered strategies
        print(f"{EXP}: {e['status']}, {len(items)} strategies: " + ", ".join(f"{s['slot']} {s['key']}" for s in items))
        if a.run:
            if e["status"] == er.COMPLETE:
                raise SystemExit(f"{EXP} is {e['status']}: it runs once")
            if e["status"] == er.REGISTERED:
                er.start(conn, EXP)
            rows = run(conn, cfg, items, EXP)
            er.complete(conn, EXP, {s["key"]: {"verdict": r["verdict"], "failures": r["failures"]} for s, r in rows},
                        f"{sum(r['verdict'] == 'HOLDS' for _, r in rows)} of {len(rows)} strategies hold up")
    elif not a.report:
        todo = untested(conn, cfg, a.limit)
        print(f"SECOND MARKET (shadow; changes nothing) — {len(todo)} to measure now")
        if todo:
            print(render(run(conn, cfg, todo)))
    if a.run or a.report:
        text = render(stored(conn))
        print(text)
        if a.write:
            p = ROOT / "reports" / f"second_market_{date.today().isoformat()}.md"
            p.write_text(text)
            print(p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
