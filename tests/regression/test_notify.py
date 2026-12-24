"""What reaches the owner's phone (Stage AH): the reports as laid out, one line per problem per day, and nothing else.
Everything the system says through notify() only goes to logs/events.log. Bot replies stay spaced for a phone."""
import runtime  # noqa: F401
import os
import re
import sqlite3
import tempfile
from pathlib import Path

import notify
import robinhood_mcp
import slot_trader
import telegram_bot

FAILS = []
def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + (f"  [{detail}]" if detail and not ok else ""))
    if not ok: FAILS.append(name)

t = notify.for_phone("Stockbot2000 LIVE fill\n\n  slot 1 BUY QQQ 0.02 @ $612.10; stop $500.00; reason: switch\n\n\nAccount: $78.10")
check("each line and each '; ' part is its own paragraph",
      t == "Stockbot2000 LIVE fill\n\nslot 1 BUY QQQ 0.02 @ $612.10\n\nstop $500.00\n\nreason: switch\n\nAccount: $78.10", repr(t))
check("an HTML entity's ';' is not a break", notify.for_phone("<b>x</b> 1.8 &lt; 1.85; next") ==
      "<b>x</b> 1.8 &lt; 1.85\n\nnext")
check("None and empty text are safe", notify.for_phone(None) == "" and notify.for_phone("") == "")

paras = "\n\n".join(f"line {i:03d} " + "x" * 90 for i in range(100))          # ~10,000 characters
cs = notify.chunks(paras)
check("long text splits into parts under the limit", len(cs) == 3 and all(len(c) <= notify.TELEGRAM_MAX for c in cs),
      [len(c) for c in cs])
check("splits fall on paragraph breaks and keep every paragraph",
      "\n\n".join(cs) == paras and all(c.startswith("line ") for c in cs))
many = notify.chunks("\n\n".join("y" * 3000 for _ in range(10)))
check("at most MAX_PARTS parts, the last says it was cut",
      len(many) == notify.MAX_PARTS and many[-1].endswith("(cut: message too long for Telegram)")
      and all(len(c) <= notify.TELEGRAM_MAX for c in many))

class R:
    def __init__(self, code=200): self.status_code, self.text = code, ""
posts, code = [], [200]
tmp = Path(tempfile.mkdtemp())
notify.SENT, notify.EVENTS = tmp / "sent.json", tmp / "events.log"
notify._telegram_creds = lambda: {"token": "t", "chat_id": "1"}
notify.requests.post = lambda url, json=None, timeout=None: posts.append(json["text"]) or R(code[0])

os.environ["STOCKBOT_QUIET"] = "1"
check("the test switch stops every send", not notify.send("x") and not notify.problem("k", "x") and not notify.notify("x") and
      not posts and not notify.EVENTS.exists())
os.environ.pop("STOCKBOT_QUIET")
check("a report goes out exactly as laid out", notify.send("A\n\nB\nC; D") and posts == ["A\n\nB\nC; D"], posts)
posts.clear()
check("a long one goes out in parts", notify.send(paras) and len(posts) == 3, len(posts))
code[0] = 500
check("a refused part means not sent", not notify.send("x"))

posts.clear()
check("a refused problem message is not recorded", not notify.problem("signin", "Sign-in expired.") and
      not notify.was_sent(f"problem signin {notify.datetime.now(notify.PT).date()}"))
code[0] = 200
posts.clear()
check("so the next run sends it", notify.problem("signin", "Sign-in\n expired.") and posts == ["PROBLEM: Sign-in expired."], posts)
for _ in range(3):
    notify.problem("signin", "Sign-in expired.")
check("once a day for each problem", len(posts) == 1, posts)
notify.problem("nightly", "The nightly run failed.")
check("another problem still goes", len(posts) == 2, posts)
check("every one of them is in the log", notify.EVENTS.read_text().count("PROBLEM | Sign-in expired.") >= 5)

posts.clear()
check("notify() only writes to the log", notify.notify("LIVE fill", "slot 1 BUY QQQ\nstop $500") == ["log"] and not posts and
      notify.EVENTS.read_text().endswith("LIVE fill | slot 1 BUY QQQ stop $500\n"), posts)
check("--log and --problem do the same from a shell", notify.main(["--log", "search down"]) == 0 and not posts and
      notify.main(["--problem", "x", "Broken."]) == 0 and posts == ["PROBLEM: Broken."], posts)
notify.SENT.write_text("{broken")
check("a damaged sent file does not stop a message", notify.problem("y", "Y.") and notify.was_sent(
      f"problem y {notify.datetime.now(notify.PT).date()}"))
notify.send = lambda text: 1 / 0
check("problem() never raises", notify.problem("z", "Z.") is False)

# A live run that fails: an expired sign-in is told at once, anything else when it happens twice in a row.
told = []
notify.problem = lambda key, text: told.append((key, text))
db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE trader_runs (id INTEGER PRIMARY KEY, mode TEXT, outcome TEXT)")
db.execute("INSERT INTO trader_runs (mode, outcome) VALUES ('LIVE', 'ok')")
slot_trader._halt_problem(db, robinhood_mcp.NeedsLogin("expired"))
check("an expired sign-in is told at once", told == [("sign-in", notify.SIGN_IN)], told)
told.clear()
slot_trader._halt_problem(db, OSError("Connection closed"))
check("one dropped connection is not", told == [])
db.execute("INSERT INTO trader_runs (mode, outcome) VALUES ('LIVE', 'halted')")
slot_trader._halt_problem(db, OSError("Connection closed"))
check("two failed runs in a row are", told == [("live halted", "Live trading is stopped: OSError: Connection closed")], told)

# The whole list of what can reach the phone. Adding to it is the owner's decision.
root = Path(notify.__file__).parent
src = {f.name: f.read_text() for g in ("*.py", "*.sh") for f in root.glob(g)}
check("only notify.py and the command bot talk to Telegram",
      {n for n, s in src.items() if "api.telegram.org" in s} == {"notify.py", "telegram_bot.py"})
check("only the P&L report sends a message of its own", {n for n, s in src.items() if "notify.send(" in s} == {"pnl_report.py"})
keys = sorted(k for n, s in src.items() if n != "notify.py"
              for k in re.findall(r"""notify\.problem\(\s*"([^"]+)"|notify\.py --problem (\S+)""", s) for k in k if k)
check("the problem list", keys == ["automatic halt", "kill switch", "live halted", "nightly", "server offline",
                                   "sign-in", "sign-in"], keys)

posts.clear()
telegram_bot.requests.post = lambda url, json=None, timeout=None: posts.append(json) or R()
telegram_bot._send({"token": "t", "chat_id": "1"}, "Positions\nslot 1 QQQ 0.02 @ 612.1\nslot 2 HOOD 0.1 @ 120")
check("bot replies are spaced too", posts and posts[0]["text"] == "Positions\n\nslot 1 QQQ 0.02 @ 612.1\n\nslot 2 HOOD 0.1 @ 120",
      posts)

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
