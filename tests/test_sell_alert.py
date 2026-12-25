"""
A breached stop on an open pick is reported as a sell by daily_picks.check_sells.

Runs against a throwaway SQLite file seeded with the real TNON numbers — entry
$5.5401, stop $4.8753, and the $3.91 close that breached it — so nothing here
touches the production database.

Run:  PYTHONPATH=. venv/bin/python tests/test_sell_alert.py
"""
import runtime  # noqa: F401
import os
import tempfile

import daily_picks as dp
import storage
from universe import load_config

cfg = load_config()
conn = storage.connect(os.path.join(tempfile.mkdtemp(), "sell_test.db"))
storage.init_db(conn)
dp.init(conn)

# Real bars: TNON fell through its stop on 2026-09-16.
for d, c in (("2026-09-14", 5.5600), ("2026-09-15", 5.0600), ("2026-09-16", 3.9100)):
    conn.execute("INSERT INTO prices (ticker,date,open,high,low,close,volume,source) "
                 "VALUES ('TNON',?,?,?,?,?,1000,'test')", (d, c, c, c, c))
conn.execute("""INSERT INTO picks (pick_date,ticker,source,rank,price,stop_price,
                hold_days,rationale,entry_date,status)
                VALUES ('2026-09-11','TNON','lab_survivor',1,5.5401,4.8753,49,
                        'test',' 2026-09-14','open')""")
conn.commit()

sells = dp.check_sells(conn, cfg)
conn.close()
ok = len(sells) == 1 and sells[0]["ticker"] == "TNON" and sells[0]["pnl_pct"] < 0 and bool(sells[0]["reason"])
print(f"  {'PASS' if ok else 'FAIL'}  the breached stop is one sell, with its loss and its reason  {'' if ok else sells}")
raise SystemExit(0 if ok else 1)
