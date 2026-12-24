"""
What reaches the owner's phone, and what only gets written down (rebuilt 2026-12-24, Stage AH).

The phone gets three things, through Telegram:

    pnl_report.py      the daily and the weekly profit and loss report
    problem()          one line when something is broken, at most once a day for each problem

Everything else the system has to say goes through notify(), which appends a line to logs/events.log and sends nothing:
fills, new slot holders, drawdown notices, the Runner, options, crypto, backups.

A message that Telegram refuses is not recorded as sent, so the next run tries it again. STOCKBOT_QUIET=1 (set by
run_tests.sh) stops every send and every log line, so tests never message the owner.

    python notify.py --problem nightly "Last night's data run failed."
    python notify.py --log "text"
    python notify.py --test
"""
import runtime  # noqa: F401
import argparse
import fcntl
import json
import logging
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("notify")

ROOT = Path(__file__).resolve().parent
TELEGRAM_KEY = Path.home() / ".telegram"
EVENTS = ROOT / "logs" / "events.log"
SENT = ROOT / "data" / "notify_sent.json"      # {key: when}: what has gone out, so nothing goes twice
SENT_KEEP = 400
PT = ZoneInfo("America/Los_Angeles")

BUY_DOT = "\U0001F7E2"   # green circle: Telegram has no text colour
SELL_DOT = "\U0001F534"  # red circle
FLAT_DOT = "⚪"      # white circle

TELEGRAM_MAX = 4000           # Telegram's limit is 4,096 characters a message
MAX_PARTS = 6                 # a longer message is cut, never sent as a flood

# Two places find this one (the token refresh and the trader); one key and one text make it one message a day.
SIGN_IN = ("Robinhood sign-in expired. Trading stops until you sign in: "
           "./venv/bin/python robinhood_mcp.py --login")


def _telegram_creds():
    """Token and chat id from a 0600 file outside the repo, never from config."""
    if not TELEGRAM_KEY.exists():
        return None
    creds = {}
    for line in TELEGRAM_KEY.read_text().splitlines():
        if ":" in line:
            k, _, v = line.partition(":")
            creds[k.strip().lower()] = v.strip()
    if creds.get("token") and creds.get("chat_id"):
        return creds
    return None


_PART = re.compile(r"(?<!&lt)(?<!&gt)(?<!&amp)(?<!&quot); ")   # '; ' joins data points; an HTML entity's ';' does not


def for_phone(text) -> str:
    """One data point per paragraph (owner 2026-12-10: "paragraph spaces between each data point so its easier to see
    on a cell phone"): every line, and every '; '-joined part of a line, becomes its own paragraph with a blank line
    between. Indentation and runs of blank lines are dropped; a phone has no fixed-width columns to keep. The phone
    commands' replies use it; the reports are laid out by pnl_report.render."""
    parts = [p.strip() for line in str(text or "").splitlines() for p in _PART.split(line)]
    return "\n\n".join(p for p in parts if p)


def chunks(text: str, limit: int = TELEGRAM_MAX, max_parts: int = MAX_PARTS) -> list:
    """Split at paragraph breaks into pieces of at most `limit` characters (a paragraph longer than that is cut), at
    most `max_parts` of them; the last says so when anything was left out."""
    out, cur = [], ""
    for para in text.split("\n\n"):
        para = para[:limit]
        if cur and len(cur) + 2 + len(para) > limit:
            out.append(cur)
            cur = para
        else:
            cur = f"{cur}\n\n{para}" if cur else para
    if cur:
        out.append(cur)
    if len(out) > max_parts:
        note = "\n\n(cut: message too long for Telegram)"
        out = out[:max_parts]
        out[-1] = out[-1][:limit - len(note)] + note
    return out


def _post(c: dict, text: str) -> bool:
    try:
        r = requests.post(f"https://api.telegram.org/bot{c['token']}/sendMessage",
                          json={"chat_id": c["chat_id"], "text": text, "disable_web_page_preview": True}, timeout=30)
    except requests.RequestException as e:
        log.warning(f"telegram: {type(e).__name__}")
        return False
    if r.status_code != 200:
        log.warning(f"telegram: HTTP {r.status_code} {r.text[:200]}")
    return r.status_code == 200


def send(text: str) -> bool:
    """Put `text` on the owner's phone exactly as laid out. True only if all of it arrived."""
    if os.environ.get("STOCKBOT_QUIET"):
        return False
    c = _telegram_creds()
    return bool(c) and all([_post(c, part) for part in chunks(text)])


def was_sent(key: str) -> bool:
    try:
        return key in json.loads(SENT.read_text())
    except (OSError, ValueError):
        return False


def mark_sent(key: str) -> None:
    """Record `key` as sent. The trader, the reports and the nightly job can all write this file, so under a lock."""
    SENT.parent.mkdir(parents=True, exist_ok=True)
    with open(SENT, "a+") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.seek(0)
        try:
            d = json.loads(f.read() or "{}")
        except ValueError:
            d = {}
        d[key] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        f.seek(0)
        f.truncate()
        f.write(json.dumps(dict(list(d.items())[-SENT_KEEP:]), indent=0))


def problem(key: str, text: str) -> bool:
    """One line to the phone when something is broken: at most once a (Pacific) day for each `key`, so a caller may
    call this on every failing run. Logged every time. Never raises: a message must not stop the trader."""
    try:
        text = " ".join(str(text).split())
        notify("PROBLEM", text)
        day_key = f"problem {key} {datetime.now(PT).date()}"
        if was_sent(day_key):
            return False
        ok = send(f"PROBLEM: {text}")
        if ok:
            mark_sent(day_key)
        return ok
    except Exception as e:                                       # noqa: BLE001
        log.error(f"problem message failed: {type(e).__name__}: {e}")
        return False


def notify(title: str, body: str = "") -> list:
    """Write one line to logs/events.log. Nothing reaches the phone. Returns the channels used."""
    if os.environ.get("STOCKBOT_QUIET"):
        return []
    line = " | ".join(p for p in (" ".join(str(title).split()), " ".join(str(body).split())) if p)
    try:
        EVENTS.parent.mkdir(parents=True, exist_ok=True)
        with open(EVENTS, "a") as f:
            f.write(f"{datetime.now(timezone.utc):%Y-%m-%dT%H:%M:%SZ} {line}\n")
        return ["log"]
    except OSError as e:
        log.warning(f"events.log: {type(e).__name__}")
        return []


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    what = ap.add_mutually_exclusive_group(required=True)
    what.add_argument("--problem", nargs=2, metavar=("KEY", "TEXT"), help="to the phone, once a day for each KEY")
    what.add_argument("--log", metavar="TEXT", help="to logs/events.log only")
    what.add_argument("--test", action="store_true", help="send a test line to the phone")
    a = ap.parse_args(argv)
    if a.log:
        notify(a.log)
        return 0
    if a.problem:
        problem(*a.problem)
        return 0
    ok = send("Test message from Stockbot2000. Nothing is wrong.")
    print("sent" if ok else "NOT sent: no ~/.telegram, or Telegram refused it")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
