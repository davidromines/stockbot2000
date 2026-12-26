"""
The searchable strategy definition. Phase 08.

A genome is an **entry rule**, an **exit rule**, and a set of risk parameters.
The rules are expression trees the search composes itself from primitives and
operators — nobody writes them, which is the point. The search can arrive at

    rank(rsi_14) < 0.2  AND  zscore(volume, 20) > 1.5  AND  close > sma_50

without anyone having thought of it.

Trees are plain nested dicts so a genome serialises to JSON and lands in the
idea ledger unchanged. Every strategy ever tried can then be reproduced exactly
from its stored genome, which is what makes the lineage inspectable.

Two kinds of operator, and the distinction matters:

- **Time-series** ops (`lag`, `delta`, `zscore`, `pct_change`, crossovers) look
  backwards within one ticker, so they group by ticker and must never see
  another ticker's rows.
- **Cross-sectional** ops (`rank`) compare tickers against each other on the same
  day, so they group by date.

Getting that grouping wrong produces a rule that silently looks into other
stocks' futures, which would be a leak as serious as a bad train/test split.

Complexity is capped and penalised. An unconstrained tree grows until it
memorises history — the standard failure of genetic programming on noisy data,
and this data is very noisy.
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import json
import random
from collections import OrderedDict

import numpy as np
import pandas as pd

# Columns the grammar may reference. Kept separate from FEATURE_COLS because the
# search also gets raw price, volume and liquidity, which the classifier does not.
BASE_PRIMITIVES = ["close", "volume", "returns", "dollar_volume_20"]

# Columns that are worked out only when a rule names them (storage.OWN). One that is absent is a loading
# mistake, so it stops the run instead of reading as "never true".
OWN_COLUMNS = ("pat_", "fil_", "ind_", "evt_", "shr_", "run_", "dnn_", "div_", "guru_", "inst_", "txt_")

TS_TRANSFORMS = ("lag", "delta", "zscore", "pct_change")   # within a ticker
XS_TRANSFORMS = ("rank",)                                   # across tickers, same day
COMPARISONS = ("gt", "lt", "crosses_above", "crosses_below")
LOGIC = ("and", "or", "not")

WINDOWS = (3, 5, 10, 20, 50)


class Grammar:
    """
    What the search may build from, plus the statistics that make constants sane.

    Constants are drawn from each column's own observed quantiles rather than
    from a fixed range. A threshold of 70 is meaningful for RSI and meaningless
    for dollar volume; sampling blind would spend almost the entire search on
    conditions that are never true.
    """

    def __init__(self, feature_cols: list[str], stats: dict[str, dict],
                 max_depth: int = 4, seed: int | None = None):
        self.columns = list(dict.fromkeys(list(feature_cols) + BASE_PRIMITIVES))
        self.columns = [c for c in self.columns if c in stats]
        self.stats = stats
        self.max_depth = max_depth
        self.rng = random.Random(seed)

    # -- construction ------------------------------------------------------

    def random_value(self, depth: int = 0) -> dict:
        """A numeric-valued subtree: a column, optionally wrapped in transforms."""
        node = {"col": self.rng.choice(self.columns)}
        if depth < self.max_depth - 1 and self.rng.random() < 0.5:
            op = self.rng.choice(TS_TRANSFORMS + XS_TRANSFORMS)
            node = {"op": op, "args": [node]}
            if op in ("lag", "delta", "zscore", "pct_change"):
                node["n"] = self.rng.choice(WINDOWS)
        return node

    def _constant_for(self, node: dict) -> float:
        """Pick a threshold on the same scale as whatever it is compared against."""
        op = node.get("op")
        if op == "rank":
            return round(self.rng.uniform(0.02, 0.98), 3)
        if op == "zscore":
            return round(self.rng.uniform(-3.0, 3.0), 2)
        if op in ("delta", "pct_change"):
            return round(self.rng.uniform(-0.15, 0.15), 4)
        col = node.get("col") or self._first_col(node)
        q = self.stats.get(col, {}).get("quantiles")
        if not q:
            return round(self.rng.uniform(-1, 1), 3)
        return float(self.rng.choice(q))

    def _first_col(self, node: dict) -> str | None:
        if "col" in node:
            return node["col"]
        for a in node.get("args", []):
            c = self._first_col(a)
            if c:
                return c
        return None

    def random_condition(self, depth: int = 0, tries: int = 6) -> dict:
        """
        A boolean-valued subtree — the thing a rule ultimately is.

        Resampled when the result would be degenerate, so a condition whose
        answer is fixed before any data arrives never enters the population. Give
        up after `tries` and return the last attempt: an occasional dead branch
        is harmless, and looping forever on an awkward column is not.
        """
        for _ in range(tries):
            node = self._random_condition(depth)
            if not is_degenerate(node, self.stats):
                return node
        return node

    def _random_condition(self, depth: int = 0) -> dict:
        if depth < self.max_depth - 1 and self.rng.random() < 0.45:
            op = self.rng.choice(LOGIC)
            if op == "not":
                return {"op": "not", "args": [self.random_condition(depth + 1)]}
            return {"op": op, "args": [self.random_condition(depth + 1),
                                       self.random_condition(depth + 1)]}

        left = self.random_value(depth)
        op = self.rng.choice(COMPARISONS)
        if op in ("crosses_above", "crosses_below"):
            # Crossovers compare two series; against a constant they would just be
            # a threshold with extra steps.
            return {"op": op, "args": [left, self.random_value(depth)]}
        return {"op": op, "args": [left, {"const": self._constant_for(left)}]}

    def random_genome(self) -> dict:
        return {
            "entry": self.random_condition(),
            "exit": self.random_condition(),
            "risk": {
                "stop_atr_multiple": round(self.rng.uniform(0.5, 5.0), 2),
                "max_hold_days": self.rng.randint(2, 60),
                "max_open_positions": self.rng.randint(3, 30),
                "take_profit_pct": (None if self.rng.random() < 0.4
                                    else round(self.rng.uniform(3, 40), 1)),
            },
        }

    # -- variation ---------------------------------------------------------

    def mutate(self, genome: dict, rate: float = 0.3, tries: int = 4) -> dict:
        """
        Change one thing. Small steps make the lineage meaningful.

        Retried when the change produces a degenerate rule. Mutation is how the
        dead branches arrived: it can graft a value subtree where a constant was,
        turning `sma_50 < 35` into `sma_50 < pct_change(rsi_14, 5)`, which is
        never true and therefore invisible to fitness while still counting as
        structure.
        """
        for _ in range(tries):
            out = self._mutate(genome, rate)
            if not (is_degenerate(out["entry"], self.stats)
                    or is_degenerate(out["exit"], self.stats)):
                return out
        return out

    def _mutate(self, genome: dict, rate: float = 0.3) -> dict:
        g = _clone(genome)
        choice = self.rng.random()
        if choice < 0.4:
            g["entry"] = self._mutate_node(g["entry"], rate)
        elif choice < 0.7:
            g["exit"] = self._mutate_node(g["exit"], rate)
        else:
            r = g["risk"]
            key = self.rng.choice(list(r))
            if key == "stop_atr_multiple":
                r[key] = round(min(5.0, max(0.5, r[key] * self.rng.uniform(0.7, 1.4))), 2)
            elif key == "max_hold_days":
                r[key] = int(min(60, max(2, r[key] + self.rng.randint(-8, 8))))
            elif key == "max_open_positions":
                r[key] = int(min(30, max(3, r[key] + self.rng.randint(-5, 5))))
            else:
                r[key] = (None if self.rng.random() < 0.3
                          else round(self.rng.uniform(3, 40), 1))
        return g

    def _mutate_node(self, node: dict, rate: float) -> dict:
        nodes = _all_nodes(node)
        target = self.rng.choice(nodes)
        if "const" in target:
            target["const"] = round(target["const"] * self.rng.uniform(0.6, 1.6), 4)
        elif "col" in target:
            target["col"] = self.rng.choice(self.columns)
        elif target.get("op") in COMPARISONS:
            target["op"] = self.rng.choice(COMPARISONS)
        elif target.get("op") in LOGIC and target["op"] != "not":
            target["op"] = self.rng.choice(("and", "or"))
        elif "n" in target:
            target["n"] = self.rng.choice(WINDOWS)
        else:
            return self.random_condition()
        return node

    def crossover(self, a: dict, b: dict, tries: int = 4) -> dict:
        """Recombine two parents, retrying if the child is degenerate."""
        for _ in range(tries):
            out = self._crossover(a, b)
            if not (is_degenerate(out["entry"], self.stats)
                    or is_degenerate(out["exit"], self.stats)):
                return out
        return out

    def _crossover(self, a: dict, b: dict) -> dict:
        """Take the entry rule from one parent and the exit and risk from the other."""
        child = _clone(a)
        if self.rng.random() < 0.5:
            child["exit"] = _clone(b["exit"])
        else:
            child["entry"] = _clone(b["entry"])
        if self.rng.random() < 0.5:
            child["risk"] = _clone(b["risk"])
        return child


# --------------------------------------------------------------------------
# Evaluation
# --------------------------------------------------------------------------

def _calendar_col(df: pd.DataFrame, col: str) -> pd.Series:
    """
    A `cal_*` column (trading_calendar.calendar_columns) from each row's date.

    From the exchange calendar, never from the panel's own future dates, so a
    live run on today's bar sees the same value a backtest saw (Stage O
    calendar templates). Computed once per unique date.
    """
    import trading_calendar as tc
    u = pd.unique(df["date"])
    cc = tc.calendar_columns(list(u))
    if col not in cc.columns:
        return pd.Series(np.nan, index=df.index, dtype="float64")
    return df["date"].map(dict(zip(u, cc[col].to_numpy()))).astype("float64")


class Memo:
    """The newest `size` ranks and look-back transforms worked out on ONE frame. Strategies share most of them
    (3,019 paper funds, 2026-12-25: 5,968 asked for, 1,012 different). Never carry one over to another frame."""

    def __init__(self, size: int = 64):
        self.size, self.got = size, OrderedDict()

    def series(self, node: dict, df: pd.DataFrame) -> pd.Series:
        key = json.dumps(node, sort_keys=True)
        if key in self.got:
            self.got.move_to_end(key)
            return self.got[key]
        out = self.got[key] = _evaluate(node, df, self)
        if len(self.got) > self.size:
            self.got.popitem(last=False)
        return out


def evaluate(node: dict, df: pd.DataFrame, memo: Memo | None = None) -> pd.Series:
    """
    Turn a tree into a Series aligned to `df`. With a `memo` the result may be shared: never write into it.

    `df` must carry `ticker` and `date`. Time-series operators group by ticker so
    one stock's history never leaks into another's; `rank` groups by date so
    stocks are compared only against their same-day peers. Both are required for
    the result to mean anything.
    """
    if memo is not None and (node.get("op") in TS_TRANSFORMS or node.get("op") == "rank"):
        return memo.series(node, df)
    return _evaluate(node, df, memo)


def _evaluate(node: dict, df: pd.DataFrame, memo: Memo | None) -> pd.Series:
    if "const" in node:
        return pd.Series(node["const"], index=df.index, dtype="float64")
    if "col" in node:
        col = node["col"]
        if col not in df.columns and col.startswith("cal_") and "date" in df.columns:
            return _calendar_col(df, col)
        if col not in df.columns and col.startswith(OWN_COLUMNS):
            raise KeyError(f"{col} is not on this panel: load it with storage.attach_fundamentals(extras=...) or ensure_own")
        if col not in df.columns:
            return pd.Series(np.nan, index=df.index, dtype="float64")
        return df[col].astype("float64")

    op = node["op"]
    args = node.get("args", [])

    if op == "not":
        return ~_as_bool(evaluate(args[0], df, memo))
    if op in ("and", "or"):
        a, b = _as_bool(evaluate(args[0], df, memo)), _as_bool(evaluate(args[1], df, memo))
        return (a & b) if op == "and" else (a | b)

    if op in TS_TRANSFORMS:
        s = evaluate(args[0], df, memo)
        n = int(node.get("n", 5))
        g = s.groupby(df["ticker"], observed=True)
        if op == "lag":
            return g.shift(n)
        if op == "delta":
            return s - g.shift(n)
        if op == "pct_change":
            prev = g.shift(n)
            return (s / prev.replace(0, np.nan)) - 1
        roll = g.transform(lambda x: x.rolling(n, min_periods=max(2, n // 2)).mean())
        std = g.transform(lambda x: x.rolling(n, min_periods=max(2, n // 2)).std())
        return (s - roll) / std.replace(0, np.nan)

    if op == "rank":
        s = evaluate(args[0], df, memo)
        return s.groupby(df["date"], observed=True).rank(pct=True)

    if op in ("gt", "lt"):
        a, b = evaluate(args[0], df, memo), evaluate(args[1], df, memo)
        return (a > b) if op == "gt" else (a < b)

    if op in ("crosses_above", "crosses_below"):
        a, b = evaluate(args[0], df, memo), evaluate(args[1], df, memo)
        diff = a - b
        prev = diff.groupby(df["ticker"], observed=True).shift(1)
        return (diff > 0) & (prev <= 0) if op == "crosses_above" else (diff < 0) & (prev >= 0)

    raise ValueError(f"unknown operator: {op}")


def _as_bool(s: pd.Series) -> pd.Series:
    return s.fillna(False).astype(bool) if s.dtype != bool else s


def complexity(genome: dict) -> int:
    """Node count across both rules — what the fitness function charges for."""
    return len(_all_nodes(genome["entry"])) + len(_all_nodes(genome["exit"]))


def value_range(node: dict, stats: dict) -> tuple[float, float]:
    """
    A cheap static estimate of the values a numeric subtree can take.

    Used to catch comparisons that can never be informative. Deliberately
    approximate — it only has to be right about orders of magnitude, and it is
    computed from the same quantiles the constant sampler already uses.
    """
    if "const" in node:
        c = float(node["const"])
        return (c, c)
    if "col" in node:
        q = stats.get(node["col"], {}).get("quantiles")
        return (float(q[0]), float(q[-1])) if q else (-1e9, 1e9)
    op = node.get("op")
    args = node.get("args", [])
    if op == "rank":
        return (0.0, 1.0)
    if op == "zscore":
        return (-4.0, 4.0)
    if op in ("pct_change", "delta"):
        # Returns and first differences live near zero; a price does not.
        lo, hi = value_range(args[0], stats) if args else (0.0, 1.0)
        if op == "delta":
            span = abs(hi - lo)
            return (-span, span)
        return (-1.0, 1.0)
    if op == "lag":
        return value_range(args[0], stats) if args else (-1e9, 1e9)
    return (-1e9, 1e9)


def is_degenerate(node: dict, stats: dict) -> bool:
    """
    True when a condition's outcome is effectively fixed before any data arrives.

    The search found this loophole and exploited it thoroughly: every one of 174
    validation survivors had an entry shaped `(real_condition or junk)` where the
    junk compared a price against a fraction — `sma_50 < pct_change(rsi_14, 5)`,
    a number around 50 against one around 0.01. Never true, so the rule was
    really just its first half, and sixty "distinct" structures were one idea
    with sixty inert appendages.

    Always-true branches are the same defect mirrored: `or` a tautology and the
    strategy buys everything, which then scores as market exposure rather than
    selection.

    Checked statically from column quantiles, so it costs nothing at generation
    time. Conservative by design — it only rejects comparisons whose ranges do
    not overlap **at all**, never merely lopsided ones.
    """
    op = node.get("op")
    args = node.get("args", [])
    if op in ("and", "or"):
        return any(is_degenerate(a, stats) for a in args)
    if op == "not":
        return is_degenerate(args[0], stats) if args else False
    if op in ("gt", "lt", "crosses_above", "crosses_below") and len(args) == 2:
        (alo, ahi), (blo, bhi) = value_range(args[0], stats), value_range(args[1], stats)
        return ahi < blo or bhi < alo      # ranges disjoint: the answer never changes
    return False


def shape(node: dict) -> str:
    """
    The rule's *structure*, with every constant and window erased.

    `pct_change(sma_200, 3) > 0.0199` and `pct_change(sma_200, 3) > 0.0216` are
    the same idea tuned twice. Text comparison calls them different, which is how
    a shortlist of 200 "distinct" strategies turned out to be **one structure
    with 33 thresholds** — and how 199 of them then passed validation together,
    looking like 199 findings.

    Windows are erased along with thresholds: a 3-day lookback and a 5-day one
    are the same hypothesis at two settings. What survives is the skeleton —
    which columns, which operators, in what arrangement.
    """
    if "const" in node:
        return "C"
    if "col" in node:
        return node["col"]
    op, args = node["op"], node.get("args", [])
    if op == "not":
        return f"not({shape(args[0])})"
    if op in ("and", "or"):
        return f"({shape(args[0])} {op} {shape(args[1])})"
    if op in TS_TRANSFORMS:
        return f"{op}({shape(args[0])})"
    if op == "rank":
        return f"rank({shape(args[0])})"
    sym = {"gt": ">", "lt": "<"}.get(op)
    if sym:
        return f"{shape(args[0])} {sym} {shape(args[1])}"
    return f"{op}({shape(args[0])}, {shape(args[1])})"


def genome_shape(genome: dict) -> str:
    """Both rules' shapes together — the identity of an idea, not of a setting."""
    return f"{shape(genome['entry'])} || {shape(genome['exit'])}"


def describe(node: dict) -> str:
    """Render a tree as readable text. Winning strategies have to be explainable."""
    if "const" in node:
        return f"{node['const']:g}"
    if "col" in node:
        return node["col"]
    op, args = node["op"], node.get("args", [])
    if op == "not":
        return f"not({describe(args[0])})"
    if op in ("and", "or"):
        return f"({describe(args[0])} {op} {describe(args[1])})"
    if op in TS_TRANSFORMS:
        return f"{op}({describe(args[0])}, {node.get('n')})"
    if op == "rank":
        return f"rank({describe(args[0])})"
    sym = {"gt": ">", "lt": "<"}.get(op)
    if sym:
        return f"{describe(args[0])} {sym} {describe(args[1])}"
    return f"{op}({describe(args[0])}, {describe(args[1])})"


def _all_nodes(node: dict) -> list[dict]:
    out = [node]
    for a in node.get("args", []):
        out.extend(_all_nodes(a))
    return out


def _clone(obj):
    if isinstance(obj, dict):
        return {k: _clone(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_clone(v) for v in obj]
    return obj


def column_stats(df: pd.DataFrame, columns: list[str]) -> dict:
    """
    Quantiles per column, so generated constants sit inside the real distribution.

    Sampled from one slice of data rather than recomputed per fold — these only
    need to be roughly right, and recomputing per candidate would dominate the
    evaluation cost.
    """
    stats = {}
    for c in columns:
        if c not in df.columns:
            continue
        s = pd.to_numeric(df[c], errors="coerce").dropna()
        if len(s) < 100:
            continue
        qs = s.quantile([0.05, 0.1, 0.25, 0.5, 0.75, 0.9, 0.95]).round(4).tolist()
        stats[c] = {"quantiles": qs, "mean": float(s.mean()), "std": float(s.std())}
    return stats
