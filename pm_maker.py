"""
Selling both sides of "Bitcoin up or down in 5 minutes" (Stage AK, docs/PM_MAKER_PLAN.md; rules fixed before the data was read).

The post's bot holds as many UP as DOWN shares (a pair costs $1 and pays $1) and offers both for sale a little above cost. On
Polymarket US, the venue open to US residents, one instrument trades: selling DOWN at 0.51 is buying UP at 0.49. So the rule
is an offer at a and a bid at b around a centre, left alone until the round ends:

    gain per share = (a - S) if the offer was taken + (S - b) if the bid was taken,   S = 1 if the round ends Up, else 0

A finished round still shows the highest and the lowest price traded, which is all this needs: no book has to be recorded.

    through    an order counts as taken only when a trade happened BEYOND its price (the queue is unknown). This decides
    touch      taken as soon as a trade happened AT its price: the best case, shown beside it
    fees       none for a resting order (docs.polymarket.us/fees, 2026-12-25)

Public API, no key, no account, no order. The exchange forbids passing its data on: `data/polymarket/` stays out of git and
the report holds averages only.

    ./venv/bin/python pm_maker.py --register
    ./venv/bin/python pm_maker.py --collect      # resumable, about 5 requests a second
    ./venv/bin/python pm_maker.py --run --write  # once
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import calendar
import hashlib
import json
import logging
import sqlite3
import sys
import time
from datetime import date
from pathlib import Path

import numpy as np

import overlap_t as ot

log = logging.getLogger("pm_maker")
ROOT = Path(__file__).resolve().parent
EXP = "pm_maker_v1"
API, AGENT, PER_SECOND = "https://gateway.polymarket.us", "stockbot2000 research (personal, read-only)", 5
STORE = ROOT / "data" / "polymarket" / "rounds.jsonl"
MARKETS = {"BTC 5m": ("cpc-btc-updown-5m", 300), "BTC 15m": ("cpc-btc-updown-15m", 900), "ETH 5m": ("cpceth-eth-updown-5m", 300)}
MAIN = "BTC 5m"                                                        # the claim; the other two are the second markets
START, SPLIT, END = "2026-10-28", "2026-11-26", "2026-12-25"           # choose before SPLIT, judge from it; END not included
RULES = [(c, h) for c in ("cost", "open") for h in (1, 2, 3, 5)]       # centre: 50 cents, or the first trade; cents each way
P_MAX = 0.05


def rounds(prefix: str, step: int, a: str = START, b: str = END) -> list:
    t0, t1 = (calendar.timegm(time.strptime(d, "%Y-%m-%d")) for d in (a, b))
    return [prefix + time.strftime("-%Y-%m-%d-%H%Mz", time.gmtime(t)) for t in range(t0, t1, step)]


def cents(x) -> int | None:
    return None if x is None else round(100 * float(x["value"]))


# --- the data -------------------------------------------------------------------------------------------------------------
def collect() -> int:
    """One line a round: [slug, first, highest, lowest trade in cents, shares, settlement]. A round never listed is [slug]."""
    import requests
    s = requests.Session()
    s.headers["User-Agent"] = AGENT
    STORE.parent.mkdir(parents=True, exist_ok=True)
    have = {json.loads(ln)[0] for ln in STORE.read_text().splitlines()} if STORE.exists() else set()
    wait, new = 1.0, 0

    def get(path):
        nonlocal wait
        while True:
            t = time.time()
            try:
                r = s.get(API + path, timeout=20)
                if r.status_code in (200, 404):
                    wait = 1.0
                    time.sleep(max(0.0, 1 / PER_SECOND - (time.time() - t)))
                    return r.json() if r.status_code == 200 else None
                why = r.status_code
            except requests.RequestException as e:
                why = type(e).__name__
            wait = min(wait * 2, 300)
            log.warning(f"{why}: waiting {wait:.0f}s")
            time.sleep(wait)

    with STORE.open("a") as f:
        for name, (prefix, step) in MARKETS.items():
            todo = [x for x in rounds(prefix, step) if x not in have]
            log.info(f"{name}: {len(todo):,} rounds to read")
            for slug in todo:
                b = get(f"/v1/markets/{slug}/book")
                row = [slug]
                if b:
                    x, st = b["marketData"].get("stats", {}), get(f"/v1/markets/{slug}/settlement")
                    row += [cents(x.get("openPx")), cents(x.get("highPx")), cents(x.get("lowPx")), float(x.get("sharesTraded") or 0),
                            None if st is None else st["settlement"]]
                f.write(json.dumps(row) + "\n")
                new += 1
                if new % 500 == 0:
                    f.flush()
                    log.info(f"{new:,} read, at {slug}")
    return new


def load(prefix: str) -> dict:
    """{day: array of (first, high, low, settlement in cents)} of the rounds that traded and settled at 0 or 1."""
    out = {}
    for ln in STORE.read_text().splitlines():
        r = json.loads(ln)
        if not r[0].startswith(prefix + "-") or len(r) < 6 or None in r[1:4] or r[5] not in (0, 1):
            continue
        out.setdefault(r[0][len(prefix) + 1:][:10], []).append((r[1], r[2], r[3], 100 * r[5]))
    return {d: np.array(v) for d, v in sorted(out.items())}


# --- the rule -------------------------------------------------------------------------------------------------------------
def gains(x: np.ndarray, centre: str, h: int, beyond: int = 1) -> tuple:
    """(cents gained per share, offer taken, bid taken) for rounds of (first, high, low, settlement). `beyond` 1: through; 0: touch."""
    first, high, low, end = x.T
    mid = np.full(len(x), 50) if centre == "cost" else first
    a, b = np.minimum(mid + h, 99), np.maximum(mid - h, 1)
    sold, bought = high >= a + beyond, low <= b - beyond
    return np.where(sold, a - end, 0) + np.where(bought, end - b, 0), sold, bought


def measure(days: dict, centre: str, h: int, beyond: int = 1) -> dict:
    """Average cents per share and round, and the t of the daily averages."""
    if not days:
        return {"rounds": 0, "mean": float("nan"), "t": float("nan"), "p": 1.0, "both": float("nan"), "one": float("nan")}
    per, g, s, b = [], [], [], []
    for x in days.values():
        y, u, v = gains(x, centre, h, beyond)
        per.append(y.mean()); g.append(y); s.append(u); b.append(v)                                                  # noqa: E702
    g, s, b = map(np.concatenate, (g, s, b))
    t, df = ot.daily_t(np.array(per, dtype="float64"))
    return {"rounds": len(g), "mean": float(g.mean()), "t": float(t), "p": float(ot.p_value(t, df)) if t == t else 1.0,
            "both": float((s & b).mean()), "one": float((s ^ b).mean())}


def judge(data: dict) -> dict:
    """`data`: {market: load()}. The best rule of the first month, judged on the second and on the other two markets."""
    early = {m: {d: v for d, v in x.items() if d < SPLIT} for m, x in data.items()}
    late = {m: {d: v for d, v in x.items() if d >= SPLIT} for m, x in data.items()}
    first = {f"{c} {h}": measure(early[MAIN], c, h) for c, h in RULES}
    best = max(RULES, key=lambda r: first[f"{r[0]} {r[1]}"]["mean"])
    second = {f"{c} {h}": measure(late[MAIN], c, h) for c, h in RULES}
    touch = {f"{c} {h}": measure(late[MAIN], c, h, 0) for c, h in RULES}
    others = {m: measure(late[m], *best) for m in data if m != MAIN}
    s = second[f"{best[0]} {best[1]}"]
    return {"best": f"{best[0]} {best[1]}", "first": first, "second": second, "touch": touch, "others": others,
            "pass": bool(first[f"{best[0]} {best[1]}"]["mean"] > 0 and s["mean"] > 0 and s["p"] <= P_MAX
                         and all(o["mean"] > 0 for o in others.values()))}


# --- the record -----------------------------------------------------------------------------------------------------------
def register(conn) -> dict:
    import experiment_registry as er
    try:
        return er.get(conn, EXP)
    except er.RegistryError:
        pass
    er.create(conn, EXP, "Offering both sides of a 5-minute Bitcoin round a little above cost, and leaving the offers alone, makes money on the "
              "venue open to US residents.", "claude (owner 2026-12-25: ideas log #27)",
              {"primary_metric": "cents per share and round, an order taken only when a trade went beyond its price; t of the daily averages",
               "universe": {m: p for m, (p, _) in MARKETS.items()}, "entry_rule": {"centre and cents each way": RULES},
               "exit_rule": "settlement", "holding_period": "one round", "cost_assumptions": "no fee on resting orders",
               "evaluation_period": {"choose": [START, SPLIT], "judge": [SPLIT, END]}, "data_version": "gateway.polymarket.us, read 2026-12-25",
               "sample_size": f"{len(rounds(*MARKETS[MAIN])):,} rounds of {MAIN}", "stopping_rule": "one run", "holdout_policy": "none",
               "pass_rule": f"the best rule of the first month is above zero there, above zero with p <= {P_MAX} in the second, and above zero "
                            "in the second month on the other two markets",
               "code": hashlib.sha256((ROOT / "pm_maker.py").read_bytes()).hexdigest()[:16]})
    er.register(conn, EXP)
    return er.get(conn, EXP)


def render(v: dict) -> str:
    row = lambda k, m: f"| {k} | {m['rounds']:,} | {m['mean']:+.2f} | {m['t']:+.1f} | {m['both']:.0%} | {m['one']:.0%} |"         # noqa: E731
    head = ["| centre, cents each way | rounds | cents per share and round | t | both sides taken | one side taken |", "|---|---:|---:|---:|---:|---:|"]
    L = [f"# Selling both sides of a 5-minute Bitcoin round, {date.today().isoformat()}", "",
         f"**{'PASS' if v['pass'] else 'FAIL'}.** Best rule of the first month: {v['best']}. Rules: `docs/PM_MAKER_PLAN.md`. Polymarket US, "
         "averages only; no order was placed.", ""]
    for title, part in ((f"{MAIN}, {START} to {SPLIT} (choosing)", v["first"]), (f"{MAIN}, {SPLIT} to {END} (judging)", v["second"]),
                        ("The same, counting an order as taken when its price was only touched (best case)", v["touch"]),
                        (f"The chosen rule on the other markets, {SPLIT} to {END}", v["others"])):
        L += [f"## {title}", "", *head, *(row(k, m) for k, m in part.items()), ""]
    return "\n".join(L)


def main(argv=None) -> int:
    import experiment_registry as er
    from universe import load_config
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for f in ("register", "collect", "run", "write"):
        ap.add_argument(f"--{f}", action="store_true")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    runtime.be_nice()
    if a.collect:
        log.info(f"{collect():,} rounds read, done")
    if a.register or a.run:
        conn = sqlite3.connect(load_config()["database"]["market_data_path"], timeout=120)
        conn.row_factory = sqlite3.Row
        e = register(conn)
        print(f"{EXP}: {e['status']}")
        if a.run:
            if e["status"] == er.COMPLETE:
                raise SystemExit(f"{EXP} is {e['status']}: it runs once")
            have = {json.loads(ln)[0] for ln in STORE.read_text().splitlines()}
            left = sum(x not in have for m in MARKETS.values() for x in rounds(*m))
            if left:
                raise SystemExit(f"{left:,} rounds not read yet: --collect")
            if e["status"] == er.REGISTERED:
                er.start(conn, EXP)
            v = judge({m: load(p) for m, (p, _) in MARKETS.items()})
            er.complete(conn, EXP, v, f"{'PASS' if v['pass'] else 'FAIL'}: {v['best']}")
            text = render(v)
            print(text)
            if a.write:
                (ROOT / "reports" / f"pm_maker_{date.today().isoformat()}.md").write_text(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
