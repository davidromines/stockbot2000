"""One pace for every program that reads from the SEC, and a rest for all of them after a refusal."""
import runtime  # noqa: F401
import tempfile
import types
from pathlib import Path

import sec_gate

FAILS = []


def check(name, ok, detail=""):
    print(f"  {'ok  ' if ok else 'FAIL'}  {name}" + (f"  [{detail}]" if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


clock = [1_000_000.0]


def sleep(s):
    clock[0] += s


sec_gate.time = types.SimpleNamespace(time=lambda: clock[0], sleep=sleep)
sec_gate.FILE = str(Path(tempfile.mkdtemp()) / "turn")

went = []
for _ in range(20):
    sec_gate.turn()
    went.append(clock[0])
gaps = [b - a for a, b in zip(went, went[1:])]
check("requests are at least the pace apart", min(gaps) >= sec_gate.PACE - 0.002, min(gaps))
check("and no slower than that", max(gaps) <= sec_gate.PACE + 0.002, max(gaps))
check("the pace is under the SEC's ten a second", 1 / sec_gate.PACE < 8)


class Answer:
    def __init__(self, status):
        self.status_code = status

    def close(self):
        pass


answers, asked = [429, 200], []


def get(url, **kw):
    asked.append((clock[0], url, kw))
    return Answer(answers.pop(0))


r = sec_gate.ask(get, "u", timeout=5)
check("a refused request is asked again", r.status_code == 200 and len(asked) == 2 and asked[1][1:] == ("u", {"timeout": 5}), asked)
check("after the whole rest", asked[1][0] - asked[0][0] >= sec_gate.REST - 0.01, asked[1][0] - asked[0][0])

sec_gate.refused()
began = clock[0]
sec_gate.turn()
check("another program waits for the end of the rest too", clock[0] - began >= sec_gate.REST - 0.01, clock[0] - began)

sec_gate.refused()
until, more = clock[0] + sec_gate.REST, [True]


def disturbed(s):
    clock[0] += s
    if more and more.pop():
        sec_gate._next(clock[0], sec_gate.REST)                 # refused again while this one slept


sec_gate.time.sleep = disturbed
sec_gate.turn()
check("a rest made longer meanwhile is kept", clock[0] >= until + sec_gate.REST - 0.01, clock[0] - until)
sec_gate.time.sleep = sleep

Path(sec_gate.FILE).write_text(str(clock[0] + 1e6))
began = clock[0]
sec_gate.turn()
check("a clock set back does not stop everything", clock[0] - began < 1)
Path(sec_gate.FILE).write_text("nonsense")
sec_gate.turn()
check("a damaged file does not either", clock[0] - began < 2)

root = Path(sec_gate.__file__).resolve().parent
alone = [p.name for p in root.glob("*.py") if p.name != "sec_gate.py" and "sec.gov" in (t := p.read_text())
         and any(w in t for w in ("requests.get(", "urlopen(", "session.get(\"", " s.get(")) and "sec_gate" not in t]
check("every program that reads from the SEC takes its turn", not alone, alone)

print("\n  ALL PASS" if not FAILS else f"\n  {len(FAILS)} FAILED: {FAILS}")
raise SystemExit(1 if FAILS else 0)
