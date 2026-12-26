"""The neural networks: inputs from the past only, labels from the next open, each year's networks from earlier years, unknown stays unknown."""
import runtime  # noqa: F401
import sqlite3
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

import deep_model as dm
import genome
import run_model as rm
import storage

FAILS = []


def check(name, ok, detail=""):
    print(f"  {'ok  ' if ok else 'FAIL'}  {name}" + (f"  {detail}" if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


dm.DIR, rm.DIR = Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp())
rng = np.random.default_rng(3)
c = 20 * np.exp(np.cumsum(rng.normal(0, 0.02, 300)))
x = dm.inputs(c)
check("unknown until 240 sessions have passed", np.isnan(x[:240]).all() and np.isfinite(x[240:]).all())
later = c.copy()
later[280:] *= 3
check("a later price changes nothing before it", np.array_equal(dm.inputs(later)[:280], x[:280], equal_nan=True))
check("the price level does not matter", np.allclose(dm.inputs(c * 50)[240:], x[240:], atol=1e-4))
swing = np.diff(np.log(c))[-240:].std()
check("a return in units of the stock's own swing", np.isclose(x[-1, dm.LAGS.index(5)], np.log(c[-1] / c[-6]) / (swing * 5 ** 0.5), atol=1e-4))
check("a price that never moves is unknown", np.isnan(dm.inputs(np.full(300, 5.0))).all() and np.isnan(dm.inputs(c[:240])).all())

conn = sqlite3.connect(":memory:")
conn.execute('CREATE TABLE prices (ticker TEXT, date TEXT, "open" REAL, close REAL, PRIMARY KEY (ticker, date))')
days = pd.bdate_range("2014-06-02", periods=300).strftime("%Y-%m-%d").tolist()
conn.executemany("INSERT INTO prices VALUES ('A',?,?,?)", [(d, float(p) * 1.01, float(p)) for d, p in zip(days, c)])
rows = pd.DataFrame({"ticker": ["A", "A", "A", "B"], "date": pd.to_datetime([days[250], days[290], days[100], days[250]])})
got, r = dm.rows_of(conn, rows, days[-1], True)
check("inputs of the asked day", np.allclose(got[0], x[250]) and np.isnan(got[2]).all() and np.isnan(got[3]).all())
check("bought at the next open, sold at the close", np.allclose(r[0], [c[255] / (c[251] * 1.01) - 1, c[270] / (c[251] * 1.01) - 1]), r[0].tolist())
check("sessions that are not over have no answer", np.isfinite(r[1, 0]) and np.isnan(r[1, 1]), r[1].tolist())
check("the better half of each day", dm.better_half(np.array([[1.0], [2], [3], [9], [8]]), np.array([1, 1, 1, 2, 2]))[:, 0].tolist() == [0, 0, 1, 1, 0])


def sample(year, flip, n=6000, day="03-02"):
    z = pd.DataFrame(rng.normal(size=(n, len(dm.INPUTS))).astype("float32"), columns=dm.INPUTS)
    y = ((z["r5"] > 0) ^ flip).astype("int8")
    return z.assign(week=y, month=1 - y, date=pd.Timestamp(f"{year}-{day}"))


dm.EPOCHS = 12
rm._write(sample(2004, True), dm._file("sample", 2004))
rm._write(sample(2014, False), dm._file("sample", 2014))
rm._write(pd.concat([sample(2015, False), sample(2015, True, day="12-20")]), dm._file("sample", 2015))
rm._write(sample(2016, True), dm._file("sample", 2016))
nets = dm.train(2016)
z = np.zeros((3, len(dm.INPUTS)), dtype="float32")
z[0, dm.INPUTS.index("r5")], z[1, dm.INPUTS.index("r5")], z[2] = 2, -2, np.nan
p = dm.predict(nets, z)
check("learned from the ten years before, not from its own year", p[0, 0] > 0.8 > 0.2 > p[1, 0] and p[0, 1] < 0.2, p.round(2).tolist())
check("every network kept, and unknown inputs stay unknown", len(nets) == dm.SEEDS and np.isnan(p[2]).all())
check("a year without its own networks uses the newest earlier ones", dm.model(2018) is not None and dm.model(2015) is None)

rm._write(pd.DataFrame({"ticker": ["A"], "date": [pd.Timestamp("2016-03-01")], "week": np.float32([0.7]), "month": np.float32([0.4])}), dm._file("scores", 2016))
g = dm.attach(None, pd.DataFrame({"ticker": ["A", "B"], "date": ["2016-03-01", "2016-03-01"]}), dm.COLS)
check("a stored score lands on its stock and day, no score is unknown", np.isclose(g["dnn_week"][0], 0.7) and np.isclose(g["dnn_month"][0], 0.4) and g.iloc[1, 2:].isna().all())
bars = pd.DataFrame({"ticker": "~x", "date": pd.bdate_range("2015-01-01", periods=300), "close": c})
d = dm.attach_bars(bars.iloc[[245, 290, 100]][["ticker", "date"]], bars, ["dnn_week"])
check("a dead company is scored from its own bars, once there are networks", np.isnan(d["dnn_week"].iloc[0]) and np.isclose(d["dnn_week"].iloc[1], dm.predict(nets, x[290:291])[0, 0]) and np.isnan(d["dnn_week"].iloc[2]),
      d["dnn_week"].tolist())
check("the loader attaches them, and a rule stops when they are missing", storage.OWN["dnn_"] == "deep_model" and "dnn_" in genome.OWN_COLUMNS)
print("\n  ALL PASS" if not FAILS else f"\n  {len(FAILS)} FAILED")
raise SystemExit(1 if FAILS else 0)
