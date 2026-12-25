# Finished tasks

The specifications of these tasks are in git, not here: `git show 43a08bc:tasks/COMPLETE/TASK-041.md`
(feedback: `tasks/feedback/`). `ado_task.py` reads this table for the next free number and for finished dependencies;
add a row when a finished task's file is removed.

| task | created | what |
|---|---|---|
| TASK-001 | 2026-09-22 | Create `data_audit.py`, which reports how complete the research universe actually is, and writes both a machine-readable and a human-readable report |
| TASK-002 | 2026-09-22 | Create `fundamental_audit.py`, which verifies that every fundamental fact carries the dates needed to answer "was this public on the decision date",  |
| TASK-003 | 2026-09-22 | Create tests/regression/test_value_fund.py, a regression test for the Stockbot Value Fund in value_fund.py, following the style of the existing files  |
| TASK-004 | 2026-09-22 | Restrict Value Fund candidates to common stock in value_fund.py |
| TASK-005 | 2026-09-22 | Add the Stockbot Value Fund to fund_report.py so it appears in the daily report alongside the paper funds and pair funds |
| TASK-006 | 2026-09-22 | Remove the alphabetical sampling bias from Value Fund candidate selection in value_fund.py, and report how much of the universe was actually scored |
| TASK-007 | 2026-09-22 | Fix the TypeError that TASK-006 introduced |
| TASK-008 | 2026-09-22 | Create tests/regression/test_promotion_policy.py, a regression test for promotion_policy.py, following the style of the existing files in  |
| TASK-009 | 2026-09-23 | Create tests/regression/test_allocation_roster.py covering allocation.py and roster.py, following the style of the existing files in  |
| TASK-010 | 2026-09-23 | Create tests/regression/test_stop_and_compute.py covering stop_conditions.py and compute_priority.py, following the style of the existing files in  |
| TASK-011 | 2026-09-23 | Create PROJECT_STATUS.md fresh |
| TASK-012 | 2026-09-23 | Create ARCHITECTURE.md |
| TASK-013 | 2026-09-23 | Create tests/regression/test_crypto_data.py covering crypto_data.py, following the style of the existing files in tests/regression/ |
| TASK-014 | 2026-09-23 | Add regression checks for value_fund.review_due() to tests/regression/test_value_fund.py |
| TASK-015 | 2026-09-23 | Create tests/regression/test_crypto_fund.py covering crypto_fund.py, crypto_orders.py, the crypto broker adapters in broker.py, and the crypto floors  |
| TASK-016 | 2026-09-23 | Create data_dictionary.py, which generates docs/DATA_DICTIONARY.md from the live SQLite schema (Phase 6 section 29) |
| TASK-017 | 2026-09-23 | Create changelog.py, which generates CHANGELOG.md from the git history (Phase 6 section 29) |
| TASK-018 | 2026-09-24 | Create tests/regression/test_accounting.py covering accounting.py and the two paper_trading.py fixes of 2026-09-24 |
| TASK-019 | 2026-09-24 | Create data_providers.py (a provider interface) and finsaber.py (a FINSABER validation-dataset provider and importer), Phase 13 §8-10 and Addendum B  |
| TASK-020 | 2026-09-24 | Create dataset_compare.py |
| TASK-021 | 2026-09-24 | Create factory_report.py |
| TASK-022 | 2026-09-24 | Create tests/regression/test_strategy_objects.py covering strategy_objects.py (Phase 13 H3 |
| TASK-023 | 2026-09-24 | Create tests/regression/test_discovery.py covering discovery.py (Phase 13 H9 |
| TASK-024 | 2026-09-24 | Create tests/regression/test_leagues.py covering leagues.py (Phase 13 H8 |
| TASK-025 | 2026-09-24 | Create tests/regression/test_robustness.py covering robustness.py (Phase 13 H10 |
| TASK-026 | 2026-09-24 | Create tests/regression/test_factory_pipeline.py covering factory_pipeline.py (Phase 13 H11-H13 |
| TASK-027 | 2026-09-25 | Create crypto_costs.py (Stage K1) |
| TASK-028 | 2026-09-25 | Create crypto_trend.py (Stage K3) |
| TASK-029 | 2026-09-25 | Create crypto_backtest.py (Stage K3) |
| TASK-030 | 2026-09-25 | Create crypto_trend_fund.py (Stage K4) |
| TASK-031 | 2026-09-25 | Create crypto_live.py (Stage K5 part 1) |
| TASK-032 | 2026-09-25 | Create crypto_broker.py (Stage K5 part 2) |
| TASK-033 | 2026-09-25 | Create item5.py (Stage M2b) |
| TASK-034 | 2026-09-26 | Create trading_calendar.py (Stage O) |
| TASK-035 | 2026-09-26 | Create factory_families_o.py (Stage O, Addendum E) |
| TASK-036 | 2026-09-26 | Create tests/regression/test_live_paths.py (Addendum D N2) |
| TASK-037 | 2026-09-26 | Create eod_report.py (Addendum D §16, Stage N10) |
| TASK-038 | 2026-09-26 | Create strategy_health.py (Addendum D §12, Stage N5) |
| TASK-039 | 2026-09-26 | Create published_signals.py (Stage L1) |
| TASK-040 | 2026-09-26 | Create published_library.py (Stage L2) |
| TASK-041 | 2026-09-26 | Create factory_families_l.py (Stage L3) |
| TASK-042 | 2026-09-26 | Create tests/regression/test_fcf_to_price.py |
| TASK-043 | 2026-09-26 | Create control_center_extra.py |
| TASK-044 | 2026-09-26 | Create live_feedback.py (Addendum D §11, Stage N6) |
| TASK-045 | 2026-09-26 | Create sue_features.py |
| TASK-046 | 2026-09-26 | Create telegram_bot.py |
| TASK-047 | 2026-09-27 | Create analog_eval.py |
| TASK-048 | 2026-09-27 | Create composite.py |
| TASK-049 | 2026-09-27 | Create insider.py |
| TASK-050 | 2026-09-27 | Create knowledge_extract.py |
| TASK-051 | 2026-09-27 | Create minute_bars.py (Stage Q3) |
| TASK-052 | 2026-09-27 | Create edgar_form4.py |
| TASK-053 | 2026-09-27 | Create congress_trades.py (Stage O-pol) |
| TASK-054 | 2026-09-27 | Create rotation.py |
| TASK-055 | 2026-09-27 | Create digest.py |
| TASK-056 | 2026-09-29 | Create signal_activity.py |
| TASK-057 | 2026-09-29 | Create kalman_pair.py |
| TASK-058 | 2026-09-29 | Create edgar_financials.py |
| TASK-059 | 2026-10-03 | Add a `[3c2]` step to `daily.sh` that refreshes the Robinhood OAuth token once per day, so the token does not expire between sessions |
| TASK-060 | 2026-10-03 | Append a "DISCOVERY TARGETS" section to the EOD Telegram report showing families that `discovery.weak_spots()` flags |
| TASK-061 | 2026-10-03 | Emit a `system_events` row when `strategy_health.py` records a new DEGRADING or FAILED state for a slot strategy |
| TASK-062 | 2026-10-03 | Add acceptance check 27 to `acceptance.py` |
| TASK-063 | 2026-10-03 | Add `--all-slots` flag to `signal_activity.py` that reads the current slot assignments from the database and prints an activity report for each of  |
| TASK-064 | 2026-10-03 | Add `open_fund`, `step_fund`, and `signal` functions to `kalman_pair.py` for the EWA/EWC long-only paper fund, and wire `--step` into `daily.sh [5]` |
| TASK-065 | 2026-10-04 | Extend the genome schema in `knowledge_extract.py` to include two optional stop fields — `take_profit_pct` and `trailing_atr_multiple` — so that  |
| TASK-066 | 2026-10-04 | Record the source's claimed result and Stockbot's actual backtest result on `knowledge_reproductions`, so they can be compared side by side (§19 of  |
| TASK-067 | - dependen | Stage O10 — Import JKP/OSAP published factors as knowledge library entries |
