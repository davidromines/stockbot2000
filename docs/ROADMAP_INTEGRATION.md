# Roadmap integration — Phases 6–13

The deliverable required by `PHASES_7_11_STRATEGY_LEAGUE.md`. Ten items, in the
order that document asks for them.

Written 2026-09-22 as the analysis that preceded implementation. Stages A–G have
since been built; the status tables in §10 are current. Stages H (Phase 13),
I (Addendum A, SIMULATION/SHADOW) and J (Addendum C) were built 2026-09-24.
Stages K-AA were built 2026-09-25 to 09-29 (see the table); Stage AB (Addendum F, profitability audit) was delivered 2026-10-13 (`docs/AUDIT_F_FINAL_REPORT.md`).

---

## 1. The project plan, updated

Eight phases now define the direction. Phases 1–5 (data, pipeline, environment,
smoke test, migration) and the numbered phases 06–15 already in `ROADMAP.md`
describe what was built; these describe where it goes.

| Phase | Name | Status |
|---|---|---|
| 6 | Research Integrity & Independent Validation | **built 2026-09-24** — Stage A; §16, §19, §21, §24, §29, §31 finished 2026-09-24. `phase6_report.py` writes the §31 report and §30 checklist |
| 7 | Continuous Strategy Laboratory & Paper Trading League | **built** — Stage B |
| 8 | Continuous Strategy Discovery & Real-World Strategy Library | **built** — Stage C |
| 9 | Fundamental Value Intelligence Engine | **built** — Stage D |
| 10 | Live Capital Allocation & Strategy Promotion | **built** — Stage E |
| 11 | Continuous Research Loop | **built** — Stage F |
| 12 | Crypto Fund | **built** — Stage G, `PHASE12_CRYPTO_FUND.md` |
| 13 | Strategy Factory 2.0 + Data Integrity + Continuous Discovery | **built 2026-09-24 (H1-H15), in daily.sh** — Stage H, `PHASE13_STRATEGY_FACTORY.md` |
| A | **Addendum A — Autonomous 5-Slot Trading System** (product definition; overrides ambiguity) | **I1-I14 built 2026-09-24; LIVE armed by the owner 2026-09-24 15:39 UTC (real orders, Agentic account)** — Stage I, `ADDENDUM_A_AUTONOMOUS_5_SLOT.md` |
| B | **Addendum B — Final Build Directive** (resolves the Stage H/I decisions; authorizes the build) | **in force 2026-09-24** — `ADDENDUM_B_FINAL_BUILD_DIRECTIVE.md` |
| C | **Addendum C (rev 2) — Survivorship-bias-free universe reconstruction** | **Stages 1-5 built 2026-09-24 on the recommended answers; generator fails the realism gate (AUC 0.768; v4 written 2026-09-24, not yet scored), so retest-only** — Stage J, `ADDENDUM_C_SYNTHETIC_DELISTING.md` |
| K | **Crypto earns a slot** (Stage K) | **K1-K6 built 2026-09-25** — spreads logged hourly (~1.9% round trip, US hours too); daily bars to 2015; 36-cell trend grid (all net positive, bull-market dominated); three trend paper funds opened; crypto slot trader with a resting broker stop. Ranking/slot wiring on branch `stage-k/ranking` (owner merge); how crypto competes for slots and arming (`allow_crypto`, K7) are the owner's |
| L | **Published signals as a strategy source** (Stage L) | **L1-L3 built 2026-09-26** — JKP Global Factor Data US (153 factors, CRSP, dead included) + OSAP SignalDoc loaded (OSAP Drive quota-blocked); post-publication evidence for 16 families: value, earnings yield, Piotroski, momentum survive at t > 3; liquidity and size premia gone. L2: 142 library entries, 10 adopt candidates (t > 3); L3: momentum 9-1 (PAPER), 12-1 (rejected), fcf_to_price (capex subtracted), earnings surprise (`sue_features.py`, 7 of 8 to PAPER). L4 = owner |
| M | **Realistic dead companies — generator v5c** (Stage M) | **v5c in use 2026-09-26** — 41,120 filed Item 5 price anchors; failures graded against held-out REAL failures with the measured pre-death drift (-0.516): realism gate 0.597 (< 0.60), twin test -0.38%/trade synthetic vs -0.45% real; French CRSP gap +10.6 -> +4.0 pp/yr; dead companies carry their own SEC filings (`synthetic_fundamentals.py`, 22% priced at the filed level) and a volume model fitted on 228 real dead (`synthetic_volume.py`). 24 strategies leave the ranking incl. the Rising 200 slot holders. M7 (paid data) = owner |
| D | **Addendum D — Live Growth & Continuous Improvement** (Stage N) | **N1-N12 all built; complete as of 2026-10-03** (N1 Control Center 09-25; N3-N9, N11, N12 built 09-26/27; N2 N5 N6 N10 by DeepSeek TASK-059/060/061/063 10-03/05). Build order was the spec's own (§20); every item shipped. `ADDENDUM_D_LIVE_GROWTH.md`. **2026-10-12 addition (not in the spec, owner request):** `daily_snapshot.py`, a one-page image report for the owner's phone, built and tested, paused before cron wiring for the owner's design sign-off |
| E | **Addendum E — Knowledge Strategy Factory** (Stage O; the spec titles itself "Stage N", renamed because N is Addendum D) | **O1-O13 all built; complete 2026-10-05** (O1-O9 + revision 2 built 09-25/27 as below; **O10-O13 built 2026-10-05**: O10 `knowledge_library.py import_published_factors` — 153 JKP factors seeded as `KNOWN_FACTOR`; O11 `sync_results` copies latest backtest net/trade into `knowledge_reproductions`; O12 `queue_hybrid_seeds` queues passing reproductions as seeds for governed machine mutation, inert until `search.mode: ACTIVE`, never imports `evolve.py`; O13 daily DB-based ingestion + on-demand network imports). `ADDENDUM_E_REVISION_2.md` adds research lineage, source independence, reproduce-first, multiple-testing counts per lineage — documented trading knowledge (papers, factors, books, open-source) as a second strategy source beside machine discovery, provenance-aware, into the SAME pipeline and ranking. `ADDENDUM_E_KNOWLEDGE_FACTORY.md` |
| P | **Analog forecaster** (Stage P, owner 2026-09-26) | **P1-P5 built 2026-09-27** (P4: per-trade stop at the analogs' 10th-percentile outcome, `risk.stop_pct_col`, family `analog_stop`, kept out of live slots until the live stop plan carries it; P5: Control Center analog view) (`analog.py` library + matches + daily scores attached as analog_p_up / analog_mean / analog_q10; `analog_eval.py` walk-forward vs XGBoost, DeepSeek TASK-047; `analog_top` family, paper-tracked) — for each candidate today, find the most similar past situations (chart shape + indicators + point-in-time fundamentals, same size bucket, dead companies included) and read what happened next: probability of a rise, median and worst move over the holding period. P1 similarity features and a fast nearest-neighbour index over the history; P2 walk-forward test (only data available on each date; compare with the XGBoost classifier, AUC 0.63); P3 as a strategy family (buy the highest-probability matches) through backtest -> paper -> ranking; P4 matched-outcome ranges to set stops and targets per trade; P5 Control Center view "what happened to stocks that looked like this" |
| S | **Multi-signal composite** (Stage S, owner 2026-09-27) | **S1-S3 built 2026-09-27** (`composite.py`, DeepSeek TASK-048 + fixes; daily [3j]; family `multi_signal`; 6.87M stock-days 2008-2026; newest weights: book-to-market 0.45, SUE 0.35, short volume 0.20, the rest 0 on trailing IC) — combine the weak signals we already have (value, profitability, FCF/price, momentum 9-1, earnings surprise, analog score, short volume) into one score per stock instead of picking single-signal strategies: S1 each signal as its same-day cross-sectional rank; S2 weights from each signal's recent out-of-sample information coefficient, residualised so signals that repeat each other do not double-count (Kakushadze & Yu 2016, 'How to Combine a Billion Alphas', arXiv 1603.05937); S3 the composite as a column and a strategy family through backtest (dead companies included) -> paper -> ranking. Kelly sizing noted for the options book only: stock slots are fixed $20 by the owner's rule. DeepSeek-suitable |
| Q | **Short-term trading** (Stage Q, owner 2026-09-27) | **Q1-Q3 built 2026-09-27** (Q3: `minute_bars.py`, DeepSeek TASK-051, daily [3d5]; free minute history is ~7 days deep, so the record accrues forward from 2026-09-17) — Q1 `factory_families_q.py`: 8 families, 36 strategies holding 1-5 sessions (one-day and weekly reversal, pullback in an uptrend, RSI / stochastic / Bollinger oversold, volume-shock reversal, one-day momentum as the control); a one-day hold is the overnight trade (buy at the open after the signal, sell at the next open); every one paper-tracked from day one, backtested by the pipeline, ranked like the rest. Q2 `intraday.py` SHADOW trade book + `intraday_set.py`: six same-day strategies on 20 liquid names (VWAP reversion / trend, opening breakout, 15-minute dip, last-half-hour momentum, first-hour fade), scanned every 5 min in market hours, flat by 15:50 ET, money per $20 trade in `intraday_trades` (`intraday.py --report`). Same-day trades stay SHADOW (B8) and are capped at 3 per 5 sessions by the pattern-day-trader rule if ever armed. Q3 next: intraday report in the EOD report and Control Center; a 1-minute history source to backtest intraday rules |
| R | **Options trading** (Stage R, owner 2026-09-27: big gains; $1,000 once a record is proven) | **R1-R7 all built; complete 2026-10-12.** R1 `options_data.py`: public end-of-day option chains and IV/HV history from DoltHub (~2,000 US stocks, 2020 on); since split into a network-only `fetch_chain` and a serial `store_chain`. R2 `options_lab.py`: one engine for backtest and paper on real prices (buy at ask, sell at bid, intrinsic at expiry); rule-to-signal table now module level for sweep reuse. R3 four strategies in the tournament: stock-signal call (the owner's idea), cheap-IV straddle (Goyal & Saretto 2009), rising-IV call (An, Ang, Bali & Cakici 2014), earnings straddle (Gao, Xing & Zhang 2018). R4 league/accounting/ranking hooks. R5 (09-27) bearish/expensive-option strategies. R6 (built) option momentum (Heston et al. 2023). **R7 (built 2026-10-12)** `options_live.py`: mirrors a proven option strategy's newest paper trade for real — whole contracts, one leg at a time, live ask, same review-then-place/fixed-ref_id idempotency as the stock LIVE path. Owner's rule enforced in slots.py/books.py: one real contract per trade, no shorts, no multi-leg real orders (multi-leg/short stays research-only regardless of arming). **Gated, not armed:** `allow_options: false`, no option level on the account yet (owner's step in the Robinhood app), and no strategy has the required ≥20 closed paper trades net positive (best today: 3) — so real orders cannot fire even if the config flag flips. Not wired into cron. A regression-test bug was found and fixed while verifying it (fake $122/contract ask exceeded the test's own $100 trade budget, so its "proven" scenario never actually fired) |
| T | **Diagnostic: why no durable edge?** (Stage T, owner 2026-09-27) | **first pass 2026-09-27** (`docs/STAGE_T_FINDINGS_2026-09-27.md`); **daily report built** (`funnel.py`, daily [9k]: funnels, bottlenecks, `strategy_failures` reasons, near misses; Control Center) — found 953 Lab validation survivors never paper-traded: all enrolled (`lab_survivors.py`, daily [9d3]) — `STAGE_T_DIAGNOSTIC_FUNNEL.md`. Measure where apparent performance disappears: a funnel from hypotheses -> backtest -> gross -> net -> realistic fills -> survivorship -> robustness -> OOS -> holdout -> paper -> forward -> live, with counts and return distributions per stage; distinct hypotheses vs raw variants (incl. what the 1.05M-trial search really tested); family coverage; the XGBoost case (AUC 0.63, not tradeable); survivorship drag; how close failures came to passing; small-positive candidates; failure reasons and a near-miss list; facts kept apart from inferences. Changes no gate, no live code, no search |
| U | **Unseen-window test** (owner 2026-09-27: "Do 1") | **built and run 2026-09-27** — `holdout.py` (daily [9f3]): every factory/knowledge strategy past validation, ONE look per version at 2023-01-01 -> today (the Lab's sealed period; no factory strategy had used it). 236 run: 196 net positive, **134 beat random entry at the same prices and holds** (2023-26 was a bull market, so net alone flatters). Best above random: earnings surprise +2.55%/trade, FCF/price +1.49%, debt reduction +1.21%, momentum 9-1 +0.96%, earnings yield +0.88% — the same families published evidence says survived publication. Gone: liquidity premium, January illiquid, MA cross, TS momentum. `ranking.use_holdout`: a loss there fails the gate (36 did) and the unseen result is the prior. **Bull-market checks** (owner: part of the testing group, never disqualifying) — `market_checks.py`, daily [9f4]: unseen vs random entry (134 PASS / 102 FAIL) and trades entered in the 2008, 2011, 2018 Q4, 2020 and 2022 falls vs random entry there; shown in the ranking row, the funnel and the Control Center, read by no gate |
| V | **Bear-market rule for the slots** (owner 2026-09-27: "1. Go") | **built 2026-09-27, SHADOW** — `regime_filter.py`: no new long entries while SPY is below its 200-day average (the predefined bear regime); consulted by `slot_trader.trade`; OFF / SHADOW / ON in `config.yaml regime_filter.mode`; every run logged to `regime_filter_log`. **Evidence (rule stated before running): not helpful** — 2006-2026, next-open entries held 20 sessions averaged +3.44% when entered below the 200-day average vs +0.80% above it (p05 -18.6% vs -17.4%); entries below the average did better in 15 of the 17 years with both regimes (not 2006, 2007). Survivors-only data flatters buying in falls, but the pattern holds in 2020, 2023 and 2025. Left in SHADOW; ON would have cut returns |
| W | **Five different bets** (owner 2026-09-27: "go 2") | **built 2026-09-27, ON** — `strategy_diversity.py` (daily [9f5], before the [9i] reassessment): the top 40 gate-passing candidates and every holder simulated on 2023 -> today, trades turned into weekly return series, every pair correlated (>= 26 shared weeks). `slots.plan` skips a candidate correlated above `slots.max_correlation` (0.7) with a held or chosen strategy, when filling AND when replacing; skips are listed in the plan. Unmeasured pairs (pair / value / crypto funds) fall back to the family cap. Addresses the ranking's lean to earnings surprise (up to 4 slots under the family cap) |
| X | **Sector / ETF rotation, weekly digest, bear-window correlation** (owner 2026-09-27) | **built 2026-09-27** — `rotation.py` (DeepSeek TASK-054; equity-curve bug fixed in review) + `rotation_funds.py`: 12 declared variants (sectors / asset classes x 3, 6, 12 months x top 1 / 3, with the move-to-SHY filter), all 12 positive in backtest, validation and their one unseen look; unseen 2023-26 CAGR +5.5..+23.7% vs SPY +22.2% (a bull window; the rule's case is falls: 2006-26 max drawdown 20-34% vs SPY ~55%). Paper funds rebalance monthly (`paper_trading._rotation_step`); slots trade the fund's top ETF (`slot_trader._rotation_signals`); one slot per rotation universe (`slots.family_caps`). `digest.py` (DeepSeek TASK-055): Sunday 10 AM Pacific Telegram digest (cron). `strategy_diversity` also correlates trades entered in the five bear windows; the slot plan reads the stricter figure |
| Y | **Per-day comparison** (owner 2026-09-27: "Ok go") | **built 2026-09-27** — `hold_period.py` + `ranking.normalize_hold_days` (20): every per-trade score is scaled to 20 sessions of holding, so month-long ETF / crypto trades no longer outrank week-long stock trades on the unit alone. Hold sources, best first: own paper trades (30+), a measured simulation (factory backtest, unseen window, diversity run, rotation backtest, crypto_backtests), the rule's maximum hold, a 60-day default; holds under 5 sessions scale as 5 (a 2-day hold on ~10 trades had multiplied noise x10). Top of the ranking after: fundamental momentum +2.2%/20d, asset-class rotation +1.9%, earnings surprise +1.6-1.75%, FCF +1.5% |
| Z | **Dress rehearsal of the daily run** (owner 2026-09-28: "Go for dress rehearsal") | **done 2026-09-28** — every new stage run once, timed and memory-capped; all succeed after fixes it found: market_checks row factory (crash), survivorship OOM at 6 GB and 950 search strategies needlessly backtested, the shared panel at its 6 GB cap in the unseen test (panels now keep/attach only the columns read). First full pass: paper step 11 min / 4.7 GB, survivorship ~10 min / 5.7 GB, unseen 7 min, bull-market checks 10 min / 5.4 GB, correlations 12 min / 5.6 GB; expected daily end ~09:00 UTC. Monday's plan: slots 1-3 released (Rising 200, losing with dead companies) -> fundamental price momentum, earnings surprise, ETF rotation. **Blocked externally:** DeepSeek balance exhausted after 1,572 title translations |
| AA | **Kalman-filter ETF pairs** (owner 2026-09-28, Chan 2013 Example 3.3) | **built 2026-09-29, FAILS** — `kalman_pair.py` (DeepSeek TASK-057 + review: warm-up history for the after-publication window, config key, hold in sessions, test fixture, exact spread checks). Six pairs declared first; modes spread (research: account cannot short) and long_leg. Net per trade, next-open fills, 5 bp/leg, ~2-session holds: EWA/EWC spread -0.08% (2006-12) / -0.15% (2013-26); EWA/EWC long-only +0.20% / +0.03%; GLD/GDX long-only +0.42% / -0.59% (28 trades); others ~0. The book's 26%/yr assumes signal-day close fills, no costs. Not paper-tracked (no pair-spread paper step) |
| AB | **Addendum F — Independent Profitability Audit** (Stage AB; independent reviewer via the owner, 2026-10-13, responding to the 2026-10-12 dossier) | **DELIVERED 2026-10-13** — report `docs/AUDIT_F_FINAL_REPORT.md`: no strategy survives as an established edge. An audit directive, not a build directive: independently reproduce the 7 forward-positive families from raw trade records (return denominators, clustered / block-bootstrap uncertainty, effective n for `lab_search`, multiple-testing, the late-September enrollment of ~1,000 Lab survivors), then find where candidates are lost (funnel + root-cause), audit the ranking formula, split research ranking from live-capital eligibility (shadow mode only), re-test survivorship and execution assumptions, and a small baseline-vs-similarity experiment. Hard constraints: no live-execution change, options / crypto / evolutionary search stay off, no capital-limit change, nothing live without owner approval. **Owner ruling 2026-10-13:** the "1%" target is NOT pinned to a denominator — report per-trade, per-deployed-dollar, portfolio, and monthly/annualized side by side. **Overlap flagged:** its Phase E3 ("Historical Experience Learning Engine") largely repeats Stage P (`analog.py`, AUC 0.523 vs XGBoost 0.626) — read that result first. `ADDENDUM_F_PROFITABILITY_AUDIT.md`. **Ideas review 2026-10-13** (16 outside posts / papers, `docs/IDEAS_LOG.md`): most declined; adopted additions and 8 verified leads are appended to the addendum with phase and priority — leads: corporate actions booked as phantom losses (CTVA), duplicate trades across funds, funnel means that a plain recompute does not reproduce, no deflation outside the Lab ladder, noise-only t thresholds (3.25-5.32 depending on N), no LEAP-length option data. **Phase A1-A3 first pass run 2026-10-13** (`audit_forward.py`, `reports/audit_forward_2026-10-13.md`): paper engine fills at the signal-day close, `pnl_pct` is gross, 5-19 independent entry dates per family, all eight families provisionally Unresolved; earlier lead L3 (funnel mismatch) retracted. **G1-G3 done 2026-10-13** (`restate_paper.py`, `forward_stats.py`, `funnel.py`; 0 of 43 families pass the corrected test). **Drawdown tiers (10% notice, 20% entries paused, 35% stop unchanged) MERGED and live 2026-10-13.** **A4-A6 done 2026-10-13** (`audit_selection.py`, `prospective_eval.py`, `docs/AUDIT_A6_FAMILY_VERDICTS.md`): no family survives multiple-testing adjustment; the 09-24 Lab replay inflated `lab_search` (+1.63 % vs +0.48 % prospective); pre-registered prospective test `forward_families_prospective` v1 running, evaluation ~December. **B and C done 2026-10-13** (read-only / shadow: `audit_pipeline.py`, `audit_ranking.py`, `capital_gate.py` with daily stage [9k1], `audit_portfolio.py`; `docs/AUDIT_BC_FINDINGS.md`): 0 strategies with 20 own independent dates; ranking `n` counts open positions; one shared +164 % trade sits in three slots' paper funds; live equal-weight beta 2.27; shadow gate 0 of 384 eligible; five owner decisions pending. **D done 2026-10-13** (`audit_survivorship.py`, `audit_execution.py`, `docs/AUDIT_D_FINDINGS.md`): 33 % of verdicts flip on the unidentifiable dead-company assumption; paid delisted data not yet; live timing matches the restated next-open basis; no new defect. **E, F, G, H done 2026-10-13** (`hypothesis_scorecard.py`, `experience_experiment.py` (pre-registered, does not meet its bar), `profit_report.py`, `docs/AUDIT_F_FINAL_REPORT.md`): all acceptance criteria met; no strategy survives as an established edge. Remaining: the prospective test (~December), five owner decisions, and the owner-gated flips |
| AC | **Addendum G — Intraday Momentum Runner** (owner + independent reviewer, 2026-10-14) | **BUILT and LIVE (owner waived the plan's shadow/holdout/paper gates 2026-10-15):** stock Runner in slot 3 from 10-15 (first session: every entry crashed on a row-factory bug, fixed 10-16; first live trade NVDA −$0.09); twin-ETF Runner (`intraday_twin.py`, index-direction rule: up buys the bull ETF, down buys the inverse ETF long) in slot 5 from 10-19. Day-trade guard off by owner. No demonstrated edge; Stage AD recommends SHADOW (decision H1). *Original entry:* entered 2026-10-14, plan only. A dedicated long-only intraday strategy (scanner, explicit entry model, trailing/initial stops, intraday exits, minute-bar simulator, SHADOW then paper then owner-approved LIVE-micro) to run in TWO of the five live slots. Prompt entered verbatim in `docs/ADDENDUM_G_INTRADAY_MOMENTUM_RUNNER.md`; plan for the reviewer in `docs/INTRADAY_RUNNER_PLAN.md` (page https://claude.ai/artifact/TnFveziKrGRs5gGGjkKiwx). Honest prior low: the existing same-day shadow set nets -0.05 %/trade; free 1-minute history is 18 sessions for 20 names, so the first honest verdict is ~60 sessions after the widened collector starts (mid-Dec 2026 to Jan 2027). Blockers: broker day-trade rule to verify (owner says PDT ended 2026-06-04; `account_rules.py` still enforces it), reviewer sign-off, owner approvals (collector job, resident service, live-path branch merge, slots, arming). |
| AD | **Addendum H — Alpha Research and Validation Engine** (independent reviewer, 2026-10-19) **+ Claude's whole-system review and profitability plan** | **BUILT 2026-10-19/20** (owner "go ahead and build", "go"): build log and open items in §11 of the plan. *Entered 2026-10-19 as a plan.* Reviewer's text verbatim: `docs/ADDENDUM_H_ALPHA_RESEARCH_ENGINE.md`; review and staged plan: `docs/STAGE_AD_PROFITABILITY_PLAN.md`. **Review finding:** the live loss (−6.9% while SPY rose ~1%) is mostly implementation, not a verdict on strategies: 17 of 23 live exits were forced by slot reassignment (mean −3.30%; median hold 3 days against designed holds of 21–252 sessions); the ranking has no risk term and selects volatile names (9 of 14 held in the top volatility quartile, book beta 2.27, 3-ATR stops 16–33% wide); a slot holds one name while its paper fund holds up to 20. **Stages:** AD0 stop the churn (no daily replacement, grandfather holders, Runners to SHADOW, 20-session rule freeze); AD1 integrity (paper next-open fills, corporate actions, ledger to the cent, Runner backups, cohort evaluation on marked equity, sign-in watchdog, real-schema tests); AD2 live = tested (basket slots, designed holds, replacement rule, fill parity, entry-timing experiment, default index sleeve); AD3 risk (risk-budget sizing, per-trade dispersion stored, risk-adjusted ranking, beta cap, earnings rule tested, stops from MAE/MFE); AD4 signal registry and incremental-alpha bench (≤ 12 signals, 6 families; low-vol and classifier-as-timing tests first); AD5 per-horizon prediction service with abstention; AD6 evidence-gated allocation (skeptical prior, monthly review, shadow first); AD7 intraday replays on free 5-minute/hourly history then pre-registered SHADOW decision; AD8 JKP comparison before any LEAN work; AD9 reporting (SPY counterfactual per trade, two ledgers, evidence meter, review trigger). **Owner decisions H1–H10 answered 2026-10-19** (§8 of the plan): Runners LIVE at $5; monthly review; idle cash stays cash; 20-session freeze; keep backtest_first; baskets 4 x ~$5, inverse-volatility; risk-adjusted rank + beta cap 1.3; published data before LEAN; no data purchases; review at 15% below peak. **Built after the plan (10-20 to 10-22):** next-open fills in the paper engine (and the hidden sub-$5 losses it exposed), accounting v2/v3, the LIVE split handler and quote-freshness fix, 17 research-only 6x-stop paper funds, the image report on Telegram; registered results: earnings skip FAIL, wider stops win (paper only), crypto swing FAIL, options without the cap FAIL, earnings-beat ITM calls FAIL. **2026-11-01:** account $83.24 (−5.1% since launch, +1.9% since 10-19 vs SPY +0.8%); first monthly review 11-02; prospective tests report from December. |
| AE | **Code base review** (owner 2026-12-10: review all the code as a software engineer — efficiency, security, readability — improve it and reduce the number of files) | **AE1 done 2026-12-10:** 27 unreached modules and 8 of their tests retired (258 -> 231 top-level modules, 807 -> 712 tracked files, -6,000 lines), 48 unused imports removed (`slot_trader` loads in 0.28 s instead of 0.76 s), nightly log rotation, generated outputs untracked. Findings and the wave plan in `docs/CODE_REVIEW.md`: options paper accounting impossible (AE1-fix); features rebuilt in full every day (AE2, incremental); slow daily stages (AE3, done 2026-12-25: the daily run takes 44 minutes, not 73); merge module clusters and shared helpers (AE4, done 2026-12-25: 240 -> 219 modules); CLAUDE.md history split (AE5, done 2026-12-24); linter + SQL-parameter test (AE6). Security baseline good; owner deletes a stale Robinhood token copy. **2026-12-12:** AE1-fix done (options books cash-checked, splits priced, replayed as PAPER_V2), AE2 done (incremental features), stock Runner retired on its pre-registered test (twin keeps its SHADOW test). |
| AF | **Market Regime Engine** (owner 2026-12-23: a market-wide view of bull / bear that tells the trader which strategies suit the regime and how much to buy, alongside the stock-level signals) | **AF1-AF4 BUILT 2026-12-23** (`market_regime.py`, `regime_map.py`; `regime_map_v1` COMPLETE: five fundamental styles consistently better on Bear / risk-off entries, none worse; shadow sizes logged daily in `regime_shadow`; AF5 owner decision after 60 sessions, ~2027-03-23). *Plan:* — `docs/MARKET_REGIME_PLAN.md`. Research: direction forecasts are weak out of sample (Goyal-Welch 2008/2024), a combination of trend, volatility, credit, yield-curve, breadth and macro readings helps modestly (Rapach-Strauss-Zhou 2010, Neely et al. 2014); the payoff is mainly smaller losses; strategies depend on the regime (momentum after UP markets, crashes in Rebounds). Our data: stock entries below SPY's 200-day average did better (+3.4% vs +0.8%), so the regime should route and size, not switch off. Stages: AF1 FRED data (VIX, HY spread, 10y-3m, claims, NFCI) + breadth; AF2 `market_regime.py` daily reading (GHM state, risk score, recession probability); AF3 registered `regime_map_v1` (family returns by regime, 2006-2016 vs 2017-2026); AF4 shadow exposure/routing decisions for 60 sessions; AF5 owner decision. Builds on: the GHM slot rule, the market-timing dial (shadow, decides ~April 2027), regimes.py labels, market_checks bear windows. |
| AG | **Stress battery for the real-money sleeves** (owner 2026-12-24: "add this to the project plan" — six tests that kill fake strategies: permutation, 2x costs, signal delay, parameter plateau, multi-regime walk-forward, live fill-vs-sim) | **AG1 and AG2 DONE 2026-12-24** (`stress_battery.py`, table `stress_battery`; registered `stress_battery_v1`): 1 of 4 sleeves passes (slot 3, the factor basket); slots 1, 2 and 5 fail the permutation test, slot 2 also has a cliff. AG3 (shadow gate, `stress_gate.py`, daily [9k9]) built the same day, night 1 of 20 recorded; **AG4 for newcomers ON 2026-12-24** (owner: "Yes for new comers"): the rotation fills a slot only with a battery PASS (`stress_gate.block_newcomers`); what a failing holder does stays the owner's, after the 20 nights — `docs/STRESS_BATTERY_PLAN.md`. Most tests already exist in `robustness.py` (cost x2/slippage x3, entry/exit +1 session, +/-10% constants, regimes), but only the factory pipeline calls it: none of the real-money sleeves (slot 1 GHM, slot 3 factor basket, the Lab holders) went through it. Gaps: a per-strategy permutation p-value, costs at the measured live fill gap, a +/-20% plateau with a cliff check, one per-sleeve regime/yearly verdict, live-vs-paper per trade. Stages: AG1 `stress_battery.py` (six tests, adapters for genome / pair rule / conviction basket); AG2 registered `stress_battery_v1` on every sleeve + the rotation's qualifiers; AG3 shadow gate in the rotation for 20 nights; AG4 owner decision (enforce for newcomers; what a failing holder does). |
| AH | **Notifications rebuild** (owner 2026-12-24: remove every current notification; a daily and a weekly P&L report instead) — BUILT 2026-12-24, `docs/NOTIFICATIONS_PLAN.md`: `pnl_report.py` sends the daily at 6 AM Pacific after each session and the weekly on Saturday; `notify.problem` sends one line, once a day per problem; everything else goes to `logs/events.log`. | |
| AI | **101 Formulaic Alphas** (owner 2026-12-24: "Add this guy hub to our project plan" — `yli188/WorldQuant_alpha101_code`, after Kakushadze 2016) | **AI1, AI1b, AI2 DONE 2026-12-25: 0 of 50 pass** (`alpha101_run.py`, `reports/alpha101_2026-12-25.md`); none makes money after costs. Half of the extreme picks were synthetic companies, so it was repeated on real companies only: again 0 of 50, none makes money. **Closed:** AI3 and AI4 were only for passers. *Earlier:* AI1 built (`alpha101.py`) — `docs/ALPHA101_PLAN.md`. All 50 formulas run and none sees a later day, but 35 of them rank prices in dollars, and our adjusted prices already contain later splits: only 15 can be tested as things are. AI1b (next): prices as traded. The repo's code sees future days, so the formulas are read from the paper: AI1 the 50 our data can compute, AI2 one registered test (2016-2019 and 2020-2022, both after publication; random picks on the same dates; corrected for 50 tries), AI3 the sealed 2023+ look, the stress battery and paper for any passer, AI4 the VWAP group only if AI2 finds one. The formulas stay out of git (WorldQuant's rights, public repo). |
| AJ | **Correct the rotation's t for overlapping trades** (owner 2026-12-25: "Add this to the project list", ideas log #26) | **AJ1 DONE 2026-12-25** (`overlap_t_v1`, `docs/OVERLAP_T_PLAN.md`): at a bar meant to let 0.5% of skill-less funds through, the live count (every entry date separate) lets up to 32% through; counting by day keeps its promise in every case and is chosen. **AJ2 DONE 2026-12-25:** both are stored and printed every night (shadow). First reading: slot 2 falls from t 4.51 to 1.22, slot 5 from 4.25 to 1.50, and no fund clears the bar. AJ3: the **owner decides** whether it replaces the live rule. |
| AK | **Polymarket 5-minute Bitcoin market making** (owner 2026-12-25, ideas log #27) | **DONE 2026-12-25: FAIL, closed.** All eight versions lose in both months (best -3.06 cents a share and round, t -8.2; the post's own rule -8.77), and on BTC 15m and ETH 5m — `docs/PM_MAKER_PLAN.md`. The post's venue is closed to US residents; Polymarket US has the same rounds and shows the result, highest and lowest trade of every finished one without an account, so two months were read (AK2, 38,976 rounds) and tested once (AK3, `pm_maker.py`, `pm_maker_v1`). No account, no money, no wallet copying. |
| AL | **Second-market check in the stress battery** (owner 2026-12-25, ideas log #28) | **DONE 2026-12-25: 12 of 18 hold, 6 fail (slots 1, 2 and 5, and 2 of the 10 on the shortlist); slot 3 holds** — `second_market.py` (`second_market_v1`, rules in `docs/SECOND_MARKET_PLAN.md`): random halves of the company list, large and small companies, foreign companies, stock ETFs, and six other indexes for the timing rule. Nightly on what is new (daily [9k11], shadow; no slot changes). |
| AM | **Published shortlist** (owner 2026-12-24: "recommend building a shortlist next, so slots 4 and 6 have something to fill") | **BUILT, run 2026-12-25** — `shortlist.py` (`published_shortlist_v1`): 67 candidates written from papers, 19 picked, 13 pass the stress battery, 10 frozen. Judged on paper trades entered after the freeze (daily [9k10], shadow; no slot changes). By the honest daily t a proof takes about 1.7 years at a Sharpe of 2, so how one gets into a slot is the **owner's decision** (`docs/HISTORY.md` 2026-12-25). |
| AN | **ACTION ITEM (owner, for later): make the GitHub repository private** (owner 2026-12-25: "Add the private GitHub as an action item in the project plan for later") | **TO DO, owner's step.** `GIT_WORKFLOW.md` says it should be private; it is public. GitHub -> the repository -> Settings -> General -> Danger Zone -> Change visibility. Afterwards Claude checks that `git push` and the nightly backup still work. |
| AO | **"151 Trading Strategies"** (owner 2026-12-25: "Add this to the project plan" — `ThewindMom/151-trading-strategies`, after Kakushadze & Serur 2018, ideas log #29) | **DONE 2026-12-25: 0 of 8 pass** — `docs/BOOK151_PLAN.md`, `reports/book151_2026-12-25.md`. One lead: funds that closed near the day's low beat random dates in both windows (t 3.3, 2.8) but lose money after costs; followed on paper, unchanged, from 12-28 (AO4, `book151.py --follow`). The book gives no results of its own. Of the 68 coded strategies 16 are already tested or answered here, 35 cannot be done in this account, 8 need data we lack; 9 are new and make eight tests on index and sector ETFs. AO1 the eight rules, written from the book; AO2 one registered test against random dates, corrected for eight tries; AO3 the sealed look, battery and paper for passers. Research only. |
| AP | **Precious metals slot** (owner 2026-12-25: "Let's make a slot for precious metals") | **DONE 2026-12-25: slot built and empty, 0 of 7 rules pass** — `docs/METALS_PLAN.md`: how metals trade, seven trend rules on gold, silver and platinum funds, one registered test (`metals_rules_v1`) and the stress battery. Slot 6 ($12.50, from the rotation) takes only a metals rule. All seven run on paper. Owner 2026-12-26: the slot stays empty and the testing goes on. |
| AQ | **The owner's directive of 2026-12-26** (`docs/ADDENDUM_I_OWNER_DIRECTIVE.md`: "I do not want sitting in cash", "never stop, always test and find new ones", "anything above 0% is a good number") | **IN PROGRESS.** AQ1 `contenders.py`, the list of possible real-money strategies — DONE. AQ2 the nightly rotation fills its slots from that list — DONE. AQ3 slots sized as shares of the account, idle money goes to the next best contender — DONE. AQ4 switched on 12-26: ten slots, first buys Monday 12-28 — DONE. AQ5 the pipeline tests in batches and keeps a FRAGILE strategy that made money — DONE. AQ6 `combine.py`, new strategies from old parts and random ideas — DONE. AQ7 `research_loop.py`, research day and night, with DeepSeek reading new papers for up to $0.25 a day — BUILT, in cron since 12-26, starts when the weekend run ends. AQ8 the 15 newly translated rules, one registered test, `jkp_rules.py` (owner: "yes do this") — DONE 12-26: 8 of 15 made money on every period and are contenders, 6 lost money on a period, 1 was not tested because the history panel had no column of shares traded (`reports/jkp_rules_2026-12-26.md`). AQ9d that column, `volume_cols.py`: shares as traded and turnover against shares outstanding, and six families that read it — DONE 12-26: 32 of 44 variants made money on every period, 24 of them also with dead companies taken to zero. AQ9 every known strategy: 77 published rules on exchange-traded funds (`etf_rules.py`: trend, rotation, weakness, calendar, macro) — BUILT, runs after AQ8; 148 patterns on stocks (`patterns.py`: 36 candlesticks, 32 chart patterns, 32 trader setups, 48 indicators; 296 strategies the pipeline tests like any other) — BUILT; 20 families on year-over-year growth, trailing-year profit, yields and volatility (`filing_ratios.py`: Magic Formula, net-net, CANSLIM, dividend growth, shareholder yield, low volatility; 158 strategies) — BUILT; `catalogue.py`, every known kind of strategy and what covers it — BUILT; `how_it_earns.py`, how each winner makes its money, measured from its own trades — BUILT. AQ9e past market values were wrong (they knew about later splits, FINDINGS 12-26): corrected in `value_metrics.py`, and `remeasure.py` measures the 295 strategies that rest on them again and brings back 122 rejected ones — DONE 12-26: 198 of 296 still made money from 2023 on (255 before), mean per trade +0.09% (+1.09% before). AQ11 the kinds of strategy the catalogue still listed as not built (31 on 12-26) — IN PROGRESS: 14 fund rules (market breadth from our own stocks, `market_breadth.py`; the Federal Reserve's balance sheet; commodity seasons; dollar, oil and copper; buying a crash), 3 stock patterns and 3 ranking families; 10 more fund rules, 3 pair rules and 2 new-listing rules, all tested; six dividend families (`dividend_cols.py`, 19 of 42 variants made money on every period, dead companies not covered). 13F holdings of 37 famous investors (`guru_cols.py`, 28 of 32 variants made money on every period; the managers were picked knowing they did well). The same for every large investor, the 50 with the best record so far picked anew each quarter (`inst_cols.py`): 26 of 32 variants made money on every period. Neural networks on past returns (`deep_model.py`): 12 of 27 variants made money on every period, all four of `deep_and_trees` also with dead companies taken to zero. Built, data still loading: annual report wording (`wording_cols.py`). AQ14 closed-end fund discounts (`fund_navs.py`, three rules in `etf_rules.py`) — DONE 12-26: all three made money on every period (HISTORY). AQ15 company events (`filing_events.py`: 4.7 million 8-K items, late notices, share sales, tender offers, takeover filings and proxy contests of 38,605 companies since 1993; 11 families in `factory_families.py`) — DONE 12-26: 52 of 88 variants made money on both test periods, best the strong reaction to results held 60 sessions; trend clarity 24 of 24 on every period (HISTORY). AQ16 index changes and the Dow (`index_members.py`, ten rules in `etf_rules.py`) — DONE 12-26: seven of ten made money on every period; buying what is about to join an index lost. AQ10 a scheduled Claude job that finds new papers and books with the owner's unused tokens — BUILT 12-26: `claude_research.py` (brief, checked intake, log of topics), app task `daily-strategy-research`, every day 11:00 UTC (3 AM Pacific, after the nightly run), only while the Claude app is open; on weekdays it also answers AR2's calls. It changes no code and no order. AQ12 big runs (owner 12-26: "why can't our system find the big runs?", ideas log #31): `run_model.py` scores each stock on its chance of +20% in 20 sessions less its chance of -20%, trained each year on earlier years only; the highest scores are bought with a wide stop and no profit target — DONE 12-26: 17 of 24 variants made money on every period, all 17 also with dead companies taken to zero (HISTORY). |
| AR | **Five-part score, and Claude's one-word call** (owner 2026-12-26: "Add this to the project plan" — X post by @LintonWorm, ideas log #30) | **IN PROGRESS** — `docs/AI_CALL_PLAN.md`, rules fixed before any run. AR1 the score (trend, momentum, strength, volume, short-term position) written by us on daily bars, long only: all five agree, and four of five; into the strategy factory (`five_part_score`, four versions), so it takes the same tests as the rest — BUILT, tested once the research loop is on. AR2 Claude answers BUY or WAIT on each day's proposed buys from the last 30 daily bars; kept in a table and scored after the trade ends, on paper only, no slot changes — BUILT 12-26 (`ai_calls.py`), answered each weekday by the AQ10 Claude job before the open, first look at 100 closed trades. The post gives no code and no results; its webhook into this machine is declined. |

---

## 2. Dependencies between Phase 6 and Phases 7–11

**Phase 6 is not optional groundwork. It is load-bearing for everything after
it**, because Phases 7–11 all multiply the number of results the system
produces, and the project's own record is that its results have mostly been
artifacts. Building a league on an uncontrolled research process would
industrialise the error rather than the discovery.

| Phase 6 item | Blocks | Why |
|---|---|---|
| §2 strategy ancestry, `seed_mode` | **7, 8, 11** | A league ranks strategies. Without ancestry, a seeded rule and its 400 descendants occupy the leaderboard as if they were 401 independent findings. This has already happened once. |
| §4 truth set, §5 point-in-time universe | **7, 8, 9, 10** | Every backtest, paper fund and valuation in the later phases reads market data. If the dataset is mutable or has look-ahead, every downstream number inherits it. |
| §7 fundamental availability dates | **9** | The Fundamental Value Engine is *entirely* a point-in-time problem. Phase 9 cannot start before this. |
| §9 validation firewall, §10 sealed holdout | **7, 10** | Promotion decisions are selection. Selection that can see holdout or forward results is the leakage the firewall exists to stop. |
| §11–12 experiment registry, pre-registration | **8** | The strategy library is a large set of published hypotheses. Testing hundreds without pre-registration is researcher degrees of freedom at scale. |
| §17 random control, §16 matched-universe null | **7** | A leaderboard is meaningless without knowing how high random strategies climb in the same pipeline. |
| §18 multiple-testing accounting | **7, 8, 11** | The plan states a leaderboard must never be read independently of the number of strategies tested. That counter has to exist first. |
| §25 regression suite | **all** | Each later phase adds surface area. Without the bug suite, a fixed defect can silently return in new code. |
| §1 `SEARCH_MODE=FROZEN` | **8** | Phase 8 *restarts* generation deliberately, through a governed pipeline. Freezing first is what makes the restart a controlled experiment rather than a continuation. |

**Ordering consequence:** Phase 7 cannot begin until Phase 6 §2, §4, §5, §9,
§10, §17, §18 and §25 exist. See item 9.

---

## 3. Existing modules that will be reused

Most of the machinery exists. The gap is the layer connecting it.

### Reused largely as-is
| Module | Role in the new phases |
|---|---|
| `simulator.py` | The backtest engine for every strategy in the league. Already has next-open fills and unfiltered exit pricing. |
| `benchmark.py` | **Is** the matched-universe null Phase 7 §16 requires — a surface over entry price × holding period. The hard part is built. |
| `costs.py` | Keeps transaction costs *inside* the competition, which Phase 11 explicitly requires. |
| `control.py` | The random control Phase 6 §17 expands. |
| `storage.py` | Owns the database; all new tables go through it. |
| `killswitch.py`, `risk_engine.py` | Phase 10's risk layer already exists and is tested. |
| `signals.py`, `execution.py`, `broker.py` | Phase 10's "strategy layer never places arbitrary orders" is already the architecture. |
| `backup.py` | Forward records are the league's permanent memory; they are already backed up and restore-verified. |

### Reused as a foundation, needing extension
| Module | Extension needed |
|---|---|
| `paper_trading.py` | Phase 7's arena. Currently 16 funds; must scale to hundreds or thousands without mixing results. |
| `pair_funds.py` | Its **replay-from-inception** design is the right pattern for the arena — idempotent, self-healing on a missed day. Generalise it. |
| `ledger.py`, `promote.py` | Strategy identity, the six-stage ladder and deflated Sharpe exist. Needs lifecycle states, versioning and demotion. |
| `genome.py`, `evolve.py` | The machine-idea source in Phase 8's factory. |
| `conviction.py`, `buffett.py`, `pead.py` | Already implement value, quality, Buffett/QMJ and earnings drift — the first entries in Phase 8's library, and already size-bucketed. |
| `sec_fundamentals.py`, `value_metrics.py`, `fundamental_features.py` | Phase 9's foundation. ~40 metrics per filing and a point-in-time lag already exist. |
| `edgar_registry.py`, `edgar_events.py` | EDGAR ingestion and 8-K taxonomy for Phase 9. |
| `fund_report.py` | The embryo of the Phase 7 scoreboard; currently a text report, not a persistent ranked history. |
| `daily.sh` | Phase 11's loop. Already 8 stages on cron. |

---

## 4. Architectural gaps

Ordered by how much later work they block.

1. **No strategy identity or versioning.** `strategies` stores genomes but has no
   version, family, hypothesis, source, ancestry or lifecycle state. Phase 7's
   "never overwrite a version" rule has nothing to attach to. **Largest gap.**
2. **No correlation measurement between strategies.** The "top 5 after risk and
   correlation constraints" rule — the central architectural change in this plan
   — cannot be implemented at all today.
3. **No degradation tracking.** Backtest, validation, paper and live results are
   never compared for the same strategy, so the system cannot learn how
   predictive its own backtests are.
4. **Paper arena does not scale.** `paper_trading.py --step` already takes
   minutes for 16 funds. Hundreds or thousands needs a different execution model.
5. **No capital allocation engine.** Nothing sizes across strategies.
6. **No persistent leaderboard with history.** Rankings are recomputed and
   discarded; Phase 7 requires current *and* complete historical ranking.
7. **No industry classification.** Phase 9's industry-aware valuation requires
   SIC/GICS mapping that does not exist.
8. **Fundamental facts lack full provenance.** `fundamentals` has `filed` but not
   accession number, acceptance datetime, amendment status or source-filing
   reference. Phase 9 §"critical point-in-time requirement" needs all of them.
9. **No intrinsic-value models.** DCF, earnings, FCF, relative and asset-based
   valuation are all absent.
10. **No strategy library schema.** Nothing records a published strategy's
    origin, author, original universe, known limitations or Stockbot
    interpretation.

---

## 5. Database and schema changes required

New tables, grouped by phase. All in `market_data.db` via `storage.py`.

### Phase 7 — the league
```text
strategy_versions     immutable; strategy_id, version, hypothesis, family,
                      source, entry/exit/sizing rules, params, code_version,
                      data_version, created_at, parent_version
strategy_lifecycle    state transitions with timestamp and reason
                      (DISCOVERED … RETIRED)
strategy_scores       time series: strategy_id, version, as_of, every metric,
                      rank — never overwritten
strategy_correlations pairwise return correlation, as_of
strategy_degradation  backtest / validation / paper / live returns and the
                      three degradation ratios
arena_portfolios      per-strategy virtual portfolio (extends paper_runs)
arena_equity          daily equity curve per strategy
arena_trades          per-strategy fills, costs, slippage, turnover
```

### Phase 8 — the library
```text
strategy_library      name, author, source, publication, original hypothesis,
                      original universe, original period, original metrics,
                      required data, interpretation, known biases, limitations,
                      validation status
library_implementations  library_id → strategy_version_id
```

### Phase 9 — fundamentals
```text
sec_facts_pit         company, CIK, ticker, metric, value, fiscal period,
                      filing date, accepted datetime, accession, amendment
                      status, source filing, provenance
industry_map          ticker → SIC/GICS, effective dates
intrinsic_values      method (DCF | earnings | FCF | relative | asset),
                      inputs, assumptions, output, as_of
value_scores          per-component scores + margin of safety + explanation
value_watchlist       ranked long-term candidates
```

### Phase 10 — capital
```text
capital_allocations   strategy_version_id, weight, capital, effective_from
promotion_decisions   decision, reasons, metrics at decision time, actor
live_strategy_roster  current roster with entry/exit timestamps
```

### Phase 6 prerequisites (already specified there)
```text
truth_set + manifest + hash, experiments registry, ancestry columns on
strategies, freshness_log
```

**Migration note:** existing `paper_runs` / `paper_equity` hold 14 days of
irreplaceable forward record. They must be migrated into the arena tables, not
replaced. `paper_runs` stores each genome inline as JSON — that denormalisation
already survived one database corruption and should be preserved in the new
schema.

---

## 6. Components that must remain independent

1. **Research Factory / Strategy League / Capital Deployment.** The plan says do
   not collapse these; the practical rule is that the league must not be able to
   call the broker, and the factory must not be able to write scores.
2. **Tactical Fund vs Value Fund.** Different philosophies, different horizons,
   independently measurable. Sharing infrastructure is fine; sharing a P&L line
   is not.
3. **Truth set from the backtest engine.** Phase 6 §4 is explicit: the backtest
   engine does not build the truth set. Enforce by permissions, not discipline.
4. **Sealed holdout from everything except `evaluate_holdout.py`.**
5. **`config/risk.yaml` from strategy configuration.** Already separate; a
   strategy edit must never widen a risk limit.
6. **Scoring formula from the scoreboard.** Phase 7 says do not fix the weights
   yet — so the formula must be pluggable and versioned, and scores must record
   which formula produced them.
7. **The random control from the strategies it calibrates.** It must run the
   same pipeline without entering the league.

---

## 7. Risks of continuously promoting strategies

1. **Continuous selection is continuous multiple testing.** Picking the top 5
   from a growing pool, repeatedly, is a search — and its false-discovery rate
   compounds with every re-ranking. The multiple-testing counter must include
   promotion decisions, not just backtests.
2. **Regime chasing.** Ranking on trailing performance systematically promotes
   whatever suited the last regime, at the moment it is most likely to mean-
   revert. Phase 6 §21 regime analysis is the mitigation.
3. **Churn costs are real and asymmetric.** Demoting and promoting means
   liquidating and rebuilding positions. On a $100 account, a full roster change
   could cost more in spread than the ranking difference that triggered it.
4. **Correlation clustering.** The central risk the plan already identifies; it
   needs a measured correlation matrix, not an assumption.
5. **Survivorship inside the league.** If retired strategies are excluded from
   aggregate statistics, the league's own track record becomes biased — the same
   error the project spent weeks removing from its market data.
6. **Short-sample whiplash.** With 14-day forward records, ranking is mostly
   noise. The minimum-forward-duration gate is what stops the roster oscillating.
7. **Feedback contamination.** Live results feeding the scoreboard which feeds
   promotion means the system trains on its own output. That loop needs an
   explicit firewall or it is a slow path back to overfitting.

---

## 8. Risks of raw profitability as the only ranking metric

1. **Five copies of one trade** — the plan's own reason for the change.
2. **It rewards volatility and leverage**, which raise expected return without
   raising skill.
3. **It rewards luck at short horizons.** Over 14 days, the highest return in a
   pool of 100 strategies is a near-certain artifact of variance.
4. **It ignores the path.** A strategy that made 10% via a 40% drawdown is not
   equivalent to one that made 8% smoothly, and only the second is survivable.
5. **It ignores turnover and costs** — and this project has already measured
   costs taking 87% of gross profit.
6. **It ignores capacity and liquidity.** The highest-returning strategy is
   often the one trading names that cannot absorb capital. **TNON is the
   worked example.**
7. **It ignores degradation.** A strategy whose paper return is far below its
   backtest is showing the signature of overfitting, and raw profit cannot see
   it.
8. **It has no null.** Profit without a matched benchmark says only that the
   market rose — the error that produced this project's first 66 false
   survivors.

---

## 9. Minimum infrastructure before Phase 7 can begin

**From Phase 6 — all mandatory:**

- §2 strategy ancestry and `seed_mode`, with seed descendants distinguishable
- §4 truth set: immutable, versioned, hashed
- §5 point-in-time universe (`get_available_securities(date)`)
- §9 validation firewall, documented
- §10 sealed holdout, enforced by permissions
- §17 expanded random control — the calibration a leaderboard is read against
- §18 multiple-testing accounting
- §25 regression suite for all eleven historical bug classes

**New, specific to Phase 7:**

- Strategy identity and immutable versioning schema
- Lifecycle state machine with recorded transitions
- Arena that scales to hundreds of strategies
- Degradation tracking across backtest → validation → paper → live
- Pairwise correlation measurement
- Persistent scoreboard with historical ranks and a pluggable, versioned formula

**Already in place and sufficient:** simulator, null surface, cost model, risk
engine, kill switches, execution engine, backup.

---

## 10. Proposed implementation order

Sequenced so each step is independently testable and nothing depends on
something unbuilt. Phase numbers are the plan's; the order within them is the
recommendation.

**Stage A — integrity foundation (Phase 6)** — status as of 2026-09-22

| | item | state |
|---:|---|---|
| 1 | Regression suite (§25) | **done** — 18 files, `./run_tests.sh` is the gate |
| 2 | Ancestry + `seed_mode` (§2) | **done** — `ancestry.py`, 1.03M classified |
| 2b | Seed-free control run (§3) | **done** — `experiments/seed_free_search/` |
| 3 | `SEARCH_MODE=FROZEN` (§1) | **done** — frozen 2026-09-22 |
| 4 | Truth set (§4), PIT universe (§5) | **done** — `truth_v1`, `pit_universe.py` |
| 5 | Completeness + availability audits (§6, §7) | **done** |
| 6 | Freshness as a failing metric (§8) | **done** |
| 7 | Validation firewall (§9), sealed holdout (§10) | **done** — seal carved out 2026-09-22 |
| 8 | Experiment registry (§11, §12) | **done** — `experiment_registry.py` |
| 9 | Random control (§17), multiple testing (§18) | **done** — `random_control.py`, `multiple_testing.py` |
| 10 | Research integrity report (§26) | **done** — regenerated daily |
| 10a | Baseline portfolios (§16) | **done 2026-09-24** — `baselines.py`: every forward fund beside cash, SPY, its index ETF (fixed rule), the matched-universe null and 1,000 same-size random portfolios (pair funds: random switching at their own count), on its own window and capital |
| 10b | Model search separation (§19) | **done 2026-09-24** — `model_calibration.py`: AUC, Brier / log loss vs base rate, reliability + ECE, precision and gross/net return by fixed 10% band. Run on the VM to get the numbers |
| 10c | Regime analysis (§21) | **done 2026-09-24** — `regimes.py`: rate regimes (FRED DGS3MO, fixed 2.0% line) added to robustness's SPY regimes; `--forward` breaks every forward fund's daily P&L down by regime. Definitions fixed in `config.yaml` `regimes:` |
| 10d | TNON case study (§24) | **done 2026-09-24** — `case_studies/TNON.md`; `tests/regression/test_tnon.py` pins every route an equivalent name could take (no cap, sourced $3.5M cap, fallback failed or stale) and that a known $5B cap still passes |
| 10e | Documentation (§29) | **done 2026-09-24** — `docs/RESEARCH_METHODOLOGY.md`, `docs/EXPERIMENT_PROTOCOL.md` added (`VALIDATION_FIREWALL.md`, `DATA_DICTIONARY.md` existed); README, ARCHITECTURE, PROJECT_STATUS, CHANGELOG updated |
| 10f | Final phase report (§31) | **done 2026-09-24** — `phase6_report.py` -> `reports/phase6_report.md`, built from the database and a test run, with the §30 checklist mapped to evidence. Run it on the VM |

Stage A is complete (2026-09-24). The seed-free comparison ran both arms
(2026-09-22) with n=1 per arm, so its fitness difference is not separable
from run-to-run variance; that caveat is recorded with the result. Nothing in Stage A produced a positive
result about any strategy, which is the expected outcome: it is scaffolding
for honest measurement, not a source of edge.

**Stage B — the league (Phase 7)** — status as of 2026-09-22

| | item | state |
|---:|---|---|
| 11 | Strategy identity, immutable versioning | **done** — `league.py` |
| 12 | Lifecycle state machine | **done** — 10 states, whitelisted transitions |
| 13 | Migrate 16 paper + 5 pair funds | **done** — 21 in, no data moved |
| 14 | Scale the arena | **measured, no work needed** — see below |
| 15 | Degradation tracking | **done** — `degradation.py`, 11 of 21 paired |
| 16 | Correlation measurement | **done** — `eligibility.matrix()` |
| 17 | Persistent scoreboard, pluggable formula | **done** — `scoreboard.py` |
| 18 | Eligibility rules, no promotion to live | **done** — `eligibility.py` |

**Item 14 was measured rather than built.** The spec asks for "hundreds or
thousands of simultaneously tracked paper strategies without mixing their
results." Measured on this VM:

| | |
|---|---:|
| panel load, fixed and shared by every run | 13.3s |
| marginal cost per genome strategy | 0.07s |
| projected cost at 1,000 strategies | ~1.4 min |
| conviction fundamental panel, cached after first call | 1.1s -> 0.2s |

The expensive work is already loaded once and shared by `_recent_frame`, and
results are scoped by `run_id` so they cannot mix. A `--step` that appeared to
take four minutes was competing with two evolutionary search arms for three
cores, not hitting a scaling limit. **No refactor was written, because the
measurement said none was needed** — building an arena scaled for thousands
before anything has earned sixty equity marks would be machinery serving a
problem nobody has.

**What Stage B does not do.** Nothing is promoted, nothing is ranked, and
nothing is eligible. The scoreboard reports 0 of 21 rankable and eligibility
reports 0 of 21 eligible, because every fund holds a median of 7 equity marks
against a floor of 60 and every one of the 210 strategy pairs shares too few
marks for a correlation to mean anything. That is the honest state of a league
whose oldest member has three weeks of history — the machinery is in place and
accruing, and only calendar time populates it.

**Stage C — supply (Phase 8)** — status as of 2026-09-22

| | item | state |
|---:|---|---|
| 19 | `strategy_library` schema | **done** — provenance fields required, not optional |
| 20 | Import existing strategies | **done** — 28 entries with measured evidence |
| 21 | Value / quality / momentum families | **done** — pre-registered as hypotheses |
| 22 | Combination families | **done** — value+momentum, value+quality |
| 23 | Governed generation | **built, and it refuses every run today** |

35 library entries: 16 REFUTED, 5 INCONCLUSIVE, 14 HYPOTHESIS, **0 SUPPORTED**.
Nothing here has cleared a forward test, and a citation is recorded as
provenance rather than as evidence.

**A distinction item 20 forced.** Five of the twenty published rules say
outright that their encoding is not the rule as published — "an adaptation, not
the strategy", "a z-score break and an N-day-high break are not the same
event". Their encodings failed here, which says little about Jegadeesh & Titman
or Donchian. Only faithful encodings may be marked REFUTED; the five are
INCONCLUSIVE with the deviation named. "Jegadeesh & Titman: REFUTED" is a far
larger claim than anything measured here, and it is the version someone would
remember.

**Item 23 built the gates, not the unfreeze.** `factory.authorize()` requires a
registered experiment, `seed_mode: NONE`, a declared trial budget priced against
the ledger, explicit acknowledgement of the freeze, and ancestry recording. It
cannot write config, cannot set `search.mode`, and cannot register an experiment
to satisfy its own first gate. **Search remains FROZEN** — lifting it is a human
edit to `config.yaml`, deliberately outside this code.

**Stage D — fundamentals (Phase 9)** — status as of 2026-09-22

| | item | state |
|---:|---|---|
| 24 | `sec_facts_pit` with full provenance | **done** — `pit_backfill.py`, `pit_facts.py` |
| 25 | Industry classification | **done** — `industry.py`, point-in-time SIC |
| 26 | Financial statement analysis engine | **done** — `statements.py` |
| 27 | Valuation engine, industry-aware | **done** — `valuation.py` |
| 28 | Intrinsic-value models | **done** — `intrinsic.py` |
| 29 | Value score and watchlist (experiment) | **done** — `value_score.py`, registered |
| 30 | Value Fund architecture, paper only | **done 2026-09-23** — `value_fund.py`, quarterly review, daily mark |

**Statement coverage is uneven and that is a data fact, not a bug.** Measured
across 400 companies:

| field | coverage |
|---|---:|
| assets / equity / book value | ~98% |
| net income | 93% |
| revenue | 75% |
| EBITDA | 58% |
| **debt** | **38%** |
| debt/EBITDA | 26% |

**Debt at 38% is the binding constraint on item 27.** Many filers do not tag
`LongTermDebtNoncurrent` or `ShortTermBorrowings` in every filing, so EV-based
multiples — EV/EBITDA, EV/EBIT, EV/Sales — are computable for a minority of the
universe. A valuation engine that silently treats missing debt as zero would
report every such company as having no leverage and an artificially low
enterprise value, which is the most flattering possible error. `statements.py`
returns `None` instead, and item 27 carries that through rather than defaulting
it.

**Item 28 makes a DCF announce how much of itself is assumption.** The
terminal-value share is reported every time and flagged above 75%; sensitivity
is returned with every valuation rather than on request; and refusal is the
expected outcome — a DCF on sign-changing cash flow values the assumption that
it turns around, not the business. Apple spans **$81 to $267** across plausible
discount and terminal-growth inputs (3.3x), and its four methods span **32x**,
which is the point: disagreement between independent methods says at least one
set of assumptions is wrong, and no single method can tell you that.

**Item 27 turned the coverage gap into a refusal.** Market-wide EV rankings are
refused outright rather than warned about, EV multiples are excluded for
financials where debt is inventory, and coverage is reported alongside every
rank. The measured bias that forced this: EV/EBITDA-computable companies have a
median market cap of **$2.20B against $0.88B** for the rest, with coverage
running 7.5% (finance) to 53.8% (wholesale).
27. Valuation engine, industry-aware
28. Intrinsic-value models
29. Value score and watchlist — **as an experiment, formula not fixed**
30. Value Fund architecture, paper only

**Stage E — capital (Phase 10)** — done 2026-09-23

| | item | state |
|---:|---|---|
| 31 | Promotion policy | **done** — `promotion_policy.py`, two gates |
| 32 | Capital allocation engine | **done** — `allocation.py`, 3 schemes |
| 33 | Roster management and demotion | **done** — `roster.py` |
| 34 | Wire to execution — not automatic | **done** — `live_pipeline.py` stops at order validation |

**Stage F — the loop (Phase 11)** — done 2026-09-23

| | item | state |
|---:|---|---|
| 35 | Full research loop in `daily.sh` | **done** — stop conditions, roster plan, live slate, compute report |
| 36 | Automatic stop conditions (§27) | **done** — `stop_conditions.py` |
| 37 | Compute allocation by priority (§28) | **done** — `compute_priority.py` |

**What the system says today, having been asked properly:**

| question | answer |
|---|---|
| Should the search run? | **DO NOT SEARCH — COLLECT MORE FORWARD DATA** |
| Is promotion machinery ready? | **NOT READY** — 4 of 15 prerequisites verified |
| How many strategies are eligible? | **0 of 21** |
| What is on the live slate? | **NO ORDERS**, with three named blockers |

Every stage of the roadmap is built. None of it has produced an edge, and each
component says so in its own output rather than leaving the reader to infer it.

**Stage G — crypto (Phase 12)** — added 2026-09-23

| | item | state |
|---:|---|---|
| 38 | Crypto market data into its own table | **done** — `crypto_data.py`, 171,654 hourly bars, listing status recorded |
| 39 | Decide the session and fill convention explicitly | **done** — a bar is a session; fill at the next bar's open |
| 40 | Crypto paper fund, separate from the equity league | **done 2026-09-23** — `crypto_fund.py`, one engine with the backtest, forward-only |
| 41 | Crypto strategies via the research library | **done** — `crypto_grid.py`; grid-DCA 0 of 10 beat the null after fees |
| 42 | Crypto order slate — human places | **done 2026-09-23** — `crypto_orders.py`, crypto adapters, crypto risk floors |

Spec in `docs/PHASE12_CRYPTO_FUND.md`. Execution runs through the existing
risk engine, kill switches and order state machine, with a crypto broker
adapter behind `BrokerInterface`; live transmission is armed by the operator.

Item 39 blocks everything after it. Crypto has no close and no next open, so
the next-open fill convention cannot be inherited unmodified — and getting a
fill convention wrong is the defect that cost this project its largest single
correction.

**Two ordering constraints worth stating plainly.** Stage A item 1 comes first
because every later stage adds surface area to a codebase with a documented
history of silent measurement defects. And Stage B item 13 comes before item 14
because the existing forward record is the most valuable and least replaceable
data in the project — migrate it before changing the thing that writes it.

---

**Stage H — Strategy Factory 2.0 (Phase 13)** — entered 2026-09-24, **building** (Addendum B)

Spec in `docs/PHASE13_STRATEGY_FACTORY.md`, verbatim. An orchestration and
expansion layer over what exists; §3 of the spec forbids rewriting working
components. Build order is the spec's §39, unchanged.

*Reuse map (preview of Step 1 — the step itself re-verifies it against the code)*

| spec concept | existing module(s) | Phase 13 work |
|---|---|---|
| Strategy object, versioning | `league.py` (identity/version split, `definition_hash`, append-only log) | extend to the §13 field list; do not fork a second identity model |
| Lifecycle | `league.py` (10 states) | adopt §14's exact states — see decision 1 |
| Backtest | `simulator.py`, `backtest.py`, `benchmark.py`, `costs.py` | reuse as-is; generators emit genomes the simulator already runs |
| Validation | `promote.py`, `evaluate_holdout.py`, `random_control.py`, `multiple_testing.py` | wire into the factory pipeline |
| Robustness | `stress_test.py`, `bias_exposure.py` (partial) | new `robustness.py` for the §28 perturbations |
| Paper trading | `paper_trading.py`, `pair_funds.py`, `value_fund.py`, `crypto_fund.py` | auto-enrol from the factory; one accounting model (Step 2) |
| League / ranking | `scoreboard.py`, `degradation.py`, `eligibility.py` | split into the nine §16 leagues with per-league horizons |
| Research library | `strategy_library.py`, `factory.py` | add the §7 fields; entries generate Strategy objects |
| Fundamentals | `pit_facts.py`, `statements.py`, `valuation.py`, `intrinsic.py`, `value_score.py`, `conviction.py` | fundamental generators (§5) on top of these |
| Data | `storage.py`, `backfill.py`, `pit_universe.py`, `delistings.py` | provider interface (§10) + FINSABER provider |
| Promotion / allocation | `promotion_policy.py`, `allocation.py`, `roster.py` | add the family-concentration limit (§18) |
| Live execution | `signals.py`, `risk_engine.py`, `killswitch.py`, `broker.py`, `execution.py`, `live_pipeline.py` | connect LIVE_CANDIDATE output; orders only via the central risk layer |
| Reporting | `fund_report.py`, `build_dashboard.py`, `notify.py` | daily factory report, global scoreboard, data-quality report |

*Implementation order and status*

| step | item | spec § | state |
|---:|---|---|---|
| H1 | Audit existing architecture, document the mapping | §39.1 | **done** 2026-09-24 |
| H2 | Authoritative gross / costs / net accounting; reconciliation; restatement | §12, §34, §35 | **done** 2026-09-24 |
| H3 | Strategy object model, lifecycle, families, generators | §4, §13–15 | **done** 2026-09-24 |
| H4 | Research library schema + automatic strategy generation | §7, §32 | **done** 2026-09-24 |
| H5 | Fundamental strategy factory (PIT) incl. Value family | §5, §6, §33 | **done** 2026-09-24 |
| H6 | FINSABER import as a validation dataset + provider interface | §8–10 | **done** 2026-09-24 |
| H7 | Cross-dataset validation + discrepancy report; survivorship tags | §11, §29 | **done** 2026-09-24 |
| H8 | Nine strategy leagues with horizon-appropriate gates | §16, §33 | **done** 2026-09-24 |
| H9 | Continuous discovery: queue, budgets, family allocation, recycling, priority | §22–25 | **done** 2026-09-24 |
| H10 | Robustness: Monte Carlo, perturbations, cost/slippage stress, regimes | §28 | **done** 2026-09-24 |
| H11 | Automatic paper-trading enrolment with the §26 record | §26, §27 | **done** 2026-09-24 |
| H12 | Promotion integration: factory → validation → paper → league → risk → candidate | §18, §37 | **done** 2026-09-24 |
| H13 | Live allocation into the existing execution/risk layer | §13 (spec step 13) | **done** 2026-09-24 |
| H14 | Daily factory report, global scoreboard, data-quality + coverage reports | §17, §36 | **done** 2026-09-24 |
| H15 | End-to-end test on a few representative strategies | §39.15, §40 | **done** 2026-09-24 `tests/e2e/e2e_factory.py` |

*Phase 6 items this absorbs.* Phase 6 §16 (baseline portfolios) is covered by
§30 here; §19 (XGBoost calibration) by §20; §21 (regime analysis) by H10. The
Phase 6 remainder was finished on 2026-09-24 as items 10a-10f of Stage A.

*Decisions to confirm before building* — each has a default the build will
follow if nothing else is said:

1. **Lifecycle names.** §14 prescribes an exact 9 + 3 state machine;
   `league.py` already has 10 states with different names (BACKTESTING,
   VALIDATING, ELIGIBLE, SUSPENDED). *Default:* adopt §14 exactly and map the
   existing log through a versioned name mapping — the append-only log itself
   is not rewritten.
2. **Rising 200 classification.** §19 says PROMISING / INSUFFICIENT EVIDENCE.
   The pre-registered stop-width sweep (completed 2026-09-24) found the
   `rising_200` entry loses net in all 30 stop x hold cells over 2006-2019.
   *Default:* classify as §19 says and attach the sweep result to the strategy
   record as evidence, so both are visible.
3. **Template generation vs. the search freeze.** `SEARCH_MODE=FROZEN` and
   `seed_mode: NONE` were written for the evolutionary search, and
   `factory.py` refuses every run while frozen. §4/§5 generators are
   predefined templates, not evolution. *Default:* treat template generation
   as a separate governed path; the freeze stays on `evolve.py`. Lifting the
   freeze itself remains a human edit to `config.yaml`.
4. **Restating forward records.** §35 requires restatement after the
   accounting fix; Phase 6 §14 says forward records are never modified
   retrospectively. *Default:* keep original curves untouched, write restated
   curves alongside under a versioned accounting model, and preserve the §35
   snapshot as a file.
5. **FINSABER download.** ~253 MB CSV from
   `huggingface.co/datasets/finsaber-team/FINSABER-reproduce`. Will ask for an
   explicit go-ahead at H6 before downloading.
6. **Live step (H13).** The existing execution layer produces a validated,
   risk-checked order; the LIVE transmit path is an existing unbuilt item
   (see CLAUDE.md, Robinhood Agentic). H13 connects qualified candidates to
   that layer and does not change it.

---

**Stage I — Addendum A: the autonomous 5-slot trading system** — entered 2026-09-24, **building** (Addendum B)

Spec in `docs/ADDENDUM_A_AUTONOMOUS_5_SLOT.md`, verbatim. It defines the end
product: research feeds a trading engine that runs five ~$20 slots, each
controlled by a distinct eligible strategy, executed, monitored and replaced
automatically through Robinhood. It reframes Phase 13 as the *research engine*
and adds the *trading engine* Phase 13 only reaches at H12-H13.

*What it supersedes on approval* (flagged in CLAUDE.md, "Trading mandate"):

| existing rule | replaced by |
|---|---|
| human places every order | automatic execution through the central risk/execution layer (§2, §23, §24) |
| swing only, never intraday | intraday, day trading, swing and long holds all permitted (§3) |
| `top_n` fills every slot daily | slot engine leaves a slot in cash rather than fund a losing strategy (§11-13) |
| stops checked once a day | continuous intraday position monitor; risk overrides strategy (§16-17) |
| scored against the null / benchmark as a gate | positive P&L is the objective; benchmark and null displayed, not required (§5-6) |

*Reuse map*

| addendum concept | existing module(s) | Stage I work |
|---|---|---|
| Five slots, ~$20 each | `allocation.py` (3 schemes), `config.yaml` sizing | new slot model and table (§4); capital per slot from config |
| Slot allocation / replacement | `roster.py` (top five eligible, demotion), `eligibility.py` (correlation) | new slot engine with centralized, configurable replacement rules and hysteresis (§8-11) |
| Family diversity | Phase 13 H12 family-concentration limit | one slot per family unless evidence supports more; empty slot beats a losing one (§12-13) |
| Leaderboard | `scoreboard.py`; Phase 13 H14 global scoreboard | continuously updated, P&L-first ordering (§10) |
| Order path | `signals.py`, `risk_engine.py`, `execution.py`, `broker.py` (`RobinhoodBroker`, order state machine) | finish the LIVE transmit path, execution confirmation, retry/escalation (§16, §23) |
| Kill switches | `killswitch.py` (six switches, `data/KILL_SWITCH`) | add cancel-open-orders, emergency exit policy, promotion freeze, per-strategy switches (§25) |
| Stops | `stop_loss.py`, `check_exits.py` (daily) | intraday position monitor + stop/risk engine; all stop types in §15 |
| Reconciliation | `orders.py --reconcile` | scheduled reconciliation loop and order-state recovery on restart (existing unbuilt items) |
| Processes | `daily.sh` (cron), `run_bounded.sh` | separate long-running services A-F (§27) with memory caps |
| Reporting | `fund_report.py`, `notify.py`, `build_dashboard.py` | slots, replacements, risk events, gross/costs/net (§23) |

*Implementation order and status*

| step | item | addendum § | state |
|---:|---|---|---|
| I1 | Slot model: table, config (count, capital per slot), slot state fields | §4, §14 | **done** `slots.py` (append-only slot log) |
| I2 | Live slot allocation engine: filters, ranking, family diversity, cash-when-unqualified | §11-13 | **done** `slots.py` (eligibility first, net rank, one per family, cash when none) |
| I3 | Centralized replacement engine: configurable evidence thresholds, hysteresis, recorded decisions | §8-9, §21 | **done** `slots.py` (margin, min hold, daily churn cap) |
| I4 | P&L-first leaderboard, continuously updated | §5-7, §10 | **done** `slots.py --leaderboard` |
| I5 | Mandatory risk plan per strategy; all stop types; risk-over-strategy priority | §15, §17 | **done** `stop_plans.py` |
| I6 | Intraday market data feed + position monitor during market hours | §16, §18 | **done** `slot_trader.py --monitor`, `quotes.LiveQuotes` (stale refused) |
| I7 | Intraday signal engine and intraday strategy support | §3, §18 | **done, SHADOW only (B8)** `intraday.py` |
| I8 | LIVE execution path: transmit, confirm, retry/escalate, order-state recovery, reconciliation loop | §16, §23 | **done for SIMULATION/SHADOW** `slot_trader.py`, `LedgerSimulatedBroker`; LIVE transmit remains the operator step |
| I9 | Global and per-strategy kill switches with cancel / emergency-exit / freeze / alert | §25 | **done** per-strategy switches + emergency policy (`killswitch.py`, `slot_trader.emergency`) |
| I10 | Daily five-slot reassessment | §26 | **done** `slots.py --apply` in daily.sh |
| I11 | Process separation: live trading, backtesting, paper, ingestion, ranking, discovery as independent services | §19, §27 | **done** `services.sh` (cron, 5-min trader) |
| I12 | Account-rule guard in the risk engine (day-trade count / settled cash) | §3 | **done** `account_rules.py` in the risk engine (cash, T+1) |
| I13 | Reporting: slots, trades, replacements, risk events, gross/costs/net | §23 | **done** slot section in `factory_report` |
| I14 | End-to-end in SIMULATION, then SHADOW, then live once the operator authorizes the account | §24 | **SIMULATION + SHADOW done** (`tests/e2e/e2e_factory.py`); LIVE is the user's authorization (B14) |

*Sequencing with Phase 13.* Slots need ranked strategies and trustworthy P&L,
so H2 (accounting) comes first for both. Proposed interleave: H1-H2, then I1-I5
and I8-I9 (the trading engine on SIMULATION) alongside H3-H8, then I6-I7 and
I10-I13 alongside H9-H14, and I14 with H15. Each I-step runs on the simulated
broker until I14.

*Decisions to confirm before building* — each with the default the build will
follow if nothing else is said:

1. **What ranks a strategy for a slot: gross or net P&L.** §7 prioritises
   gross; §6 says a strategy that loses money is not successful. A strategy
   can be positive gross and negative net — it then loses money in the
   account. *Default:* rank on **net P&L using measured execution costs**
   where live fills exist and modeled costs otherwise; gross, costs and net
   shown side by side on every line.
2. **Account rules for intraday trading.** FINRA's pattern-day-trader rule
   applies to margin accounts: 4 or more day trades in 5 business days
   requires $25,000 equity, and below that the account is restricted. Cash
   accounts are exempt from PDT but can only trade with settled funds (T+1),
   so same-day round trips on unsettled proceeds risk good-faith violations.
   *Needed from you:* is the Agentic account margin or cash? *Default:* the
   risk engine counts day trades and blocks any trade that would breach the
   rule for that account type.
3. **Minimum evidence to take a slot.** The league's `min_rank_marks` is 60
   sessions, which leaves every slot in cash for about three months.
   *Default:* a separate, configurable slot-eligibility threshold — proposed
   20 forward sessions, 10 closed trades, positive net P&L, drawdown under a
   configured limit — while the 60-mark rank stays as the "established" tier.
4. **Backtest gates.** The null and SPY benchmark stop being promotion
   requirements (§5-6). *Default:* a positive net backtest admits a strategy
   to paper trading; only forward (paper/live) evidence can win a slot (§29:
   never backtest alone); null and benchmark excess are reported, not gating.
5. **Intraday data.** Continuous stops and intraday signals need a live quote
   source; the database holds daily bars, and free intraday history covers
   about 60 days. *Default:* poll quotes for held positions and candidates
   at a configurable interval through the broker/market-data interface;
   intraday strategies are tested forward on paper until an intraday history
   source exists.
6. **The current real positions.** The Agentic account holds the positions
   placed by hand on 2026-09-14. *Default:* adopt them as legacy positions,
   exit each under its recorded stop, and open nothing new outside the slot
   engine.
7. **Arming live execution.** The code path to live is built and tested on
   SIMULATION and SHADOW; switching the account to LIVE uses the operator
   authorization §24 reserves for a human. *Default:* I14 ends with LIVE ready
   to arm, and arming is your step.

---

**Addendum B — how it resolves the Stage H and Stage I decisions** (2026-09-24)

Build authorized; order is H1-H15 then I1-I14 (B23), integrating as it goes.

| decision | resolution |
|---|---|
| H1 lifecycle names | default stands: §14 names, legacy log mapped not rewritten |
| H2 Rising 200 | default stands: PROMISING / INSUFFICIENT EVIDENCE with the sweep attached |
| H3 template generation vs freeze | resolved by B16: factory templates are the discovery path; `evolve.py` stays frozen |
| H4 restating history | resolved by B18: preserve, mark original, restate alongside, never overwrite |
| H5 FINSABER download | **answered 2026-09-24: yes, all three files.** Downloaded, schema-checked, imported to `data/finsaber.db`; returns agree 99.5-99.8%/yr with the primary DB |
| H6 live step | resolved by B13/B14: connect into the existing execution/risk layer; real-money activation is a user authorization event |
| I1 gross vs net | resolved by B5: rank on net (measured costs, else modeled); gross/costs/net always shown |
| I2 account type | **CASH** (user, 2026-09-24): no PDT limit; trade settled funds only (T+1); `config/risk.yaml` `account_type` |
| I3 slot evidence | resolved by B11: 20 forward sessions, 10 closed trades, positive net, drawdown under limit; 60 sessions = established tier |
| I4 backtest role | resolved by B3: backtest admits to paper; only forward evidence wins a slot |
| I5 intraday data | resolved by B8: live polling for monitoring; intraday strategies stay paper/shadow until a historical intraday provider exists; interface built now |
| I6 legacy positions | default stands |
| I7 arming live | resolved by B14: SIMULATION -> SHADOW -> LIVE; activation is the user's |

Benchmarks and the null are informational, never promotion gates (B20).

---

**Stage J — Addendum C (revision 2): survivorship-bias-free universe reconstruction** — entered 2026-09-24, **BUILT 2026-09-24 (stages 1-5) on the recommended answer to each question below, under the user's instruction to build every roadmap item. Each answer is a config value; change it and rebuild.** Results: Layer A ~8,000 companies alive per year; 7,618 synthetic dead companies; discriminability AUC 0.768 (gate 0.60 — fails, so retest-only); 12-1 momentum 23.3% -> 19.0% -> 14.3% CAGR (our data / with synthetic / every death a total loss).

Spec verbatim in `docs/ADDENDUM_C_SYNTHETIC_DELISTING.md`. Revision 1 narrowed
the request to S&P 500 delisting returns; the scope is the full US equity
universe. **Synthetic data here corrects survivorship bias; it is not a
substitute for real data, and every result resting on it carries wider error
bars.**

*Feasibility — stated plainly*

| part | 1990–1995 | 1996–2024 |
|---|---|---|
| Layer A: which companies existed | **not feasible at quality with free data.** EDGAR electronic filing phased in 1993–1996: the 1993 Q1 full index is 1 KB, 1996 Q1 is 7.8 MB. A 1990–95 universe would be mostly imputed | **feasible.** EDGAR registry (38,876 annual filers, 31,752 that stopped filing), Alpha Vantage delistings (9,464 with exact dates, thin before 2009), Internet Archive directory snapshots (2008 on), FinanceDatabase (delisted flag, sector, industry) |
| Layer A: ticker for a dead company | mostly unknown | often unknown — EDGAR is keyed by CIK and company name. Where no ticker is recoverable, the record gets a synthetic identifier tied to the CIK, tagged imputed |
| Layer A: IPO date, delisting date | imputed | first/last EDGAR filing as approximations, tagged; Alpha Vantage dates are real where present |
| Layer A: market cap at first observation | not available | real from XBRL filings after ~2009; before that mostly unavailable, so the cohort key would be "unknown" rather than guessed |
| Layer B: calibration data | — | real paths exist for survivors and for the 553 delisted names we hold — which are biased toward clean exits (CLAUDE.md: never calibrate the failure case on that sample). **The cohorts that matter most — small, failing companies — have the least real data.** Their paths would be calibrated from pre-delisting drawdown behaviour of distressed names we do hold, plus the published delisting-return statistics |
| Layer B: realism | — | the existing generator (`synthetic_delistings.py`) is distinguishable from real delisted names at **AUC 0.978**. A new generator must be tested the same way; until it passes, synthetic rows are for retests and stress bounds only, never for strategy discovery or promotion gates |

**Proposed feasible scope:** the full US common-stock universe on NYSE, NASDAQ
and AMEX from **1996 to 2024**, with 1990–1995 either dropped or carried as an
explicitly low-confidence, mostly-imputed period. Full 1990 coverage would
need paid data (CRSP via a university affiliation, or Norgate's delisted
add-on, ~$270/yr).

*Free sources — verified accessible on 2026-09-24*

| source | verified | gives | does not give |
|---|---|---|---|
| SEC EDGAR full-index | HTTP 200 with the project's User-Agent (403 without one) | every filer by CIK, name, form, date, 1993– (dense from 1996) | tickers, prices |
| Alpha Vantage LISTING_STATUS (already loaded: `delistings`) | in use | 9,464 delisted listings, exchange, IPO and delisting dates | reasons, prices; thin before 2009 |
| Internet Archive NASDAQ Trader directory (already loaded) | in use, 119 snapshots | which symbols were listed on each date, 2008– | anything before 2008 |
| FinanceDatabase (JerBouma/FinanceDatabase, GitHub) | repo active (updated 2026-09-20); per-exchange CSVs under `database/equities/` | `delisted` flag, sector, industry, ISIN/CUSIP/FIGI | IPO or delisting dates, prices |
| 8-K events (already loaded: `edgar_events`, 238,756 items) | in use | real delisting reasons where filed: 1.03 bankruptcy, 2.01 completed acquisition, 3.01 delisting notice | coverage for companies that never filed an 8-K |
| FINSABER | repository verified earlier; not yet downloaded | real S&P 500 paths incl. delisted names, 2000–2024 | anything outside the S&P 500 |
| Primary database | in use | 35.5M real bars, 13,200+ instruments incl. 553 delisted | the ~7,000 other delisted companies |

*Staged plan* (the spec requires confirmation before any code)

| stage | what | reuses | deliverable |
|---|---|---|---|
| 1 | Universe reconstruction: merge EDGAR, Alpha Vantage, IA snapshots, FinanceDatabase and FINSABER into one Layer A record per company, per-field provenance (`real` / `imputed`), reasons from 8-K events where filed, null otherwise | `edgar_registry.py`, `delistings.py`, `reconstruct_universe.py`, `pit_universe.py`, `edgar_events.py` | universe table + provenance report |
| 2 | Cohort analysis: cohorts by sector x cap bucket x exchange x IPO decade x reason class; per-cohort return, volatility, drawdown, market-beta, time-to-delisting and delisting-return distributions from real data; small cohorts pooled up a documented hierarchy; saved as a versioned, hashed artifact | `synthetic_delistings.py` calibration, `bias_exposure.py` | versioned cohort artifact |
| 3 | Synthetic paths: for each missing company, sample a real donor path's residuals from its cohort (block bootstrap), scaled to the cohort's volatility and tied to the actual market return on each date through the cohort beta; a delisting return drawn by reason class (mergers near zero, configurable); reverse splits handled on adjusted prices; partial real histories get only their missing tail | `synthetic_delistings.py`, `mc_1m.py` | tagged synthetic OHLCV |
| 4 | Provenance and integration: real rows pass through untouched; synthetic rows appended with `is_synthetic`, `data_source`, `cohort_id`, `generation_method`, `synthetic_reason`, `synthetic_seed`; stored outside the primary `prices` table; `load_backtest_data` with `as_is` / `exclude` / `zero` / `optimistic` / `real_only` | `data_providers.py` (a new provider) | merged store + loader |
| 5 | Validation and sensitivity: synthetic vs real statistics per cohort, QQ plots, the discriminability test, provenance-integrity assertions, synthetic share by year / sector / symbol; a strategy re-run across all five loader modes | `synthetic_validate.py`, `retest_synthetic.py`, `dataset_compare.py` | validation report + README |

*Clarifying questions — to answer before Stage 1*

1. **Start year.** 1996–2024, where free coverage is defensible, or 1990–2024
   with 1990–1995 carried as a mostly-imputed, low-confidence period?
2. **Real data beyond FINSABER.** Use the primary database (35.5M bars, 553
   delisted names) as `real_other` alongside FINSABER? Recommended — it is far
   larger than FINSABER and outside the S&P 500.
3. **Universe definition.** Common stock on NYSE, NASDAQ and AMEX only —
   excluding OTC, ADRs, funds, units and preferreds?
4. **Unknown tickers.** For dead companies with no recoverable ticker, use a
   synthetic identifier tied to the SEC CIK, tagged imputed?
5. **How backtests may use it.** Retests and stress bounds only, never
   strategy discovery or promotion gates, until the new generator passes the
   discriminability test? The existing generator scores AUC 0.978.
6. **Storage.** A separate store (parquet under `data/universe/`), never the
   primary `prices` table?
7. **Time variation.** Condition severities on SPY's trailing 12-month return
   (held locally), and add VIX via a free fetch?
8. **Merger delisting return default.** Near zero, e.g. centred at +1% with a
   3% spread, configurable?

---

**Stage K — crypto earns a slot** — entered 2026-09-24, **K1-K6 BUILT 2026-09-25** (wiring on branch `stage-k/ranking`; K7 and the slot-competition rule are the owner's; see CLAUDE.md handoff 09-25/26)

Goal: a crypto strategy competes for one of the five slots through the same
ranking as everything else (`ranking.py`: backtest gate, then paper evidence
takes over), and trades through the Agentic account's linked crypto account.

*Where it stands, 2026-09-24*

| | state |
|---|---|
| account | the Agentic account has a linked crypto account (Robinhood `get_accounts`: `rhc_account_number` present; onboarding reports `already_onboarded`). Not yet confirmed tradeable |
| data | Coinbase hourly bars, 10 pairs, ~2 years (`crypto_prices`); topped up once a day |
| strategy | grid-DCA only (`crypto_grid.py`) — 0 of 10 pairs beat their null after fees |
| paper fund | `crypto_fund.py`, stepped daily |
| ranking | `ranking.backtest_per_trade` returns None for `crypto:`, so the grid ranks from a neutral 0 instead of being gated on its losing backtest |
| execution | slot_trader is equity-only; `config/risk.yaml` `allow_crypto: false`; the cron window is weekday market hours, crypto trades 24/7 |

*The finding that sets the plan: Robinhood's spread*

Robinhood charges no crypto commission; the cost is the spread. Measured
read-only on the Agentic account's routing, 2026-09-24 22:10 UTC (one
snapshot, after US hours):

| | BTC | ETH | SOL | XRP | LINK |
|---|---:|---:|---:|---:|---:|
| round-trip spread | 1.89% | 1.88% | 1.84% | 1.91% | 1.89% |

The backtests assume 1.2% (Coinbase taker 0.6% per side). **Grid-DCA takes
profit at +2%, so the spread consumes nearly all of every win** — it cannot
pass at Robinhood cost. Crypto needs LOW-turnover strategies, where ~1.9% per
round trip is small beside the move being held.

*Steps, in order*

| | step | where | deliverable |
|---:|---|---|---|
| K1 | Robinhood crypto cost model | here, then VM | `crypto_spreads` table logged from `get_crypto_quotes` (bid/ask, per pair, hourly for a week); `crypto_grid` / backtests charge the measured half-spread per side instead of the Coinbase taker fee |
| K2 | Daily history back to ~2016 | VM (network) | `crypto_data.py --interval 1d` full load, so a backtest spans the 2018 and 2022 crashes, not two years of hourly bars |
| K3 | Low-turnover strategies | here, run on VM | registered experiment; families e.g. trend (hold BTC/ETH above an N-day average, else cash), time-series momentum, BTC/cash switch in the pair-fund style. Scored net of K1 costs against the crypto null AND buy-and-hold. Each enters the library as HYPOTHESIS |
| K4 | Ranking wired | here | `ranking.backtest_per_trade` reads the crypto backtest; a losing crypto backtest is OUT, like any other; forward per-trade from the crypto paper fund(s) |
| K5 | Execution path | here | slot_trader trades a `crypto:` holder through Robinhood crypto orders (`rhs_account_number`), orders ledger + idempotency as for equities, a mandatory price stop, reconciliation against crypto positions |
| K6 | 24/7 monitoring | here, install on VM | a crypto-only cron pass (hourly, every day) so stops are watched on nights and weekends; equity slots keep their window |
| K7 | Arm | **owner** | `config/risk.yaml` `allow_crypto: true` on the VM |

*What is not claimed.* A positive crypto backtest over ~9 years of daily bars
is a few dozen trades for a trend rule — thin evidence, and the period is
mostly a bull market. The ranking will admit it on a positive backtest (the
owner's rule) and the paper record then moves it; that is the design, not a
finding of edge. The spread is one after-hours snapshot; K1 measures it
properly and may find it narrower in US hours.

---

**Profit exits** — added 2026-09-24 (owner: "we have stop loss rules but do we have 'we made some money, let's sell it' rules?")

| | item | state |
|---:|---|---|
| P1 | Live slots apply the strategy's own `take_profit_pct` | **done** — `stop_plans.py` dropped it; backtest and paper applied it. Older positions pick it up from their strategy version |
| P2 | Measure take-profit and trailing stops before adopting any | **built, not yet run** — `exit_sweep.py`, experiment `exit_rules`; simulator gained `trailing_atr_multiple` |
| P3 | Adopt a winning exit as a new strategy version | waits on P2; only cells that beat the strategy as it is over 2006-2019 AND in most two-year blocks |
| P4 | Slot-wide trailing stop, untested | **declined by the owner 2026-09-24** (steps 1 and 2 only) |

---

**Stage L — published signals as a strategy source** — entered 2026-09-24, **L1-L3 BUILT 2026-09-26; L4 built, OFF (owner)** (owner: "the 700,000 strategies database, let's find something like that")

The owner asked for a large strategy database like trader.dev's (~797k user
strategies, ranked by their own backtests). That kind of list is a
leaderboard of backtests: the multiple-testing trap this project has already
fallen into. The academic equivalent is smaller, but every entry is a
published hypothesis, independently reproduced, **on survivorship-free data**.

| source | holds | survivorship | role |
|---|---|---|---|
| trader.dev | public user strategies, mostly crypto derivatives (Bybit, Toobit, ...) | unknown | **not used** — backtest leaderboard; needs an account and its MCP |
| **Open Source Asset Pricing** (Chen & Zimmermann; openassetpricing.com, `openassetpricing` on PyPI) | 212 published cross-sectional predictors: signal code, firm-level signals, decile / quintile portfolio returns, before and after publication | **free of it** — built on CRSP, dead companies included | **primary** |
| **Global Factor Data** (Jensen, Kelly & Pedersen; jkpfactors.com) | 153 factors (406 characteristics) across 93 countries | free of it (CRSP / Compustat) | **cross-check**: does the pattern hold outside the US |

*Why it matters here.* This project's backtests see 22.6% of the knowable 2008
universe. These portfolio returns include the companies that died, so they
are the only long-history evidence available to this project with no
survivorship bias. Decile returns give the long-only top decile, which is
what a slot can hold. Published anomalies lose roughly half their return
after publication, so only the **post-publication** record counts.

*Steps, in order*

| | step | where | deliverable |
|---:|---|---|---|
| L1 | Import OSAP decile portfolio returns and JKP factor returns into their own tables (`published_signals`, `published_returns`), source and release recorded | VM (network — both sites are blocked from the cloud session) | loader + tables, added to `backup.GROUPS` |
| L2 | One research-library entry per signal, status HYPOTHESIS, citation as provenance; evidence = post-publication top-decile return net of an estimated cost, and whether JKP's non-US version agrees | here | `library_bridge.py` / `strategy_library.py` entries |
| L3 | Rebuild the signals computable on our own data — price-based (momentum, short-term reversal, 52-week high, volatility, ...) and SEC-statement-based (gross profitability, accruals, asset growth, ...) — as `strategy_factory.py` templates, then the normal path: backtest -> rank -> paper | here | new factory families |
| L4 | **Decision for the owner:** use a signal's survivorship-free post-publication return as its ranking prior instead of our survivorship-biased backtest | owner | `ranking.py` prior source |

*Constraints stated up front*

- **Multiple testing:** 212 pre-existing hypotheses is a small, honest trial
  count, but it is still 212 — a signal is adopted only at t > 3
  (Harvey-Liu-Zhu), and every one counts against the trial counter.
- **Portfolio vs slot:** the published returns come from monthly-rebalanced
  portfolios of hundreds of stocks; a slot holds one $20 position. The
  published figure is a discounted prior, never a forecast for the slot.
- **Identifiers:** OSAP firm-level signals are keyed by CRSP `permno`, not
  ticker, and a ticker map needs CRSP. That is why L3 recomputes signals on
  our data instead of copying stock lists (the ticker-reuse trap applies).
- **Licence:** JKP data is CC BY-NC 4.0 — fine for this personal project.

---

**Survivorship in the ranking** — added 2026-09-24 (owner: "use the synthetic data")

| | item | state |
|---:|---|---|
| S1 | Indicators for the synthetic dead companies; append them to the real panel | **done** — `survivorship_backtest.synthetic_frames` |
| S2 | Every ranked strategy backtested in exclude / as_is / zero, same simulator, costs and fills | **built, not yet run** — `survivorship_backtest.py`, nightly `daily.sh [9f2]` |
| S3 | `ranking.py` scores and gates on as_is, shows zero as the worst case | **done** — falls back to the survivors-only backtest only until S2 has run |
| S4 | Drawdown exposure gate (was only on the retired promotion ladder) | **done** — in `ranking.gate` |

Overrides Addendum C question 5 ("retests and stress bounds only") for the
ranking, by the owner's ruling, although the generator still fails its realism
gate. Not used for strategy discovery.

---

**Stage M — realistic dead companies (synthetic generator v5)** — entered 2026-09-24, **v5 IN USE; Item 5 anchors, twin test and French calibration BUILT 2026-09-25/26** (results in CLAUDE.md handoff 09-25/26; generator options built but not adopted pending the owner)

Why: the ranking now scores backtests WITH the synthetic dead companies
(survivorship_backtest.py), so their realism now moves money. The generator
copies real dead companies — 158 after impostor removal — but almost all are
clean ACQUISITIONS: a buyout keeps its price history in free data, a
bankruptcy does not. v3 fails the realism gate (AUC 0.768 vs < 0.60); v4 fixes
the buyout shape only; failures still end on literature numbers (Shumway:
-55% NASDAQ) with no real failing year behind them.

| | step | where | deliverable |
|---:|---|---|---|
| M1 | Build and score v4 — measures how much of the gap the buyout fix closes | VM (~1 h) | `synthetic_v4.parquet`, `validation_v4.json` |
| M2a | **Bankruptcy "Q" tickers**: for every Layer A company with an 8-K item 1.03, try `ticker + "Q"` (OTC continuation, e.g. LEHMQ, WAMUQ) from yfinance; store dated, sourced, tagged `real_failure` | VM (network) | `failure_paths` table / parquet, coverage count |
| M2b | **FINSABER S&P pickle** (27.3 GB, resumable import): its delisted S&P 500 members as failure donors where 8-K / Layer A says bankruptcy or delisting notice | VM | failures found, by name |
| M2c | **Label our own delisted names** (418-553 in `prices`) by 8-K item: 1.03 / 3.01 -> failure donors | here | donor labels in `universe_cohorts` |
| M3 | **Generator v5**: a synthetic FAILURE copies a real failure's final year (collapse, then the OTC slide) on its own dates, as v4 does for buyouts; literature delisting returns only where no real template exists, tagged | here, built on VM | `donor_failure_final_year_v5` |
| M4 | **Realism test split by exit type**: failures graded separately (AUC per reason), so a buyout pass cannot hide an unrealistic failure | here | `universe_validate.py` per-reason gate |
| M5 | **Permanent fix (paid, owner's call)**: Norgate or FirstRateData delisted prices (~$270/yr) replace most synthetic companies with real ones | owner | — |

*Real-world sources found 2026-09-24 (web search; none reachable from the
cloud session, all to be tried on the VM)*

| source | what it gives | use |
|---|---|---|
| **Florida-UCLA-LoPucki Bankruptcy Research Database** (lopucki.law.ufl.edu) — Cases table, free download | ~1,000+ large public-company bankruptcies since 1979, ~200 fields per case incl. filing date; frozen at the Dec 2022 update | **M2d**: the failure list with exact filing dates, beyond our 8-Ks (which thin out before 2009) — drives the Q-ticker fetch and aligns each real path to its filing day |
| **Yahoo Q tickers** — e.g. LEHKQ (a Lehman trust security) has a Yahoo history page | OTC Pink continuation after a Chapter 11 filing | **M2a** confirmed plausible; coverage unknown until the VM tries |
| Kaggle "Arandkei: Historical Delisted Assets Archive" (updated 2026-03) | daily OHLCV for delisted stocks; contents and licence unverified | **M2e**: inspect on the VM; use only with provenance and the ticker-reuse check |
| HistoricalData.net (23,259 delisted tickers), EODHD, FirstRateData (7,000+ delisted from 2000), Norgate | full delisted histories, paid | **M5** candidates |

*Calibration targets from the literature — M4 checks the synthetic failures against these*

| fact | figure | source |
|---|---|---|
| performance-delisting return, missing in CRSP | -30% (NYSE/AMEX), -55% (NASDAQ) | Beaver, McNichols & Price 2007; Shumway 1997, Shumway & Warther 1999 |
| drift AFTER a Chapter 11 filing, on Pink Sheets | about -28% over the following 12 months (602 filings, 1998-2006) | Coelho & Taffler, "Gambling on the market" / "Bankruptcy sells stocks" |
| BEFORE failure | lower past returns, much higher volatility and beta, lower share prices, small caps | Campbell, Hilscher & Szilagyi 2008, "In Search of Distress Risk" |

So a realistic synthetic failure has three phases, not one delisting-day
drop: a volatile decline into the filing, the delisting return, then a
negative OTC drift afterwards. v4 models only the second.

*Limit stated up front:* even with Q tickers there will be tens to a few
hundred real failure paths against ~3,000 synthetic failures, so each real
template is reused many times; the realism test measures whether that reuse
is detectable.


---

**Stage N — Addendum D: Live Growth & Continuous Improvement** — entered 2026-09-25, **ALL BUILT, complete 2026-10-03** (owner: "add the following items to the roadmap. do not change them just add them in and integrate them faithfully")

Spec verbatim in `ADDENDUM_D_LIVE_GROWTH.md`. It sets its own order (§20) and
its own definition of done (§23); both are reproduced here unchanged. The
columns "exists today" and "gap" are the integration: per §21, an existing
component is improved, never duplicated.

**Standing rules from the spec** (apply to every step below)

- §1 LIVE is not stopped for this phase. A change that can touch live trading
  is isolated, tested, deployed safely, and the live system verified after
  (versioned modules, feature flags, staging or SHADOW where needed).
- §2 / §22 the loop is continuous: live -> observation -> measurement ->
  discovery -> backtest -> robustness -> paper -> eligibility -> ranking ->
  promotion -> live.
- §13 a slot may be CASH; quality is never manufactured to fill five.
- §14 broker state is authoritative; nothing is assumed filled because it was
  requested.
- §18 research -> candidate -> eligibility -> ranking -> live allocation ->
  execution; only the last two can trade. (Already enforced in part:
  `tests/regression/test_freeze_boundary.py`, `eligibility.py` imports neither
  `execution` nor `broker`.)
- §9 / §21 the frozen evolutionary search stays frozen; discovery runs through
  the Phase 13 architecture.

| step | spec | priority (§20) | exists today | gap to build |
|---:|---|---|---|---|
| N1 | §3, §4, §5, §15 | 1 — Live visibility: the real-time **Control Center** — account overview (BROKER / SIMULATED-PAPER / RESEARCH never mixed), five-slot view with "why this strategy is in the slot", live trade feed, system health | `monitor.py --serve` (stdlib web page, read-only DB, port 8787); `build_dashboard.py` (daily static page); tables `slot_assignments`, `slot_trades`, `slot_marks`, `slot_reviews`, `orders`, `signals`, `system_events`, `risk_events`; `slot_trader.py --status` | **built 2026-09-25**: `control_center.py` + `control_center.html`, served by `monitor.py --serve` at `/` (lab view moved to `/lab`), kept up by cron (`services.sh`); `trader_runs` heartbeat table written by `slot_trader.py`. Also covers N3/N4 views (leaderboard, next possible replacements under `slots.plan()`'s own rules, assignment history) |
| N2 | §14 | 2 — Live reliability: verify every execution and reconciliation path in the §14 list | `risk_engine.py`, `killswitch.py`, `execution.py` (idempotent `signal_id`), `robinhood_live.LiveBroker` (review -> place -> confirm, ref_id), per-run reconciliation in `slot_trader.py`, 67 test files | **built 2026-09-25**: `tests/regression/test_live_paths.py` — stale quote, quote outside hours, partial fill recorded at filled qty, rejected buy writes no OPEN, failed stop sell keeps the position |
| N3 | §6 | 3 — Strategy leaderboard: every eligible strategy, status, scores, evidence age, current slot | `ranking.py` (single ranking), `scoreboard.py`, `leagues.py`, `league_standings` | leaderboard view in the Control Center with lifecycle status (LIVE / PAPER / PROMISING / BACKTEST) and movement since the previous ranking **built 2026-09-27**: `journal.py` daily ranking snapshots + movement; Control Center leaderboard movement |
| N4 | §7, §8 | 4 — Replacement visibility + strategy journal | `slots.py` replacement engine, `slot_assignments` / `slot_reviews`, `strategy_decisions`, `league_state` (append-only), `strategy_objects.py` | "NEXT POSSIBLE REPLACEMENTS" table; a replacement record with old/new strategy, reason, old/new performance, time, account effect; a per-strategy journal view assembled from the append-only logs (nothing deleted) **built 2026-09-27**: per-strategy journal (registration, states, decisions, slots, trades, paper, rank history), searchable in the Control Center |
| N5 | §12 | 5 — Strategy health / decay: HEALTHY / WATCH / DEGRADING / FAILED | `degradation.py` (backtest -> forward per-trade), `signal_decay.py` | **built 2026-09-25**: `strategy_health.py` (daily.sh [9j]) — HEALTHY / WATCH / DEGRADING / FAILED vs each strategy's own backtest; Control Center panel 09-26 |
| N6 | §11 | 6 — Live -> research feedback: predicted vs actual, slippage, delay, exit reason, regime | `orders` / `slot_trades` (fills), `costs.py` (modelled cost), `regimes.py` | **built 2026-09-26**: `live_feedback.py` — same-mode order join, slippage vs the 15-min mark; branch `n6/decision-quote` (stores the decision quote on `orders`) awaits the owner's merge |
| N7 | §9, §10 | 7 — Continuous discovery targeted at measured weaknesses | `discovery.py`, `factory_pipeline.py` (in `daily.sh` [9c]-[9h]), `research_queue.py`, `exit_sweep.py` | **built 2026-10-03**: `weak_spots()` in `discovery.py` — four signals: near misses (funnel), weakening slot holder (N5 health), high stop-exit rate (N6 live), high entry slippage (N6 orders); `--weaknesses` CLI flag; 13 regression tests |
| N8 | §19 | 8 — Stages K, L, M continue in parallel | Stages K / L / M above | **K, L (L1-L3), M built 2026-09-25/26**; K7 and L4 are the owner's |
| N9 | §17 | 9 — Scaling: TOTAL_CAPITAL, NUMBER_OF_SLOTS, CAPITAL_PER_SLOT, MAX_POSITION_SIZE, MAX_DAILY_LOSS, MAX_STRATEGY_LOSS, MAX_DRAWDOWN | `config.yaml` `slots:` (count, capital per slot), `config/risk.yaml` limits | every §17 key in config, read by the engine; today's ~$100 / five-slot values kept **built 2026-09-27**: `books.py` stock and options books (config capital.stocks_usd, options.live), checked daily [4b] |
| N10 | §16 | (spans 1-7) Daily autonomous operating loop + end-of-day report (ACCOUNT ... NEXT ACTIONS) | cron: `daily.sh` 07:00 UTC, slot trader every 5 min, `lab_watchdog.sh`; `fund_report.py`, `factory_report.py` | **built 2026-09-26**: `eod_report.py --send` (cron 21:10 UTC weekdays) + `telegram_bot.py` (owner-only /status /positions /health /report, confirmed /kill /resume; no order commands; cron every minute) |
| N11 | owner, 2026-09-26 | Pacific time for the owner: every time the owner reads (Telegram alerts and bot, EOD report, Control Center, roadmap/tracker pages, `slot_trader --status`) shown in America/Los_Angeles (PST/PDT, follows daylight saving) | `notify.py`, `eod_report.py`, `telegram_bot.py`, `control_center.py`; timestamps stored in UTC | one `timefmt.local()` helper; storage, logs and cron stay UTC (unambiguous, and Ubuntu cron has no per-line timezone); a test that a stored UTC time renders as PT across the DST change **built 2026-09-27**: `timefmt.py`; EOD report, Telegram bot and Control Center show Pacific |
| N12 | owner, 2026-09-26 | Every strategy idea paper-tracked, judged or not | `paper_all.py`, daily.sh [9d2] | **built 2026-09-26**: 271 untracked strategies (229 discovered, 42 rejected) enrolled with no lifecycle change; first step Monday 07:00 UTC. Fixed 2026-09-27: small_cap (market cap projected), rd_intensity (rd_to_assets), capm_alpha (risk_metrics.alpha -> alpha_252), short_interest (FINRA Reg SHO daily short volume, 2010 on, `short_volume.py`, daily.sh [3d3]) — all read columns the shared loader attaches; earnings surprise is stale until the SEC's 2026Q3 statement file (daily_sue ends 2026-09-01) |

**Definition of done (§23), tracked item by item**

| # | criterion | state |
|---:|---|---|
| 1 | Open a dashboard and see Stockbot2000 operating live | **done** — `http://localhost:8787` |
| 2 | See all five strategy slots | **done** |
| 3 | See every live position | **done** |
| 4 | See live P&L | **done** — gross, estimated costs, net; equity-based today / cumulative |
| 5 | See stops and exits | **done** — stop, take-profit, max hold, monitor verdict |
| 6 | See the live event stream | **done** — signals, orders, fills, risk rejections, slot changes, monitor, halts |
| 7 | See the complete strategy leaderboard | **done** |
| 8 | See potential replacement strategies | **done** — with what blocks each |
| 9 | See why a strategy was promoted or replaced | **done** — assignment reason + evidence at the time; per-strategy journal (N4, 09-27) |
| 10 | See research activity occurring in the background | **done 09-27** — factory decisions, pipeline states, Knowledge Factory activity by source type, the Stage T funnel with failure reasons and near misses |
| 11 | New strategies move through the pipeline without manual intervention | **done 09-27** — templates, recycles, knowledge reproductions and variants queued by discovery.py and tested by the factory pipeline daily (budget 12/day); Lab survivors and every idea paper-tracked daily |
| 12 | Live performance feeds back into strategy evaluation | **done 09-27** — `ranking.py` pools each strategy's closed LIVE slot trades with its paper record per trade (`live_per_trade`); `live_feedback.py` (N6) records expected vs actual per fill |
| 13 | Strategy degradation detected automatically | **done** — `strategy_health.py` daily [9j] (N5): HEALTHY / WATCH / DEGRADING / FAILED against each strategy's own backtest; weakening slot holders now also steer discovery (N7) |
| 14 | Qualified strategies automatically replace weaker live ones | partly — `slots.py` controlled replacement |
| 15 | Restart and reconcile safely | **done** — ledger recovery + per-run reconciliation; the five §14 live paths pinned by `tests/regression/test_live_paths.py` (N2) |
| 16 | Live trading isolated from research code | **done** — freeze-boundary and eligibility import tests; research registers strategies only, the slot path alone trades |
| 17 | K, L and M continue progressing | **done** — K1-K6, L1-L3, M (v5c) built; K7, L4, M7 are owner decisions |
| 18 | Operates without manually starting each research/trading cycle | **done 09-27** — cron runs trading, the daily research job (factory, knowledge cycle, composite, insider, minute bars, funnel) and the Control Center; only the frozen evolutionary search waits for the owner, by design |

**End-of-session report format (§24)**: IMPLEMENTED, FILES/MODULES CHANGED,
DATABASE/SCHEMA CHANGES, LIVE COMPONENTS AFFECTED, TESTS RUN, LIVE TESTS RUN,
CURRENT SYSTEM STATUS, CURRENT LIVE STRATEGIES, CURRENT RANKING, NEW RESEARCH
ACTIVITY, BLOCKERS, NEXT AUTOMATIC JOBS, STARTUP/DEPLOYMENT COMMANDS.

---

**Stage O — Addendum E: Knowledge Strategy Factory** — entered 2026-09-25, **BUILDING: O1-O2 done, O3/O4 first pass done (2026-09-25)** (owner: "add this to the roadmap"; build started on the owner's sources: Papers With Backtest, QuantConnect Strategy Library, StockSharp)

Spec verbatim in `ADDENDUM_E_KNOWLEDGE_FACTORY.md`. It titles itself "Stage N";
that letter is Addendum D, so this is Stage O and the spec's steps N1–N13
(§25) are O1–O13 here, one to one, in the spec's own order. Definition of done
is §27 (18 items).

**What already exists — Stage O extends it, never duplicates it (§26: reuse,
no second library, no second backtester, no second promotion system)**

| existing | holds today | Stage O use |
|---|---|---|
| `strategy_library` (Phase 8) | 40 entries: author, source, publication, original hypothesis / universe / period / metrics, required data, interpretation, **known_biases and limitations required**, faithfulness, validation status | the Knowledge Library's core; §2 schema is a superset — missing fields added, nothing renamed |
| `library_meta` | exact rules, entry/exit, sizing, risk, URL, publication date, replication status | §2 rule fields |
| `library_strategy_link` | 254 source entry -> tested strategy links | §2 "never lose the connection" |
| `strategy_library.NOT_FAITHFUL` / status INCONCLUSIVE | an encoding that deviates from the source cannot REFUTE the source | §7-8 ASSUMPTION_REQUIRED / SOURCE_DERIVED_VARIANT, §10 SOURCE_REPRODUCTION |
| `research_queue` (508), `library_bridge.py`, `discovery.py` | queue, priority, budgets, failure log, recycling | §16 prioritisation, O13 continuous ingestion |
| `strategy_factory.py` | 40 families as fixed small template grids | §10B controlled variants (bounded, declared) |
| `league_strategies` | `parent_key`, `ancestry`, `source_kind`, `source_ref`, immutable versions | §14 GENERATION_METHOD, §15 parentage (first used 09-25 by `exit_adopt.py`) |
| `trial_ledger` (append-only), `experiment_registry` (pre-registration, spec hash) | cumulative trials 1.05M+, registered hypotheses | §11-12 multiple-testing controls |
| `factory.py` governance + `search.mode: FROZEN` + `test_freeze_boundary.py` | evolutionary search frozen; template output cannot reach `evolve.py` | §12 and §23: mutation (O12) goes through the governed path, never by unfreezing |
| `factory_pipeline.py` -> paper -> `ranking.py` -> `slots.py` | the one pipeline and the one allocator | §17 integration, §27.13 |
| `simulator.py`, `costs.py`, `survivorship_backtest.py`, `pit_facts.py` | next-open fills, costs, gap stops, dead companies, point-in-time fundamentals | §18 — used as is |
| Stage L (Open Source Asset Pricing 212 signals, Global Factor Data 153 factors) | planned import | §6 seed set, Tier 1 |
| Control Center (`control_center.py`, N1) | live dashboard | §20 Knowledge Factory section |

| step | spec | what to build |
|---:|---|---|
| O1 | N1 schema | extend `strategy_library` / `library_meta` to the §2 schema; `source_type` (§3 list incl. HYBRID), `generation_method` (§14), `machine_translatable`, `source_confidence`; parents table for HYBRID (many parents) |
| O2 | N2 ingestion | importer interface (file / URL / structured repo) writing library entries with provenance; credentialed sources get the interface only (§26) |
| O3 | N3 normalization | library entry -> strategy object (`strategy_objects` / genome) |
| O4 | N4 translation + ambiguity | original rule, translated rule, assumptions, ambiguities stored per translation; ASSUMPTION_REQUIRED; NON_MACHINE_TESTABLE kept, never invented (§5, §7-8) |
| O5 | N5 genome | §9 genome fields mapped onto the existing genome + stop plan (take-profit, trailing, time, regime) |
| O6 | N6 reproduction | SOURCE_REPRODUCTION through the existing backtester; source claim and Stockbot result stored apart (§19) |
| O7 | N7 controlled variants | bounded, declared variant sets linked to the reproduction (`strategy_factory` grids) |
| O8 | N8 provenance / multiple testing | per source hypothesis: variants, descendants, tests, selection events, holdout use (§11-12); results discounted by the count |
| O9 | N9 dashboard | KNOWLEDGE FACTORY section in the Control Center (§20); outcomes by source type, not ranked as "best" (§13) |
| O10 | N10 seed library | Tier 1 first: Stage L datasets, published factor definitions, open-source strategy collections; the §21 families at minimum |
| O11 | N11 pipeline integration | every candidate through `factory_pipeline` -> paper -> `ranking.py` -> slots; no second promotion path |
| O12 | N12 hybrid / mutation | successful concepts as inputs to machine discovery via the governed factory path, ancestry kept (§23); the freeze is not lifted by code |
| O13 | N13 continuous ingestion | new sources added without redesign; daily.sh stage |

**One conflict stated, not resolved here:** §23 (knowledge -> mutation) and §12
("do NOT bypass the existing frozen-search policy") meet at `evolve.py`, which
is frozen and cannot unfreeze itself. O12 is therefore built on the governed
`factory.py` path (registered experiment, declared budget, ancestry); running
`evolve.py` on a knowledge seed population stays a human edit to
`search.mode`, as the freeze requires.

**Stage O progress, 2026-09-25** (`knowledge_library.py`, `knowledge_translate.py`)

| step | state | result |
|---|---|---|
| O1 schema | done | `knowledge_entries` (§2 fields + data_available / factory_family / translation_state), `knowledge_parents`, `knowledge_links` |
| O2 ingestion | done | 3,987 hypotheses: Papers With Backtest catalogue 3,803 (titles only — its 5,000+ coded library is paid), its 60 free coded strategies, QuantConnect Strategy Library 84 (Apache-2.0), the 40 curated entries. StockSharp's collection is proprietary (all rights reserved) — not ingested |
| O3/O4 first pass | done | of 144 with rule descriptions: 69 not testable on our data, 55 linked to existing families as SOURCE_DERIVED_VARIANT (457 links), 20 need new templates |
| templates | done 2026-09-26 | `factory_families_o.py` — 10 families (calendar via `trading_calendar.py`, exact to SPY's 8,237 sessions; size; 12-month cycle; R&D; ROA; short interest; liquidity; pairs); explicit mappings leave 0 NEEDS_TEMPLATE |
| O9 | done 2026-09-26 | Knowledge Factory panel in the Control Center (`control_center_extra.py`) |
| O-pol | planned, LOW priority (owner, 2026-09-26) | Politician trades (Quiver-style congressional disclosures) as a knowledge hypothesis: source = Robinhood MCP `get_politician_trades`; point-in-time on the DISCLOSURE date, never the trade date (up to 45 days later under the STOCK Act); published evidence is weak since the 2012 STOCK Act, so it enters as HYPOTHESIS and must pass the same backtest -> paper -> ranking path. First check how much history the tool returns |
| O-ins | planned (owner, 2026-09-27) | Insider buying from SEC Form 4 (free, EDGAR — the same source as our 10-K/8-K data): open-market purchases by officers and directors, 'opportunistic' buyers first (Cohen, Malloy & Pomorski 2012, JF); point-in-time on the filing's acceptance time. Chosen over paid connectors (QuiverQuant) seen in a post: same data, free, and it runs inside the daily job |
| O-ins | **built 2026-09-27** | `insider.py` (DeepSeek TASK-049 + fixes): SEC Form 3/4/5 data sets 2006q1-2026q2, 4.4M transactions, 1.27M purchases; point in time from the first session after the filing date; opportunistic vs routine (Cohen, Malloy & Pomorski); panel columns insider_buy_usd_90 / insider_buyers_90 / opp_buyers_90; family `insider_buying`; daily [3d4]. **Limit:** the SEC publishes these quarterly, so the live signal lags up to ~3 months; a daily EDGAR Form 4 feed would close it (next) |
| O-pol | **data-limited 2026-09-27** | Robinhood's `get_politician_trades` (Tip Ranks) returns ~8 months per ticker, one ticker per call: no backtestable history. Needs a bulk historical source of STOCK Act disclosures before it can be tested |
| rev 2 N1-N12 | **built 2026-09-27** | `strategy_provenance` (every league strategy: source type, origin kind, entry, lineage, parent, mutation), `knowledge_lineage` (ORIGINAL/REPLICATION, INDEPENDENT/DERIVATIVE; owner rulings via `mark_independent`), `knowledge_reproductions` (source/stockbot/data/implementation versions), `knowledge_translations` (fields with unspecified/unknown/requires_interpretation, labelled genome, assumptions, ambiguities, a verification pass), declared controlled variants after a passed reproduction (9 kinds), `knowledge_lineage_stats` (multiple-testing ledger), source-type report, daily [9c2]. First run: 144 rule-bearing entries translated (20 yes, 23 need interpretation, 101 not testable here), 37 reproductions queued; titles in batches of 400 |
| next | — | titles (3,803) through the daily cycle; daily EDGAR Form 4 feed; live stop plan for stop_pct_col |

Source statistics worth keeping (Papers With Backtest's own replication record,
4,843 papers): median Sharpe 0.37, 48% clear t = 1.96 — most published results
do not survive being coded, which is why every import enters as a hypothesis.
