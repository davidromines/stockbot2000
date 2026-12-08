# What is profitable — 2026-12-08

Owner's question: with everything built, what makes money (net > 0.00%)? Real records only; no benchmark comparisons.
All figures queried from the database on 2026-12-08.

## Day trading (in and out the same day): nothing is profitable

| What | Record | Result |
|---|---|---|
| Stock Runner (live, real fills, $5) | 75 trades since 10-16 | -$0.18 |
| Twin-ETF Runner (live, real fills, $5) | 49 trades since 10-19 | -$0.02 |
| Runner signals (pre-registered prospective test) | stock 402 signals / twin 53 | -0.086% / -0.087% per signal |
| Same-day shadow book (6 rules, before costs) | 1,645 trades, 09-28 to 12-07 | every rule below zero: -0.04% to -0.27% per trade |
| Intraday rule replays on 1-minute bars (after costs) | Runner rules, market intraday momentum | every variant below zero |

## Live swing slots: lost money

27 closed trades, -$13.89 (stopped by the owner 12-08).

## Paper league: 29 strategies are profitable and consistent (all hold for days, not minutes)

126,113 closed paper trades (next-open fills, after modelled costs) average -3.89% per trade. Counting only trades
entered from 2026-09-28 (the Lab funds' entries before that were a replay), 810 funds have >= 30 trades on >= 10
separate days; 78 are above zero; **29 are above zero in both halves of their record** (28 Lab-search, 1
kf_mean_reversion). The strongest:

| strategy | trades | days | mean net / trade | winners | median | $ (paper) | $ without best trade | median hold |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Lab 94f5c5 (`paper:4aa94ad90f91`) | 143 | 38 | +2.61% | 76% | +2.11% | +74.51 | +68.58 | 5 days |
| Lab 68d491 (`paper:8b0b9f47a11b`) | 50 | 22 | +4.95% | 74% | +7.79% | +49.54 | +44.35 | 16 days |
| Lab 64fab4 (`paper:3bbab8aa2d72`) | 51 | 17 | +3.71% | 88% | +3.09% | +37.84 | +34.81 | 5 days |
| Lab d47b08 (`paper:cb04bcd1e73a`) | 60 | 34 | +2.76% | 75% | +3.33% | +33.17 | +30.37 | 6 days |
| Lab 599684 (`paper:904909908df5`) | 89 | 36 | +1.93% | 83% | +2.59% | +34.32 | +29.47 | 5 days |
| Lab 5bf2b8 (`paper:0a835460a7cf`) | 132 | 33 | +1.65% | 74% | +1.18% | +43.62 | +32.42 | 4 days |
| Lab 757dd5 (`paper:b6a27e9712c6`) | 142 | 19 | +1.05% | 66% | +0.82% | +29.68 | +27.55 | 1 day |

Each spreads its trades over 49-129 different stocks; most carry a take-profit (3-39%), a 2.5-5x ATR stop and a 6-30
session limit. They are the best of 810 strategies looked at, so some of this can be luck; the record is ~10 weeks.

**Why none of them trades:** `ranking.evidence_mode: backtest_first` scores on backtests only, and Lab-search
strategies have no admissible backtest, so the slots can never pick them.

## Extended hours (Robinhood's own order tool, checked 12-08)

`market_hours: extended_hours` (pre-/post-market) and `all_day_hours` (the 24 Hour Market) take LIMIT orders only, in
WHOLE shares. Dollar-amount and fractional orders work only in regular hours. The system holds no extended-hours price
history, so no strategy has been tested there.
