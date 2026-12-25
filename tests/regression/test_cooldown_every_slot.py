"""The re-entry cooldown reaches all six slots (owner 2026-12-24, item 4): both buying paths, the stand-ins, and every stop
the trader can write. Run through the real entry code with a broker that fills everything. In memory."""
import runtime  # noqa: F401
import inspect
import re
import sqlite3
import sys
from datetime import datetime, timedelta, timezone

import pandas as pd

import slot_trader as st
import slots
import stop_plans
from universe import load_config

FAILS = []


def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


CFG = load_config()
SLOTS = list(range(1, int(CFG["slots"]["count"]) + 1))


class Engine:
    session = "2026-12-24"

    def __init__(self):
        self.bought, self.broker = [], None

    def execute(self, sig, reconciled=None):
        self.bought.append((sig.strategy.split(":")[0], sig.symbol))
        return {"status": "shadow", "signal_id": sig.signal_id}


class Quotes:
    def get(self, s):
        return {"price": 10.0}


def bought(basket_on: bool, stopped_reason: str) -> list:
    """Every slot wants STOPPED first, then its own second choice; STOPPED was sold on a stop yesterday."""
    import regime_filter
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    st.init(c)
    c.execute("CREATE TABLE prices (ticker TEXT, date TEXT, close REAL)")
    c.execute("INSERT INTO prices VALUES ('SPY','2026-12-23',1)")
    c.execute("INSERT INTO slot_trades (at, mode, slot_id, strategy_key, version, symbol, action, quantity, price, atr, stop_plan, "
              "reason, signal_id) VALUES (?, 'LIVE', 1, 'k', 1, 'STOPPED', 'CLOSE', 1, 10, 1, '[]', ?, 'x')",
              ((datetime.now(timezone.utc) - timedelta(days=1)).isoformat(), stopped_reason))
    held = {n: {"strategy_key": f"k{n}", "version": 1, "capital_usd": 12.5} for n in SLOTS}
    cands = {n: (pd.DataFrame({"ticker": ["STOPPED", f"OTHER{n}"]}), {"k": 1}) for n in SLOTS}
    e = Engine()
    patches = {(st, "beta_block"): lambda *a, **k: None, (st, "_account_value"): lambda b: 100.0,
               (st, "_resize"): lambda *a, **k: None, (st, "_entry_plan"): lambda *a, **k: [], (st, "_atr"): lambda *a: 1.0,
               (regime_filter, "check"): lambda *a, **k: {"block": False}, (st, "_standin"): lambda *a, **k: None,
               (st, "weights"): lambda conn, picks, p, how="x": {x: 1 / len(picks) for x in picks},
               (st, "entry_wait"): lambda *a: None, (st, "data_not_ready"): lambda *a: None, (st, "_build"): lambda *a: (None, e),
               (st, "reconcile"): lambda *a: (True, []), (st, "monitor"): lambda *a, **k: [], (slots, "current"): lambda *a: held,
               (st, "entries_allowed"): lambda *a: True, (slots, "genome_for"): lambda conn, k, v: {"k": 1, "key": k},
               (st, "_signals"): lambda conn, cfg, g, slot=None: (cands[slot][0], set())}
    old = {k: getattr(*k) for k in patches}
    cfg = {**CFG, "slots": {**CFG["slots"], "basket": CFG["slots"]["basket"] if basket_on else None}}
    try:
        for (m, n), f in patches.items():
            setattr(m, n, f)
        st.trade(c, cfg, "LIVE", Quotes())
    finally:
        for (m, n), f in old.items():
            setattr(m, n, f)
    return e.bought


STOPS = ["stop breached: 9.0000 <= 9.5000", "stop breached: 9.0000 <= 9.5000 (on the 2026-12-23 close)",
         "stop breached: 9.0000 <= 9.5000 (stored close 2026-12-22 is stale: live price)",
         "emergency stop: 5.0000 <= 6.0000 (2x the stop distance, intraday)", "stop breached: 9.0000 <= 9.5000 (resolved after submission)"]
for on in (True, False):
    for why in STOPS:
        got = bought(on, why)
        check(f"{'basket' if on else 'single'} path, {why[:14]}… {why[31:52]}: six slots buy, none the stopped name",
              {s for s, _ in got} == {f"slot{n}" for n in SLOTS} and "STOPPED" not in {x for _, x in got}, got)
control = bought(True, "time exit after 21 sessions")
check("control: after a time exit the same name is bought (the test can fail)", "STOPPED" in {x for _, x in control}, control)

src = inspect.getsource(st._verdict) + inspect.getsource(stop_plans.check)
kinds = set(re.findall(r'f?"((?:stop|emergency stop)[^"{]*)\{', src))
check("every price-stop reason in the code is one the cooldown looks for", kinds and all(
    k.startswith(("stop breached", "emergency stop")) for k in kinds), kinds)
check("a stand-in is chosen from names that are not cooling", "str(t) not in taken" in inspect.getsource(st._standin))

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
sys.exit(1 if FAILS else 0)
