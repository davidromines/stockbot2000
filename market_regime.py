"""
Stage AF — the Market Regime Engine (owner 2026-12-23: "go ahead and build this"; plan: docs/MARKET_REGIME_PLAN.md).

A market-wide reading for every session, point in time, from the readings the research supports (each with its paper in
the plan): trend and its turning points, volatility, credit, the yield curve, breadth, jobless claims and financial
conditions. It changes nothing by itself: AF3 (`regime_map.py`) measures which strategies do well or badly in each
regime, AF4 logs in SHADOW what a regime-aware trader would have done, and the owner decides (AF5).

THE READING (table market_regime, one row per SPY session)
  state      Goulding-Harvey-Mazzoleni's four phases, daily: SPY's 12-month (252-session) and 1-month (21-session)
             returns -> Bull (both up), Correction (12m up, 1m down), Bear (both down), Rebound (12m down, 1m up)
  signals    each +1 (risk on) or -1 (risk off), only when its data exists that day:
               trend    SPY above its 200-day average                       (Faber; Moskowitz-Ooi-Pedersen)
               vol      SPY 20-day realised vol below its trailing 5-year 80th percentile   (Moreira-Muir)
               vix      VIX below its trailing 1-year median                (FRED VIXCLS)
               credit   Baa-Treasury spread narrower than 6 months ago      (FRED BAA10Y; Gilchrist-Zakrajsek)
               curve    yield-curve recession probability below 30%         (FRED T10Y3M; Estrella-Mishkin)
               breadth  over half of liquid common stocks above their 200-day average
               claims   initial jobless claims below their 52-week average (FRED ICSA)
               fci      Chicago Fed financial conditions looser than average (FRED NFCI < 0)
  score      the equal-weight mean of the signals present (Rapach-Strauss-Zhou: combine, never fit weights)
  label      risk_on (score >= +0.25), risk_off (score <= -0.25), else neutral — fixed here before any result

POINT IN TIME: a FRED value dated d is used from the next session (daily series) or 7 days later (weekly: claims are
published five days after their week ends, NFCI on the following Wednesday). Rolling windows look back only.

    ./venv/bin/python market_regime.py --load              # FRED series into `rates`
    ./venv/bin/python market_regime.py --build [--start 2006-01-01]
    ./venv/bin/python market_regime.py --today             # the latest reading, in words
    ./venv/bin/python market_regime.py --shadow            # AF4: today's shadow sizes per live slot
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import logging
import math
import sqlite3
import sys
from statistics import NormalDist

import numpy as np
import pandas as pd

log = logging.getLogger("market_regime")

SERIES = {"VIXCLS": 1, "BAA10Y": 1, "T10Y3M": 1, "ICSA": 7, "NFCI": 7}      # FRED id -> publication lag (days)
SIGNALS = ("trend", "vol", "vix", "credit", "curve", "breadth", "claims", "fci")
ON, OFF = 0.25, -0.25
COLS = ("date", "state", "r12", "r1", "dist200", "vol20", "vol_pct", "vix", "credit", "credit_chg6m", "curve",
        "rec_prob", "breadth", "claims_ratio", "nfci", *[f"s_{s}" for s in SIGNALS], "score", "label")


def init(conn) -> None:
    conn.execute(f"""CREATE TABLE IF NOT EXISTS market_regime (date TEXT PRIMARY KEY, state TEXT, r12 REAL, r1 REAL,
        dist200 REAL, vol20 REAL, vol_pct REAL, vix REAL, credit REAL, credit_chg6m REAL, curve REAL, rec_prob REAL,
        breadth REAL, claims_ratio REAL, nfci REAL, {', '.join(f's_{s} INTEGER' for s in SIGNALS)}, score REAL,
        label TEXT)""")
    conn.commit()


def load(conn, fetch=None) -> dict:
    """Every FRED series into `rates` (series, date, value, source), idempotent."""
    import regimes
    regimes.init(conn)
    fetch = fetch or regimes.fetch_fred
    out = {}
    for s in SERIES:
        try:
            df = fetch(s)
        except Exception as e:                               # noqa: BLE001 — one series, not the run
            log.warning(f"{s}: {type(e).__name__}: {e}")
            out[s] = 0
            continue
        conn.executemany("INSERT OR REPLACE INTO rates VALUES (?,?,?,?)",
                         [(s, str(d)[:10], float(v), "fred") for d, v in zip(df["date"], df["value"])])
        conn.commit()
        out[s] = int(len(df))
    return out


def recession_probability(spread_pct: float) -> float:
    """The New York Fed's yield-curve model (Estrella-Mishkin): P(recession in 12 months) = N(-0.5333 - 0.6330 x
    (10-year minus 3-month, percentage points))."""
    return NormalDist().cdf(-0.5333 - 0.6330 * float(spread_pct))


def state_of(r12: float, r1: float) -> str | None:
    if r12 is None or r1 is None or (isinstance(r12, float) and math.isnan(r12)) or (isinstance(r1, float) and math.isnan(r1)):
        return None
    if r12 > 0:
        return "Bull" if r1 > 0 else "Correction"
    return "Rebound" if r1 > 0 else "Bear"


def _series(conn, sid: str, sessions: pd.DatetimeIndex, publishers: bool = False) -> pd.Series:
    """A series on the session calendar, each value usable only after its publication lag, carried forward. From FRED's
    copy in `rates`, or (Stage AP2) from its publisher; one with no free publisher is then missing, not carried on."""
    if publishers:
        import publisher_rates
        r = publisher_rates.newest(conn, sid)
    else:
        r = pd.read_sql_query("SELECT date, value FROM rates WHERE series=? ORDER BY date", conn, params=(sid,))
    if r.empty:
        return pd.Series(np.nan, index=sessions)
    s = pd.Series(r["value"].to_numpy(float), index=pd.to_datetime(r["date"]) + pd.Timedelta(days=SERIES[sid]))
    s = s[~s.index.duplicated(keep="last")].sort_index()
    return s.reindex(s.index.union(sessions)).ffill().reindex(sessions)


def _breadth(conn, start: str, end: str) -> pd.Series:
    rows = conn.execute("""SELECT f.date, AVG(f.price_above_sma200) FROM features f
        WHERE f.date BETWEEN ? AND ? AND f.dollar_volume_20 >= 1e6 AND f.price_above_sma200 IS NOT NULL
          AND f.ticker IN (SELECT ticker FROM symbols WHERE security_type='common_stock') GROUP BY f.date""",
                        (start, end)).fetchall()
    return pd.Series({pd.Timestamp(d): float(v) for d, v in rows}, dtype=float)


def compute(conn, start: str, end: str | None = None, publishers: bool = False) -> pd.DataFrame:
    """The reading for every SPY session in [start, end] (history before `start` feeds the look-back windows)."""
    end = end or conn.execute("SELECT MAX(date) FROM prices WHERE ticker='SPY'").fetchone()[0]
    look = str((pd.Timestamp(start) - pd.Timedelta(days=7 * 365 + 30)).date())
    spy = pd.read_sql_query("SELECT date, close FROM prices WHERE ticker='SPY' AND date BETWEEN ? AND ? ORDER BY date",
                            conn, params=(look, end))
    px = pd.Series(spy["close"].to_numpy(float), index=pd.to_datetime(spy["date"]))
    d = pd.DataFrame(index=px.index)
    d["r12"], d["r1"] = px / px.shift(252) - 1, px / px.shift(21) - 1
    d["dist200"] = px / px.rolling(200).mean() - 1
    d["vol20"] = px.pct_change().rolling(20).std() * math.sqrt(252)
    d["vol_pct"] = d["vol20"].rolling(1260, min_periods=252).rank(pct=True)
    d["vix"] = _series(conn, "VIXCLS", d.index, publishers)
    vix_med = d["vix"].rolling(252, min_periods=120).median()
    d["credit"] = _series(conn, "BAA10Y", d.index, publishers)
    d["credit_chg6m"] = d["credit"] - d["credit"].shift(126)
    d["curve"] = _series(conn, "T10Y3M", d.index, publishers)
    d["rec_prob"] = d["curve"].map(lambda x: recession_probability(x) if x == x else np.nan)
    claims = _series(conn, "ICSA", d.index, publishers)
    d["claims_ratio"] = claims / claims.rolling(252, min_periods=200).mean()
    d["nfci"] = _series(conn, "NFCI", d.index, publishers)
    d = d[d.index >= pd.Timestamp(start)].copy()
    d["breadth"] = _breadth(conn, str(d.index.min().date()), end).reindex(d.index)

    def sig(cond: pd.Series, known: pd.Series) -> pd.Series:
        return pd.Series(np.where(known, np.where(cond, 1, -1), np.nan), index=d.index)
    d["s_trend"] = sig(d["dist200"] > 0, d["dist200"].notna())
    d["s_vol"] = sig(d["vol_pct"] < 0.8, d["vol_pct"].notna())
    d["s_vix"] = sig(d["vix"] < vix_med.reindex(d.index), d["vix"].notna() & vix_med.reindex(d.index).notna())
    d["s_credit"] = sig(d["credit_chg6m"] < 0, d["credit_chg6m"].notna())
    d["s_curve"] = sig(d["rec_prob"] < 0.30, d["rec_prob"].notna())
    d["s_breadth"] = sig(d["breadth"] > 0.5, d["breadth"].notna())
    d["s_claims"] = sig(d["claims_ratio"] < 1.0, d["claims_ratio"].notna())
    d["s_fci"] = sig(d["nfci"] < 0, d["nfci"].notna())
    d["score"] = d[[f"s_{s}" for s in SIGNALS]].mean(axis=1, skipna=True)
    d["label"] = np.where(d["score"] >= ON, "risk_on", np.where(d["score"] <= OFF, "risk_off", "neutral"))
    d["state"] = [state_of(a, b) for a, b in zip(d["r12"], d["r1"])]
    d["date"] = d.index.strftime("%Y-%m-%d")
    return d.reset_index(drop=True)[list(COLS)]


def build(conn, start: str, end: str | None = None, publishers: bool = False) -> int:
    init(conn)
    d = compute(conn, start, end, publishers)

    def val(v):
        if v is None:
            return None
        if isinstance(v, (float, np.floating)):
            return None if math.isnan(v) else float(v)
        if isinstance(v, (np.integer,)):
            return int(v)
        return v
    conn.executemany(f"INSERT OR REPLACE INTO market_regime ({','.join(COLS)}) VALUES ({','.join('?' * len(COLS))})",
                     [tuple(val(v) for v in r) for r in d.itertuples(index=False)])
    conn.commit()
    return len(d)


def latest(conn) -> dict | None:
    init(conn)
    cur = conn.execute("SELECT * FROM market_regime ORDER BY date DESC LIMIT 1")
    r = cur.fetchone()
    return dict(zip([c[0] for c in cur.description], r)) if r else None


def summary(r: dict | None) -> str:
    """One line for the phone."""
    if not r:
        return "Market regime: not computed yet"
    on = [s for s in SIGNALS if r.get(f"s_{s}") == 1]
    off = [s for s in SIGNALS if r.get(f"s_{s}") == -1]
    return (f"Market regime {r['date']}: {r['state']} phase, {r['label'].replace('_', ' ')} (score {r['score']:+.2f}); "
            f"on: {', '.join(on) or 'none'}; off: {', '.join(off) or 'none'}")


# --- AF4: shadow decisions (owner 2026-12-23: "go ahead and build this") ---------------------------------------------
# What a regime-aware trader WOULD do, logged daily beside what the live trader does; it places and blocks nothing.
# regime_map_v1 (12-23) found no strategy that consistently does worse in Bear or risk-off regimes, and five fundamental
# styles that consistently do BETTER there (and less well, still positive, in Bull / risk-on). So the shadow rule never
# stops buying: for each live holder it suggests a size from the regime map — 1.25x when today's regime is one it
# favors, 0.75x when it is one it avoids, else 1.0x — and, for the book, Moreira-Muir volatility targeting:
# median SPY volatility / today's, clipped to 0.5-1.5. After 60 sessions the realised trades are weighed with the
# shadow sizes against the actual ones, and the owner decides (AF5).
FAVOR_SIZE, AVOID_SIZE = 1.25, 0.75


def _map_verdicts(conn) -> dict:
    import json as _json
    try:
        r = conn.execute("SELECT results FROM experiment_registry WHERE experiment_id='regime_map_v1' AND "
                         "status='COMPLETE' ORDER BY version DESC LIMIT 1").fetchone()
        return _json.loads(r[0])["verdicts"] if r and r[0] else {}
    except Exception:                                        # noqa: BLE001 — no map yet: every size 1.0
        return {}


def shadow(conn, cfg) -> list:
    """Today's shadow decisions, one row per live slot (table regime_shadow). Returns the rows."""
    import slots
    conn.execute("""CREATE TABLE IF NOT EXISTS regime_shadow (date TEXT, slot INTEGER, strategy_key TEXT, state TEXT,
        label TEXT, verdict TEXT, size REAL, book_size REAL, PRIMARY KEY (date, slot))""")
    r = latest(conn)
    if not r:
        return []
    vol = pd.read_sql_query("SELECT vol20 FROM market_regime WHERE date <= ? ORDER BY date DESC LIMIT 1260", conn,
                            params=(r["date"],))["vol20"].dropna()
    book = float(np.clip(vol.median() / r["vol20"], 0.5, 1.5)) if len(vol) and r.get("vol20") else 1.0
    verd = _map_verdicts(conn)
    rows = []
    for sl, h in sorted(slots.current(conn, cfg).items()):
        if not h:
            continue
        k = str(h["strategy_key"])
        v = verd.get(k) or {}
        here = {f"state={r['state']}", f"label={r['label']}"}
        if here & set(v.get("favor") or []):
            verdict, size = "favor", FAVOR_SIZE
        elif here & set(v.get("avoid") or []):
            verdict, size = "avoid", AVOID_SIZE
        else:
            verdict, size = ("none" if v else "not mapped"), 1.0
        rows.append((r["date"], sl, k, r["state"], r["label"], verdict, size, book))
    conn.executemany("INSERT OR REPLACE INTO regime_shadow VALUES (?,?,?,?,?,?,?,?)", rows)
    conn.commit()
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--load", action="store_true")
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--start", default="2006-01-01")
    ap.add_argument("--today", action="store_true")
    ap.add_argument("--shadow", action="store_true", help="log today's shadow decisions (AF4)")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    from universe import load_config
    cfg = load_config()
    conn = sqlite3.connect(cfg["database"]["market_data_path"], timeout=120)
    import regimes
    publishers = regimes.settings(cfg)["series_from"] == "publishers"
    if a.load:
        if publishers:
            import publisher_rates
            print("loaded:", publisher_rates.load(conn, cfg))
        else:
            print("loaded:", load(conn))
    if a.build:
        print(f"built {build(conn, a.start, publishers=publishers)} sessions from {a.start}")
    if a.shadow:
        for row in shadow(conn, cfg):
            print(f"  slot {row[1]} {row[2][:28]:<28} {row[5]:<10} size {row[6]:.2f}  book {row[7]:.2f}")
    if a.today or not (a.load or a.build or a.shadow):
        print(summary(latest(conn)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
