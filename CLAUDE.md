# Stockbot2000

Automated swing-trading system: scores US equities on technical indicators, sizes and
stops positions by ATR, and evolves its own trading strategies against 20 years of
market history before any real capital is committed.

> **Product definition — Addendum A, 2026-09-24** (`docs/ADDENDUM_A_AUTONOMOUS_5_SLOT.md`). Stockbot2000 is an
> autonomous trading system that continuously discovers, tests, ranks and
> paper-trades strategies, automatically selects the five best currently
> eligible ones, allocates ~$20 to each of five slots, and executes and manages
> their trades through Robinhood — replacing weaker strategies with stronger
> ones automatically. The objective is positive trading P&L, not beating SPY.
> Where anything below conflicts with this, the addendum wins. **Approved and
> authorized for construction by Addendum B, 2026-09-24**
> (`docs/ADDENDUM_B_FINAL_BUILD_DIRECTIVE.md`). The affected rules are flagged
> in "Trading mandate"; real-money activation remains the user's step (B14).

Renamed several times: `betbot9000` -> `trend-scanner` -> `stockpicker2000` ->
**`stockbot2000`** (current, as of 2026-09-08). Older commits, the VM hostname
and the Linux user still say `stockpicker` — that is expected, not a leftover to
clean up. Do not confuse this with the separate `betbot` project (college football
betting), which is a different system entirely.

---

## Current state — 2026-12-24

Keep this section short and CURRENT: edit it in place. Dated build records go at the top of `docs/HISTORY.md`.

**LIVE trading is on** (since 2026-09-24): `config/risk.yaml execution_mode: LIVE`, Robinhood Agentic account
**403446024** (`limited_margin`), real orders from cron every 5 minutes in market hours (`slot_trader.py --auto --mode LIVE`,
log `logs/slot_trader_live.log`). Account $76.78 at the 12-24 close; it started at $87.71.

| slot | holds | size |
|---|---|---|
| 1 | pinned: Nasdaq GHM rule (`pair:nasdaq_ghm`), QQQ or cash, 10x ATR stop | $25 |
| 3 | pinned: published-factor basket (`paper:589c667aa545`), 10x ATR stop | $25 |
| 2, 4, 5, 6 | nightly `profit_rotation.py`, honest rule from 12-24, newcomers also need a stress battery PASS (else the slot stays empty) | $12.50 |

- Buys at 10:00 ET; stops and exits judged on the daily close, sold at the next open (a 2x-stop live fall sells at once).
- Off: stock Runner, options, crypto, strategy search (`search.mode: FROZEN`). Shadow only: twin-ETF Runner, regime engine.
- Drawdown tiers: notice 10%, entries paused at 20%, stop at 35%.
- Beta cap 1.30 on the whole account, cash included (owner 12-24; `slot_trader.beta_block`). It only refuses purchases.
- The phone gets only the daily and weekly P&L (`pnl_report.py`, 6 AM Pacific, weekly on Saturday) and one-line PROBLEM
  messages (`notify.problem`, once a day each). All else goes to `logs/events.log`. Never add another message type unasked.
- **No strategy has a demonstrated edge.** Do not overclaim.

**The owner's controls:** `touch data/KILL_SWITCH` stops everything and flattens (delete it to resume);
`execution_mode: SIMULATION` stops new trades and keeps positions; Telegram `/status /positions /health /report /kill
/resume`; sign-in expired -> `./venv/bin/python robinhood_mcp.py --login` (owner only).

**Open now**
- Funding rule clock runs 60 sessions from 12-24 (`docs/FUNDING_RULE.md`); regime shadow review ~2027-03-23.
- **Stress battery (Stage AG), run 12-24: only slot 3 passes.** Slots 1, 2 and 5 fail the random-version test (slot 2 also a
  settings cliff). Owner 12-24: newcomers need a pass (`stress_gate.block_newcomers`); holders stay as they are. What a failing
  holder does is the owner's decision after 20 recorded nights (`stress_gate.py`, nightly [9k9]; night 1 was 12-24). `docs/STRESS_BATTERY_PLAN.md`, `reports/stress_battery_2026-12-24.md`.
- **Published shortlist, frozen 12-25:** 10 of 19 paper-written strategies (13 pass the battery), judged on paper from now on
  (`shortlist.py`, nightly [9k10], shadow). Owner's decision: wait for proof (years by the honest t) or admit one on its history.
- **Honest t (Stage AJ), 12-25:** the rotation's t counts overlapping trades as separate evidence. Counted by day, slot 2 falls from
  4.51 to 1.22, slot 5 from 4.25 to 1.50, and none of 971 funds clears the bar. Printed nightly, changes no slot. Owner decides (AJ3).
- **Second-market check (Stage AL), 12-25:** slot 3 holds; slots 1, 2 and 5 fail; 8 of the 10 on the shortlist hold (short-term
  reversal and earnings surprise fail). Shadow, nightly [9k11]. `docs/SECOND_MARKET_PLAN.md`.
- **Outside data (Stages AO-AQ), 12-25:** 27 loaders built, not yet run on this machine: keys in `.env`, then `external_data.py --probe`, then
  the backfill. FRED's publishers are ready but off (`publisher_rates.py --compare`, then the owner). `docs/EXTERNAL_DATA.md`.
  A new file needs a verdict in `config/data_use.yaml`, a new experiment a line in `config/retest.yaml` (`test_data_use.py`).

## Where everything else is

Read only the part you need (grep a heading, then a line range). Never load these whole.

| file | what |
|---|---|
| `docs/HISTORY.md` | every dated build record and handoff, newest first |
| `docs/REFERENCE.md` | module map, database tables, funds, League, Library, Strategy Lab, host, phases, open decisions |
| `docs/FINDINGS.md` | results and bugs that changed numbers: exit pricing, next-bar fills, survivorship, size floor, seeds |
| `docs/ROADMAP_INTEGRATION.md` | **the roadmap**, a status table per stage |
| `PROJECT_STATUS.md`, `docs/IDEAS_LOG.md` | status summary; every outside idea and its verdict |
| `docs/ADDENDUM_*.md`, `docs/STRATEGY_LAB.md` | the owner's specifications, verbatim |

## Rules learned the hard way

Each cost real time; the full story is in `docs/FINDINGS.md` or `docs/HISTORY.md`.

**Measurement**
- A filter that decides what you may BUY must never decide what you may SELL: pass unfiltered closes to every `simulator.Panel`.
- Signals fill at the NEXT open, in the strategy and in its null. State the fill convention and position count with any return.
- Score against the null of the stocks actually bought, never against zero. Mean return per trade is the common unit.
- Backtests miss dead companies: score with the synthetic ones (`survivorship_backtest.py`). A ticker match must fit the company's own dates.
- Count independent entry dates, not trades. When survivors share an exact constant, find where it came from first.
- The sealed holdout is used once per strategy. The trial count is append-only: label records, never delete them.
- Never derive a freshness reference from the table being checked. A gate protects only the tables it names.
- Missing is never zero, and unknown blocks (market cap, liquidity, correlation, debt).
- `prices` are split/dividend-ADJUSTED: never compare them with option strikes or other raw prices.
- A filed date is not an acceptance time: use `first_tradeable`.

**Code and data**
- `INSERT OR REPLACE` wipes columns another module owns; UPSERT instead. A new append-only table goes in `backup.GROUPS`.
- Never version `data/*.db`, `*.db-wal` or `*.db-shm`: a checkout once corrupted the live database through a tracked WAL.
- Import `runtime` before numpy, pandas or xgboost, or the CPU cap silently does nothing.
- In YAML, quote `"OFF"` (bare OFF is false). Most league helpers need `conn.row_factory = sqlite3.Row`.
- Edit near-identical SQL one function at a time.

**Operations**
- Heavy jobs: `./run_bounded.sh` (6 GB cap). Jobs that must outlive the session: `systemd-run --user --unit NAME --collect`.
- Cron runs from this tree: never `git checkout -b` here for live-path work. Use `git worktree add ~/sb2k-<name> -b <branch>`
  and merge outside market hours (14:30-21:00 UTC in winter, 13:30-20:00 in summer).
- Do not edit `daily.sh` near 07:00 UTC; bash reads it as it runs.
- `pkill -f` / `pgrep -f` match their own shell: write `[m]onitor.py`.
- Never `git commit -a` (it sweeps in daily-run outputs). Push with a bare `git push origin main`.
- The `sqlite3` command is not installed; query with Python, read-only (`file:data/market_data.db?mode=ro`).
- Cap what you print. This file, logs and transcripts have filled the context window before.

---

## Environment gotchas — these have already cost time

- **Python 3.14 is too new for parts of this stack.** `pandas_ta` pins
  `numba==0.61.2`, which refuses to build on 3.14. `pandas_ta` has been **removed
  entirely**; all indicators are hand-rolled in plain pandas/numpy inside
  `features.py`. Do not reintroduce `pandas_ta`. **This VM also ships Python 3.14
  as the system Python** (Ubuntu 26.04) — 3.12 is installed alongside it from the
  deadsnakes PPA. Always build the venv with `python3.12`, never bare `python3`.
- **`requirements.txt` had `pandas-ta` still pinned** long after the code stopped
  importing it. Removed 2026-09-08. `pyyaml`, `yfinance` and `pyarrow` — previously
  flagged as missing — are all present and pinned. Requirements installed
  cleanly end to end on Python 3.12 on 2026-09-08. Versions are floors only
  (`>=`), so the working set — pandas 3.0.5, numpy 2.5.3, xgboost 3.4.1 — is not
  recorded anywhere; see `BACKLOG.md`.
- **Indicator count is 20, not 25.** `FEATURE_COLS` in `train_model.py` lists 20,
  and all 20 are verified present in `features.py` output. `README.md` and
  `docs/STRATEGY_LAB.md` used to say "~25"; corrected 2026-11-18.
- **Wikipedia S&P 500 scrape returns HTTP 403.** Still true, and `universe.source:
  sp500` still falls back to 18 hardcoded tickers — that is the smoke-test path and
  is left alone deliberately. Production uses `universe.source: all_us`, built from
  the NASDAQ Trader symbol directory, which does not scrape and does not 403.
- **yfinance returns negative prices for some tickers.** `auto_adjust=True`
  back-adjusts for splits and dividends; where the cumulative adjustment exceeds
  the original price the result goes negative, which also inverts high/low.
  Found on 8 tickers during the 20-year pull, and the guard has run over the full 13,121-instrument load since. `storage.is_valid_ohlcv()` now rejects these at
  write time — do not remove that guard, and do not "fix" impossible bars by
  taking absolute values. The adjusted series for those tickers is simply wrong.
- **yfinance produces impossible prices for serial reverse-splitters.** TOPS
  carries a maximum adjusted close of **$549 trillion per share**; 425,964 rows
  across 333 tickers sit above $10,000. These passed every filter — `min_price`
  is a floor, and `dollar_volume_20` is close x volume, so inflated tickers looked
  maximally *liquid*. `storage.flag_price_anomalies()` marks them via
  `symbols.data_quality` (120 tickers) and every type-scoped query excludes them.
  The rule is absolute price **and** range, never range alone: Berkshire A really
  trades near $800k and Monster Beverage really is up 15,352x.
- **yfinance does not serve delisted tickers.** This is a real correctness problem
  for backtesting — see the survivorship-bias item under Open Decisions.
- Long backfills must be run under `nohup`/`tmux`/`screen`. SSH sessions to this
  box have dropped mid-run before.
- **Start every heavy job from a Claude session with `./run_bounded.sh`.** A job
  launched from Claude — even under `setsid nohup` — stays inside the Claude
  desktop app's systemd scope, and when the kernel OOM-kills it, systemd stops
  the whole scope, **desktop included**. That crashed Claude three times on
  2026-09-23, each from one ~9.5 GB Python job. `run_bounded.sh` gives the job
  its own scope capped at `compute.max_memory_gb` (6 GB): over the ceiling it
  dies alone with exit 137. A 137 means the job must load less, not that the
  cap should rise — the desktop, browser and Claude need the other ~5 GB.

---

## Trading mandate and hard constraints

These came out of the original design conversation and are **not** derivable from
the code. They bound everything else.

> **Addendum A (2026-09-24, approved by Addendum B) revises four of these.** Kept below unedited as the record of what applied until then.
>
> | rule below | under Addendum A |
> |---|---|
> | Orders are placed by a person | the system places, monitors and exits orders automatically through the central risk and execution layer; humans handle only configuration, funding, account authorization, maintenance and emergency shutdown (§24) |
> | Swing trading only, never intraday | intraday, day trading, swing and longer holds are all permitted (§3); the risk engine must enforce the pattern-day-trader / settled-cash rules that apply to the account type — see Stage I decision 2 |
> | Top 10 by score each day (`top_n`) | the live slot allocation engine fills up to five slots with distinct eligible strategies and leaves a slot in cash rather than fill it with a losing strategy (§11–13) |
> | Stops checked about once a day | a position monitor checks stops continuously during market hours; risk exits override strategy signals (§16–17) |
>
> Unchanged: the $100 cap and ~$20 x 5 sizing (now configurable, §14); the
> user owns the outcome; Robinhood's dollar-order mechanics below.

- **The account is capped at $100.** That is the entire downside. Sizing is
  **$20 x 5 concentrated positions** (`config.yaml`, changed 2026-09-14 from
  $10 x 10). Do not propose sizing that assumes a larger account.
- **Orders are placed by a person, and the pipeline is built around that.**
  Not as a training-wheels measure: Claude does not execute financial
  transactions, so the loop is *system generates -> human places -> system
  reconciles*. `orders.py` writes an exact slate to `data/orders_today.txt` and
  `.json` each morning; a person places them; the next run reads the real
  account and records actual fills. Nothing needs to be reported back by hand.

  Two consequences worth knowing rather than rediscovering:

  **Sells are always listed before buys.** A fully deployed $100 account has no
  spare cash, so a buy placed before its matching sell is rejected for
  insufficient funds.

  **A `picks` row is `recommended` until the position is confirmed in the
  account, then `open`.** Marking a proposal as held on the day it is proposed
  makes the order generator see a full book and refuse to buy the very names it
  just recommended.
- **The user owns the outcome.** This is a data-gathering and scoring tool. It does
  not give investment advice, and no backtest figure is a forecast.
- **Swing trading, days to weeks — never intraday.** Not a style preference: US
  pattern-day-trader rules require $25k equity to day-trade without restriction, so
  a $100 account cannot day-trade. Any change toward intraday breaks this.
- **Selection: the top 10 by score each day** (`risk.selection_mode: top_n`),
  subject to tradeability floors of `min_price` $5 and `min_dollar_volume` $1M/day.

  The old rule was "score >= 70". **It was unreachable and always selected
  nothing.** The score is a calibrated probability of a ~27%-base-rate event, so
  it rarely exceeds 50 — the highest in 183k out-of-sample rows was 66. Threshold
  and score were on different scales. Changed 2026-09-11 with the user's
  agreement. Do not reinstate an absolute cutoff without first checking it
  against the score distribution.

### Robinhood order mechanics — these shape the design

Dollar-based fractional orders are supported (to 6 decimal places), which is what
makes a $100 account workable at all. But:

- **Dollar-amount orders are market orders only.** No limit or stop order can carry
  a dollar amount.
- **They execute only during regular hours**, 09:30-16:00 ET.

The consequence matters: **stop-losses cannot rest at the broker.** `stop_loss.py`
computes a level, `check_exits.py` compares it against a daily quote, and the exit
is then placed as an approved market order. So a stop is checked roughly once a day,
not continuously — **overnight and intraday gaps below the stop are not protected
against.** Any future work on exits should start from this limitation rather than
assume a broker-side stop exists.

---

## Conventions

### How to communicate

- **Be brief.** Default to fewer words. Include what is needed to act or decide,
  and stop. No preamble, no restating the question, no summarising work the user
  just watched happen. Length is not thoroughness.
- **Prefer structure over prose.** Bullets, tables, short lists, diagrams and
  charts wherever they carry the information better than paragraphs. Numbers
  belong in tables; comparisons belong side by side; sequences belong in
  ordered lists.
- These two work together: structure is what makes brevity possible. A table of
  six figures replaces a paragraph nobody finishes reading.
- Brevity does not mean omitting bad news. Caveats, risks and failures stay —
  state them in one line instead of three.


- **Commit on every change. No exceptions.** This is the project's primary rule and
  it overrides any instinct to batch work up. Every edit — code, config, docs,
  a one-line typo fix — gets its own commit before moving to the next thing. The
  git log is the project's change record; if a change isn't committed, it didn't
  happen. Do not wait to be asked, do not finish a session with a dirty tree, and
  do not roll unrelated changes into one commit.
- Update `README.md` in the same commit whenever a change affects setup, usage,
  schema, or pipeline shape. See `GIT_WORKFLOW.md` for message conventions.
- Config over hardcoding, always.
- Pipeline stages must be independently runnable and idempotent — rerunning a
  stage should update state, not duplicate or corrupt it.
- Long-running jobs must be resumable. Assume any run can be interrupted.
- Never introduce a dependency without adding it to `requirements.txt` in the
  same change.

---

## A standing caution

This system searches a large space of strategies against fixed historical data.
That process reliably produces strategies with excellent backtests that are pure
noise, and it gets worse the harder the search works. The validation ladder exists
specifically to catch these. Treat every backtest figure as an optimistic upper
bound, never as a forecast, and never weaken the validation protocol to make
results look better.
