# Switching-fund slot stops — 2026-12-08 (`pair_stop_study_v1`)

A $100 slot following each fund's leg, with the stop varied. Fund switches at the next open; a stop fills at the stop (or the open if below); 5 sessions' wait after a stop; costs as the cost model. Live setting: fixed 6x ATR.

## nasdaq_1x

| stop | 2010-2019 CAGR | max DD | stops | 2020-latest CAGR | max DD | stops |
|---|---:|---:|---:|---:|---:|---:|
| none (the fund) | +7.4% | 37% | 0 | +7.1% | 47% | 0 |
| fixed 2x | +5.3% | 37% | 23 | +7.6% | 46% | 13 |
| fixed 3x | +8.3% | 37% | 12 | +6.2% | 48% | 10 |
| fixed 4x | +5.7% | 41% | 10 | +7.6% | 46% | 4 |
| fixed 6x **(live)** | +7.0% | 38% | 4 | +6.7% | 49% | 2 |
| fixed 8x | +6.5% | 40% | 2 | +7.5% | 47% | 1 |
| trailing 2x | -0.0% | 33% | 137 | -0.3% | 51% | 102 |
| trailing 3x | +4.8% | 33% | 67 | +4.6% | 41% | 49 |
| trailing 4x | +4.5% | 40% | 39 | +4.7% | 42% | 32 |
| trailing 6x | +6.9% | 39% | 17 | +4.5% | 49% | 16 |
| trailing 8x | +4.1% | 47% | 11 | +7.6% | 46% | 5 |

Adoptable under the registered rule (beats fixed 6x in both periods, drawdown no more than 5 points worse): **none**

## energy_2x

| stop | 2010-2019 CAGR | max DD | stops | 2020-latest CAGR | max DD | stops |
|---|---:|---:|---:|---:|---:|---:|
| none (the fund) | +0.0% | 83% | 0 | -28.0% | 98% | 0 |
| fixed 2x | -10.4% | 89% | 39 | -24.9% | 98% | 37 |
| fixed 3x | -3.5% | 81% | 17 | -24.3% | 98% | 20 |
| fixed 4x | -1.1% | 80% | 8 | -27.2% | 98% | 13 |
| fixed 6x **(live)** | +0.0% | 83% | 0 | -28.2% | 98% | 1 |
| fixed 8x | +0.0% | 83% | 0 | -28.0% | 98% | 0 |
| trailing 2x | -1.4% | 78% | 169 | -6.9% | 80% | 117 |
| trailing 3x | +5.9% | 83% | 94 | -31.2% | 97% | 78 |
| trailing 4x | +9.6% | 77% | 55 | -33.0% | 98% | 49 |
| trailing 6x | +3.2% | 76% | 22 | -28.6% | 98% | 19 |
| trailing 8x | +2.7% | 80% | 12 | -28.0% | 97% | 7 |

Adoptable under the registered rule (beats fixed 6x in both periods, drawdown no more than 5 points worse): **trailing 8x**

Caveats: 11 variants x 2 funds were looked at, so an adoptable cell is a lead, not proof; daily lows stand in for 5-minute monitoring (fills at the stop are slightly optimistic); each fund's rule was itself chosen on 2010-2019.
