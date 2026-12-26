"""
The slot trader. Addendum A §15-17, §23; Addendum B §B13-B14; build steps I6
(position monitor) and I8 (execution, confirmation, recovery, reconciliation).

It trades whatever slots.py has assigned, and nothing else, through the one
execution path this project has: Signal -> ExecutionEngine -> kill switches ->
duplicate check -> RiskEngine (incl. the account-rule guard) -> broker. It adds
no execution or risk logic of its own (B13).

    --trade      at the open: exits first (released slots, breached stops, time
                 and strategy exits), then one entry per empty-handed slot
    --monitor    intraday, every few minutes: stops only — risk overrides the
                 strategy, and no new position is opened (§16-17)
    --status     open slot positions and the reconciliation verdict

Modes (B14): SIMULATION trades a ledger-backed simulated account at LIVE
prices; SHADOW runs the same decisions and risk checks and places nothing;
LIVE is refused unless config/risk.yaml `execution_mode: LIVE`, which is the
user's step, and even then the Robinhood adapter only builds the order
specification — transmission is an operator step (docs/ROBINHOOD_AGENTIC.md).

STATE
-----
`slot_trades` is append-only: an OPEN row per entry fill and a CLOSE row per
exit fill. A slot's position is its latest OPEN without a later CLOSE.
`slot_marks` records every monitor observation (price, running high, stop), so
the trailing high a stop was computed from is on record. On restart the broker
is rebuilt from the orders ledger and compared with slot_trades; any
disagreement halts trading (reconciled=False trips the kill switch) rather than
guessing which side is right.

Fills never happen at a stored close: outside market hours LiveQuotes returns
None and nothing trades.
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import contextlib
import json
import logging
import sqlite3
import sys
from datetime import datetime, timedelta, timezone

import broker as bk
import execution as ex
import quotes as qt
import risk_engine
import signals as sg
import slots
import stop_plans

log = logging.getLogger("slot_trader")
MAX_TRIES = 5                # candidates tried per slot per entry pass
MORE_TO_BUY = "more to buy at the next poll"    # a buying pass stopped at slots.max_buys_per_pass


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def init(conn) -> None:
    ex.init(conn)
    slots.init(conn)
    # One row per trader run: the heartbeat and broker sync the Control Center
    # (control_center.py) reads. Observability only; nothing reads it to trade.
    conn.execute("""
        CREATE TABLE IF NOT EXISTS trader_runs (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            at          TEXT NOT NULL,
            mode        TEXT NOT NULL,
            pass        TEXT,
            outcome     TEXT NOT NULL,
            actions     INTEGER,
            positions   INTEGER,
            reconciled  INTEGER,
            diffs       TEXT,
            cash        REAL,
            equity      REAL,
            unsettled   REAL,
            error       TEXT
        )""")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS slot_trades (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            at           TEXT NOT NULL,
            mode         TEXT NOT NULL,
            slot_id      INTEGER NOT NULL,
            strategy_key TEXT NOT NULL,
            version      INTEGER NOT NULL,
            symbol       TEXT NOT NULL,
            action       TEXT NOT NULL CHECK (action IN ('OPEN','CLOSE')),
            quantity     REAL NOT NULL,
            price        REAL NOT NULL,
            atr          REAL,
            stop_plan    TEXT,
            reason       TEXT NOT NULL,
            signal_id    TEXT NOT NULL
        )""")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS slot_marks (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            at        TEXT NOT NULL,
            mode      TEXT NOT NULL,
            slot_id   INTEGER NOT NULL,
            symbol    TEXT NOT NULL,
            price     REAL,
            high      REAL,
            stop      REAL,
            verdict   TEXT NOT NULL
        )""")
    conn.commit()


def open_positions(conn, mode: str) -> dict:
    """slot_id -> the open position, from the append-only trade log."""
    out = {}
    cur = conn.execute("SELECT * FROM slot_trades WHERE mode=? ORDER BY id", (mode,))
    cols = [c[0] for c in cur.description]
    for r in cur.fetchall():
        r = dict(zip(cols, r))
        if r["action"] == "OPEN":
            r["stop_plan"] = json.loads(r["stop_plan"] or "[]")
            out[r["slot_id"]] = r
        else:
            out.pop(r["slot_id"], None)
    for slot, p in out.items():
        h = conn.execute("SELECT MAX(high) FROM slot_marks WHERE mode=? AND slot_id=? AND symbol=? "
                         "AND at >= ?", (mode, slot, p["symbol"], p["at"])).fetchone()[0]
        p["high_since_entry"] = max(float(h or 0), float(p["price"]))
    return out


def entries_allowed(cfg: dict | None, mode: str, slot: int | None = None) -> bool:
    """Whether the medium-term slots may BUY in `mode` (config.yaml slots.entry_modes; absent = every mode); a slot the
    owner pinned (slots.pinned) always may. Exits never depend on it. Owner 2026-12-08: "stop real money on swing" ->
    LIVE left out, then the Nasdaq and Energy switching funds pinned to slots 1 and 4 to trade real money."""
    modes = ((cfg or {}).get("slots") or {}).get("entry_modes")
    if modes is None or mode.upper() in [str(m).upper() for m in modes]:
        return True
    return slot is not None and int(slot) in slots.owner_slots(cfg)


def basket_cfg(cfg: dict | None, mode: str) -> dict | None:
    """Stage AD2.1/AD3.1 (owner H6/H7a, 2026-10-19): the basket settings when `mode` trades slots as baskets, else None.
    config.yaml slots.basket: {k, weighting: inverse_vol | equal, min_dollars, modes: [...]}. A mode not listed keeps
    the original one-position-per-slot path unchanged."""
    b = ((cfg or {}).get("slots") or {}).get("basket") or {}
    if not b or mode.upper() not in [str(m).upper() for m in (b.get("modes") or [])]:
        return None
    return {"k": max(1, int(b.get("k", 4))), "weighting": str(b.get("weighting", "inverse_vol")),
            "min_dollars": float(b.get("min_dollars", 1.0))}


def positions_list(conn, mode: str) -> list:
    """Every open position: an OPEN without a later CLOSE for the same slot AND symbol (a basket holds several)."""
    book = {}
    cur = conn.execute("SELECT * FROM slot_trades WHERE mode=? ORDER BY id", (mode,))
    cols = [c[0] for c in cur.description]
    for r in cur.fetchall():
        r = dict(zip(cols, r))
        k = (r["slot_id"], r["symbol"])
        if r["action"] == "OPEN":
            r["stop_plan"] = json.loads(r["stop_plan"] or "[]")
            book[k] = r
        else:
            book.pop(k, None)
    out = list(book.values())
    for p in out:
        h = conn.execute("SELECT MAX(high) FROM slot_marks WHERE mode=? AND slot_id=? AND symbol=? "
                         "AND at >= ?", (mode, p["slot_id"], p["symbol"], p["at"])).fetchone()[0]
        p["high_since_entry"] = max(float(h or 0), float(p["price"]))
    return out


def _positions(conn, cfg, mode: str) -> list:
    """(slot, position) pairs: every basket member in a basket mode, else one per slot (the original rule)."""
    if basket_cfg(cfg, mode):
        return [(p["slot_id"], p) for p in positions_list(conn, mode)]
    return list(open_positions(conn, mode).items())


def _monitor_positions(conn, cfg, mode: str) -> list:
    """_positions plus every intraday Runner position the one-per-slot view hides. A Runner slot can carry several
    OPEN rows at once (orders resolved together at the next open: SSO, SPY, QLD on 11-30), and open_positions keeps only
    the last per slot, so the 15:55 sweep closed QLD and never saw the other two (found 2026-12-07)."""
    out = list(_positions(conn, cfg, mode))
    seen = {(s, p["symbol"]) for s, p in out}
    out += [(p["slot_id"], p) for p in positions_list(conn, mode)
            if str(p["strategy_key"]).startswith("intraday:") and (p["slot_id"], p["symbol"]) not in seen]
    return out


_BETA_CACHE: dict = {}


def _beta(conn, symbol: str) -> float | None:
    """The stored beta (risk_metrics, common stocks), else one MEASURED from the symbol's own last 252 daily closes
    against SPY (at least 60 shared sessions), else None. risk_metrics holds no ETF betas, so before 2026-12-09 every
    ETF fell to assume_unknown_beta 1.5: the cap refused PSQ, an inverse ETF whose beta is about -1, as if it raised the
    book's beta (the pinned Nasdaq slot could not buy on 12-08)."""
    if symbol in _BETA_CACHE:
        return _BETA_CACHE[symbol]
    try:
        r = conn.execute("SELECT beta FROM risk_metrics WHERE ticker=? AND beta IS NOT NULL ORDER BY date DESC LIMIT 1",
                         (symbol,)).fetchone()
    except sqlite3.Error:
        r = None
    out = float(r[0]) if r else _measured_beta(conn, symbol)
    _BETA_CACHE[symbol] = out
    return out


def _measured_beta(conn, symbol: str, n: int = 252, min_n: int = 60) -> float | None:
    try:
        rows = conn.execute("SELECT a.close, b.close FROM prices a JOIN prices b ON b.date = a.date AND b.ticker='SPY' "
                            "WHERE a.ticker=? AND a.close > 0 AND b.close > 0 ORDER BY a.date DESC LIMIT ?",
                            (symbol, n + 1)).fetchall()
    except sqlite3.Error:
        return None
    if len(rows) < min_n + 1:
        return None
    rows = rows[::-1]
    x = [rows[i][1] / rows[i - 1][1] - 1 for i in range(1, len(rows))]
    y = [rows[i][0] / rows[i - 1][0] - 1 for i in range(1, len(rows))]
    mx, my = sum(x) / len(x), sum(y) / len(y)
    var = sum((v - mx) ** 2 for v in x)
    return None if var <= 0 else sum((a - mx) * (b - my) for a, b in zip(x, y)) / var


def _account_value(broker) -> float | None:
    """The account's value now, cash included, for the beta cap; None when it cannot be read."""
    try:
        return float(broker.get_account().get("equity") or 0) or None
    except Exception as e:                                   # noqa: BLE001 — the cap then counts invested dollars only
        log.warning(f"account value unreadable for the beta cap: {type(e).__name__}")
        return None


def beta_block(conn, cfg, held_positions: list, symbol: str, dollars: float, equity: float | None = None) -> str | None:
    """Stage AD3.4 (owner H7b): the reason a purchase would push the medium-term book's dollar-weighted beta above
    `slots.book.beta_cap`, else None. Owner 2026-12-24: cash counts, at beta 0, so `equity` (the account's value) is
    what the beta dollars are divided by; without it only invested dollars are, which refuses sooner. Intraday
    positions are not counted, nor is their money counted as cash. An unknown beta is taken as `assume_unknown_beta`
    (1.5): an unmeasured name is not treated as a calm one."""
    b = ((cfg or {}).get("slots") or {}).get("book") or {}
    cap = b.get("beta_cap")
    if not cap:
        return None
    unknown = float(b.get("assume_unknown_beta", 1.5))
    rows = [(p["symbol"], float(p["quantity"]) * float(p["price"])) for p in held_positions
            if not str(p.get("strategy_key", "")).startswith("intraday:")]
    rows.append((symbol, float(dollars)))
    tot = sum(d for _, d in rows)
    if equity:
        intraday = sum(float(p["quantity"]) * float(p["price"]) for p in held_positions
                       if str(p.get("strategy_key", "")).startswith("intraday:"))
        tot = max(tot, float(equity) - intraday)
    if tot <= 0:
        return None
    book = sum((_beta(conn, s_) if _beta(conn, s_) is not None else unknown) * d for s_, d in rows) / tot
    if book > float(cap):
        return f"book beta with {symbol} would be {book:.2f}, above the {float(cap):.2f} cap"
    return None


def weights(conn, picks: list, provider, how: str = "inverse_vol") -> dict:
    """Weights summing to 1: inverse of each name's ATR(14)/price (equal risk per name at an ATR stop), or equal."""
    if how != "inverse_vol":
        return {p: 1.0 / len(picks) for p in picks}
    inv = {}
    for p in picks:
        a = _atr(conn, p)
        q = provider.get(p)
        px = (q or {}).get("price")
        inv[p] = (float(px) / float(a)) if a and px else None
    known = [v for v in inv.values() if v]
    fill = (sum(known) / len(known)) if known else 1.0       # a name with no ATR gets the average weight
    inv = {p: (v or fill) for p, v in inv.items()}
    tot = sum(inv.values())
    return {p: v / tot for p, v in inv.items()}


SPLIT_TOL = 0.002          # broker / ledger quantity within 0.2% of a split ratio (fractional shares round to 6 places)
CORP_ACTION = "corporate action"


def _yf_splits(symbol: str, since: str) -> list:
    """[(date, ratio)] from yfinance for `symbol` on or after `since`; [] when unavailable (then nothing is adjusted)."""
    try:
        import yfinance as yf
        s = yf.Ticker(symbol).splits
        return [(d.strftime("%Y-%m-%d"), float(r)) for d, r in s.items() if d.strftime("%Y-%m-%d") >= since[:10] and r]
    except Exception as e:                                     # noqa: BLE001 — unconfirmed means unadjusted (fail closed)
        log.warning(f"split lookup for {symbol} failed: {type(e).__name__}")
        return []


def split_adjust(conn, broker, mode: str, cfg: dict | None = None, splits_fn=None) -> list:
    """
    A stock split leaves the slot ledger on the old basis while the broker's share count changes. A REVERSE split
    shows as fewer shares than the ledger (reconciliation halts: safe). A FORWARD split shows as more shares, which a
    LIVE reconciliation accepts (the account may hold hand-placed shares) — and the next stop check would read the
    halved quote against the old entry and sell part of the holding on a false stop.

    When the broker's quantity is the ledger's times a split ratio AND an independent source (yfinance) confirms a split
    of that ratio on or after the position's entry, the position is restated: a CLOSE at the entry price (zero P&L,
    reason 'corporate action ...') and an OPEN with quantity x ratio, price and ATR / ratio, the remaining time limit,
    and the original reason kept (so a stand-in still belongs to its holder). Anything unconfirmed is left alone.
    Returns [(symbol, ratio)] adjusted.
    """
    splits_fn = splits_fn or _yf_splits
    held = positions_list(conn, mode) if basket_cfg(cfg, mode) else list(open_positions(conn, mode).values())
    try:
        have = {s_: float(p["quantity"]) for s_, p in broker.get_positions().items()}
    except Exception as e:                                     # noqa: BLE001
        log.warning(f"split check skipped: positions unavailable ({type(e).__name__})")
        return []
    by_sym = {}
    for p in held:
        by_sym.setdefault(p["symbol"], []).append(p)
    out = []
    for sym, rows in by_sym.items():
        want = sum(float(p["quantity"]) for p in rows)
        h = have.get(sym)
        if not want or not h or abs(h / want - 1) <= SPLIT_TOL:
            continue
        ratio = h / want
        k = round(ratio) if ratio >= 1 else 1 / round(1 / ratio)
        if ratio >= 1 and round(ratio) < 2 or ratio < 1 and round(1 / ratio) < 2 or abs(ratio / k - 1) > SPLIT_TOL:
            continue                                            # not a clean split ratio: leave it to reconciliation
        since = min(p["at"] for p in rows)
        confirmed = [d for d, r in splits_fn(sym, since) if abs(r / k - 1) <= 0.01]
        if not confirmed:
            log.warning(f"{sym}: broker {h:.6f} vs ledger {want:.6f} looks like a {k:g}:1 split, not confirmed — unchanged")
            continue
        for p in rows:
            held_sessions = _sessions_held(conn, p["at"])
            plan = []
            for r in (p["stop_plan"] or []):
                r = dict(r)
                if r.get("type") == "time" and r.get("max_hold_days"):
                    r["max_hold_days"] = max(1, int(r["max_hold_days"]) - held_sessions)
                plan.append(r)
            note = f"{CORP_ACTION}: {k:g}-for-1 split on {confirmed[0]}"
            for action, q, px, atr, reason, sp in (
                    ("CLOSE", float(p["quantity"]), float(p["price"]), None, f"{note} (position restated)", None),
                    ("OPEN", float(p["quantity"]) * k, float(p["price"]) / k,
                     (float(p["atr"]) / k) if p.get("atr") else None,
                     f"{note}; restated from the position opened {p['at']}: {p.get('reason') or ''}", json.dumps(plan))):
                conn.execute("INSERT INTO slot_trades (at, mode, slot_id, strategy_key, version, symbol, action, quantity, "
                             "price, atr, stop_plan, reason, signal_id) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                             (_now(), mode, p["slot_id"], p["strategy_key"], p["version"], sym, action, q, px, atr, sp,
                              reason, f"split:{sym}:{confirmed[0]}:{p['slot_id']}:{action}"))
        conn.commit()
        out.append((sym, k))
        log.warning(f"{sym}: {k:g}-for-1 split confirmed ({confirmed[0]}); slot ledger restated")
        if mode == "LIVE":
            try:
                import notify
                notify.notify("Stockbot2000 split handled", f"{sym}: {k:g}-for-1 split on {confirmed[0]}. Slot ledger "
                              f"restated ({want:.6f} -> {h:.6f} shares); stops and entry moved to the new basis.")
            except Exception:                                   # noqa: BLE001
                pass
    return out


def reconcile(conn, broker, mode: str, cfg: dict | None = None) -> tuple:
    """(ok, differences) between the slot trade log and the broker's positions."""
    want = {}
    # Every open position, not one per slot: the one-per-slot view hid two intraday positions (SSO, SPY) recorded in
    # slot 5 on 11-30, so neither the monitor nor this check saw them for a week (found 2026-12-07).
    held = positions_list(conn, mode)
    for p in held:
        want[p["symbol"]] = want.get(p["symbol"], 0.0) + float(p["quantity"])
    have = {s: float(p["quantity"]) for s, p in broker.get_positions().items()}
    if mode == "LIVE":
        # The real account may hold shares this system did not buy (placed by
        # hand). They are not slot positions and are never sold by it. What
        # must hold: the account has AT LEAST what the slot log says it bought.
        # A symbol with an order in flight is left out until the log catches up (see _in_flight).
        busy = _in_flight(conn, mode)
        diffs = [f"{s}: slots hold {q:.6f} but the account has {have.get(s, 0):.6f}"
                 for s, q in want.items() if have.get(s, 0) + 1e-6 < q and s not in busy]
        skipped = sorted(s for s, q in want.items() if have.get(s, 0) + 1e-6 < q and s in busy)
        if skipped:
            log.info(f"reconciliation: {', '.join(skipped)} left out while an order is in flight")
        extras = {s: q - want.get(s, 0.0) for s, q in have.items() if q > want.get(s, 0.0) + 1e-6 and s not in busy}
        if extras:
            _flag_unknown(conn, extras)
        return (not diffs), diffs
    diffs = [f"{s}: log {want.get(s, 0):.6f} vs broker {have.get(s, 0):.6f}"
             for s in set(want) | set(have) if abs(want.get(s, 0) - have.get(s, 0)) > 1e-6]
    return (not diffs), diffs


def _cooling(conn, cfg, mode: str) -> set:
    """Symbols a medium-term slot sold on a stop within the last `slots.reentry_cooldown_sessions` sessions (the stop
    session counts once its bar is stored): no slot buys them back until then. Without it a stop realised the loss
    but kept the exposure: OVV was bought back 6 minutes after its stop on 11-05, NTLA the next morning after 11-19,
    each with a new, lower stop. The slot buys the strategy's next candidate (or a stand-in) instead. 0 turns it off.
    Intraday Runner stops are not counted."""
    n = int(((cfg or {}).get("slots") or {}).get("reentry_cooldown_sessions") or 0)
    if n <= 0:
        return set()
    rows = conn.execute("SELECT symbol, MAX(at) FROM slot_trades WHERE mode=? AND action='CLOSE' "
                        "AND (reason LIKE 'stop breached%' OR reason LIKE 'emergency stop%') "
                        "AND strategy_key NOT LIKE 'intraday:%' GROUP BY symbol",
                        (mode,)).fetchall()
    return {sym for sym, at in rows if _sessions_held(conn, at) <= n}


def _is_production(conn) -> bool:
    """True when `conn` is the configured market database (the one the live trader uses)."""
    try:
        import os
        from universe import load_config
        want = os.path.realpath(load_config()["database"]["market_data_path"])
        main = [r[2] for r in conn.execute("PRAGMA database_list") if r[1] == "main"]
        return bool(main and main[0]) and os.path.realpath(main[0]) == want
    except Exception:                                        # noqa: BLE001
        return False


def _flag_unknown(conn, extras: dict, days: int = 7, send=None) -> list:
    """Shares the account holds that no slot bought: tolerated (they may be placed by hand), but never silently. Each
    symbol is reported once per `days` days (system_events kind 'unknown_holding' + Telegram/desktop). A lost order
    (the CDNS buy the 12-04 crash left SUBMITTED, had it filled) or a position the log stopped tracking would otherwise
    sit unmanaged with no stop, like SSO/SPY from 11-30 to 12-07. Never raises; returns the symbols reported."""
    if not _has_table(conn, "system_events"):
        return []
    since = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    seen = {r[0] for r in conn.execute("SELECT detail FROM system_events WHERE kind='unknown_holding' AND at >= ?",
                                       (since,)).fetchall()}
    new = [sym for sym in sorted(extras) if not any(f'"{sym}"' in d for d in seen)]
    if not new:
        return []
    text = ("Robinhood holds shares no slot bought: "
            + ", ".join(f"{sym} {extras[sym]:.6f}" for sym in new)
            + ". If you did not buy them by hand, the bot lost track of an order: they have no stop. "
              "Sell them in the app or tell Claude.")
    try:
        for sym in new:
            conn.execute("INSERT INTO system_events (at, kind, detail, severity) VALUES (?,?,?,?)",
                         (_now(), "unknown_holding", json.dumps({"symbol": sym, "quantity": extras[sym]}), "warning"))
        conn.commit()
        log.warning(text)
        if send is None and _is_production(conn):      # tests use other databases and must never message the owner
            import notify
            send = lambda body: notify.notify("Stockbot2000: shares no slot bought", body)   # noqa: E731
        if send is not None:
            send(text)
    except Exception as e:                                   # noqa: BLE001 — an alert must never stop trading
        log.warning(f"unknown-holding alert failed: {type(e).__name__}: {e}")
    return new


def _in_flight(conn, mode: str, recent_min: float = 3, pending_min: float = 15) -> set:
    """Symbols with an order in this mode sent in the last `recent_min` minutes, or still not final (APPROVED,
    SUBMITTED, PARTIALLY_FILLED, UNKNOWN) and sent in the last `pending_min`. Between the broker's fill and the slot
    log's record the two disagree for a few seconds: on 10-28 the Runner's RWM sale was sent at 18:34:00 and confirmed
    at 18:34:06, and this pass reconciled at 18:34:05 and halted trading. The bounds keep an order that never resolves
    (CDNS, left SUBMITTED by the 12-04 crash) from hiding its symbol for good."""
    if not _has_table(conn, "orders"):
        return set()
    now = datetime.now(timezone.utc)
    recent = (now - timedelta(minutes=recent_min)).isoformat()
    pending = (now - timedelta(minutes=pending_min)).isoformat()
    return {r[0] for r in conn.execute(
        "SELECT DISTINCT symbol FROM orders WHERE mode=? AND (created_at >= ? OR (created_at >= ? AND state NOT IN "
        "('FILLED','CANCELLED','REJECTED','FAILED')))", (mode, recent, pending)).fetchall()}


def _session(conn) -> str:
    return datetime.now(qt.NY).date().isoformat()


def _ny_now() -> datetime:
    return datetime.now(qt.NY)


def entry_wait(cfg: dict, now: datetime | None = None) -> str | None:
    """Stage AD2.5 (pre-registered entry-timing experiment, OFF unless slots.entry_timing.experiment is true): on
    sessions whose ordinal day is even, medium-term ENTRIES wait until `delay_until` New York time; odd sessions buy at
    the open as before. Exits and stops are never delayed. Returns the reason to wait, or None."""
    et = ((cfg or {}).get("slots") or {}).get("entry_timing") or {}
    ny = now or _ny_now()
    until = str(et.get("delay_until", "10:00"))
    if et.get("delay_all") and ny.strftime("%H:%M") < until:
        # entry_time_v1 PASS (market review 2026-12-23 #7): live buys at ~09:35 filled 0.74% above the 10:00 price on
        # average (142 buys, 37 days, t 7.2); sells at the open did better than at 10:00, so only entries wait.
        return f"entries wait until {until} ET (entry_time_v1)"
    if not et.get("experiment"):
        return None
    if ny.date().toordinal() % 2 == 0 and ny.strftime("%H:%M") < until:
        return f"entry-timing experiment: entries wait until {until} ET on even sessions"
    return None


def _sessions_held(conn, entry_at: str) -> int:
    return int(conn.execute("SELECT COUNT(DISTINCT date) FROM prices WHERE ticker='SPY' AND date >= ?",
                            (entry_at[:10],)).fetchone()[0] or 0)


def _atr(conn, symbol: str) -> float | None:
    r = conn.execute("SELECT atr_14 FROM features WHERE ticker=? AND atr_14 IS NOT NULL "
                     "ORDER BY date DESC LIMIT 1", (symbol,)).fetchone()
    return float(r[0]) if r and r[0] else None


def _halt_problem(conn, e: Exception) -> None:
    """Tell the owner a live run failed. An expired sign-in is reported at once; anything else when the run before it
    failed too, because a single dropped connection (11-05) is over five minutes later."""
    import notify
    if type(e).__name__ == "NeedsLogin":
        notify.problem("sign-in", notify.SIGN_IN)
        return
    last = conn.execute("SELECT outcome FROM trader_runs WHERE mode='LIVE' ORDER BY id DESC LIMIT 1").fetchone()
    if last and last[0] == "halted":
        notify.problem("live halted", f"Live trading is stopped: {type(e).__name__}: {str(e)[:200]}")


def _heartbeat(conn, mode: str, outcome: str, **kw) -> None:
    """Record this run for the Control Center. Never raises: a failed heartbeat
    must not be able to stop, delay or alter a trade."""
    try:
        conn.execute("INSERT INTO trader_runs (at, mode, pass, outcome, actions, positions, reconciled, diffs, "
                     "cash, equity, unsettled, error) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                     (datetime.now(timezone.utc).isoformat(), mode, kw.get("pass_"), outcome, kw.get("actions"),
                      kw.get("positions"), kw.get("reconciled"), kw.get("diffs"), kw.get("cash"),
                      kw.get("equity"), kw.get("unsettled"), kw.get("error")))
        conn.commit()
    except Exception as e:                                   # noqa: BLE001
        log.warning(f"heartbeat not recorded: {type(e).__name__}: {e}")
    if mode == "LIVE" and kw.get("equity"):
        # Owner's drawdown notice / review messages. Like the heartbeat, it can never stop or alter a trade.
        try:
            import drawdown_tiers
            import notify
            drawdown_tiers.alert_if_new(conn, risk_engine.load_limits(), notify.notify, equity=float(kw["equity"]))
        except Exception as e:                               # noqa: BLE001
            log.warning(f"drawdown tier alert not sent: {type(e).__name__}: {e}")


class LiveNotWired(RuntimeError):
    """LIVE was requested but no real broker connection is configured."""


def _build(conn, cfg, mode: str, provider):
    limits = risk_engine.load_limits()
    if mode == "LIVE":
        # The simulated ledger broker must never stand in for the account: a
        # LIVE run against it would record simulated fills as live trades. LIVE
        # needs the owner's arming (execution_mode) AND a configured account.
        account = (limits.get("robinhood") or {}).get("account_number")
        if str(limits.get("execution_mode", "SIMULATION")).upper() != "LIVE" or not account:
            raise LiveNotWired("LIVE needs execution_mode: LIVE and robinhood.account_number in "
                               "config/risk.yaml")
        import robinhood_live
        broker = robinhood_live.LiveBroker(conn, account, provider=provider)
        engine = ex.ExecutionEngine(conn, broker, risk_engine.RiskEngine(limits), mode=mode,
                                    session=_session(conn))
        return broker, engine
    broker = bk.LedgerSimulatedBroker(conn, capital=slots.total_capital(conn, cfg),
                                      mode=mode, quote_provider=provider)
    engine = ex.ExecutionEngine(conn, broker, risk_engine.RiskEngine(limits), mode=mode,
                                session=_session(conn))
    return broker, engine


def _pair_signals(conn, cfg, g: dict) -> tuple:
    """
    A pair fund's slot: the one candidate is the ETF the fund holds from the
    next open (pair_funds.next_leg), and the other leg is the strategy exit, so
    a slot holding the old leg sells it when the fund switches. The same
    (candidates, exits) shape paper_trading._genome_signals returns.
    """
    import pandas as pd
    import pair_funds
    nl = pair_funds.next_leg(conn, cfg, g["pair"])
    if not nl:
        return pd.DataFrame({"ticker": []}), set()
    if nl["leg"] == pair_funds.CASH:                         # a metal-or-cash fund (metals.py) out of its metal
        return pd.DataFrame({"ticker": []}), {nl["bull"]}
    if nl["leg"] == nl["bear"] and g["pair"] in (((cfg or {}).get("slots") or {}).get("pair_cash_when_down") or []):
        # ghm_cash_v1 PASS (owner 2026-12-23): in the down state the slot holds cash, not the inverse ETF; both legs
        # are exits, so a held bull leg is sold and nothing is bought.
        return pd.DataFrame({"ticker": []}), {nl["bull"], nl["bear"]}
    return pd.DataFrame({"ticker": [nl["leg"]]}), {nl["bull"], nl["bear"]} - {nl["leg"]}


class _NotHeldBy:
    """An exit set meaning "every symbol EXCEPT these": `sym in exits` is True
    when the fund no longer holds sym. monitor() only ever tests membership."""

    def __init__(self, held):
        self.held = set(held)

    def __contains__(self, sym) -> bool:
        return sym not in self.held


def _value_signals(conn, g: dict) -> tuple:
    """
    A Value Fund slot (owner's option C): candidates are the fund's current
    holdings, top-ranked first; the strategy exit fires when the fund no
    longer holds the slot's stock (sold at a quarterly review).
    """
    import pandas as pd
    import value_fund
    held = value_fund.ranked_holdings(conn, g["value"])
    return pd.DataFrame({"ticker": held}), _NotHeldBy(held)


def _conviction_fund_signals(conn, g: dict) -> tuple:
    """A conviction fund's slot (the factor basket): candidates are the paper fund's current holdings, newest first; the
    strategy exit fires when the fund no longer holds the slot's stock (sold at its monthly review)."""
    import pandas as pd
    held = [r[0] for r in conn.execute("SELECT ticker FROM paper_positions WHERE run_id=? ORDER BY entry_date DESC, "
                                       "ticker", (g["conviction"],))]
    return pd.DataFrame({"ticker": held}), _NotHeldBy(held)


def _rotation_signals(conn, g: dict) -> tuple:
    """An ETF rotation slot (rotation.py): candidates are the fund's current holdings, best
    first; the strategy exit fires when the fund no longer holds the slot's ETF."""
    import pandas as pd
    import rotation
    held = rotation.current(conn, g["rotation"])["holdings"]
    return pd.DataFrame({"ticker": held}), _NotHeldBy(held)


def _record_trade(conn, mode, slot, holder, symbol, action, res, reason, plan=None, atr=None):
    o = res.get("order")
    if res.get("status") not in ("filled", "partially_filled") or not o or not o.filled_quantity:
        return False
    conn.execute("INSERT INTO slot_trades (at, mode, slot_id, strategy_key, version, symbol, action, "
                 "quantity, price, atr, stop_plan, reason, signal_id) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                 (_now(), mode, slot, holder["strategy_key"], holder["version"], symbol, action,
                  float(o.filled_quantity), float(o.avg_fill_price), atr,
                  json.dumps(plan) if plan is not None else None, reason, res["signal_id"]))
    conn.commit()
    if mode == "LIVE":
        try:
            import notify
            notify.notify("Stockbot2000 LIVE fill", f"slot {slot} {action} {symbol}: "
                          f"{float(o.filled_quantity):.6f} @ ${float(o.avg_fill_price):.2f} — {reason}")
        except Exception as e:                               # noqa: BLE001
            log.warning(f"fill alert failed: {type(e).__name__}")
    return True


def resolve_pending(conn, cfg, broker, mode: str) -> list:
    """
    Orders from an earlier run that were not final (SUBMITTING / SUBMITTED /
    PARTIALLY_FILLED / UNKNOWN): ask the broker what happened — never resubmit — and
    record a fill in the slot log. Restart recovery for a real account. An order with
    no broker id is looked up (broker.find_order); one the broker never received is
    CANCELLED once its session is over.
    """
    done = []
    rows = conn.execute(
        "SELECT o.client_order_id, o.broker_order_id, o.side, o.symbol, o.state, s.strategy, o.created_at, "
        "o.notional, o.quantity, o.session "
        "FROM orders o JOIN signals s ON s.signal_id = o.signal_id WHERE o.mode=? "
        "AND o.state IN ('SUBMITTING','SUBMITTED','PARTIALLY_FILLED','UNKNOWN') AND s.strategy LIKE 'slot%'",
        (mode,)).fetchall()
    for cid, boid, side, symbol, state, strategy, created, notional, qty, session in rows:
        try:
            if boid:
                rec = broker.get_order(boid)
            else:
                # no broker id (a reply without one, or a crash mid-placement): look it up by symbol, side, amount and
                # time (team review 2026-12-16, P1.5; CDNS sat SUBMITTED with no id from 12-04)
                rec = broker.find_order(symbol, side, created, notional=notional if side == "BUY" else None,
                                        quantity=qty if side == "SELL" else None)
        except Exception as e:                               # noqa: BLE001
            log.warning(f"pending {cid}: {type(e).__name__}: {e}")
            continue
        if rec and rec.get("not_found"):
            if session and str(session) < _session(conn):
                # its session is over and the broker holds no such order: it never reached the market
                conn.execute("UPDATE orders SET state=?, note=? WHERE client_order_id=?",
                             (bk.CANCELLED, f"never reached the broker (no matching order; resolved "
                                            f"{datetime.now(timezone.utc).isoformat(timespec='seconds')})", cid))
                conn.commit()
                log.info(f"pending {cid} ({symbol} {side}): no such order at the broker -> CANCELLED")
            continue
        if not rec or not rec.get("state") or (rec["state"] == state and boid):
            continue
        conn.execute("UPDATE orders SET state=?, filled_quantity=?, avg_fill_price=?, "
                     "broker_order_id=COALESCE(broker_order_id, ?) WHERE client_order_id=?",
                     (rec["state"], rec.get("filled_quantity") or 0, rec.get("avg_fill_price"),
                      rec.get("broker_order_id"), cid))
        conn.commit()
        if rec["state"] == bk.FILLED and rec.get("filled_quantity") and rec.get("avg_fill_price"):
            slot_s, key = strategy.split(":", 1)
            slot = int(slot_s.replace("slot", ""))
            ver = (conn.execute("SELECT version FROM slot_assignments WHERE strategy_key=? ORDER BY id DESC "
                                "LIMIT 1", (key,)).fetchone() or [1])[0]
            o = bk.Order(signal_id=cid, symbol=symbol, side=side)
            o.filled_quantity, o.avg_fill_price = rec["filled_quantity"], rec["avg_fill_price"]
            plan = _entry_plan(conn, slots.genome_for(conn, key, ver), symbol) if side == "BUY" else None
            _record_trade(conn, mode, slot, {"strategy_key": key, "version": ver}, symbol,
                          "OPEN" if side == "BUY" else "CLOSE", {"status": "filled", "order": o, "signal_id": cid},
                          "resolved after submission", plan=plan, atr=_atr(conn, symbol) if side == "BUY" else None)
            done.append((cid, symbol, side))
    return done


def _entry_plan(conn, g, symbol: str, row: dict | None = None) -> list:
    """stop_plans.at_entry with the stock's values at entry. `row` is the candidate row the
    entry rule fired on; an order resolved later (no row) reads the column from the newest
    panel row for the symbol — the same attach the backtest and paper engine use."""
    col = ((g or {}).get("risk") or {}).get("stop_pct_col")
    if col and (row is None or col not in row):
        try:
            import pandas as pd
            import storage
            d = conn.execute("SELECT MAX(date) FROM prices WHERE ticker=?", (symbol,)).fetchone()[0]
            one = storage.attach_fundamentals(conn, pd.DataFrame({"ticker": [symbol], "date": [d]}))
            row = {col: one[col].iloc[0]} if col in one.columns else None
        except Exception as e:                               # noqa: BLE001 — genome stops still apply
            log.warning(f"{symbol}: {col} unavailable at entry ({type(e).__name__}); genome stops only")
            row = None
    return stop_plans.at_entry(g, row)


def _exit(conn, engine, mode, slot, pos, reason, reconciled, results):
    # SELL the slot's shares, not CLOSE: a CLOSE sells everything held in the
    # symbol, which in a real account can include shares this system never bought.
    sig = sg.Signal(symbol=pos["symbol"], action="SELL", strategy=f"slot{slot}:{pos['strategy_key']}",
                    reason=reason, quantity=float(pos["quantity"]), session=engine.session)
    res = engine.execute(sig, reconciled=reconciled)
    _record_trade(conn, mode, slot, pos, pos["symbol"], "CLOSE", res, reason)
    results.append({"slot": slot, "action": "CLOSE", "symbol": pos["symbol"], "reason": reason,
                    "status": res["status"], "why": res.get("reasons")})


def _widen(plan: list, pos, cfg) -> list:
    """
    The owner's wider stops (2026-12-07, `slots.wide_stop`): every ATR stop is lifted to at least `atr_multiple` x ATR
    below the entry, for a strategy in scope. Applied when the stop is checked, so positions already open widen too;
    the stored plan stays as recorded. Never tightens a stop and never touches another rule (a fixed or trailing stop
    still applies, and the tightest stop still wins).
    """
    sc = (cfg or {}).get("slots") or {}
    # A width that passed a registered test for this exact strategy version (`slots.stop_overrides`, owner 2026-12-12)
    # applies to every slot, owner slots included, and to positions already open; like wide_stop it never tightens.
    ov = (sc.get("stop_overrides") or {}).get(f"{pos.get('strategy_key')}@v{pos.get('version')}")
    if ov:
        plan = [dict(r, atr_multiple=max(float(r["atr_multiple"]), float(ov))) if r.get("type") == "atr" else r
                for r in plan]
    w = sc.get("wide_stop") or {}
    mult = w.get("atr_multiple")
    if not mult:
        return plan
    if w.get("skip_pinned") and pos.get("slot_id") is not None and int(pos["slot_id"]) in slots.owner_slots(cfg):
        return plan                          # an owner-pinned slot keeps the stops its strategy was tested with
    if w.get("scope", "tested") != "all" and f"{pos['strategy_key']}@v{pos['version']}" not in set(w.get("tested") or []):
        return plan
    return [dict(r, atr_multiple=max(float(r["atr_multiple"]), float(mult))) if r.get("type") == "atr" else r
            for r in plan]


def _plan_now(conn, pos, cfg=None) -> list:
    """
    The position's stored plan, plus the take-profit its strategy version
    carries if the stored plan lacks it, with the wider ATR stop applied
    (`_widen`). Plans recorded before 2026-09-24 were built by a from_genome
    that dropped take_profit_pct; the version is the same (monitor checks it),
    so the gene is the one that was tested.
    """
    plan = _widen(list(pos["stop_plan"] or []), pos, cfg)
    if any(r.get("type") == "take_profit" for r in plan):
        return plan
    try:
        g = slots.genome_for(conn, pos["strategy_key"], pos["version"])
    except Exception as e:                                   # noqa: BLE001 — never block the stop check
        log.warning(f"take-profit lookup failed for {pos['strategy_key']}: {type(e).__name__}: {e}")
        return plan
    return plan + [r for r in stop_plans.from_genome(g) if r["type"] == "take_profit"]


def _last_close(conn, symbol: str, entry_at: str) -> tuple:
    """(close, highest high since entry, date) of the newest stored session on or after the entry session; (None, None,
    None) before the entry session's bar is stored (the nightly run stores each session's bar)."""
    d0 = datetime.fromisoformat(entry_at).astimezone(qt.NY).date().isoformat()
    r = conn.execute("SELECT date, close FROM prices WHERE ticker=? AND date >= ? AND close > 0 ORDER BY date DESC LIMIT 1",
                     (symbol, d0)).fetchone()
    if not r:
        return None, None, None
    h = conn.execute("SELECT MAX(high) FROM prices WHERE ticker=? AND date >= ?", (symbol, d0)).fetchone()[0]
    return float(r[1]), float(h or r[1]), r[0]


def _expected_close(conn) -> str:
    """The newest daily close the database should hold now: the session before today (New York). The daily run stores a
    session's bar the next morning, so today's own close is never expected while the trader runs."""
    import trading_calendar as tc
    return str(tc.prev_session(datetime.now(qt.NY).date()))[:10]


def _verdict(conn, cfg, slot, pos, price, high, strategy_exit: bool) -> dict:
    """Should this position be exited now? Ordinary slots: on the live quote (checked every 5 minutes). Owner slots with
    slots.close_basis_exits (owner 2026-12-09, "fix this"): stops, take-profits and time limits are judged on the latest
    stored DAILY CLOSE, as the paper record that earned the slot judges them, so an exit decided on a close is sold at
    the next open and a midday dip or spike decides nothing. One safety net stays on the live price: a fall of
    slots.emergency_stop_multiple times the stop distance below the entry sells at once."""
    plan = _plan_now(conn, pos, cfg)
    entry, atr = float(pos["price"]), pos["atr"]
    sessions = _sessions_held(conn, pos["at"])
    sc = (cfg or {}).get("slots") or {}
    if not (sc.get("close_basis_exits") and int(slot) in slots.owner_slots(cfg)):
        return stop_plans.check(plan, {"entry_price": entry, "atr": atr, "high_since_entry": high}, price, sessions,
                                strategy_exit=strategy_exit)
    c_px, c_high, c_date = _last_close(conn, pos["symbol"], pos["at"])
    if c_px is not None and price is not None and c_date < _expected_close(conn):
        # The stored close is older than the last completed session (a failed or partial top-up, as on 12-16): judging
        # on it would hold a position the market has already taken through its stop. Judge on the live price instead
        # (team review 2026-12-16, P1.6).
        v = stop_plans.check(plan, {"entry_price": entry, "atr": atr, "high_since_entry": high}, price, sessions,
                             strategy_exit=strategy_exit)
        return {**v, "reason": f"{v['reason']} (stored close {c_date} is stale: live price)"} if v["exit"] else v
    if c_px is not None:
        v = stop_plans.check(plan, {"entry_price": entry, "atr": atr, "high_since_entry": c_high}, c_px, sessions,
                             strategy_exit=strategy_exit)
        if v["exit"] and v["kind"] in ("stop", "take_profit", "time"):
            v = {**v, "reason": f"{v['reason']} (on the {c_date} close)"}
    else:
        v = {"exit": False, "reason": "within plan (no close since entry yet)", "kind": None,
             "stop_price": stop_plans.stop_price(plan, entry, atr, entry)}
    mult = float(sc.get("emergency_stop_multiple") or 0)
    if not v["exit"] and mult and price is not None and v.get("stop_price"):
        floor = entry - mult * (entry - float(v["stop_price"]))
        if price <= floor:
            v = {"exit": True, "kind": "stop", "stop_price": v["stop_price"],
                 "reason": f"emergency stop: {price:.4f} <= {floor:.4f} ({mult:g}x the stop distance, intraday)"}
    return v


def monitor(conn, cfg, mode: str, provider, results=None, strategy_exits=None) -> list:
    """Stops only (I6). Risk exits outrank any strategy HOLD (§17)."""
    init(conn)
    results = [] if results is None else results
    import killswitch as ks
    why = ks.global_engaged()
    if why:
        return results + emergency(conn, cfg, mode, provider, why)
    broker, engine = _build(conn, cfg, mode, provider)
    if mode == "LIVE":
        resolve_pending(conn, cfg, broker, mode)
        split_adjust(conn, broker, mode, cfg)            # before any stop is checked against post-split quotes
    ok, diffs = reconcile(conn, broker, mode, cfg)
    if not ok:
        log.error(f"reconciliation failed, trading halts: {diffs}")
    held = slots.current(conn, cfg)
    # Stage AQ (owner directive 2026-12-26): with slots.run_off a position outlives its slot's change of strategy and
    # leaves by its own stop, limit or exit. Selling on every change cost more than any strategy in October (17 of 23
    # exits, -3.30% each).
    run_off = bool(slots.settings(cfg).get("run_off"))
    for slot, pos in _monitor_positions(conn, cfg, mode):
        holder = held.get(slot)
        if str(pos["strategy_key"]).startswith("intraday:"):
            # An Intraday Momentum Runner position is managed by intraday_runner.py (stops, flatten, exits), never by
            # this 5-minute pass. This is only the backstop: if one is still open at 15:55 New York time the runner
            # has failed, and it is closed here so an intraday trade can never become a multiday holding. One opened
            # on an earlier session (an order filled at the next open, or a missed sweep) is closed at once.
            opened = datetime.fromisoformat(pos["at"]).astimezone(qt.NY).date().isoformat()
            if opened < _session(conn):
                _exit(conn, engine, mode, slot, pos, f"intraday position held past its session ({opened})", ok, results)
            elif datetime.now(qt.NY).strftime("%H%M") >= "1555":
                _exit(conn, engine, mode, slot, pos, "intraday safety sweep at 15:55 ET", ok, results)
            continue
        if (holder is None or not _belongs(pos, holder)) and not run_off:
            _exit(conn, engine, mode, slot, pos, "slot released or reassigned", ok, results)
            continue
        q = provider.get(pos["symbol"])
        price = q["price"] if q else None
        high = max(pos["high_since_entry"], float((q or {}).get("high") or 0), price or 0)
        v = _verdict(conn, cfg, slot, pos, price, high,
                     pos["symbol"] in (strategy_exits or {}).get((slot, pos["strategy_key"]),
                                                                 (strategy_exits or {}).get(slot, set())))
        conn.execute("INSERT INTO slot_marks (at, mode, slot_id, symbol, price, high, stop, verdict) "
                     "VALUES (?,?,?,?,?,?,?,?)", (_now(), mode, slot, pos["symbol"], price, high,
                                                  v["stop_price"], v["reason"]))
        conn.commit()
        if price is None:
            # No live quote: cannot judge the stop, and cannot fill honestly
            # either. Logged; the next poll tries again.
            results.append({"slot": slot, "action": "HOLD", "symbol": pos["symbol"],
                            "reason": "no live quote", "status": "skipped"})
            continue
        if v["exit"]:
            _exit(conn, engine, mode, slot, pos, v["reason"], ok, results)
    return results


def emergency(conn, cfg, mode: str, provider, why: str) -> list:
    """
    The global switch is on (§25): no new orders; cancel what is still open;
    under the flatten policy, close every slot position; alert the user once
    per session. Promotions are frozen in slots.py and factory_pipeline.py.
    """
    import killswitch as ks
    results = []
    broker, engine = _build(conn, cfg, mode, provider)
    for (cid, boid) in conn.execute(
            "SELECT client_order_id, broker_order_id FROM orders WHERE mode=? AND state NOT IN "
            "('FILLED','CANCELLED','REJECTED','FAILED')", (mode,)).fetchall():
        try:
            done = broker.cancel_order(boid or cid)
        except Exception as e:                               # noqa: BLE001
            done = False
            log.error(f"cancel {cid} failed: {type(e).__name__}")
        results.append({"slot": "-", "action": "CANCEL", "symbol": cid, "reason": why,
                        "status": "cancelled" if done else "cancel_failed"})
    if ks.emergency_policy(risk_engine.load_limits()) == "flatten":
        for slot, pos in _positions(conn, cfg, mode):
            sig = sg.Signal(symbol=pos["symbol"], action="CLOSE", strategy=f"slot{slot}:EMERGENCY",
                            reason=f"emergency policy: {why}", quantity=float(pos["quantity"]),
                            session=engine.session)
            res = engine.execute(sig, reconciled=None)
            _record_trade(conn, mode, slot, pos, pos["symbol"], "CLOSE", res, sig.reason)
            results.append({"slot": slot, "action": "CLOSE", "symbol": pos["symbol"],
                            "reason": sig.reason, "status": res["status"], "why": res.get("reasons")})
    # Events are stamped in UTC; the session is a New York date. Compare in New
    # York time, or every alert after 20:00 ET lands on "tomorrow" and repeats.
    day = _session(conn)
    seen = any(datetime.fromisoformat(r[0]).astimezone(qt.NY).date().isoformat() == day
               for r in conn.execute("SELECT at FROM system_events WHERE kind='emergency_alert' "
                                     "ORDER BY at DESC LIMIT 20"))
    if not seen:
        ks.record_event(conn, "emergency_alert", why, "critical")
    import notify
    notify.problem("kill switch", f"The kill switch is on ({why}). Trading is stopped" + (
        " and every position is being sold." if ks.emergency_policy(risk_engine.load_limits()) == "flatten" else "."))
    return results


def net_exits(exits: set, cands, slot=None) -> set:
    """
    A strategy exit on a name the same strategy's entry rule still fires on is
    not an exit: the paper engine sells it and buys it straight back the same
    day, so on net the position is held. Live cannot do that round trip — the
    sale's cash is unsettled (limited_margin, T+1) and the rebuy is refused —
    so selling would only pay the spread and leave the slot in cash until
    settlement. Found 2026-09-25: four exit rules that are true on most of the
    market (e.g. "200-day average 3 days ago > $6.08", 97% of names) sold every
    slot at the first run and the rebuys were refused. Stops, take-profit and
    the time limit are unaffected.
    """
    fired = {str(t) for t in cands["ticker"]} if cands is not None and len(cands) else set()
    kept = set(exits) - fired
    held_on = set(exits) & fired
    if held_on:
        log.info(f"slot {slot}: strategy exit suppressed on {len(held_on)} name(s) its entry rule still "
                 f"fires on (sell-and-rebuy is a hold)")
    return kept


def _belongs(pos: dict, holder: dict) -> bool:
    """The position is the slot holder's own, or a stand-in bought for this holder
    (its OPEN reason names it). A stand-in's position stays until its own stop or exit;
    2026-09-28 the first two were sold three minutes after purchase as "reassigned"."""
    if (holder["strategy_key"], holder["version"]) == (pos["strategy_key"], pos["version"]):
        return True
    return f"(stand-in for {holder['strategy_key']})" in str(pos.get("reason") or "")


def _account_level(reasons) -> bool:
    """A refusal about the account (its cash, its daily orders, its number of positions), not the stock: no other
    candidate can pass it."""
    text = " ".join(str(r) for r in (reasons or [])).lower()
    return any(x in text for x in ("settled", "buying power", "insufficient", "minimum worth trading",
                                   "daily order cap reached", "positions open, at the cap"))


def _signals(conn, cfg, g: dict, slot=None) -> tuple:
    """(candidates, exits) for one strategy genome, by slot kind."""
    import paper_trading as pt
    if g.get("pair"):
        return _pair_signals(conn, cfg, g)
    if g.get("value"):
        return _value_signals(conn, g)
    if g.get("rotation"):
        return _rotation_signals(conn, g)
    if g.get("conviction"):
        return _conviction_fund_signals(conn, g)
    cands, exits = pt._genome_signals(conn, cfg, g)
    return cands, net_exits(exits, cands, slot)


def may_stand_in(cfg: dict | None, slot: int) -> bool:
    """Whether another strategy may spend this slot's idle money: always in a slot the ranking runs; in the owner's
    slots (pinned, rotation) only with slots.fill_idle (owner directive 2026-12-26: "I do not want sitting in cash")."""
    return slot not in slots.owner_slots(cfg) or bool(slots.settings(cfg or {}).get("fill_idle"))


def _standin(conn, cfg, held: dict, taken: set, slot: int, mode: str, used: set | None = None, cache: dict | None = None):
    """(buyer, candidates, genome, picks) from the first recorded stand-in (slots.standins)
    not holding a slot that has a buy signal on a name no slot holds; None if none has. With slots.fill_idle the
    list is the contenders', a strategy with positions of its own may buy again, and at most slots.standin_tries of
    them are looked at; `cache` keeps their signals for the other slots of the same pass."""
    st = slots.settings(cfg or {})
    fill = bool(st.get("fill_idle"))
    in_slots = {(h["strategy_key"], h["version"]) for h in held.values() if h}
    if not fill:
        in_slots |= {(p["strategy_key"], p["version"]) for p in open_positions(conn, mode).values()}
    in_slots |= set(used or ())
    cache, tried = {} if cache is None else cache, 0
    # Names already bought today in this mode: the same decision re-sent is suppressed as a
    # duplicate, so a stand-in whose only candidates are those has nothing to buy (09-28: JBL).
    bought_today = {r[0] for r in conn.execute(
        "SELECT DISTINCT symbol FROM orders WHERE mode=? AND session=? AND side='BUY'",
        (mode, _session(conn))).fetchall()} if _has_table(conn, "orders") else set()
    for key, ver in slots.standins(conn, cfg):
        if (key, ver) in in_slots:
            continue
        if fill and tried >= int(st.get("standin_tries") or 15):
            break
        if (key, ver) not in cache:
            g = slots.genome_for(conn, key, ver)
            if not g or g.get("crypto") or g.get("pair") or g.get("value") or g.get("conviction"):
                continue
            try:
                cache[(key, ver)] = (g, _signals(conn, cfg, g, slot)[0])
            except Exception as e:                           # noqa: BLE001 — try the next stand-in
                log.warning(f"stand-in {key}: {type(e).__name__}: {e}")
                continue
        g, cands = cache[(key, ver)]
        tried += 1
        picks = [str(t) for t in cands["ticker"]
                 if str(t) not in taken and str(t) not in bought_today][:MAX_TRIES] if len(cands) else []
        if picks:
            return {"strategy_key": key, "version": ver}, cands, g, picks
    return None


def _has_table(conn, name: str) -> bool:
    return conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone() is not None


def data_not_ready(conn, cfg, mode: str) -> str | None:
    """Why new entries must wait for data, or None: with freshness.gate_entries on (production), today's freshness check
    (freshness.ready_today) has not run or failed. Alerts once per session in LIVE."""
    if not ((cfg or {}).get("freshness") or {}).get("gate_entries"):
        return None
    import freshness
    import notify
    ok, why = freshness.ready_today(conn)
    if ok:
        return None
    msg = f"no new entries: {why}"
    try:
        import killswitch as ks
        ks.init(conn)
        key = f"{_session(conn)}:{mode}:stale"
        if not conn.execute("SELECT 1 FROM system_events WHERE kind='stale_data' AND detail=?", (key,)).fetchone():
            ks.record_event(conn, "stale_data", key, "warning")
            if mode == "LIVE":
                notify.notify("Stockbot2000: no new buys today", f"{msg}. Stops and exits still run.")
    except Exception as e:      # noqa: BLE001 — the alert must never stop the run
        log.warning(f"stale-data alert failed: {type(e).__name__}: {e}")
    return msg


def trade(conn, cfg, mode: str, provider) -> list:
    """At the open: exits, then entries (I8)."""
    init(conn)
    held = slots.current(conn, cfg)
    exits_by_slot, cands_by_slot = {}, {}
    open_now = open_positions(conn, mode)
    bk = basket_cfg(cfg, mode)
    open_list = _positions(conn, cfg, mode) if bk else []
    for slot, h in held.items():
        if h is None:
            continue
        if str(h["strategy_key"]).startswith("intraday:"):
            continue                        # intraday slots trade in intraday_runner.py, never here
        g = slots.genome_for(conn, h["strategy_key"], h["version"])
        if not g or g.get("crypto"):
            continue                        # crypto slots trade in crypto_slot_trader.py
        cands, exits = _signals(conn, cfg, g, slot)
        cands_by_slot[slot] = (cands, g)
        if bk:
            # A basket can hold names bought by the holder and by stand-ins: each exits on the rule of the strategy that
            # bought it (keyed by slot and strategy).
            exits_by_slot[(slot, h["strategy_key"])] = exits
            for ok_, ov in {(p["strategy_key"], p["version"]) for s_, p in open_list if s_ == slot} - {
                    (h["strategy_key"], h["version"])}:
                pg = slots.genome_for(conn, ok_, ov)
                exits_by_slot[(slot, ok_)] = _signals(conn, cfg, pg, slot)[1] if pg and not pg.get("crypto") else set()
            continue
        pos = open_now.get(slot)
        if pos and (pos["strategy_key"], pos["version"]) != (h["strategy_key"], h["version"]):
            # A stand-in's position (or one bought before a reassignment) exits on the rule
            # of the strategy that bought it, never on the new holder's.
            pg = slots.genome_for(conn, pos["strategy_key"], pos["version"])
            exits = _signals(conn, cfg, pg, slot)[1] if pg and not pg.get("crypto") else set()
        exits_by_slot[slot] = exits
    if bk:
        # Positions left behind in a slot that holds nothing now (run_off) still leave on their own strategy's exit.
        for slot, key, ver in {(s_, p["strategy_key"], p["version"]) for s_, p in open_list} - {
                (s_, h["strategy_key"], h["version"]) for s_, h in held.items() if h}:
            if (slot, key) in exits_by_slot or str(key).startswith("intraday:"):
                continue
            pg = slots.genome_for(conn, key, ver)
            exits_by_slot[(slot, key)] = _signals(conn, cfg, pg, slot)[1] if pg and not pg.get("crypto") else set()

    results = monitor(conn, cfg, mode, provider, strategy_exits=exits_by_slot)
    import killswitch as ks
    if ks.global_engaged():
        return results                      # emergency handled in monitor(); no entries
    blocked = [s_ for s_ in cands_by_slot if not entries_allowed(cfg, mode, s_)]
    if blocked:
        # Owner 2026-12-08: no real-money swing buys outside the pinned slots. Stops, time limits, strategy exits,
        # reconciliation and the Runner backstop above all still run; held positions leave by their own rules.
        results.append({"slot": ",".join(str(s_) for s_ in blocked), "action": "NONE", "status": "no_action",
                        "reason": f"medium-term entries are off in {mode} (slots.entry_modes)"})
        cands_by_slot = {s_: v for s_, v in cands_by_slot.items() if s_ not in blocked}
        if not cands_by_slot:
            return results
    wait = entry_wait(cfg)
    if wait:
        results.append({"slot": "-", "action": "NONE", "reason": wait, "status": "waiting"})
        return results                      # the hourly/20-minute entry retry picks it up after the delay
    stale = data_not_ready(conn, cfg, mode)
    if stale:
        # Team review 2026-12-16, P1.6: on 12-16 the top-up stored the newest bar for 318 of ~13,000 tickers, the
        # freshness gate failed, and everything downstream ran on the previous session's data anyway. No new buys
        # until today's check passes; the stops and exits above have already run.
        results.append({"slot": "-", "action": "NONE", "reason": stale, "status": "blocked"})
        return results

    broker, engine = _build(conn, cfg, mode, provider)
    ok, diffs = reconcile(conn, broker, mode, cfg)
    if bk:
        return _basket_entries(conn, cfg, mode, provider, engine, ok, held, cands_by_slot, bk, results)
    positions = open_positions(conn, mode)
    taken = {p["symbol"] for p in positions.values()}
    cooling = _cooling(conn, cfg, mode)
    if cooling:
        log.info(f"re-entry cooldown after a stop: {', '.join(sorted(cooling))}")
    taken |= cooling                        # skipped like a held name, by the holder and by stand-ins
    # Portfolio-level bear-market rule (regime_filter.py): in ON mode, no NEW long entries
    # while SPY is below its 200-day average; SHADOW records what it would block. Held
    # positions are untouched either way — their own stops and exits still apply.
    import regime_filter
    waiting = [s_ for s_, h_ in held.items() if h_ is not None and s_ not in positions and s_ in cands_by_slot]
    rf = regime_filter.check(conn, cfg, slots_waiting=waiting) if waiting else {"block": False}
    no_cash = False
    equity = None                           # read once, at the first candidate
    used_standins = set()
    for slot, h in held.items():
        if h is None or slot in positions or slot not in cands_by_slot:
            continue
        if no_cash:
            results.append({"slot": slot, "action": "NONE", "reason": "no settled cash", "status": "no_action"})
            continue
        if rf.get("block"):
            results.append({"slot": slot, "action": "NONE", "reason": rf["reason"], "status": "blocked"})
            continue
        cands, g = cands_by_slot[slot]
        picks = [str(t) for t in cands["ticker"] if str(t) not in taken][:MAX_TRIES] if len(cands) else []
        buyer = h
        if not picks and may_stand_in(cfg, slot):
            # Owner, 2026-09-28: the slot's own strategy has no buy signal, so the best
            # eligible strategy not in a slot that does fills it (the reassessment's
            # stand-in list). The position belongs to the stand-in: its stop plan and exit
            # rule apply; the holder takes over once that position closes.
            sb = _standin(conn, cfg, held, taken, slot, mode, used_standins)
            if sb:
                buyer, cands, g, picks = sb
                used_standins.add((buyer["strategy_key"], buyer["version"]))
                log.info(f"slot {slot}: {h['strategy_key']} has no signal; stand-in {buyer['strategy_key']}")
        if not picks:
            results.append({"slot": slot, "action": "NONE", "reason": "entry rule fired on nothing new",
                            "status": "no_action"})
            continue
        # A candidate the risk engine rejects (e.g. unknown market cap) or that
        # has no live quote is skipped for the strategy's NEXT candidate, rather
        # than leaving the slot empty for the session.
        for pick in picks:
            if provider.get(pick) is None:
                results.append({"slot": slot, "action": "NONE", "symbol": pick, "reason": "no live quote",
                                "status": "skipped"})
                continue
            equity = equity or _account_value(broker)
            blocked = beta_block(conn, cfg, positions_list(conn, mode), pick, float(h["capital_usd"]), equity)
            if blocked:
                results.append({"slot": slot, "action": "NONE", "symbol": pick, "reason": blocked, "status": "skipped"})
                continue
            why = f"entry rule of {buyer['strategy_key']} v{buyer['version']}" + (
                f" (stand-in for {h['strategy_key']})" if buyer is not h else "")
            sig = sg.Signal(symbol=pick, action="BUY", strategy=f"slot{slot}:{buyer['strategy_key']}",
                            reason=why, notional_value=float(h["capital_usd"]), session=engine.session)
            res = engine.execute(sig, reconciled=ok)
            results.append({"slot": slot, "action": "BUY", "symbol": pick, "reason": sig.reason,
                            "status": res["status"], "why": res.get("reasons")})
            row = cands[cands["ticker"].astype(str) == pick].iloc[0].to_dict() if len(cands) else None
            plan = _entry_plan(conn, g, pick, row)
            if _record_trade(conn, mode, slot, buyer, pick, "OPEN", res, sig.reason, plan=plan,
                             atr=_atr(conn, pick)):
                taken.add(pick)
                break
            if res["status"] == "rejected" and _account_level(res.get("reasons")):
                # Out of settled cash / buying power: every other candidate and slot
                # would be refused the same way, and each try costs broker calls
                # (2026-09-28: 118 calls, throttled with 429, run halted).
                no_cash = True
                break
            if res["status"] not in ("rejected", "duplicate"):
                break                   # halted / failed / shadow: do not keep trying
    return results


RESIZE_BELOW = 0.75


def _rebuy_refused(conn, cfg, engine, ok, mode, slot, h, pos, px: float, floor: float) -> str | None:
    """Why the purchase that follows a resize sale would be refused, else None. Asks what the entry pass and the
    execution engine will ask (regime filter, beta cap, kill switches, order limits, buying power) about the account as
    it will stand after the sale. Sends nothing. Anything unreadable counts as a refusal: the lot is kept."""
    import killswitch as ks
    import regime_filter
    sym, want, sold = pos["symbol"], float(h["capital_usd"]), float(pos["quantity"]) * px
    rf = regime_filter.check(conn, cfg, record=False)
    if rf.get("block"):
        return rf["reason"]
    acct = engine.snapshot()
    if acct is None:
        return "the account could not be read"
    rest = [p for p in positions_list(conn, mode) if (p["slot_id"], p["symbol"]) != (pos["slot_id"], sym)]
    why = beta_block(conn, cfg, rest, sym, want, acct["equity"] or None)
    if why:
        return why
    v = ks.check(conn, acct, engine.risk.L, recent_errors=engine.errors, reconciled=ok)
    if not v.trading_allowed:
        return "; ".join(v.reasons)
    sig = sg.Signal(symbol=sym, action="BUY", strategy=f"slot{slot}:{h['strategy_key']}", reason="resize check",
                    notional_value=want, session=engine.session)
    if ex.already_submitted(conn, sig.signal_id, engine.mode):
        return f"{sym} was already bought for this slot today"
    held = {s_: dict(p) for s_, p in acct["positions"].items()}
    if sym in held:
        left = float(held[sym].get("value") or 0) - sold
        if left > 0.01:                     # shares this slot does not own
            held[sym]["value"] = left
        else:
            held.pop(sym)
    after = {**acct, "positions": held, "buying_power": acct["buying_power"] + sold}
    if after.get("unsettled_proceeds") is not None:
        after["unsettled_proceeds"] = float(after["unsettled_proceeds"]) + sold
    try:
        quote = engine.broker.get_quote(sym)
    except Exception as e:                                   # noqa: BLE001
        return f"no quote for {sym} ({type(e).__name__})"
    rr = engine.risk.validate(sig, after, quote, {n: c + 1 for n, c in engine._counts(sym).items()})    # + the sale
    if not rr.approved:
        return "; ".join(rr.reasons)
    if (rr.sized_notional or 0) < floor:
        return f"only ${rr.sized_notional or 0:.2f} of {sym} could be bought"
    return None


def _resize(conn, cfg, mode, provider, engine, ok, slot, h, mine, k, cands, results) -> str | None:
    """A one-holding owner slot (the Nasdaq slot) whose position is worth under slots.resize_below (0.75) of its capital
    and is still what the slot should hold: sell the lot here, so the entry pass below buys the full capital in one new
    lot (market review 2026-12-23 #5: slot 1 raised to $25 while holding $13 of QQQ). Same pass, same price: the cost is
    the spread. Sells only if the purchase would go through (`_rebuy_refused`): on 2026-12-24 the lot was sold, the beta
    cap refused the new one, and the slot sat in cash. Returns the symbol sold, or None."""
    if k != 1 or len(mine) != 1 or int(slot) not in slots.owner_slots(cfg) or not ok:
        return None
    pos = mine[0]
    if (pos.get("strategy_key"), pos.get("version")) != (h["strategy_key"], h["version"]):
        return None                              # another strategy's position, kept until its own exit
    if str(pos["symbol"]) not in {str(t) for t in cands["ticker"]} if len(cands) else True:
        return None
    px = provider.get(pos["symbol"])
    px = float(px.get("price") if isinstance(px, dict) else px) if px else None
    below = float(((cfg or {}).get("slots") or {}).get("resize_below") or RESIZE_BELOW)
    if not px or float(pos["quantity"]) * px >= below * float(h["capital_usd"]):
        return None
    why = _rebuy_refused(conn, cfg, engine, ok, mode, slot, h, pos, px, below * float(h["capital_usd"]))
    if why:
        results.append({"slot": slot, "action": "NONE", "symbol": pos["symbol"], "status": "skipped",
                        "reason": f"kept, not resized to ${float(h['capital_usd']):.2f}: {why}"})
        return None
    before = len(results)
    _exit(conn, engine, mode, slot, pos, f"resize to the slot's ${float(h['capital_usd']):.2f}", ok, results)
    return pos["symbol"] if results[before:] and results[-1].get("status") in ("filled", "partially_filled") else None


def _slot_k(bk: dict, g: dict | None) -> int:
    """Names a slot's basket holds: the strategy's own k (the factor basket: its fund's 10, as tested), else slots.basket.k."""
    return int((g or {}).get("k") or bk["k"])


def _names_short(cfg, bk: dict, capital: float, k: int, mine: list) -> int:
    """How many more names a slot should buy. The original rule counts names: k less those it holds. With
    slots.fill_idle the money decides: unspent capital over the size of one name, so names left by the slot's last
    strategy use up its money, and a slot whose capital has grown buys more names than k."""
    if not slots.settings(cfg or {}).get("fill_idle"):
        return max(0, k - len(mine))
    per = _per_name(cfg, bk, capital, k)
    left = capital - sum(float(p["quantity"]) * float(p["price"]) for p in mine)
    return 0 if left < max(bk["min_dollars"], per / 2) else max(1, int(left / per + 0.5))


def _per_name(cfg, bk: dict, capital: float, k: int) -> float:
    """One name's share of a slot: capital / k. With slots.fill_idle never under 1.2x the broker's minimum: a small slot
    then holds fewer names instead of none."""
    per = capital / k
    return max(per, 1.2 * bk["min_dollars"]) if slots.settings(cfg or {}).get("fill_idle") else per


def _basket_entries(conn, cfg, mode, provider, engine, ok, held, cands_by_slot, bk, results) -> list:
    """Stage AD2.1 entries for basket modes: each slot holds up to k of its strategy's top candidates, the slot's capital
    split by inverse volatility (equal risk per name at an ATR stop). Vacancies are refilled on later passes, as the
    paper fund refills its own. Stand-ins, the regime filter, the cash refusal and the beta cap apply as on the
    original path. With slots.fill_idle (Stage AQ) money the slot's own strategy cannot spend is offered to the next
    best contenders, one after another, until it is spent or slots.standin_tries of them have nothing to buy."""
    import regime_filter
    st = slots.settings(cfg or {})
    fill = bool(st.get("fill_idle"))
    max_buys, bought = int(st.get("max_buys_per_pass") or 0), 0
    positions = positions_list(conn, mode)
    taken = {p["symbol"] for p in positions}
    # A name traded earlier this session (bought, or stopped out and sold) is not re-entered the same day: the
    # decision would repeat an existing order id (suppressed as a duplicate) and the vacancy would stay empty.
    if _has_table(conn, "orders"):
        taken |= {r[0] for r in conn.execute("SELECT DISTINCT symbol FROM orders WHERE mode=? AND session=?",
                                             (mode, _session(conn))).fetchall()}
    taken |= _cooling(conn, cfg, mode)      # stopped-out names wait out the re-entry cooldown here too
    in_slot = {}
    for p in positions:
        in_slot.setdefault(p["slot_id"], []).append(p)
    waiting = [s_ for s_, h_ in held.items() if h_ is not None and s_ in cands_by_slot and _names_short(
        cfg, bk, float(h_["capital_usd"]), _slot_k(bk, cands_by_slot[s_][1]), in_slot.get(s_, []))]
    rf = regime_filter.check(conn, cfg, slots_waiting=waiting) if waiting else {"block": False}
    used_standins, signals = set(), {}
    refused = set()                         # names nobody can buy in this pass (no quote, or under the risk floors)
    equity = None                           # read once, at the first candidate
    for slot, h in held.items():
        if h is None or slot not in cands_by_slot:
            continue
        mine = in_slot.get(slot, [])
        cands, g = cands_by_slot[slot]
        capital, k = float(h["capital_usd"]), _slot_k(bk, g)
        rs_ = _resize(conn, cfg, mode, provider, engine, ok, slot, h, mine, k, cands, results)
        if rs_:
            mine = []
            taken.discard(rs_)
        buyer, dropped, n_said = h, set(), len(results)
        while True:                         # the holder; with fill_idle then the next best, until the money is spent
            need = _names_short(cfg, bk, capital, k, mine)
            budget = capital - sum(float(p["quantity"]) * float(p["price"]) for p in mine)
            if need <= 0 or budget < bk["min_dollars"]:
                break
            if rf.get("block"):
                results.append({"slot": slot, "action": "NONE", "reason": rf["reason"], "status": "blocked"})
                break
            skip = taken | refused | dropped
            picks = [str(t) for t in cands["ticker"] if str(t) not in skip][:max(MAX_TRIES, k) * 2] if len(cands) else []
            if not picks:
                sb_ = _standin(conn, cfg, held, skip, slot, mode, used_standins, signals) \
                    if may_stand_in(cfg, slot) and (fill or buyer is h) else None
                if not sb_:
                    break
                buyer, cands, g, picks = sb_
                used_standins.add((buyer["strategy_key"], buyer["version"]))
                if fill and k == 1:         # a one-fund slot whose fund is in cash: others hold it as an ordinary basket
                    k = bk["k"]
                    need = _names_short(cfg, bk, capital, k, mine)
            # Each name's share is the slot's capital / k (team review 2026-12-16, P1.7): until then a pass that found one
            # name put the slot's whole remaining budget into it (slot 3: all $12.50 in IONS), unlike the paper fund.
            per_name = _per_name(cfg, bk, capital, k)
            chosen = []
            # What this pass has already bought or sold counts too, and so do the names chosen for this slot below.
            book = positions_list(conn, mode)
            for pick in picks:
                if len(chosen) >= need:
                    break
                q = provider.get(pick)
                bad = "no live quote" if q is None else engine.risk._check_tradeability(
                    sg.Signal(symbol=pick, action="BUY", strategy="", reason=""), q) if fill else None
                if bad:
                    refused.add(pick)
                    results.append({"slot": slot, "action": "NONE", "symbol": pick, "reason": bad, "status": "skipped"})
                    continue
                equity = equity or _account_value(engine.broker)
                blocked = beta_block(conn, cfg, book, pick, min(per_name, budget), equity)
                if blocked:
                    dropped.add(pick)
                    results.append({"slot": slot, "action": "NONE", "symbol": pick, "reason": blocked, "status": "skipped"})
                    continue
                chosen.append(pick)
                book.append({"symbol": pick, "quantity": 1.0, "price": min(per_name, budget)})
            if not chosen:
                if fill:
                    continue                # this batch was refused name by name: the next one, or the next strategy
                break
            wt = (g or {}).get("weighting") or bk["weighting"]
            w = weights(conn, chosen, provider, wt)
            while True:                                       # drop names below the broker's minimum, re-weight
                alloc = min(per_name * len(chosen), budget)   # these names' combined share, never above what is left
                small = [p for p in chosen if alloc * w[p] < bk["min_dollars"]]
                if not small or len(chosen) == 1:
                    break
                if fill:                                      # the smallest only: the rest may then be large enough
                    small = [min(small, key=lambda p: w[p])]
                dropped |= set(small)
                chosen = [p for p in chosen if p not in small]
                w = weights(conn, chosen, provider, wt)
            alloc = min(per_name * len(chosen), budget)
            for pick in chosen:
                if max_buys and bought >= max_buys:
                    results.append({"slot": slot, "action": "NONE", "reason": f"{MORE_TO_BUY} ({bought} orders placed)",
                                    "status": "waiting"})
                    return results
                dollars = round(alloc * w[pick], 2)
                why = f"entry rule of {buyer['strategy_key']} v{buyer['version']}" + (
                    f" (stand-in for {h['strategy_key']})" if buyer is not h else "") + \
                    f" (basket {len(mine) + 1}/{k}, {w[pick]:.0%} of ${alloc:.2f})"
                sig = sg.Signal(symbol=pick, action="BUY", strategy=f"slot{slot}:{buyer['strategy_key']}",
                                reason=why, notional_value=dollars, session=engine.session)
                res = engine.execute(sig, reconciled=ok)
                results.append({"slot": slot, "action": "BUY", "symbol": pick, "reason": sig.reason,
                                "status": res["status"], "why": res.get("reasons")})
                row = cands[cands["ticker"].astype(str) == pick].iloc[0].to_dict() if len(cands) else None
                lot = {"symbol": pick, "strategy_key": buyer["strategy_key"], "version": buyer["version"]}
                if _record_trade(conn, mode, slot, buyer, pick, "OPEN", res, sig.reason,
                                 plan=_entry_plan(conn, g, pick, row), atr=_atr(conn, pick)):
                    bought += 1
                    taken.add(pick)
                    mine.append({**lot, "quantity": res["order"].filled_quantity, "price": res["order"].avg_fill_price})
                    continue
                refused.add(pick)
                if res["status"] == "halted" or (res["status"] == "rejected" and _account_level(res.get("reasons"))):
                    return results          # trading is stopped or the cash is spent: every other name would be refused too
                if res["status"] not in ("rejected", "duplicate", "failed"):
                    mine.append({**lot, "quantity": 1.0, "price": dollars})     # sent, not filled yet: its money is spoken for
            if not fill:
                break
        if len(results) == n_said and _names_short(cfg, bk, capital, k, mine):
            results.append({"slot": slot, "action": "NONE", "reason": "entry rule fired on nothing new",
                            "status": "no_action"})
    return results


def pnl(conn, cfg, mode: str) -> dict:
    """
    The slot account's gross / costs / net (I13, B5). Realised round trips at
    their fill prices; open positions marked at the last stored close. Costs
    are MODELED (costs.CostModel) until live fills exist to measure them, and
    are labelled so.
    """
    import costs as costs_mod
    cm = costs_mod.CostModel(cfg)
    opens, gross, costs, trades = {}, 0.0, 0.0, 0
    for r in conn.execute("SELECT slot_id, symbol, action, quantity, price FROM slot_trades "
                          "WHERE mode=? ORDER BY id", (mode,)).fetchall():
        slot, sym, action, q, px = r[0], r[1], r[2], float(r[3]), float(r[4])
        if action == "OPEN":
            opens[(slot, sym)] = (sym, q, px)       # (slot, symbol): a basket slot holds several names
        elif (slot, sym) in opens:
            _, q0, p0 = opens.pop((slot, sym))
            gross += (px - p0) * q0
            costs += cm.round_trip(q0 * p0, None, q0)
            trades += 1
    unreal = 0.0
    for sym, q, p0 in opens.values():
        last = conn.execute("SELECT close FROM prices WHERE ticker=? ORDER BY date DESC LIMIT 1",
                            (sym,)).fetchone()
        if last:
            unreal += (float(last[0]) - p0) * q
            costs += cm.round_trip(q * p0, None, q)
    return {"mode": mode, "closed_trades": trades, "open_positions": len(opens),
            "gross_usd": round(gross + unreal, 2), "costs_usd": round(costs, 2),
            "net_usd": round(gross + unreal - costs, 2), "costs_basis": "modeled"}


def report(conn, cfg, mode: str = "SIMULATION") -> str:
    """Slots, today's slot trades, replacements, risk events and P&L (I13)."""
    init(conn)
    day = datetime.now(qt.NY).date().isoformat()
    lines = [f"SLOTS ({mode})"]
    for slot, h in slots.current(conn, cfg).items():
        lines.append(f"  slot {slot}: " + (f"{h['strategy_key']} v{h['version']} ${h['capital_usd']:.0f}"
                                           if h else "CASH"))
    for r in conn.execute("SELECT at, slot_id, action, strategy_key, reason FROM slot_assignments "
                          "WHERE substr(at,1,10)=? ORDER BY id", (day,)):
        lines.append(f"  {r[2]} slot {r[1]}: {r[3]} — {r[4]}")
    for r in conn.execute("SELECT slot_id, action, symbol, quantity, price, reason FROM slot_trades "
                          "WHERE mode=? AND substr(at,1,10)=? ORDER BY id", (mode, day)):
        lines.append(f"  trade slot {r[0]}: {r[1]} {r[2]} {r[3]:.4f} @ {r[4]:.2f} — {r[5]}")
    n = conn.execute("SELECT decision, COUNT(*) FROM risk_events WHERE substr(at,1,10)=? GROUP BY 1",
                     (day,)).fetchall() if conn.execute(
        "SELECT 1 FROM sqlite_master WHERE name='risk_events'").fetchone() else []
    lines.append("  risk events today: " + (", ".join(f"{d} {c}" for d, c in n) or "none"))
    p = pnl(conn, cfg, mode)
    lines.append(f"  P&L: gross {p['gross_usd']:+.2f}  costs {-p['costs_usd']:+.2f} ({p['costs_basis']})  "
                 f"net {p['net_usd']:+.2f}  closed {p['closed_trades']}  open {p['open_positions']}")
    import killswitch as ks
    g = ks.global_engaged()
    lines.append(f"  global kill switch: {'ENGAGED — ' + g if g else 'off'}")
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Trade the five slots through the execution engine.")
    ap.add_argument("--trade", action="store_true")
    ap.add_argument("--monitor", action="store_true")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--auto", action="store_true",
                    help="cron entry point: the entry pass once per session, the stop monitor after")
    ap.add_argument("--mode", default="SIMULATION", choices=slots.MODES)
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    limits = risk_engine.load_limits()
    if args.mode == "LIVE" and str(limits.get("execution_mode", "SIMULATION")).upper() != "LIVE":
        print("LIVE refused: config/risk.yaml execution_mode is not LIVE (arming is the user's step, B14)")
        return 2
    if args.mode == "LIVE" and not (limits.get("robinhood") or {}).get("account_number"):
        print("LIVE refused: robinhood.account_number is not set in config/risk.yaml")
        return 2
    from universe import load_config
    cfg = load_config()
    conn = sqlite3.connect(cfg["database"]["market_data_path"], timeout=60)
    conn.row_factory = sqlite3.Row
    init(conn)
    if args.mode == "LIVE":
        import robinhood_live
        provider = robinhood_live.RobinhoodQuotes(conn)
    else:
        provider = qt.LiveQuotes(conn)
    if (args.trade or args.monitor) and not qt.market_open():
        print("market closed — nothing trades outside the regular session (no stale fills)")
        return 0
    out = []
    if args.auto and not qt.market_open():
        print("market closed — nothing trades outside the regular session")
        _heartbeat(conn, args.mode, "market_closed")
        return 0
    if args.auto:
        # The entry pass loads a year of the universe to evaluate rules, so it
        # runs once per session; every later poll is the cheap stop monitor.
        import killswitch as ks
        day = _session(conn)
        last = conn.execute("SELECT MAX(at) FROM system_events WHERE kind='slot_entry_pass' AND "
                            "detail=?", (f"{args.mode}:{day}",)).fetchone()[0]
        # Re-run the entry pass when the slots changed after it: slots filled at
        # 14:40 after a 13:30 pass otherwise waited until the next session
        # (found 2026-09-24).
        changed = conn.execute("SELECT MAX(at) FROM slot_assignments").fetchone()[0]
        # ... and retry it hourly while a slot with a strategy holds no position:
        # a pass refused for cash or throttled otherwise left slots empty until the
        # next session (2026-09-28).
        retry = False
        if last:
            held_now = slots.current(conn, cfg)
            bk = basket_cfg(cfg, args.mode)
            mine_ = {}
            for s_, p_ in _positions(conn, cfg, args.mode):
                mine_.setdefault(s_, []).append(p_)
            idle = [s_ for s_, h_ in held_now.items() if h_ is not None
                    and not str(h_["strategy_key"]).startswith("intraday:")
                    and (_names_short(cfg, bk, float(h_["capital_usd"]), _slot_k(bk, slots.genome_for(
                        conn, h_["strategy_key"], h_["version"])), mine_.get(s_, [])) if bk else not mine_.get(s_))]
            age = (datetime.now(timezone.utc) - datetime.fromisoformat(last)).total_seconds() / 60
            retry = bool(idle) and age >= int(slots.settings(cfg).get("entry_retry_minutes", 60))
            et_ = (cfg.get("slots") or {}).get("entry_timing") or {}
            until_ = str(et_.get("delay_until", "10:00"))
            if et_.get("delay_all") and _ny_now().strftime("%H:%M") >= until_ and \
                    datetime.fromisoformat(last).astimezone(qt.NY).strftime("%H:%M") < until_:
                retry = True                 # the first pass after the entry delay: the waiting buys go in now
            more = conn.execute("SELECT MAX(at) FROM system_events WHERE kind='slot_entry_more' AND detail=?",
                                (f"{args.mode}:{day}",)).fetchone()[0]
            if more and more > last:
                retry = True                 # the last pass stopped at slots.max_buys_per_pass: carry on now
        if last and not (changed and changed > last) and not retry:
            args.monitor = True
        else:
            args.trade = True
            ks.record_event(conn, "slot_entry_pass", f"{args.mode}:{day}")
        try:
            import intraday
            intraday.scan(conn)
        except Exception as e:                               # noqa: BLE001
            log.warning(f"intraday scan failed: {type(e).__name__}: {e}")
    stack = contextlib.ExitStack()
    try:
        try:
            if args.mode == "LIVE":
                # One Robinhood MCP session for the whole run: every quote,
                # account read and order call reuses it (robinhood_mcp.session).
                import robinhood_mcp as rh
                stack.enter_context(rh.session())
            if args.trade:
                out = trade(conn, cfg, args.mode, provider)
                if args.auto and any(str(r.get("reason") or "").startswith(MORE_TO_BUY) for r in out):
                    import killswitch as ks
                    ks.record_event(conn, "slot_entry_more", f"{args.mode}:{_session(conn)}")
            elif args.monitor:
                out = monitor(conn, cfg, args.mode, provider)
        except Exception as e:                                   # noqa: BLE001
            if args.mode != "LIVE":
                raise
            # Fail closed, loudly: no trading, and the owner is told once a day
            # (an expired Robinhood sign-in, an unreadable account, a transport error).
            import killswitch as ks
            ks.record_event(conn, "live_halt", f"{type(e).__name__}: {e}", "critical")
            _halt_problem(conn, e)
            print(f"LIVE halted: {type(e).__name__}: {e}")
            _heartbeat(conn, args.mode, "halted", pass_="trade" if args.trade else "monitor",
                       error=f"{type(e).__name__}: {e}"[:500])
            return 3
        for r in out:
            print(f"  slot {r['slot']}: {r['action']:<5} {r.get('symbol', ''):<7} {r['status']:<14} "
                  f"{r['reason']}" + (f"  [{'; '.join(r['why'])}]" if r.get("why") else ""))
        if args.status or not out:
            pos = _monitor_positions(conn, cfg, args.mode)     # every open position, Runner leftovers included
            broker, _ = _build(conn, cfg, args.mode, provider if args.mode == "LIVE" else qt.DatabaseQuotes(conn))
            ok, diffs = reconcile(conn, broker, args.mode, cfg)
            cash = broker.get_buying_power() if args.mode == "LIVE" else broker.cash
            print(f"  {args.mode}: {len(pos)} open slot position(s), cash ${cash:,.2f}, "
                  f"reconciled {'OK' if ok else 'FAILED: ' + '; '.join(diffs)}")
            for slot, p in sorted(pos, key=lambda x: (x[0], x[1]["symbol"])):
                print(f"    slot {slot}: {p['symbol']} {p['quantity']:.6f} @ {p['price']:.2f} "
                      f"({p['strategy_key']})")
            acct = {}
            if args.mode == "LIVE":
                try:
                    acct = broker.get_account()
                except Exception as e:                           # noqa: BLE001
                    log.warning(f"account snapshot for the heartbeat failed: {type(e).__name__}")
            _heartbeat(conn, args.mode, "ok" if ok else "reconcile_failed",
                       pass_="status" if args.status else ("trade" if args.trade else "monitor"),
                       actions=len(out), positions=len(pos), reconciled=int(bool(ok)),
                       diffs="; ".join(diffs) if diffs else None, cash=cash,
                       equity=acct.get("equity"), unsettled=acct.get("unsettled_funds"))
        else:
            _heartbeat(conn, args.mode, "ok", pass_="trade" if args.trade else "monitor", actions=len(out))
        return 0
    finally:
        stack.close()


if __name__ == "__main__":
    sys.exit(main())
