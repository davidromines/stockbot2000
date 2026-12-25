# Code base review — Stage AE (owner 2026-12-10)

Owner's request: *"review all of the code. act as an expert in software engineering. apply best practices for code
efficiency, security, readability. make improvements to the code and decrease the number of individual python files and
other files. ensure everything is as efficient as possible and runs efficiently."*

This file is both the review's findings and its plan. Each wave lands as its own commits, merged outside market hours
(14:30–21:00 UTC), never near the 07:00 UTC daily job, from a worktree (`git worktree add ~/sb2k-<name> -b <branch>`),
with the full suite passing. A live-path change (anything `slot_trader.py`, `intraday_runner.py`, the risk engine or the
broker imports) also gets a dry `slot_trader.py --status --mode LIVE` after the merge.

## How the review was done

- **What actually runs:** an import graph of every top-level module, rooted at the scheduled entry points (crontab,
  `daily.sh`, `services.sh`, the other shell scripts), including modules named as `x.py` strings. A module nothing
  scheduled reaches is either a hand-run tool, a finished one-off, or dead.
- **Static scan without new dependencies** (no linter is installed; adding one is AE6): unused imports, bare `except`,
  mutable default arguments, top-level functions never referenced anywhere, helpers copied between modules.
- **Security checks:** `shell=True`, `eval`/`exec`, `pickle`/`yaml.load`, TLS verification off, HTTP calls without a
  timeout, secrets in the repository, secret-file permissions, what the Control Center and the Telegram bot expose.
- **Run time:** every stage of the 2026-12-09 daily run, from `logs/daily.log`.

## Baseline and where it stands

| | before (12-10 morning) | after wave 1 |
|---|---:|---:|
| top-level Python modules | 258 | **231** |
| tracked Python files (incl. tests) | 469 | **434** |
| tracked files | 807 | **712** |
| Python lines | 99,487 | **93,499** |
| unused imports | 49 | **0** |
| `slot_trader` import time (every 5 min) | 0.76 s | **0.28 s** |
| logs rotated | none (daily.log 55 MB, control_center.log 60 MB) | **> 20 MB, 3 kept** |

## Findings

### Correctness (found in passing; fix before anything else in this area)

1. **Options paper books report impossible numbers.** `options_lab.py --step` (daily [5c]) shows `opt_signal_call`
   at −$41,439 realised on a $1,000 book and `opt_smirk_put` at +$136,994. A long single-contract option cannot lose more
   than its premium, so either sizing ignores the book or exits are priced on the wrong (adjusted vs unadjusted) basis.
   Options are off for real money and every strategy already fails its backtest, so nothing live is affected; the
   record is wrong. **AE1-fix.**

**Found while fixing (2026-12-12):**
- The options books had two separate defects: nothing checked a trade against the book's cash ($1,000 books held up to
  ~$60,000 of options), and a contract held through a stock split was valued against the post-split price (SNDK $1,200
  put: +$94,950 booked). Each trade's own loss never exceeded its premium.
- Replaying the books exposed two more: the stock-signal books' past candidates were recomputed from today's ranking
  (hindsight; now replayed on the recorded candidates), and `opt_signal_call_cheapiv` had never received a signal (fixed).
  Short-premium books are sized on the $100 stake with no margin model and can still go below zero (research only).
- YAML reads a bare `OFF` as `false`; the Runner treated that as an unknown active stage and kept scanning.
  `intraday_runner.stage_of` now normalises it.
- `features.bb_pct` stored for serial reverse-splitters and old inverse ETFs (adjusted prices up to $850M) is wrong
  in rows older than the incremental window: pandas' rolling std over the full history loses precision (BRTX 0.383 vs
  the true 0.199). **Measured 2026-12-25, no rebuild needed:** of 1.05M stored rows on the 314 tickers whose adjusted price
  ranges over 20,000x, 25,504 are off by more than 0.01, and all but 74 of those (13 tickers) belong to tickers flagged
  `data_quality`, which nothing trades or tests.

### Efficiency — the daily run (111 min on 12-09)

| stage | min | finding | plan |
|---|---:|---|---|
| [5c] Options paper | 21.6 | slowest stage, for research whose accounting is broken (above) | **done**: 1.3 min on 12-25 once the accounting was fixed (AE1-fix) |
| [9f] Factory pipeline | 15.0 | budget-bound backtests | **gone**: the stage was retired on 12-23 (no new candidates) |
| [2] Price top-up | 13.0 | network-bound yfinance batches | left alone: asking faster risks being refused, and the run ends six hours before the open |
| [5] Paper step | 11.5 | 3,002 rule-based funds share most of their ranks and look-backs (5,968 asked for, 1,012 different) | **done (AE3)**: `genome.Memo` works each one out once; signals identical on 400 random funds, about 10.5 -> 2.6 min |
| [3] Features | 11.3 | recomputed and rewrote all history for ~10,100 tickers (~33M rows) to add one day | **done (AE2)**: newest 80 rows from 680 bars. It then took 6.6 min, not 3: two passes over the 8 GB table before the work began (160 s). **AE3:** index lookups instead (9 s); 3.6 min on 12-25 |
| [9f2] Survivorship | 8.7 | tests only strategies that are new | **nothing to do**: 2 seconds since new candidates stopped on 12-23 |
| [9f5] Correlations | 6.2, 14.0 on 12-24 | nearly all of it was loading prices: `congress_trades.attach` rebuilt the whole date column once per ticker (6 of the 12 minutes), `load_exit_prices` scanned all 36M price rows for any window, and every window was loaded twice | **done (AE3)**: 12 -> 3 min, every weekly series and correlation identical; the first two fixes help every backtest |

Other: the database is ~23 GB (features 8 GB). `ANALYZE` and `VACUUM` were looked at on 2026-12-25 and are not needed: the file has
no free pages, and the heavy queries already look rows up by (ticker, date). `slots.py` loaded the whole factory pipeline on every trader run (fixed in wave 1).

### Security — good baseline, three small items

Good: secrets live outside the repo in mode-600 files (`~/.telegram`, `~/.alphavantage_key`, `~/.deepseek_key`,
`~/.config/stockbot2000/`); no `shell=True`, `eval`/`exec`, unsafe `pickle`/`yaml.load` or `verify=False`; every HTTP
call that runs has a timeout; the Control Center binds to 127.0.0.1 only; the Telegram bot answers only the owner's user
in the owner's chat, has no order commands and never executes message text; real-money orders go only through the risk
engine.

1. A stale Robinhood token copy, `~/.config/stockbot2000/robinhood_oauth.json.bak-1003` (2026-09-24). **Owner deletes it**
   (credentials; Claude does not delete them).
2. SQL is built with f-strings in many modules. Every case checked takes table/column names from code constants and
   values as `?` parameters; the Telegram bot passes no message text into SQL. Rule for new code: values always as
   parameters. `tests/regression/test_code_check.py` checks it (AE6).
3. `llm_report.py` called its LLM endpoint without a timeout — retired in wave 1.

### Readability and structure

- **231 flat top-level modules.** Clusters that are one subsystem split across many small files:
  crypto (12 files, ~3,300 lines), intraday (9), factory (8; its five `factory_families_*.py` are one file since 2026-12-25),
  universe (7), stop (5), strategy (5), knowledge (4), edgar (4), live (4).
- **Helpers copied between modules:** `_now` in 19 modules, `_rows` 7, `_iso`/`_pct`/`_num`/`_fmt` 5 each — one shared
  home (`timefmt.py` already exists for times).
- **Top-level functions that nothing referenced.** **Done 2026-12-25:** 15 removed, with `position_tracking.py` (its
  ledger was empty) and the never-filled `cross_validations` table. Kept on purpose: `killswitch.release_strategy` (the only
  way to release a strategy switch), `storage.flag_price_anomalies` (hand-run), `knowledge_factory.mark_independent` (the
  owner's ruling), the small builders in `seeds.py`, and those only a test uses.
- **CLAUDE.md is ~1,500 lines**, mostly dated session history; the current state is hard to find. Proposal: keep the
  current state and the rules in CLAUDE.md and move the dated history to `docs/HISTORY.md` (owner's call). AE5.
  **Done 2026-12-24:** 222 KB -> 17 KB; text moved word for word to `docs/HISTORY.md`, `docs/REFERENCE.md`, `docs/FINDINGS.md`.
- **Generated outputs were versioned:** 52 old run logs under `data/` and the daily research-integrity report (dirty tree
  every day) — untracked in wave 1. Still versioned on purpose: `backups/` (the off-VM copy).
- **95 ADO task files in `tasks/`**, all finished. **Done 2026-12-25:** one table, `tasks/DONE.md`; the texts are in git.

## Plan

| wave | what | risk | state |
|---|---|---|---|
| **AE1** | retire unreached modules and finished one-offs; unused imports; log rotation; untrack generated outputs | low (nothing scheduled used them) | **done 2026-12-10** |
| AE1-fix | options paper accounting | research only | **done 2026-12-12**: books check cash; splits priced; funds replayed as `PAPER_V2` beside the original |
| AE2 | incremental features build, verified equal to a full rebuild on a copy of the database | daily data; every consumer reads `features` | **done 2026-12-12**: newest 80 rows from 680 bars; equal on 32,000 stored rows except bb_pct on extreme-range tickers, where the new value is the correct one |
| AE3 | profile and speed up the slow stages (table above); `ANALYZE`/`VACUUM` | daily run | **done 2026-12-25**: the daily run took 44 minutes, 73 the night before (111 on 12-09); a third of what is left is the price download |
| AE4 | merge clusters into fewer modules (start with `factory_families_*` → one file, then crypto, intraday, stop); shared helpers; remove never-referenced functions; archive finished `tasks/` | imports change; live modules last, one per merge | **done 2026-12-25**: 240 -> 219 modules, 73,600 -> 70,000 lines (list at the end). **Left as they are, on purpose:** `intraday_*` (each file has its own job), `stop_conditions` (daily) and `stop_plans` (live), `crypto_benchmark` and `crypto_trend` (two users each), and helpers that share a name but not a meaning (`_rows`, `_pct`, `_num`, `_fmt`). The live modules lost only functions nothing calls |
| AE5 | CLAUDE.md split: current state + rules vs dated history | docs only | **done 2026-12-24** |
| AE6 | a linter in `requirements.txt` (pyflakes or ruff) and a test that fails on unused imports and on SQL values not passed as parameters | none | **done 2026-12-25**: pyflakes and `tests/regression/test_code_check.py` (also undefined names: none found). 38 unused imports removed; four query values made parameters. An import kept for its side effect says `# noqa: F401` |

## Retired in wave 1 (restore any with `git show 69c7fd4:<file>`)

| module | what it was |
|---|---|
| `nasdaq_turning_study.py`, `pair_stop_study.py` | registered experiments `nasdaq_turning_points_v1`, `pair_stop_study_v1` (COMPLETE; results in the registry and `reports/`) |
| `crypto_swing_study.py`, `earnings_call_test.py`, `options_liquid_test.py` | registered experiments, all FAIL, COMPLETE |
| `stop_study.py`, `experience_experiment.py`, `external_benchmark.py`, `analog_eval.py` | finished studies (Stage AD3.6, Addendum F E3, AD8.1, Stage P) |
| `audit_execution.py`, `audit_portfolio.py`, `audit_ranking.py`, `audit_survivorship.py` | Addendum F phases B–D, done 2026-10-13 (findings in `docs/AUDIT_*`) |
| `synthetic_delistings.py`, `synthetic_validate.py`, `retest_synthetic.py`, `stress_test.py`, `mc_1m.py`, `french_calibration.py` | the pre-Stage-M synthetic delisting generator and its users; superseded by `universe_synthetic_v5.py` |
| `score.py`, `check_exits.py` | the original smoke-test loop; replaced by `slot_trader.py` |
| `exit_adopt.py`, `knowledge_translate.py`, `backtest_first_shadow.py`, `fundamental_audit.py`, `data_audit.py`, `llm_report.py` | one-off adoption/translation/audit tools and the unused LLM narrative report |
| `ops/pipeline_loop.sh` | one-off backlog loop of 2026-09-27 |
| tests | `test_analog_eval`, `test_audit_phase_d`, `test_crypto_swing_study`, `test_earnings_call_test`, `test_experience_experiment`, `test_external_benchmark`, `test_options_liquid_test`, `test_stop_study` (their modules retired); `test_audit_phase_bc` keeps its capital-gate and funnel checks |

## Retired in wave 2, 2026-12-25 (restore any with `git show 43a08bc:<file>`)

| module | what it was |
|---|---|
| `promotion_policy.py`, `roster.py`, `allocation.py`, `live_pipeline.py`, `eligibility.py` | the Phase 10 promotion path, retired by the owner 2026-09-24; `ranking.py` and `slots.py` replaced it. Their tests went with them |
| `orders.py` | the slate of orders for a person to place, retired 2026-12-07; the slot trader places the orders |
| `consensus.py`, `conviction_walkforward.py`, `paired_etf.py`, `rescore.py` | finished studies of September: one rule from 455 survivors, the screens' walk-forward, the first ERX/ERY test (closed FAIL), old survivors against the new null. Their tables and findings stay |
| `stop_sweep.py`, `exit_sweep.py` | registered experiments `stop_width` and `exit_rules`, COMPLETE; the simulator's trailing stop keeps its test (`test_trailing_stop`) |
| `stop_adopt.py` | opened the paper funds with a 6x stop once, on 10-21; the funds go on |
| `backtest.py` | the original backtest of the model's score, replaced by `simulator.py`; the look-ahead test now checks the model's own split |
| `stop_loss.py` | one function, moved into `paper_trading.py`, its only user |
| `crypto_live.py` | merged into `crypto_broker.py`, its only user (crypto trading is off) |
