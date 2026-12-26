# PROJECT_STATUS

Rewritten 2026-12-26. The slots, switches and rules in force are in `CLAUDE.md` ("Current state"); each day's work is in `docs/HISTORY.md`.
Earlier versions of this page are in git.

Stockbot2000 ingests prices and point-in-time fundamentals, tests strategies, follows them on paper and trades a small Robinhood account by
itself (LIVE since 2026-09-24). Nearly every apparent edge it has found turned out to be a measurement artifact.

**No strategy has a demonstrated edge.** Forward records in the database: 162,913 closed paper trades in 3,019 open funds.

## The account (close of 2026-12-24)

| | |
|---|---:|
| value | $76.78 |
| since the start on 09-24 ($87.71) | -$10.93 (-12.5%) |
| below the peak ($90.26) | 14.9% (entries pause at 20%) |
| ledger against Robinhood | equal to the cent |

| closed trades that ended by | trades | mean return | P&L |
|---|---:|---:|---:|
| slot reassignment (stopped in October) | 33 | -1.03% | -$8.72 |
| a stop (sizes differed) | 13 | +1.75% | -$5.90 |
| the strategy's own exit | 24 | +1.74% | +$3.47 |
| the Runner, same day (off) | 124 | -0.02% | -$0.20 |

Newest figures: `reports/live_attribution_<date>.md`, `reports/ledger_check_<date>.md`.

## The directive of 2026-12-26 (Addendum I)

Every known strategy tested, new combinations without stopping, the best ten trade real money, no idle cash. P&L above zero is good. The bars
in the table below no longer keep a strategy out of a slot; they rank it. State of the work: roadmap Stage AQ.

## Tests that ran since November (rules fixed first)

| test | result |
|---|---|
| eight strategy families on forward trades | 0 of 8 pass |
| stock Runner, 461 forward signals | -0.10% each, t -2.9: retired 12-12 |
| the five holders of December on sealed years | 0 of 5 pass |
| published-factor basket (now slot 3) | fail, then two passes on revised versions |
| Nasdaq GHM rule holding cash (now slot 1) | pass |
| buying at 10:00 instead of the open | pass, in use |
| nine option rules | 0 of 9 pass |
| stress battery on the four real-money slots | 1 of 4 passes (slot 3) |
| 101 published formulas | 0 of 50 pass |
| second market | 12 of 18 hold; slots 1, 2 and 5 do not |
| offers on both sides of 5-minute Bitcoin rounds | 0 of 8 pass |
| eight rules from "151 Trading Strategies" | 0 of 8 pass |
| seven precious metals rules | 0 of 7 pass; the seven run on paper and compete for any slot |

## Tests still running

| test | needs | decides |
|---|---|---|
| funding rule | 60 sessions from 12-24 without a 15% drop | about 2027-03-23 |
| regime engine | 60 sessions of shadow sizes | about 2027-03-23 |
| market timing dial | 120 sessions with outcomes | about April 2027 |
| index-ETF Runner (shadow) | 300 signals; 84 so far | open |
| stress gate on the holders | 20 nights; 2 so far | about 2027-01-20 |
| shortlist of ten, on paper | years, by the honest t | owner may decide earlier |
| funds that closed near their day's low, on paper | about 640 sessions from 12-28 | mid-2029 |

## The owner's decisions

1. When to fund the account with $1,000. The daily loss limit ($15) and the stock budget ($100) must then be raised.
2. Make the GitHub repository private (roadmap row AN).

## Limits that will not go away

- Dead companies are modelled, not real delisted prices.
- An earnings "beat" is measured against the year before; there is no analyst history.
- Free option data covers about 150 stocks a day.
- Stops cannot rest at the broker: they are judged on the daily close.

## What is built

| Phase / Stage | Built |
|---|---|
| 6 — Research integrity | Regression suite (221 files), ancestry, search freeze, truth sets, point-in-time universe, freshness gating, sealed holdout, experiment registry, random control, multiple-testing accounting, research integrity report (nightly) |
| 7–11 — League, library, value engine, promotion, operations | Versioned strategy league, scoreboard, research library, Knowledge Factory (Stage O), statement and valuation engines, Value Fund, stop conditions, daily loop, diagnostic funnel (Stage T) |
| 13 — Strategy Factory | Accounting (authoritative P&L, v3), 40+ template families, discovery, robustness, factory pipeline |
| A — Autonomous slots | Slot allocation, mandatory stop plans, slot trader (SIMULATION / SHADOW / LIVE), PDT and settled-funds rules, Robinhood MCP broker, split handler, book beta cap |
| C / M — Survivorship | Synthetic dead companies (generator v5c, graded per exit type), five loader modes, survivorship backtests in the ranking |
| K — Crypto | Trend grid, paper funds, slot trader with a resting stop — built, off |
| R — Options | Data, lab, paper funds, real-order engine for one long call/put — built, off |
| AB — Independent audit | Phases A–H; restated record; dependence-aware statistics; capital gate (shadow) |
| AC — Intraday Runners | Stock momentum runner: retired 12-12 on its own forward test. Index-ETF twin: shadow |
| AD — Profitability plan | Monthly review, quote fix, next-open paper engine, accounting v3, alpha bench, prediction service, allocator, timing dial, attribution, ledger check |
| AE — Code review | 258 -> 219 modules, daily run 73 -> 44 minutes, linter in the test suite |
| AF — Regime engine | Daily bull/bear reading and strategy map — shadow |
| AG, AJ, AL — Checks on the slots | Stress battery (on for newcomers), honest t and second-market check (recorded, change nothing) |
| AM — Published shortlist | 10 paper-written strategies, judged on paper since 12-25 |
