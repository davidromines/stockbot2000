# Team review — 2026-12-16

Owner's request: the seven specialist agents (`.claude/agents/`) review the whole project — how it works, what has been
built, its goal of making money — and each recommends how to make it better and more likely to make money.

**How it was done.** Seven read-only reviewers (financial analyst, investment researcher, reality checker,
test-results analyzer, code reviewer, data engineer, database optimizer), each given the same project brief, each
reading the code, docs, reports and the database (read-only) for themselves. None could change a file, the database or
place an order. Claude merged their reports below and re-checked the headline claims directly (marked ✔).

## Status 2026-12-17 (owner: "do all of this")

| item | state |
|---|---|
| P1.1 stop sales pass the automatic kill switches; halt alerts | **built, live** (`execution._exit_may_pass`, `_alert_halt`; drawdown HALT alert) |
| P1.2 exchange calendar (holidays, 13:00 early closes) | **built, live** (`trading_calendar.session_close`, `quotes.market_open`) |
| P1.3 lock on the trader cron lines | **built, live** (per-mode `flock`, crontab reinstalled 12-17 04:00 UTC) |
| P1.4 split repair | **built, run**: top-up replaces a re-adjusted history whole; 1,322 tickers restated 12-17 (SNDK, EMBJ, ...); SUPN flagged; splits table; market caps undo later splits; splits Yahoo left unadjusted are adjusted here |
| P1.5 orders never lost or stuck | **built, live** (SUBMITTING first, no-id = UNKNOWN + lookup, CDNS cancelled at the next LIVE pass, exit sales retried up to 3x) |
| P1.6 stale data blocks new entries | **built, live** (`freshness.gate_entries`, 95% coverage of the 300 most-traded tickers; stale closes not used for exits) |
| P1.7 basket sizing capital / k | **built, live** |
| P1.8 stop-plan edge cases, P1.10 drawdown net of deposits | not in the 12-17 list; open |
| P1.9 nightly off-machine backup | **built**: `backup.py --push` in daily [10/10] from 12-17; + delisted prices, market caps, freshness log |
| P2.1 honest record | **built, shadow** (`profit_rotation.honest`, table `rotation_honest`): 0 qualify on 12-17 |
| P2.2 live replicas | **built**: opened by the nightly rotation from 12-17 (family `replica`) |
| P2.3 sealed window for the holders | `sealed_holders_v1` COMPLETE: **0 of 5 pass** (all net positive, t 0.10-1.38) |
| P3.1 slot 1 cash instead of PSQ | `ghm_cash_v1` **PASS** (report `reports/ghm_cash_2026-12-17.md`); live switch is the owner's call |
| P3.2 published-factor basket | `published_basket_v1` v2 **PASS** (+18.5% vs +14.4%/yr 2010-22; +18.4% vs +16.6% 2023+, second look); v1 FAIL was a backtest bug |

## Bottom line

1. **No strategy shows an edge once open positions are counted.** The nightly profit rotation judges strategies on
   closed paper trades only (✔ `profit_rotation.py:47-49`). The take-profit rules close winners fast and keep losers
   open, so the record looks good and isn't. Three reviewers replayed the rotation rule forward with open positions
   valued at the latest close: **−0.84% per trade** (test-results analyzer), **−1.16% to +0.53%** (reality checker),
   **about zero** (financial analyst). Claude's own 12-08 report ("what is profitable") has the same flaw.
2. **Several defects can lose real money now** — the worst: an automatic kill switch blocks stop-loss sales (✔
   `execution.py:244-253`), and stock splits have corrupted stored prices, which set wrong stops and fake buy signals
   (✔ SNDK $1,568.87 → $200.08 on 08-20; EMBJ $78.73 → $18.90 on 11-17, never adjusted).
3. **The account is $71.96 (12-15 close), 20.3% below its $90.25 peak** (✔). The owner's 20% rule refuses new buys from
   today's open until it is back above $72.20; stops and exits still work.

## Decide now (owner)

| # | Decision | Reviewers' view |
|---|---|---|
| D1 | The 20% pause is in force. Keep it, or re-base the peak to the 12-08 restart ($74.90; brake at ~$59.90)? | Reality checker: keep it, it is your pre-set rule and the evidence says no edge. Financial analyst: either is defensible; nearly all the drawdown came from setups now retired. |
| D2 | Slot 5's live EMBJ position carries a stop at $9.50 (−52%) because its stored ATR is inflated ~4x by the unadjusted split. | The real stop would be ~−12%. Fix the data (P1.4), then the stop recomputes; or decide to close it. |
| D3 | Funding: do not raise it on the Friday reports. | All four money reviewers: a 4-day or 1-week result is noise (daily swing ~$1.12); fund only on a pre-registered test (P2.4). |

## P1 — Fix what can lose real money (code and data)

| # | Fix | Evidence | Effort |
|---|---|---|---|
| 1 | **Let stop and exit SELLs pass the automatic kill switches** (daily loss 15%, drawdown 35%, failed reconciliation, error streak); keep the manual file switch; alert on every halted order and at the 35% tier. | ✔ `execution.py:244-253` refuses every order except a `:EMERGENCY` close when any switch trips, so a crash day or a reconciliation failure freezes the book without stops. Not triggered yet. | S |
| 2 | **Exchange calendar for holidays and early closes in the slot trader.** Next early close: Thu 12-24. | ✔ `quotes.market_open` knows weekdays 09:30-16:00 only; on 11-27 orders went out after the 13:00 close and filled the next session (code reviewer). | S, before 12-24 |
| 3 | **`flock` on the LIVE (and SIMULATION/SHADOW) trader cron lines.** | ✔ `services.sh:34` has none; entry passes take ~90 s and can stall longer; two overlapping runs can spend one slot's budget twice. | S |
| 4 | **Detect and repair stock splits in the stored prices;** rebuild features for those tickers; block entries on a flagged ticker; fix market caps that mix adjusted prices with unadjusted share counts. | ✔ SNDK, EMBJ; 92 common stocks with clean-ratio jumps since June (data engineer). EMBJ's fake crash held RSI at 15-20 for 4 weeks → 57 paper buys and one live buy; market caps swing 10-30x (SNDK $260.9B → $20.7B). `storage.flag_price_anomalies` has no caller. | M |
| 5 | **Never lose or freeze an order:** record SUBMITTING + ref_id before placing; treat no-id responses and dropped sessions as UNKNOWN and resolve them from the day's Robinhood orders; retry a FAILED/REJECTED exit up to 3 times a session. | CDNS buy stuck SUBMITTED with no broker id since 12-04 (code reviewer, verified in `orders`); one transient error on a stop sale leaves it unprotected all day. | M |
| 6 | **Make stale data block new entries:** fail the top-up when partial; a ready marker that the trader requires before buying; an age check on the daily close used for exits. | Freshness failures do not stop the run (`daily.sh` `run()`); `slot_trader._last_close` has no age check; on 11-18 the top-up crashed on its last batch. | S |
| 7 | **Basket sizing: give each name capital ÷ 4,** not the whole remaining budget. | Slot 3 put 100% of $12.50 into IONS; EMBJ and CRCL got "100%" of their remainders (reality checker, `slot_trades`). | S |
| 8 | **Stop-plan edge cases:** the emergency floor is wrong for a trailing stop above entry (sells a winner); an override above the 10x cap invalidates the plan and sells (e.g. slot 1 at 12x). | `slot_trader.py:756`, `stop_plans.py:47` (code reviewer). | S |
| 9 | **Push the off-machine backup nightly;** add delisted-ticker prices, listings snapshots, `market_cap_quotes`, `freshness_log`. | Last pushed 12-07; prices for 463 delisted tickers (753k rows) exist only on this VM and yfinance no longer serves them (data engineer). | S |
| 10 | **Measure drawdown and daily loss net of deposits/withdrawals.** | `robinhood_live.py:197-221`: withdrawing ~$11 would cross 35% (code reviewer). | M |

## P2 — Measure honestly (the "does it make money" question)

1. **Qualify strategies on marked-to-market equity** (open positions at the last close; `paper_equity` has it), with a
   multiple-testing bar sized for ~2,600 candidates, ≥ 20 independent entry dates, and a diversity cap (skip a candidate
   correlated > 0.7 with a holder). Today's holders: slots 2 and 5 correlate 0.91 and share 61 tickers; 4 of 5 carry the
   seed constant `rsi_14 < 40`. Likely result: few or no qualifiers — the honest answer. Run it as a dry run for a week.
   Also fix the same closed-only bias in `risk_sweep.forward`/`forward_wide`, `live_attribution` and the 12-08 report.
2. **Make live trade what paper tested.** Only 14 of 24 live Lab buys were names the paper fund bought that day: paper
   funds hold 10-22 names, live slots hold 4 and skip names another slot owns. Paper-trade each candidate as a
   live-replica fund (4 names, $12.50, the same exits) and qualify on that record.
3. **Open the sealed 2023-present window once** for the five holders and the top qualifiers: ~930 unseen sessions
   instead of 11 weeks. No holder has ever been tested on it (`holdout_results`, `promotions`: zero sealed evaluations).
4. **Register the rotation rule as one experiment and a funding rule before deciding.** With a per-trade spread of
   3.4-11.3%, showing +1% per trade at t ≈ 2 needs ~200-300 trades on 40+ entry dates; live made 24 buys before the pause.
   Write down: the measure (marked-to-market), the sample, a loss limit per slot, a review date.

## P3 — Strategy changes worth testing (register each before running)

| # | Idea | Evidence | Who |
|---|---|---|---|
| 1 | **Slot 1: GHM with cash instead of PSQ** in the down state. | PSQ averaged −0.72% / −1.95% a month in the down-state months; QQQ-or-cash compounds 14.6% / 15.0% a year vs 13.7% / 12.4% for QQQ-or-PSQ (17 down months: thin). Plain QQQ also beat GHM in both periods; GHM's value is the smaller drawdown. | Investment researcher, reality checker |
| 2 | **A low-turnover published-factor basket** (free-cash-flow yield, earnings yield, F-score, 12-1 momentum; monthly; 8-10 fractional names) as an alternative slot holder, judged on 2010-2022 plus the sealed window. | Post-publication long-short evidence in our JKP import: fcf_me +0.52%/month (t 4.4) ew, +0.27% (t 2.7) vw; on our data a 60-day FCF-yield basket +0.93%/trade (t 1.8) 2010-19, +3.74% (t 2.3) 2020-22. Bear case: these families lost on paper in the last 10 weeks. | Investment researcher |
| 3 | **When a holder is released, let its positions exit under their own rules** instead of selling at the next pass. | Forced exits averaged −2.23% in October; most stopped trades later recovered (12-11 study). ~$1-1.5/month drag (estimate). | Financial analyst |
| 4 | **More capital to slot 1** (e.g. $25, Lab slots ~$9.40). Owner's call. | Slot 1 is the only slot with long-history evidence; the Lab slots have ~zero after selection. A 43% fall would cost ~$10.75 on $25. | Financial analyst |
| 5 | **Idle Lab-slot cash into QQQ when GHM says "up".** More market exposure; would have lost money Oct-Dec. | Lab holders are invested 36-41% of the time. | Investment researcher |
| 6 | **Keep the market-timing dial in its shadow test** until it decides (~April 2027). | Correlation 0.355, t 6.45 over 3,742 dates — unusually strong, so verify before acting. | Investment researcher |

## P4 — Speed and reliability (daily run, database)

1. **Live entry pass ~90 s → under 10 s:** each pass rebuilds 420 days of the universe and runs an unbounded
   `MAX(date) FROM prices` (full scan); write the frame once a day and have the trader read it.
2. **Run the money-critical stages first:** prices → features → fundamentals → paper step → restatement → profit rotation
   → backup, then research. On 12-14 the rotation finished at 10:10 UTC behind 91 minutes of option-chain downloads. Have
   `outage_check` run the critical path after an outage.
3. **Alert when the trader stops reporting** (no LIVE `trader_runs` row for 15 minutes in market hours) and when a lock
   fails; one connection helper with a ≥ 60 s busy timeout; `options_data.vol_date` holds a write lock across network calls.
4. Bounded queries: `load_latest_features` (date bound, 0.019 s vs a full 8 GB scan), `load_exit_prices` (by ticker),
   per-ticker lookups in the features stage, an index `prices(date)` (test plans on a copy first), weekly `ANALYZE`.
   Factory pipeline: run all backtests on one panel, then all validations (~22 panel loads → 2).
5. Option chains: fetch in parallel with a time limit; retry empty fetches for 5 sessions (434 of 3,127 empty in October).
6. Hygiene: run the test suite nightly with an alert; close `intraday_runner_v0_prospective` (decided 12-12) and the
   never-finishing `value_score`; SHADOW and LIVE should run the same basket code; snapshot the dataset each day so
   research is reproducible.

## Do not do

- Tighten stops or run more stop-width studies (three registered studies agree; more would overfit).
- Revive the stock Runner, options, PEAD/SUE, short-term reversal or crypto (all failed registered tests or decayed
  after publication).
- Unfreeze the search: more candidates only raise the luck bar in P2.1.
- Lift the 20% pause to win money back, or switch slot 1 back to the old rule after one week (3-4 sessions is noise).
- Enforce the shadow capital gate as written: its C6 check fails 2,270 of 2,296 strategies.

## What the reviewers say is well built

Order ids derived from the decision with idempotent ref_ids and "UNKNOWN is never resent"; exits sized from held
shares; reconciliation with the in-flight window and confirmed split handling; next-open fills and the paper
restatement; the locked experiment registry and append-only trial counter; freshness measured against the source;
`backup.py` verifying its own output; core tables keyed WITHOUT ROWID on (ticker, date); WAL with no bloat.

## Suggested order

1. **Before 12-24 (outside market hours):** P1.1-P1.3, P1.6-P1.9 (all small), then P1.4 split repair and P1.5 orders.
2. **Next:** P2.1 as a one-week dry run beside the live rotation; P2.3 sealed test of the holders; P2.4 registration.
3. **Then:** P3.1 and P3.2 as registered tests; P4.1-P4.3.
