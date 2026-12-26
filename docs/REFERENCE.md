# Reference — modules, tables, subsystems

Moved word for word out of `CLAUDE.md` on 2026-12-24. Dated sections were true on their date.

---

## Architecture

Grouped by what each module is for. Everything reads `config.yaml`; nothing
hardcodes paths, thresholds or model parameters.
Modules retired in the 2026-12-10 code review (27, nothing ran them) are listed with their restore
commit in `docs/CODE_REVIEW.md`.

### Core plumbing
| File | Role |
|---|---|
| `universe.py` | Ticker list (`sp500` / `all_us` / `custom`). Also owns `load_config()`, imported everywhere. |
| `runtime.py` | CPU thread caps and nice level. **Must be imported before numpy/pandas/xgboost.** |
| `storage.py` | Owns `market_data.db` — schema, upserts, ingest state. Only module writing SQL to it. |
| `costs.py` | Commission, spread by liquidity tier, slippage, SEC/FINRA fees. One cost model so backtest and paper agree. |
| `notify.py` | What reaches the phone (Telegram): `send` (the P&L reports) and `problem` (one line, once a day for each problem). `notify()` only writes to `logs/events.log`. |
| `pnl_report.py` | The daily and the weekly P&L message (Stage AH). Money moved in or out is taken out of the P&L. |
| `monitor.py` | Live process//job dashboard served on the VM. |

### Data acquisition
| File | Role |
|---|---|
| `backfill.py` | Resumable OHLCV loader. `--top-up` for daily use. Owns `last_market_session()`. |
| `data_pull.py` | yfinance fetch helpers. |
| `build_features.py` | Computes the 20 indicators across all history into `features`. |
| `features.py` | The 20 indicators per (ticker, date). No third-party TA lib. |
| `sec_fundamentals.py` | Pulls SEC company facts into `sec_filings` / `sec_facts`. |
| `value_metrics.py` | Derives ~40 value/quality metrics per filing, including point-in-time `market_cap` = shares reported x the close as traded that day (`filing_prices`; `--traded` fills it from `as_traded.py`), unknown when the day's trading does not fit it. |
| `fundamental_features.py` | Lags filings into `daily_fundamentals` so screens never see a filing before it existed. |
| `sec_gate.py` | One pace (0.15 s between requests) for every program that reads from the SEC, across processes, and an 11-minute rest for all after a 429. A new reader uses `sec_gate.ask(session.get, url)`. |
| `edgar_registry.py` | Point-in-time registry of every SEC annual filer, 1993-now. The only source reaching before 2008. |
| `edgar_events.py` | 8-K item codes as an event taxonomy. |
| `delistings.py` | The delisting registry. Reads its API key from `~/.alphavantage_key`, never the repo. |

### Survivorship bias
| File | Role |
|---|---|
| `reconstruct_universe.py` | Replays Internet Archive captures of the symbol directory. |
| `bias_benchmark.py` | Quantifies the bias in %/year against Ken French's CRSP-based series. |
| `bias_exposure.py` | Scores a strategy's dependence on deeply drawn-down names; gates the sealed stage. |

### The Strategy Lab
| File | Role |
|---|---|
| `genome.py` | The searchable rule representation, plus `shape()`, `value_range()`, `is_degenerate()`. |
| `simulator.py` | Vectorised scorer. **Fills at the next open**; exits priced off the unfiltered series. |
| `reward.py` | Fitness. Risk-adjusted, cost-net, scored against the null surface. |
| `benchmark.py` | The null: a surface over entry price x holding period. `--compare-fills` measures fill conventions. |
| `control.py` | Runs random genomes through the real gates. The ladder's false-positive rate. |
| `evolve.py` | The population loop. |
| `ledger.py` | Strategies, evaluations, promotions, lab_runs. |
| `promote.py` | Six-stage ladder; the sealed holdout is enforced in code. |
| `seeds.py` | 20 published strategies as a sanity baseline. |
| `paper_trading.py` | Advances open paper runs one day. The only unbiased measurement here. |

### Fundamental and conviction screens
| File | Role |
|---|---|
| `conviction.py` | The screens (Piotroski, Magic Formula, ValProf, Buffett, deep value). Ranks **within size buckets**. |
| `buffett.py` | QMJ-style quality score, and the Buffett's-Alpha reproduction. |
| `pead.py` | Post-earnings announcement drift / SUE. |

### Bull/bear ETF switching
| File | Role |
|---|---|
| `erx_momentum.py` | Momentum method grid + `run_switch()` + the random-switch null. |
| `pair_momentum.py` | The same across every pair and leverage level, with buy-and-hold as a second benchmark. |
| `pair_funds.py` | The switching funds: six bull/bear ETF pairs and the seven metal-or-cash funds of `metals.py` (second leg `-` = cash; `also` = a second ETF that must agree). Searches, opens and steps them. |

### Order execution (built 2026-09-22)
| File | Role |
|---|---|
| `signals.py` | The only shape execution accepts. `signal_id` is content-addressed, which is what makes retries idempotent. |
| `risk_engine.py` | What is ALLOWED, separate from what a strategy wants. Fails closed on any unknown. |
| `config/risk.yaml` | Execution limits. Deliberately NOT `config.yaml`, so a strategy edit cannot widen a risk limit. |
| `killswitch.py` | Six switches. `data/KILL_SWITCH` stops everything with no code running. |
| `broker.py` | `BrokerInterface`, `SimulatedBroker`, `RobinhoodBroker`, and the order state machine. |
| `execution.py` | The only path from signal to broker. Duplicate check, risk, build, submit, resolve, record. |

### The Strategy League (built 2026-09-22)
| File | Role |
|---|---|
| `league.py` | Strategy identity, immutable versioning, the 10-state lifecycle. Append-only; contains no `UPDATE`. |
| `migrate_league.py` | Brought the 21 forward funds in. **Moves no data** — points at the existing tables. |
| `scoreboard.py` | The persistent leaderboard. Its main job is **refusing to rank** a sample that cannot support a rank. |
| `degradation.py` | backtest -> forward, in mean per-trade terms. How predictive are our own backtests? |

### Point-in-time fundamentals (built 2026-09-22)
| File | Role |
|---|---|
| `pit_backfill.py` | Recovered `accepted` / `prevrpt` / `detail` for all 400,700 filings from the cached zips. |
| `pit_facts.py` | "What was knowable as of this exact date?" Resolves the first tradeable session per filing. |
| `industry.py` | SIC -> division and major group, **point-in-time**. A peer-grouping heuristic, never a feature. |
| `fix_ticker_map.py` | Which ticker a filing stands under, nightly: the common stock instead of a preferred or warrant series, the class that trades most, a new ticker since its first price, and the reports filed under an earlier SEC number (`earlier_numbers`, by equal figures; `--all` looks at every company, the nightly run at those new this year). `ticker_raw` keeps the first ticker. |

### Financial statements (built 2026-09-22)
| File | Role |
|---|---|
| `statements.py` | The three statements per filing, point-in-time. **"not reported" is never zero.** |

### The Research Library (built 2026-09-22)
| File | Role |
|---|---|
| `strategy_library.py` | Every strategy idea with provenance. `known_biases` and `limitations` are **required** fields. |
| `factory.py` | Governed generation. Five gates before a genome is drawn. **Cannot unfreeze itself.** |

### Phase 13 — the Strategy Factory (built 2026-09-24)
| File | Role |
|---|---|
| `accounting.py` | **The authoritative P&L.** Liquidation basis for every fund; restated beside the original curves, never over them. |
| `strategy_objects.py` | §13 metadata, metric snapshots and §37 decisions around the league identity. |
| `strategy_factory.py` | 40 families as economic hypotheses with fixed small grids. Templates, not search. |
| `factory_families.py` | The 27 families added since, one section per roadmap stage (Knowledge Library, published signals, short-term, composite and insiders, analogs). |
| `research_queue.py` / `library_bridge.py` | The research queue; library entries -> linked strategy objects. |
| `discovery.py` | What to test next: priority, budgets, failure records, recycling as new versions. |
| `robustness.py` | §28 collapse tests and pre-defined SPY regimes. |
| `stress_battery.py` | Stage AG: six stress tests on every sleeve holding real money, one verdict each (`--register`, `--run`, `--report`). Three adapters: genome, timing rule, factor basket. |
| `stress_gate.py` | Stage AG3/AG4: tests new strategies and records the battery's verdict beside each night's slot decisions (table `stress_gate_shadow`, `--report`). The rotation lets a newcomer in only on a PASS (`stress_gate.block_newcomers`); holders are only recorded. |
| `shortlist.py` | Stage AM: up to ten strategies from published rules, picked by a fixed rule, stress tested once and frozen (tables `shortlist`, `shortlist_nights`; `--register`, `--run`, `--report`). Nightly it records each one's paper trades since the freeze. Shadow: it fills no slot. |
| `second_market.py` | Stage AL: five tests of whether a strategy works where it was not found (table `second_market`; `--register`, `--run`, `--report`; nightly on what is new). Rules in `docs/SECOND_MARKET_PLAN.md`. Shadow: it changes no slot. |
| `alpha101.py` | Stage AI: the formula language of Kakushadze's "101 Formulaic Alphas" over a sessions x stocks panel, no look-ahead; `--units` finds formulas that depend on the price unit. The formula text is in `data/external/alpha101/` (not in git, not in the backup: rebuild with `--import` from the paper's text). Research only |
| `alpha101_run.py` | Stage AI2: the registered test of the 50 formulas (`alpha101_v1`; every formula in `alpha_trials` as `alpha101:<number>`). A split opens a new column, so no window mixes two price units |
| `pm_maker.py` | Stage AK: both sides of a 5-minute Bitcoin round offered at the start and left alone, on the finished rounds of Polymarket US (`pm_maker_v1`; `--collect` is resumable; data in `data/polymarket/`, not in git: the exchange forbids passing it on). |
| `book151.py` | Stage AO: eight rules from Kakushadze & Serur (2018) on 13 ETFs and SVXY, scored against the same funds at random dates (`book151_v1`; rows in `alpha_trials` as `book151:<name>`). Announcement dates in `data/macro_dates.csv`, 3-month VIX in `rates` as `VXVCLS` |
| `metals.py` | Stage AP: seven trend rules on gold, silver and platinum funds (GLD, SLV, PPLT), each holding its fund or cash as a `pair_funds` paper fund. One registered test (`metals_rules_v1`; `alpha_trials` as `metals:<name>`), the stress battery to 2022, and one look at 2023 on for the single candidate. `--open`, `--register`, `--run`, `--look`, `--report`. |
| `jkp_rules.py` | Stage AQ8: the 15 rules newly translated from published papers on 12-26 (24 papers), one registered test (`jkp_rules_v1`): 2016-2019, 2020-2022, both with the dead companies, one look at 2023 on. A rule stops at the first period it loses money on. Papers with the same rule point at the one tested. `--register`, `--run`, `--report`. |
| `etf_rules.py` | Stages AQ9, AQ11 and AQ16: 104 published timing, rotation, chart, calendar and macro rules on exchange-traded funds and two on companies new to the market (`new_listings`: the end of the quiet period, the first new high; dead companies are not in their test, so it reads too high), one published setting each (`RULES`; a larger weight is several funds that follow the same thing). Decided at the close, traded at the next open, stop 10 x ATR, at most 252 sessions. One engine for tests, paper and slots; same source (`etf_rotation`) and gates as `rotation_funds.py`: 2006-2019, 2020-2022, one look at 2023 on, then paper. `--run` tests only rules without a result (loop step `etf_rules`), `--report`. |
| `fund_navs.py` | Stage AQ14: closed-end funds' net asset values beside the close of the same day, as traded then (`fund_navs`: ticker, date, close, nav, dollars; `fund_navs_pulled`), from Yahoo (`XABCX` for fund ABC). `discounts` gives price over assets less 1 as it could be read at each close: one session late, unknown under $1M a day or for a pair that cannot be right. Read by `widest_fund_discounts`, `unusual_fund_discount` and `fund_discount_in_uptrend` in `etf_rules.py` |
| `index_members.py` | Stage AQ16: who joined and left the S&P 500 (from 2007), 400 (2012), 600 (2020) and the Nasdaq-100 (2007), read nightly from Wikipedia (`index_changes`: index, effective day, side, ticker, name, reason, day announced, `held` = our ticker for that company or empty), and the Dow's members since 2004 (`config/index_members.yaml`, kept by hand; the nightly step warns when a change is missing). `moves` adds where a company went (up or down an index, out of all, gone); `changed` and `dow_facts` are what ten rules of `etf_rules.py` read (`p.more`), with prices as traded then. Companies that left an index and have since disappeared have no prices here, so those tests read too high. |
| `industry_cols.py` | Stage AQ11: per industry (49 groups) and day: 6-month return, last week's return of its five largest stocks, median size (`industry_daily`), and at each month end how far cheap stocks stand below dear ones (`value_gap`). On the panel as `ind_*`. Starts 2009-07-29, when the filings start. |
| `event_cols.py` | Stages AQ11 and AQ15: what happened to a company, on the panel as `evt_*`. Days since a 13D filing, a spin-off (`edgar_forms`) or a split; from `filing_events`: days since an officer change, a restructuring, a self-tender, a proxy contest, a takeover filing, a share sale, a late notice or trouble (400 = none on record in the last 400 days, empty = company not on record), `evt_news`/`evt_news_burst` (8-K reports in a year, and in a quarter against the usual), `evt_report*` (days since the last results, days until the next are due, the share's move on them and on the last four). |
| `filing_events.py` | Stage AQ15: every 8-K item, late notice, share sale, tender offer, takeover filing and proxy contest of 38,605 companies since 1993 (`filing_events`: kind, cik, day = the first day whose close could know it; `filing_events_read`), from the SEC's bulk file of filing lists; each night the companies in the daily index are asked. |
| `run_model.py` | Stage AQ12: one boosted-tree model a year, trained on the years before it, gives each stock's odds of closing 20% higher and 20% lower 20 sessions after the next open. On the panel as `run_up`, `run_down`, `run_edge` (the first less the second), from 2016. Files in `data/run_model/` (git-ignored, rebuilt with `--build`); dead companies are scored by the same models in `survivorship_backtest.py`. Rules: `big_run`, `big_run_trend`, `big_run_likely` in `factory_families.py` |
| `deep_model.py` | Stage AQ11: neural networks (scikit-learn, three hidden layers, the average of five) that read only a stock's own returns over the last 1 to 240 sessions, divided by its own swing (Krauss, Do and Huck 2017). One set a year, trained on the ten years before it, on the stocks and days in `run_model.py`'s files, so it runs after that one. On the panel as `dnn_week` and `dnn_month`: the chance of ending the next 5 or 20 sessions in the better half of the day's stocks. Dead companies are scored from their own bars. Files in `data/deep_model/` (git-ignored) |
| `dividend_cols.py` | Stage AQ11: cash dividends on the panel as `div_*`: days since the last ex-day, days to the next expected one (worked out from past ones, never from an announcement), yield, growth on the year before, years in a row of raises, and a first dividend. Tables `dividends`, `dividends_pulled`; new ones come with the nightly top-up (`backfill.record_dividends`). Dead companies have none on file. Rules: `before_ex_day`, `dividend_capture`, `after_ex_day`, `dividend_raise`, `first_dividend`, `dividend_growers`. `payout`: what an exchange-traded fund paid out over the last year against its price that day, read by nine rules of `etf_rules.py` (`--pull --funds` once) |
| `guru_cols.py` | Stage AQ11: 13F filings of a fixed list of 37 well-known stock pickers (`guru_filings`, `guru_holdings`, `cusips`, `cusip_names`), XML and the typed tables before 2013, on the panel as `guru_*`: how many hold a stock, its largest share of one book, days since a purchase was filed. Issuer names are matched to companies through EDGAR's list of annual reports, dead ones included. The managers are remembered because they did well: results before 2013 read too high. Families `guru_*`. |
| `inst_cols.py` | Stage AQ11: the SEC's 13F data sets, every manager above $100M since 2013 (`inst_issuers`, `inst_stocks`, `inst_records`), on the panel as `inst_*`: change in the number of holders, how many of the 50 managers with the best record so far hold or have just bought a stock, the average record of its holders. Records use only earlier quarters. `by_price` (`--names`) finds out which stock an issuer is from the prices its holders reported (`issuer_ciks`), before any name. `--load`, `--build`, `--daily` (nightly; reads a new data set when one is due). Families `best_record_*`, `quality_of_holders`, `breadth_*`, `neglected`. |
| `wording_cols.py` | Stage AQ11: every 10-K since 2003 of our companies, dead ones included, against the one a year before (`filing_wording`; counts only, never the text), on the panel as `txt_*`: likeness of the words, of the risk factors, length and growth, days since filing. Families `lazy_prices`, `unchanged_risks`, `unchanged_and_rising`, `short_report`. |
| `cot.py` | Stage AQ11: the CFTC's weekly Commitments of Traders for 13 futures markets, as shares of open contracts in `rates` (`COT_<market>_COMM`, `_SPEC`), since 2002. Read six days after the Tuesday they describe. |
| `patterns.py`, `pattern_rules.py` | Stage AQ9b: 148 published patterns on single stocks, one column each (`pat_<name>`, 1 on the day the pattern completes): 36 candlesticks, 32 chart patterns, 32 trader setups, 48 indicators, plus 12 helper columns (exits, filters, ranking). Each is a factory family with its own stop and day limits. `storage.attach_fundamentals(extras=…)` and `storage.ensure_own` add the columns a rule names, and only those, so backtest, paper, battery and live read the same code. A rule whose column is missing stops the run. `patterns.py --list`. |
| `filing_ratios.py` | Stage AQ9c: growth against the same period a year earlier, trailing-year margins, return on capital, dividend, buyback and sales yields, net current asset value and PEG, one row per filing in table `filing_ratios`, on the panel as `fil_<name>` from the filing's first tradeable session for at most 200 days. Built nightly at [3a7]. 17 factory families read it (Magic Formula, net-net, CANSLIM, dividend growth, ...). Not the older growth columns of `value_metrics.py`: see `docs/FINDINGS.md`. |
| `catalogue.py` | Stage AQ9d: the list of every known kind of trading strategy (`config/strategy_catalogue.yaml`), what covers each one and what is still to be built, looked up in the database. Families the list does not name are added by themselves. `--write` makes `reports/strategy_catalogue.md`. |
| `remeasure.py` | Stage AQ9e: measure strategies again after the data behind their results was corrected (`CORRECTIONS`). `--run`: both windows, the companies that died, 2023 on, and the battery and second-market verdicts taken off so they are made again; best contenders first. `--reopen`: strategies rejected on the wrong numbers, or only as FRAGILE, once more through the pipeline as a new version. Every replaced row is kept in `superseded_results`. Resumable. `--report` sets before beside after. |
| `how_it_earns.py` | Stage AQ9f: HOW each contender makes its money, from its own simulated trades since 2007: win rate, size of wins and losses, time held, how trades end, years, kind of market, share of the few best trades, and what each condition of its entry rule adds. Table `strategy_how`; a step of the research loop, best contenders first. `--write` makes `reports/how_strategies_earn.md`. Measurement only. |
| `as_traded.py` | Stage AI1b: closes and volumes as traded (`prices` are adjusted for later splits, so an old price level knows the future). Files in `data/as_traded/`, not in git, rebuilt with `--pull`. Research only |
| `overlap_t.py` | Stage AJ: four ways to count the evidence in overlapping trades, tested on funds with no skill (`--register`, `--run`, `--report`). Pure functions the rotation can use. |
| `factory_pipeline.py` | DISCOVERED -> ... -> PAPER -> QUALIFIED -> LIVE_CANDIDATE. Backtests admit, only forward evidence qualifies. |
| `leagues.py` | Nine leagues, tiers per B11, evidence from accounting. |
| `data_providers.py` / `finsaber.py` / `dataset_compare.py` | Provider interface, the FINSABER validation store, cross-dataset checks and survivorship tags. |
| `signal_decay.py` | §20: decile spread by horizon, t-stat across dates. |
| `phase6_report.py` | Phase 6 §31: the final report and §30 checklist, built from the database and a test run. |
| `baselines.py` | Phase 6 §16: each forward fund vs cash, SPY, its index ETF, the matched-universe null and same-size random portfolios. |
| `regimes.py` | Phase 6 §21: predefined regimes (SPY bull/bear, vol, crisis + 3-month T-bill high/low at a fixed 2.0%), the `rates` table, and forward P&L by regime. |
| `model_calibration.py` | Phase 6 §19: ranking skill, calibration (Brier, log loss, ECE), economic value and net return by fixed confidence band — four questions, answered separately. |
| `data_dictionary.py` / `changelog.py` | Generate `docs/DATA_DICTIONARY.md` and `CHANGELOG.md`. |
| `run_bounded.sh` / `ado_ship.sh` | Memory-capped job launcher; ADO review-approve-merge helper. |
| `finsaber_pkl.py` | Streams FINSABER's pickles (27.3 GB) without loading them; a restricted pickle VM — only `datetime.date` may be built. |

### Addendum A — the trading engine (built 2026-09-24, LIVE since 15:39 UTC)
| File | Role |
|---|---|
| `ranking.py` | The single ranking: score = (k x backtest + n x paper) / (k + n) in net return per trade; losing backtest out; DEMOTED stays in the pool. What slots.py fills from. |
| `slots.py` | Who holds each of the ten slots. All ten follow the nightly rotation (`profit_rotation.py`, from the contender list); `fill_idle` gives money a strategy cannot spend to the next contenders. Pair funds (`pair:`) trade the ETF their fund holds, via `pair_funds.next_leg()`, with a `slots.pair_risk` ATR stop. The Value Fund (`value:`) trades its top-ranked holding with a `slots.value_risk` stop and sells when the fund sells. The older parts (a pinned slot, a slot reserved for metals, ranking.py's top five with a family cap) still work but own no slot now. Places no order. |
| `stop_plans.py` | Mandatory stop plans; valid only with a price stop; tightest wins; risk outranks strategy. Carries the genome's take-profit (an exit, never a stop). |
| `survivorship_backtest.py` | Every ranked strategy backtested with the synthetic dead companies (exclude / as_is / zero); ranking.py scores and gates on as_is. |
| `slot_trader.py` | Trades the slots through ExecutionEngine; `--auto` from cron; emergency policy; restart-safe via the orders ledger. |
| `quotes.py` | Live 1-minute quotes with a staleness refusal; the historical-intraday interface (not provided). |
| `market_caps.py` | Sourced market-cap fallback (Robinhood / yfinance, dated, <= 7 days) for names the filings miss. Never an assumed cap. |
| `account_rules.py` | Cash account: settled funds only (T+1 + 1 day margin). Margin: PDT entry stop. |
| `intraday.py` | Intraday signal engine, SHADOW only (B8). |
| `services.sh` | Installs the trader's cron line. |

### Addendum C — survivorship-bias-free universe (built 2026-09-24; in the ranking since the owner's 09-24 ruling)
| File | Role |
|---|---|
| `finance_database.py` | FinanceDatabase: sector / identifiers / delisted flag, no dates; attaches on ticker AND name only. |
| `universe_layer_a.py` | Which companies existed, 1996-2024, per-field provenance. |
| `universe_cohorts.py` | Real dead-company statistics by cohort; states its own clean-exit bias. |
| `universe_synthetic.py` | Tagged synthetic paths (v3, joint donor draws) for 7,618 unpriced dead companies. |
| `universe_loader.py` | `load_backtest_data(..., mode)` — exclude / real_only / as_is / zero / optimistic. |
| `universe_validate.py` | Discriminability gate, provenance checks, five-mode sensitivity. |

### Built 2026-09-25 (VM session)
| File | Role |
|---|---|
| `control_center.py` / `control_center.html` | The Control Center (Addendum D N1): read-only live view, served by `monitor.py --serve` on :8787. |
| `dead_evidence.py` | Stage M2: exit type, delisting date and evidence for dead companies from SEC filings. |
| `distress_donors.py` | Stage M3: real distress paths from our own prices, for synthetic failures to copy. |
| `universe_synthetic_v5.py` | Stage M4: generator v5 — evidence-first; what the backtests use. |
| `validate_v5.py` | Stage M5: realism per exit type, held out, one synthetic per real template. |
| `knowledge_library.py` | Stage O1-O2: the Knowledge Strategy Library and its importers. |

### Built 2026-09-27 (Stages S, T, O rev 2, O-ins, P4-P5, Q3, R6)
| File | Role |
|---|---|
| `lab_survivors.py` | Paper-tracks every Lab validation survivor (`lab_` funds, paper-only score). |
| `funnel.py` | Stage T: funnels, bottlenecks, `strategy_failures` reasons, near misses (daily). |
| `composite.py` | Stage S: IC-weighted, covariance-corrected multi-signal composite (`daily_composite`). |
| `knowledge_extract.py` | Source rules -> explicit fields + a labelled genome, via DeepSeek, with a verification pass. |
| `knowledge_factory.py` | Provenance, lineage, reproductions, controlled variants, multiple-testing ledger, the cycle. |
| `insider.py` / `edgar_form4.py` | SEC Form 4 insider trades: quarterly data sets 2006+ and a daily EDGAR feed. |
| `minute_bars.py` | 1-minute bars for the same-day universe, collected daily (free history is ~7 days). |

### The daily loop and reporting
| File | Role |
|---|---|
| `train_model.py` | Trains the XGBoost classifier. Owns `FEATURE_COLS`. |
| `walk_forward.py` | 31 rolling retrains; the out-of-sample prediction series. |
| `daily_picks.py` | **The daily book** — best candidate from every system, sell signals, the size floor. |
| `claude_fund.py` | The discretionary fund: positions chosen by judgement, not by the screens. |
| `fund_report.py` | One status line per fund across everything. |
| `experiments.py` | The experiment ledger CLI. |
| `daily.sh` | Orchestrates the 7 daily stages. |
| `research_loop.py` | **The research that never stops** (Stage AQ7): cron every 15 minutes, one step at a time from `config.yaml research:`, outside the daily job and market hours. `--report` shows what ran. |
| `combine.py` | Makes new strategies from the parts of the old ones, the library and random ideas, and tests them (Stage AQ6). |
| `ai_calls.py` | Claude's BUY or WAIT on each day's proposed buys (Stage AR2): prints the cases, stores the answers before the open in `ai_calls`, compares the paper results of BUY and WAIT after 100 closed trades. Changes no order. |
| `claude_research.py` | Stage AQ10: the brief of the scheduled Claude job (rule format, open kinds, topics searched, how its last strategies ended) and the door its finds come in by: source, valid rule and no duplicate, then the same tests as any other. |
| `contenders.py` | The list of possible real-money strategies, best first: made money on every period measured, with a stop and an exit limit (Stage AQ1). |
| `lab_loop.sh` | The evolutionary search: `--once` from the research loop, one run a day. |

Config lives in `config.yaml`. Nothing should hardcode paths, thresholds, or
model parameters — read them from config.

### Storage model

Two stores, different purposes.

**Market data** — `data/market_data.db` (SQLite), ~21 GB (2026-11-18; features 8.0, prices 2.8,
sec_facts 1.9, daily_fundamentals 1.4, options 1.4). Every table below
lives here.

*Prices and indicators*
| Table | What it holds |
|---|---|
| `prices` | 35.4M OHLCV bars, 13,121 instruments, 1962 to present. PK (ticker, date). |
| `features` | 33.8M rows of the 20 indicators. 31.5M fully non-null — the trainable set. |
| `symbols` | 13,182 listings tagged by `security_type`, with `data_quality` flags. |
| `ingest_state` | Per-ticker backfill progress. What makes the long load resumable. |
| `risk_metrics` | Monthly beta and idiosyncratic volatility. |

*Fundamentals*
| Table | What it holds |
|---|---|
| `sec_filings` / `sec_facts` | Raw SEC company facts. |
| `filing_prices` | The close and dollar volume as traded on each filing's day, kept because `prices` are re-adjusted later. |
| `fundamentals` | ~40 derived metrics per filing, including point-in-time `market_cap`. |
| `daily_fundamentals` | Those metrics lagged to the day they became public. Screens read this, never `fundamentals`. |
| `edgar_filers` / `edgar_companies` / `edgar_events` | Point-in-time filer registry and 8-K events. |

*Survivorship*
| Table | What it holds |
|---|---|
| `delistings` | 9,464 delisted listings with exact dates. 7,480 common stock; we hold prices for 418. |
| `historical_listings` / `archive_snapshots` | Internet Archive replays of the symbol directory. |
| `synthetic_companies` | Generated delisting paths. |

*The Lab*
| Table | What it holds |
|---|---|
| `strategies` / `evaluations` / `promotions` / `lab_runs` | Genomes, scores, ladder decisions, run metadata. |
| `benchmarks` | The null surface: 360 cells over window x horizon x price band. |
| `oos_predictions` / `oos_folds` | 7.6M walk-forward out-of-sample predictions. |

*Forward records — the part that matters*
| Table | What it holds |
|---|---|
| `paper_runs` / `paper_equity` / `paper_positions` / `paper_trades` | The 16 simulated funds. `label` and `family` name them. |
| `pair_funds` / `pair_fund_equity` | The switching funds: bull/bear ETF pairs, and metal or cash (`bear` = `-`). |
| `picks` | The daily book's recommendations, and the **actual fills** — `price`, `shares`, `entry_date`. |
| `claude_fund` / `claude_fund_meta` | The discretionary fund. Every position carries a written thesis. |
| `experiments` / `experiment_trades` | The experiment ledger. One row per test, ranked by money. |

**`paper_runs` stores each genome inline as JSON** rather than referencing
`strategies.id`. That denormalisation is why every forward test survived a
corruption that cost 5,767 strategy rows. Keep it.

**Trade ledger** — `slot_trades`, `orders`, `fills`, `slot_marks` and `live_equity` in the same database, backed up
every night (`backup.GROUPS`). The older `data/positions.db` was never written to and its module was retired 2026-12-25.

---

## The funds — what actually exists, 2026-09-17

Nothing here is estimated. `fund_report.py` rebuilds all of it daily.

**Real money.** One account, `••••6024` ("Agentic"), ~$89. Traded by the daily
book via a human placing the orders. The other three Robinhood accounts — Main
~$12.3k, Roth ~$1.9k, Robinhood-Managed ~$787 — are **not touched by this
system** and are reported only so one total exists.

**Paper funds, 16 open.** Named by what they trade, because opaque ids hid two
things worth seeing: 16 runs are about 5 distinct ideas, and whole families win
or lose together.

| Family | n | Average | Note |
|---|---:|---:|---|
| momentum | 8 | -2.40% | contains every winner |
| model | 1 | -4.90% | the XGBoost classifier |
| crash buyers | 5 | **-8.62%** | **every single one negative** |
| conviction | 2 | -2.71% | stalled 09-11 to 09-22, now running |

**The clearest lead this project has produced**: the same entry rule
(`pct_change(sma_200,3) > 0.02`) flips sign on stop width alone.

| Stop | Result |
|---|---:|
| 2.5 / 2.6 / 3.3 | +0.55% / +0.34% / **+1.72%** |
| 4.98 (x3) | -0.78% / -3.95% / **-8.30%** |

Tight stops win, wide stops lose, identical entry.

**REFUTED by the pre-registered sweep, 2026-09-24** (`stop_sweep.py`,
experiment `stop_width`, 2006-2019). Over fourteen years the `rising_200` entry
loses money net and trails the null in **all 30** stop x hold cells, and tight
stops do worse than wide ones — for all four entry rules tested. The forward
split below is 12 sessions in a market where this rule happened to work. Best of all 16 is
`MACD Pullback` at +2.00% — MACD in the top 30% but RSI still under 40.
**This is 11 days of forward data.** It is a lead, not a result.

**Pair funds, 5 open** (2026-09-15). Bull/bear ETF switching, $100 each.
See "Long/inverse switching" below.

**Claude Fund** — discretionary, unfunded, paper-tracked. Holds nothing. It
exists because the daily book *cannot* hold nothing: `top_n` always returns a
top N, so it fills five slots every morning whether or not five good ideas
exist. A fund that can decline to trade is a different instrument.

**The conviction funds were stalled for a reason nobody had checked — fixed
2026-09-22.** `conv_deep_value` and `conv_quality_value` sat frozen from
2026-09-11. The diagnosis recorded here was that their `strategy` field holds
`{"conviction": "deep_value"}` rather than a genome, so the stepper could not
advance them. **That was wrong.** `paper_trading._conviction_of` and
`_conviction_step` handle that shape correctly and log the real reason: *no
fundamental panel this week*.

`daily_fundamentals` stopped on 2026-09-11 and nothing rebuilt it. It is
derived from filings rather than bars, so the price top-up never touched it,
and `daily.sh` had no stage that did. Prices and features advanced every
morning; fundamentals did not, for eleven days.

**The freshness gate did not catch it because it only looked at `prices`.**
Every conviction screen in the daily book was reading eleven-day-old
fundamentals while the pipeline reported success — the same silent-staleness
failure as the 2026-09-15 bug, in a table the gate did not watch.

Both fixed: `daily.sh` gained a `[3b/10] Fundamental projection` stage, and
`freshness.check_derived()` now measures `features` and `daily_fundamentals`
against `prices` and fails the run when either falls behind. A missing table
fails too — a check that passes when its subject is absent is not a check.

**The general lesson, now costing this project a fourth bug: a freshness gate
protects only the tables it names.**

Both funds stepped on 2026-09-22 and are running: 10 positions each, **-2.60%
(quality_value)** and **-2.81% (deep_value)** since 2026-09-11.

**Their equity curves have an eleven-day hole and it was left there.** The
positions were chosen on 09-11 and the return across the gap is real, but the
daily path between the two marks does not exist and was not manufactured. Those
days were never stepped; writing them in afterwards would turn a gap in the
forward record into fabricated forward record, which is the one thing this
project's only unbiased measurement cannot survive.

## The Strategy League — built 2026-09-22, and it ranks nothing

Phase 7 Stage B. All 21 forward funds (16 paper + 5 pair) are registered with a
stable identity, an immutable version history and a lifecycle state. The
scoreboard, degradation tracker and eligibility rules run nightly from
`daily.sh`.

**Every one of them currently reports the same thing: not enough data.**

| | |
|---|---|
| ranked by the scoreboard | **0 of 21** |
| eligible for a live roster | **0 of 21** |
| measurable correlation pairs | **0 of 210** |
| degradation verdicts | **0** — 11 pairings, all provisional |

That is the correct answer, not a configuration problem. The funds hold a
**median of 7 equity marks** against a floor of 60, and a Sharpe from 7
observations is noise with a decimal point. **Do not lower `min_rank_marks` to
make the leaderboard populate** — a leaderboard of whoever got lucky in their
first fortnight is precisely the decision this league exists to prevent.

Four design rules that are load-bearing rather than stylistic:

1. **Identity splits from version.** `strategy_key` is who a strategy is;
   `version` is what it was. `definition_hash` covers entry, exit, sizing,
   holding period and parameters — and deliberately excludes labels, so a
   rename cannot fork a forward record and a rule edit cannot inherit one.
2. **State is derived from an append-only log, never stored in a column.** A
   column is something a person can set. For the record that would justify
   allocating capital, that difference is the point. `league.py` contains no
   `UPDATE` at all.
3. **The migration moved no data.** `paper_runs`, `paper_equity`,
   `paper_trades`, `pair_funds` and `pair_fund_equity` are never written by it;
   the league points at them. Nothing is copied, so nothing can be copied
   wrongly. Re-running it is a no-op.
4. **Unknown blocks.** An unmeasurable correlation is treated as correlated,
   not as independent — the same fail-closed rule as unknown market cap and
   unknown liquidity. Admitting unmeasured pairs is how five copies of one bet
   reach a roster that believes it holds five, and six of the sixteen paper
   funds really are one entry rule at different stop widths.

**The scoring formula is deliberately undecided.** Phase 7 asks for the
architecture to *test* formulas, so they are registered in `scoreboard.FORMULAS`
and every snapshot records which one produced it. `sharpe_only` exists as a
control: a considered formula that cannot beat ranking on raw Sharpe is not
adding anything.

### A units trap worth remembering — degradation, 2026-09-22

The first version of `degradation.py` divided the Lab's `net_pnl_usd` by a
fund's $100 capital. But that P&L is the sum across up to 20,000 independent
$20 trades over fourteen years, while a forward return compounds one $100 book
over weeks. It produced backtest figures of **3,428% to 26,065%** against
forward figures of a few percent, with every "survived" ratio near zero — a
table that read as a devastating finding about backtest reliability and was
purely a unit error. The docstring warning against exactly that trap was already
written above the line that walked into it.

Both sides are now **mean return per trade**, the only quantity a backtest and a
forward record both actually have.

## The Research Library — built 2026-09-22, nothing in it is SUPPORTED

Phase 8 Stage C. 35 entries covering every idea this project has implemented or
intends to test.

| status | n | meaning |
|---|---:|---|
| REFUTED | 16 | measured here, failed, and the encoding was faithful |
| INCONCLUSIVE | 5 | **our encoding** failed; the publication was never tested |
| HYPOTHESIS | 14 | recorded, not yet measured here |
| **SUPPORTED** | **0** | nothing has cleared a forward test |

**A citation is provenance, not a result.** Everything enters at HYPOTHESIS
whatever its pedigree. Novy-Marx is a reason to test gross profitability on this
data, not a reason to believe the answer first.

**Evidence is computed from the database at import, never typed in.** That is
how a retracted result outlives its retraction — this project has already had a
finding survive an hour past its own refutation because it was written down
somewhere else.

### "0 of 20 beat the null" — the precise version

The loose phrasing in this file is worth pinning down. Measured at import:

| | |
|---|---:|
| seed evaluations showing **positive excess over the null** | **40.3%** |
| seed evaluations **clearing the promotion gate** | **0%** |

Both are true and only the second means anything. The gate sits at the 95th
percentile of what random strategies achieve, so beating the null by a little is
what noise does too. The library stores both so the loose statement cannot be
mistaken for the strict one.

### A refuted ENCODING is not a refuted publication

Five of the twenty seeds say outright they are not the rule as published —
*"an adaptation, not the strategy"*, *"a z-score break and an N-day-high break
are not the same event"*, *"roc_10 is far shorter"* against Jegadeesh & Titman's
3-12 month formation. Their encodings failed here; the publications were never
run.

`strategy_library.NOT_FAITHFUL` names those five, and **only a FAITHFUL encoding
may be marked REFUTED**. The rest are INCONCLUSIVE with the deviation stated.
"Jegadeesh & Titman: REFUTED" is a far larger claim than anything measured here,
and it is the version someone would remember.

### Governed generation — the gates exist, the freeze stands

`factory.py` requires **all five** before a single genome is drawn:

1. A **registered experiment** — what is being tested and what would count as it
   failing, written before any result exists.
2. **`seed_mode: NONE`** — no hand-written rules, no descendants.
3. A **declared trial budget**, priced against the append-only ledger.
4. The **freeze explicitly acknowledged** in the experiment spec.
5. **Ancestry recording**, not switchable here.

Blockers accumulate rather than short-circuit, so governance reads as a
description of a legitimate run rather than a queue of obstacles to clear one at
a time.

**It cannot unfreeze itself.** `authorize()` reports whether a run *would* be
permitted. Flipping `search.mode` to ACTIVE is a human edit to `config.yaml`,
deliberately outside this code — a governor that can lift its own restriction is
not a governor. **Search remains FROZEN and every run is refused today.**

## The statement engine, and what it cannot see — 2026-09-22

`statements.py` exposes revenue, margins, balance sheet, cash flow and returns
per filing, point-in-time via `first_tradeable`. 16 SEC tags were added and the
70 cached quarters re-parsed: **`sec_facts` went from 19.0M to 23.5M.**

**Coverage is uneven, and that is a data fact rather than a bug.** Across 400
companies:

| field | coverage |
|---|---:|
| assets / equity / book value | ~98% |
| net income | 93% |
| revenue | 75% |
| EBITDA | 58% |
| **debt** | **38%** |

**Debt at 38% is the binding constraint on the valuation engine.** Many filers
never tag `LongTermDebtNoncurrent` or `ShortTermBorrowings`, so every EV-based
multiple — EV/EBITDA, EV/EBIT, EV/Sales — is computable for a minority of the
universe. Treating missing debt as zero would report those companies as
unlevered with an artificially low enterprise value: **the most flattering
possible error**, applied precisely to the companies we know least about.

### Two rules in this engine

**Absence is never zero.** A company that did not disclose R&D is not one that
spent nothing on it. Every figure is a number or `None`, and any ratio with a
missing input is `None`. The one deliberate default is at `_net_debt`: absent
short-term borrowings count as zero, safe *only* because it makes leverage look
better, so a company failing a leverage test fails on debt we can actually see.
**Missing cash is not defaulted**, because that would invent leverage.

**Capex is subtracted.** It is reported as a positive outflow; adding it to
operating cash flow turns the most capital-hungry companies into the database's
best free-cash-flow generators — a ranking that looks plausible and is exactly
inverted.

### INSERT OR REPLACE wiped two repairs — fixed at source

Re-parsing the zips **reverted every ticker repair and erased
`first_tradeable`**, because `INSERT OR REPLACE` deletes the whole row and
reinserts it. JPMorgan went back to `JPM-PM` within one reload.

`sec_fundamentals.py` now UPSERTs and will not overwrite `ticker` where
`ticker_raw` records a repair. **If you add a column to `sec_filings` that is
owned by another module, add it to that exclusion too** — a loader that
refreshes a row must not silently own every column in it.

## Scale targets

- Universe: **13,155 listings** from the NASDAQ Trader directory across NASDAQ,
  NYSE, NYSE American, NYSE Arca, Cboe BZX and IEX — every instrument type, each
  tagged. `universe.tradeable_types` keeps the scanner on common stock; the
  database deliberately holds the whole market.
- History: **full available depth**, 1962 to present.
- **Measured** database size: 8.5 GB on 2026-09-08; ~21 GB on 2026-11-18 (95 GB free). The original 14-19 GB estimate
  turned out to be in the right range only by accident — it assumed 20 years for
  6-8k common stocks, and the real shape is 60+ years for 13k instruments.
- Beware the earlier universe count of 6,169 "common stocks": **822 of those were
  not common stock** (closed-end funds, corporate notes, preferred, units). Fixed
  by `security_type` tagging on 2026-09-08.

### Host — migration completed 2026-09-08

Now running on the "Arena" VM. Hostname is `stockpicker2000` and the Linux user is
`stockpicker` — both predate the rename to Stockbot2000 and were left alone; only
the project is renamed. Repo at `~/stockbot2000`. Ubuntu 26.04 LTS.

Measured: **4 vCPU (1 socket) / 11.7 GB RAM / 194 GB disk** (165 GB free).

The disk was resized 2026-09-11 — the volume group had ~98 GB unclaimed, so `/`
was 97 GB against a 200 GB device. `lvextend -l +100%FREE` plus `resize2fs`
recovered it. Worth re-checking after any VM reconfiguration.

RAM is 11.7 GB, not the 12 GB planned. The Strategy Lab compute plan is sized
against the measured figure — see `docs/STRATEGY_LAB.md`.

**CPU is capped deliberately.** `runtime.py` holds OpenBLAS, OpenMP and XGBoost to
`compute.max_threads` (3 of 4 cores) and batch jobs call `be_nice()`. It must be
the *first* import in any entry point: those libraries read their thread counts
once at load time, so setting the variables after numpy is imported does nothing,
silently. Do not reorder those imports.

The old host (`betbot9000`) is not reachable from this VM. Code arrived by
manual file transfer, so **there is no git history before this point.**

CPU is fully committed across both VMs, so heavy jobs (historical backfill, model
training, strategy search) need an off-peak window. The strategy search and the
Ollama LLM step must not run concurrently — together they exceed 12 GB.

---

## AI Development Orchestration — BUILT 2026-09-22

Claude architects, specifies and reviews; a cheaper model implements; git is the
source of truth; `run_tests.sh` is the gate. Full documentation in `docs/ADO.md`.

```bash
python orchestrator.py next-task | implement TASK-nnn | test | review | approve | merge
```

Four rules that are load-bearing rather than stylistic:

1. **Nothing auto-merges.** A passing gate means known failures did not recur.
   Every defect in this project's history passed every test that existed when it
   shipped.
2. **A task without checkable acceptance criteria is refused**, because an
   ungated task has to be reviewed line by line, which is the cost being avoided.
3. **The model may only write files its task names.** Anything else is refused.
4. **Context is small and deliberate** — project state, conventions, named
   files, and the schema for database tasks. Never the repository, never the
   conversation.

First task cost **$0.0147** across three rounds. The two rejections are recorded
in `docs/ADO.md` because both were instructive: one audited the wrong database
entirely, and one was a context defect on my side rather than a model error.

---

## THE PROJECT DIRECTION — Phases 6-13

**A full revamp of the project's planning. All existing systems integrate into
this direction.** Phases 6-12 are built (stage tables in
`docs/ROADMAP_INTEGRATION.md`). **Phase 13 and Addendum A are BUILDING from
2026-09-24 under Addendum B** (`docs/ADDENDUM_B_FINAL_BUILD_DIRECTIVE.md`),
which resolves their open decisions — see the table at the end of
`ROADMAP_INTEGRATION.md`.

| Phase | | Spec |
|---|---|---|
| 6 | Research Integrity & Independent Validation | `docs/PHASE6_RESEARCH_INTEGRITY.md` |
| 7 | Continuous Strategy Laboratory & Paper Trading League | `docs/PHASES_7_11_STRATEGY_LEAGUE.md` |
| 8 | Continuous Strategy Discovery & Real-World Strategy Library | same |
| 9 | Fundamental Value Intelligence Engine | same |
| 10 | Live Capital Allocation & Strategy Promotion | same |
| 11 | Continuous Research Loop | same |
| 12 | Crypto Fund | `docs/PHASE12_CRYPTO_FUND.md` |
| 13 | Strategy Factory 2.0 + Data Integrity + Continuous Discovery | `docs/PHASE13_STRATEGY_FACTORY.md` |
| A | Autonomous 5-slot trading system | `docs/ADDENDUM_A_AUTONOMOUS_5_SLOT.md` |
| B | Final build directive | `docs/ADDENDUM_B_FINAL_BUILD_DIRECTIVE.md` |
| C | Survivorship-bias-free universe reconstruction (revision 2) — PLANNED; build only after the user confirms the staged plan and answers the questions in Stage J | `docs/ADDENDUM_C_SYNTHETIC_DELISTING.md` |
| D | Live Growth & Continuous Improvement — entered 2026-09-25; N1 Control Center built 09-25, N2-N9 open (§20 order) | `docs/ADDENDUM_D_LIVE_GROWTH.md`, Stage N |
| E | Knowledge Strategy Factory — entered 2026-09-25, O1-O4 + templates + O9 built; revision 2 entered 2026-09-27, recorded not built (`docs/ADDENDUM_E_REVISION_2.md`); the spec says "Stage N", tracked as Stage O (O1–O13) | `docs/ADDENDUM_E_KNOWLEDGE_FACTORY.md`, Stage O |
| T | Diagnostic: why no durable edge? — entered 2026-09-27, recorded not built; the strategy funnel, distinct hypotheses, near misses | `docs/STAGE_T_DIAGNOSTIC_FUNNEL.md` |
| F | Independent Profitability Audit (Stage AB) — entered 2026-10-13 from the independent review; an audit of the 7 forward-positive families, not a build; built 2026-10-13 (phases A–H) | `docs/ADDENDUM_F_PROFITABILITY_AUDIT.md` |
| G | Intraday Momentum Runner (Stage AC) — built and live in slots 3 and 5 from 2026-10-15 / 10-19, evidence gates waived by the owner | `docs/ADDENDUM_G_INTRADAY_MOMENTUM_RUNNER.md`, `docs/INTRADAY_RUNNER_PLAN.md` |
| H | Alpha Research and Validation Engine (Stage AD) + Claude's profitability plan — entered 2026-10-19, PLAN ONLY | `docs/ADDENDUM_H_ALPHA_RESEARCH_ENGINE.md`, `docs/STAGE_AD_PROFITABILITY_PLAN.md` |

Integration analysis — dependencies, module reuse, gaps, schema, risks, ordering
— in `docs/ROADMAP_INTEGRATION.md`.

**What changes, in one line:** Stockbot2000 stops being a system that searches
for a good backtest and becomes a research laboratory where strategies compete
continuously, are graded on a permanent scoreboard, and receive capital only
through promotion — with a separate Fundamental Value Engine feeding a distinct
long-term Value Fund.

Four things that reverse current behaviour, listed so they are seen before
anything is touched:

1. **Search freezes by default** (`SEARCH_MODE=FROZEN`). The watchdog must not
   restart a deliberately frozen search — a direct reversal of the watchdog
   installed 2026-09-19.
2. **Seeding becomes explicit and traceable** (`seed_mode: NONE`). No
   hand-written rules, no descendants of seeded strategies, ancestry recorded
   per strategy.
3. **Compute priority inverts**: data integrity first, strategy search last.
4. **Nothing is ever overwritten.** Strategy versions, scores, ranks and
   retirement records are immutable; a modified strategy becomes a new version.

**The central architectural rule of the new direction:** the live roster is the
top five *eligible* strategies after risk and correlation constraints — never
the five highest raw returns. Raw profitability alone would fill all five slots
with copies of the same trade. Beating SPY is a reference point, not a promotion
requirement.

**Three layers that must not be collapsed:** Research Factory creates and tests
ideas; Strategy League paper-trades and ranks them; Capital Deployment allocates
only to strategies that pass promotion and risk. The league must not be able to
call the broker.

---

## Phase 6: Research integrity & independent validation — BUILT 2026-09-22/24

**The new project direction.** Specification reproduced verbatim in
`docs/PHASE6_RESEARCH_INTEGRITY.md`; roadmap phase 15. **Built**: Stage A in
`docs/ROADMAP_INTEGRATION.md`, finished 2026-09-24 with baselines (§16),
calibration (§19), rate regimes (§21), `case_studies/TNON.md` (§24),
`docs/RESEARCH_METHODOLOGY.md` + `docs/EXPERIMENT_PROTOCOL.md` (§29) and
`phase6_report.py` (§31). The §31 report was run 2026-09-27 (`reports/phase6_report.md`); re-run with
`./run_bounded.sh ./venv/bin/python phase6_report.py`.

All existing systems integrate into this direction. Its premise is the project's
own record: the system has repeatedly produced apparent edges that were later
proven to be measurement artifacts, so the phase is about making it harder for
Stockbot2000 to fool itself rather than about finding another strategy.

Default assumption it imposes: **NO EDGE UNTIL PROVEN OTHERWISE.**

Items that reverse current behaviour, and so matter before touching anything:

- **`SEARCH_MODE=FROZEN`.** Continuous evolutionary search stops by default. The
  watchdog keeps monitoring but must NOT restart a deliberately frozen search.
  The stated reason is the multiple-testing burden of 1.03M trials, not a belief
  about momentum.
- **`seed_mode: NONE`** means no human-provided strategies, no hand-written
  rules, and no descendants of seeded strategies. Every strategy carries an
  ancestry record and a seed-derived strategy is never classed as an independent
  discovery.
- **Compute priority is inverted**: data integrity, forward testing, regression
  tests, independent validation, backtesting, and strategy search LAST.
- **Forward strategies are frozen on entry** and never modified retrospectively.

---

## Robinhood Agentic execution — core BUILT 2026-09-22

Specification in `docs/ROBINHOOD_AGENTIC.md`; status in `PROJECT_STATUS.md`;
roadmap phase 14. **Merged into this project, not forked into a separate tree** —
two systems against one 8.5 GB database was the risk being avoided.

Built and tested: signal schema, risk engine, six kill switches, broker
abstraction, order state machine, execution engine, shadow mode, and the runner.
**67 tests across 5 files, all passing.**

Built since (Addendum A, 2026-09-24): scheduled reconciliation (every
slot_trader run compares the slot log with the broker and halts on any
difference), order-state recovery on restart (LedgerSimulatedBroker rebuilds
from the orders ledger), and a per-trade reason on every slot trade. The LIVE
transmit path (`robinhood_live.LiveBroker`) and the acceptance checklist
(`acceptance.py`) were built 2026-09-24; LIVE has traded since 15:39 UTC that day.

Connects the strategy engine to the Agentic account via Robinhood's official
Trading MCP, with a deterministic execution pipeline — signal, risk engine,
order validation, execution, order state machine, reconciliation — and the LLM
as a supervisory layer outside that path.

Three things to know before touching it:

1. **Around half the 25 specified phases already exist here.** The spec is
   written greenfield; this project is not. Building a separate
   `robinhood_trading_system/` tree would fork the project into two half-systems
   sharing one 8.5 GB database. The spec document carries a phase-by-phase audit
   of what to reuse.
2. **The new work is narrow**: kill switches, the execution engine, the order
   state machine, live mode, order-state recovery, and a real test suite. Two
   tests exist today, which is the honest gap.
3. **Claude does not execute financial transactions.** Everything up to a fully
   validated, risk-checked, idempotent order object can be built and tested;
   placing it through the user's authorized MCP is the user's to enable and
   operate. Recorded in the spec so phase 17 does not discover it.

Five open questions are listed at the end of that document. The sharpest:
autonomous execution of a strategy with no demonstrated edge automates the
losses, and nothing in this project has yet demonstrated one.

---

## The Strategy Lab (built; search FROZEN since 2026-09-22)

A major scope addition, fully specced in `docs/STRATEGY_LAB.md`. Summary:

An evolutionary search engine that generates random strategy configurations,
scores them against history on a risk-adjusted reward, keeps and mutates the
winners, and promotes survivors through a validation gauntlet before any real
money is involved.

Key design points (do not silently change these — they were deliberate):

- **Reward is risk-adjusted, not raw profit.** Raw P&L maximization reliably
  discovers strategies that make enormous concentrated bets.
- **The action space is open-ended rule synthesis** as of 2026-09-11, changed
  from parameter tuning with the user's explicit agreement. The search composes
  entry and exit rules from primitives and operators; risk parameters stay as
  tuned genes. Reversed because parameter tuning can only re-tune an idea that
  already loses money after costs, and because net-of-cost fitness now exists to
  make open search survivable. Complexity is penalised so trees cannot grow until
  they memorise history.
- **Score against the null, never against zero.** Buying at random and holding
  five days was profitable in every window this project tests on, because the
  market rose. Scoring against zero rewards being long in a bull market, not
  selection — it let 57% of random strategies pass validation. `benchmark.py`
  computes what chance earns per window; fitness and every gate measure excess
  over it. **Re-run `control.py --calibrate` after any change to fitness, the
  simulator or the gates.** A gate never tested against noise is an assumption.
- **The null is a surface over price and holding period, not a number.** Both
  dimensions were loopholes while flat, and the search found each immediately.
  Holding period: the null is +0.07% at 5 days and +2.1% at 45, so a fixed
  5-day null paid a long-holding strategy 30x for drift it did not earn.
  **Price: the null runs from +25.2% at $5-6 to -0.5% at $100+ over a 45-day
  hold** (2020-22), so a market-wide null handed anything that bought cheap
  stocks an enormous unearned excess. Each trade is charged the null of its own
  entry price, interpolated in log price between band centres — see the next
  item for what that cost. Bands are configured in `config.yaml` under
  `benchmark.price_band_edges`, deliberately fine below $20 where nearly all the
  variation sits.
- **Net P&L in dollars is the headline metric.** Not AUC, not win rate, not
  Sharpe. Those are diagnostics of *why*; money is the test of *whether*. Report
  it first, everywhere.
- **The sealed holdout period is sealed.** Each strategy may be evaluated
  against it exactly once, ever. No peeking for early stopping, ranking, or
  "just checking."
- **Trial count is recorded** so a deflated Sharpe ratio can be computed. Testing
  200k strategies inflates the winner's apparent skill; the correction matters.

Modules (all built): `genome.py`, `simulator.py`, `reward.py`, `evolve.py`,
`ledger.py`, `promote.py` (`lab_dashboard.py` deleted 2026-12-07, unused).

---

## Open decisions — do not assume answers

1. **Survivorship bias — now ENUMERATED, not just estimated (2026-09-12).**

   **Every backtest figure is still roughly 10 points a year optimistic**, but
   the hole is now a list rather than an average.

   - `delistings.py` holds the Alpha Vantage registry: **9,464 delisted
     listings, 7,480 of them common stock, and we hold prices for 418 (5.6%).
     7,062 companies a backtest here can never buy**, each with an exact
     delisting date. That independently corroborates the Internet Archive
     figure of 9,029 by a completely unrelated method.
   - **Thin before 2009** — the registry records 4 delistings for all of 2008 —
     so it does *not* cover the financial crisis, which sits inside the
     2006-2019 search window. Use EDGAR for that era.
   - `edgar_registry.py` builds a point-in-time company registry from the SEC
     quarterly indexes, **1993 to now**: 303,383 annual filings, 38,876
     distinct companies, **31,752 (82%) that stopped filing**. Coverage of
     10-K filers by our price data runs **14% in 1998, 26% in 2007, 50% in
     2019, 77% in 2025** — improving toward the present, which is the signature
     of survivorship bias rather than of better collection.
   - `bias_benchmark.py` still gives the headline 10.4 points/year against Ken
     French's CRSP-based series. Treat it as an upper bound; it also contains
     composition differences.
   - **Prices for the dead remain unavailable from any free source.**
     FirstRateData sells 16,302 tickers including 7,000+ delisted back to 2000,
     which matches the size of our hole almost exactly, and is the cheapest
     thing that would close it. CRSP via WRDS is the academic standard and free
     with a university affiliation.

   **A trap worth remembering.** Measuring the 418 delisted names we *do* hold
   suggests delisting is nearly harmless: median drawdown 20%, mean final-60-day
   return **+1.3%**. That is wrong, and the reason is the whole problem in
   miniature — those 418 are the delistings that survived the survivorship
   filter, because a clean acquisition keeps its price history and a bankruptcy
   does not. Never calibrate the failure case on that sample.

   **Drawdown as a proxy for death is real but weak.** 15% of all rows sit more
   than 30% below their 200-day high; 38% of rows at actual delisting do. A 2.5x
   enrichment. `bias_exposure.py` is an ordering, not a probability.

2. **Survivorship-bias data source — interim decision made, still needs work.**
   yfinance omits delisted companies, so the universe excludes every bankruptcy and
   acquisition since 1962. Decided 2026-09-08: collect now and accept the bias, with
   `source` recorded per row and the symbol directory snapshotted daily so the gap
   stops widening. **That is an interim position, not a fix.** A flat haircut cannot
   correct it either, because the bias is not uniform across strategies and the Lab
   preferentially discovers the ones that exploit it. Full reasoning and a costed
   research path — free Internet Archive reconstruction first, paid point-in-time
   data second — are the first section of `BACKLOG.md`.
3. **Arena provisioning** — confirm 100 GB datastore availability and identify
   the other VM's quiet hours for the overnight search window.
4. **Paper-trading duration and funding stake** — no concrete rule agreed yet.
   Note this sits awkwardly against the $100 account cap: the Strategy Lab's
   promotion ladder ends in "funded, small fixed stake", but the mandate above
   caps total exposure at $100. Either the cap rises when the Lab goes live, or
   the funded stake comes out of the same $100. Undecided.

---
