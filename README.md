# stockbot2000 — v1 (real-first, will get better)

Mirrors the football-prediction system's shape: local server pulls data and
does the heavy compute (yfinance + XGBoost + local LLM), Claude only reads
the final scoresheet and handles the Robinhood side.

**This project is fully separate from `betbot9000`** — own folder, own
GitHub repo. See `GIT_WORKFLOW.md` for setup and commit conventions
(short version: every code change gets a commit + a README update).

## Pipeline

```
data_pull.py       → data/ohlcv_history.parquet   (2yrs daily OHLCV, S&P 500)
features.py        → data/features_latest.parquet (technical indicators, 20 features)
train_model.py      → models/xgb_uptrend.json      (run occasionally, NOT daily)
score.py            → data/raw_scores.json          (XGBoost probability per ticker)
llm_report.py        → data/scoresheet.json          (local LLM's plain-English scoresheet)
check_exits.py       → data/exits_needed.json        (open positions that hit their stop-loss)
backtest.py          → prints strategy performance summary (run manually, not in cron)
position_tracking.py  → data/positions.db             (SQLite: all entries/exits, for backtesting + review)
```

Outside the daily cycle, feeding the historical store:

```
universe.py --record → symbols table + data/symbol_snapshots/  (who was listed, when)
backfill.py          → data/market_data.db                     (20yr OHLCV, resumable)
storage.py           → owns that database's schema and writes
```

**`daily.sh` is the real daily job** and has been on cron at 07:00 UTC on
weekdays since 2026-09-12. Each stage is independently runnable and
idempotent; a failing stage does not abort the ones after it.

```
[1/10]  Symbol directory      who is listed today — a missed day loses that
                              day's delistings PERMANENTLY, so it runs first
[2/10]  Price top-up          backfill.py --top-up
[3/10]  Features              the 20 indicators
[3b/10] Fundamental projection daily_fundamentals
[3c/10] Market-cap fallback  market_caps.py --backfill: Robinhood caps for
                              liquid names the filings miss (dated, sourced)
[3d/10] Rates series        regimes.py --load-rates: 3-month T-bill for the
                              predefined rate regimes (Phase 6 §21)
[3d3-5] Short volume, insider FINRA short volume; SEC Form 4 insider trades
        trades, minute bars   (quarterly data sets + daily EDGAR feed); 1-minute
                              bars for the same-day universe (history accrues daily)
[3g-3j] Analog + composite    analog scores; the Stage S multi-signal composite
[4/10]  Freshness gate        fails the run if any derived table is behind
[5/10]  Paper trading         advance the simulated funds one day
[6/10]  Daily book            best candidate from every system + sell signals
[7/10]  Pair funds            mark the bull/bear switching funds
[8/10]  Fund report           one status line per fund
[9/10]  Research integrity
[9b/10] Accounting            authoritative gross / costs / net per fund
[9c-9h] Strategy Factory      library sync, Knowledge Factory cycle (translate,
                              lineage, reproductions, variants), templates,
                              paper-track every idea and every Lab survivor,
                              discovery plan, pipeline (budget 12, ~20 min,
                              ~4.3 GB), survivorship backtests, league standings,
                              data/factory_report.txt, data/knowledge_factory.txt
[9i/10] Slot reassessment     slots.py --apply (SIMULATION): the five slots
[9j-9k] Health + funnel       strategy_health.py; funnel.py (data/funnel.txt:
                              where strategies fail, and why)
[10/10] Backup
```

**The trading engine runs separately** (Addendum A): `./services.sh --install`
adds one cron line that runs `slot_trader.py --auto` every 5 minutes during
US market hours — the entry pass once per session, the stop monitor after —
in SIMULATION. LIVE is refused until `config/risk.yaml` says
`execution_mode: LIVE`, which is the account owner's step. `ranking.py`
scores every strategy (backtest first, paper evidence takes over) and `slots.py
--leaderboard` shows that ranking with the slot or the reason a strategy is not
in one. The five slots always hold the top five tradeable strategies.

**Survivorship stress data** (Addendum C) lives in `data/universe/`, never in
`prices`: `universe_layer_a.py --build`, `universe_cohorts.py --build`,
`universe_synthetic.py --build`, `universe_validate.py --run`; backtests read
it through `universe_loader.load_backtest_data(conn, start, end, mode)`.

On success nothing is sent (the manual-order slate and fund report were retired
2026-12-07; the 21:12 UTC image report is the daily message); on failure an ALERT
goes, naming the symbol-directory step specifically. `outage_check.py` (cron, every
minute) sends one message after any server outage and catches up a missed day's
listing snapshot.

The older single-run chain (`run_pipeline.sh`) was superseded by `daily.sh` and deleted 2026-12-07.
Training and backtesting are still run manually, not on cron.

## Historical data store

`data/market_data.db` (~21 GB, 2026-11) holds **35.4M daily bars across 13,121
instruments back to 1962**, plus 33.8M feature rows, the SEC fundamentals, the
delisting registry, the Lab's genomes and every forward record. The daily
pipeline reads it directly — the old Parquet path is gone.

**Freshness has a trap in it.** The top-up used to ask "which tickers are behind
`MAX(date)` in `prices`" — the same table it exists to advance — which is
circular and left the whole universe a session behind every day while reporting
success. It now asks the data source directly for the last *completed* session.
See `docs/FINDINGS.md` before changing anything about staleness.

```bash
python universe.py --record          # refresh the symbol registry + snapshots
python backfill.py --limit 20        # prove the loop on 20 tickers first
nohup python backfill.py &           # full run — hours, survives SSH drops
python backfill.py --status          # progress, any time
python backfill.py --retry-failed    # another pass at failures
```

**The backfill is resumable.** Kill it and re-run: `ingest_state` tracks progress
per ticker and commits once per batch, so an interruption loses at most one batch.
Never start it over from scratch — just run it again.

Universe source is `config.yaml` -> `universe.source`:

| Source | Tickers | Use |
|---|---|---|
| `sp500` | 18 (Wikipedia 403s, falls back) | smoke test |
| `all_us` | ~6,172 from the NASDAQ Trader directory | production backfill |
| `custom` | whatever's in your file | ad hoc |

### Two databases, on purpose

- `data/market_data.db` — market history. Large, regenerable, rebuilt by re-running
  the backfill. Owned by `storage.py`, which is the only module that writes SQL to it.
- `data/positions.db` — the trade ledger. Small, irreplaceable, owned by
  `position_tracking.py`. This is the record of what the system actually did.

### A limitation worth knowing

yfinance does not serve delisted companies, so this data covers only firms still
listed today. Every bankruptcy and acquisition of the last 20 years is missing,
which makes any backtest run against it look better than reality. This is a known,
accepted trade-off — not something the code can correct for. `universe.py --record`
snapshots the symbol directory daily so that *going forward* we can tell when a
ticker leaves the listings, but the missing history stays missing until a
point-in-time data source is bought.

## One-time setup

```bash
cd ~/stockbot2000
python3.12 -m venv venv   # NOT bare python3 — system python is 3.14
source venv/bin/activate
pip install -r requirements.txt

# 1. Pull ~2 years of history + build features
python data_pull.py
python features.py

# 2. Train the initial model (need enough history first — see note below)
python train_model.py

# 3. Initialize the position-tracking database
python position_tracking.py

# 4. Set up cron for the daily scan (edit crontab -e)
# 0 7 * * 1-5 /home/stockpicker/stockbot2000/daily.sh >> logs/daily.log 2>&1   (services.sh installs the rest)
```

**Note on training data**: `train_model.py` needs enough history for the
5-day-forward labels to exist — i.e., don't train until `data_pull.py` has
pulled the full 730-day lookback at least once. Retrain periodically
(weekly/monthly) as more labeled history accumulates; don't retrain in the
daily pipeline.

## Local LLM

`llm_report.py` assumes Ollama running locally (`http://localhost:11434`)
with whatever model you've got loaded (default config: `llama3.1:8b`).
Edit `config.yaml` → `llm:` if you're running something else or an
OpenAI-compatible endpoint instead — `call_ollama()` in `llm_report.py` is
the only place that needs adjusting for a different backend.

**Important**: the LLM does NOT set the score. `score.py` (XGBoost) is the
source of truth for the number. The LLM only writes the one-line "reason"
column. This is deliberate — keeps the ranking machine-generated and
reproducible, and keeps the LLM from silently drifting the numbers.

## Scoresheet schema (the handoff to Claude)

```json
[
  {
    "ticker": "AAPL",
    "score": 82.4,
    "reason": "Price above both moving averages with rising MACD histogram and strong volume confirmation."
  }
]
```

## Risk management

- **Account cap: $100 total.** $10 x 10 positions spends exactly that. The cap is
  the point — total downside is bounded at $100 by design, not by luck.
- **Every order is human-approved**, entries and exits alike. The system proposes;
  a person authorizes.
- **Swing trading only** (days-weeks). Intraday is ruled out: pattern-day-trader
  rules require $25k equity.
- **Stops are not resting broker orders.** Robinhood dollar-amount orders are
  market-only and regular-hours-only, so `check_exits.py` evaluates stops once a day
  and the exit goes in as an approved market order. A gap through the stop
  overnight is not protected against.
- **Position sizing**: `$10` per position (dollar-based, fractional),
  configurable in `config.yaml` → `risk.position_size_usd`.
- **Max holdings**: 10 concurrent open positions, `risk.max_open_positions`.
- **Stop-loss**: ATR-based by default (`stop_loss.py`) — stop price =
  entry price − 2× the stock's own 14-day ATR at entry, so volatile stocks
  get proportionally more room than quiet ones. Switch to a flat
  percentage via `risk.stop_loss_type: fixed_pct` if you'd rather.
- **Position tracking**: every entry/exit is written to `data/positions.db`
  (SQLite, see `position_tracking.py`) — this is what makes backtesting and
  "how are we actually doing" reviews possible.

## Backtesting

```bash
python backtest.py --threshold 70
```

Simulates the score ≥ threshold → enter, stop-loss/horizon → exit strategy
over your pulled history and prints win rate, avg P&L, and stop-out rate.
**Caveat**: the model is currently trained on the same history it's
backtested against, so treat results as a check of the strategy *logic*,
not a genuine out-of-sample performance estimate — see `BACKLOG.md`.

## Handoff to Claude

Each day, two files matter for the handoff:

- `data/scoresheet.json` — new candidates to consider buying
- `data/exits_needed.json` — open positions that hit their stop-loss

Upload whichever is relevant into your chat with Claude. For entries,
Claude will:

1. Filter to `score >= 70`
2. Check each candidate's tradability + fractional-share eligibility on
   Robinhood, and current open-position count against the 10-position cap
3. Present the filtered, verified list for your approval
4. On approval, place `$10` market orders and log the entry (tell Claude
   the resulting fill price/position id so it can be recorded — position
   DB writes happen server-side, Claude doesn't have direct DB access)

For exits, Claude will confirm the stop-loss trigger against a live quote
and place the sell order on your approval.

Claude does not read the raw data, features, or model — only the two
handoff files. This keeps token usage low and keeps the interpretation
work on your local model, per the design goal.

## Reports

| Script | What it makes |
|---|---|
| `pnl_report.py --daily \| --weekly [--day D] [--send]` | The owner's two phone messages: the day's (week's) P&L, the running P&L, each open position. `--due` is the cron entry (6 AM Pacific after each session; Saturdays for the week), each sent once |
| `stress_battery.py --register \| --run [--write] \| --report` | Six stress tests on every strategy holding real money (random picks, worse costs, a session's delay, settings moved 20%, years and regimes, live against paper), one verdict each. Run it under `run_bounded.sh`. |
| `stress_gate.py [--report]` | Nightly: tests strategies the stress battery has not seen and records its verdict beside each slot decision. The profit rotation fills a slot only with a strategy that passed (`stress_gate.block_newcomers`); holders are only recorded. |
| `shortlist.py [--register \| --run \| --report]` | The published shortlist: strategies written from papers, stress tested once and frozen. With no flag it records tonight's paper results for each (daily stage `[9k10]`). It fills no slot. `--run` goes under `run_bounded.sh`. |
| `second_market.py [--register \| --run [--write] \| --report]` | Does a strategy also work where it was not found: random halves of the company list, large and small companies, foreign companies, stock ETFs, other indexes (`docs/SECOND_MARKET_PLAN.md`). With no flag it measures new holders and battery passes (daily stage `[9k11]`). It changes no slot. `--run` goes under `run_bounded.sh`. |
| `overlap_t.py --register \| --run \| --report` | Which t-statistic is honest when trades overlap, measured on random funds with no skill (`docs/OVERLAP_T_PLAN.md`). Run it under `run_bounded.sh`. |
| `notify.py --problem KEY "text" \| --log "text" \| --test` | The only other thing that reaches the phone: one PROBLEM line, once a day for each key. Everything else goes to `logs/events.log` |
| `audit_forward.py [--reported] [--families a,b]` | Read-only audit of forward families from raw `paper_trades` (Addendum F, Phase A1-A3): dedupe, clustered t, bootstrap, next-open honest-fill recompute. Writes `reports/audit_forward_<date>.md/.json` |
| `restate_paper.py [--report]` | Restates closed paper trades at next-open fills into `paper_trades_restated` beside the originals (Addendum F G1); daily stage `[9k0]` |
| `audit_selection.py` | Read-only multiple-testing and enrollment audit (Addendum F, Phase A4-A5): Holm / BH / max-T, effective tests, retroactive-replay split. Writes `reports/audit_selection_<date>.md` |
| `prospective_eval.py [--register\|--complete]` | The pre-registered prospective test `forward_families_prospective` v1 (Addendum F A6): progress / evaluation of the 8 families on entries from 2026-10-12 |
| `audit_pipeline.py` | Addendum F B1/B2: funnel from hypothesis to real money, ranked causes. `reports/audit_pipeline_<date>.md` |
| `audit_ranking.py` | Addendum F B3: ranking formula vs documentation, small-sample behaviour, calibration, single-trade dependence. `reports/audit_ranking_<date>.md` |
| `capital_gate.py` | Addendum F C1: SHADOW capital-eligibility gate (13 criteria, unknown blocks); daily stage `[9k1]`, table `capital_gate_shadow`. Read by nothing that trades |
| `audit_portfolio.py` | Addendum F C2/C3: comparable metrics across holding periods and the five-slot portfolio (beta, sectors, correlation, shadow selection) |
| `audit_survivorship.py` | Addendum F D1: dependence of verdicts on the synthetic dead companies (modes, generator configurations, families, slot holders) |
| `audit_execution.py` | Addendum F D2: lifecycle comparison simulator / paper / live, live fills vs open and quote, rule parity, ranking basis |
| `intraday_runner.py` | Addendum G: the Intraday Momentum Runner service for two reserved slots (`config.yaml intraday:`). `--assign` hands the slots over, `--serve` runs until the close (cron via `services.sh`), `--status`. Orders go through the existing execution/risk/broker layers; tables `intraday_runner_signals`, `intraday_state`, `intraday_heartbeat` |
| `intraday_momentum.py` | Addendum G: the v0 scanner and entry rule (pre-declared, uncalibrated); pure functions |
| `hypothesis_scorecard.py` | Addendum F E1/E2: Knowledge Factory audit (ideas -> lineages -> strategies) and the hypothesis scorecard (table `hypothesis_scorecard`) |
| `experience_experiment.py` | Addendum F E3: pre-registered chronological baseline vs analog-similarity vs model experiment (`analog_vs_baseline_2026_10`) |
| `profit_report.py` | Addendum F F/H7: profitability on four denominators (per trade, per deployed dollar, portfolio, monthly), real account vs current occupants vs research families |
| `intraday_stops.py` | Intraday Runner (Addendum G) M2: initial + monotone trailing stop (percent or ATR), New-York-time flatten with early closes and daylight saving; pure functions |
| `intraday_sim.py` | Intraday Runner M2: minute-bar trade simulator (adverse-first, latency, ask/bid costs, gap fills, trigger vs execution) and the per-configuration summary |
| `intraday_manager.py` | Intraday Runner M2: live position state machine (stale-quote health rule, reconciled exits, partial fills, restart recovery); talks to a broker interface only. Not wired to anything yet |
| `intraday_twin.py` | Addendum G: the twin-ETF Runner (index ETF direction picks the bull or inverse leg, bought long), block `intraday_twin:` |
| `live_attribution.py [--write]` | Stage AD9: each live trade against SPY over the same days, how it ended, volatility at entry, fill vs quote, ledger gap; daily stage `[9k3]` |
| `intraday_replay.py --fetch\|--runners\|--mim\|--prospective\|--register` | Stage AD7: v0 Runner rules replayed on free 1-minute history with random-time and SPY controls; market intraday momentum (30m/60m); the live Runners' logged signals against the pre-registered rule `intraday_runner_v0_prospective` (daily `[9k4]`) |
| `external_benchmark.py [--write]` | Stage AD8: our momentum and book-to-market terciles against JKP's published series, judged on the spread |
| `alpha_bench.py --register\|--run [--write]` | Stage AD4: signal registry (`alpha_signals`, append-only `alpha_trials`), twelve published signals, IC / basket / volatility screen / ablation / dependence; classifier timing-dial test |
| `alpha101.py --import TXT\|--units` | Stage AI: engine for the formula language of "101 Formulaic Alphas" (formula text stays in `data/external/`, not in git); `--units` finds the formulas that would read later splits out of adjusted prices (`docs/ALPHA101_PLAN.md`) |
| `alpha101_run.py --register\|--run\|--report [--real]` | Stage AI2: the one registered test of the 50 formulas against random picks, 2016-2019 and 2020-2022 (`docs/ALPHA101_PLAN.md`) |
| `publisher_rates.py --compare\|--remove-fred` | Stage AP2: FRED's series against the Treasury's, Cboe's, the Labor Department's and the Chicago Fed's own, and the regime signals both ways |
| `data_use.py [--write]`, `retest_list.py [--write]` | Stages AP1, AQ1: what each file does with the outside data; what is to be tested again. A new file needs a line in `config/data_use.yaml`, a new experiment one in `config/retest.yaml` |
| `external_data.py --probe\|--backfill\|--daily\|--status\|--usage [--source a,b]` | Stage AO: 27 outside data sources (macro, 13F, filings text, prediction markets, crypto); keys in `.env`, `--probe` reads each once and stores nothing (`docs/EXTERNAL_DATA.md`) |
| `pm_maker.py --register\|--collect\|--run` | Stage AK: would offering both sides of a 5-minute Bitcoin round have made money on Polymarket US; public data, no account, no orders (`docs/PM_MAKER_PLAN.md`) |
| `as_traded.py --pull\|--floor` | Stage AI1b: closing prices and volume as people saw them that day, from Yahoo's split list (`data/as_traded/`, not in git, rebuildable); `--floor` compares the $5 floor on those prices and on ours |
| `predict_service.py --fit\|--score\|--calibration` | Stage AD5: per-horizon model ladder (mean -> ridge -> XGBoost), frozen models (`prediction_models`), dated shadow forecasts with abstention (`prediction_log`) |
| `allocator.py [--record]` | Stage AD6: evidence-gated allocator in SHADOW (skeptical posterior), daily stage `[9k2]`, table `allocator_shadow`. Places nothing |
| `integrity_report.py [--write]` | Stage AD1: one-page data-integrity report (fill conventions, restatement coverage, corporate actions, ledger gap, backups, dispersion coverage, prospective test, fills, sign-in) |
| `earnings_study.py [--write]` | Stage AD3.5: holding across 8-K 2.02 announcements vs same-stock controls |
| `stop_study.py [--write]` | Stage AD3.6: MAE/MFE in ATR units from the restated forward record against the configured stops |
| `risk_sweep.py --register \| --run \| --report [--write]` | Stage AD3.5/AD3.6: registered backtests of an earnings-skip rule and ATR stop widths on the ranking's basis (run with `run_bounded.sh`, after a daily run) |
| `stop_adopt.py [--apply]` | Opens research-only paper strategies with a 6x ATR stop for every strategy whose 6x cell passed `stop_width_slots_v1`; slot selection refuses them (`slots.research_only_sources`) |
| `crypto_swing_study.py --register \| --run [--write]` | Registered `crypto_swing_v1`: crypto breakout / momentum / dip rules held 12-48 h at Robinhood's crypto buy and sell prices (FAIL 2026-10-21) |
| `options_liquid_test.py --register \| --run \| --report [--write]` | Registered `options_liquid_v1`: the long call/put strategies with no per-contract cap, and with the entry gap limited to 5% (FAIL 2026-10-22). Resumable per variant |
| `earnings_call_test.py --register \| --run [--write]` | Registered `earnings_itm_call_v1`: predict an earnings beat (walk-forward logistic on surprises and fundamentals), buy an in-the-money call 5 sessions before the report (FAIL 2026-10-22) |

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

## Known v1 rough edges (fix in the "make it good" pass)

See `BACKLOG.md` for the full list — top of mind: no strict train/test
time split yet (backtest isn't truly out-of-sample), no fee/slippage
modeling in the backtest, and yfinance is unofficial/free with no SLA.

## The funds

`fund_report.py` rebuilds this every morning.

| | What |
|---|---|
| **Agentic account** | The only real money. ~$89, five positions, traded by the daily book with a human placing the orders. |
| **16 paper funds** | Simulated, stepped daily. Named for what they trade — `MACD Pullback`, `Rising 200 · Stop 3.3`, `Crash Buyer 5d`. |
| **5 pair funds** | Bull/bear ETF switching (S&P 1x/2x, Nasdaq, Russell, Energy), $100 each, opened 2026-09-15. |
| **Claude Fund** | Discretionary, unfunded, paper-tracked. Currently holds nothing. |

Three other Robinhood accounts are reported for completeness and are **not
touched by this system**.

**No figure here is a forecast.** The honest state of the evidence: the
classifier is gross negative under next-open fills, ETF switching loses to
buy-and-hold on every index pair, and every one of the five crash-buying paper
funds is negative. The one live lead is that the same momentum rule is positive
with tight stops and negative with wide ones, on eleven days of forward data.
See `docs/FINDINGS.md` for the full record, including six searches that produced six
measurement artifacts.
