"""The big-run model: labels from the next open, each year scored by a model of earlier years only, unknown stays unknown."""
import runtime  # noqa: F401
import sqlite3
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

import genome
import run_model as rm
import storage

FAILS = []


def check(name, ok, detail=""):
    print(f"  {'ok  ' if ok else 'FAIL'}  {name}" + (f"  {detail}" if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


rm.DIR = Path(tempfile.mkdtemp())
check("20% up, 20% down, neither, not over", rm.side(np.array([10, 10, 10, 10.0]), np.array([12, 8, 11, np.nan])).tolist() == [1, 2, 0, -1])

conn = sqlite3.connect(":memory:")
conn.execute('CREATE TABLE prices (ticker TEXT, date TEXT, "open" REAL, close REAL, PRIMARY KEY (ticker, date))')
days = pd.bdate_range("2015-01-01", periods=60).strftime("%Y-%m-%d").tolist()
# The signal day closes at 5; the next open is 10; the close 20 sessions after the signal is 12.5.
conn.executemany("INSERT INTO prices VALUES ('A',?,?,?)", [(d, 10.0, 5.0 if i < 20 else 12.5 if i == 20 else 10.0) for i, d in enumerate(days)])
got = rm.ends(conn, pd.DataFrame({"ticker": "A", "date": days}), days[-1])
check("bought at the next open, judged 20 sessions after the signal", got[0] == 1 and got[1] == 0, got[:3].tolist())
check("the last 20 sessions have no answer yet", (got[-20:] == -1).all() and got[-21] == 0, got[-22:].tolist())

rng, n = np.random.default_rng(1), 6000


def sample(year, flip):
    x = pd.DataFrame(rng.normal(size=(n, len(rm.INPUTS))).astype("float32"), columns=rm.INPUTS)
    y = np.where(x["pat_vol60"] > 1, np.where((x["rsi_14"] > 0) ^ flip, 1, 2), 0).astype("int8")
    return x.assign(ticker="A", date=pd.to_datetime(f"{year}-03-02").to_datetime64().astype("datetime64[ns]"), y=y)


rm.ROUNDS, rm.FIRST_SAMPLE = 150, 2014
for y, flip in ((2014, False), (2015, False), (2016, True)):
    rm._write(sample(y, flip), rm._file("sample", y))
late = pd.read_parquet(rm._file("sample", 2015)).assign(date=pd.Timestamp("2015-12-20"), y=0)
rm._write(pd.concat([pd.read_parquet(rm._file("sample", 2015)), late]), rm._file("sample", 2015))
m = rm.train(2016)
x = pd.DataFrame(0.0, index=range(2), columns=rm.INPUTS, dtype="float32")
x["pat_vol60"], x["rsi_14"] = 2.0, [2.0, -2.0]
p = rm.predict(m, x)
check("the model of 2016 knows nothing of 2016", p["up"][0] > 0.5 > p["down"][0] and p["down"][1] > 0.5, p.round(2).values.tolist())
check("and nothing of December's unfinished trades", p["up"][0] > 0.8 or p["up"][0] + p["down"][0] > 0.8, p.round(2).values.tolist())
check("a year without its own model uses the newest earlier one", rm.model(2018) is not None and rm.model(2015) is None)

rm._write(pd.DataFrame({"up": [0.3, 0.1], "down": [0.1, 0.2], "ticker": ["A", "B"], "date": pd.to_datetime(["2016-03-01", "2016-03-02"])}).astype({"up": "float32", "down": "float32"}),
          rm._file("scores", 2016))
g = rm.attach(None, pd.DataFrame({"ticker": ["B", "A", "A", "C"], "date": ["2016-03-02", "2016-03-01", "2016-03-02", "2016-03-02"]}), rm.COLS)
check("a stored score lands on its stock and day", np.isclose(g["run_edge"][0], -0.1) and np.isclose(g["run_edge"][1], 0.2), g.values.tolist())
check("no score is unknown, not zero", g["run_edge"][2:].isna().all())
dead = pd.DataFrame(1.0, index=range(3), columns=[*rm.PLAIN, *rm.NEEDS, "close", "sma_50", "sma_200", "macd_hist", "atr_14"]).assign(
    ticker="~x", date=["2015-06-01", "2016-06-01", "2017-06-01"], market_cap=[np.nan, 1e9, 1e9])
d = rm.attach_rows(dead, ["run_up", "run_edge"])
check("a dead company is scored by its year's model, and not before there is one", np.isnan(d["run_up"][0]) and (d["run_up"][1:] > 0).all(), d["run_up"].tolist())
check("no input knows a price level", not {"close", "sma_50", "atr_14", "macd_hist"} & set(rm.INPUTS))
check("the loader attaches them, and a rule stops when they are missing", storage.OWN["run_"] == "run_model" and "run_" in genome.OWN_COLUMNS)
print("\n  ALL PASS" if not FAILS else f"\n  {len(FAILS)} FAILED")
raise SystemExit(1 if FAILS else 0)
