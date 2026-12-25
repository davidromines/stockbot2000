"""pm_maker.py: what an offer and a bid earn, which rounds count, and that the verdict is taken on the second month."""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import runtime  # noqa: E402,F401
import numpy as np  # noqa: E402
import pm_maker as pm  # noqa: E402

FAILED = []


def check(name, ok, detail=""):
    print(f"  {'PASS' if ok else 'FAIL'}  {name}{'' if ok else f'  {detail}'}")
    if not ok:
        FAILED.append(name)


# (first, high, low, end)
x = np.array([[50, 60, 40, 100],      # both taken: two cents, whatever the end
              [50, 99, 50, 100],      # only the offer, and it ends Up: 51 - 100
              [50, 51, 1, 0],         # offer only touched; bid taken and it ends Down: 0 - 49
              [50, 51, 49, 100]])     # both only touched
g, s, b = pm.gains(x, "cost", 1)
check("through", g.tolist() == [2, -49, -49, 0] and s.tolist() == [True, True, False, False], g)
check("touch", pm.gains(x, "cost", 1, 0)[0].tolist() == [2, -49, 2, 2], pm.gains(x, "cost", 1, 0)[0])
y = np.array([[30, 40, 10, 0]])
check("the centre moves with the first trade", pm.gains(y, "open", 5)[0].tolist() == [10] and pm.gains(y, "cost", 5)[0].tolist() == [-45])
check("288 rounds a day", len(pm.rounds("a", 300, "2026-11-01", "2026-11-02")) == 288 and pm.rounds("a", 300)[0] == "a-2026-10-28-0000z")

# a fair coin that moves one cent at a time: nothing to earn at the touch, a loss of about a cent an order when it must trade beyond
rng = np.random.default_rng(1)
walk = []
for _ in range(6000):
    p, hi, lo = 50, 50, 50
    while 0 < p < 100:
        p += 1 if rng.random() < .5 else -1
        hi, lo = max(hi, p), min(lo, p)
    walk.append((50, min(hi, 99), max(lo, 1), p))
walk = np.array(walk)
days = {f"2026-{m}-{d:02d}": walk[i::40] for i, (m, d) in enumerate([(11, k) for k in range(1, 21)] + [(12, k) for k in range(1, 21)])}
m0, m1 = pm.measure(days, "cost", 2, 0), pm.measure(days, "cost", 2)
check("a fair game pays nothing at the touch", abs(m0["t"]) < 3, m0)
check("and costs when the price must go beyond", m1["mean"] < -1, m1)

win = {d: np.tile([[50, 60, 40, 100]], (20, 1)) + np.array([[0, 0, 0, 0]]) for d in days}
for i, d in enumerate(win):
    win[d][:i % 5 + 1, 1] = 50                                   # some rounds never reach the offer: 100 - 49 instead of 2
v = pm.judge({k: win for k in pm.MARKETS})
check("a rule that pays everywhere passes", v["pass"], v["best"])
lose = {d: (w if d < pm.SPLIT else np.tile([[50, 99, 50, 100]], (20, 1))) for d, w in win.items()}
check("not when the second month loses", not pm.judge({k: lose for k in pm.MARKETS})["pass"])
check("not when another market loses", not pm.judge({k: (win if k == pm.MAIN else lose) for k in pm.MARKETS})["pass"])
check("the report has the verdict", "**PASS.**" in pm.render(v))

pm.STORE = Path(tempfile.mkdtemp()) / "r.jsonl"
rows = [["cpc-btc-updown-5m-2026-11-01-0000z", 50, 60, 40, 9.0, 1], ["cpc-btc-updown-5m-2026-11-01-0005z"],
        ["cpc-btc-updown-5m-2026-11-01-0010z", None, None, None, 0.0, 1], ["cpc-btc-updown-5m-2026-11-01-0015z", 50, 60, 40, 9.0, None],
        ["cpc-btc-updown-15m-2026-11-01-0000z", 50, 60, 40, 9.0, 0]]
pm.STORE.write_text("".join(json.dumps(r) + "\n" for r in rows))
got = pm.load("cpc-btc-updown-5m")
check("only rounds that traded and settled, of one market", list(got) == ["2026-11-01"] and got["2026-11-01"].tolist() == [[50, 60, 40, 100]], got)

print("FAILED: " + ", ".join(FAILED) if FAILED else "ok")
sys.exit(bool(FAILED))
