"""
catalogue.py: every reference of the list exists, each entry's status follows the database, and nothing the code
holds is missing from the list.

Run: PYTHONPATH=. ./venv/bin/python tests/regression/test_catalogue.py
"""
import runtime  # noqa: F401
import json
import sqlite3

import catalogue as c
import etf_rules
import strategy_objects as so

FAILS = []


def check(name, ok, detail=""):
    print(f"  {'ok  ' if ok else 'FAIL'} {name}" + (f"  {detail}" if detail and not ok else ""))
    if not ok:
        FAILS.append(name)


def main():
    cat = c.load()
    check("every reference exists", c.unknown(cat) == [], str(c.unknown(cat))[:300])
    check("a wrong reference is caught", c.unknown({"g": {"a": "fx:no_such_family", "b": "etf:no", "c": "run:no.md"}}) != []
          and len(c.unknown({"g": {"a": "fx:no_such_family", "b": "etf:no", "c": "run:no.md"}})) == 3)
    check("an entry says why it is open", all(c.parse(t)[1] for e in cat.values() for t in e.values()))
    check("todo is read", c.parse("todo: write it") == ("todo", "write it"))
    check("several references are read", c.parse("fx:a,b etf:x") == ("refs", [("fx", "a"), ("fx", "b"), ("etf", "x")]))

    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    so.init(conn)

    def add(key, fam, **nets):
        conn.execute("INSERT INTO strategy_meta (strategy_key, version, family, created_at) VALUES (?,1,?,'')", (key, fam))
        for phase, net in nets.items():
            conn.execute("INSERT INTO strategy_metrics (strategy_key, version, as_of, phase, window, net_usd, trades, recorded_at) "
                         "VALUES (?,1,'',?,?,?,10,'')", (key, phase, json.dumps(["a", "b"]), net))
    add("k1", "rsi_reversion", backtest=5, validation=3)
    add("k2", "rsi_reversion", backtest=5, validation=-3)
    add("k3", "value_book", backtest=-5)
    add("k4", "new_family_nobody_listed")
    rule = next(iter(etf_rules.RULES))
    add(so.key_for("etf_rotation", etf_rules.params(rule)), "etf_rotation_rule", backtest=1, validation=1, holdout=2)
    fams, by_key = c.evidence(conn)
    check("a family counts written, tested and profitable", fams["rsi_reversion"] == [2, 2, 1], str(fams))
    check("a losing period is not a profit", by_key["k2"] is False)
    check("no result is unknown, not a loss", by_key["k4"] is None)
    check("one profitable version is enough", c.status("fx:rsi_reversion", fams, {})[0] == "made money")
    check("a loss is said", c.status("fx:value_book", fams, {})[0] == "lost")
    check("not tested is queued", c.status("fx:new_family_nobody_listed", fams, {})[0] == "queued")
    conn.execute("INSERT INTO strategy_metrics (strategy_key, version, as_of, phase, window, net_usd, trades, recorded_at) "
                 "VALUES ('k1',1,'','backtest','x',-9,10,'')")
    check("the newest result counts", c.evidence(conn)[1]["k1"] is False)
    rows = c.build(conn, cat)
    names = [r[1] for r in rows]
    check("a family no line names is added", "new_family_nobody_listed" in names)
    check("an ETF rule is judged by its own result", c.status(f"etf:{rule}", fams, {rule: True})[0] == "made money")
    fam_seen = c.named(cat, "fx") | set(names)
    check("no factory family is missing", set(c._families()) <= fam_seen, str(set(c._families()) - fam_seen)[:200])
    check("no ETF rule is missing", all(r in c.named(cat, "etf") or f"ETF rule {r}" in names for r in etf_rules.RULES))
    text = c.render(rows, c.published(conn), full=True)
    check("the report lists what is still to be built", text.count("\n- **") == sum(r[2] == "todo" for r in rows))
    check("every status is one the report counts", {r[2] for r in rows} <= set(c.SAYS), str({r[2] for r in rows}))
    print("\n  ALL PASS" if not FAILS else f"\n  {len(FAILS)} FAILED: {FAILS}")
    raise SystemExit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
