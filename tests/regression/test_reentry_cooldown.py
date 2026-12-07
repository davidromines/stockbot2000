"""Re-entry cooldown after a stop (the 15% review's defect 1, 2026-12-07): OVV was bought back 6 minutes after its 11-05
stop and NTLA the morning after its 11-19 stop. A name a medium-term slot sold on a stop is not bought again for
`slots.reentry_cooldown_sessions` sessions; Runner stops and other exits do not count."""
import runtime  # noqa: F401

import sqlite3

import slot_trader as st
from universe import load_config

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok: FAILS.append(name)

c = sqlite3.connect(":memory:")
c.row_factory = sqlite3.Row
st.init(c)
c.execute("CREATE TABLE prices (ticker TEXT, date TEXT, close REAL)")
days = ["2026-11-02", "2026-11-03", "2026-11-04", "2026-11-05", "2026-11-06", "2026-11-09", "2026-11-10",
        "2026-11-11", "2026-11-12", "2026-11-13"]
def through(d):
    c.execute("DELETE FROM prices")
    c.executemany("INSERT INTO prices VALUES ('SPY', ?, 1)", [(x,) for x in days if x <= d])
def close(at, sym, reason, key="fx_a"):
    c.execute("INSERT INTO slot_trades (at, mode, slot_id, strategy_key, version, symbol, action, quantity, price, atr, "
              "stop_plan, reason, signal_id) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
              (at, "LIVE", 1, key, 1, sym, "CLOSE", 1.0, 10.0, 1.0, "[]", reason, f"{sym}{at}"))
close("2026-11-05T20:34:09+00:00", "OVV", "stop breached: 61.4500 <= 61.4809")
close("2026-11-05T20:00:00+00:00", "MA", "time exit after 21 sessions")
close("2026-11-05T19:00:00+00:00", "NVDA", "stop breached: 1 <= 2", key="intraday:momentum_runner")
cfg = {"slots": {"reentry_cooldown_sessions": 5}}

through("2026-11-04")
check("the stop's own session (its bar not stored yet): OVV waits", st._cooling(c, cfg, "LIVE") == {"OVV"})
through("2026-11-11")
check("five sessions on (11-05 through 11-11): still waiting", st._cooling(c, cfg, "LIVE") == {"OVV"})
through("2026-11-12")
check("the sixth session: OVV may be bought again", st._cooling(c, cfg, "LIVE") == set())
through("2026-11-05")
check("a time exit does not start a cooldown", "MA" not in st._cooling(c, cfg, "LIVE"))
check("a Runner stop does not block the medium-term slots", "NVDA" not in st._cooling(c, cfg, "LIVE"))
check("another mode is separate", st._cooling(c, cfg, "SIMULATION") == set())
check("0 turns it off", st._cooling(c, {"slots": {"reentry_cooldown_sessions": 0}}, "LIVE") == set())
check("absent turns it off", st._cooling(c, {}, "LIVE") == set())
check("config: 5 sessions", (load_config().get("slots") or {}).get("reentry_cooldown_sessions") == 5)

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
