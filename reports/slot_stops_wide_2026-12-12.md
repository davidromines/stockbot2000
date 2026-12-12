# Wider stops for the real-money slots — 2026-12-12 (`slot_stops_wide_v1`)

Each slot holder's own stop against wider ATR stops; everything else unchanged. Net return per trade after costs, next-open fills; backtests include the synthetic dead companies; forward = the holder's own paper trades since 2026-09-28, replayed. Adoptable = better in both backtest windows (pooled t >= 2.58) and not worse forward. Research only: nothing live changed.

## paper:3bbab8aa2d72 (own stop 4.94x ATR)

| rule | 2016-2019 /trade | stopped | avg loss | 2020-2022 /trade | stopped | avg loss | forward /trade | avg loss | change vs own (16-19 / 20-22 / fwd) | adoptable |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| own stop | +1.05% | 4% | -8.92% | +0.36% | 8% | -13.16% | +2.65% | -3.68% |  |  |
| atr6 | +1.09% | 3% | -8.76% | +0.41% | 6% | -13.06% | +2.76% | -3.15% | +0.05% / +0.05% / +0.11% (t +1.3) | no |
| atr8 | +1.14% | 1% | -8.57% | +0.48% | 3% | -12.81% | +2.76% | -3.15% | +0.10% / +0.12% / +0.11% (t +1.5) | no |
| atr10 | +1.14% | 0% | -8.55% | +0.48% | 2% | -12.82% | +2.76% | -3.15% | +0.10% / +0.13% / +0.11% (t +1.3) | no |

## paper:4aa94ad90f91 (own stop 5x ATR)

| rule | 2016-2019 /trade | stopped | avg loss | 2020-2022 /trade | stopped | avg loss | forward /trade | avg loss | change vs own (16-19 / 20-22 / fwd) | adoptable |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| own stop | +0.53% | 6% | -6.90% | +0.71% | 11% | -10.54% | +2.92% | -4.26% |  |  |
| atr6 | +0.58% | 4% | -6.76% | +0.71% | 9% | -10.59% | +3.06% | -3.61% | +0.05% / +0.00% / +0.14% (t +1.1) | no |
| atr8 | +0.62% | 2% | -6.64% | +0.72% | 6% | -10.60% | +3.06% | -3.61% | +0.09% / +0.01% / +0.14% (t +0.9) | no |
| atr10 | +0.65% | 1% | -6.56% | +0.75% | 4% | -10.50% | +3.06% | -3.61% | +0.12% / +0.04% / +0.14% (t +1.1) | no |

## paper:904909908df5 (own stop 3.56x ATR)

| rule | 2016-2019 /trade | stopped | avg loss | 2020-2022 /trade | stopped | avg loss | forward /trade | avg loss | change vs own (16-19 / 20-22 / fwd) | adoptable |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| own stop | +0.31% | 11% | -10.65% | +0.59% | 15% | -11.71% | +1.96% | -11.32% |  |  |
| atr6 | +0.48% | 4% | -10.63% | +0.72% | 7% | -11.92% | +1.97% | -11.27% | +0.17% / +0.13% / +0.01% (t +2.4) | no |
| atr8 | +0.51% | 2% | -10.54% | +0.79% | 4% | -11.76% | +1.97% | -11.27% | +0.20% / +0.20% / +0.01% (t +2.2) | no |
| atr10 | +0.54% | 1% | -10.45% | +0.85% | 3% | -11.54% | +1.97% | -11.27% | +0.23% / +0.26% / +0.01% (t +2.4) | no |

## paper:b6a27e9712c6 (own stop 2.51x ATR)

| rule | 2016-2019 /trade | stopped | avg loss | 2020-2022 /trade | stopped | avg loss | forward /trade | avg loss | change vs own (16-19 / 20-22 / fwd) | adoptable |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| own stop | +0.18% | 10% | -4.63% | +0.27% | 8% | -5.39% | +0.56% | -3.02% |  |  |
| atr6 | +0.38% | 2% | -4.37% | +0.33% | 2% | -5.43% | +0.42% | -3.54% | +0.21% / +0.06% / -0.14% (t +2.9) | no |
| atr8 | +0.40% | 1% | -4.35% | +0.36% | 1% | -5.37% | +0.39% | -3.65% | +0.22% / +0.09% / -0.18% (t +3.2) | no |
| atr10 | +0.40% | 0% | -4.35% | +0.37% | 0% | -5.33% | +0.39% | -3.65% | +0.22% / +0.11% / -0.18% (t +3.4) | no |

## paper:cb04bcd1e73a (own stop 2.5x ATR)

| rule | 2016-2019 /trade | stopped | avg loss | 2020-2022 /trade | stopped | avg loss | forward /trade | avg loss | change vs own (16-19 / 20-22 / fwd) | adoptable |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| own stop | +0.19% | 9% | -5.72% | -0.01% | 12% | -7.95% | +2.14% | -5.68% |  |  |
| atr6 | +0.30% | 1% | -5.61% | -0.10% | 3% | -8.32% | +2.21% | -5.44% | +0.11% / -0.09% / +0.07% (t -0.1) | no |
| atr8 | +0.31% | 0% | -5.59% | -0.15% | 2% | -8.44% | +2.21% | -5.44% | +0.12% / -0.14% / +0.07% (t -0.3) | no |
| atr10 | +0.30% | 0% | -5.60% | -0.19% | 1% | -8.54% | +2.21% | -5.44% | +0.11% / -0.18% / +0.07% (t -0.6) | no |

Adoptable: none

## pair:nasdaq_ghm (the slot's ATR stop; 3x today)

| stop | 2007-2019 CAGR | max DD | stops | 2020-latest CAGR | max DD | stops |
|---|---:|---:|---:|---:|---:|---:|
| none (fund's own record, reference) | +12.0% | 43% | 0 | +12.4% | 43% | 0 |
| 3x (today) | +10.1% | 46% | 9 | +12.7% | 42% | 4 |
| 6x | +11.3% | 45% | 3 | +14.6% | 43% | 1 |
| 8x | +11.2% | 47% | 2 | +14.6% | 43% | 1 |
| 10x | +12.0% | 43% | 0 | +14.6% | 43% | 1 |

Adoptable: 6x, 8x, 10x; recommended: 10.0x

Recommended: no change for the Lab holders; pair:nasdaq_ghm: 10.0
