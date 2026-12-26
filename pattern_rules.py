"""
The pattern definitions behind patterns.py: candlesticks, chart patterns, trader setups, classic indicators. Stage AQ9b.

One published reading each, fixed before any run; nothing here was tuned. Long side only: this account cannot sell short,
so a pattern that calls for a fall is listed in config/strategy_catalogue.yaml as one we cannot trade. Where a book leaves
a number open the usual one is used (three per cent for "the same price", ten bars for "average").
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import numpy as np
import pandas as pd

from patterns import SWING, first, helper, over, pattern, rsi, s

# --- candlesticks (Nison 1991; Morris 2006; Bulkowski 2008; body and shadow sizes as in TA-Lib) ---------------------------
NISON, BULK, MORRIS = "Nison, Japanese Candlestick Charting Techniques", "Bulkowski, Encyclopedia of Candlestick Charts", "Morris, Candlestick Charting Explained"


def candle(name, why, source=BULK):
    return pattern("candle_" + name, "Candlesticks", source, why, hold=(5, 10), stop=2.5, look=40, league="mean_reversion")


@candle("hammer", "Sellers push the price far down in the day and lose it all by the close.", NISON)
def _(b):
    return b.short & (b.lo_sh > 2 * b.body) & b.no_up & b.down(1)


@candle("inverted_hammer", "Buyers try the upside for the first time after a fall.", NISON)
def _(b):
    return b.short & (b.up_sh > 2 * b.body) & b.no_lo & (b.o < s(b.c)) & b.down(1)


@candle("dragonfly_doji", "A long fall inside the day is taken back completely.", NISON)
def _(b):
    return b.doji & b.no_up & (b.lo_sh > 0.5 * b.avg_rng) & b.down(1)


@candle("bullish_engulfing", "One day of buying covers the whole body of the last down day.", NISON)
def _(b):
    return _engulf(b) & b.down(2)


def _engulf(b):
    return b.white & b.was(b.black) & (b.o <= s(b.c)) & (b.c >= s(b.o)) & (b.body > s(b.body))


@candle("bullish_harami", "A long down day is followed by a small day inside it: the selling dries up.", NISON)
def _(b):
    return _harami(b) & ~b.doji & b.down(2)


def _harami(b):
    return b.was(b.long & b.black) & b.short & (b.top < s(b.o)) & (b.bot > s(b.c))


@candle("harami_cross", "The harami with a doji: no side wins the second day.", NISON)
def _(b):
    return _harami(b) & b.doji & b.down(2)


@candle("piercing_line", "Opens at a new low and closes above the middle of the last down day.", NISON)
def _(b):
    return b.was(b.long & b.black) & b.white & b.long & (b.o < s(b.l)) & (b.c > s(b.mid)) & (b.c < s(b.o)) & b.down(2)


def _star(b):
    return b.was(b.long & b.black, 2) & b.was(b.short) & (s(b.top) < s(b.bot, 2)) & b.white & (b.c > s(b.mid, 2)) & b.down(3)


@candle("morning_star", "A long down day, a small day below it, then a strong day back into the first.", NISON)
def _(b):
    return _star(b) & ~b.was(b.doji)


@candle("morning_doji_star", "The morning star with a doji in the middle.", NISON)
def _(b):
    return _star(b) & b.was(b.doji)


@candle("abandoned_baby", "A doji left alone below a gap on each side: everyone who sold there is trapped.")
def _(b):
    return b.was(b.long & b.black, 2) & b.was(b.doji) & (s(b.h) < s(b.l, 2)) & (b.l > s(b.h)) & b.white & (b.c > s(b.mid, 2)) & b.down(3)


@candle("doji_star", "A doji gapping below a long down day: the fall loses its force.")
def _(b):
    return b.was(b.long & b.black) & b.doji & (b.top < s(b.bot)) & b.down(2)


@candle("tri_star", "Three dojis in a row after a fall, the middle one lowest.", MORRIS)
def _(b):
    return b.doji & b.was(b.doji) & b.was(b.doji, 2) & (s(b.top) < s(b.bot, 2)) & (b.bot > s(b.top)) & b.down(3)


@candle("three_white_soldiers", "Three strong days in a row, each opening inside the last one.", NISON)
def _(b):
    one = b.white & b.no_up & (b.body > 0.6 * b.avg_body) & (b.c > s(b.c)) & (b.o > s(b.o)) & (b.o <= s(b.c))
    return one & b.was(one) & b.was(b.white, 2) & b.down(3)


@candle("three_inside_up", "A harami confirmed by a close above the first day.", MORRIS)
def _(b):
    return b.was(_harami(b)) & b.white & (b.c > s(b.o, 2)) & b.down(3)


@candle("three_outside_up", "An engulfing day confirmed by a higher close.", MORRIS)
def _(b):
    return b.was(_engulf(b)) & b.white & (b.c > s(b.c)) & b.down(3)


@candle("tweezer_bottom", "Two days stop falling at the same low.", NISON)
def _(b):
    return b.was(b.black) & b.white & b.same(b.l, s(b.l)) & b.down(2)


@candle("belt_hold", "Opens on its low after a fall and climbs all day.", NISON)
def _(b):
    return b.white & b.long & b.no_lo & (b.o < s(b.c)) & b.down(1)


@candle("kicking", "A full down day, then a full up day that gaps over it.", MORRIS)
def _(b):
    full = b.long & b.no_up & b.no_lo
    return b.was(full & b.black) & full & b.white & (b.l > s(b.h))


@candle("counterattack", "Opens far lower and closes where yesterday closed.", NISON)
def _(b):
    return b.was(b.long & b.black) & b.long & b.white & b.same(b.c, s(b.c)) & b.down(2)


@candle("marubozu", "A long up day with no shadows: buyers in charge from open to close.")
def _(b):
    return b.white & b.long & b.no_up & b.no_lo


@candle("rising_three_methods", "A strong day, three small days resting inside it, a new high close.", NISON)
def _(b):
    rest = b.was(b.long & b.white, 4)
    for i in (1, 2, 3):
        rest &= b.was(b.short, i) & (s(b.top, i) < s(b.h, 4)) & (s(b.bot, i) > s(b.l, 4))
    return rest & (s(b.c) < s(b.c, 3)) & b.white & b.long & (b.c > s(b.c, 4)) & b.up(5)


@candle("mat_hold", "A strong day, a gap up that rests for three days above it, a new high.", MORRIS)
def _(b):
    rest = b.was(b.long & b.white, 4) & (s(b.bot, 3) > s(b.top, 4)) & b.was(b.black, 3)
    for i in (1, 2, 3):
        rest &= b.was(b.short, i) & (s(b.bot, i) > s(b.mid, 4))
    return rest & b.white & (b.c > s(b.hh(4))) & b.up(5)


@candle("upside_tasuki_gap", "A pullback that fails to close the gap up.", NISON)
def _(b):
    return (b.was(b.white, 2) & b.was(b.white) & (s(b.bot) > s(b.top, 2)) & b.black & (b.o < s(b.c)) & (b.o > s(b.o))
            & (b.c < s(b.o)) & (b.c > s(b.top, 2)) & b.up(3))


@candle("upside_gap_three_methods", "The gap up is filled at once and the uptrend goes on.", MORRIS)
def _(b):
    return (b.was(b.long & b.white, 2) & b.was(b.long & b.white) & (s(b.bot) > s(b.top, 2)) & b.black & (b.o < s(b.c)) & (b.o > s(b.o))
            & (b.c < s(b.c, 2)) & (b.c > s(b.o, 2)) & b.up(3))


@candle("side_by_side_white", "Two equal up days standing above a gap.", NISON)
def _(b):
    near = (b.o - s(b.o)).abs() <= 0.2 * b.avg_rng
    return b.was(b.white, 2) & b.was(b.white) & b.white & (s(b.bot) > s(b.top, 2)) & (b.bot > s(b.top, 2)) & near & b.up(3)


@candle("separating_lines", "A down day in an uptrend is ignored: the next opens where it began and rises.", NISON)
def _(b):
    return b.was(b.black) & b.white & b.long & b.no_lo & b.same(b.o, s(b.o)) & b.up(2)


@candle("three_line_strike", "Three down days wiped out by one up day.")
def _(b):
    fall = b.was(b.black, 3) & b.was(b.black, 2) & b.was(b.black) & (s(b.c, 2) < s(b.c, 3)) & (s(b.c) < s(b.c, 2))
    return fall & b.white & (b.o < s(b.c)) & (b.c > s(b.o, 3)) & b.down(4)


@candle("ladder_bottom", "Three falling days, a first try upward, then a gap up.", MORRIS)
def _(b):
    fall = b.was(b.black, 4) & b.was(b.black, 3) & b.was(b.black, 2) & (s(b.o, 3) < s(b.o, 4)) & (s(b.o, 2) < s(b.o, 3)) & (s(b.c, 3) < s(b.c, 4)) & (s(b.c, 2) < s(b.c, 3))
    return fall & b.was(b.black & ~b.no_up) & b.white & (b.o > s(b.o)) & (b.c > s(b.h)) & b.down(5)


@candle("matching_low", "Two down days close at the same price: that price holds.", MORRIS)
def _(b):
    return b.was(b.long & b.black) & b.black & b.same(b.c, s(b.c)) & b.down(2)


@candle("homing_pigeon", "A small down day inside a long one: the selling shrinks.", MORRIS)
def _(b):
    return b.was(b.long & b.black) & b.black & b.short & (b.o < s(b.o)) & (b.c > s(b.c)) & b.down(2)


@candle("stick_sandwich", "An up day between two down days that close at the same price.", MORRIS)
def _(b):
    return b.was(b.black, 2) & b.was(b.white) & (s(b.l) > s(b.c, 2)) & b.black & b.same(b.c, s(b.c, 2)) & b.down(3)


@candle("three_stars_in_the_south", "Three down days, each smaller, with higher lows.", MORRIS)
def _(b):
    return (b.was(b.long & b.black, 2) & (s(b.lo_sh, 2) > s(b.body, 2)) & b.was(b.black) & (s(b.body) < s(b.body, 2)) & (s(b.l) > s(b.l, 2))
            & b.black & b.short & (b.h < s(b.h)) & (b.l > s(b.l)) & b.down(3))


@candle("unique_three_river", "A new low is rejected and a small up day follows below it.", MORRIS)
def _(b):
    return (b.was(b.long & b.black, 2) & b.was(b.black) & (s(b.o) < s(b.o, 2)) & (s(b.c) > s(b.c, 2)) & (s(b.l) < s(b.l, 2))
            & b.white & b.short & (b.c < s(b.c)) & (b.l > s(b.l)) & b.down(3))


@candle("breakaway", "A gap down runs for days and one up day closes back inside the gap.", MORRIS)
def _(b):
    return (b.was(b.long & b.black, 4) & b.was(b.black, 3) & (s(b.top, 3) < s(b.bot, 4)) & (s(b.c, 2) < s(b.c, 3)) & (s(b.c) < s(b.c, 2))
            & b.white & b.long & (b.c > s(b.o, 3)) & (b.c < s(b.c, 4)) & b.down(5))


@candle("concealing_baby_swallow", "Two full down days, then a day that hides the next one: the last sellers.", MORRIS)
def _(b):
    full = b.black & b.no_up & b.no_lo
    return b.was(full, 3) & b.was(full, 2) & b.was(b.black) & (s(b.o) < s(b.c, 2)) & (s(b.h) > s(b.c, 2)) & b.black & (b.h > s(b.h)) & (b.l < s(b.l)) & b.down(4)


@candle("last_engulfing_bottom", "A big down day covers an up day late in a fall: the final push.")
def _(b):
    return b.was(b.white) & b.black & (b.o >= s(b.c)) & (b.c <= s(b.o)) & (b.body > s(b.body)) & b.down(2)


# --- chart patterns from swing points (Edwards and Magee 1948; Bulkowski 2005) -------------------------------------------
CHARTS = "Bulkowski, Encyclopedia of Chart Patterns"
WAIT = 40                 # sessions a finished shape may wait for its break


def chart(name, why, source=CHARTS, look=200, hold=(20, 40), touch=False):
    def add(find):
        pattern("chart_" + name, "Chart patterns", source, why, hold=hold, stop=3.0, look=look, league="momentum")(lambda b: b.breaks(find, touch))
        return find
    return add


def _close(a, b, by):
    return abs(a / b - 1) <= by


def _peak(h, a, b):
    """(bar, price) of the highest high from bar a to bar b."""
    k = a + int(h[a:b + 1].argmax())
    return k, float(h[k])


def _known(points, bar, n):
    """The last n swing points confirmed by `bar`, oldest first."""
    got = [i for i in points if i + SWING <= bar][-n:]
    return got if len(got) == n else None


def _shapes(h, l, hi, lo, n, span=120):                                  # noqa: E741
    """At every confirmed swing: (that day, the last n swing highs, the last n swing lows), all inside `span` sessions."""
    ih = il = 0
    for at in sorted({i + SWING for i in hi} | {i + SWING for i in lo}):
        while ih < len(hi) and hi[ih] + SWING <= at:
            ih += 1
        while il < len(lo) and lo[il] + SWING <= at:
            il += 1
        if ih >= n and il >= n and at - min(hi[ih - n], lo[il - n]) <= span:
            yield at, hi[ih - n:ih], lo[il - n:il]


def _line(h, a, b):
    """The line through the swing points at bars a and b, as (bar, price, slope)."""
    return b, float(h[b]), (h[b] - h[a]) / (b - a)


@chart("double_bottom", "The same low holds twice; the buyers who waited come in above the peak between.")
def _(h, l, c, hi, lo):                                                  # noqa: E741
    for m in range(1, len(lo)):
        i = lo[m]
        for j in reversed(lo[max(0, m - 4):m]):
            if not 10 <= i - j <= 90 or not _close(l[i], l[j], .03):
                continue
            low, (_, top) = min(l[i], l[j]), _peak(h, j, i)
            if top >= 1.10 * low and l[j:i + 1].min() >= .99 * low:
                yield i + SWING, top, low, i + WAIT
                break


@chart("triple_bottom", "The same low holds three times.")
def _(h, l, c, hi, lo):                                                  # noqa: E741
    for x, y, z in zip(lo, lo[1:], lo[2:]):
        low = min(l[x], l[y], l[z])
        if 20 <= z - x <= 160 and max(l[x], l[y], l[z]) <= 1.03 * low:
            yield z + SWING, _peak(h, x, z)[1], low, z + WAIT


@chart("inverse_head_and_shoulders", "A last low fails to hold the price down; the neckline break shows the turn.")
def _(h, l, c, hi, lo):                                                  # noqa: E741
    for x, y, z in zip(lo, lo[1:], lo[2:]):
        if 15 <= z - x <= 160 and l[y] < .98 * min(l[x], l[z]) and _close(l[x], l[z], .05):
            yield z + SWING, max(_peak(h, x, y)[1], _peak(h, y, z)[1]), l[y], z + WAIT


@chart("three_rising_valleys", "Three higher lows, then a close above all of it.")
def _(h, l, c, hi, lo):                                                  # noqa: E741
    for x, y, z in zip(lo, lo[1:], lo[2:]):
        if z - x <= 160 and l[y] > 1.01 * l[x] and l[z] > 1.01 * l[y]:
            yield z + SWING, _peak(h, x, z)[1], l[z], z + WAIT


@chart("ascending_triangle", "Buyers pay more each time while the sellers stay at one price.")
def _(h, l, c, hi, lo):                                                  # noqa: E741
    for at, (a, b), (x, y) in _shapes(h, l, hi, lo, 2):
        if _close(h[a], h[b], .015) and l[y] > 1.02 * l[x]:
            yield at, max(h[a], h[b]), l[y], at + WAIT


@chart("symmetrical_triangle", "Lower highs and higher lows meet; the break shows which side was stronger.")
def _(h, l, c, hi, lo):                                                  # noqa: E741
    for at, (a, b), (x, y) in _shapes(h, l, hi, lo, 2):
        if h[b] < .985 * h[a] and l[y] > 1.015 * l[x]:
            yield at, _line(h, a, b), l[y], at + 20


@chart("descending_triangle_up", "A floor holds against lower highs and the price breaks the falling line.")
def _(h, l, c, hi, lo):                                                  # noqa: E741
    for at, (a, b), (x, y) in _shapes(h, l, hi, lo, 2):
        if h[b] < .98 * h[a] and _close(l[x], l[y], .015):
            yield at, _line(h, a, b), min(l[x], l[y]), at + 20


@chart("falling_wedge", "Highs fall faster than lows: the sellers are running out.")
def _(h, l, c, hi, lo):                                                  # noqa: E741
    for at, (a, b), (x, y) in _shapes(h, l, hi, lo, 2):
        top, base = _line(h, a, b), _line(l, x, y)
        if top[2] / h[a] < 1.5 * base[2] / l[x] < 0:
            yield at, top, .98 * l[y], at + 20


@chart("rectangle", "The price leaves a flat range through the top.")
def _(h, l, c, hi, lo):                                                  # noqa: E741
    for at, (a, b), (x, y) in _shapes(h, l, hi, lo, 2):
        top, low = max(h[a], h[b]), min(l[x], l[y])
        if _close(h[a], h[b], .02) and _close(l[x], l[y], .02) and top >= 1.05 * low:
            yield at, top, low, at + WAIT


@chart("broadening_bottom", "Wider swings both ways end with a close above the last high.")
def _(h, l, c, hi, lo):                                                  # noqa: E741
    for at, (a, b), (x, y) in _shapes(h, l, hi, lo, 2):
        if h[b] > 1.01 * h[a] and l[y] < .99 * l[x]:
            yield at, h[b], l[y], at + WAIT


@chart("diamond_bottom", "Swings widen, then narrow; the break of the upper right side.")
def _(h, l, c, hi, lo):                                                  # noqa: E741
    for at, (a, b, d), (x, y, z) in _shapes(h, l, hi, lo, 3, 160):
        if h[b] > h[a] and h[b] > h[d] and l[y] < l[x] and l[y] < l[z]:
            yield at, _line(h, b, d), l[z], at + 20


@chart("cup_with_handle", "A long rounded rest, a short last shake-out, then a new high.", "O'Neil, How to Make Money in Stocks", look=420)
def _(h, l, c, hi, lo):                                                  # noqa: E741
    for m, i in enumerate(hi):
        for j in reversed(hi[:m]):
            if i - j > 325:
                break
            if i - j < 35 or not _close(h[i], h[j], .05) or h[j + 1:i].max(initial=0) > 1.02 * max(h[i], h[j]):
                continue
            k = j + int(l[j:i + 1].argmin())
            if .12 <= 1 - l[k] / min(h[i], h[j]) <= .40 and .15 <= (k - j) / (i - j) <= .85:
                yield i + SWING, float(h[i]), h[i] - (h[i] - l[k]) / 2, i + 30
                break


@chart("one_two_three", "A low, a rally, a higher low, then the rally's high is passed (also the third Elliott wave).", "Sperandeo, Trader Vic")
def _(h, l, c, hi, lo):                                                  # noqa: E741
    for x, y in zip(lo, lo[1:]):
        k, top = _peak(h, x, y)
        if y - x <= 90 and .38 <= (top - l[y]) / (top - l[x]) <= .79 and top >= 1.05 * l[x]:
            yield y + SWING, top, l[y], y + WAIT


@chart("elliott_wave_five", "After waves one to four the last leg up starts at a close above wave three.", "Frost and Prechter, Elliott Wave Principle", look=260)
def _(h, l, c, hi, lo):                                                  # noqa: E741
    for x, y, z in zip(lo, lo[1:], lo[2:]):
        (_, one), (_, three) = _peak(h, x, y), _peak(h, y, z)
        if z - x <= 200 and l[y] > l[x] and three > one and l[z] > one and three - l[y] >= one - l[x]:
            yield z + SWING, three, l[z], z + WAIT


@chart("fibonacci_618", "A pullback to 61.8 per cent of the last rise that is bought the same day.", "Fibonacci retracement, as commonly taught", touch=True, hold=(10, 20))
def _(h, l, c, hi, lo):                                                  # noqa: E741
    for i in hi:
        x = [j for j in lo if j < i][-1:]
        if x and h[i] >= 1.10 * l[x[0]]:
            yield i + SWING, h[i] - .618 * (h[i] - l[x[0]]), .98 * l[x[0]], i + 30


def _harmonic(b_low, b_high, d):
    """X low, A high, B low, C high, then a fall to D = A - d x (A - X)."""
    def find(h, l, c, hi, lo):                                           # noqa: E741
        for i in hi:                                                     # C
            x = [j for j in lo if j < i][-2:]
            if len(x) < 2:
                continue
            _, a = _peak(h, x[0], x[1])
            leg = a - l[x[0]]
            back, up = (a - l[x[1]]) / leg, (h[i] - l[x[1]]) / max(a - l[x[1]], 1e-9)
            if leg >= .05 * l[x[0]] and b_low <= back <= b_high and .382 <= up <= .886:
                level = a - d * leg
                if level > 0:
                    yield i + SWING, 1.01 * level, .95 * level, i + WAIT
    return find


for _n, _lo, _hi, _d, _why in (("gartley", .57, .67, .786, "a fall to 78.6 per cent of the first leg"), ("bat", .382, .50, .886, "a fall to 88.6 per cent of the first leg"),
                               ("butterfly", .74, .83, 1.27, "a fall past the first low to 127 per cent"), ("crab", .382, .618, 1.618, "a fall past the first low to 161.8 per cent")):
    chart("harmonic_" + _n, f"Harmonic pattern: {_why}, bought when it turns up the same day.", "Gartley 1935; Carney, Harmonic Trading", touch=True, hold=(10, 20))(_harmonic(_lo, _hi, _d))


@chart("abcd", "Two equal legs down; the second ends where the first one's length says.", "Gartley 1935", touch=True, hold=(10, 20))
def _(h, l, c, hi, lo):                                                  # noqa: E741
    for a, i in zip(hi, hi[1:]):
        k = a + int(l[a:i + 1].argmin())
        leg = h[a] - l[k]
        if leg > .05 * l[k] and .382 <= (h[i] - l[k]) / leg <= .886 and h[i] - leg > 0:
            yield i + SWING, 1.01 * (h[i] - leg), .95 * (h[i] - leg), i + WAIT


@chart("wolfe_wave", "A fifth point dips under a falling wedge's lower line and closes back above it.", "Wolfe, in Raschke and Connors, Street Smarts", touch=True, hold=(10, 20))
def _(h, l, c, hi, lo):                                                  # noqa: E741
    for at, (a, b), (x, y) in _shapes(h, l, hi, lo, 2):
        if x < a < y < b and l[y] < l[x] and l[x] < h[b] < h[a]:
            yield at, _line(l, x, y), .93 * l[y], at + WAIT


# --- chart patterns that need no swing points ----------------------------------------------------------------------------
def shape(name, why, source=CHARTS, **kw):
    return pattern("chart_" + name, "Chart patterns", source, why, **{"hold": (10, 20), "stop": 3.0, "league": "momentum", "look": 120, **kw})


@shape("rounding_bottom", "Selling fades over months and buying returns as slowly.", hold=(20, 40), look=160)
def _(b):
    n = 120                                                              # a parabola fitted to the last 120 closes
    x = np.log(b.c)
    t = np.linspace(-1, 1, n)
    p1, p2 = t / np.sqrt((t ** 2).sum()), t ** 2 - (t ** 2).mean()
    p2 = p2 / np.sqrt((p2 ** 2).sum())
    a1 = sum(p1[i] * s(x, n - 1 - i) for i in range(n))
    a2 = sum(p2[i] * s(x, n - 1 - i) for i in range(n))
    fit = (a1 ** 2 + a2 ** 2) / (x.rolling(n).var(ddof=0) * n)
    turn = -a1 * p1[-1] / (2 * a2 * (p2[-1] - p2.min()))                 # where the parabola is lowest, -1 to 1
    return first((a2 > 0) & (fit > .8) & (turn.abs() < .4) & (b.c > s(b.c, n - 1)))


@shape("bull_flag", "A fast rise, ten quiet days that give little back, then a new high.")
def _(b):
    pole = s(b.c, 11) - s(b.c, 26)
    return first((pole > .2 * s(b.c, 26)) & (s(b.ll(10)) > s(b.c, 11) - .5 * pole) & (s(b.hh(10)) < s(b.c, 11) * 1.05) & (b.c > s(b.hh(10))))


@shape("pennant", "A fast rise, then a range that narrows day by day, then a new high.")
def _(b):
    pole = s(b.c, 11) - s(b.c, 26)
    narrow = (s(b.hh(5)) - s(b.ll(5))) < .6 * (s(b.hh(5), 6) - s(b.ll(5), 6))
    return first((pole > .2 * s(b.c, 26)) & (s(b.ll(10)) > s(b.c, 11) - .5 * pole) & narrow & (b.c > s(b.hh(5))))


@shape("high_tight_flag", "The price doubles in two months, gives back under a quarter, and breaks out.", hold=(20, 40))
def _(b):
    top = s(b.hh(15))
    return first((s(b.c, 16) > 1.9 * s(b.ll(40), 16)) & (s(b.ll(15)) > .75 * top) & (b.c > top))


@shape("flat_base", "Five weeks inside fifteen per cent near the high, then a close above it.", "O'Neil, How to Make Money in Stocks", hold=(20, 40))
def _(b):
    top = s(b.hh(25))
    return first((s(b.ll(25)) > .85 * top) & (top > s(b.hh(60), 26)) & (b.c > top) & (b.v > 1.4 * s(b.sma(50, "v"))))


@shape("island_reversal", "A gap down leaves an island and a gap up leaves its sellers behind.", hold=(5, 10, 20), league="mean_reversion")
def _(b):
    out = pd.DataFrame(False, index=b.c.index, columns=b.c.columns)
    for k in range(1, 11):
        top = s(b.hh(k))
        out |= (top < s(b.l, k + 1)) & (b.l > top)
    return first(out) & b.down(1)


@shape("gap_up_breakout", "News lifts the price out of its range in one step, on heavy volume.")
def _(b):
    return (b.l > 1.01 * s(b.h)) & (b.c > s(b.hh(50))) & (b.v > 1.5 * s(b.sma(50, "v")))


@shape("gap_down_reversal", "A gap down is bought all day.", hold=(5, 10), league="mean_reversion", also="price_above_sma200")
def _(b):
    return (b.o < .98 * s(b.l)) & (b.c > b.o) & (b.c > (b.h + b.l) / 2)


def _block(b, k):
    """High and low of the five sessions ending 5 x k sessions ago."""
    return s(b.hh(5), 5 * k), s(b.ll(5), 5 * k)


@shape("pipe_bottom", "Two weeks side by side spike down to the same low.", hold=(10, 20, 40), league="mean_reversion")
def _(b):
    (h1, l1), (h2, l2), (_, l3) = _block(b, 1), _block(b, 2), _block(b, 3)
    return first(((l1 / l2 - 1).abs() < .02) & (l1 < .95 * l3) & (l2 < .95 * l3) & (b.c > h1.where(h1 > h2, h2)))


@shape("horn_bottom", "Two weekly spikes down with one week between them.", hold=(10, 20, 40), league="mean_reversion")
def _(b):
    (h1, l1), (h2, l2), (h3, l3), (_, l4) = (_block(b, k) for k in (1, 2, 3, 4))
    return first(((l1 / l3 - 1).abs() < .02) & (l2 > 1.02 * l1) & (l2 > 1.02 * l3) & (l3 < .95 * l4) & (b.c > h1.where(h1 > h2, h2)))


@shape("v_bottom", "A steep fall turns in one day and takes back a third of itself in a week.", hold=(5, 10, 20), league="mean_reversion")
def _(b):
    fall = s(b.hh(20), 6) - b.ll(6)
    return first((fall > .25 * s(b.hh(20), 6)) & (s(b.ll(20), 6) > b.ll(6)) & (b.c > b.ll(6) + .38 * fall))


# --- trader setups --------------------------------------------------------------------------------------------------------
def setup(name, source, why, **kw):
    return pattern("setup_" + name, "Trader setups", source, why, **{"hold": (10, 20), "look": 80, "league": "momentum", **kw})


@helper("under_ema20")
def _(b):
    return b.c < b.ema(20)


@helper("under_sma150", 200)
def _(b):
    return b.c < b.sma(150)


@helper("under_low10")
def _(b):
    return b.c < s(b.ll(10))


@helper("under_low20")
def _(b):
    return b.c < s(b.ll(20))


@helper("over_sma5")
def _(b):
    return b.c > b.sma(5)


@helper("over_high7")
def _(b):
    return b.c >= b.c.rolling(7).max()


@helper("over_yesterday")
def _(b):
    return b.c > s(b.h)


@helper("over_mean20")
def _(b):
    return b.c > b.sma(20)


@setup("darvas_box", "Darvas, How I Made $2,000,000 in the Stock Market", "A year's high rests in a box for days and leaves it through the top.", hold=(20, 60), stop=3.0, look=420)
def _(b):
    year = (b.h >= b.hh(252)).to_numpy()

    def find(h, l, c, hi, lo):                                           # noqa: E741
        j, n = find.j, len(c)
        find.j += 1
        for i in np.flatnonzero(year[:n, j]):
            if i + 4 >= n or h[i + 1:i + 4].max() >= h[i]:
                continue                                                 # the top must hold three days
            for k in range(i + 1, min(i + 30, n - 3)):
                if h[k:k + 4].max() > h[i]:
                    break
                if l[k] <= l[i + 1:k + 1].min() and l[k + 1:k + 4].min() > l[k]:
                    yield k + 3, h[i], l[k], k + 60
                    break
    find.j = 0
    return b.breaks(find)


@setup("trend_template", "Minervini, Trade Like a Stock Market Wizard", "Price over rising 50-, 150- and 200-day averages, near the high: a stage-two leader.",
       hold=(20, 60), stop=3.0, look=420)
def _(b):
    a, m, z = b.sma(50), b.sma(150), b.sma(200)
    return first((b.c > a) & (a > m) & (m > z) & (z > s(z, 21)) & (b.c > 1.3 * b.ll(252)) & (b.c > .75 * b.hh(252)))


@setup("vcp", "Minervini, Trade Like a Stock Market Wizard", "Each pullback is smaller than the last and volume dries up, then the price breaks out.", hold=(20, 60), look=420)
def _(b):
    a, m, z = b.sma(50), b.sma(150), b.sma(200)
    wide = lambda n, k: s((b.hh(n) - b.ll(n)) / b.hh(n), k)             # noqa: E731
    tight = (wide(10, 1) < .5 * wide(20, 11)) & (wide(20, 11) < .8 * wide(20, 31)) & (s(b.sma(10, "v")) < s(b.sma(50, "v")))
    return first((b.c > a) & (a > m) & (m > z) & tight & (b.c > s(b.hh(10))))


@setup("weinstein_stage_two", "Weinstein, Secrets for Profiting in Bull and Bear Markets", "A six-month high over a rising 30-week average, on twice the usual volume.",
       hold=(60, 120), stop=4.0, exit="under_sma150", look=260)
def _(b):
    return first((b.c > s(b.hh(130))) & (b.c > b.sma(150)) & (b.sma(150) > s(b.sma(150), 20)) & (b.sma(5, "v") > 2 * s(b.sma(50, "v"), 5)))


@setup("turtle_20", "Dennis and Eckhardt, the Turtle rules, system one", "A 20-day breakout, sold at a 10-day low.", hold=(120,), stop=2.0, exit="under_low10")
def _(b):
    return first(b.c > s(b.hh(20)))


@setup("turtle_55", "Dennis and Eckhardt, the Turtle rules, system two", "A 55-day breakout, sold at a 20-day low.", hold=(120,), stop=2.0, exit="under_low20", look=100)
def _(b):
    return first(b.c > s(b.hh(55)))


@setup("turtle_soup", "Raschke and Connors, Street Smarts", "A new 20-day low fails the same day and traps the breakout sellers.", hold=(5, 10), league="mean_reversion")
def _(b):
    low = s(b.ll(20))
    return (b.l < low) & (s(b.ll(3)) > low) & (b.c > low)


@setup("wyckoff_spring", "Wyckoff method", "The price dips under a three-month range, finds no sellers and closes back inside.", league="mean_reversion", look=120)
def _(b):
    low, top = s(b.ll(60)), s(b.hh(60))
    return (top < 1.3 * low) & (b.l < low) & (b.c > low) & (b.c > (b.h + b.l) / 2)


@setup("wyckoff_selling_climax", "Wyckoff method", "Panic volume on the widest day of a fall, closing off its low.", hold=(5, 10, 20), league="mean_reversion")
def _(b):
    return (b.v > 3 * s(b.sma(50, "v"))) & (b.rng > 2 * s(b.atr(20))) & (b.l < s(b.ll(20))) & (b.c > (b.h + b.l) / 2)


@setup("wyckoff_sign_of_strength", "Wyckoff method", "A wide up day on big volume carries the price out of a flat range.", look=120)
def _(b):
    top = s(b.hh(60))
    return (top < 1.3 * s(b.ll(60))) & (b.c > top) & (b.rng > 1.5 * s(b.atr(20))) & (b.v > 2 * s(b.sma(50, "v")))


@setup("oops", "Williams, Long-Term Secrets to Short-Term Trading", "Opens under yesterday's low in fear and closes back above it.", hold=(3, 5), league="mean_reversion")
def _(b):
    return (b.o < s(b.l)) & (b.c > s(b.l)) & b.was(b.black)


@setup("range_expansion", "Williams, Long-Term Secrets to Short-Term Trading", "The day travels more than a whole usual range up from its open.", hold=(3, 5, 10))
def _(b):
    return (b.c - b.o) > s(b.atr(10))


@setup("nr7", "Crabel, Day Trading with Short-Term Price Patterns", "The narrowest day of seven is followed by a close above it.", hold=(5, 10), also="price_above_sma50")
def _(b):
    return b.was(b.rng <= b.rng.rolling(7).min()) & (b.c > s(b.h))


@setup("inside_day", "Crabel, Day Trading with Short-Term Price Patterns", "A day inside the one before is followed by a close above it.", hold=(5, 10), also="price_above_sma50")
def _(b):
    return (s(b.h) < s(b.h, 2)) & (s(b.l) > s(b.l, 2)) & (b.c > s(b.h))


@setup("hikkake", "Chesler 2003", "An inside day breaks down, traps the sellers and turns up through its high within three days.", hold=(5, 10), league="mean_reversion")
def _(b):
    out = pd.DataFrame(False, index=b.c.index, columns=b.c.columns)
    for k in (1, 2, 3):
        fake = (s(b.h, k + 1) < s(b.h, k + 2)) & (s(b.l, k + 1) > s(b.l, k + 2)) & (s(b.h, k) < s(b.h, k + 1)) & (s(b.l, k) < s(b.l, k + 1))
        quiet = s(b.c.rolling(k).max()) <= s(b.h, k + 1)
        out |= fake & quiet & (b.c > s(b.h, k + 1))
    return out


@setup("key_reversal", "Edwards and Magee, Technical Analysis of Stock Trends", "A new low, then a close above yesterday's high on the same day.", hold=(5, 10), league="mean_reversion")
def _(b):
    return (b.l < s(b.ll(20))) & (b.c > s(b.h))


@setup("holy_grail", "Raschke and Connors, Street Smarts", "The first pullback to the 20-day average in a strong trend.", hold=(5, 10), look=120)
def _(b):
    p, m, adx = b.dmi
    return (s(adx) > 30) & (p > m) & (s(b.l) <= s(b.ema(20))) & (b.c > s(b.h))


@setup("the_anti", "Raschke and Connors, Street Smarts", "The fast stochastic hooks back up in the direction of the slow one.", hold=(3, 5, 10))
def _(b):
    k = (100 * (b.c - b.ll(7)) / (b.hh(7) - b.ll(7)).replace(0, np.nan)).rolling(4).mean()
    d = k.rolling(10).mean()
    return (d > s(d, 3)) & (s(k) < s(k, 2)) & (s(k, 2) < s(k, 3)) & (k > s(k))


@setup("elder_triple_screen", "Elder, Trading for a Living", "The weekly trend is up, the daily force index dips below zero, and yesterday's high is passed.", hold=(5, 10, 20), look=160)
def _(b):
    force = (b.c.diff() * b.v).ewm(span=2, adjust=False).mean()
    return (b.ema(65) > s(b.ema(65), 5)) & (s(force) < 0) & (b.c > s(b.h))


@setup("elder_impulse", "Elder, Come Into My Trading Room", "The 13-day average and the MACD histogram turn up together.", exit="under_ema20", look=160)
def _(b):
    return first((b.ema(13) > s(b.ema(13))) & (b.macd_hist > s(b.macd_hist)) & (b.ema(65) > s(b.ema(65), 5)))


@setup("pocket_pivot", "Morales and Kacher, Trade Like an O'Neil Disciple", "An up day with more volume than any down day of the last ten, close to the 10-day average.",
       hold=(20, 40), also="price_above_sma50")
def _(b):
    sold = b.v.where(b.c < s(b.c), 0.0)
    return (b.c > s(b.c)) & (b.v > s(sold.rolling(10).max())) & (b.c > b.ema(10)) & (b.l <= 1.02 * b.ema(10))


@setup("buyable_gap_up", "Morales and Kacher, Trade Like an O'Neil Disciple", "A gap of most of a usual day's range on heavy volume that holds.", hold=(20, 40), also="price_above_sma50")
def _(b):
    return (b.o > s(b.c) + .75 * s(b.atr(40))) & (b.v > 1.5 * s(b.sma(50, "v"))) & (b.c > (b.h + b.l) / 2) & (b.c > 1.03 * s(b.c))


def _count(x):
    """How many bars in a row x has been true, today included."""
    n = x.astype(float).cumsum()
    return n - n.where(~x).ffill().fillna(0)


@setup("rsi2", "Connors and Alvarez, Short Term Trading Strategies That Work", "A two-day RSI under 5 above the 200-day average, sold over the 5-day average.",
       hold=(10,), stop=4.0, exit="over_sma5", league="mean_reversion", also="price_above_sma200")
def _(b):
    return b.rsi(2) < 5


@setup("rsi2_cumulative", "Connors and Alvarez, Short Term Trading Strategies That Work", "Two days of RSI(2) add up to under 35 above the 200-day average.",
       hold=(10,), stop=4.0, exit="over_sma5", league="mean_reversion", also="price_above_sma200")
def _(b):
    return b.rsi(2) + s(b.rsi(2)) < 35


@setup("connors_rsi", "Connors Research, ConnorsRSI", "Price, streak and size of the fall all say oversold.", hold=(10,), stop=4.0, exit="over_sma5", league="mean_reversion", also="price_above_sma200", look=180)
def _(b):
    d = b.c.diff()
    run = _count(d > 0) - _count(d < 0)                                  # days up in a row, or minus the days down
    ret = b.c.pct_change(fill_method=None)
    rank = sum((s(ret, k) < ret).astype(float) for k in range(1, 101))
    return (b.rsi(3) + rsi(run, 2) + rank) / 3 < 10


@setup("double_seven", "Connors and Alvarez, Short Term Trading Strategies That Work", "A seven-day low close above the 200-day average, sold at a seven-day high close.",
       hold=(20,), stop=4.0, exit="over_high7", league="mean_reversion", also="price_above_sma200")
def _(b):
    return b.c <= b.c.rolling(7).min()


@setup("three_down_days", "Connors and Alvarez, Short Term Trading Strategies That Work", "Three lower highs and lows above the 200-day average, sold over the 5-day average.",
       hold=(10,), stop=4.0, exit="over_sma5", league="mean_reversion", also="price_above_sma200")
def _(b):
    fall = (b.h < s(b.h)) & (b.l < s(b.l)) & (b.c < s(b.c))
    return fall & b.was(fall) & b.was(fall, 2) & (b.c < b.sma(5))


@setup("percent_b", "Connors, High Probability ETF Trading", "Three days near the lower band above the 200-day average.",
       hold=(10,), stop=4.0, exit="over_mean20", league="mean_reversion", also="price_above_sma200")
def _(b):
    low = (b.c - (b.sma(5) - b.c.rolling(5).std(ddof=0))) / (2 * b.c.rolling(5).std(ddof=0)).replace(0, np.nan) < .2
    return low & b.was(low) & b.was(low, 2)


@setup("internal_bar_strength", "Pagonidis 2013", "A close in the bottom fifth of the day above the 200-day average, sold on a close over yesterday's high.",
       hold=(5,), stop=4.0, exit="over_yesterday", league="mean_reversion", also="price_above_sma200", look=20)
def _(b):
    return (b.c - b.l) / b.rng.replace(0, np.nan) < .2


@setup("one_day_two_percent", "Kaeppel and others, the big down day", "A stock above its 200-day average drops more than two usual ranges in a day.",
       hold=(5, 10), stop=4.0, league="mean_reversion", also="price_above_sma200", look=60)
def _(b):
    return s(b.c) - b.c > 2 * s(b.atr(20))


def _nine(b):
    """Running count of closes under the close four bars earlier."""
    return _count(b.c < s(b.c, 4))


@setup("td_setup_nine", "DeMark, The New Science of Technical Analysis", "Nine closes in a row under the close four days before: the fall is spent.", hold=(5, 10), league="mean_reversion")
def _(b):
    low, before = b.l.rolling(2).min(), s(b.l.rolling(2).min(), 2)
    return (_nine(b) == 9) & (low <= before)


@setup("td_countdown_thirteen", "DeMark, The New Science of Technical Analysis", "After the nine, thirteen closes at or under the low two days before.", hold=(10, 20), league="mean_reversion", look=160)
def _(b):
    begun, up = (_nine(b) == 9).to_numpy(), (b.c > s(b.c, 4)).to_numpy()
    low = (b.c <= s(b.l, 2)).to_numpy()
    m = begun.shape[1]
    on, n, ups = np.zeros(m, bool), np.zeros(m, int), np.zeros(m, int)

    def step(t):
        nonlocal on, n, ups
        ups = np.where(up[t], ups + 1, 0)
        n = np.where(begun[t] & ~on, 0, n)
        on = (on | begun[t]) & (ups < 9)
        n = np.where(on & low[t], n + 1, n)
        done = on & (n >= 13)
        on = on & ~done
        return done
    return b.by_bar(step)


# --- classic indicators, each with its usual signal -------------------------------------------------------------------------
def indicator(name, source, why, **kw):
    return pattern("ind_" + name, "Indicators", source, why, **{"hold": (10, 20), "look": 160, "league": "tactical", **kw})


@indicator("ichimoku", "Hosoda, Ichimoku Kinko Hyo", "A close above the cloud with the fast line over the slow one.", hold=(20, 60), stop=3.0)
def _(b):
    line = lambda n: (b.hh(n) + b.ll(n)) / 2                             # noqa: E731
    a, z = s((line(9) + line(26)) / 2, 26), s(line(52), 26)
    return first((b.c > a) & (b.c > z) & (line(9) > line(26)))


def _sar(b):
    """True while the parabolic stop is under the price (Wilder: 0.02 steps to 0.20)."""
    H, L, C = (np.nan_to_num(x.to_numpy(), nan=0.0) for x in (b.h, b.l, b.c))
    m = C.shape[1]
    up, sar, ep, af = np.ones(m, bool), L[0].copy(), H[0].copy(), np.full(m, .02)

    def step(t):
        nonlocal up, sar, ep, af
        if t == 0:
            return up.copy()
        x = sar + af * (ep - sar)
        back = max(t - 2, 0)
        x = np.where(up, np.minimum(x, np.minimum(L[t - 1], L[back])), np.maximum(x, np.maximum(H[t - 1], H[back])))
        turn = np.where(up, L[t] < x, H[t] > x)
        way = up ^ turn
        new = np.where(way, H[t] > ep, L[t] < ep)
        far = np.where(way, np.maximum(ep, H[t]), np.minimum(ep, L[t]))
        sar = np.where(turn, ep, x)
        af = np.where(turn, .02, np.where(new, np.minimum(af + .02, .2), af))
        ep = np.where(turn, np.where(way, H[t], L[t]), far)
        up = way
        return up.copy()
    return b.by_bar(step)


def _trail(b, n, k):
    """True while the close is over a trailing stop of k ranges (SuperTrend)."""
    H, L, C, A = (x.to_numpy() for x in (b.h, b.l, b.c, b.atr(n)))
    m = C.shape[1]
    up, hi, lo = np.ones(m, bool), np.full(m, np.inf), np.full(m, -np.inf)

    def step(t):
        nonlocal up, hi, lo
        mid = (H[t] + L[t]) / 2
        a, z = np.nan_to_num(mid + k * A[t], nan=np.inf), np.nan_to_num(mid - k * A[t], nan=-np.inf)
        p = C[t - 1] if t else C[t]
        hi, lo = np.where((a < hi) | (p > hi), a, hi), np.where((z > lo) | (p < lo), z, lo)
        up = np.where(up, ~(C[t] < lo), C[t] > hi)
        return up.copy()
    return b.by_bar(step)


@helper("sar_down", 160)
def _(b):
    return ~_sar(b)


@helper("supertrend_down", 160)
def _(b):
    return ~_trail(b, 10, 3)


@indicator("parabolic_sar", "Wilder, New Concepts in Technical Trading Systems", "The stop-and-reverse point turns up.", hold=(40,), exit="sar_down", also="price_above_sma200")
def _(b):
    return first(_sar(b))


@indicator("supertrend", "Seban, SuperTrend", "The price passes its trailing volatility stop.", hold=(60,), stop=3.0, exit="supertrend_down")
def _(b):
    return first(_trail(b, 10, 3))


@indicator("heikin_ashi", "Valcu 2004, Heikin-Ashi", "Averaged candles turn up after three down, with no lower shadow.", hold=(5, 10, 20))
def _(b):
    close = (b.o + b.h + b.l + b.c) / 4
    op = close.shift(1).ewm(alpha=.5, adjust=False).mean()               # the average of the last averaged open and close
    up = close > op
    return up & (b.l >= op) & ~b.was(up) & ~b.was(up, 2) & ~b.was(up, 3)


@indicator("renko", "Renko bricks", "Two bricks up of two per cent after three down.", hold=(10, 20))
def _(b):
    C = np.log(b.c).to_numpy()
    m, size = C.shape[1], np.log(1.02)
    at, run, was = np.round(C[0] / size) * size, np.zeros(m), np.zeros(m)     # a fixed grid, so the first bar does not matter

    def step(t):
        nonlocal at, run, was
        n = np.nan_to_num(np.trunc((C[t] - at) / size))
        before = run
        at = at + n * size
        turn = (n != 0) & (np.sign(n) != np.sign(run)) & (run != 0)
        was = np.where(turn, run, was)
        run = np.where(turn, n, run + n)
        return (run >= 2) & (before < 2) & (was <= -3)
    return b.by_bar(step)


@indicator("point_and_figure", "Cohen and Blumenthal, Three-Box Reversal Point and Figure", "A column of Xs passes the top of the last one.", hold=(20, 40), stop=3.0)
def _(b):
    X = np.floor(np.nan_to_num(np.log(b.c).to_numpy(), nan=0.0) / np.log(1.02))
    m = X.shape[1]
    up, hi, lo, top = np.ones(m, bool), X[0].copy(), X[0].copy(), np.full(m, np.inf)

    def step(t):
        nonlocal up, hi, lo, top
        x = X[t]
        down, rise = up & (x <= hi - 3), ~up & (x >= lo + 3)
        before = np.where(up, hi, -np.inf)
        top = np.where(down, hi, top)
        hi = np.where(rise, x, np.where(up & ~down, np.maximum(hi, x), hi))
        lo = np.where(down, x, np.where(~up & ~rise, np.minimum(lo, x), lo))
        up = (up & ~down) | rise
        return up & (hi > top) & (before <= top)
    return b.by_bar(step)


@indicator("keltner_breakout", "Keltner; Raschke's version", "A close above the 20-day average plus two ranges.", exit="under_ema20")
def _(b):
    return first(b.c > b.ema(20) + 2 * b.atr(10))


@indicator("keltner_reversion", "Keltner; Raschke's version", "A close under the 20-day average less two ranges, in an uptrend.", hold=(5, 10), exit="over_mean20", league="mean_reversion", also="price_above_sma200")
def _(b):
    return first(b.c < b.ema(20) - 2 * b.atr(10))


@indicator("moving_average_envelope", "Moving-average envelopes", "Five per cent under the 20-day average, in an uptrend.", hold=(5, 10), exit="over_mean20", league="mean_reversion", also="price_above_sma200")
def _(b):
    return first(b.c < .95 * b.sma(20))


@indicator("squeeze", "Carter, Mastering the Trade (TTM squeeze); Bollinger", "The bands come out of the channel and momentum is up: quiet turns into a move.")
def _(b):
    tight = 2 * b.c.rolling(20).std(ddof=0) < 1.5 * b.tr.rolling(20).mean()
    push = b.c - ((b.hh(20) + b.ll(20)) / 2 + b.sma(20)) / 2
    return ~tight & b.was(tight) & b.was(tight, 3) & (push > 0) & (push > s(push))


def _since(x, n):
    """Bars since the highest value of the last n+1 bars, 0 when it is today."""
    top, out = x.rolling(n + 1).max(), pd.DataFrame(np.nan, index=x.index, columns=x.columns)
    for k in range(n, -1, -1):
        out = out.mask(s(x, k) == top, k)
    return out


@indicator("aroon", "Chande, Aroon", "New highs become more recent than new lows.")
def _(b):
    up, dn = 100 - 4 * _since(b.h, 25), 100 - 4 * _since(-b.l, 25)
    return over(up, dn) & (up > 70)


@indicator("directional_movement", "Wilder, New Concepts in Technical Trading Systems", "Upward movement passes downward movement with a trend present.", look=200)
def _(b):
    p, m, adx = b.dmi
    return over(p, m) & (adx > 20)


@indicator("vortex", "Botes and Siepman 2010", "The upward vortex line crosses the downward one.")
def _(b):
    return over((b.h - s(b.l)).abs().rolling(14).sum(), (b.l - s(b.h)).abs().rolling(14).sum())


@indicator("trix", "Hutson, TRIX", "The triple-smoothed trend turns up.")
def _(b):
    e = b.c
    for _k in range(3):
        e = e.ewm(span=15, adjust=False).mean()
    t = e.pct_change(fill_method=None)
    return over(t, t.ewm(span=9, adjust=False).mean()) & (t > 0)


@indicator("know_sure_thing", "Pring, Know Sure Thing", "Four rates of change together cross their average.", hold=(20, 40))
def _(b):
    k = sum(w * (b.c / s(b.c, n) - 1).rolling(m).mean() for w, n, m in ((1, 10, 10), (2, 15, 10), (3, 20, 10), (4, 30, 15)))
    return over(k, k.rolling(9).mean()) & (k > 0)


@indicator("coppock_curve", "Coppock 1962", "The long-term rate of change turns up from below zero.", hold=(60, 120), stop=4.0, look=1100, league="momentum")
def _(b):
    x = (b.c / s(b.c, 294) + b.c / s(b.c, 231) - 2).ewm(span=210, adjust=False).mean()
    return (s(x, 21) < 0) & (x > s(x)) & (s(x, 21) < s(x, 42)) & first(x > s(x, 5))


@indicator("chande_momentum", "Chande and Kroll, The New Technical Trader", "Momentum of the last 20 days under -50 turns up.", hold=(5, 10), league="mean_reversion")
def _(b):
    d = b.c.diff()
    return over(100 * d.rolling(20).sum() / d.abs().rolling(20).sum().replace(0, np.nan), -50)


@indicator("ultimate_oscillator", "Williams 1985", "Buying pressure over 7, 14 and 28 days comes back over 30.", hold=(5, 10, 20), league="mean_reversion")
def _(b):
    p = s(b.c)
    bp = b.c - np.fmin(b.l, p)
    a = lambda n: bp.rolling(n).sum() / b.tr.rolling(n).sum().replace(0, np.nan)      # noqa: E731
    return over(100 * (4 * a(7) + 2 * a(14) + a(28)) / 7, 30)


@indicator("money_flow_index", "Quong and Soudack, Money Flow Index", "Volume-weighted RSI comes back over 20.", hold=(5, 10), league="mean_reversion")
def _(b):
    t, d = b.typical, b.typical.diff()
    up, dn = (t * b.v).where(d > 0, 0.0).rolling(14).sum(), (t * b.v).where(d < 0, 0.0).rolling(14).sum()
    return over(100 * up / (up + dn).replace(0, np.nan), 20)


@indicator("chaikin_money_flow", "Chaikin Money Flow", "Closes move to the top of the day's range on volume.")
def _(b):
    f = ((2 * b.c - b.h - b.l) / b.rng.replace(0, np.nan)).fillna(0) * b.v
    return over(f.rolling(20).sum() / b.v.rolling(20).sum().replace(0, np.nan), .05) & (b.c > b.sma(50))


@indicator("klinger", "Klinger volume oscillator", "The volume behind up days grows faster than behind down days.")
def _(b):
    way = pd.DataFrame(np.where(b.typical > s(b.typical), 1.0, -1.0), index=b.c.index, columns=b.c.columns)
    f = b.v * way
    x = f.ewm(span=34, adjust=False).mean() - f.ewm(span=55, adjust=False).mean()
    return over(x, x.ewm(span=13, adjust=False).mean()) & (b.c > b.sma(50))


@indicator("force_index", "Elder, Trading for a Living", "Price change times volume, averaged over 13 days, turns positive.")
def _(b):
    return over((b.c.diff() * b.v).ewm(span=13, adjust=False).mean(), 0) & (b.c > b.sma(50))


@indicator("ease_of_movement", "Arms, Ease of Movement", "The price rises on little volume.")
def _(b):
    mid = (b.h + b.l) / 2
    return over((mid.diff() * b.rng / b.v.replace(0, np.nan)).rolling(14).mean(), 0) & (b.c > b.sma(50))


@indicator("elder_ray", "Elder, Trading for a Living", "The trend is up and the bears' power is below zero but shrinking.", hold=(5, 10))
def _(b):
    bear = b.l - b.ema(13)
    return first((b.ema(13) > s(b.ema(13))) & (bear < 0) & (bear > s(bear)) & (s(bear) > s(bear, 2)))


@indicator("alligator", "Williams, Trading Chaos", "Three shifted averages open in order and the price is above them.", hold=(10, 20))
def _(b):
    m = (b.h + b.l) / 2
    jaw, teeth, lips = (s(m.ewm(alpha=1 / n, adjust=False).mean(), k) for n, k in ((13, 8), (8, 5), (5, 3)))
    return first((b.c > lips) & (lips > teeth) & (teeth > jaw))


@indicator("fractal_breakout", "Williams, Trading Chaos", "The price passes the last five-bar peak above the middle line.")
def _(b):
    peak = s(b.h, 2)
    is_peak = (peak > b.h) & (peak > s(b.h)) & (peak > s(b.h, 3)) & (peak > s(b.h, 4))
    level = peak.where(is_peak).ffill()
    teeth = s(((b.h + b.l) / 2).ewm(alpha=1 / 8, adjust=False).mean(), 5)
    return (b.c > s(level)) & (s(b.c) <= s(level)) & (level > teeth)


@indicator("awesome_oscillator", "Williams, Trading Chaos", "Short momentum passes long momentum.")
def _(b):
    m = (b.h + b.l) / 2
    return over(m.rolling(5).mean() - m.rolling(34).mean(), 0) & (b.c > b.sma(50))


@indicator("choppiness", "Dreiss, Choppiness Index", "A sideways market starts to trend up.")
def _(b):
    x = 100 * np.log10(b.tr.rolling(14).sum() / (b.hh(14) - b.ll(14)).replace(0, np.nan)) / np.log10(14)
    return (x < 50) & (x.rolling(10).max() > 61.8) & (b.c > s(b.hh(14))) & (s(b.c) <= s(b.hh(14), 2))


@indicator("mass_index", "Dorsey, Mass Index", "The daily range swells and shrinks again after a fall: a turn.", hold=(10, 20), league="mean_reversion")
def _(b):
    e = b.rng.ewm(span=9, adjust=False).mean()
    x = (e / e.ewm(span=9, adjust=False).mean()).rolling(25).sum()
    return (x < 26.5) & (s(x) >= 26.5) & (x.rolling(20).max() > 27) & (s(b.ema(9)) < s(b.ema(9), 10))


@indicator("schaff_trend_cycle", "Schaff, Trend Cycle", "MACD run through a stochastic comes back over 25.", hold=(5, 10, 20))
def _(b):
    x = b.ema(23) - b.ema(50)
    for _k in range(2):
        lo, hi = x.rolling(10).min(), x.rolling(10).max()
        x = (100 * (x - lo) / (hi - lo).replace(0, np.nan)).ffill().ewm(alpha=.5, adjust=False).mean()
    return over(x, 25)


@indicator("fisher_transform", "Ehlers 2002", "The transformed price turns up from an extreme low.", hold=(5, 10), league="mean_reversion")
def _(b):
    m = (b.h + b.l) / 2
    lo, hi = m.rolling(10).min(), m.rolling(10).max()
    x = (2 * ((m - lo) / (hi - lo).replace(0, np.nan)) - 1).fillna(0).ewm(alpha=.33, adjust=False).mean().clip(-.999, .999)
    f = (.5 * np.log((1 + x) / (1 - x))).ewm(alpha=.5, adjust=False).mean()
    return over(f, s(f)) & (s(f) < -1)


@indicator("stochastic_rsi", "Chande and Kroll, The New Technical Trader", "The RSI leaves the bottom fifth of its own two-week range.", hold=(5, 10), league="mean_reversion", also="price_above_sma200")
def _(b):
    r = b.rsi(14)
    lo, hi = r.rolling(14).min(), r.rolling(14).max()
    return over(((r - lo) / (hi - lo).replace(0, np.nan)).rolling(3).mean(), .2)


def _wma(x, n):
    return sum((n - k) * s(x, k) for k in range(n)) / (n * (n + 1) / 2)


@indicator("hull_average", "Hull 2005", "A fast smooth average turns up.")
def _(b):
    x = _wma(2 * _wma(b.c, 10) - _wma(b.c, 20), 4)
    return (x > s(x)) & (s(x) <= s(x, 2)) & (b.c > b.sma(50))


@indicator("kaufman_adaptive_average", "Kaufman, Trading Systems and Methods", "The price passes an average that speeds up with the trend.")
def _(b):
    C = b.c.to_numpy()
    e = (b.c.diff(10).abs() / b.c.diff().abs().rolling(10).sum().replace(0, np.nan)).fillna(0).to_numpy()
    k = (e * (2 / 3 - 2 / 31) + 2 / 31) ** 2
    at = C[0].copy()

    def step(t):
        nonlocal at
        at = np.where(np.isnan(at), C[t], at + k[t] * (C[t] - at))
        return at.copy()
    x = b.by_bar(step)
    return over(b.c, x) & (x > s(x))


@indicator("guppy_averages", "Guppy, Trend Trading", "All six fast averages move above all six slow ones.", hold=(20, 40), stop=3.0)
def _(b):
    fast, slow = [b.ema(n) for n in (3, 5, 8, 10, 12, 15)], [b.ema(n) for n in (30, 35, 40, 45, 50, 60)]
    ok = pd.DataFrame(True, index=b.c.index, columns=b.c.columns)
    low, top = fast[0], slow[0]
    for f, z in zip(fast[1:], slow[1:]):
        low, top = low.where(low < f, f), top.where(top > z, z)
    return first(ok & (low > top))


@indicator("triple_ema_cross", "Appel; Allen 4-9-18", "The 4-, 9- and 18-day averages come into order.", hold=(10, 20))
def _(b):
    return first((b.sma(4) > b.sma(9)) & (b.sma(9) > b.sma(18)))


@indicator("vwap_cross", "Rolling volume-weighted average price", "The price passes the average price paid over 20 days.", hold=(5, 10))
def _(b):
    x = (b.typical * b.v).rolling(20).sum() / b.v.rolling(20).sum().replace(0, np.nan)
    return over(b.c, x) & (b.c > b.sma(50)) & (b.v > s(b.sma(20, "v")))


@indicator("pivot_point_support", "Floor traders' pivots", "The day dips to the first support level and closes above the pivot.", hold=(3, 5), league="mean_reversion", also="price_above_sma200", look=20)
def _(b):
    p = s(b.typical)
    return (b.l <= 2 * p - s(b.h)) & (b.c > p)


@indicator("regression_channel", "Raff; linear regression channel", "Two deviations under a rising 50-day line.", hold=(5, 10, 20), league="mean_reversion")
def _(b):
    n = 50
    t = np.arange(n) - (n - 1) / 2
    slope = sum(t[i] * s(b.c, n - 1 - i) for i in range(n)) / (t ** 2).sum()
    end = b.sma(n) + slope * (n - 1) / 2
    gap = (b.c.rolling(n).var(ddof=0) - slope ** 2 * (t ** 2).mean()).clip(lower=0) ** .5
    return first((slope > 0) & (b.c < end - 2 * gap))


def _divergence(b, x):
    """The price makes a lower swing low and the indicator a higher one; the signal is the day the second low is confirmed."""
    X, out = x.to_numpy(), np.zeros(b.c.shape, dtype=bool)
    for j, (h, l, c, hi, lo) in enumerate(b.stocks):                     # noqa: E741
        for a, z in zip(lo, lo[1:]):
            if z + SWING < len(c) and 5 <= z - a <= 60 and l[z] < l[a] and X[z, j] > X[a, j]:
                out[z + SWING, j] = True
    return pd.DataFrame(out, index=b.c.index, columns=b.c.columns)


@indicator("rsi_divergence", "Wilder; Cardwell", "A lower low in price with a higher low in RSI.", league="mean_reversion")
def _(b):
    return _divergence(b, b.rsi(14)) & (b.rsi(14).rolling(30).min() < 35)


@indicator("macd_divergence", "Elder; Appel", "A lower low in price with a higher low in the MACD histogram.", league="mean_reversion")
def _(b):
    return _divergence(b, b.macd_hist)


@indicator("obv_breakout", "Granville, On-Balance Volume", "Volume makes a new high before the price does.")
def _(b):
    way = np.sign(b.c.diff()).fillna(0)
    x = (way * b.v.fillna(0)).cumsum()
    return first((x >= x.rolling(100).max()) & (b.c < b.hh(100)) & (b.c > b.sma(50)))


@indicator("negative_volume_index", "Dysart; Fosback", "The price climbs on the quiet days, when the careful money trades.", hold=(20, 40), look=1500)
def _(b):
    r = b.c.pct_change(fill_method=None).where(b.v < s(b.v), 0.0).fillna(0)
    x = (1 + r).cumprod()
    return over(x, x.ewm(span=255, adjust=False).mean())


@indicator("up_down_volume", "O'Neil, accumulation and distribution", "Over 50 days nearly twice as much volume trades on up days as on down days.", hold=(20, 40))
def _(b):
    d = b.c.diff()
    return first(b.v.where(d > 0, 0.0).rolling(50).sum() > 1.75 * b.v.where(d < 0, 0.0).rolling(50).sum())


@indicator("rsi_fifty_cross", "Cardwell, RSI ranges", "The RSI passes 50 from below while the trend is up.", hold=(10, 20), also="price_above_sma200")
def _(b):
    return over(b.rsi(14), 50) & (b.rsi(14).rolling(20).min() > 35)


@indicator("rsi_failure_swing", "Wilder, New Concepts in Technical Trading Systems", "The RSI falls under 30, bounces, holds above 30 and passes the bounce.", league="mean_reversion")
def _(b):
    R = b.rsi(14).to_numpy()
    m = R.shape[1]
    stage, bounce = np.zeros(m, int), np.zeros(m)                         # 1 under 30, 2 bouncing, 3 pulled back and held

    def step(t):
        nonlocal stage, bounce
        x, p = R[t], R[t - 1 if t else 0]
        fire = (stage == 3) & (x > bounce)
        stage = np.where(fire, 0, stage)
        stage = np.where((stage == 2) & (x < p), 3, stage)
        stage = np.where((stage == 1) & (x >= 30), 2, stage)
        bounce = np.where(stage == 2, x, bounce)
        stage = np.where(x < 30, 1, stage)
        return fire
    return b.by_bar(step)


@indicator("chandelier_reentry", "Le Beau, Chandelier Exit", "The price climbs back over a stop hung three ranges under the high.", hold=(20,), look=120)
def _(b):
    return over(b.c, b.hh(22) - 3 * b.atr(22)) & (b.c > b.sma(50))


@indicator("ehlers_supersmoother", "Ehlers, Cycle Analytics for Traders", "A low-lag two-pole average turns up.", hold=(5, 10))
def _(b):
    a = np.exp(-1.414 * np.pi / 10)
    c2, c3 = 2 * a * np.cos(1.414 * np.pi / 10), -a * a
    c1, C = 1 - c2 - c3, b.c.to_numpy()
    y1, y2 = C[0].copy(), C[0].copy()

    def step(t):
        nonlocal y1, y2
        y = c1 * (C[t] + C[t - 1 if t else 0]) / 2 + c2 * y1 + c3 * y2
        y1, y2 = y, y1
        return y
    x = b.by_bar(step)
    return (x > s(x)) & (s(x) <= s(x, 2)) & (b.c > b.sma(50))


# --- numbers for ranking ------------------------------------------------------------------------------------------------
@helper("vol60", 80, flag=False)
def _(b):
    """Standard deviation of daily returns over 60 sessions: a volatility that does not depend on the price."""
    return np.log(b.c).diff().rolling(60).std()


@helper("ret252", 280, flag=False)
def _(b):
    return b.c / s(b.c, 252) - 1


@helper("ret12_1", 280, flag=False)
def _(b):
    """The year's return without its last month, the usual momentum measure (Jegadeesh and Titman 1993)."""
    return s(b.c, 21) / s(b.c, 252) - 1


@helper("ret5", 20, flag=False)
def _(b):
    return b.c / s(b.c, 5) - 1


@helper("steps", 280, flag=False)
def _(b):
    """Share of falling days less share of rising days over the same eleven months: low = a rise in many small steps."""
    d = s(b.c.diff(), 21)
    return ((d < 0).astype(float) - (d > 0).astype(float)).where(d.notna()).rolling(231).mean()


def _trend(y, n):
    """Slope per session of the straight line through the last n values, and how well it fits (R squared)."""
    t = pd.Series(np.arange(len(y), dtype=float), index=y.index)
    sy, sty = y.rolling(n).sum(), y.mul(t, axis=0).rolling(n).sum()
    cov = sty.sub(sy.mul(t - (n - 1) / 2, axis=0)) / n
    vx = (n * n - 1) / 12
    return cov / vx, (cov ** 2 / (vx * y.rolling(n).var(ddof=0)).replace(0, np.nan)).clip(0, 1)


@helper("slope90", 120, flag=False)
def _(b):
    """Clenow's trend score: the yearly slope of a line through 90 log closes, times how well it fits (R squared)."""
    slope, fit = _trend(np.log(b.c), 90)
    return (np.exp(slope * 252) - 1) * fit


@helper("clarity", 280, flag=False)
def _(b):
    """How straight the price ran over the year without its last month: R squared of the close on time (trend clarity)."""
    return s(_trend(b.c, 231)[1], 21)


@helper("vol10", 25, flag=False)
def _(b):
    """Standard deviation of daily returns over 10 sessions."""
    return np.log(b.c).diff().rolling(10).std()


@helper("jump90", 120, flag=False)
def _(b):
    """The biggest one-day move of 90 days, either way."""
    return b.c.pct_change(fill_method=None).abs().rolling(90).max()


@helper("overnight21", 40, flag=False)
def _(b):
    """The last month's return from each close to the next open."""
    return np.log(b.o / s(b.c)).rolling(21).sum()


# --- Stage AQ11: the kinds the catalogue still listed as not built ------------------------------------------------------
@setup("first_pullback", "Raschke and Connors, Street Smarts (1995); our reading",
       "The first return to the level a stock broke out of finds the buyers who missed the breakout.", hold=(10, 20))
def _(b):
    top = s(b.hh(20))
    out = b.c > top
    out &= ~(s(out.astype(float).rolling(10).max()) > 0)                 # the first close above in ten sessions
    level = top.where(out).ffill(limit=10)
    back = (b.l <= level * 1.01) & (b.c > level) & (b.c > b.o) & ~out
    return back & ~(s(back.astype(float).rolling(10).max()) > 0)


@setup("highest_close", "Wilcox and Crittenden, Does Trend Following Work on Stocks? (2005); five years for all time",
       "Nobody who holds the stock has a loss to sell into, so a new high meets little supply.", hold=(60,), stop=10.0, look=1300)
def _(b):
    return first(b.c >= b.c.rolling(1250).max())


@setup("high_volume_flat", "Gervais, Kaniel and Mingelgrin, The High-Volume Return Premium (2001)",
       "Unusual volume without a price move puts a stock in front of new buyers, who arrive over the next month.", hold=(20,))
def _(b):
    heavy = b.v.rolling(50).rank(ascending=False) <= 5
    return heavy & ((b.c - s(b.c)).abs() < 0.5 * s(b.atr(14)))
