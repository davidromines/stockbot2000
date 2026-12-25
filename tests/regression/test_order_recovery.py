"""Orders are never lost or left stuck (team review 2026-12-16, P1.5). Pinned: SUBMITTING is on record before the broker is
called; a placement whose reply names no order is UNKNOWN and is looked up (Robinhood places an order under its approval
id, so the match is on symbol, side, amount and time); a stop-loss / exit sale refused or failed before reaching the
market is tried again in the same session (new id, at most 3 attempts), a buy never is, UNKNOWN never is; an order with
no broker id from an earlier session that the broker never received is CANCELLED (CDNS, SUBMITTED since 12-04)."""
import runtime  # noqa: F401
import sqlite3
import sys
import tempfile
from pathlib import Path
from unittest import mock

import broker as bk
import execution as ex
import killswitch as ks
import robinhood_live as rl
import signals as sg
import slot_trader as st
from risk_engine import RiskEngine, load_limits
from signals import Signal

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok: FAILS.append(name)

ks.KILL_FILE = Path(tempfile.mktemp(suffix=".KILL"))
LIMITS = load_limits()
QUOTES = {"AAPL": {"symbol": "AAPL", "price": 50.0, "dollar_volume_20": 2e7, "market_cap": 5e9}}


class Flaky(bk.SimulatedBroker):
    """Refuses the first `refuse` SELLs (REJECTED, as a review error would) and records the order row's state at the
    moment place_order is called."""
    def __init__(self, conn, refuse=0, **kw):
        super().__init__(**kw)
        self.conn, self.refuse, self.seen = conn, refuse, []

    def place_order(self, order):
        r = self.conn.execute("SELECT state FROM orders WHERE client_order_id=?", (order.client_order_id,)).fetchone()
        self.seen.append((order.client_order_id, r[0] if r else None))
        if order.side == "SELL" and self.refuse > 0:
            self.refuse -= 1
            order.to(bk.REJECTED, "review: transient")
            return order
        return super().place_order(order)


def engine(refuse=0):
    conn = sqlite3.connect(tempfile.mktemp(suffix=".db"))
    conn.row_factory = sqlite3.Row
    b = Flaky(conn, refuse=refuse, cash=100.0, quotes=QUOTES)
    return conn, b, ex.ExecutionEngine(conn, b, RiskEngine(LIMITS), mode="SIMULATION", session="2026-12-17")


def sig(action, **kw):
    return Signal(symbol="AAPL", action=action, strategy="slot2:k", reason="t", session="2026-12-17",
                  notional_value=20.0 if action == "BUY" else None, **kw)


conn, b, e = engine(refuse=2)
r = e.execute(sig("BUY"), reconciled=True)
check("buy fills", r["status"] == "filled", r)
check("SUBMITTING is on record when the broker is called", b.seen[-1][1] == bk.SUBMITTING, b.seen)
q = b.get_positions()["AAPL"]["quantity"]
s1 = sig("SELL", quantity=q)
r = e.execute(s1, reconciled=True)
check("first stop sale refused", r["status"] == "rejected", r)
r = e.execute(sig("SELL", quantity=q), reconciled=True)
check("the same sale is tried again this session (not suppressed as a duplicate)",
      r["status"] == "rejected" and b.seen[-1][0].endswith("#2"), (r["status"], b.seen[-1]))
r = e.execute(sig("SELL", quantity=q), reconciled=True)
check("third attempt fills", r["status"] == "filled" and b.seen[-1][0].endswith("#3"), (r, b.seen[-1]))
r = e.execute(sig("SELL", quantity=q), reconciled=True)
check("once filled, a repeat is a duplicate", r["status"] == "duplicate", r)

conn, b, e = engine(refuse=5)
e.execute(sig("BUY"), reconciled=True)
q = b.get_positions()["AAPL"]["quantity"]
st_ = [e.execute(sig("SELL", quantity=q), reconciled=True)["status"] for _ in range(5)]
check("at most 3 attempts a session", st_ == ["rejected", "rejected", "rejected", "duplicate", "duplicate"], st_)

conn, b, e = engine()
b.place_order = lambda o: (o.to(bk.SUBMITTING), o.to(bk.REJECTED, "review: no"), o)[-1]
check("a refused BUY", e.execute(sig("BUY"), reconciled=True)["status"] == "rejected")
check("is never retried", e.execute(sig("BUY"), reconciled=True)["status"] == "duplicate")

conn, b, e = engine()
e.execute(sig("BUY"), reconciled=True)
q = b.get_positions()["AAPL"]["quantity"]
b.place_order = lambda o: (o.to(bk.SUBMITTING), o.to(bk.UNKNOWN, "transport"), o)[-1]
b.find_order = lambda *a, **k: None
check("a sale of unknown fate", e.execute(sig("SELL", quantity=q), reconciled=True)["status"] == "unknown")
check("is never sent again", e.execute(sig("SELL", quantity=q), reconciled=True)["status"] == "duplicate")


# --- LiveBroker: no id in the reply, and the lookup ---------------------------------------------------------------------
class FakeRH:
    def __init__(self, orders=None, place_reply=None):
        self.orders, self.place_reply, self.calls = orders or [], place_reply, []

    def __call__(self, tool, args):
        self.calls.append((tool, dict(args)))
        if tool == "review_equity_order":
            return {"data": {}}
        if tool == "place_equity_order":
            return self.place_reply
        if tool == "get_equity_orders":
            return {"data": {"orders": self.orders}}
        raise AssertionError(tool)


c = sqlite3.connect(":memory:")
st.init(c)
o = bk.Order(signal_id="s", symbol="AAA", side="BUY", notional=12.5, client_order_id="LIVE:x")
o.to(bk.VALIDATING); o.to(bk.APPROVED)
o = rl.LiveBroker(c, "403446024", call=FakeRH(place_reply={"data": {"state": "queued"}})).place_order(o)
check("a reply without an order id is UNKNOWN, not SUBMITTED", o.state == bk.UNKNOWN and not o.broker_order_id,
      o.state)

T = "2026-12-04T15:45:31+00:00"
def rec(i, amt=None, qty=None, state="filled"):
    return {"id": i, "ref_id": "server-own", "symbol": "AAA", "side": "buy" if amt else "sell", "state": state,
            "quantity": qty, "cumulative_quantity": "0.25", "average_price": "50.00",
            "dollar_based_amount": {"amount": f"{amt:.6f}", "currency_code": "USD"} if amt else None}
fake = FakeRH(orders=[rec("rh-9", amt=3.16), rec("rh-1", amt=12.5)])
got = rl.LiveBroker(c, "403446024", call=fake).find_order("AAA", "BUY", T, notional=12.5)
check("lookup matches the one order of that amount", got and got["broker_order_id"] == "rh-1"
      and got["state"] == bk.FILLED and got["filled_quantity"] == 0.25, got)
args = next(a for t, a in fake.calls if t == "get_equity_orders")
check("asked for that symbol and side since just before the order",
      args["symbol"] == "AAA" and args["side"] == "buy" and args["created_at_gte"].startswith("2026-12-04T15:43"), args)
check("no order of that amount: not found",
      rl.LiveBroker(c, "403446024", call=FakeRH(orders=[rec("rh-9", amt=3.16)])).find_order(
          "AAA", "BUY", T, notional=12.5) == {"not_found": True})
check("two of that amount: undecided (left for the next pass)",
      rl.LiveBroker(c, "403446024", call=FakeRH(orders=[rec("rh-1", amt=12.5), rec("rh-2", amt=12.5)])).find_order(
          "AAA", "BUY", T, notional=12.5) is None)
c.execute("INSERT INTO orders (client_order_id, signal_id, created_at, session, symbol, side, state, broker_order_id, "
          "mode) VALUES ('other', 'o', ?, '2026-12-04', 'AAA', 'BUY', 'FILLED', 'rh-1', 'LIVE')", (T,))
check("an order another row already owns is not a match",
      rl.LiveBroker(c, "403446024", call=FakeRH(orders=[rec("rh-1", amt=12.5)])).find_order(
          "AAA", "BUY", T, notional=12.5) == {"not_found": True})
check("sales match on shares (6 dp, rounded down)",
      rl.LiveBroker(c, "403446024", call=FakeRH(orders=[rec("rh-5", qty="0.401848")])).find_order(
          "AAA", "SELL", T, quantity=0.40184899)["broker_order_id"] == "rh-5")

# --- resolve_pending: the CDNS case ---------------------------------------------------------------------------------------
c = sqlite3.connect(":memory:")
c.row_factory = sqlite3.Row
st.init(c)
s = sg.Signal(symbol="CDNS", action="BUY", strategy="slot3:paper:x", reason="r", notional_value=3.12,
              session="2026-12-04")
sg.record(c, s)
c.execute("INSERT INTO orders (client_order_id, signal_id, created_at, session, symbol, side, notional, state, mode) "
          "VALUES ('LIVE:cdns', ?, ?, '2026-12-04', 'CDNS', 'BUY', 3.12, 'SUBMITTED', 'LIVE')", (s.signal_id, T))
c.commit()
with mock.patch.object(st, "_session", lambda conn: "2026-12-17"):
    st.resolve_pending(c, {}, rl.LiveBroker(c, "403446024", call=FakeRH(orders=[])), "LIVE")
row = c.execute("SELECT state, note FROM orders WHERE client_order_id='LIVE:cdns'").fetchone()
check("an earlier session's order the broker never received is CANCELLED, with the reason",
      row["state"] == bk.CANCELLED and "never reached the broker" in row["note"], dict(row))
check("and no longer counts as in flight", "CDNS" not in st._in_flight(c, "LIVE"))
c.execute("UPDATE orders SET state='SUBMITTED', note='' WHERE client_order_id='LIVE:cdns'")
with mock.patch.object(st, "_session", lambda conn: "2026-12-04"):
    st.resolve_pending(c, {}, rl.LiveBroker(c, "403446024", call=FakeRH(orders=[])), "LIVE")
check("the same session: left pending (it may still appear)",
      c.execute("SELECT state FROM orders WHERE client_order_id='LIVE:cdns'").fetchone()[0] == "SUBMITTED")

c.execute("INSERT INTO slot_assignments (at, slot_id, action, strategy_key, version, capital_usd, mode, reason) "
          "VALUES ('2026-12-01T00:00:00', 3, 'ASSIGN', 'paper:x', 1, 12.5, 'LIVE', 't')")
c.commit()
cd = {"id": "rh-7", "symbol": "CDNS", "side": "buy", "state": "filled", "cumulative_quantity": "0.01",
      "average_price": "312.00", "dollar_based_amount": {"amount": "3.120000"}}
with mock.patch.object(st, "_session", lambda conn: "2026-12-04"), \
     mock.patch.object(st.slots, "genome_for", lambda conn, k, v: {"risk": {"stop_atr_multiple": 2.0}}), \
     mock.patch.object(st, "_atr", lambda conn, sym: 5.0), mock.patch("notify.notify", lambda *a, **k: []):
    done = st.resolve_pending(c, {}, rl.LiveBroker(c, "403446024", call=FakeRH(orders=[cd])), "LIVE")
row = c.execute("SELECT state, broker_order_id FROM orders WHERE client_order_id='LIVE:cdns'").fetchone()
check("a found order takes its broker id and state, and its fill enters the slot log",
      tuple(row) == ("FILLED", "rh-7") and done == [("LIVE:cdns", "CDNS", "BUY")]
      and st.open_positions(c, "LIVE").get(3, {}).get("symbol") == "CDNS", (tuple(row), done))

# --- a stop whose sale is confirmed late still starts the re-entry cooldown (2026-12-25) -----------------------------------
s2 = sg.Signal(symbol="CDNS", action="SELL", strategy="slot3:paper:x", quantity=0.01, session="2026-12-04",
               reason="stop breached: 250.0000 <= 260.0000 (on the 2026-12-03 close)")
sg.record(c, s2)
c.execute("INSERT INTO orders (client_order_id, signal_id, created_at, session, symbol, side, quantity, state, broker_order_id, mode) "
          "VALUES ('LIVE:cdns-sell', ?, ?, '2026-12-04', 'CDNS', 'SELL', 0.01, 'SUBMITTED', 'rh-8', 'LIVE')", (s2.signal_id, T))
c.execute("CREATE TABLE IF NOT EXISTS prices (ticker TEXT, date TEXT, close REAL)")
c.commit()
sold = {"id": "rh-8", "symbol": "CDNS", "side": "sell", "state": "filled", "cumulative_quantity": "0.01", "average_price": "250.00"}
with mock.patch("notify.notify", lambda *a, **k: []):
    done = st.resolve_pending(c, {}, rl.LiveBroker(c, "403446024", call=FakeRH(orders=[sold])), "LIVE")
why = c.execute("SELECT reason FROM slot_trades WHERE action='CLOSE'").fetchone()
check("a late-confirmed sale keeps the reason it was sold for", why and why[0].startswith("stop breached") and "resolved after" in why[0],
      (done, why and why[0]))
check("so a stopped name cannot be bought back the next day",
      st._cooling(c, {"slots": {"reentry_cooldown_sessions": 5}}, "LIVE") == {"CDNS"})

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
sys.exit(1 if FAILS else 0)
