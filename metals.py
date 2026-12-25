"""
The precious metals slot (Stage AP, docs/METALS_PLAN.md; every rule, the test and the way into the slot were fixed there before
any run). Seven rules, each holding one metal fund or cash, decided at the last close of a month and filled at the next open:

    gold_mom24      GLD    above its price 504 sessions ago
    gold_ma36       GLD    above its 756-session average
    gold_mom12      GLD    above its price 252 sessions ago
    silver_mom12    SLV    the same
    platinum_mom12  PPLT   the same
    gold_ief12      GLD    GLD and IEF (Treasuries) both above their price 252 sessions ago
    gold_ghm        GLD    not down over both 252 and 21 sessions (slot 1's rule)

Each is a $100 paper fund in `pair_funds` (its second leg is cash), so the nightly marks, the league and the accounting treat it
like the switching funds.

    TEST       book151.score and its bar: net above zero and ahead of the same fund held as many days at random dates in both
               windows, and p <= 0.05 in 2018-2022 after Holm over the seven, one observation a day. 2023+ is not read.
    SLOT       the first rule, in the order above, that made money in both windows and passes the stress battery on data to 2022
               gets one look at 2023 to today (the battery on all of it). A pass may hold the slot (config.yaml slots.metals). No
               second rule gets a look.

    ./venv/bin/python metals.py --open               # the seven paper funds
    ./venv/bin/python metals.py --register
    ./run_bounded.sh ./venv/bin/python metals.py --run --write      # the test and the battery to 2022, once
    ./run_bounded.sh ./venv/bin/python metals.py --look --write     # the one look, once
    ./venv/bin/python metals.py --report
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

import book151 as bk
import pair_funds as pf
import stress_battery as sb

log = logging.getLogger("metals")
ROOT = Path(__file__).resolve().parent
EXP, KIND = "metals_rules_v1", "etf_rule"
WINDOWS = {"2008-2017": ("2008-01-01", "2017-12-31"), "2018-2022": ("2018-01-01", "2022-12-31")}
DECIDES, LAST, SEALED = bk.DECIDES, "2022-12-31", bk.SEALED
RULES = {                                                     # in order of published support: the order the slot is offered in
    "gold_mom24": ("Gold 24-month trend", "GLD", "mom_month", 504, None),
    "gold_ma36": ("Gold 36-month average", "GLD", "sma_month", 756, None),
    "gold_mom12": ("Gold 12-month trend", "GLD", "mom_month", 252, None),
    "silver_mom12": ("Silver 12-month trend", "SLV", "mom_month", 252, None),
    "platinum_mom12": ("Platinum 12-month trend", "PPLT", "mom_month", 252, None),
    "gold_ief12": ("Gold with Treasuries", "GLD", "mom_month", 252, "IEF"),
    "gold_ghm": ("Gold, slot 1's rule", "GLD", "ghm_state", 252, None),
}


def fund(name: str) -> dict:
    label, etf, method, param, also = RULES[name]
    return {"name": name, "label": label, "bull": etf, "bear": pf.CASH, "signal": etf, "method": method, "param": param, "min_hold": 1,
            "also": also}


def key(name: str) -> str:
    return f"pair:{name}"


def open_funds(conn) -> list:
    """The paper funds that do not exist yet, opened at the newest bar. Returns their names."""
    pf.init(conn)
    new = []
    for n in RULES:
        f = fund(n)
        day = conn.execute("SELECT MAX(date) FROM prices WHERE ticker=?", (f["bull"],)).fetchone()[0]
        cur = conn.execute("INSERT INTO pair_funds (name,label,bull,bear,signal,method,param,min_hold,capital_usd,started_on,status,"
                           "search_note,also) VALUES (?,?,?,?,?,?,?,?,100.0,?,'open',?,?) ON CONFLICT(name) DO NOTHING",
                           (n, f["label"], f["bull"], f["bear"], f["signal"], f["method"], f["param"], f["min_hold"], day,
                            "Stage AP: published settings, not searched (docs/METALS_PLAN.md)", f["also"]))
        new += [n] * cur.rowcount
    conn.commit()
    return new


# --- the test -------------------------------------------------------------------------------------------------------------
def score(conn, cm, name: str) -> dict:
    """{window: book151.score} of one rule, from the first session its lookback is full."""
    f = fund(name)
    w = pf.frame(conn, f, pf.WARM, LAST)
    days = [str(d)[:10] for d in w.index]
    assert days[-1] < SEALED
    vol = dict(conn.execute("SELECT date, dollar_volume_20 FROM features WHERE ticker=? AND date<=?", (f["bull"], LAST)))
    dv = np.array([vol.get(d) for d in days], dtype=float)
    side = np.where(np.isfinite(dv), cm.round_trip(1.0, dv), np.nan) / 2
    o, r = w["open_ERX"].to_numpy(float), np.full(len(w), np.nan)
    r[:-2] = o[2:] / o[1:-1] - 1                              # decided at close i, bought at open i+1, held to open i+2
    want = pf.bullish(f, w).to_numpy(float)
    out = {}
    for win, (lo, hi) in WINDOWS.items():
        i = [k for k in range(f["param"], len(days) - 1) if lo <= days[k + 1] <= hi]
        out[win] = bk.score(want[i, None], r[i, None], side[i, None]) | {"from": days[i[0] + 1]}
        log.info(f"{name} {win}: " + ", ".join(f"{k} {v:.4g}" for k, v in out[win].items() if k != "from"))
    return out


def hashes() -> dict:
    return {f: hashlib.sha256((ROOT / f).read_bytes()).hexdigest()[:16]
            for f in ("metals.py", "erx_momentum.py", "pair_funds.py", "book151.py", "stress_battery.py")}


def register(conn) -> dict:
    import experiment_registry as er
    try:
        return er.get(conn, EXP)
    except er.RegistryError:
        pass
    er.create(conn, EXP, "At least one of seven published or borrowed trend rules on gold, silver or platinum funds makes money and beats "
              "holding the same fund at random dates.", "claude (owner 2026-12-25: a slot for precious metals)",
              {"primary_metric": "daily value of the rule less its average holding, one observation a day",
               "universe": "GLD SLV PPLT; IEF as a signal", "entry_rule": {n: fund(n) for n in RULES},
               "exit_rule": "the state turns at a month-end; the slot adds a 10x ATR stop (in the battery, not in the test)",
               "holding_period": "a month or more", "cost_assumptions": "costs.CostModel; the 0.4% live gap is in the stress battery",
               "evaluation_period": WINDOWS, "data_version": "prices as of 2026-12-24", "sample_size": f"{len(RULES)} rules",
               "stopping_rule": "one run", "holdout_policy": "2023+ is not read; one rule gets one look (docs/METALS_PLAN.md)",
               "pass_rule": f"net > 0 and ahead of random in both windows; Holm p <= {bk.P_MAX} in {DECIDES}", "code": hashes()})
    er.register(conn, EXP)
    return er.get(conn, EXP)


def store(conn, res: dict, verdict: dict) -> None:
    import alpha_bench as ab
    ab.init(conn)
    for n, r in res.items():
        for w, m in r.items():
            ab.trial(conn, EXP, f"metals:{n}", KIND, None, w, "published settings", {**m, **(verdict[n] if w == DECIDES else {})})
    conn.commit()


def stored(conn) -> tuple:
    res, verdict = {}, {}
    for sid, w, m in conn.execute("SELECT signal_id, window, metrics FROM alpha_trials WHERE experiment=? ORDER BY id", (EXP,)):
        n, m = sid.split(":")[1], json.loads(m)
        res.setdefault(n, {})[w] = m
        if w == DECIDES:
            verdict[n] = {k: m[k] for k in ("p_holm", "pass")}
    return res, verdict


# --- the way into the slot ------------------------------------------------------------------------------------------------
def battery(conn, name: str, looked: bool) -> dict | None:
    """The newest stored battery on data to 2022, or (`looked`) on all of it: {"verdict", "failures", "net", ..., "end"}."""
    sb.init(conn)
    r = conn.execute(f"SELECT detail, window_end FROM stress_battery WHERE strategy_key=? AND test='verdict' AND window_end"
                     f"{'>=' if looked else '<'}? ORDER BY run_at DESC LIMIT 1", (key(name), SEALED)).fetchone()
    return {**json.loads(r[0]), "end": r[1]} if r else None


def candidate(conn) -> str | None:
    """The first rule, in published order, with money made in both windows and a battery pass to 2022."""
    res, _ = stored(conn)
    for n in RULES:
        if n in res and all(w["net"] > 0 for w in res[n].values()) and (battery(conn, n, False) or {}).get("verdict") == "PASS":
            return n
    return None


def look(conn, cfg) -> str:
    """The one look at 2023 to today. Returns the rule looked at."""
    done = [n for n in RULES if battery(conn, n, True)]
    if done:
        raise SystemExit(f"the look is spent: {done[0]}")
    n = candidate(conn)
    if not n:
        raise SystemExit("no rule may look: none made money in both windows and passed the battery")
    latest = conn.execute("SELECT MAX(date) FROM prices WHERE ticker='SPY'").fetchone()[0]
    sb.run(conn, cfg, [sb.sleeve(conn, "metals", key(n), 1) | {"end": latest}], EXP)
    return n


# --- the report -----------------------------------------------------------------------------------------------------------
def render(conn, cfg) -> str:
    pct = lambda x: "—" if x is None or x != x else f"{x:+.1%}"                                                       # noqa: E731
    res, verdict = stored(conn)
    if not res:
        return f"{EXP}: not run"
    won, held = [n for n in res if verdict[n]["pass"]], (((cfg.get("slots") or {}).get("metals") or {}).get("holder") or "")
    L = [f"# Precious metals: seven rules, {date.today().isoformat()}", "",
         f"**{len(won)} of {len(res)} pass the registered test** ({', '.join(won) or 'none'}). Rules, bar and the way into the slot: "
         "`docs/METALS_PLAN.md`.", "",
         "A year, after costs. *Random* = the same fund held as many days, random dates. *Ahead* = the average gain over it.", ""]
    for w in WINDOWS:
        L += [f"## {w}" + (" (decides)" if w == DECIDES else ""), "",
              "| rule | from | net | random | ahead | t | invested | buys and sells a year |" + (" p, corrected | |" if w == DECIDES else ""),
              "|---|---|" + "---:|" * 6 + ("---:|---|" if w == DECIDES else "")]
        for n, r in res.items():
            m = r[w]
            L.append(f"| {n} | {m['from'][:7]} | {pct(m['net'])} | {pct(m['random'])} | {pct(m['ahead'])} | {m['t']:.1f} | {m['invested']:.0%} | "
                     f"{m['trades']:.1f} |" + (f" {verdict[n]['p_holm']:.2f} | {'PASS' if verdict[n]['pass'] else ''} |" if w == DECIDES else ""))
        L.append("")
    L += ["## Stress battery (with the slot's 10x ATR stop)", "", "| rule | to 2022 | failed | 2023 to today | failed |", "|---|---|---|---|---|"]
    for n in res:
        a, b = battery(conn, n, False), battery(conn, n, True)
        L.append(f"| {n} | " + " | ".join(f"{x['verdict']} | {', '.join(x['failures'])}" if x else "not looked |" if i else "not run |"
                                          for i, x in enumerate((a, b))) + " |")
    looked = next((n for n in RULES if battery(conn, n, True)), None)
    L += ["", f"Candidate for the slot: **{candidate(conn) or 'none'}**. The one look: "
          + (f"{looked}, {battery(conn, looked, True)['verdict']}" if looked else "not used") + f". The slot holds: **{held or 'nothing'}**.", ""]
    return "\n".join(L)


def main(argv=None) -> int:
    import costs
    import experiment_registry as er
    from universe import load_config
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for f in ("open", "register", "run", "look", "report", "write"):
        ap.add_argument(f"--{f}", action="store_true")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    cfg = load_config()
    conn = sqlite3.connect(cfg["database"]["market_data_path"], timeout=120)
    conn.row_factory = sqlite3.Row
    if a.open:
        print("opened: " + (", ".join(open_funds(conn)) or "nothing new"))
    if a.register or a.run:
        e = register(conn)
        print(f"{EXP}: {e['status']}")
        if a.run:
            if e["status"] == er.COMPLETE:
                raise SystemExit(f"{EXP} is {e['status']}: it runs once")
            if json.loads(e["spec"])["code"] != hashes():
                raise SystemExit("the code is not the registered one")
            if e["status"] == er.REGISTERED:
                er.start(conn, EXP)
            open_funds(conn)
            cm = costs.CostModel(cfg)
            res = {n: score(conn, cm, n) for n in RULES}
            verdict = bk.judge(res)
            store(conn, res, verdict)
            sb.run(conn, cfg, [sb.sleeve(conn, "metals", key(n), 1) for n in RULES], EXP)
            won = [n for n, v in verdict.items() if v["pass"]]
            er.complete(conn, EXP, {"passed": won, "candidate": candidate(conn)}, f"{len(won)} of {len(res)} pass")
    if a.look:
        print(f"looked at {look(conn, cfg)}")
    if a.run or a.look or a.report:
        text = render(conn, cfg)
        print(text)
        if a.write:
            f = ROOT / "reports" / f"metals_{date.today().isoformat()}.md"
            f.write_text(text)
            print(f)
    return 0


if __name__ == "__main__":
    sys.exit(main())
