# Everything to test again (Stage AQ1)

Made by `retest_list.py --write` from `config/retest.yaml`; registry read from the backup of 2026-12-24. Rules for the retests: `docs/EXTERNAL_DATA.md`. No retest has been run.

**Inputs already changed**, whatever the new sources add:

- `prices`, 2026-12-17: split repair (P1.4). A test that ran before that day read the old values.
- `fundamentals`, 2026-12-23: rebuilt: F-score seeded with the prior filing, year-to-date cash flow annualised. A test that ran before that day read the old values.

**Inputs still to change:**

- `fred`: the publishers replace FRED (AP2)
- `dead`: only if filing phrases are added to the evidence of how companies died and the generator is rebuilt (AP6)

Order: the tests behind the real-money slots first (`published_basket_v1`, `nasdaq_turning_points_v1`, `ghm_cash_v1`, `slot_stops_wide_v1`, `entry_time_v1`, `stress_battery_v1`, `second_market_v1`), then `regime_map_v1`, then the rest.

## Registered experiments

test again: 30, check the code only; its one look is spent: 3, let it finish: 4.

| Experiment | Version, state | It said | Reads | Inputs changed | Now | New result |
|---|---|---|---|---|---|---|
| `seed_free_search` | v2, complete 2026-09-22 | partly refuted: seeds do not narrow the search, they plant shapes without support | prices | prices since 2026-12-17 | test again. search is frozen: needs the owner to lift it | |
| `value_score` | v1, registered | registered, never run | fundamentals, prices | no | test again. first run, not a retest | |
| `stop_width` | v1, complete 2026-09-24 | refuted: tight stops do not beat wide ones, for any entry rule | prices | prices since 2026-12-17 | test again | |
| `exit_rules` | v1, complete 2026-09-25 | early profit-taking lowers net per trade; two cells adopted | prices, fundamentals | prices since 2026-12-17; fundamentals since 2026-12-23 | test again | |
| `crypto_trend_grid` | v1, complete 2026-09-25 | 36 of 36 positive, registered after the fact, buy-and-hold beat every cell | crypto | no | test again | |
| `twin_test_v5` | v4, complete 2026-09-26 | failures fail, buyouts pass (four versions; v5c passed after five settings) | prices, dead | prices since 2026-12-17; dead to come | test again | |
| `twin_test_anchors` | v1, complete 2026-09-26 | price anchors brought neither failures nor buyouts closer | prices, dead | prices since 2026-12-17; dead to come | test again | |
| `forward_families_prospective` | v1, complete 2026-12-07 | 0 of 8 families pass | paper, prices | prices since 2026-12-17 | test again. a forward test: a new one starts from its own date; the old result stays | |
| `analog_vs_baseline_2026_10` | v1, complete 2026-10-13 | similarity does not pick better stocks | prices, fundamentals, dead | prices since 2026-12-17; fundamentals since 2026-12-23; dead to come | check the code only; its one look is spent. its test window was 2023 on | |
| `intraday_runner_v0_prospective` | v1, registered | not finished; negative so far | minute | no | let it finish | |
| `alpha_bench_v1` | v1, complete 2026-10-20 | 0 of 12 published signals validated, 8 replicated | prices, fundamentals | prices since 2026-12-17; fundamentals since 2026-12-23 | test again. 13F and filing phrases would be a separate experiment | |
| `classifier_timing_dial_v1` | v1, complete 2026-10-20 | pass on one look: correlation +0.36, t 6.4 | prices | prices since 2026-12-17 | check the code only; its one look is spent | |
| `market_timing_dial_shadow_v1` | v1, registered | not finished (about April 2027) | prices | no | let it finish | |
| `earnings_skip_v1` | v1, complete 2026-10-20 | fail: the skipped trades did better | prices, fundamentals, dead | prices since 2026-12-17; fundamentals since 2026-12-23; dead to come | test again | |
| `stop_width_slots_v1` | v1, complete 2026-10-20 | 6x ATR beats the current stop for most slot strategies | prices, fundamentals, dead | prices since 2026-12-17; fundamentals since 2026-12-23; dead to come | test again | |
| `crypto_swing_v1` | v1, complete 2026-10-21 | fail: 0 of 18 rules pay Robinhood's spread | crypto | no | test again | |
| `options_liquid_v1` | v1, complete 2026-10-22 | fail: no strategy passes with tight gaps | options, prices | prices since 2026-12-17 | test again | |
| `earnings_itm_call_v1` | v1, complete 2026-10-22 | fail: beats are predictable but priced in | options, fundamentals, prices | prices since 2026-12-17; fundamentals since 2026-12-23 | test again. Finnhub estimates would be a separate, forward-only experiment | |
| `pair_stop_study_v1` | v1, complete 2026-12-08 | Nasdaq: none; Energy: trailing 8x, and the rule lost about 28% a year from 2020 | prices | prices since 2026-12-17 | test again | |
| `nasdaq_turning_points_v1` | v1, complete 2026-12-09 | the GHM state rule passes (slot 1) | prices | prices since 2026-12-17 | test again | |
| `slot_stops_v1` | v1, complete 2026-12-11 | no tighter stop passes | prices, fundamentals, dead | prices since 2026-12-17; fundamentals since 2026-12-23; dead to come | test again | |
| `slot_stops_wide_v1` | v1, complete 2026-12-12 | 10x ATR for the Nasdaq slot; none for the others | prices, fundamentals, dead | prices since 2026-12-17; fundamentals since 2026-12-23; dead to come | test again | |
| `option_momentum_v2` | v1, complete 2026-12-13 | fail | options, prices | prices since 2026-12-17 | test again | |
| `sealed_holders_v1` | v1, complete 2026-12-17 | 0 of 5 holders pass on 2023 on | prices, fundamentals | fundamentals since 2026-12-23 | check the code only; its one look is spent | |
| `ghm_cash_v1` | v1, complete 2026-12-17 | pass: cash instead of PSQ in the down state (slot 1) | prices | no | test again | |
| `published_basket_v1` | v3, complete 2026-12-23 | v1 fail (defective), v2 and v3 pass (slot 3) | prices, fundamentals | no | test again. 2010-2022 only: 2023 on was its one look | |
| `entry_time_v1` | v1, complete 2026-12-23 | pass: buys wait until 10:00 ET | live, minute | no | test again | |
| `funding_rule_v1` | v1, registered | not finished: 60 sessions from 2026-12-24 | live | no | let it finish | |
| `regime_map_v1` | v1, complete 2026-12-23 | 6 of 16 strategies have a regime preference | prices, fundamentals, fred | fred to come | test again. first after the real-money tests: its readings change source, and credit may drop out | |
| `options_rules_v1` | v1, complete 2026-12-23 | 0 of 9 rules of thumb pass | options, prices | no | test again | |
| `stress_battery_v1` | after the backup | slot 3 passes; slots 1, 2 and 5 fail | prices, fundamentals, dead | dead to come | test again | |
| `published_shortlist_v1` | after the backup | 13 of 19 pass the battery, 10 frozen | prices, fundamentals, dead | dead to come | test again. the frozen ten stay frozen; their paper record goes on | |
| `overlap_t_v1` | after the backup | counting each entry date as separate evidence lets up to 32% of skill-less funds through | prices | no | test again | |
| `second_market_v1` | after the backup | 12 of 18 hold; slots 1, 2 and 5 do not | prices, fundamentals, dead | dead to come | test again | |
| `alpha101_v1` | after the backup | 0 of 50 pass | prices, dead | dead to come | test again | |
| `alpha101_real_v1` | after the backup | 0 of 50 make money on real companies only | prices | no | test again | |
| `pm_maker_v1` | after the backup | not finished: the rounds were still being read on 2026-12-25 | market | no | let it finish. Kalshi and Polymarket snapshots start the first night: no history to add | |

## Reports and studies without an experiment of their own

| Report | Run | Reads | Inputs changed | Now | New result |
|---|---|---|---|---|---|
| `audit_execution_2026-10-13.md` | 2026-10-13 | live, prices | prices since 2026-12-17 | test again | |
| `audit_forward_2026-10-13.md` | 2026-10-13 | paper, prices | prices since 2026-12-17 | test again | |
| `audit_pipeline_2026-10-13.md` | 2026-10-13 | paper | no | test again | |
| `audit_portfolio_2026-10-13.md` | 2026-10-13 | paper, prices | prices since 2026-12-17 | test again | |
| `audit_ranking_2026-10-13.md` | 2026-10-13 | paper, prices | prices since 2026-12-17 | test again | |
| `audit_selection_2026-10-13.md` | 2026-10-13 | paper | no | test again | |
| `audit_survivorship_2026-10-13.md` | 2026-10-13 | prices, dead | prices since 2026-12-17; dead to come | test again | |
| `backtest_first_shadow.md` | 2026-10-14 | prices, dead | prices since 2026-12-17; dead to come | test again | |
| `capital_gate_2026-10-13.md` | 2026-10-13 | paper, prices, dead | prices since 2026-12-17; dead to come | test again. runs nightly already | |
| `data_completeness.md` | 2026-09-22 | prices | prices since 2026-12-17 | test again | |
| `earnings_study_2026-10-19.md` | 2026-10-19 | prices, fundamentals | prices since 2026-12-17; fundamentals since 2026-12-23 | test again | |
| `external_benchmark_2026-10-19.md` | 2026-10-19 | prices, fundamentals | prices since 2026-12-17; fundamentals since 2026-12-23 | test again | |
| `fundamental_availability.md` | 2026-09-22 | fundamentals | fundamentals since 2026-12-23 | test again | |
| `hypothesis_scorecard_2026-10-13.md` | 2026-10-13 | paper | no | test again | |
| `integrity_2026-10-20.md` | 2026-10-20 | prices, fundamentals | prices since 2026-12-17; fundamentals since 2026-12-23 | test again | |
| `intraday_replay_2026-10-19.md` | 2026-10-19 | minute | no | test again | |
| `phase6_report.md` | 2026-09-24 | prices | prices since 2026-12-17 | test again | |
| `prediction_ladder_2026-10-20.md` | 2026-10-20 | prices, fundamentals | prices since 2026-12-17; fundamentals since 2026-12-23 | test again | |
| `profit_report_2026-10-13.md` | 2026-10-13 | live, paper | no | test again | |
| `stop_study_2026-10-19.md` | 2026-10-19 | prices, fundamentals | prices since 2026-12-17; fundamentals since 2026-12-23 | test again | |
| `lab_live_2026-12-08.md` | 2026-12-08 | live | no | a record, nothing to redo | |
| `lab_live_2026-12-11.md` | 2026-12-11 | live | no | a record, nothing to redo | |
| `ledger_check_2026-10-20.md` | 2026-10-20 | live | no | a record, nothing to redo | |
| `live_attribution_2026-10-19.md` | 2026-10-19 | live | no | a record, nothing to redo | |
| `what_is_profitable_2026-12-08.md` | 2026-12-08 | live, paper | no | test again | |

The other reports are the results of experiments above: `alpha101_2026-12-25.md`, `alpha101_real_2026-12-25.md`, `alpha_bench_2026-10-20.md`, `crypto_swing_2026-10-21.md`, `earnings_call_2026-10-22.md`, `experience_experiment_2026-10-13.md`, `ghm_cash_2026-12-17.md`, `intraday_prospective_2026-12-12.md`, `nasdaq_turning_2026-12-09.md`, `option_momentum_2026-12-13.md`, `options_liquid_2026-10-22.md`, `options_rules_2026-12-23.md`, `pair_stop_study_2026-12-08.md`, `published_basket_2026-12-17.md`, `published_basket_2026-12-17_v1_defective.md`, `regime_map_2026-12-23.md`, `risk_sweep_2026-10-20.md`, `second_market_2026-12-25.md`, `shortlist_battery_2026-12-25.md`, `slot_stops_2026-12-11.md`, `slot_stops_wide_2026-12-12.md`, `stress_battery_2026-12-24.md`.

## Findings (`docs/FINDINGS.md`)

| Finding | Date | Reads | Inputs changed | Now | New result |
|---|---|---|---|---|---|
| The $5 floor of every backtest | 2026-12-25 | prices | no | test again | |
| 212 large caps were invisible | 2026-09-22 | fundamentals | fundamentals since 2026-12-23 | check the repair still holds. fix_ticker_map.py runs nightly, [3a4] | |
| A filed DATE is not an acceptance TIME | 2026-09-22 | fundamentals | fundamentals since 2026-12-23 | check the repair still holds. applies to 13F and filing phrases too: both carry known_at | |
| The price-filter result | 2026-09-12 | prices | prices since 2026-12-17 | test again | |
| The search converged on its own seed | 2026-09-22 | prices | prices since 2026-12-17 | test again. with seed_free_search | |
| Survivorship bias, measured per date | 2026-09-22 | prices, dead | prices since 2026-12-17; dead to come | test again | |
| The trial counter is append-only | 2026-09-22 | none | no | check the repair still holds | |
| Search capacity is capped deliberately | 2026-09-12 | none | no | check the repair still holds | |
| Never version the database | 2026-09-12 | none | no | check the repair still holds | |
| Long/inverse ETF switching | 2026-09-17 | prices | prices since 2026-12-17 | test again | |
| Staleness was measured against the table | 2026-09-15 | none | no | check the repair still holds. extend to the new tables: AP4 | |
| A size floor, because price and volume | 2026-09-14 | prices, fundamentals | prices since 2026-12-17; fundamentals since 2026-12-23 | test again | |
| Two functions shared one SQL line | 2026-09-15 | none | no | check the repair still holds | |
| Fills happen on the NEXT bar | 2026-09-15 | prices | prices since 2026-12-17 | test again | |
| Size and liquidity in the fundamental screens | 2026-09-14 | prices, fundamentals | prices since 2026-12-17; fundamentals since 2026-12-23 | test again | |
| The exit-pricing bug | 2026-09-12 | prices | prices since 2026-12-17 | check the repair still holds | |
