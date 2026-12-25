# Who uses the outside data (Stage AP1)

Made by `data_use.py --write` from `config/data_use.yaml`. Do not edit by hand.

| Verdict | Files | Meaning |
|---|---:|---|
| **uses** | 8 | reads it now |
| **connect** | 14 | is to read it, in the step named |
| **rerun** | 78 | its result is redone in Stage AQ |
| **no** | 155 | does not need it |

## Uses it now

| File | What it is | Why |
|---|---|---|
| `daily.sh` | Daily capture | runs the nightly load, [11c] |
| `data_dictionary.py` | Generates docs/DATA_DICTIONARY.md from the live SQLite schema | loads, stores or serves it |
| `data_use.py` | Stage AP1: which parts of the system use the outside data (owner 2026-12-24: "ensure all existing systems and  | loads, stores or serves it |
| `external_data.py` | Stage AO: outside data sources beyond prices and filings (owner 2026-12-24) | loads, stores or serves it |
| `external_sources.py` | Stage AO: one loader per outside source | loads, stores or serves it |
| `market_regime.py` | Stage AF — the Market Regime Engine (owner 2026-12-23: "go ahead and build this"; plan | can read its series from the publishers instead of FRED (regimes.series_from, off) |
| `publisher_rates.py` | Stage AP2: the regime engine's series from the people who publish them, instead of from FRED (owner 2026-12-24 | loads, stores or serves it |
| `regimes.py` | Market regimes, defined in advance | can read its series from the publishers instead of FRED (regimes.series_from, off) |

## To connect

| File | What it is | Step |
|---|---|---|
| `backup.py` | Back up the data that cannot be regenerated | AO6: back up the new tables, once the repository is private |
| `composite.py` | Stage S multi-signal composite | AP6: 13F holders and filing phrases as inputs with a look-ahead check |
| `control_center.py` | The Stockbot2000 Control Center (Addendum D, Stage N1) | AP9: a panel with each source's last load |
| `control_center_extra.py` | Read-only data views for the Control Center panels (TASK-043) | AP9: a panel with each source's last load |
| `crypto_data.py` | Crypto OHLCV into its own table | AP8: Kraken closes as a second opinion on Coinbase |
| `dataset_compare.py` | Cross-dataset validation | AP5: compare tiingo and stooq closes with `prices` |
| `dead_evidence.py` | Stage M2 — real evidence for dead companies, from SEC filings | AP6: going-concern and weakness mentions as evidence of how a company ended |
| `freshness.py` | Data freshness as a metric that can FAIL a run | AP4: watch each new table against its source's own calendar |
| `genome.py` | The searchable strategy definition | AP3: know the new columns, so a rule can name them |
| `integrity_report.py` | Consolidated data-integrity report (Stage AD1, Addendum H Phase A) | AP4: count rows, gaps and first dates of the new tables |
| `regime_map.py` | Stage AF3 — which strategies do well or badly in which market regime (registered experiment `regime_map_v1`, p | AP7: readings of futures positions, macro and market odds, in shadow |
| `storage.py` | Owns the market-data database (`data/market_data.db`) | AP3: attach new point-in-time columns to a (ticker, date) frame, as it does fundamentals |
| `strategy_factory.py` | The Strategy Factory | AP6: families on 13F holders and filing phrases, registered first (no new candidates before the owner lifts market review #8) |
| `sue_features.py` | SUE per quarterly filing | AP6: Finnhub's dates and estimates beside EPS against a year earlier |

## Results to redo in Stage AQ

| File | What it is | Why |
|---|---|---|
| `alpha101_run.py` | The one registered test of the 50 formulas (Stage AI2, docs/ALPHA101_PLAN.md; every rule there was fixed befor | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `alpha_bench.py` | Alpha Research and Validation bench (Stage AD4, Addendum H Phases B-C) | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `analog.py` | The analog forecaster (Stage P, owner 2026-09-26/27) | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `audit_forward.py` | Addendum F, Phase A1-A3: audit forward-positive families from the raw trade records | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `audit_pipeline.py` | Addendum F, Phase B1/B2 — the funnel from hypothesis to real-money profit, and the ranked causes (read-only) | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `audit_selection.py` | Addendum F, Phase A4-A5: multiple testing across families and the enrollment event | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `backtest.py` | Backtests the full strategy (score >= threshold -> enter, ATR/fixed stop-loss -> exit, or horizon timeout -> e | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `baselines.py` | Baseline portfolios for every forward fund | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `benchmark.py` | The null hypothesis, measured | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `bias_benchmark.py` | Puts a number on our survivorship bias, in percent per year, using free data | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `bias_exposure.py` | How much does a strategy depend on companies that are missing from this database? The survivorship haircut in  | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `buffett.py` | Buffett's method, decomposed and implemented | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `capital_gate.py` | Addendum F, Phase C1 — an evidence-based eligibility gate for REAL capital, in SHADOW mode | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `consensus.py` | Build ONE strategy from what 455 survivors agree on, and test it once | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `control.py` | The random-strategy control | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `conviction.py` | The conviction book | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `conviction_walkforward.py` | Walk-forward the conviction screens | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `crypto_backtest.py` | Stage K3: backtest a fixed grid of crypto_trend genomes over daily crypto bars | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `crypto_benchmark.py` | What does chance earn in crypto? Phase 12. THE RULE THIS EXISTS TO ENFORCE --------------------------------- S | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `crypto_grid.py` | Grid-DCA on crypto, scored against the null | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `degradation.py` | How predictive are this project's own backtests? Phase 7, item 15. THE QUESTION ------------ Phase 7 asks for  | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `distress_donors.py` | Stage M3 — a library of REAL distress paths, for synthetic failures to copy | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `earnings_study.py` | Earnings-date study (Stage AD3.5) | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `edgar_events.py` | Corporate events from 8-K filings, and what actually happens afterwards | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `erx_momentum.py` | The ERX/ERY switching fund | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `evaluate_holdout.py` | The only process permitted to read the sealed window | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `evolve.py` | The evolutionary search | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `exit_sweep.py` | Exit-rule sweep | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `experiments/seed_free_search/run.py` | Seeded vs seed-free search, all else identical | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `forward_stats.py` | Statistics for forward-trading results, shared by funnel.py and audit_forward.py (Addendum F, A3-A4) | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `funnel.py` | Stage T — the strategy funnel, rebuilt from the database every day | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `holdout.py` | The unseen-data test | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `hypothesis_scorecard.py` | Addendum F, Phase E1/E2 — is the Knowledge Factory producing different economic hypotheses, and which should b | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `intraday_replay.py` | Intraday replays (Stage AD7.1-7.3) | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `intraday_sim.py` | Intraday Momentum Runner (Addendum G), M2: the minute-bar trade simulator | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `kalman_pair.py` | Stage AA: Kalman-filter ETF pair mean reversion (Chan 2013, Example 3.3) | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `market_checks.py` | Two checks against the bull-market problem, part of the testing group (owner, 2026-09-27: "implement the check | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `model_calibration.py` | Is the classifier's AUC worth anything in money? Phase 6 section 19. The XGBoost model ranks better than chanc | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `options_lab.py` | Options strategies | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `options_rules.py` | Option rules of thumb, tested (owner 2026-12-23: "Can these help our options strategies? Build these and run t | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `overlap_t.py` | Which t is honest when trades overlap? (Stage AJ, docs/OVERLAP_T_PLAN.md; the rules there were fixed before th | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `pair_momentum.py` | Long/inverse ETF switching, across every pair and every leverage level we hold | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `paired_etf.py` | The ERX/ERY paired-ETF switching experiment | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `pead.py` | Post-earnings announcement drift, sorted by surprise | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `phase6_report.py` | The Phase 6 final report | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `pm_maker.py` | Selling both sides of "Bitcoin up or down in 5 minutes" (Stage AK, docs/PM_MAKER_PLAN.md; rules fixed before t | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `predict_service.py` | Prediction service (Stage AD5, Addendum H Phase D) — research and SHADOW only | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `promote.py` | The promotion ladder | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `prospective_eval.py` | Pre-registered prospective test of the eight forward-positive families (Addendum F, Phase A4/A6) | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `published_library.py` | Stage L2: attach original-paper provenance to every JKP factor, measure the post-publication long-leg evidence | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `published_signals.py` | Stage L1: import published factor evidence (JKP + OSAP) and measure our families' long-leg returns before and  | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `random_control.py` | What does random look like after passing through THIS pipeline? Phase 6 section 17. THE QUESTION THIS ANSWERS  | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `regime_filter.py` | Bear-market protection for the five slots (owner, 2026-09-27: "1. Go") | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `rescore.py` | Re-score already-recorded strategies against the current null | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `reward.py` | Turns a simulated trade record into a single fitness number | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `risk_sweep.py` | Earnings-skip rule and stop widths, backtested (Stage AD3.5 / AD3.6) | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `robustness.py` | Robustness | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `rotation.py` | Sector / asset-class ETF rotation (relative + optional absolute momentum) | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `second_market.py` | Does a strategy also work where it was not found? (Stage AL, docs/SECOND_MARKET_PLAN.md; the rules there were  | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `shortlist.py` | The published shortlist (owner 2026-12-24: "go with this", docs/HISTORY.md 2026-12-25) | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `signal_decay.py` | Does the model's information survive past its training horizon? Phase 6 section 20. The classifier was trained | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `simulator.py` | Scores one genome against history | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `stop_sweep.py` | Sweep stop width against entry rule | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `strategy_diversity.py` | Choose the five slots as a set of DIFFERENT bets (owner, 2026-09-27: "go 2") | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `stress_battery.py` | Stage AG — the stress battery | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `survivorship_backtest.py` | Backtests that include the dead companies | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `synthetic_fundamentals.py` | Real fundamentals for the synthetic dead companies (owner, 2026-09-26: "fix the fundamental screens") | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `synthetic_volume.py` | Trading volume for the synthetic dead companies (owner, 2026-09-26: "fix the liquidity rules") | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `timing_shadow.py` | Market-timing dial, SHADOW (Stage AD4 follow-up, owner "go" 2026-10-20) | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `train_model.py` | Trains an XGBoost binary classifier | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `twin_test.py` | The twin test (Stage M5; docs/STAGE_M_RESEARCH.md §5.3) | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `universe_cohorts.py` | Addendum C (revision 2), Stage 2 — cohort statistics for companies that died | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `universe_synthetic.py` | Addendum C (revision 2), Stage 3 — synthetic price paths for dead companies we hold no prices for | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `universe_synthetic_v5.py` | Generator v5 (Stage M4) — dead companies built from evidence first | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `universe_validate.py` | Addendum C (revision 2), Stage 5 — is the synthetic data good enough to use, and how much does a strategy depe | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `validate_v5.py` | Stage M5 — realism graded PER EXIT TYPE, against the right real sample | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `value_score.py` | The multi-dimensional value score and watchlist | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |
| `walk_forward.py` | Walk-forward validation | a test or a study: rerun or reproduced in Stage AQ (docs/RETEST_LIST.md) |

## Does not need it

| File | What it is | Why |
|---|---|---|
| `acceptance.py` | The pre-LIVE acceptance checklist | keeps records of strategies, evidence or money, whatever data a strategy read |
| `account_rules.py` | Account-rule guard | decides or places real trades: reads the new data only through a strategy that passed Stage AQ, on the owner's word |
| `accounting.py` | The authoritative P&L. Phase 13 step H2; Addendum B §B18. ONE DEFINITION, EVERY FUND ------------------------- | keeps records of strategies, evidence or money, whatever data a strategy read |
| `ado_ship.sh` | ship.sh TASK-nnn — review -> approve -> commit task state -> merge, gate at each step | messages, pages, services or tools around the system |
| `ado_task.py` | The task | messages, pages, services or tools around the system |
| `allocation.py` | RETIRED 2026-09-24 (owner's decision) | retired 2026-09-24; kept so an old import fails with the reason |
| `allocator.py` | Evidence-gated allocator — SHADOW ONLY (Stage AD6, Addendum H Phase E) | decides or places real trades: reads the new data only through a strategy that passed Stage AQ, on the owner's word |
| `alpha101.py` | 101 Formulaic Alphas (Stage AI; Kakushadze 2016, arXiv 1601.00991) | loads or prepares another source, which stays as it is |
| `ancestry.py` | Where a strategy came from | keeps records of strategies, evidence or money, whatever data a strategy read |
| `as_traded.py` | Prices as traded (Stage AI1b) | loads or prepares another source, which stays as it is |
| `backfill.py` | Resumable historical backfill | loads or prepares another source, which stays as it is |
| `books.py` | Capital books and their limits in one place (Addendum D N9, owner 2026-09-27: "let's get options fully up") | decides or places real trades: reads the new data only through a strategy that passed Stage AQ, on the owner's word |
| `broker.py` | The broker seam | decides or places real trades: reads the new data only through a strategy that passed Stage AQ, on the owner's word |
| `build_dashboard.py` | Build the live status dashboard | messages, pages, services or tools around the system |
| `build_features.py` | Computes the 20 technical indicators for every ticker in `prices` and writes them to the `features` table | loads or prepares another source, which stays as it is |
| `changelog.py` | Generate CHANGELOG.md from the git history | messages, pages, services or tools around the system |
| `claude_fund.py` | The Claude Fund — positions I choose myself, tracked separately from the systems | steps paper funds by their own fixed rules: new inputs would change the record they are judged on |
| `compute_priority.py` | Compute allocation by priority | keeps records of strategies, evidence or money, whatever data a strategy read |
| `congress_trades.py` | Stage O-pol | loads or prepares another source, which stays as it is |
| `costs.py` | What a trade actually costs | keeps records of strategies, evidence or money, whatever data a strategy read |
| `crypto_broker.py` | Crypto behind the same BrokerInterface as equities (Stage K5 part 2) | decides or places real trades: reads the new data only through a strategy that passed Stage AQ, on the owner's word |
| `crypto_costs.py` | Stage K1: measure Robinhood crypto bid/ask spreads and serve a half-spread | loads or prepares another source, which stays as it is |
| `crypto_fund.py` | The crypto paper fund | steps paper funds by their own fixed rules: new inputs would change the record they are judged on |
| `crypto_live.py` | Thin, defensive client for Robinhood crypto orders, quotes and positions | decides or places real trades: reads the new data only through a strategy that passed Stage AQ, on the owner's word |
| `crypto_orders.py` | The crypto order slate | decides or places real trades: reads the new data only through a strategy that passed Stage AQ, on the owner's word |
| `crypto_slot_trader.py` | Crypto slots (Stage K5 / K6) | decides or places real trades: reads the new data only through a strategy that passed Stage AQ, on the owner's word |
| `crypto_trend.py` | Stage K3: the single simulation engine for low-turnover daily crypto rules | steps paper funds by their own fixed rules: new inputs would change the record they are judged on |
| `crypto_trend_fund.py` | Stage K4: forward paper funds for crypto_trend genomes | steps paper funds by their own fixed rules: new inputs would change the record they are judged on |
| `daily_picks.py` | The daily book | steps paper funds by their own fixed rules: new inputs would change the record they are judged on |
| `data_providers.py` | Provider interface for price data | loads or prepares another source, which stays as it is |
| `data_pull.py` | Pulls daily OHLCV history for the full universe in batched calls via yfinance | loads or prepares another source, which stays as it is |
| `delistings.py` | The delisting registry | loads or prepares another source, which stays as it is |
| `discovery.py` | Continuous discovery | queues, writes or translates ideas; a new input reaches it through strategy_factory.py |
| `drawdown_tiers.py` | Drawdown tiers (owner, 2026-10-13) | decides or places real trades: reads the new data only through a strategy that passed Stage AQ, on the owner's word |
| `edgar_financials.py` | Daily EDGAR 10-Q / 10-K feed into sec_filings / sec_facts | loads or prepares another source, which stays as it is |
| `edgar_form4.py` | Daily Form 4 insider-transaction feed straight from EDGAR. insider.py imports the SEC's quarterly data sets, w | loads or prepares another source, which stays as it is |
| `edgar_registry.py` | A point-in-time registry of every public US company, built from SEC EDGAR. The survivorship problem in one lin | loads or prepares another source, which stays as it is |
| `eligibility.py` | Correlation, and the top-five-ELIGIBLE rule | keeps records of strategies, evidence or money, whatever data a strategy read |
| `execution.py` | The execution engine | decides or places real trades: reads the new data only through a strategy that passed Stage AQ, on the owner's word |
| `experiment_registry.py` | Pre-registration | keeps records of strategies, evidence or money, whatever data a strategy read |
| `experiments.py` | The experiment leaderboard | keeps records of strategies, evidence or money, whatever data a strategy read |
| `factory.py` | Governed generation | queues, writes or translates ideas; a new input reaches it through strategy_factory.py |
| `factory_families_l.py` | Stage L3: families rebuilt from published signals that survived publication | queues, writes or translates ideas; a new input reaches it through strategy_factory.py |
| `factory_families_o.py` | Stage O: Knowledge Library translations into the Strategy Factory registry | queues, writes or translates ideas; a new input reaches it through strategy_factory.py |
| `factory_families_p.py` | Stage P3: the analog forecaster as a strategy family (owner, 2026-09-27) | queues, writes or translates ideas; a new input reaches it through strategy_factory.py |
| `factory_families_q.py` | Stage Q: short-term strategies (owner, 2026-09-27: "let's build the testing on short-term trading strategies") | queues, writes or translates ideas; a new input reaches it through strategy_factory.py |
| `factory_families_s.py` | Stage S3: the multi-signal composite as a strategy family | queues, writes or translates ideas; a new input reaches it through strategy_factory.py |
| `factory_pipeline.py` | The factory pipeline | queues, writes or translates ideas; a new input reaches it through strategy_factory.py |
| `factory_report.py` | Daily Strategy Factory report (Phase 13 §36) and global strategy scoreboard (§17) | queues, writes or translates ideas; a new input reaches it through strategy_factory.py |
| `features.py` | Computes technical features per ticker from the raw OHLCV history | loads or prepares another source, which stays as it is |
| `finance_database.py` | FinanceDatabase (github.com/JerBouma/FinanceDatabase) — the last Addendum C universe source | loads or prepares another source, which stays as it is |
| `finsaber.py` | FINSABER validation dataset | loads or prepares another source, which stays as it is |
| `finsaber_pkl.py` | FINSABER aggregated pickles | loads or prepares another source, which stays as it is |
| `fix_ticker_map.py` | Repair issuer tickers pointing at preferred series | loads or prepares another source, which stays as it is |
| `fund_report.py` | One daily status line per fund, across everything this project can actually see | messages, pages, services or tools around the system |
| `fundamental_features.py` | Project fundamentals onto the daily panel, point-in-time | loads or prepares another source, which stays as it is |
| `hold_period.py` | How long a strategy's trades last — so strategies can be compared per day held | keeps records of strategies, evidence or money, whatever data a strategy read |
| `industry.py` | Industry classification from SIC. Phase 9, item 25. WHY THIS EXISTS --------------- Item 27 wants valuation mu | loads or prepares another source, which stays as it is |
| `insider.py` | SEC Form 4 insider transactions (quarterly data sets, 2006 onward) | loads or prepares another source, which stays as it is |
| `intraday.py` | The intraday signal engine | decides or places real trades: reads the new data only through a strategy that passed Stage AQ, on the owner's word |
| `intraday_manager.py` | Intraday Momentum Runner (Addendum G), M2: the live position manager as a state machine | decides or places real trades: reads the new data only through a strategy that passed Stage AQ, on the owner's word |
| `intraday_momentum.py` | Intraday Momentum Runner (Addendum G) | decides or places real trades: reads the new data only through a strategy that passed Stage AQ, on the owner's word |
| `intraday_runner.py` | Intraday Momentum Runner (Addendum G) | decides or places real trades: reads the new data only through a strategy that passed Stage AQ, on the owner's word |
| `intraday_set.py` | The intraday strategy set (Stage Q2, owner 2026-09-27: test short-term trading) | decides or places real trades: reads the new data only through a strategy that passed Stage AQ, on the owner's word |
| `intraday_stops.py` | Intraday Momentum Runner (Addendum G), M2: the stop and exit rules as pure functions | decides or places real trades: reads the new data only through a strategy that passed Stage AQ, on the owner's word |
| `intraday_twin.py` | Intraday Twin-ETF Runner (Addendum G, owner 2026-10-16) | decides or places real trades: reads the new data only through a strategy that passed Stage AQ, on the owner's word |
| `intrinsic.py` | Intrinsic value | loads or prepares another source, which stays as it is |
| `item5.py` | Quarterly high/low prices from a 10-K's Item 5 (Stage M2b) | loads or prepares another source, which stays as it is |
| `item5_anchors.py` | Real quarterly price anchors for dead companies, from their 10-Ks (Stage M2b) | loads or prepares another source, which stays as it is |
| `journal.py` | The strategy journal and leaderboard movement (Addendum D N3/N4, owner 2026-09-27) | keeps records of strategies, evidence or money, whatever data a strategy read |
| `killswitch.py` | Six ways to stop trading, and one rule | decides or places real trades: reads the new data only through a strategy that passed Stage AQ, on the owner's word |
| `knowledge_extract.py` | Knowledge Factory machine translation layer (Addendum E rev 2 §8, N3) | queues, writes or translates ideas; a new input reaches it through strategy_factory.py |
| `knowledge_factory.py` | The Knowledge Strategy Factory loop — Addendum E revision 2 (Stage O), N1/N4-N11. Documented trading knowledge | queues, writes or translates ideas; a new input reaches it through strategy_factory.py |
| `knowledge_library.py` | Stage O (Addendum E) — the Knowledge Strategy Library | queues, writes or translates ideas; a new input reaches it through strategy_factory.py |
| `knowledge_pages.py` | The paper pages behind the 3,803 title-only Knowledge Library entries | queues, writes or translates ideas; a new input reaches it through strategy_factory.py |
| `lab_loop.sh` | Continuous strategy search | messages, pages, services or tools around the system |
| `lab_survivors.py` | Paper-track every strategy that survived the Lab's out-of-sample validation (owner, 2026-09-27: "do paper trac | steps paper funds by their own fixed rules: new inputs would change the record they are judged on |
| `lab_watchdog.sh` | Keeps the continuous strategy search alive | messages, pages, services or tools around the system |
| `league.py` | Strategy identity, immutable versioning and the lifecycle | keeps records of strategies, evidence or money, whatever data a strategy read |
| `leagues.py` | Nine leagues, one evidence source | keeps records of strategies, evidence or money, whatever data a strategy read |
| `ledger.py` | The idea ledger | keeps records of strategies, evidence or money, whatever data a strategy read |
| `ledger_check.py` | Ledger reconciliation to the cent (Stage AD1.3) | keeps records of strategies, evidence or money, whatever data a strategy read |
| `library_bridge.py` | Research library -> strategy objects | queues, writes or translates ideas; a new input reaches it through strategy_factory.py |
| `live_attribution.py` | Live attribution (Stage AD9.1-9.4) | keeps records of strategies, evidence or money, whatever data a strategy read |
| `live_feedback.py` | Stage N6: per-trade live feedback — expected vs realised, aggregated by strategy | keeps records of strategies, evidence or money, whatever data a strategy read |
| `live_pipeline.py` | RETIRED 2026-09-24 (owner's decision) | retired 2026-09-24; kept so an old import fails with the reason |
| `live_pnl.py` | What the system has actually made | keeps records of strategies, evidence or money, whatever data a strategy read |
| `llm/__init__.py` | Model-provider abstraction for AI Development Orchestration. | messages, pages, services or tools around the system |
| `llm/provider.py` | Model providers behind one interface | messages, pages, services or tools around the system |
| `market_caps.py` | Market cap for names the filings do not cover — a SOURCED fallback, never an assumed one | loads or prepares another source, which stays as it is |
| `migrate_league.py` | Bring the existing forward record into the league | keeps records of strategies, evidence or money, whatever data a strategy read |
| `minute_bars.py` | Stage Q3: accumulate 1-minute bars for the same-day trading universe | loads or prepares another source, which stays as it is |
| `monitor.py` | Live dashboard for everything running on this box | messages, pages, services or tools around the system |
| `multiple_testing.py` | How many times have we looked? Phase 6 section 18. WHY A SHARPE RATIO IS MEANINGLESS WITHOUT THIS ------------ | keeps records of strategies, evidence or money, whatever data a strategy read |
| `notify.py` | What reaches the owner's phone, and what only gets written down (rebuilt 2026-12-24, Stage AH) | messages, pages, services or tools around the system |
| `options_data.py` | Options data (Stage R, owner 2026-09-27: "build a paper trading system and back fill the database with public  | loads or prepares another source, which stays as it is |
| `options_live.py` | Real option orders for proven option strategies (Stage R7; owner 2026-09-27: "let's get options fully up"; "if | decides or places real trades: reads the new data only through a strategy that passed Stage AQ, on the owner's word |
| `orchestrator.py` | AI Development Orchestration | messages, pages, services or tools around the system |
| `orders.py` | Turn the daily book into an order list, and reconcile it against the real account | decides or places real trades: reads the new data only through a strategy that passed Stage AQ, on the owner's word |
| `outage_check.py` | Tell the owner when the server was down | messages, pages, services or tools around the system |
| `pair_funds.py` | Five long/inverse ETF switching funds, searched, opened and stepped daily | steps paper funds by their own fixed rules: new inputs would change the record they are judged on |
| `paper_all.py` | Paper-track every strategy idea (owner, 2026-09-26: "I don't want to lose any paper tracking of ideas") | steps paper funds by their own fixed rules: new inputs would change the record they are judged on |
| `paper_trading.py` | Forward paper trading | steps paper funds by their own fixed rules: new inputs would change the record they are judged on |
| `pit_backfill.py` | Backfill filing provenance from the cached SEC zips | loads or prepares another source, which stays as it is |
| `pit_facts.py` | "What was knowable on this exact date?" Phase 9, item 24. THE QUESTION THE SPEC DEMANDS AN ANSWER TO --------- | loads or prepares another source, which stays as it is |
| `pit_universe.py` | What an investor could actually have known about on a given date | loads or prepares another source, which stays as it is |
| `pnl_report.py` | The two messages the owner gets | messages, pages, services or tools around the system |
| `position_tracking.py` | SQLite-backed position tracker | decides or places real trades: reads the new data only through a strategy that passed Stage AQ, on the owner's word |
| `profit_report.py` | Addendum F, Phase F / H7 — profitability measured four ways, side by side, with the same definitions everywher | keeps records of strategies, evidence or money, whatever data a strategy read |
| `profit_rotation.py` | The nightly profit rotation (owner 2026-12-08: "I want a system that will always find the next best model and  | decides or places real trades: reads the new data only through a strategy that passed Stage AQ, on the owner's word |
| `promotion_policy.py` | RETIRED 2026-09-24 (owner's decision) | retired 2026-09-24; kept so an old import fails with the reason |
| `quotes.py` | Quote providers for the trading engine | decides or places real trades: reads the new data only through a strategy that passed Stage AQ, on the owner's word |
| `ranking.py` | One ranking for every strategy | decides or places real trades: reads the new data only through a strategy that passed Stage AQ, on the owner's word |
| `reconstruct_universe.py` | Rebuilds a point-in-time record of what was listed, from the Internet Archive | loads or prepares another source, which stays as it is |
| `research_integrity.py` | What can Stockbot2000 currently prove? Phase 6 section 26. This generates `reports/research_integrity_report.m | keeps records of strategies, evidence or money, whatever data a strategy read |
| `research_queue.py` | The research queue | queues, writes or translates ideas; a new input reaches it through strategy_factory.py |
| `restate_paper.py` | Restate closed paper trades at NEXT-OPEN fills (Addendum F, G1) — beside the originals, never over them | steps paper funds by their own fixed rules: new inputs would change the record they are judged on |
| `retest_list.py` | Stage AQ1: the list of everything to test again (owner 2026-12-24: "ensure all of the existing testing and con | messages, pages, services or tools around the system |
| `risk_engine.py` | The gate every order passes | decides or places real trades: reads the new data only through a strategy that passed Stage AQ, on the owner's word |
| `robinhood_live.py` | The LIVE broker | decides or places real trades: reads the new data only through a strategy that passed Stage AQ, on the owner's word |
| `robinhood_mcp.py` | The connection from this VM to Robinhood's Trading MCP — the transport under the LIVE broker | decides or places real trades: reads the new data only through a strategy that passed Stage AQ, on the owner's word |
| `roster.py` | RETIRED 2026-09-24 (owner's decision) | retired 2026-09-24; kept so an old import fails with the reason |
| `rotation_funds.py` | ETF rotation as strategies in the tournament (owner, 2026-09-27: sector / ETF rotation) | steps paper funds by their own fixed rules: new inputs would change the record they are judged on |
| `run_bounded.sh` | Run a batch job in its own systemd scope, under a memory ceiling | messages, pages, services or tools around the system |
| `run_tests.sh` | The quality gate | messages, pages, services or tools around the system |
| `runtime.py` | Process-wide CPU limits | messages, pages, services or tools around the system |
| `scoreboard.py` | The persistent strategy scoreboard | keeps records of strategies, evidence or money, whatever data a strategy read |
| `search_gate.py` | When the evolutionary search may start a run (owner, 2026-09-26: restart the search seed-free, winners to pape | keeps records of strategies, evidence or money, whatever data a strategy read |
| `sec_fundamentals.py` | Fundamental data from SEC XBRL filings | loads or prepares another source, which stays as it is |
| `seeds.py` | Published trading strategies, expressed as genomes | keeps records of strategies, evidence or money, whatever data a strategy read |
| `services.sh` | Always-on services (Addendum A §19, §27; build step I11) | messages, pages, services or tools around the system |
| `short_volume.py` | FINRA daily short-sale volume (Reg SHO), the free public source for the short_interest family (owner, 2026-09- | loads or prepares another source, which stays as it is |
| `signal_activity.py` | Measure how often a strategy's entry rule actually fires | keeps records of strategies, evidence or money, whatever data a strategy read |
| `signals.py` | The signal | decides or places real trades: reads the new data only through a strategy that passed Stage AQ, on the owner's word |
| `slot_trader.py` | The slot trader | decides or places real trades: reads the new data only through a strategy that passed Stage AQ, on the owner's word |
| `slots.py` | The five live slots | decides or places real trades: reads the new data only through a strategy that passed Stage AQ, on the owner's word |
| `statements.py` | The financial statement analysis engine | loads or prepares another source, which stays as it is |
| `stop_adopt.py` | Paper-track the wider-stop variants that passed the registered sweep (Stage AD3.6; owner 2026-10-21, option (a | steps paper funds by their own fixed rules: new inputs would change the record they are judged on |
| `stop_conditions.py` | When should the search stop? Phase 6 section 27. The spec says the system must be able to produce this output, | keeps records of strategies, evidence or money, whatever data a strategy read |
| `stop_loss.py` | Computes the stop-loss price for a new position, and checks open positions against current prices to flag exit | decides or places real trades: reads the new data only through a strategy that passed Stage AQ, on the owner's word |
| `stop_plans.py` | Mandatory stop plans | decides or places real trades: reads the new data only through a strategy that passed Stage AQ, on the owner's word |
| `strategy_health.py` | Stage N5: operational health of a strategy from its forward paper record | keeps records of strategies, evidence or money, whatever data a strategy read |
| `strategy_library.py` | The research library | keeps records of strategies, evidence or money, whatever data a strategy read |
| `strategy_objects.py` | The Phase 13 strategy object | keeps records of strategies, evidence or money, whatever data a strategy read |
| `stress_gate.py` | Stage AG3/AG4 — the stress battery beside every slot decision (plan | decides or places real trades: reads the new data only through a strategy that passed Stage AQ, on the owner's word |
| `telegram_bot.py` | Telegram command listener for Stockbot2000. Security model -------------- * Owner-only | messages, pages, services or tools around the system |
| `timefmt.py` | Times shown to the owner, in Pacific time (owner, 2026-09-26: "change the time to PST"; Stage N11) | messages, pages, services or tools around the system |
| `trading_calendar.py` | NYSE trading calendar from rules (Stage O) | decides or places real trades: reads the new data only through a strategy that passed Stage AQ, on the owner's word |
| `truth_set.py` | An immutable, versioned, hashed dataset the research system cannot modify | loads or prepares another source, which stays as it is |
| `universe.py` | Builds the ticker universe to scan | loads or prepares another source, which stays as it is |
| `universe_layer_a.py` | Addendum C (revision 2), Stage 1 — Layer A: which US companies existed | loads or prepares another source, which stays as it is |
| `universe_loader.py` | Addendum C (revision 2), Stage 4 — provenance-aware loading of real and synthetic bars, and the five sensitivi | loads or prepares another source, which stays as it is |
| `valuation.py` | Industry-aware valuation multiples | loads or prepares another source, which stays as it is |
| `value_fund.py` | The Stockbot Value Fund — paper only | steps paper funds by their own fixed rules: new inputs would change the record they are judged on |
| `value_metrics.py` | Constructed fundamental indicators | loads or prepares another source, which stays as it is |

## Nightly stages and services

| Where | Stage | Script | Verdict |
|---|---|---|---|
| daily.sh | $PY compute_priority.py --record "$stage | `compute_priority.py` | no |
| daily.sh | [1/10] Symbol directory — records listings and delistings | `universe.py` | no |
| daily.sh | [2/10] Price top-up | `backfill.py` | no |
| daily.sh | [3/10] Features | `build_features.py` | no |
| daily.sh | [3a2/10] SEC quarterly data sets | `sec_fundamentals.py` | no |
| daily.sh | [3a3/10] EDGAR 10-Q/10-K feed | `edgar_financials.py` | no |
| daily.sh | [3a4/10] Filing ticker repair | `fix_ticker_map.py` | no |
| daily.sh | [3a5/10] First tradeable session | `pit_facts.py` | no |
| daily.sh | [3a6/10] Value metrics (recent filings) | `value_metrics.py` | no |
| daily.sh | [3b/10] Fundamental projection | `fundamental_features.py` | no |
| daily.sh | [3b2/10] Earnings surprise | `sue_features.py` | connect |
| daily.sh | [3c/10] Market-cap fallback | `market_caps.py` | no |
| daily.sh | [3c2/10] Robinhood token refresh | `robinhood_mcp.py` | no |
| daily.sh | [3d/10] Rates series | `regimes.py` | uses |
| daily.sh | [3d2/10] Risk metrics (weekly) | `buffett.py` | rerun |
| daily.sh | [3d3/10] Short volume | `short_volume.py` | no |
| daily.sh | [3d4/10] Insider transactions | `insider.py` | no |
| daily.sh | [3d4b/10] Insider transactions (daily EDGAR) | `edgar_form4.py` | no |
| daily.sh | [3d4c/10] Congressional trades | `congress_trades.py` | no |
| daily.sh | [3d5/10] Minute bars | `minute_bars.py` | no |
| daily.sh | $PY crypto_data.py --load --interval 1h  | `crypto_data.py` | connect |
| daily.sh | $PY crypto_data.py --status >/dev/null 2 | `crypto_data.py` | connect |
| daily.sh | $PY crypto_data.py --load --interval 1d  | `crypto_data.py` | connect |
| daily.sh | $PY crypto_fund.py --step --mark >/dev/n | `crypto_fund.py` | no |
| daily.sh | $PY crypto_orders.py --build >/dev/null  | `crypto_orders.py` | no |
| daily.sh | $PY crypto_trend_fund.py --step --mark > | `crypto_trend_fund.py` | no |
| daily.sh | [4/10] Freshness gate | `freshness.py` | connect |
| daily.sh | [3g/10] Analog library (weekly) | `analog.py` | rerun |
| daily.sh | [3h/10] Analog scores (weekly) | `analog.py` | rerun |
| daily.sh | [3i/10] Analog scores (today) | `analog.py` | rerun |
| daily.sh | [3j/10] Multi-signal composite | `composite.py` | connect |
| daily.sh | [4a/10] Market regime | `market_regime.py` | uses |
| daily.sh | [4b/10] Capital books | `books.py` | no |
| daily.sh | [5/10] Paper trading step | `paper_trading.py` | no |
| daily.sh | [5d/10] Kalman pair step | `kalman_pair.py` | rerun |
| daily.sh | [6/10] Daily book | `daily_picks.py` | no |
| daily.sh | [7/10] Pair funds | `pair_funds.py` | no |
| daily.sh | [9k0/10] Restate paper trades (next-open fills) | `restate_paper.py` | no |
| daily.sh | [9k8/10] Profit rotation | `profit_rotation.py` | no |
| daily.sh | [8/10] Fund report | `fund_report.py` | no |
| daily.sh | $PY migrate_league.py --run >/dev/null 2 | `migrate_league.py` | no |
| daily.sh | $PY scoreboard.py --snapshot >/dev/null  | `scoreboard.py` | no |
| daily.sh | $PY degradation.py --record >/dev/null 2 | `degradation.py` | rerun |
| daily.sh | [9/10] Research integrity | `research_integrity.py` | no |
| daily.sh | $PY multiple_testing.py --snapshot --not | `multiple_testing.py` | no |
| daily.sh | $PY random_control.py --run 25 >/dev/nul | `random_control.py` | rerun |
| daily.sh | $PY stop_conditions.py > data/stop_condi | `stop_conditions.py` | no |
| daily.sh | $PY compute_priority.py > data/compute_s | `compute_priority.py` | no |
| daily.sh | $PY value_fund.py --review --if-due --ap | `value_fund.py` | no |
| daily.sh | [9b/10] Accounting | `accounting.py` | no |
| daily.sh | [9c/10] Research library sync | `library_bridge.py` | no |
| daily.sh | [9c1/10] Knowledge Library: JKP factors | `knowledge_library.py` | no |
| daily.sh | [9c2/10] Knowledge Factory cycle | `knowledge_factory.py` | no |
| daily.sh | [9c3/10] Library entries waiting | `knowledge_extract.py` | no |
| daily.sh | [9d3/10] Paper-track Lab survivors | `lab_survivors.py` | no |
| daily.sh | [9f2/10] Survivorship backtests | `survivorship_backtest.py` | rerun |
| daily.sh | [9f3/10] Unseen-window test | `holdout.py` | rerun |
| daily.sh | [9f4/10] Bull-market checks | `market_checks.py` | rerun |
| daily.sh | [9f5/10] Strategy correlations | `strategy_diversity.py` | rerun |
| daily.sh | [9g/10] League standings | `leagues.py` | no |
| daily.sh | [9h/10] Factory report | `factory_report.py` | no |
| daily.sh | [9i/10] Slot reassessment | `slots.py` | no |
| daily.sh | [9i2/10] Ranking snapshot | `journal.py` | no |
| daily.sh | [9j/10] Strategy health | `strategy_health.py` | no |
| daily.sh | [9k/10] Strategy funnel | `funnel.py` | rerun |
| daily.sh | [9k1/10] Capital gate (shadow) | `capital_gate.py` | rerun |
| daily.sh | [9k2/10] Allocator (shadow) | `allocator.py` | no |
| daily.sh | [9k3/10] Live attribution | `live_attribution.py` | no |
| daily.sh | [9k4/10] Runner signals (prospective) | `intraday_replay.py` | rerun |
| daily.sh | [9k5/10] Timing dial (shadow) | `timing_shadow.py` | rerun |
| daily.sh | [9k6/10] Forecasts (shadow) | `predict_service.py` | rerun |
| daily.sh | [9k7/10] Ledger check | `ledger_check.py` | no |
| daily.sh | [9k9/10] Stress gate | `stress_gate.py` | no |
| daily.sh | [9k10/10] Shortlist (shadow) | `shortlist.py` | rerun |
| daily.sh | [9k11/10] Second market (shadow) | `second_market.py` | rerun |
| daily.sh | $PY acceptance.py --no-suite > data/acce | `acceptance.py` | no |
| daily.sh | $PY build_dashboard.py >/dev/null 2>&1 | | `build_dashboard.py` | no |
| daily.sh | [10/10] Backup | `backup.py` | connect |
| daily.sh | [11/11] Options data (research, 20 min cap) | `options_data.py` | no |
| daily.sh | [11b/11] Options paper (research, 60 min cap) | `options_lab.py` | rerun |
| daily.sh | [11c/11] Outside data (research, 45 min cap) | `external_data.py` | uses |
| daily.sh | $PY notify.py --problem nightly "The nig | `notify.py` | no |
| services.sh | echo "$1 13-20 * * 1-5 cd $DIR && flock  | `slot_trader.py` | no |
| services.sh | LINE_CC | `monitor.py` | no |
| services.sh | LINE_SPREAD | `crypto_costs.py` | no |
| services.sh | LINE_CRYPTO | `crypto_slot_trader.py` | no |
| services.sh | LINE_PNL | `pnl_report.py` | no |
| services.sh | LINE_TG | `telegram_bot.py` | no |
| services.sh | LINE_NIGHT | `factory_pipeline.py` | no |
| services.sh | LINE_INTRADAY | `intraday_runner.py` | no |
| services.sh | LINE_INTRADAY_OLD | `intraday_runner.py` | no |
| services.sh | LINE_OUTAGE | `outage_check.py` | no |

## Config blocks

| Name | Verdict | Why |
|---|---|---|
| `ado` | no | settings of parts whose own verdict is above |
| `backfill` | no | settings of parts whose own verdict is above |
| `baselines` | no | settings of parts whose own verdict is above |
| `benchmark` | no | settings of parts whose own verdict is above |
| `capital` | no | settings of parts whose own verdict is above |
| `compute` | no | settings of parts whose own verdict is above |
| `conviction` | no | settings of parts whose own verdict is above |
| `costs` | no | settings of parts whose own verdict is above |
| `data` | no | settings of parts whose own verdict is above |
| `database` | no | settings of parts whose own verdict is above |
| `external_data` | uses | what to load; where the regime series come from |
| `factory` | no | settings of parts whose own verdict is above |
| `features_build` | no | settings of parts whose own verdict is above |
| `freshness` | connect | AP4: limits for the new tables |
| `intraday` | no | settings of parts whose own verdict is above |
| `intraday_twin` | no | settings of parts whose own verdict is above |
| `lab` | no | settings of parts whose own verdict is above |
| `labeling` | no | settings of parts whose own verdict is above |
| `league` | no | settings of parts whose own verdict is above |
| `league_families` | no | settings of parts whose own verdict is above |
| `leagues` | no | settings of parts whose own verdict is above |
| `llm` | no | settings of parts whose own verdict is above |
| `market_caps` | no | settings of parts whose own verdict is above |
| `model` | no | settings of parts whose own verdict is above |
| `options` | no | settings of parts whose own verdict is above |
| `paper` | no | settings of parts whose own verdict is above |
| `pnl_report` | no | settings of parts whose own verdict is above |
| `profit_rotation` | no | settings of parts whose own verdict is above |
| `ranking` | no | settings of parts whose own verdict is above |
| `regime_filter` | no | settings of parts whose own verdict is above |
| `regimes` | uses | what to load; where the regime series come from |
| `risk` | no | settings of parts whose own verdict is above |
| `scoresheet` | no | settings of parts whose own verdict is above |
| `search` | no | settings of parts whose own verdict is above |
| `slots` | no | settings of parts whose own verdict is above |
| `stress` | no | settings of parts whose own verdict is above |
| `stress_gate` | no | settings of parts whose own verdict is above |
| `survivorship` | no | settings of parts whose own verdict is above |
| `universe` | no | settings of parts whose own verdict is above |
| `universe_reconstruction` | no | settings of parts whose own verdict is above |

## Documents

| Name | Verdict | Why |
|---|---|---|
| `ADDENDUM_A_AUTONOMOUS_5_SLOT.md` | no | a specification, a plan or a dated record: kept as written |
| `ADDENDUM_B_FINAL_BUILD_DIRECTIVE.md` | no | a specification, a plan or a dated record: kept as written |
| `ADDENDUM_C_SYNTHETIC_DELISTING.md` | no | a specification, a plan or a dated record: kept as written |
| `ADDENDUM_D_LIVE_GROWTH.md` | no | a specification, a plan or a dated record: kept as written |
| `ADDENDUM_E_KNOWLEDGE_FACTORY.md` | no | a specification, a plan or a dated record: kept as written |
| `ADDENDUM_E_REVISION_2.md` | no | a specification, a plan or a dated record: kept as written |
| `ADDENDUM_F_PROFITABILITY_AUDIT.md` | no | a specification, a plan or a dated record: kept as written |
| `ADDENDUM_G_INTRADAY_MOMENTUM_RUNNER.md` | no | a specification, a plan or a dated record: kept as written |
| `ADDENDUM_H_ALPHA_RESEARCH_ENGINE.md` | no | a specification, a plan or a dated record: kept as written |
| `ADO.md` | no | a specification, a plan or a dated record: kept as written |
| `ALPHA101_PLAN.md` | no | a specification, a plan or a dated record: kept as written |
| `ARCHITECTURE.md` | no | a specification, a plan or a dated record: kept as written |
| `AUDIT_2026-11-18.md` | no | a specification, a plan or a dated record: kept as written |
| `AUDIT_A6_FAMILY_VERDICTS.md` | no | a specification, a plan or a dated record: kept as written |
| `AUDIT_BC_FINDINGS.md` | no | a specification, a plan or a dated record: kept as written |
| `AUDIT_D_FINDINGS.md` | no | a specification, a plan or a dated record: kept as written |
| `AUDIT_F_FINAL_REPORT.md` | no | a specification, a plan or a dated record: kept as written |
| `BACKLOG.md` | no | a specification, a plan or a dated record: kept as written |
| `CHANGELOG.md` | no | a specification, a plan or a dated record: kept as written |
| `CLAUDE.md` | uses | describes it |
| `CODE_REVIEW.md` | no | a specification, a plan or a dated record: kept as written |
| `DATA_DICTIONARY.md` | connect | AO5: regenerate from the server's database after the backfill |
| `DATA_USE.md` | uses | describes it |
| `EXPERIMENT_PROTOCOL.md` | no | a specification, a plan or a dated record: kept as written |
| `EXTERNAL_DATA.md` | uses | describes it |
| `FINDINGS.md` | connect | AQ5: correct every result that moved |
| `FUNDING_RULE.md` | no | a specification, a plan or a dated record: kept as written |
| `GIT_WORKFLOW.md` | no | a specification, a plan or a dated record: kept as written |
| `HISTORY.md` | uses | describes it |
| `IDEAS_LOG.md` | no | a specification, a plan or a dated record: kept as written |
| `INTRADAY_RUNNER_PLAN.md` | no | a specification, a plan or a dated record: kept as written |
| `INTRADAY_RUNNER_REVIEW_1.md` | no | a specification, a plan or a dated record: kept as written |
| `MARKET_REGIME_PLAN.md` | connect | AP2: name the publishers, after the switch |
| `MARKET_REVIEW_2026-12-23.md` | no | a specification, a plan or a dated record: kept as written |
| `NOTIFICATIONS_PLAN.md` | no | a specification, a plan or a dated record: kept as written |
| `OVERLAP_T_PLAN.md` | no | a specification, a plan or a dated record: kept as written |
| `PHASE12_CRYPTO_FUND.md` | no | a specification, a plan or a dated record: kept as written |
| `PHASE13_ARCHITECTURE_MAP.md` | no | a specification, a plan or a dated record: kept as written |
| `PHASE13_STRATEGY_FACTORY.md` | no | a specification, a plan or a dated record: kept as written |
| `PHASE6_RESEARCH_INTEGRITY.md` | no | a specification, a plan or a dated record: kept as written |
| `PHASES_7_11_STRATEGY_LEAGUE.md` | no | a specification, a plan or a dated record: kept as written |
| `PM_MAKER_PLAN.md` | no | a specification, a plan or a dated record: kept as written |
| `PROJECT_STATUS.md` | no | a specification, a plan or a dated record: kept as written |
| `README.md` | uses | describes it |
| `REFERENCE.md` | uses | describes it |
| `RESEARCH_METHODOLOGY.md` | no | a specification, a plan or a dated record: kept as written |
| `RETEST_LIST.md` | uses | describes it |
| `REVIEW_DRAWDOWN_15PCT_2026-11-07.md` | no | a specification, a plan or a dated record: kept as written |
| `ROADMAP.md` | no | a specification, a plan or a dated record: kept as written |
| `ROADMAP_INTEGRATION.md` | uses | describes it |
| `ROBINHOOD_AGENTIC.md` | no | a specification, a plan or a dated record: kept as written |
| `SECOND_MARKET_PLAN.md` | no | a specification, a plan or a dated record: kept as written |
| `STAGE_AD_PROFITABILITY_PLAN.md` | no | a specification, a plan or a dated record: kept as written |
| `STAGE_M_RESEARCH.md` | no | a specification, a plan or a dated record: kept as written |
| `STAGE_T_DIAGNOSTIC_FUNNEL.md` | no | a specification, a plan or a dated record: kept as written |
| `STAGE_T_FINDINGS_2026-09-27.md` | no | a specification, a plan or a dated record: kept as written |
| `STRATEGY_LAB.md` | no | a specification, a plan or a dated record: kept as written |
| `STRESS_BATTERY_PLAN.md` | no | a specification, a plan or a dated record: kept as written |
| `TEAM_REVIEW_2026-12-16.md` | no | a specification, a plan or a dated record: kept as written |
| `VALIDATION_FIREWALL.md` | no | a specification, a plan or a dated record: kept as written |
