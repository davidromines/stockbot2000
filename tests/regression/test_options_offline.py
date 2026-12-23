"""The option paper step reads stored chains only (2026-12-23: per-candidate DoltHub fetches made it take 6-20 hours)."""
import runtime  # noqa: F401
import sqlite3

import options_data as od
import options_lab as ol

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok: FAILS.append(name)

calls = []
od.fetch_chain = lambda symbol, date: calls.append((symbol, date)) or []
c = sqlite3.connect(":memory:")
od.FETCH = False
check("offline: a chain not stored is empty, and nothing is fetched", od.chain(c, "AAA", "2026-12-22") == [] and not calls)
od.FETCH = True
od.chain(c, "AAA", "2026-12-22")
check("online (backtests): fetched once", calls == [("AAA", "2026-12-22")])
seen = {}
ol._step = lambda conn, cfg: seen.setdefault("fetch", od.FETCH) or {}
ol.step(c, {})
check("the paper step runs with fetching off, and turns it back on after", seen["fetch"] is False and od.FETCH is True)

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
