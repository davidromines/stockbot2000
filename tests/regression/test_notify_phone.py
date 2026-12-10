"""notify.for_phone / chunks / send_telegram / send_telegram_photo: every Telegram message is spaced for a phone, one data
point per paragraph (owner 2026-12-10), split at paragraph breaks rather than cut, and a long photo caption continues in
a text message."""
import runtime  # noqa: F401
import tempfile

import notify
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
posts = []
notify._telegram_creds = lambda: {"token": "t", "chat_id": "1"}
notify.requests.post = lambda url, json=None, data=None, files=None, timeout=None: posts.append((url, json, data)) or R()
check("send_telegram posts every part, spaced", notify.send_telegram("a; b\nc\n" + paras) and len(posts) == 3
      and posts[0][1]["text"].startswith("a\n\nb\n\nc\n\nline 000"), [p[1]["text"][:20] for p in posts])
posts.clear()
with tempfile.NamedTemporaryFile(suffix=".png") as f:
    ok = notify.send_telegram_photo(f.name, "Head\n" + "\n".join(f"evidence {i} " + "z" * 60 for i in range(30)))
cap = posts[0][2]["caption"]
check("photo caption spaced and within 1,024; the rest follows as a message",
      ok and len(posts) == 2 and len(cap) <= notify.CAPTION_MAX and cap.startswith("Head\n\nevidence 0")
      and "evidence 29" in posts[1][1]["text"], (len(posts), len(cap)))

posts.clear()
telegram_bot.requests.post = lambda url, json=None, timeout=None: posts.append(json) or R()
telegram_bot._send({"token": "t", "chat_id": "1"}, "Positions\nslot 1 QQQ 0.02 @ 612.1\nslot 2 HOOD 0.1 @ 120")
check("bot replies are spaced too", posts and posts[0]["text"] == "Positions\n\nslot 1 QQQ 0.02 @ 612.1\n\nslot 2 HOOD 0.1 @ 120",
      posts)

print("\n  ALL PASS" if not FAILS else f"\n  FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
