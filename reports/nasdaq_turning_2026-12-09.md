# Nasdaq slot: anticipate or react — 2026-12-09 (`nasdaq_turning_points_v1`)

QQQ (up) / PSQ (down) / cash, signal on QQQ's close, trade at the next open, after modelled costs.

| rule | 2007-2019 CAGR | max DD | switches | 2020-latest CAGR | max DD | switches | in cash |
|---|---:|---:|---:|---:|---:|---:|---:|
| baseline (live) | +11.0% | 37% | 35 | +7.3% | 47% | 18 | 0% |
| ghm_blend | +4.1% | 31% | 75 | +9.1% | 34% | 37 | 32% |
| ghm_state | +11.6% | 43% | 13 | +12.7% | 43% | 9 | 0% |
| sma_50_200 | +5.4% | 38% | 17 | +15.1% | 29% | 7 | 0% |
| sma_10_50 | -5.8% | 73% | 84 | +1.3% | 40% | 46 | 0% |

Passes the registered rule (beats the live rule in both periods, above zero in both): **ghm_state**
