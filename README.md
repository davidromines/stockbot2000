# Stockbot2000

An automated trading system for a very small account. It scores US stocks and funds every night, tests trading
strategies against more than 20 years of prices, follows them on paper, and trades the best ones through Robinhood. It
looks for new strategies all day: from papers and books, and by combining the parts of old ones.

**No strategy here has a demonstrated edge, and no figure is a forecast.** A search over many strategies always finds
some that look excellent by luck. Most of this code exists to catch them.

| Read | For |
|---|---|
| `CLAUDE.md` | the current state, the owner's controls and the rules learned the hard way |
| `docs/ROADMAP_INTEGRATION.md` | the roadmap, one row per stage |
| `docs/REFERENCE.md` | every module and database table |
| `docs/FINDINGS.md` | results, and the bugs that changed numbers |
| `docs/HISTORY.md` | dated build records, newest first |
| `docs/CODE_REVIEW.md` | the code review and what has been merged, sped up or retired |

## How it runs

```
07:00 UTC, weekdays   daily.sh          prices, features, paper funds, ranking, slot decisions, backup (about 75 min)
market hours, 5 min   slot_trader.py    buys at 10:00 ET, watches stops, sells
every 15 minutes      research_loop.py  reads papers, makes and tests new strategies (not in market hours or during daily.sh)
every minute          monitor.py        the control page on port 8787
                      telegram_bot.py   the owner's commands (/status, /kill, /resume, ...)
                      outage_check.py   one message after a server outage
6 AM Pacific          pnl_report.py     the daily P&L message; the weekly one on Saturday
```

`./services.sh --install` adds the cron lines and `--status` shows them. The trader runs in simulation until
`execution_mode: LIVE` is set in `config/risk.yaml`, which is the account owner's step.

`daily.sh` runs each stage on its own, so one failure does not stop the rest, and any stage can be run again by hand.

| Stages | What they do |
|---|---|
| 1 | who is listed today. A missed day loses that day's delistings for good, so it runs first |
| 2, 3 | new prices, the 20 indicators, SEC filings and fundamentals, short volume, insider and House trades, minute bars |
| 4 | the freshness gate: the run is reported as failed if a table is behind |
| 3g to 3j, 4a, 4b | analog and composite scores, the market regime (shadow), capital books |
| 5 to 8 | every paper fund moves one day; tomorrow's slots are chosen (`profit_rotation.py`) |
| 9 | accounting, strategy ranking, dead-company backtests, correlations, health, stress gate, shadow records |
| 10, 11 | backup to `backups/` and GitHub; options research |

## Data

`data/market_data.db` (SQLite, about 23 GB, not in git) holds the daily prices of about 13,700 US stocks and funds, the
indicators, SEC fundamentals, delistings, every paper record and the trade ledger. `storage.py` owns the price and
feature tables. What cannot be downloaded again is exported to `backups/` every night.

- **Prices come from Yahoo**, adjusted for splits and dividends. It does not serve companies that no longer trade, so
  backtests add synthetic dead companies (`universe_loader.load_backtest_data`, `data/universe/`).
- **The loader is resumable.** Kill it and run it again; progress is kept per ticker.
- Which tickers are loaded: `config.yaml`, `universe.source` (`all_us` in production, `sp500` is an 18-name smoke test).

```bash
python universe.py --record          # who is listed today
python backfill.py --limit 20        # try the loader on 20 tickers first
nohup python backfill.py &           # the full history: hours
python backfill.py --status          # progress, any time
python backfill.py --top-up          # what the daily run does
```

## Setup

```bash
cd ~/stockbot2000
python3.12 -m venv venv              # not python3: the system Python is 3.14
./venv/bin/pip install -r requirements.txt
./venv/bin/python universe.py --record
./venv/bin/python backfill.py
./venv/bin/python features.py
./services.sh --install
./venv/bin/python robinhood_mcp.py --login     # the account owner, only for live trading
```

- Tests: `./run_tests.sh`.
- Heavy jobs: `./run_bounded.sh <command>` (6 GB cap; over it the job dies alone).
- Every change is one commit, with this file updated in the same commit when setup, usage, schema or the daily run
  change (`GIT_WORKFLOW.md`).

## Risk rules

Settings live in `config/risk.yaml`; today's values are in `CLAUDE.md`.

- The account is small on purpose: what is in it is the most that can be lost.
- Ten slots, each a share of the account. The best strategies on the contender list hold them, and money one cannot spend
  goes to the next.
- Every order passes the central risk engine: kill switch, order and position size, minimum price and trading volume,
  daily loss and drawdown limits. New purchases also stop at the account's beta cap.
- Stops cannot rest at the broker (dollar orders are market orders in regular hours), so the trader watches them. A gap
  through a stop overnight is not protected against.
- `touch data/KILL_SWITCH` stops everything and sells; delete the file to resume.

## Reports

| Script | What it makes |
|---|---|
| `contenders.py [--write \| --audit]` | The list the live slots are filled from: every strategy that made money on each period it was measured on and has a stop and an exit limit, best first. `--audit` names those without a stop or limit |
| `how_it_earns.py [--run \| --write]` | How each contender makes its money: win rate, size of wins and losses, time held, how trades end, years, kind of market, what each condition adds |
| `ai_calls.py [--cases \| --record FILE \| --report]` | Claude's BUY or WAIT on the buys the slots propose, made before the open and scored on paper; no order reads it |
| `claude_research.py [--brief \| --add FILE \| --log TOPIC]` | The daily Claude research job's brief, and the checked way its new strategies come in |
| `catalogue.py [--check \| --write]` | Every known kind of trading strategy, what covers it here and what is still to be built |
| `combine.py --run \| --report` | New strategies made from the parts of old ones and random ideas |
| `etf_rules.py --run \| --report` | 104 published rules on exchange-traded funds, 2 on new listings, 3 on closed-end funds below the value of what they own, 6 on index changes, 4 on the Dow, 9 on what funds pay out |
| `fund_navs.py --pull \| --daily` | what closed-end funds own per share, from Yahoo since 1999; pulled once, then nightly |
| `index_members.py --daily` | who joined and left the S&P 500, 400 and 600 and the Nasdaq-100, from Wikipedia; nightly, read by six of the rules |
| `market_breadth.py --build [--all]` | stocks rising, falling, at new highs and lows each day; nightly, read by five of those rules |
| `industry_cols.py --build [--all]` | each industry's return, breadth of its large stocks and the gap between cheap and dear stocks; nightly |
| `event_cols.py --load \| --daily --days N` | 13D filings and spin-off registrations from EDGAR, and split days; nightly |
| `filing_events.py --load ZIP \| --daily --days N` | 8-K items, late notices, share sales, tender offers, takeovers and proxy contests of every company, from the SEC; nightly |
| `run_model.py --build \| --score \| --report` | big runs: every stock's odds of a 20% rise and of a 20% fall in 20 sessions, one model a year; nightly |
| `deep_model.py --build \| --score \| --report` | deep learning on prices: neural networks that read only a stock's own past returns, trained a year at a time; nightly |
| `dividend_cols.py --pull [--funds]` | cash dividends since 1995 from Yahoo, of stocks or of the funds the rules read, once and resumable; the nightly price top-up adds the new ones |
| `guru_cols.py --load \| --daily --days N` | what famous investors hold, from their quarterly 13F filings; nightly |
| `inst_cols.py --load \| --build \| --daily` | what every large investor holds and which of them have the best record so far, from the SEC's 13F data sets; nightly when a new one is due |
| `wording_cols.py --load \| --daily --days N` | how much each annual report changed its wording from the year before; the load takes hours and resumes; nightly |
| `cot.py --load [--all]` | what hedgers and large speculators hold in 13 futures markets, weekly from the CFTC; nightly |
| `remeasure.py --run \| --reopen \| --report` | Measures strategies again after the data behind their results was corrected; keeps the old results |
| `research_loop.py --run \| --report` | One step of the research that never stops; `--report` shows the last runs. `touch data/STOP_LAB` stops it |
| `pnl_report.py --daily \| --weekly [--day D] [--send]` | The owner's two phone messages: the day's (week's) P&L, the running P&L, each open position. `--due` is the cron entry (6 AM Pacific after each session; Saturdays for the week), each sent once |
| `stress_battery.py --register \| --run [--write] \| --report` | Six stress tests on every strategy holding real money (random picks, worse costs, a session's delay, settings moved 20%, years and regimes, live against paper), one verdict each. Run it under `run_bounded.sh`. |
| `stress_gate.py [--report]` | Nightly: tests strategies the stress battery has not seen and records its verdict beside each slot decision. It ranks strategies on the contender list and bars none (owner 2026-12-26). |
| `shortlist.py [--register \| --run \| --report]` | The published shortlist: strategies written from papers, stress tested once and frozen. With no flag it records tonight's paper results for each (daily stage `[9k10]`). It fills no slot. `--run` goes under `run_bounded.sh`. |
| `second_market.py [--register \| --run [--write] \| --report]` | Does a strategy also work where it was not found: random halves of the company list, large and small companies, foreign companies, stock ETFs, other indexes (`docs/SECOND_MARKET_PLAN.md`). With no flag it measures new holders and battery passes (daily stage `[9k11]`). It changes no slot. `--run` goes under `run_bounded.sh`. |
| `overlap_t.py --register \| --run \| --report` | Which t-statistic is honest when trades overlap, measured on random funds with no skill (`docs/OVERLAP_T_PLAN.md`). Run it under `run_bounded.sh`. |
| `notify.py --problem KEY "text" \| --log "text" \| --test` | The only other thing that reaches the phone: one PROBLEM line, once a day for each key. Everything else goes to `logs/events.log` |
| `audit_forward.py [--reported] [--families a,b]` | Read-only audit of forward families from raw `paper_trades` (Addendum F, Phase A1-A3): dedupe, clustered t, bootstrap, next-open honest-fill recompute. Writes `reports/audit_forward_<date>.md/.json` |
| `restate_paper.py [--report]` | Restates closed paper trades at next-open fills into `paper_trades_restated` beside the originals (Addendum F G1); daily stage `[9k0]` |
| `audit_selection.py` | Read-only multiple-testing and enrollment audit (Addendum F, Phase A4-A5): Holm / BH / max-T, effective tests, retroactive-replay split. Writes `reports/audit_selection_<date>.md` |
| `prospective_eval.py [--register\|--complete]` | The pre-registered prospective test `forward_families_prospective` v1 (Addendum F A6): progress / evaluation of the 8 families on entries from 2026-10-12 |
| `audit_pipeline.py` | Addendum F B1/B2: funnel from hypothesis to real money, ranked causes. `reports/audit_pipeline_<date>.md` |
| `capital_gate.py` | Addendum F C1: SHADOW capital-eligibility gate (13 criteria, unknown blocks); daily stage `[9k1]`, table `capital_gate_shadow`. Read by nothing that trades |
| `intraday_runner.py` | Addendum G: the Intraday Momentum Runner service for two reserved slots (`config.yaml intraday:`). `--assign` hands the slots over, `--serve` runs until the close (cron via `services.sh`), `--status`. Orders go through the existing execution/risk/broker layers; tables `intraday_runner_signals`, `intraday_state`, `intraday_heartbeat` |
| `intraday_momentum.py` | Addendum G: the v0 scanner and entry rule (pre-declared, uncalibrated); pure functions |
| `hypothesis_scorecard.py` | Addendum F E1/E2: Knowledge Factory audit (ideas -> lineages -> strategies) and the hypothesis scorecard (table `hypothesis_scorecard`) |
| `profit_report.py` | Addendum F F/H7: profitability on four denominators (per trade, per deployed dollar, portfolio, monthly), real account vs current occupants vs research families |
| `intraday_stops.py` | Intraday Runner (Addendum G) M2: initial + monotone trailing stop (percent or ATR), New-York-time flatten with early closes and daylight saving; pure functions |
| `intraday_sim.py` | Intraday Runner M2: minute-bar trade simulator (adverse-first, latency, ask/bid costs, gap fills, trigger vs execution) and the per-configuration summary |
| `intraday_manager.py` | Intraday Runner M2: live position state machine (stale-quote health rule, reconciled exits, partial fills, restart recovery); talks to a broker interface only. Not wired to anything yet |
| `intraday_twin.py` | Addendum G: the twin-ETF Runner (index ETF direction picks the bull or inverse leg, bought long), block `intraday_twin:` |
| `live_attribution.py [--write]` | Stage AD9: each live trade, how it ended, money by exit and by strategy, volatility at entry, fill vs quote, ledger gap; daily stage `[9k3]` |
| `intraday_replay.py --fetch\|--runners\|--mim\|--prospective\|--register` | Stage AD7: v0 Runner rules replayed on free 1-minute history with random-time and SPY controls; market intraday momentum (30m/60m); the live Runners' logged signals against the pre-registered rule `intraday_runner_v0_prospective` (daily `[9k4]`) |
| `alpha_bench.py --register\|--run [--write]` | Stage AD4: signal registry (`alpha_signals`, append-only `alpha_trials`), twelve published signals, IC / basket / volatility screen / ablation / dependence; classifier timing-dial test |
| `alpha101.py --import TXT\|--units` | Stage AI: engine for the formula language of "101 Formulaic Alphas" (formula text stays in `data/external/`, not in git); `--units` finds the formulas that would read later splits out of adjusted prices (`docs/ALPHA101_PLAN.md`) |
| `alpha101_run.py --register\|--run\|--report [--real]` | Stage AI2: the one registered test of the 50 formulas against random picks, 2016-2019 and 2020-2022 (`docs/ALPHA101_PLAN.md`) |
| `pm_maker.py --register\|--collect\|--run` | Stage AK: would offering both sides of a 5-minute Bitcoin round have made money on Polymarket US; public data, no account, no orders (`docs/PM_MAKER_PLAN.md`) |
| `book151.py --load\|--register\|--run\|--report\|--follow` | Stage AO: the one registered test of eight rules from "151 Trading Strategies" on index and sector ETFs; `--load` fetches the 3-month VIX and the Fed, jobs and inflation dates; `--follow` scores the one lead on sessions from 2026-12-28 (`docs/BOOK151_PLAN.md`) |
| `metals.py --open\|--register\|--run\|--look\|--report` | Stage AP: the precious metals slot. `--open` starts the seven paper funds (a gold, silver or platinum fund, or cash), `--run` does their one registered test and the stress battery, `--look` is the single check on 2023 to today for the one candidate; add `--write` for `reports/metals_<date>.md`. A rule trades in slot 6 only when `slots.metals.holder` in `config.yaml` names it |
| `as_traded.py --pull\|--floor` | Stage AI1b: closing prices and volume as people saw them that day, from Yahoo's split list (`data/as_traded/`, not in git, rebuildable); `--floor` compares the $5 floor on those prices and on ours |
| `predict_service.py --fit\|--score\|--calibration` | Stage AD5: per-horizon model ladder (mean -> ridge -> XGBoost), frozen models (`prediction_models`), dated shadow forecasts with abstention (`prediction_log`) |
| `allocator.py [--record]` | Stage AD6: evidence-gated allocator in SHADOW (skeptical posterior), daily stage `[9k2]`, table `allocator_shadow`. Places nothing |
| `integrity_report.py [--write]` | Stage AD1: one-page data-integrity report (fill conventions, restatement coverage, corporate actions, ledger gap, backups, dispersion coverage, prospective test, fills, sign-in) |
| `earnings_study.py [--write]` | Stage AD3.5: holding across 8-K 2.02 announcements vs same-stock controls |
| `risk_sweep.py --register \| --run \| --report [--write]` | Stage AD3.5/AD3.6: registered backtests of an earnings-skip rule and ATR stop widths on the ranking's basis (run with `run_bounded.sh`, after a daily run) |

Outside ideas the owner shares are reviewed in `docs/IDEAS_LOG.md`; the current audit plan is
`docs/ADDENDUM_F_PROFITABILITY_AUDIT.md`.

## Research integrity (Phase 6)

Measurements that say whether a result is real. None of them recommends a
parameter; see `docs/RESEARCH_METHODOLOGY.md` and `docs/EXPERIMENT_PROTOCOL.md`.

```bash
./venv/bin/python baselines.py              # each forward fund vs cash, SPY, its ETF, matched null, random
./venv/bin/python regimes.py --forward      # forward P&L by predefined regime (rates: --load-rates)
./run_bounded.sh ./venv/bin/python model_calibration.py   # AUC vs calibration vs money, by confidence band
./run_bounded.sh ./venv/bin/python phase6_report.py       # the §31 report + §30 checklist -> reports/
```
