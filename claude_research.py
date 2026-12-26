"""
The desk of the daily Claude research job (Stage AQ10): what to read next, and the one door new strategies come in by.

A scheduled Claude session searches the web for papers, books and articles on trading, writes each strategy down in its own words with
the source, and turns it into a rule. This module gives it the brief and checks what it hands in. A strategy added here takes the same road
as one DeepSeek translated: registered by the next research run, tested on history, dead companies, one look at unseen years, paper.
Nothing here changes code or places an order.

    ./venv/bin/python claude_research.py --brief             # the rule format, topics already searched, what is still open, how the last ones ended
    ./venv/bin/python claude_research.py --add found.json    # [{"name", "title", "authors", "year", "url", "source_type", "claim", "entry_rules",
                                                             #   "exit_rules", "holding_period", "family", "genome", "assumptions": [...]}, ...]
    ./venv/bin/python claude_research.py --log "topic" --note "what was found"

`genome` may be null when the rule needs data we do not hold: the entry is kept with the reason in `needs`.
"""
import runtime  # noqa: F401  — must precede numpy/pandas
import argparse
import datetime as dt
import hashlib
import importlib
import json
import re
import sqlite3
import sys

import knowledge_extract as ke
import knowledge_library as kl
import storage

SOURCE = "claude_web"
MUST = ("name", "title", "url", "source_type", "entry_rules", "exit_rules")


def init(conn) -> None:
    kl.init(conn)
    ke.init(conn)
    conn.execute("CREATE TABLE IF NOT EXISTS claude_research_log (at TEXT NOT NULL, topic TEXT NOT NULL, note TEXT, added INTEGER NOT NULL)")
    conn.commit()


def own_names() -> dict:
    """{module: its column names} for the columns a rule may read beyond knowledge_extract.ALLOWED_COLS."""
    out = {}
    for prefix, module in storage.OWN.items():
        m = importlib.import_module(module)
        out[module] = list(m.COLS) if hasattr(m, "COLS") else [prefix + n for n in (*m.P, *m.HELP)]
    return out


def _words(s) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", str(s or "").lower()))


def _bare(url) -> str:
    return re.sub(r"^https?://(www\.)?|[?#].*$|/+$", "", str(url or "").lower())


def add(conn, items: list) -> list:
    """[(name, 'added' / 'kept, no rule' / 'refused: why')]. A strategy whose rule is already held is refused, not stored twice."""
    init(conn)
    held = {json.dumps(json.loads(g), sort_keys=True) for g, in conn.execute("SELECT genome FROM knowledge_translations WHERE genome IS NOT NULL")}
    seen = {(_words(n), _bare(u)) for n, u in conn.execute("SELECT strategy_name, source_url FROM knowledge_entries")}
    out = []
    for e in items:
        name, g = str(e.get("name") or "")[:160], e.get("genome")
        missing = [k for k in MUST if not str(e.get(k) or "").strip()]
        errors = [f"missing {', '.join(missing)}"] if missing else []
        if e.get("source_type") not in kl.SOURCE_TYPES:
            errors.append(f"source_type must be one of {', '.join(kl.SOURCE_TYPES)}")
        if g is None and not e.get("needs"):
            errors.append("no genome: say in `needs` which data is missing")
        errors += ke.validate_genome(g) if g is not None else []
        if not errors and (_words(name), _bare(e["url"])) in seen:
            errors.append("this name from this page is already in the library")
        if not errors and g is not None and json.dumps(g, sort_keys=True) in held:
            errors.append("a strategy with exactly this rule is already in the library")
        if errors:
            out.append((name, "refused: " + "; ".join(errors)[:400]))
            continue
        now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
        entry_id = f"{SOURCE}:" + hashlib.sha256(f"{_words(name)}|{_bare(e['url'])}".encode()).hexdigest()[:12]
        kl.upsert(conn, {"entry_id": entry_id, "source": SOURCE, "strategy_name": name, "strategy_family": e.get("family"),
                         "source_type": e["source_type"], "source_title": e["title"], "source_author": e.get("authors"), "source_url": e["url"],
                         "source_date": str(e.get("year") or "") or None, "original_claim": e.get("claim"), "entry_rules": e["entry_rules"],
                         "exit_rules": e["exit_rules"], "holding_period": e.get("holding_period"), "required_data": e.get("needs"),
                         "source_confidence": "HIGH" if e["source_type"] == "ACADEMIC_PAPER" else "MEDIUM",
                         "provenance": {"importer": "claude_research", "fetched_at": now}})
        entry = dict(zip([c[1] for c in conn.execute("PRAGMA table_info(knowledge_entries)")],
                         conn.execute("SELECT * FROM knowledge_entries WHERE entry_id=?", (entry_id,)).fetchone()))
        fields = {"entry": e["entry_rules"], "exit": e["exit_rules"], "holding_period": e.get("holding_period"), "universe": e.get("universe") or "US stocks"}
        parsed = ke.parse_response("```json\n" + json.dumps({
            "fields": fields, "genome": g, "assumptions": e.get("assumptions") or [], "translation_confidence": 0.7, "family": e.get("family"),
            "data_available": "YES" if g is not None else f"NO: {e['needs']}"}) + "\n```")
        ke.store(conn, entry, parsed, type("Claude", (), {"model": "claude"})())
        seen.add((_words(name), _bare(e["url"])))
        if g is not None:
            held.add(json.dumps(g, sort_keys=True))
        out.append((name, "added" if g is not None else "kept, no rule"))
    conn.commit()
    return out


def note(conn, topic: str, text: str = "", added: int = 0) -> None:
    init(conn)
    conn.execute("INSERT INTO claude_research_log VALUES (?,?,?,?)",
                 (dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), topic[:120], text[:400], added))
    conn.commit()


def how_they_ended(conn, limit: int = 25) -> list:
    """[(name, stage)] of the newest strategies this job added."""
    import league
    rows = conn.execute("SELECT e.strategy_name, r.strategy_key, r.version, t.genome FROM knowledge_entries e LEFT JOIN knowledge_reproductions r "
                        "USING (entry_id) LEFT JOIN knowledge_translations t USING (entry_id) WHERE e.source=? ORDER BY e.imported_at DESC LIMIT ?",
                        (SOURCE, limit)).fetchall()
    return [(r[0], league.state(conn, r[1], r[2]) if r[1] else "waiting to be registered" if r[3] else "no rule: data missing") for r in rows]


def brief(conn) -> str:
    import catalogue
    init(conn)
    own = own_names()
    cat = catalogue.load()
    todo = [(k, str(v)) for g in cat.values() for k, v in g.items() if str(v).startswith(("todo", "needs"))]
    log = conn.execute("SELECT substr(at,1,10), topic, added FROM claude_research_log ORDER BY at DESC LIMIT 60").fetchall()
    ended = how_they_ended(conn)
    return "\n".join([
        ke._system_prompt().split("GENOME GRAMMAR")[1].strip(),
        "", f"source_type is one of: {', '.join(kl.SOURCE_TYPES)}. `and` and `or` take exactly two arguments: nest them for more.",
        "", "MORE COLUMNS A RULE MAY READ", *[f"{m}: {', '.join(c)}" for m, c in own.items()],
        "(pat_* are 0 or 1 on the day the pattern completes; ind_* belong to the stock's industry; evt_* count days since the event; evt_report* are about "
        "the last results and the day the next are due, evt_news* count 8-K reports; "
        "shr_* are share volume against shares outstanding; run_* are a model's odds of a 20% move in the next 20 sessions; "
        "dnn_* are a neural network's chance that the stock ends the next 5 or 20 sessions in the better half; "
        "div_* are about a stock's cash dividends; guru_* are about what famous investors' 13F filings hold; "
        "inst_* are the same for every large investor, with those whose record is the best so far counted apart; "
        "txt_* are about the wording of the last annual report against the one before)",
        "", "KINDS STILL OPEN IN THE CATALOGUE", *[f"- {k}: {v}" for k, v in todo],
        "", "TOPICS ALREADY SEARCHED (newest first)", *([f"- {d} {t} ({n} added)" for d, t, n in log] or ["- none yet"]),
        "", "HOW THE LAST ONES ENDED", *([f"- {n}: {s}" for n, s in ended] or ["- none yet"]),
        "", f"The library holds {conn.execute('SELECT COUNT(*) FROM knowledge_entries').fetchone()[0]} entries; --add refuses a rule already in it."])


def main(argv=None) -> int:
    from universe import load_config
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--brief", action="store_true")
    ap.add_argument("--add", metavar="FILE")
    ap.add_argument("--log", metavar="TOPIC")
    ap.add_argument("--note", default="")
    a = ap.parse_args(argv)
    conn = sqlite3.connect(load_config()["database"]["market_data_path"], timeout=120)
    conn.row_factory = sqlite3.Row
    added = 0
    if a.add:
        with open(a.add) as fh:
            done = add(conn, json.load(fh))
        added = sum(s == "added" for _, s in done)
        print("\n".join(f"{n}: {s}" for n, s in done))
    if a.log:
        note(conn, a.log, a.note, added)
    if a.brief:
        print(brief(conn))
    return 0


if __name__ == "__main__":
    sys.exit(main())
