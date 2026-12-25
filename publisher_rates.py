"""
Stage AP2: the regime engine's series from the people who publish them, instead of from FRED (owner 2026-12-24).

FRED's terms forbid storing its data in a database without written consent, personal use included, and `regimes.py` and
`market_regime.py` store six of its series in `rates`. Four publishers cover five of them (external_sources.py):

    DGS3MO, T10Y3M   US Treasury par yield curve        ICSA    Labor Department, initial claims (seasonally adjusted)
    VIXCLS           Cboe's own VIX history             NFCI    Chicago Fed
    BAA10Y           none: Moody's sells its Baa yield. After the switch the credit signal sits out (a signal without
                     data is left out of the score). `--compare` also measures a stand-in from prices we hold: high-yield
                     bonds (HYG) against Treasuries (IEF), better or worse than six months ago. Adopting it changes the
                     engine's rules, so it is the owner's decision.

Nothing switches by itself. In order:
    ./venv/bin/python external_data.py --backfill --source treasury_yields,cboe,nfci,claims
    ./venv/bin/python publisher_rates.py --compare               # series, then the signals and labels both ways
    config.yaml regimes.series_from: publishers                  # the owner
    ./venv/bin/python market_regime.py --load --build --start 2006-01-01
    ./venv/bin/python regimes.py --load-rates
    ./venv/bin/python publisher_rates.py --remove-fred [--yes]   # says what it would delete; deletes only with --yes
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import logging
import sqlite3
import sys

import pandas as pd

import external_data as xd

log = logging.getLogger("publisher_rates")
FROM = {"DGS3MO": "treasury_yields", "T10Y3M": "treasury_yields", "VIXCLS": "cboe", "ICSA": "claims", "NFCI": "nfci"}
# How far apart two copies of one number may be: rounding in the publisher's file. Claims are whole numbers.
CLOSE = {"DGS3MO": 0.005, "T10Y3M": 0.015, "VIXCLS": 0.005, "ICSA": 0.5, "NFCI": 0.0005}


def newest(conn, series: str) -> pd.DataFrame:
    """date, value: each date's latest known value, as `rates` holds today. Empty for a series with no publisher."""
    if series not in FROM or not conn.execute("SELECT 1 FROM sqlite_master WHERE name='ext_series'").fetchone():
        return pd.DataFrame(columns=["date", "value"])
    r = pd.read_sql_query("SELECT date, value FROM ext_series WHERE source=? AND series=? ORDER BY date, known_at", conn,
                          params=(FROM[series], series))
    return r.drop_duplicates("date", keep="last").reset_index(drop=True)


def load(conn, cfg: dict, names=None, web=None) -> dict:
    """Top up the publishers' series. The regime stage runs early in the night, before the general outside-data step."""
    return {n: r[0] if r[0] != "failed" else f"failed: {r[2]}"
            for n, r in xd.load(conn, names or sorted(set(FROM.values())), xd.settings(cfg), web=web).items()}


def fetch(conn, cfg: dict, series: str) -> pd.DataFrame:
    """For regimes.load_rates: top up one series, then give all of it. Raises when the publisher fails, so the caller
    falls back rather than carrying an old value on."""
    state = load(conn, cfg, [FROM[series]])[FROM[series]]
    if state != "ok":
        raise RuntimeError(state)
    return newest(conn, series)


def compare_series(conn) -> list:
    out = []
    for s in (*FROM, "BAA10Y"):
        f = pd.read_sql_query("SELECT date, value FROM rates WHERE series=? AND source='fred'", conn, params=(s,)).set_index("date")["value"]
        p = newest(conn, s).set_index("date")["value"]
        if p.empty or f.empty:
            out.append({"series": s, "publisher": FROM.get(s), "fred_days": len(f), "publisher_days": len(p), "verdict":
                        "no free publisher" if s not in FROM else "not loaded yet"})
            continue
        lo, hi = max(f.index.min(), p.index.min()), min(f.index.max(), p.index.max())
        f, p = f[(f.index >= lo) & (f.index <= hi)], p[(p.index >= lo) & (p.index <= hi)]
        both = pd.concat([f, p], axis=1, keys=["f", "p"]).dropna()
        gap = (both["f"] - both["p"]).abs()
        off = int((gap > CLOSE[s] + 1e-9).sum())
        out.append({"series": s, "publisher": FROM[s], "from": lo, "to": hi, "both": len(both), "only_fred": len(f.index.difference(p.index)),
                    "only_publisher": len(p.index.difference(f.index)), "different": off, "largest": float(gap.max()) if len(gap) else None,
                    "verdict": "same" if len(both) and off <= 0.001 * len(both) and len(f.index.difference(p.index)) <= 0.01 * len(f)
                    else "CHECK"})
    return out


def credit_stand_in(conn, sessions: pd.DatetimeIndex) -> pd.Series:
    """+1 when HYG has beaten IEF over the last 126 sessions, else -1 (dividends included; our own prices)."""
    r = pd.read_sql_query("SELECT date, ticker, close FROM prices WHERE ticker IN ('HYG','IEF')", conn)
    if r.empty or r["ticker"].nunique() < 2:
        return pd.Series(float("nan"), index=sessions)
    w = r.pivot(index="date", columns="ticker", values="close").dropna()
    w.index = pd.to_datetime(w.index)
    ratio = w["HYG"] / w["IEF"]
    chg = ratio / ratio.shift(126) - 1
    return chg.map(lambda x: float("nan") if x != x else 1.0 if x > 0 else -1.0).reindex(sessions)


def compare_signals(conn, start: str = "2006-01-01") -> dict:
    """The whole reading computed both ways: how often each signal and the label agree. Stores nothing."""
    import market_regime as mr
    a, b = (mr.compute(conn, start, publishers=p).set_index("date") for p in (False, True))
    out = {"sessions": len(a), "signals": {}}
    for s in ("vix", "credit", "curve", "claims", "fci"):
        both = pd.concat([a[f"s_{s}"], b[f"s_{s}"]], axis=1, keys=["f", "p"])
        have = both.dropna()
        out["signals"][s] = {"sessions": len(have), "agree": float((have["f"] == have["p"]).mean()) if len(have) else None,
                             "lost": int((both["f"].notna() & both["p"].isna()).sum())}
    out["label_agree"] = float((a["label"] == b["label"]).mean()) if len(a) else None
    alt = credit_stand_in(conn, pd.to_datetime(a.index))
    alt.index = a.index
    have = pd.concat([a["s_credit"], alt], axis=1, keys=["f", "p"]).dropna()
    out["credit_stand_in"] = {"sessions": len(have), "agree": float((have["f"] == have["p"]).mean()) if len(have) else None}
    return out


def fred_rows(conn) -> dict:
    return dict(conn.execute("SELECT series, COUNT(*) FROM rates WHERE source='fred' GROUP BY series").fetchall())


def remove_fred(conn, cfg: dict, yes: bool = False) -> str:
    """Delete FRED's copies from `rates`, only once nothing reads them. The owner runs it."""
    import regimes
    n = fred_rows(conn)
    if regimes.settings(cfg)["series_from"] != "publishers":
        return "refused: config regimes.series_from is still fred, so the regime engine reads these rows"
    if not yes:
        return f"would delete {sum(n.values())} rows ({', '.join(f'{k} {v}' for k, v in n.items()) or 'none'}); add --yes. It cannot be undone."
    conn.execute("DELETE FROM rates WHERE source='fred'")
    conn.commit()
    return f"deleted {sum(n.values())} rows"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--compare", action="store_true")
    ap.add_argument("--start", default="2006-01-01")
    ap.add_argument("--remove-fred", action="store_true")
    ap.add_argument("--yes", action="store_true")
    a = ap.parse_args(argv)
    from universe import load_config
    cfg = load_config()
    path = cfg["database"]["market_data_path"]
    conn = sqlite3.connect(path if a.remove_fred else f"file:{path}?mode=ro", uri=not a.remove_fred, timeout=120)
    if a.remove_fred:
        print(remove_fred(conn, cfg, a.yes))
        return 0
    rows = compare_series(conn)
    for r in rows:
        if "both" not in r:
            print(f"  {r['series']:<7} {r['verdict']} (FRED {r['fred_days']} days)")
        else:
            print(f"  {r['series']:<7} {r['verdict']:<6} {r['from']} to {r['to']}: {r['both']} days in both, {r['different']} differ "
                  f"(largest {r['largest']:.4g}), {r['only_fred']} only in FRED, {r['only_publisher']} only at {r['publisher']}")
    s = compare_signals(conn, a.start)
    pct = lambda x: "n/a" if x is None else f"{x:.1%}"  # noqa: E731
    print(f"\n  {s['sessions']} sessions from {a.start}")
    for k, v in s["signals"].items():
        print(f"  signal {k:<7} agrees {pct(v['agree'])} of {v['sessions']}; missing after the switch on {v['lost']}")
    print(f"  label (risk on / neutral / off) agrees {pct(s['label_agree'])}")
    print(f"  credit stand-in HYG/IEF against Baa: agrees {pct(s['credit_stand_in']['agree'])} of {s['credit_stand_in']['sessions']}")
    return 0 if all(r["verdict"] in ("same", "no free publisher") for r in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
