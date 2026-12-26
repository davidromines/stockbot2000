"""
One pace for every program here that reads from the SEC.

The SEC answers up to ten requests a second from one address and refuses an address that asks for more, until it has been quiet for ten
minutes. Each reader kept its own pace, so two at once were too fast together (2026-12-26: 1,300 refused in a few minutes, and asking on kept
the refusal going). The time of the next request now stands in one file: every process takes its turn there, and after a refusal all rest.

    r = sec_gate.ask(session.get, url, timeout=60)        # requests, or anything whose answer has a status_code
"""
import fcntl
import logging
import time

log = logging.getLogger("sec_gate")
FILE = "/tmp/stockbot2000_sec.turn"             # one for the machine, like the cron locks: worktrees share the address too
PACE = 0.15                                     # seconds between two requests, of all programs together
REST = 11 * 60                                  # quiet after a refusal
SOON = 5.0                                      # seconds; a longer wait is looked at again when it is over


def _next(now: float, rest: float = 0.0) -> tuple:
    """(when the caller may ask, whether that place is now the caller's). A place more than SOON away is not given out: the caller comes back."""
    with open(FILE, "a+") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.seek(0)
        try:
            at = float(f.read() or 0)
        except ValueError:
            at = 0.0
        if at > now + REST + 3600:              # the clock was set back
            at = 0.0
        at = max(at, now + rest)
        mine = at <= now + SOON
        f.seek(0)
        f.truncate()
        f.write(f"{at + PACE * mine:.3f}")
    return at, mine


def turn() -> None:
    """Wait until one more request may go out."""
    mine = False
    while not mine:
        now = time.time()
        at, mine = _next(now)
        time.sleep(max(0.0, at - now))


def refused() -> None:
    """The SEC said 429: every program rests."""
    log.warning(f"the SEC asks for fewer requests; resting {REST / 60:.0f} minutes")
    _next(time.time(), REST)


def ask(get, url: str, **kw):
    """get(url, **kw) in its turn. A refused request is asked once more, after the rest."""
    turn()
    r = get(url, **kw)
    if r.status_code == 429:
        r.close()
        refused()
        turn()
        r = get(url, **kw)
        if r.status_code == 429:
            refused()
    return r
