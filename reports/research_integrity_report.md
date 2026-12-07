# Research integrity report

Generated 2026-12-07T08:14:16+00:00 from the live database. Every figure is
queried, not remembered.

---

## What Stockbot2000 can currently prove

**Very little, and that is the honest headline.**

It can prove things about *itself*: that its simulator fills at the next
open, that its null matches its simulator's fill convention, that its
risk engine rejects unmeasured values, that eleven historical measurement
bugs do not recur. Those are real and they are verified by a regression
suite that has been shown to fail when a defect is reintroduced.

It cannot prove that any strategy makes money.

## What it cannot prove

| Claim | Status |
|---|---|
| Any strategy has a tradeable edge | **unproven** |
| The classifier's AUC 0.63 converts to profit | **refuted** — gross negative under next-open fills |
| ETF switching beats holding | **refuted** — loses to buy-and-hold on every index pair |
| Published technical rules beat the null | **refuted** — 0 of 20 |
| Fundamental screens beat the index | **refuted** — best is 7 of 15 windows |
| Crash-buying works | **refuted** — 5 of 5 forward funds negative |

## Biases that remain

**Survivorship, measured per date rather than estimated:**

| date | knowable | priced | coverage |
|---|---:|---:|---:|
| 2008-06-30 | 3,000 | 679 | **22.6%** |
| 2012-06-29 | 2,487 | 831 | 33.4% |
| 2016-06-30 | 2,490 | 1,035 | 41.6% |
| 2020-06-30 | 2,568 | 1,436 | 55.9% |
| 2024-06-28 | 2,133 | 1,786 | **83.7%** |

Of 9,464 delisted listings on record, 553 have price data. The rest are invisible to every backtest here.

The monotonic climb toward the present is the signature of the bias:
survivors keep their history, the dead do not.

**Seed contamination.** Of the validation survivors classified so far,
**423 of 950 (44.5%)** carry a
hand-written seed's discriminating constant and are therefore not
independent discoveries.

## How many research trials have occurred

| | |
|---|---:|
| evaluations | 1,039,345 |
| promotion decisions | 10,619 |
| backtest runs | 1 |
| **total trials** | **1,049,984** |
| unique structures | 126,652 |
| effective (estimate) | 364,668 |

**The best of pure noise at this count scores about 5.27 standard errors.** A survivor must clear that, not
merely be positive. No survivor currently does.

### What random strategies actually look like here

That bar is theoretical — it assumes the trial statistics are standard normal, which Sharpes computed off a few hundred trades
are not. So the same question is also asked empirically, by running never-evolved random genomes through the identical panel, cost
model, null surface and gate a real candidate faces.

| | |
|---|---:|
| random genomes measured | 1,575 |
| passed the validation gate | 3 (0.2%) |
| best Sharpe achieved by noise | **1.14** |
| best P&L achieved by noise | **$14,893** |
| 95th percentile Sharpe | 0.18 |

The best of 1,575 strategies known to be worthless made $14,893 in this simulator. That figure is the reason
no backtest number in this document should be read as a finding on its own.

Search mode is **FROZEN**.

## What is in forward testing, and for how long

2957 strategy funds and 5 pair funds, 126,463 closed paper trades.

| fund | family | started | return |
|---|---|---|---:|
| Lab 94f5c5: ((rank(roc_10) > 0.4248 and atr_14 > 0.5) and rs | lab_search | 2026-09-24 | +17.78% |
| Rising 200 · Stop 2.5 | momentum | 2026-09-04 | +15.38% |
| The Joint Distribution of Value and Profitability: Internati | kf_hybrid | 2026-09-29 | +12.35% |
| The Joint Distribution of Value and Profitability: Internati | kf_hybrid | 2026-09-29 | +12.35% |
| An Investment-Based Investigation of Mutual Fund Performance | kf_factor | 2026-09-25 | +11.98% |
| Lab 11d6be: ((rank(roc_10) > 0.5295 and price_above_sma200 < | lab_search | 2026-09-24 | +11.87% |
| The Joint Distribution of Value and Profitability: Internati | kf_hybrid | 2026-09-29 | +11.82% |
| The Joint Distribution of Value and Profitability: Internati | kf_hybrid | 2026-09-29 | +11.66% |
| kf_factor v2 (longer_hold) | kf_factor | 2026-11-18 | +11.39% |
| Lab 68d491: ((rank(rsi_14) > 0.7 and price_above_sma50 < 0.5 | lab_search | 2026-09-24 | +11.38% |
| An Investment-Based Investigation of Mutual Fund Performance | kf_factor | 2026-09-30 | +10.82% |
| Lab c3ad60: ((rank(roc_10) > 0.7 or crosses_above(price_abov | lab_search | 2026-09-24 | +10.78% |
| Product market competition, R&D investment, and stock return | kf_fundamental | 2026-09-25 | +10.75% |
| The Joint Distribution of Value and Profitability: Internati | kf_hybrid | 2026-09-25 | +10.69% |
| The Profitability Premium: Macroeconomic Risks or Expectatio | kf_quality | 2026-09-25 | +10.69% |
| ACCRUALS, CASH FLOWS AND THE POST-EARNINGS ANNOUNCEMENT DRIF | kf_earnings_surprise | 2026-09-25 | +9.91% |
| An Investment-Based Investigation of Mutual Fund Performance | kf_factor | 2026-09-30 | +9.87% |
| Lab 5bf2b8: ((rank(rsi_14) > 0.7 and price_above_sma50 < 0.5 | lab_search | 2026-09-24 | +9.72% |
| Lab 7f2aff: ((rank(bb_pct) > 0.4717 and golden_cross < 0.5)  | lab_search | 2026-09-24 | +9.58% |
| kf_fundamental v2 (longer_hold) | kf_fundamental | 2026-09-29 | +9.14% |
| Lab b64eeb: ((rank(roc_10) > 0.7 and atr_14 > 0.5) and rsi_1 | lab_search | 2026-09-24 | +9.06% |
| Lab ee213f: ((rank(roc_10) > 0.5459 and price_above_sma200 < | lab_search | 2026-09-24 | +8.74% |
| kf_reversal v2 (longer_hold) | kf_reversal | 2026-11-18 | +8.58% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-11-25 | +8.57% |
| Lab 849cdc: ((rank(roc_10) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +8.56% |
| Lab 64fab4: ((rank(bb_pct) > 0.5461 and chaikin_osc < 0.4734 | lab_search | 2026-09-24 | +8.40% |
| An Investment-Based Investigation of Mutual Fund Performance | kf_factor | 2026-09-30 | +8.34% |
| An Investment-Based Investigation of Mutual Fund Performance | kf_factor | 2026-09-30 | +8.32% |
| An Investment-Based Investigation of Mutual Fund Performance | kf_factor | 2026-09-30 | +8.32% |
| macd_trend_confirmed · reproduction · holding_period 0.5 | kf_trend | 2026-10-19 | +8.29% |
| Lab d47b08: ((rank(stoch_d) > 0.7 and price_above_sma200 < 0 | lab_search | 2026-09-24 | +8.27% |
| Lab 9ca03b: ((rank(stoch_d) > 0.7 and vol_ratio > 0.5) and r | lab_search | 2026-09-24 | +8.26% |
| Lab 992c0b: ((rank(roc_10) > 0.3247 and pct_off_52w_low > 0. | lab_search | 2026-09-24 | +8.20% |
| Lab ba1546: ((rank(cci_20) > 0.69 and bb_pct < 0.5) and rsi_ | lab_search | 2026-09-24 | +8.20% |
| Lab 418761: ((rank(adx_14) > 0.7 and pct_off_52w_low > 0.5)  | lab_search | 2026-09-24 | +8.16% |
| macd_trend_confirmed · reproduction · stop 1.0 | kf_trend | 2026-10-19 | +8.07% |
| Lab f6960c: ((rank(roc_10) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +8.04% |
| macd_trend_confirmed · reproduction · exit 3.0 | kf_trend | 2026-10-19 | +7.94% |
| macd_trend_confirmed · reproduction · holding_period 2.0 | kf_trend | 2026-10-19 | +7.94% |
| kf_value v2 (longer_hold) | kf_value | 2026-09-25 | +7.79% |
| Lab 757dd5: ((rank(rsi_14) > 0.7 and price_above_sma50 < 0.5 | lab_search | 2026-09-24 | +7.56% |
| Lab f2bdc1: not((rank(stoch_d) < 0.5451 or (crosses_below(cc | lab_search | 2026-09-24 | +7.54% |
| Lab 55718e: not((rank(stoch_d) < 0.5555 or (cci_20 > bb_pct  | lab_search | 2026-09-24 | +7.49% |
| An Investment-Based Investigation of Mutual Fund Performance | kf_factor | 2026-09-30 | +7.44% |
| macd_trend_confirmed · reproduction · stop -1.0 | kf_trend | 2026-10-19 | +7.35% |
| Lab ceef9a: ((rank(pct_of_52w_high) > 0.6337 and price_above | lab_search | 2026-09-24 | +7.22% |
| fcf_to_price v1 | fcf_to_price | 2026-09-24 | +7.15% |
| Lab f41676: ((rank(roc_10) > 0.5009 and atr_14 > 0.5) and rs | lab_search | 2026-09-24 | +7.14% |
| kf_momentum v3 (trend_filter) | kf_momentum | 2026-11-25 | +7.12% |
| The role of accruals in predicting future cash flows and sto | kf_quality | 2026-09-29 | +7.10% |
| Lab dbc90f: ((rank(roc_10) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +7.01% |
| Lab 234240: ((rank(roc_10) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +6.98% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-11-24 | +6.89% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-11-25 | +6.89% |
| Lab 8747c2: ((rank(roc_10) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +6.79% |
| fcf_to_price v1 | fcf_to_price | 2026-09-24 | +6.68% |
| kf_hybrid v2 (longer_hold) | kf_hybrid | 2026-11-25 | +6.57% |
| kf_hybrid v2 (longer_hold) | kf_hybrid | 2026-11-25 | +6.53% |
| Lab 27540c: ((rank(stoch_k) > 0.7 and atr_14 > 0.3281) and r | lab_search | 2026-09-24 | +6.53% |
| Lab 6d874e: ((rank(roc_10) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +6.51% |
| Lab 30da7c: ((rank(bb_pct) > 0.6915 and atr_14 > 0.6782) and | lab_search | 2026-09-24 | +6.44% |
| Lab d31437: ((rank(bb_pct) > 0.4672 and bb_pct < 0.4846) and | lab_search | 2026-09-24 | +6.31% |
| Lab a5f26c: ((rank(roc_10) > 0.5226 and price_above_sma200 < | lab_search | 2026-09-24 | +6.30% |
| Lab e0d647: ((rank(roc_10) > 0.7 or crosses_below(atr_14, 0. | lab_search | 2026-09-24 | +6.22% |
| The Stock Market Valuation of Research and Development Expen | kf_fundamental | 2026-10-08 | +6.14% |
| kf_factor v2 (longer_hold) | kf_factor | 2026-11-19 | +6.07% |
| Lab 160c3d: ((rank(rsi_14) > 0.3097 and golden_cross < 0.5)  | lab_search | 2026-09-24 | +6.01% |
| Asset growth effect · reproduction · stop -1.0 | kf_fundamental | 2026-09-25 | +5.95% |
| Value Quality hold=60 q=0.7 stop=3 | value_quality | 2026-09-24 | +5.95% |
| Lab 87bcf2: ((rank(roc_10) > 0.6438 and vol_ratio > 0.5) and | lab_search | 2026-09-24 | +5.89% |
| The Joint Distribution of Value and Profitability: Internati | kf_hybrid | 2026-09-29 | +5.86% |
| kf_trend v2 (longer_hold) | kf_trend | 2026-10-12 | +5.84% |
| Lab 5e13ad: ((rank(roc_10) > 0.7 and vol_ratio > 0.5) and rs | lab_search | 2026-09-24 | +5.83% |
| Lab 79e0f8: not((rank(stoch_d) < 0.5353 or (crosses_below(bb | lab_search | 2026-09-24 | +5.81% |
| macd_trend_confirmed · reproduction | kf_trend | 2026-09-25 | +5.78% |
| Lab 50504c: ((rank(roc_10) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +5.78% |
| Lab 759c4e: ((rank(obv_rising) > 0.3368 and pct_off_52w_low  | lab_search | 2026-09-24 | +5.69% |
| Lab 2d70a2: ((rank(bb_pct) > 0.7 and obv_rising < 0.5) and r | lab_search | 2026-09-24 | +5.58% |
| kf_momentum v3 (trend_filter) | kf_momentum | 2026-11-27 | +5.55% |
| Lab 2cc415: ((rank(rsi_14) > 0.7 and price_above_sma50 < 0.5 | lab_search | 2026-09-24 | +5.50% |
| kf_hybrid v2 (longer_hold) | kf_hybrid | 2026-09-29 | +5.50% |
| Lab f3e4b1: not((rank(stoch_d) < 0.5893 or (cci_20 > roc_10  | lab_search | 2026-09-24 | +5.43% |
| An Investment-Based Investigation of Mutual Fund Performance | kf_factor | 2026-09-30 | +5.42% |
| Lab 88f921: not((rank(stoch_d) < 0.5693 or (cci_20 > vol_rat | lab_search | 2026-09-24 | +5.37% |
| Lab 58438d: ((rank(bb_pct) > 0.7084 and atr_14 > 0.4989) and | lab_search | 2026-09-24 | +5.31% |
| kf_liquidity v2 (longer_hold) | kf_liquidity | 2026-11-18 | +5.27% |
| bollinger_reversion · reproduction · universe large_cap | kf_mean_reversion | 2026-10-05 | +5.20% |
| macd_trend_confirmed · reproduction · universe large_cap | kf_trend | 2026-10-19 | +5.19% |
| Lab 8de481: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +5.17% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-11-17 | +5.16% |
| fcf_to_price v1 | fcf_to_price | 2026-09-24 | +5.16% |
| rsi_oversold · reproduction · holding_period 2.0 | kf_mean_reversion | 2026-10-02 | +5.15% |
| kf_fundamental v2 (longer_hold) | kf_fundamental | 2026-11-25 | +5.14% |
| Standardized Unexpected Earnings · reproduction · holding_pe | kf_earnings_surprise | 2026-09-25 | +5.12% |
| Lab b0c3dd: ((rank(rsi_14) > 0.2688 and drawdown_200 > 0.326 | lab_search | 2026-09-24 | +5.04% |
| bollinger_breakout · reproduction · universe large_cap | kf_breakout | 2026-10-01 | +5.03% |
| kf_liquidity v1 | kf_liquidity | 2026-09-24 | +5.02% |
| Driven to Distraction: Extraneous Events and Underreaction t | kf_earnings_surprise | 2026-09-25 | +4.98% |
| Lab f62609: ((rank(rsi_14) > 0.4573 and chaikin_osc < 0.5) a | lab_search | 2026-09-24 | +4.93% |
| Lab 09e42a: not((rank(stoch_d) < 0.5384 or (cci_20 > vol_rat | lab_search | 2026-09-24 | +4.88% |
| fcf_to_price v1 | fcf_to_price | 2026-09-24 | +4.84% |
| Lab dbe19d: ((rank(rsi_14) > 0.4564 and price_above_sma200 < | lab_search | 2026-09-24 | +4.82% |
| Asset growth effect · reproduction · stop 1.0 | kf_fundamental | 2026-09-25 | +4.74% |
| kf_low_volatility v2 (longer_hold) | kf_low_volatility | 2026-11-06 | +4.72% |
| Lab b98ec5: not((rank(macd) < 0.805 or (cci_20 > macd_hist o | lab_search | 2026-09-24 | +4.72% |
| Lab e0f581: ((rank(stoch_d) > 0.7 and price_above_sma200 < 0 | lab_search | 2026-09-24 | +4.63% |
| Lab 68bfa9: ((rank(cci_20) > 0.4968 and drawdown_200 > 0.401 | lab_search | 2026-09-24 | +4.57% |
| Earnings, Business Cycle and Stock Returns · reproduction ·  | kf_earnings_surprise | 2026-10-02 | +4.57% |
| Lab 0ec62b: ((rank(bb_pct) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +4.55% |
| Lab 1d7e19: ((rank(rsi_14) > 0.7467 and price_above_sma200 < | lab_search | 2026-09-24 | +4.54% |
| Lab c9270c: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +4.52% |
| The Profitability Premium: Macroeconomic Risks or Expectatio | kf_quality | 2026-10-14 | +4.49% |
| Why do Predicted Stock Issuers Earn Low · reproduction · sto | kf_fundamental | 2026-10-07 | +4.48% |
| Lab 7c43d1: not((rank(stoch_d) < 0.5615 or (cci_20 > macd_hi | lab_search | 2026-09-24 | +4.45% |
| kf_hybrid v2 (longer_hold) | kf_hybrid | 2026-11-30 | +4.41% |
| IMPACT OF CASH HOLDINGS ON INVESTMENT VALUE · reproduction | kf_value | 2026-09-25 | +4.37% |
| Value Quality hold=60 q=0.8 stop=3 | value_quality | 2026-09-24 | +4.34% |
| Asset growth effect · reproduction · exit 3.0 | kf_fundamental | 2026-09-25 | +4.32% |
| Asset growth effect · reproduction · holding_period 0.5 | kf_fundamental | 2026-09-25 | +4.32% |
| Market Power, Technology Shocks, and the Profitability Premi | kf_quality | 2026-09-25 | +4.32% |
| Earnings Yield hold=40 q=0.9 stop=5 | earnings_yield | 2026-09-24 | +4.32% |
| kf_low_volatility v2 (longer_hold) | kf_low_volatility | 2026-11-20 | +4.30% |
| bollinger_reversion · reproduction · holding_period 2.0 | kf_mean_reversion | 2026-10-05 | +4.29% |
| Lab e95a8a: ((rank(rsi_14) > 0.4688 and price_above_sma200 < | lab_search | 2026-09-24 | +4.20% |
| Value Quality Momentum hold=20 q=0.7 stop=3 | value_quality_momentum | 2026-09-24 | +4.18% |
| Lab abbbd7: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +4.16% |
| Earnings, Business Cycle and Stock Returns · reproduction | kf_earnings_surprise | 2026-09-25 | +4.15% |
| Lab de9248: ((rank(rsi_14) > 0.5282 and price_above_sma200 < | lab_search | 2026-09-24 | +4.14% |
| macd_trend_confirmed · reproduction · universe liquid | kf_trend | 2026-10-19 | +4.11% |
| Lab 075986: ((rank(rsi_14) > 0.5009 and drawdown_200 > 0.427 | lab_search | 2026-09-24 | +4.08% |
| Earnings Yield hold=40 q=0.9 stop=3 | earnings_yield | 2026-09-24 | +3.96% |
| Lab ea3656: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +3.94% |
| Lab 9b46ea: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +3.91% |
| Lab 114a22: not((rank(stoch_k) < 0.6134 or (crosses_below(cc | lab_search | 2026-09-24 | +3.90% |
| The role of accruals in predicting future cash flows and sto | kf_quality | 2026-09-29 | +3.86% |
| Lab c6d07c: ((rank(obv_rising) > 0.4238 and drawdown_200 > 0 | lab_search | 2026-09-24 | +3.86% |
| Lab 6bef5d: ((rank(roc_10) > 0.2336 and pct_off_52w_low > 0. | lab_search | 2026-09-24 | +3.83% |
| Agency Theory of Overvalued Equity as an · reproduction · un | kf_fundamental | 2026-09-28 | +3.80% |
| The Stock Market Valuation of Research and Development Expen | kf_fundamental | 2026-10-08 | +3.78% |
| The Stock Market Valuation of Research and Development Expen | kf_fundamental | 2026-10-08 | +3.78% |
| The role of accruals in predicting future cash flows and sto | kf_quality | 2026-09-29 | +3.76% |
| The role of accruals in predicting future cash flows and sto | kf_quality | 2026-09-29 | +3.76% |
| The role of accruals in predicting future cash flows and sto | kf_quality | 2026-09-29 | +3.76% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-11-04 | +3.71% |
| Finding Consistent Trends with Strong Momentum – Rsi for Tre | kf_momentum | 2026-10-29 | +3.70% |
| Lab 129ea6: ((rank(rsi_14) > 0.6701 and price_above_sma200 < | lab_search | 2026-09-24 | +3.63% |
| The Profitability Premium: Macroeconomic Risks or Expectatio | kf_quality | 2026-10-14 | +3.62% |
| The Profitability Premium: Macroeconomic Risks or Expectatio | kf_quality | 2026-10-14 | +3.62% |
| Analog Top hold=20 q=0.95 stop=2.5 | analog_top | 2026-09-24 | +3.62% |
| Lab 40040c: not((rank(stoch_d) < 0.6072 or (crosses_below(cc | lab_search | 2026-09-24 | +3.61% |
| Lab 1102a3: ((rank(rsi_14) > 0.4929 and atr_14 > 0.5) and rs | lab_search | 2026-09-24 | +3.61% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-11-23 | +3.57% |
| Lab e7ebbf: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +3.57% |
| kf_momentum v3 (trend_filter) | kf_momentum | 2026-11-27 | +3.56% |
| kf_fundamental v1 | kf_fundamental | 2026-09-24 | +3.56% |
| Lab 599684: ((rank(roc_10) > 0.6246 and atr_14 > 0.5) and rs | lab_search | 2026-09-24 | +3.55% |
| Lab b71ef8: ((rank(rsi_14) > 0.8594 and macd_signal < 0.5) a | lab_search | 2026-09-24 | +3.50% |
| Lab 638832: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +3.49% |
| The Profitability Premium: Macroeconomic Risks or Expectatio | kf_quality | 2026-10-14 | +3.47% |
| Payday Anomaly · reproduction | kf_seasonality | 2026-09-25 | +3.44% |
| Lab 559d7e: ((rank(rsi_14) > 0.3436 and drawdown_200 > 0.326 | lab_search | 2026-09-24 | +3.44% |
| Lab b9e50d: ((rank(rsi_14) > 0.4532 and price_above_sma200 < | lab_search | 2026-09-24 | +3.42% |
| Lab 557cc1: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +3.41% |
| Left-Tail Momentum: Underreaction to Bad News, Costly Arbitr | kf_reversal | 2026-10-13 | +3.38% |
| Lab 0a3f30: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +3.37% |
| Lab db235d: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +3.37% |
| turtle_with_volume · reproduction | kf_breakout | 2026-09-25 | +3.33% |
| Short- and Long-Horizon Behavioral Factors · reproduction ·  | kf_factor | 2026-10-08 | +3.33% |
| A December Effect with Tax-Gain Selling? · reproduction | kf_seasonality | 2026-09-25 | +3.32% |
| kf_seasonality v2 (longer_hold) | kf_seasonality | 2026-10-09 | +3.32% |
| Lab 37a2df: not((rank(stoch_d) < 0.5082 or (cci_20 > rsi_14  | lab_search | 2026-09-24 | +3.32% |
| Defensive · reproduction | kf_low_volatility | 2026-09-25 | +3.32% |
| Lab 82731d: ((rank(macd_hist) > 0.438 and pct_off_52w_low >  | lab_search | 2026-09-24 | +3.30% |
| Lab 4a391c: crosses_above(pct_change(golden_cross, 50), bb_p | lab_search | 2026-09-24 | +3.29% |
| Frog in the Pan: Continuous Information and Momentum · repro | kf_momentum | 2026-10-23 | +3.19% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-11-11 | +3.14% |
| Lab 675592: ((rank(rsi_14) > 0.6587 and price_above_sma200 < | lab_search | 2026-09-24 | +3.10% |
| The Valuation of Loss Firms: A Stock Market Perspective · re | kf_value | 2026-10-01 | +3.09% |
| Does return dispersion explain the accrual and investment an | kf_factor | 2026-09-25 | +3.07% |
| Fundamental Momentum hold=40 n=63 stop=3 | fundamental_momentum | 2026-09-24 | +3.06% |
| Lab db0c37: ((rank(bb_pct) > 0.56 and chaikin_osc < 0.4734)  | lab_search | 2026-09-24 | +2.96% |
| kf_trend v2 (longer_hold) | kf_trend | 2026-11-17 | +2.96% |
| Lab d41f47: not(((chaikin_osc > -952682 or willr_14 > -94.59 | lab_search | 2026-09-24 | +2.93% |
| Driven to Distraction: Extraneous Events and Underreaction t | kf_earnings_surprise | 2026-09-25 | +2.92% |
| Lab 5c753c: ((rank(drawdown_200) < 0.7 and pct_off_52w_low > | lab_search | 2026-09-24 | +2.92% |
| Why do Predicted Stock Issuers Earn Low · reproduction · uni | kf_fundamental | 2026-10-07 | +2.89% |
| kf_seasonality v2 (longer_hold) | kf_seasonality | 2026-09-28 | +2.89% |
| The Magic Formula: Value, Profitability, and the Cross Secti | kf_hybrid | 2026-09-25 | +2.88% |
| Earnings Yield hold=60 q=0.9 stop=5 | earnings_yield | 2026-09-24 | +2.87% |
| Lab a213d2: ((rank(price_above_sma200) > 0.4638 and golden_c | lab_search | 2026-09-24 | +2.85% |
| Price Earnings Anomaly · reproduction | kf_value | 2026-09-25 | +2.85% |
| Buyback hold=40 iss=-0.03 stop=5 | buyback | 2026-09-24 | +2.83% |
| Analog Top hold=10 q=0.95 stop=2.5 | analog_top | 2026-09-24 | +2.83% |
| Asset growth effect · reproduction · universe large_cap | kf_fundamental | 2026-09-25 | +2.82% |
| Factoring Profitability · reproduction · holding_period 0.5 | kf_quality | 2026-09-30 | +2.80% |
| The role of accruals in predicting future cash flows and sto | kf_quality | 2026-09-29 | +2.79% |
| Buyback hold=60 iss=-0.03 stop=5 | buyback | 2026-09-24 | +2.79% |
| buyback v2 (longer_hold) | buyback | 2026-09-24 | +2.79% |
| buyback v2 (longer_hold) | buyback | 2026-09-24 | +2.79% |
| Lab a05464: ((rank(rsi_14) > 0.4233 and price_above_sma200 < | lab_search | 2026-09-24 | +2.76% |
| Buyback hold=60 iss=-0.03 stop=3 | buyback | 2026-09-24 | +2.73% |
| buyback v2 (longer_hold) | buyback | 2026-09-24 | +2.73% |
| buyback v2 (longer_hold) | buyback | 2026-09-24 | +2.73% |
| ACCRUALS, CASH FLOWS AND THE POST-EARNINGS ANNOUNCEMENT DRIF | kf_earnings_surprise | 2026-09-25 | +2.71% |
| ACCRUALS, CASH FLOWS AND THE POST-EARNINGS ANNOUNCEMENT DRIF | kf_earnings_surprise | 2026-09-25 | +2.71% |
| ACCRUALS, CASH FLOWS AND THE POST-EARNINGS ANNOUNCEMENT DRIF | kf_earnings_surprise | 2026-09-25 | +2.71% |
| kf_earnings_surprise v1 | kf_earnings_surprise | 2026-09-24 | +2.71% |
| The Valuation of Loss Firms: A Stock Market Perspective · re | kf_value | 2026-10-01 | +2.68% |
| ACCRUAL ANOMALY AND IDIOSYNCRATIC RISK: INTERNATIONAL EVIDEN | kf_quality | 2026-10-15 | +2.68% |
| ACCRUAL ANOMALY AND IDIOSYNCRATIC RISK: INTERNATIONAL EVIDEN | kf_quality | 2026-10-15 | +2.68% |
| Lab 67f06d: ((rank(roc_10) > 0.7 and vol_ratio > 0.5) and rs | lab_search | 2026-09-24 | +2.67% |
| Lab 6373a1: ((rank(rsi_14) > 0.484 and golden_cross < 0.5) a | lab_search | 2026-09-24 | +2.66% |
| Lab 95b1ea: ((rank(rsi_14) > 0.7 and chaikin_osc < 0.5) and  | lab_search | 2026-09-24 | +2.66% |
| Lab 2edc69: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +2.61% |
| kf_factor v2 (longer_hold) | kf_factor | 2026-09-30 | +2.60% |
| Lab 2dbd3f: not((rank(stoch_k) < 0.6134 or (crosses_above(cc | lab_search | 2026-09-24 | +2.60% |
| Lab 6ca468: ((rank(drawdown_200) < 0.7 and pct_off_52w_low > | lab_search | 2026-09-24 | +2.58% |
| Earnings management and the post-earnings announcement drift | kf_earnings_surprise | 2026-10-06 | +2.56% |
| Low Investment hold=40 q=0.1 stop=3 | low_investment | 2026-09-24 | +2.55% |
| The Valuation of Loss Firms: A Stock Market Perspective · re | kf_value | 2026-09-25 | +2.52% |
| rsi_oversold · reproduction · universe large_cap | kf_mean_reversion | 2026-10-02 | +2.51% |
| trend_following_adx · reproduction · exit 3.0 | kf_trend | 2026-10-19 | +2.50% |
| trend_following_adx · reproduction · holding_period 0.5 | kf_trend | 2026-10-19 | +2.50% |
| trend_following_adx · reproduction · holding_period 2.0 | kf_trend | 2026-10-19 | +2.50% |
| trend_following_adx · reproduction · universe liquid | kf_trend | 2026-10-19 | +2.50% |
| The Valuation of Loss Firms: A Stock Market Perspective · re | kf_value | 2026-10-01 | +2.50% |
| rsi_oversold · reproduction · exit 3.0 | kf_mean_reversion | 2026-10-02 | +2.49% |
| rsi_oversold · reproduction · universe liquid | kf_mean_reversion | 2026-10-02 | +2.49% |
| Value Quality hold=60 q=0.8 stop=5 | value_quality | 2026-09-24 | +2.47% |
| kf_mean_reversion v2 (longer_hold) | kf_mean_reversion | 2026-11-04 | +2.46% |
| Lab 90357b: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +2.45% |
| kf_fundamental v2 (longer_hold) | kf_fundamental | 2026-10-09 | +2.44% |
| Lab 3d273d: ((rank(rsi_14) > 0.4864 and chaikin_osc < 0.5) a | lab_search | 2026-09-24 | +2.44% |
| Lab 819a39: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +2.43% |
| Lab b6655c: ((rank(price_above_sma50) > 0.427 or roc_10 > 0. | lab_search | 2026-09-24 | +2.40% |
| Buyback hold=40 iss=-0.03 stop=3 | buyback | 2026-09-24 | +2.40% |
| Lab 08feca: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +2.40% |
| kf_trend v3 (trend_filter) | kf_trend | 2026-10-23 | +2.39% |
| Lab 6ac2aa: ((rank(obv_rising) > 0.3415 and pct_off_52w_low  | lab_search | 2026-09-24 | +2.37% |
| The Low Volatility Anomaly in Equity Sectors – 10 Years Late | kf_low_volatility | 2026-09-25 | +2.35% |
| Lab 127fc3: ((rank(pct_of_52w_high) > 0.6582 and price_above | lab_search | 2026-09-24 | +2.35% |
| Lab 428fae: ((rank(cci_20) > 0.4678 and crosses_below(vol_ra | lab_search | 2026-09-24 | +2.32% |
| Lab 17cb9e: ((rank(pct_off_52w_low) > 0.9258 and atr_14 > 0. | lab_search | 2026-09-24 | +2.29% |
| Why do Predicted Stock Issuers Earn Low · reproduction · uni | kf_fundamental | 2026-10-07 | +2.28% |
| Low-risk effect: evidence, explanations and approaches to en | kf_low_volatility | 2026-09-25 | +2.26% |
| Extrapolators at the Gate: Market-wide Misvaluation and the  | kf_value | 2026-10-14 | +2.26% |
| Lab cfb634: ((rank(roc_10) > 0.7 and atr_14 > 0.4193) and rs | lab_search | 2026-09-24 | +2.25% |
| Lab ce5b8a: ((rank(macd) > 0.7 and price_above_sma200 < 0.5) | lab_search | 2026-09-24 | +2.24% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-11-24 | +2.22% |
| Why do Predicted Stock Issuers Earn Low · reproduction · exi | kf_fundamental | 2026-10-07 | +2.21% |
| Why do Predicted Stock Issuers Earn Low · reproduction · hol | kf_fundamental | 2026-10-07 | +2.21% |
| Why do Predicted Stock Issuers Earn Low · reproduction · hol | kf_fundamental | 2026-10-07 | +2.21% |
| Lab 36c09a: ((rank(roc_10) > 0.7667 and vol_ratio > 0.5) and | lab_search | 2026-09-24 | +2.20% |
| Why do Predicted Stock Issuers Earn Low · reproduction · sto | kf_fundamental | 2026-10-07 | +2.17% |
| Agency Theory of Overvalued Equity as an · reproduction · st | kf_fundamental | 2026-09-28 | +2.15% |
| Replicating Private Equity with Value Investing, Homemade Le | kf_value | 2026-10-16 | +2.14% |
| Replicating Private Equity with Value Investing, Homemade Le | kf_value | 2026-10-16 | +2.14% |
| Replicating Private Equity with Value Investing, Homemade Le | kf_value | 2026-10-16 | +2.14% |
| Lab 62b7a1: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +2.13% |
| Lab e26331: ((rank(rsi_14) > 0.7 and chaikin_osc < 0.5) and  | lab_search | 2026-09-24 | +2.09% |
| ACCRUALS, CASH FLOWS AND THE POST-EARNINGS ANNOUNCEMENT DRIF | kf_earnings_surprise | 2026-09-25 | +2.08% |
| Low Investment hold=40 q=0.1 stop=5 | low_investment | 2026-09-24 | +2.08% |
| Earnings Yield hold=60 q=0.9 stop=3 | earnings_yield | 2026-09-24 | +2.07% |
| Value Quality Momentum hold=40 q=0.6 stop=3 | value_quality_momentum | 2026-09-24 | +2.05% |
| trend_following_adx · reproduction · stop -1.0 | kf_trend | 2026-10-19 | +2.05% |
| Lab d5329f: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +2.03% |
| Equity Performance of Zero Debt Firms vis-àvis Their Leverag | kf_quality | 2026-10-13 | +2.03% |
| Equity Performance of Zero Debt Firms vis-àvis Their Leverag | kf_quality | 2026-10-13 | +2.03% |
| Equity Performance of Zero Debt Firms vis-àvis Their Leverag | kf_quality | 2026-10-13 | +2.03% |
| Lab d42ad7: ((rank(rsi_14) > 0.4788 and chaikin_osc < 0.4258 | lab_search | 2026-09-24 | +2.02% |
| Lab 93d65a: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +2.02% |
| Value Quality Momentum hold=20 q=0.7 stop=4 | value_quality_momentum | 2026-09-24 | +2.00% |
| bollinger_reversion · reproduction · exit 3.0 | kf_mean_reversion | 2026-10-05 | +1.99% |
| bollinger_reversion · reproduction · stop 1.0 | kf_mean_reversion | 2026-10-05 | +1.98% |
| Breakout 52W hold=20 near=0.97 stop=3 | breakout_52w | 2026-09-24 | +1.98% |
| breakout_52w v2 (longer_hold) | breakout_52w | 2026-09-24 | +1.98% |
| Lab aaa868: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +1.97% |
| ACCRUAL ANOMALY AND IDIOSYNCRATIC RISK: INTERNATIONAL EVIDEN | kf_quality | 2026-10-15 | +1.97% |
| kf_fundamental v2 (longer_hold) | kf_fundamental | 2026-11-17 | +1.97% |
| Lab c76e27: ((rank(rsi_14) > 0.4244 and atr_14 > 0.3952) and | lab_search | 2026-09-24 | +1.97% |
| The role of accruals in predicting future cash flows and sto | kf_quality | 2026-09-29 | +1.96% |
| DO MOVING AVERAGE RULES MAKE PROFITS? A STUDY USING THE MADR | kf_trend | 2026-09-25 | +1.96% |
| Trading Volume Effects of Moving Average Heuristics · reprod | kf_trend | 2026-09-25 | +1.96% |
| kf_trend v2 (longer_hold) | kf_trend | 2026-09-28 | +1.96% |
| Market Power, Technology Shocks, and the Profitability Premi | kf_quality | 2026-09-25 | +1.95% |
| fcf_to_price v1 | fcf_to_price | 2026-09-24 | +1.95% |
| Lab afaa51: ((rank(price_above_sma50) > 0.429 and bb_pct < 0 | lab_search | 2026-09-24 | +1.93% |
| Lab 3e7597: ((rank(roc_10) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +1.91% |
| ACCRUAL ANOMALY AND IDIOSYNCRATIC RISK: INTERNATIONAL EVIDEN | kf_quality | 2026-10-15 | +1.89% |
| Trading volume, Price Momentum, and the 52-week High Price M | kf_momentum | 2026-10-20 | +1.89% |
| Lab b4519d: ((rank(rsi_14) > 0.7 and macd < 0.5806) and rsi_ | lab_search | 2026-09-24 | +1.88% |
| Lab 7d7309: ((rank(price_above_sma50) > 0.429 and obv_rising | lab_search | 2026-09-24 | +1.86% |
| Pre Holiday hold=1 stop=2 | pre_holiday | 2026-09-24 | +1.83% |
| Pre Holiday hold=1 stop=3 | pre_holiday | 2026-09-24 | +1.83% |
| Pre Holiday hold=2 stop=2 | pre_holiday | 2026-09-24 | +1.83% |
| Pre Holiday hold=2 stop=3 | pre_holiday | 2026-09-24 | +1.83% |
| pre_holiday v2 (longer_hold) | pre_holiday | 2026-09-24 | +1.83% |
| pre_holiday v2 (longer_hold) | pre_holiday | 2026-09-24 | +1.83% |
| pre_holiday v2 (longer_hold) | pre_holiday | 2026-09-24 | +1.83% |
| pre_holiday v2 (longer_hold) | pre_holiday | 2026-09-24 | +1.83% |
| Lab d37dba: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +1.83% |
| Lab 710fdc: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +1.83% |
| Lab 7c203f: ((rank(adx_14) > 0.7 and pct_off_52w_low > 0.5)  | lab_search | 2026-09-24 | +1.82% |
| Earnings Quality Factor · reproduction | kf_quality | 2026-09-25 | +1.82% |
| kf_quality v2 (longer_hold) | kf_quality | 2026-09-25 | +1.82% |
| fcf_to_price v1 | fcf_to_price | 2026-09-24 | +1.79% |
| Lab 43c98e: ((rank(golden_cross) > 0.7 and price_above_sma20 | lab_search | 2026-09-24 | +1.78% |
| Lab 532e6b: ((rank(rsi_14) > 0.7 and macd < 0.5068) and rsi_ | lab_search | 2026-09-24 | +1.78% |
| Lab a71528: ((rank(adx_14) > 0.7 and pct_off_52w_low > 0.5)  | lab_search | 2026-09-24 | +1.77% |
| kf_reversal v3 (trend_filter) | kf_reversal | 2026-11-17 | +1.76% |
| Lab 5022e0: ((rank(bb_pct) > 0.7 and vol_ratio > 0.5) and rs | lab_search | 2026-09-24 | +1.73% |
| Short- and Long-Horizon Behavioral Factors · reproduction | kf_factor | 2026-09-25 | +1.69% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-11-03 | +1.69% |
| Trend Following hold=20 stop=3.5 | trend_following | 2026-09-24 | +1.69% |
| Lab eac05b: ((rank(price_above_sma50) > 0.3395 and pct_off_5 | lab_search | 2026-09-24 | +1.67% |
| Trading volume, Price Momentum, and the 52-week High Price M | kf_momentum | 2026-10-20 | +1.66% |
| The Valuation of Loss Firms: A Stock Market Perspective · re | kf_value | 2026-10-01 | +1.64% |
| Value Quality Momentum hold=40 q=0.7 stop=3 | value_quality_momentum | 2026-09-24 | +1.62% |
| Lab 3b4485: ((rank(price_above_sma50) > 0.4314 and cci_20 <  | lab_search | 2026-09-24 | +1.61% |
| Lab d88629: ((rank(bb_pct) > 0.7 and roc_10 < 0.5) and rsi_1 | lab_search | 2026-09-24 | +1.59% |
| Lab d3f498: ((rank(bb_pct) > 0.3415 and pct_off_52w_low > 0. | lab_search | 2026-09-24 | +1.56% |
| Lab 2948e1: ((rank(roc_10) > 0.7 and atr_14 > 0.5) and rsi_1 | lab_search | 2026-09-24 | +1.56% |
| Lab ae7ebc: ((rank(rsi_14) > 0.4983 or crosses_above(price_a | lab_search | 2026-09-24 | +1.56% |
| rsi_oversold · reproduction · stop -1.0 | kf_mean_reversion | 2026-10-02 | +1.55% |
| Rsi Reversion hold=10 rsi=30 stop=2 | rsi_reversion | 2026-09-25 | +1.54% |
| Tax expense momentum · reproduction · stop 1.0 | kf_earnings_surprise | 2026-10-07 | +1.53% |
| Lab 18bbaf: ((rank(price_above_sma50) > 0.4634 or crosses_be | lab_search | 2026-09-24 | +1.52% |
| Lab f5be7b: ((rank(price_above_sma50) > 0.4241 and bb_pct <  | lab_search | 2026-09-24 | +1.52% |
| ACCRUALS, CASH FLOWS AND THE POST-EARNINGS ANNOUNCEMENT DRIF | kf_earnings_surprise | 2026-09-25 | +1.51% |
| Lab af54d9: ((rank(rsi_14) > 0.5009 and golden_cross < 0.5)  | lab_search | 2026-09-24 | +1.49% |
| The Value of Low Volatility · reproduction · lookback 1.5 | kf_low_volatility | 2026-09-30 | +1.48% |
| Replicating Private Equity with Value Investing, Homemade Le | kf_value | 2026-10-16 | +1.48% |
| Replicating Private Equity with Value Investing, Homemade Le | kf_value | 2026-10-16 | +1.48% |
| Lab a51233: ((rank(rsi_14) > 0.7 and price_above_sma50 < 0.5 | lab_search | 2026-09-24 | +1.45% |
| Analog Stop hold=20 q=0.95 stop=3 | analog_stop | 2026-09-25 | +1.44% |
| Can the representativeness heuristic explain the asset growt | kf_fundamental | 2026-09-29 | +1.42% |
| Lab b1784b: ((rank(pct_of_52w_high) > 0.7 and obv_rising < 0 | lab_search | 2026-09-24 | +1.40% |
| Asset growth effect · reproduction · universe liquid | kf_fundamental | 2026-09-25 | +1.39% |
| The Profitability Premium: Macroeconomic Risks or Expectatio | kf_quality | 2026-10-14 | +1.38% |
| Tax expense momentum · reproduction · holding_period 0.5 | kf_earnings_surprise | 2026-10-07 | +1.37% |
| Lab 3f9d31: not((rank(obv_rising) < 0.805 or (crosses_above( | lab_search | 2026-09-24 | +1.36% |
| Trading volume, Price Momentum, and the 52-week High Price M | kf_momentum | 2026-10-20 | +1.35% |
| Trading volume, Price Momentum, and the 52-week High Price M | kf_momentum | 2026-10-20 | +1.35% |
| Trading volume, Price Momentum, and the 52-week High Price M | kf_momentum | 2026-10-20 | +1.35% |
| Driven to Distraction: Extraneous Events and Underreaction t | kf_earnings_surprise | 2026-09-25 | +1.34% |
| Driven to Distraction: Extraneous Events and Underreaction t | kf_earnings_surprise | 2026-09-25 | +1.34% |
| Driven to Distraction: Extraneous Events and Underreaction t | kf_earnings_surprise | 2026-09-25 | +1.34% |
| Inflation Illusion and Post-earnings-announcement Drift · re | kf_earnings_surprise | 2026-09-25 | +1.34% |
| kf_earnings_surprise v1 | kf_earnings_surprise | 2026-09-24 | +1.34% |
| Lab 354ee8: ((rank(price_above_sma50) > 0.427 and bb_pct < 0 | lab_search | 2026-09-24 | +1.34% |
| Lab cde706: ((rank(price_above_sma50) > 0.4241 and obv_risin | lab_search | 2026-09-24 | +1.33% |
| Lab 9cb46c: ((rank(price_above_sma50) > 0.4314 and obv_risin | lab_search | 2026-09-24 | +1.32% |
| Lab 8ba724: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +1.30% |
| kf_quality v3 (trend_filter) | kf_quality | 2026-10-26 | +1.29% |
| Lab 8792bb: ((rank(price_above_sma50) > 0.4267 and obv_risin | lab_search | 2026-09-24 | +1.29% |
| Lab 103d4b: ((rank(price_above_sma50) > 0.424 and roc_10 < 0 | lab_search | 2026-09-24 | +1.25% |
| Lab 10d988: ((rank(roc_10) > 0.2326 and pct_off_52w_low > 0. | lab_search | 2026-09-24 | +1.25% |
| Value Quality Momentum hold=40 q=0.7 stop=4 | value_quality_momentum | 2026-09-24 | +1.25% |
| Value Quality hold=60 q=0.7 stop=5 | value_quality | 2026-09-24 | +1.24% |
| Earnings management and the post-earnings announcement drift | kf_earnings_surprise | 2026-10-06 | +1.23% |
| Lab e712ba: ((rank(price_above_sma50) > 0.3075 and pct_off_5 | lab_search | 2026-09-24 | +1.23% |
| An Alternative Three-Factor Model · reproduction · holding_p | kf_factor | 2026-10-08 | +1.21% |
| Low Investment hold=60 q=0.1 stop=5 | low_investment | 2026-09-24 | +1.21% |
| Lab 5a8cea: ((rank(price_above_sma50) > 0.4014 and obv_risin | lab_search | 2026-09-24 | +1.19% |
| Lab fa551a: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +1.16% |
| Lab 335d14: ((rank(roc_10) > 0.7 or crosses_above(macd, 0.5) | lab_search | 2026-09-24 | +1.12% |
| Factoring Profitability · reproduction · exit 3.0 | kf_quality | 2026-09-30 | +1.12% |
| Factoring Profitability · reproduction · universe large_cap | kf_quality | 2026-09-30 | +1.12% |
| Factoring Profitability · reproduction · universe liquid | kf_quality | 2026-09-30 | +1.12% |
| Analog Top hold=20 q=0.9 stop=2.5 | analog_top | 2026-09-24 | +1.12% |
| Lab 2ce57b: ((rank(price_above_sma50) > 0.4241 and bb_pct <  | lab_search | 2026-09-24 | +1.09% |
| Lab c8e85a: ((rank(price_above_sma50) > 0.427 and vol_ratio  | lab_search | 2026-09-24 | +1.08% |
| Equity Performance of Zero Debt Firms vis-àvis Their Leverag | kf_quality | 2026-10-13 | +1.06% |
| Lab 4c208f: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +1.06% |
| The Valuation of Loss Firms: A Stock Market Perspective · re | kf_value | 2026-10-01 | +1.05% |
| kf_seasonality v3 (trend_filter) | kf_seasonality | 2026-11-18 | +1.04% |
| Lab 9c8710: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +1.02% |
| Multi Signal hold=20 q=0.95 stop=3 | multi_signal | 2026-09-25 | +1.00% |
| Trading volume, Price Momentum, and the 52-week High Price M | kf_momentum | 2026-10-20 | +1.00% |
| golden_cross · reproduction · universe liquid | kf_trend | 2026-10-20 | +1.00% |
| rsi_oversold_uptrend · reproduction | kf_mean_reversion | 2026-09-25 | +0.99% |
| The Joint Distribution of Value and Profitability: Internati | kf_hybrid | 2026-09-29 | +0.97% |
| Factoring Profitability · reproduction · stop -1.0 | kf_quality | 2026-09-30 | +0.97% |
| trend_following_adx · reproduction · stop 1.0 | kf_trend | 2026-10-19 | +0.96% |
| Lab ea2ffd: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +0.95% |
| Lab 1b65b4: ((rank(price_above_sma50) > 0.427 and pct_off_52 | lab_search | 2026-09-24 | +0.95% |
| Lab a4cec6: ((rank(price_above_sma50) > 0.4155 and cci_20 <  | lab_search | 2026-09-24 | +0.94% |
| Lab ce82ab: ((rank(price_above_sma50) > 0.429 and cci_20 < 0 | lab_search | 2026-09-24 | +0.94% |
| The Value of Low Volatility · reproduction · holding_period  | kf_low_volatility | 2026-09-30 | +0.93% |
| Lab 51db4a: not(((chaikin_osc > -1.16441e+06 or willr_14 > - | lab_search | 2026-09-24 | +0.92% |
| Lab f74ac2: ((rank(roc_10) > 0.3368 and pct_off_52w_low > 0. | lab_search | 2026-09-24 | +0.91% |
| Lab a3c02b: ((rank(price_above_sma50) > 0.4435 and obv_risin | lab_search | 2026-09-24 | +0.90% |
| kf_breakout v2 (longer_hold) | kf_breakout | 2026-10-01 | +0.88% |
| Value + momentum · reproduction · lookback 0.5 | kf_hybrid | 2026-10-01 | +0.88% |
| kf_other v2 (longer_hold) | kf_other | 2026-10-16 | +0.87% |
| Teaching Slides on Short and Long Horizon Behavioral Factors | kf_hybrid | 2026-09-25 | +0.87% |
| On the Performance of Cyclically Adjusted Valuation Measures | kf_value | 2026-09-25 | +0.85% |
| VALUE PREMIUMS AND THE JANUARY EFFECT: INTERNATIONAL EVIDENC | kf_seasonality | 2026-09-25 | +0.85% |
| Lab 882b08: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +0.84% |
| Lab 669077: ((rank(price_above_sma50) > 0.4314 and obv_risin | lab_search | 2026-09-24 | +0.84% |
| Lab b834e1: not((rank(cci_20) < 0.805 or (cci_20 > macd_hist | lab_search | 2026-09-24 | +0.84% |
| Trend Following hold=20 stop=2.5 | trend_following | 2026-09-24 | +0.83% |
| Lab fdb493: ((rank(roc_10) > 0.7 and atr_14 > 0.5) and rsi_1 | lab_search | 2026-09-24 | +0.79% |
| Lab e83a04: ((rank(price_above_sma50) > 0.429 and roc_10 < 0 | lab_search | 2026-09-24 | +0.77% |
| Trading volume, Price Momentum, and the 52-week High Price M | kf_momentum | 2026-10-20 | +0.74% |
| Lab 6a5727: ((rank(roc_10) > 0.561 and price_above_sma200 <  | lab_search | 2026-09-24 | +0.73% |
| Lab 37b67b: ((rank(rsi_14) > 0.7 and cci_20 < 0.3381) and rs | lab_search | 2026-09-24 | +0.73% |
| Lab 79aeac: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +0.71% |
| Pre-Election Drift in the Stock Market · reproduction | kf_seasonality | 2026-09-25 | +0.71% |
| bollinger_reversion · reproduction · universe liquid | kf_mean_reversion | 2026-10-05 | +0.71% |
| Earnings management and the post-earnings announcement drift | kf_earnings_surprise | 2026-10-06 | +0.69% |
| Lab d9b55f: ((rank(dollar_volume_20) > 0.6284 and price_abov | lab_search | 2026-09-24 | +0.69% |
| Lab 8d7742: ((rank(price_above_sma50) > 0.427 and pct_off_52 | lab_search | 2026-09-24 | +0.67% |
| Lab 1b5335: not((rank(cci_20) < 0.805 or (cci_20 > macd or s | lab_search | 2026-09-24 | +0.66% |
| Value Quality Momentum hold=40 q=0.6 stop=4 | value_quality_momentum | 2026-09-24 | +0.64% |
| Lab a1477e: ((rank(price_above_sma50) > 0.427 and pct_off_52 | lab_search | 2026-09-24 | +0.63% |
| Lab f9c85e: ((rank(price_above_sma50) > 0.427 and pct_off_52 | lab_search | 2026-09-24 | +0.63% |
| Lab b312da: ((rank(price_above_sma50) > 0.427 and pct_off_52 | lab_search | 2026-09-24 | +0.62% |
| Lab 3cd695: ((rank(rsi_14) > 0.8594 and price_above_sma50 <  | lab_search | 2026-09-24 | +0.61% |
| Lab 499255: ((rank(price_above_sma50) > 0.4844 and obv_risin | lab_search | 2026-09-24 | +0.60% |
| Lab becd46: ((rank(price_above_sma50) > 0.4477 and vol_ratio | lab_search | 2026-09-24 | +0.60% |
| Lab bd298b: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +0.58% |
| The Stock Market Valuation of Research and Development Expen | kf_fundamental | 2026-10-08 | +0.57% |
| Lab 1c1a7e: ((rank(price_above_sma50) > 0.427 and pct_off_52 | lab_search | 2026-09-24 | +0.57% |
| Lab 786f06: ((rank(price_above_sma50) > 0.438 and pct_off_52 | lab_search | 2026-09-24 | +0.57% |
| Lab 7c034b: ((rank(rsi_14) > 0.3143 and drawdown_200 > 0.326 | lab_search | 2026-09-24 | +0.56% |
| Defensive · reproduction · stop 1.0 | kf_low_volatility | 2026-10-01 | +0.56% |
| Lab 497688: ((rank(price_above_sma50) > 0.429 and bb_pct < 0 | lab_search | 2026-09-24 | +0.55% |
| Lab 06e4d5: ((rank(price_above_sma50) > 0.427 and pct_off_52 | lab_search | 2026-09-24 | +0.53% |
| Lab 1f7ce8: ((rank(price_above_sma50) > 0.4238 and pct_off_5 | lab_search | 2026-09-24 | +0.53% |
| Lab d8fb7b: ((rank(price_above_sma50) > 0.427 and pct_off_52 | lab_search | 2026-09-24 | +0.52% |
| Lab 4d2b90: ((rank(price_above_sma50) > 0.4241 and pct_off_5 | lab_search | 2026-09-24 | +0.52% |
| Lab b898b4: ((rank(rsi_14) > 0.2326 and pct_off_52w_low > 0. | lab_search | 2026-09-24 | +0.51% |
| Lab c66329: ((rank(roc_10) > 0.7 and roc_10 < 0.5) and rsi_1 | lab_search | 2026-09-24 | +0.51% |
| Lab e42be1: ((rank(dollar_volume_20) > 0.7 and price_above_s | lab_search | 2026-09-24 | +0.51% |
| kf_seasonality v3 (trend_filter) | kf_seasonality | 2026-11-24 | +0.51% |
| Analog Top hold=10 q=0.9 stop=2.5 | analog_top | 2026-09-24 | +0.49% |
| Lab 9664c6: ((rank(price_above_sma50) > 0.4209 and pct_off_5 | lab_search | 2026-09-24 | +0.49% |
| VALUE PREMIUMS AND THE JANUARY EFFECT: INTERNATIONAL EVIDENC | kf_seasonality | 2026-10-15 | +0.49% |
| Lab 3b641b: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +0.49% |
| Low Investment hold=60 q=0.1 stop=3 | low_investment | 2026-09-24 | +0.48% |
| Quality Piotroski f=8 hold=60 stop=5 | quality_piotroski | 2026-09-24 | +0.48% |
| Lab 791ce7: ((rank(price_above_sma50) > 0.2925 and pct_off_5 | lab_search | 2026-09-24 | +0.47% |
| Quality Piotroski f=8 hold=60 stop=3 | quality_piotroski | 2026-09-24 | +0.46% |
| Lab f1392a: ((rank(roc_10) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +0.46% |
| rsi_oversold · reproduction · stop 1.0 | kf_mean_reversion | 2026-10-02 | +0.46% |
| Lab 8d0ec9: ((rank(rsi_14) > 0.2378 and pct_off_52w_low > 0. | lab_search | 2026-09-24 | +0.46% |
| Lab a6ebf0: ((rank(pct_of_52w_high) > 0.7 and price_above_sm | lab_search | 2026-09-24 | +0.45% |
| Lab 2009a0: ((rank(rsi_14) > 0.8594 and price_above_sma200 < | lab_search | 2026-09-24 | +0.44% |
| An Alternative Three-Factor Model · reproduction | kf_factor | 2026-09-25 | +0.43% |
| Lab a3fb2a: ((rank(price_above_sma50) > 0.4435 and bb_pct <  | lab_search | 2026-09-24 | +0.42% |
| The Cross-Section of Stock Returns: Rank-Based, Linear, and  | kf_quality | 2026-10-09 | +0.42% |
| Earnings, Business Cycle and Stock Returns · reproduction ·  | kf_earnings_surprise | 2026-10-02 | +0.42% |
| Teaching Slides on Short and Long Horizon Behavioral Factors | kf_hybrid | 2026-10-01 | +0.41% |
| Earnings Quality, Insider Trading, and Cost of Capital · rep | kf_quality | 2026-09-25 | +0.41% |
| On the Performance of Cyclically Adjusted Valuation Measures | kf_value | 2026-10-14 | +0.40% |
| Lab 84e6ff: ((rank(pct_of_52w_high) > 0.7 and pct_off_52w_lo | lab_search | 2026-09-24 | +0.39% |
| Lab e4e511: ((rank(price_above_sma50) > 0.4414 and pct_off_5 | lab_search | 2026-09-24 | +0.39% |
| Lab 76c19a: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +0.38% |
| Defensive · reproduction · universe liquid | kf_low_volatility | 2026-10-01 | +0.38% |
| The Volatility Effect Revisited · reproduction | kf_low_volatility | 2026-09-25 | +0.37% |
| Lab 6a893f: ((rank(roc_10) > 0.3613 and pct_off_52w_low > 0. | lab_search | 2026-09-24 | +0.36% |
| Lab 835fe8: ((rank(price_above_sma50) > 0.4291 and pct_off_5 | lab_search | 2026-09-24 | +0.35% |
| rsi_reversion v3 (trend_filter) | rsi_reversion | 2026-09-25 | +0.34% |
| The Profitability Premium: Macroeconomic Risks or Expectatio | kf_quality | 2026-10-14 | +0.32% |
| Lab aa25df: ((rank(price_above_sma50) > 0.4435 and pct_off_5 | lab_search | 2026-09-24 | +0.32% |
| Lab bd38e9: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +0.32% |
| Further Evidence on Analyst and Investor Mis-Weighting of  P | kf_analyst_revision | 2026-09-25 | +0.32% |
| Lab 482b66: (((log_dollar_volume > 7.229 and chaikin_osc < - | lab_search | 2026-09-24 | +0.31% |
| Fundamental Momentum hold=60 n=63 stop=3 | fundamental_momentum | 2026-09-24 | +0.30% |
| Teaching Slides on Short and Long Horizon Behavioral Factors | kf_hybrid | 2026-10-01 | +0.30% |
| Lab c0988d: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +0.29% |
| Trading volume, Price Momentum, and the 52-week High Price M | kf_momentum | 2026-09-25 | +0.29% |
| Lab a36adc: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +0.28% |
| Teaching Slides on Short and Long Horizon Behavioral Factors | kf_hybrid | 2026-10-01 | +0.27% |
| Costly External Finance: · reproduction · universe large_cap | kf_fundamental | 2026-10-08 | +0.26% |
| Analysis of the Bollinger bands and Ornstein-Uhlenbeck Model | kf_mean_reversion | 2026-09-25 | +0.26% |
| kf_fundamental v2 (longer_hold) | kf_fundamental | 2026-11-11 | +0.24% |
| Lab 2730d9: ((rank(price_above_sma50) > 0.4291 and price_abo | lab_search | 2026-09-24 | +0.24% |
| An Alternative Three-Factor Model · reproduction · universe  | kf_factor | 2026-10-08 | +0.23% |
| Lab cb8d58: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +0.22% |
| Lab 1b7b56: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +0.22% |
| Lab feafce: ((rank(price_above_sma50) > 0.443 and golden_cro | lab_search | 2026-09-24 | +0.20% |
| Lab d676d4: ((rank(price_above_sma50) > 0.4241 and pct_off_5 | lab_search | 2026-09-24 | +0.20% |
| The Cross-Section of Stock Returns: Rank-Based, Linear, and  | kf_quality | 2026-10-09 | +0.19% |
| The Cross-Section of Stock Returns: Rank-Based, Linear, and  | kf_quality | 2026-10-09 | +0.19% |
| Lab 911880: ((rank(pct_of_52w_high) > 0.7 and price_above_sm | lab_search | 2026-09-24 | +0.19% |
| Lab 28fb7f: ((rank(price_above_sma50) > 0.4449 and pct_off_5 | lab_search | 2026-09-24 | +0.18% |
| Lab 9519c4: ((rank(price_above_sma50) > 0.424 and pct_off_52 | lab_search | 2026-09-24 | +0.18% |
| Lab aba110: ((rank(price_above_sma50) > 0.427 and pct_off_52 | lab_search | 2026-09-24 | +0.18% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-10-30 | +0.16% |
| Tax expense momentum · reproduction · universe large_cap | kf_earnings_surprise | 2026-10-07 | +0.16% |
| Lab 399866: ((rank(price_above_sma50) > 0.427 and pct_off_52 | lab_search | 2026-09-24 | +0.16% |
| Lab 46879d: ((rank(price_above_sma50) > 0.4314 and pct_off_5 | lab_search | 2026-09-24 | +0.15% |
| Factor investing: get your exposures right! · reproduction · | kf_factor | 2026-10-07 | +0.15% |
| Factor investing: get your exposures right! · reproduction · | kf_factor | 2026-10-07 | +0.15% |
| etf_rotation_sectors v1 | etf_rotation_sectors | 2026-09-24 | +0.15% |
| The Value of Low Volatility · reproduction · lookback 0.5 | kf_low_volatility | 2026-09-30 | +0.15% |
| THE VALUE IN FUNDAMENTAL ACCOUNTING INFORMATION · reproducti | kf_value | 2026-10-20 | +0.14% |
| Lab 2b472d: ((rank(price_above_sma50) > 0.4241 and pct_off_5 | lab_search | 2026-09-24 | +0.14% |
| Market Power, Technology Shocks, and the Profitability Premi | kf_quality | 2026-09-25 | +0.14% |
| Lab 220ec3: ((rank(rsi_14) > 0.3711 and drawdown_200 > 0.427 | lab_search | 2026-09-24 | +0.11% |
| golden_cross · reproduction | kf_trend | 2026-09-25 | +0.10% |
| Finding Consistent Trends with Strong Momentum – Rsi for Tre | kf_momentum | 2026-10-29 | +0.10% |
| Earnings management and the post-earnings announcement drift | kf_earnings_surprise | 2026-10-06 | +0.09% |
| Relative Strength hold=40 q=0.85 stop=2.5 | relative_strength | 2026-09-24 | +0.09% |
| Why do Predicted Stock Issuers Earn Low · reproduction | kf_fundamental | 2026-09-25 | +0.08% |
| Further Evidence on Analyst and Investor Mis-Weighting of  P | kf_analyst_revision | 2026-09-25 | +0.08% |
| volatility_breakout v3 (trend_filter) | volatility_breakout | 2026-09-25 | +0.07% |
| Teaching Slides on Short and Long Horizon Behavioral Factors | kf_hybrid | 2026-10-01 | +0.07% |
| trend_following_adx · reproduction · universe large_cap | kf_trend | 2026-10-19 | +0.06% |
| Rsi Reversion hold=10 rsi=30 stop=3 | rsi_reversion | 2026-09-25 | +0.04% |
| Lab 60b66d: ((rank(bb_pct) > 0.2664 and pct_off_52w_low > 0. | lab_search | 2026-09-24 | +0.02% |
| etf_rotation_sectors v1 | etf_rotation_sectors | 2026-09-24 | +0.02% |
| kf_factor v3 (trend_filter) | kf_factor | 2026-11-24 | +0.02% |
| Driven to Distraction: Extraneous Events and Underreaction t | kf_earnings_surprise | 2026-09-25 | +0.02% |
| Lab 0d7883: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +0.02% |
| Teaching Slides on Short and Long Horizon Behavioral Factors | kf_hybrid | 2026-10-01 | +0.00% |
| A Trend Factor: Any Economic Gains from Using Information ov | kf_trend | 2026-09-25 | +0.00% |
| Buffett’s Alpha · reproduction · universe large_cap | kf_quality | 2026-10-20 | +0.00% |
| Buffett’s Alpha · reproduction · universe liquid | kf_quality | 2026-10-20 | +0.00% |
| COMBINING VALUE AND MOMENTUM · reproduction · lookback 1.5 | kf_hybrid | 2026-09-25 | +0.00% |
| Can Book-to-Market, Size and Momentum Be Risk Factors That P | kf_factor | 2026-09-25 | +0.00% |
| Company-Size Effect on the Polish Stock Market · reproductio | kf_size | 2026-09-25 | +0.00% |
| Daily Winners and Losers · reproduction | kf_reversal | 2026-09-25 | +0.00% |
| Daily Winners and Losers · reproduction · exit 3.0 | kf_reversal | 2026-10-15 | +0.00% |
| Daily Winners and Losers · reproduction · holding_period 0.5 | kf_reversal | 2026-10-15 | +0.00% |
| Daily Winners and Losers · reproduction · holding_period 2.0 | kf_reversal | 2026-10-15 | +0.00% |
| Daily Winners and Losers · reproduction · stop -1.0 | kf_reversal | 2026-10-15 | +0.00% |
| Daily Winners and Losers · reproduction · stop 1.0 | kf_reversal | 2026-10-15 | +0.00% |
| Daily Winners and Losers · reproduction · universe large_cap | kf_reversal | 2026-10-15 | +0.00% |
| Daily Winners and Losers · reproduction · universe liquid | kf_reversal | 2026-10-15 | +0.00% |
| Discovery of a 13-Sharpe OOS Factor: Drift Regimes Unlock Hi | kf_regime | 2026-09-25 | +0.00% |
| Equity factor investing: Historical perspective of recent pe | kf_factor | 2026-09-25 | +0.00% |
| Exploring the Growth Value Equity Valuation Model with Data  | kf_value | 2026-09-25 | +0.00% |
| Fama French Five Factors · reproduction | kf_factor | 2026-09-25 | +0.00% |
| Forecasting Stock Returns in Good and Bad Times: The Role of | kf_regime | 2026-09-25 | +0.00% |
| Free Cash Flows and Price Momentum · reproduction · lookback | kf_momentum | 2026-10-21 | +0.00% |
| Fundamental Factor Long Short Strategy · reproduction | kf_factor | 2026-09-25 | +0.00% |
| Insider Buying buyers=1 hold=20 stop=3 | insider_buying | 2026-09-25 | +0.00% |
| Insider Buying buyers=1 hold=20 stop=4 | insider_buying | 2026-09-25 | +0.00% |
| Insider Buying buyers=1 hold=60 stop=3 | insider_buying | 2026-09-25 | +0.00% |
| Insider Buying buyers=1 hold=60 stop=4 | insider_buying | 2026-09-25 | +0.00% |
| Insider Buying buyers=2 hold=20 stop=3 | insider_buying | 2026-09-25 | +0.00% |
| Insider Buying buyers=2 hold=20 stop=4 | insider_buying | 2026-09-25 | +0.00% |
| Insider Buying buyers=2 hold=60 stop=3 | insider_buying | 2026-09-25 | +0.00% |
| Insider Buying buyers=2 hold=60 stop=4 | insider_buying | 2026-09-25 | +0.00% |
| Is Momentum an Echo? · reproduction | kf_momentum | 2026-09-25 | +0.00% |
| Is the January Effect Economically Exploitable? - Evidence f | kf_seasonality | 2026-09-25 | +0.00% |
| January Effect in Stocks · reproduction · universe large_cap | kf_seasonality | 2026-09-25 | +0.00% |
| Lab 005a34: ((rank(rsi_14) > 0.5483 and price_above_sma200 < | lab_search | 2026-09-24 | +0.00% |
| Lab 01080e: ((rank(price_above_sma50) > 0.4494 and price_abo | lab_search | 2026-09-24 | +0.00% |
| Lab 0279ac: crosses_below(rank(price_above_sma50), 0.077) | lab_search | 2026-09-24 | +0.00% |
| Lab 02f2cb: ((rank(golden_cross) > 0.8445 and golden_cross > | lab_search | 2026-09-24 | +0.00% |
| Lab 0388d8: ((rank(price_above_sma200) > 0.478 and price_abo | lab_search | 2026-09-24 | +0.00% |
| Lab 09cd38: (((roc_10 < -2.9715 or price_above_sma50 < 1) an | lab_search | 2026-09-24 | +0.00% |
| Lab 0a076b: ((rank(rsi_14) > 0.5991 and golden_cross < 0.5)  | lab_search | 2026-09-24 | +0.00% |
| Lab 0c52e1: ((rank(rsi_14) > 0.6368 and price_above_sma200 < | lab_search | 2026-09-24 | +0.00% |
| Lab 0f7738: ((rank(price_above_sma50) > 0.4314 and atr_14 >  | lab_search | 2026-09-24 | +0.00% |
| Lab 0fa997: ((rank(price_above_sma200) > 0.4638 and price_ab | lab_search | 2026-09-24 | +0.00% |
| Lab 1103d2: ((rank(price_above_sma50) > 0.4241 and price_abo | lab_search | 2026-09-24 | +0.00% |
| Lab 1151e6: ((rank(price_above_sma50) > 0.4314 and atr_14 >  | lab_search | 2026-09-24 | +0.00% |
| Lab 129fe4: ((rank(golden_cross) > 0.8166 and price_above_sm | lab_search | 2026-09-24 | +0.00% |
| Lab 12d301: ((rank(rsi_14) > 0.6055 and price_above_sma200 < | lab_search | 2026-09-24 | +0.00% |
| Lab 132fa8: rank(golden_cross) > 0.8528 | lab_search | 2026-09-24 | +0.00% |
| Lab 164a4d: rank(obv_rising) < 0.105 | lab_search | 2026-09-24 | +0.00% |
| Lab 17ad9a: (((roc_10 < -2.9715 and price_above_sma50 < 1) a | lab_search | 2026-09-24 | +0.00% |
| Lab 18e210: ((rank(golden_cross) > 0.8445 and chaikin_osc <  | lab_search | 2026-09-24 | +0.00% |
| Lab 19021b: ((rank(rsi_14) > 0.4593 and price_above_sma200 < | lab_search | 2026-09-24 | +0.00% |
| Lab 192d07: (((roc_10 < -2.9715 or price_above_sma50 < 1) an | lab_search | 2026-09-24 | +0.00% |
| Lab 1c952c: (((roc_10 < -2.9715 or price_above_sma50 < 1) an | lab_search | 2026-09-24 | +0.00% |
| Lab 1e7aa1: ((rank(price_above_sma200) > 0.4638 and price_ab | lab_search | 2026-09-24 | +0.00% |
| Lab 1fc704: ((rank(price_above_sma200) > 0.4638 and price_ab | lab_search | 2026-09-24 | +0.00% |
| Lab 1fe341: ((rank(price_above_sma200) > 0.8819 and price_ab | lab_search | 2026-09-24 | +0.00% |
| Lab 210424: ((rank(price_above_sma200) > 0.4548 and price_ab | lab_search | 2026-09-24 | +0.00% |
| Lab 22295e: rank(obv_rising) < 0.0946 | lab_search | 2026-09-24 | +0.00% |
| Lab 245d02: ((rank(price_above_sma50) > 0.4494 and price_abo | lab_search | 2026-09-24 | +0.00% |
| Lab 24adb0: ((rank(price_above_sma200) > 0.4638 and price_ab | lab_search | 2026-09-24 | +0.00% |
| Lab 261aee: (((roc_10 < -2.9715 or crosses_above(price_above | lab_search | 2026-09-24 | +0.00% |
| Lab 27d232: ((rank(price_above_sma50) > 0.4435 and macd < 0. | lab_search | 2026-09-24 | +0.00% |
| Lab 27d952: ((rank(price_above_sma50) > 0.4414 and golden_cr | lab_search | 2026-09-24 | +0.00% |
| Lab 281747: ((rank(price_above_sma200) > 0.4638 and price_ab | lab_search | 2026-09-24 | +0.00% |
| Lab 285fb3: ((rank(price_above_sma200) > 0.4638 and price_ab | lab_search | 2026-09-24 | +0.00% |
| Lab 294cbb: ((rank(price_above_sma200) > 0.4638 and price_ab | lab_search | 2026-09-24 | +0.00% |
| Lab 2962c5: (((roc_10 < -2.9715 or crosses_below(atr_14, 1)) | lab_search | 2026-09-24 | +0.00% |
| Lab 2a29f4: (((roc_10 < -2.9715 or chaikin_osc < 1) and rank | lab_search | 2026-09-24 | +0.00% |
| Lab 2a39d6: (((crosses_below(roc_10, -2.9715) or atr_14 > 1) | lab_search | 2026-09-24 | +0.00% |
| Lab 2a7895: ((rank(golden_cross) > 0.8445 and vol_ratio > 0. | lab_search | 2026-09-24 | +0.00% |
| Lab 2b1923: (((roc_10 < -2.9715 and price_above_sma50 < 1) a | lab_search | 2026-09-24 | +0.00% |
| Lab 2be386: ((rank(price_above_sma50) > 0.4481 and atr_14 >  | lab_search | 2026-09-24 | +0.00% |
| Lab 2fbbf3: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +0.00% |
| Lab 2ff4f9: (((roc_10 < -3.2322 and price_above_sma50 < 1) a | lab_search | 2026-09-24 | +0.00% |
| Lab 320133: ((rank(price_above_sma50) > 0.4238 and atr_14 >  | lab_search | 2026-09-24 | +0.00% |
| Lab 338c8e: ((rank(price_above_sma200) > 0.4638 and price_ab | lab_search | 2026-09-24 | +0.00% |
| Lab 348163: ((rank(golden_cross) > 0.8445 and vol_ratio > 0. | lab_search | 2026-09-24 | +0.00% |
| Lab 353579: (((cci_20 < -2.9715 and chaikin_osc < 1) and ran | lab_search | 2026-09-24 | +0.00% |
| Lab 3546f3: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +0.00% |
| Lab 3826e4: ((rank(golden_cross) > 0.8445 and price_above_sm | lab_search | 2026-09-24 | +0.00% |
| Lab 386c83: ((rank(golden_cross) > 0.8445 and price_above_sm | lab_search | 2026-09-24 | +0.00% |
| Lab 38d651: ((rank(price_above_sma50) > 0.4343 and atr_14 >  | lab_search | 2026-09-24 | +0.00% |
| Lab 3b9067: ((rank(rsi_14) > 0.627 and price_above_sma200 <  | lab_search | 2026-09-24 | +0.00% |
| Lab 3db19e: ((rank(price_above_sma200) > 0.4424 and price_ab | lab_search | 2026-09-24 | +0.00% |
| Lab 3eb124: crosses_below(rank(obv_rising), 0.1009) | lab_search | 2026-09-24 | +0.00% |
| Lab 4191e9: ((rank(price_above_sma200) > 0.429 and price_abo | lab_search | 2026-09-24 | +0.00% |
| Lab 41ff50: ((rank(price_above_sma200) > 0.4638 and price_ab | lab_search | 2026-09-24 | +0.00% |
| Lab 477105: (((roc_10 < -2.9715 and price_above_sma50 < 1) a | lab_search | 2026-09-24 | +0.00% |
| Lab 4939d8: ((rank(price_above_sma50) > 0.4314 and price_abo | lab_search | 2026-09-24 | +0.00% |
| Lab 49e197: ((rank(golden_cross) > 0.8594 and price_above_sm | lab_search | 2026-09-24 | +0.00% |
| Lab 4aa629: ((rank(golden_cross) > 0.8445 and chaikin_osc <  | lab_search | 2026-09-24 | +0.00% |
| Lab 4c3d36: ((rank(price_above_sma200) > 0.4638 and price_ab | lab_search | 2026-09-24 | +0.00% |
| Lab 5030c4: (((roc_10 < -2.9715 or macd < 1) and rank(golden | lab_search | 2026-09-24 | +0.00% |
| Lab 507de5: ((rank(price_above_sma200) > 0.4632 and price_ab | lab_search | 2026-09-24 | +0.00% |
| Lab 52a036: (((roc_10 < -2.9715 or price_above_sma50 < 1) an | lab_search | 2026-09-24 | +0.00% |
| Lab 536fd2: ((rank(price_above_sma50) > 0.4494 and price_abo | lab_search | 2026-09-24 | +0.00% |
| Lab 538bb1: crosses_below(rank(obv_rising), 0.104) | lab_search | 2026-09-24 | +0.00% |
| Lab 55a3e3: not((rank(stoch_d) < 0.6149 or (crosses_above(cc | lab_search | 2026-09-24 | +0.00% |
| Lab 56c21e: ((rank(price_above_sma50) > 0.429 and price_abov | lab_search | 2026-09-24 | +0.00% |
| Lab 5781c2: ((rank(price_above_sma200) > 0.8819 and price_ab | lab_search | 2026-09-24 | +0.00% |
| Lab 57fa72: ((rank(golden_cross) > 0.8445 and golden_cross > | lab_search | 2026-09-24 | +0.00% |
| Lab 58be39: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +0.00% |
| Lab 591639: ((rank(price_above_sma200) > 0.4638 and price_ab | lab_search | 2026-09-24 | +0.00% |
| Lab 5cb78f: ((rank(price_above_sma50) > 0.4414 and price_abo | lab_search | 2026-09-24 | +0.00% |
| Lab 5e1c41: ((rank(rsi_14) > 0.7183 and price_above_sma200 < | lab_search | 2026-09-24 | +0.00% |
| Lab 5e5918: ((rank(golden_cross) > 0.8445 and vol_ratio > 0. | lab_search | 2026-09-24 | +0.00% |
| Lab 62532b: ((rank(price_above_sma50) > 0.4812 and price_abo | lab_search | 2026-09-24 | +0.00% |
| Lab 646715: ((rank(golden_cross) > 0.8445 and price_above_sm | lab_search | 2026-09-24 | +0.00% |
| Lab 654f54: ((rank(price_above_sma200) > 0.4638 and price_ab | lab_search | 2026-09-24 | +0.00% |
| Lab 67c433: ((rank(rsi_14) > 0.5253 and price_above_sma200 < | lab_search | 2026-09-24 | +0.00% |
| Lab 697130: (((cci_20 < -2.9715 and price_above_sma50 < 1) a | lab_search | 2026-09-24 | +0.00% |
| Lab 6988de: ((rank(price_above_sma200) > 0.4738 and price_ab | lab_search | 2026-09-24 | +0.00% |
| Lab 6d4947: ((rank(price_above_sma50) > 0.429 and price_abov | lab_search | 2026-09-24 | +0.00% |
| Lab 70130c: ((rank(rsi_14) > 0.471 and price_above_sma200 <  | lab_search | 2026-09-24 | +0.00% |
| Lab 701bb5: ((rank(price_above_sma50) > 0.429 and price_abov | lab_search | 2026-09-24 | +0.00% |
| Lab 753ef9: (((roc_10 < -2.9715 or macd < 1) and rank(golden | lab_search | 2026-09-24 | +0.00% |
| Lab 7559c5: ((rank(rsi_14) > 0.4858 and pct_off_52w_low < 0. | lab_search | 2026-09-24 | +0.00% |
| Lab 76491a: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +0.00% |
| Lab 77afdc: ((rank(golden_cross) > 0.8445 and golden_cross > | lab_search | 2026-09-24 | +0.00% |
| Lab 790d74: ((rank(golden_cross) > 0.8445 and golden_cross > | lab_search | 2026-09-24 | +0.00% |
| Lab 79101b: ((rank(price_above_sma50) > 0.4634 and pct_off_5 | lab_search | 2026-09-24 | +0.00% |
| Lab 7a5d3c: ((rank(golden_cross) > 0.8445 and price_above_sm | lab_search | 2026-09-24 | +0.00% |
| Lab 7bf410: ((rank(price_above_sma200) > 0.4694 and price_ab | lab_search | 2026-09-24 | +0.00% |
| Lab 7c6769: ((rank(rsi_14) > 0.7 and macd_signal < 0.5) and  | lab_search | 2026-09-24 | +0.00% |
| Lab 7cf159: ((rank(price_above_sma200) > 0.4638 and price_ab | lab_search | 2026-09-24 | +0.00% |
| Lab 7d4824: ((rank(price_above_sma50) > 0.4343 and atr_14 >  | lab_search | 2026-09-24 | +0.00% |
| Lab 7de3e7: ((rank(golden_cross) > 0.8445 and golden_cross > | lab_search | 2026-09-24 | +0.00% |
| Lab 7ff71f: ((rank(price_above_sma200) > 0.4638 and price_ab | lab_search | 2026-09-24 | +0.00% |
| Lab 8420df: ((rank(rsi_14) > 0.4303 and bb_pct < 0.5) and rs | lab_search | 2026-09-24 | +0.00% |
| Lab 84623b: crosses_below(rank(obv_rising), 0.1033) | lab_search | 2026-09-24 | +0.00% |
| Lab 874d38: ((rank(price_above_sma50) > 0.429 and price_abov | lab_search | 2026-09-24 | +0.00% |
| Lab 87987f: ((rank(price_above_sma50) > 0.4634 and price_abo | lab_search | 2026-09-24 | +0.00% |
| Lab 87f34a: ((rank(price_above_sma50) > 0.427 and pct_off_52 | lab_search | 2026-09-24 | +0.00% |
| Lab 88a1ff: ((rank(golden_cross) > 0.8445 and price_above_sm | lab_search | 2026-09-24 | +0.00% |
| Lab 88e1e2: ((rank(golden_cross) > 0.8445 and chaikin_osc <  | lab_search | 2026-09-24 | +0.00% |
| Lab 8c307f: ((rank(rsi_14) > 0.5756 and price_above_sma200 < | lab_search | 2026-09-24 | +0.00% |
| Lab 8c3b8c: ((rank(price_above_sma200) > 0.4638 and price_ab | lab_search | 2026-09-24 | +0.00% |
| Lab 8e5462: ((rank(rsi_14) > 0.6162 and atr_14 > 1.0863) and | lab_search | 2026-09-24 | +0.00% |
| Lab 8f8d16: ((rank(price_above_sma200) > 0.429 and price_abo | lab_search | 2026-09-24 | +0.00% |
| Lab 9051ab: ((rank(price_above_sma50) > 0.4844 and price_abo | lab_search | 2026-09-24 | +0.00% |
| Lab 90599a: ((rank(price_above_sma50) > 0.427 and pct_off_52 | lab_search | 2026-09-24 | +0.00% |
| Lab 91dc1c: ((rank(price_above_sma200) > 0.4546 and price_ab | lab_search | 2026-09-24 | +0.00% |
| Lab 9858b1: rank(obv_rising) < 0.0877 | lab_search | 2026-09-24 | +0.00% |
| Lab 9936b1: ((rank(golden_cross) > 0.8445 and macd < 0.5) an | lab_search | 2026-09-24 | +0.00% |
| Lab 9c2500: ((rank(price_above_sma50) > 0.424 and price_abov | lab_search | 2026-09-24 | +0.00% |
| Lab 9e22b2: ((rank(price_above_sma50) > 0.4494 and pct_off_5 | lab_search | 2026-09-24 | +0.00% |
| Lab 9f60d6: ((rank(price_above_sma200) > 0.4638 and price_ab | lab_search | 2026-09-24 | +0.00% |
| Lab 9fff08: (((roc_10 < -3.6649 and price_above_sma50 < 1) a | lab_search | 2026-09-24 | +0.00% |
| Lab a01fd2: ((rank(price_above_sma50) > 0.4241 and price_abo | lab_search | 2026-09-24 | +0.00% |
| Lab a1ab78: ((rank(price_above_sma50) > 0.4494 and price_abo | lab_search | 2026-09-24 | +0.00% |
| Lab a21fac: ((rank(golden_cross) > 0.8445 and chaikin_osc <  | lab_search | 2026-09-24 | +0.00% |
| Lab a26754: ((rank(rsi_14) > 0.5173 and price_above_sma200 < | lab_search | 2026-09-24 | +0.00% |
| Lab a4784c: ((rank(price_above_sma200) > 0.4746 and price_ab | lab_search | 2026-09-24 | +0.00% |
| Lab a8a8d5: ((rank(rsi_14) > 0.5989 and atr_14 > 0.7414) and | lab_search | 2026-09-24 | +0.00% |
| Lab a9d1bd: ((rank(rsi_14) > 0.7 and chaikin_osc < 0.5) and  | lab_search | 2026-09-24 | +0.00% |
| Lab aa283b: ((rank(price_above_sma50) > 0.4314 and vol_ratio | lab_search | 2026-09-24 | +0.00% |
| Lab abde91: (((roc_10 < -3.6409 or crosses_below(price_above | lab_search | 2026-09-24 | +0.00% |
| Lab aca047: ((rank(price_above_sma200) > 0.4638 and price_ab | lab_search | 2026-09-24 | +0.00% |
| Lab adb231: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +0.00% |
| Lab b41393: ((rank(price_above_sma50) > 0.4628 and atr_14 >  | lab_search | 2026-09-24 | +0.00% |
| Lab b4271a: ((rank(price_above_sma200) > 0.4638 and price_ab | lab_search | 2026-09-24 | +0.00% |
| Lab b46512: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +0.00% |
| Lab b66baf: ((rank(golden_cross) > 0.8445 and golden_cross > | lab_search | 2026-09-24 | +0.00% |
| Lab b68436: (((roc_10 < -2.376 and price_above_sma50 < 1) an | lab_search | 2026-09-24 | +0.00% |
| Lab ba2f8e: ((rank(golden_cross) > 0.8445 and vol_ratio > 0. | lab_search | 2026-09-24 | +0.00% |
| Lab ba3acb: ((rank(price_above_sma200) > 0.8819 and price_ab | lab_search | 2026-09-24 | +0.00% |
| Lab bab81f: ((rank(price_above_sma50) > 0.429 and macd < 0.5 | lab_search | 2026-09-24 | +0.00% |
| Lab bb7c17: ((rank(rsi_14) > 0.5282 and price_above_sma200 < | lab_search | 2026-09-24 | +0.00% |
| Lab bb878f: ((rank(price_above_sma50) > 0.4343 and atr_14 >  | lab_search | 2026-09-24 | +0.00% |
| Lab bbf384: ((rank(price_above_sma200) > 0.4638 and price_ab | lab_search | 2026-09-24 | +0.00% |
| Lab bcf035: ((rank(price_above_sma50) > 0.456 and macd < 0.5 | lab_search | 2026-09-24 | +0.00% |
| Lab bd178f: ((rank(price_above_sma200) > 0.4638 and price_ab | lab_search | 2026-09-24 | +0.00% |
| Lab bf4db5: ((rank(price_above_sma50) > 0.4844 and macd < 0. | lab_search | 2026-09-24 | +0.00% |
| Lab c07745: (((roc_10 < -2.9715 or price_above_sma50 < 1) an | lab_search | 2026-09-24 | +0.00% |
| Lab c2f07a: ((rank(golden_cross) > 0.8445 and vol_ratio > 0. | lab_search | 2026-09-24 | +0.00% |
| Lab c32a79: ((rank(rsi_14) > 0.6008 and price_above_sma200 < | lab_search | 2026-09-24 | +0.00% |
| Lab c437e2: (((crosses_below(roc_10, -2.9715) or vol_ratio < | lab_search | 2026-09-24 | +0.00% |
| Lab c4f668: ((rank(price_above_sma200) > 0.4638 and price_ab | lab_search | 2026-09-24 | +0.00% |
| Lab c582b2: (((cci_20 < -2.9715 and price_above_sma50 < 1) a | lab_search | 2026-09-24 | +0.00% |
| Lab c6553d: ((rank(price_above_sma50) > 0.4241 and price_abo | lab_search | 2026-09-24 | +0.00% |
| Lab c73a6e: ((rank(golden_cross) > 0.8445 and golden_cross > | lab_search | 2026-09-24 | +0.00% |
| Lab ce3913: ((rank(price_above_sma200) > 0.4551 and price_ab | lab_search | 2026-09-24 | +0.00% |
| Lab d06f46: ((rank(price_above_sma200) > 0.478 and golden_cr | lab_search | 2026-09-24 | +0.00% |
| Lab d2c102: crosses_above(rank(obv_rising), 0.0854) | lab_search | 2026-09-24 | +0.00% |
| Lab d47e80: ((rank(price_above_sma50) > 0.443 and price_abov | lab_search | 2026-09-24 | +0.00% |
| Lab d49098: (((roc_10 < -2.9715 or price_above_sma50 < 1) an | lab_search | 2026-09-24 | +0.00% |
| Lab d5b1d4: crosses_below(rank(obv_rising), 0.1048) | lab_search | 2026-09-24 | +0.00% |
| Lab d7d233: crosses_below(rank(obv_rising), 0.1069) | lab_search | 2026-09-24 | +0.00% |
| Lab d96f23: ((rank(price_above_sma200) > 0.4638 and price_ab | lab_search | 2026-09-24 | +0.00% |
| Lab da5668: ((rank(rsi_14) > 0.4307 and cci_20 < 0.5) and rs | lab_search | 2026-09-24 | +0.00% |
| Lab dcd9df: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +0.00% |
| Lab dd6493: (((crosses_below(roc_10, -2.9715) or price_above | lab_search | 2026-09-24 | +0.00% |
| Lab dd8d31: rank(obv_rising) < 0.0961 | lab_search | 2026-09-24 | +0.00% |
| Lab df0b48: ((rank(rsi_14) > 0.4238 and drawdown_200 > 0.326 | lab_search | 2026-09-24 | +0.00% |
| Lab e24880: (((roc_10 < -2.9715 or obv_rising < 1) and rank( | lab_search | 2026-09-24 | +0.00% |
| Lab e4b6e0: crosses_above(rank(price_above_sma50), 0.077) | lab_search | 2026-09-24 | +0.00% |
| Lab e6579b: ((rank(price_above_sma50) > 0.4241 and price_abo | lab_search | 2026-09-24 | +0.00% |
| Lab e84d79: ((rank(rsi_14) > 0.7 and golden_cross < 0.5) and | lab_search | 2026-09-24 | +0.00% |
| Lab e9123b: rank(obv_rising) < 0.1058 | lab_search | 2026-09-24 | +0.00% |
| Lab ea4764: rank(obv_rising) < 0.1011 | lab_search | 2026-09-24 | +0.00% |
| Lab eb2c87: ((rank(golden_cross) > 0.8445 and chaikin_osc <  | lab_search | 2026-09-24 | +0.00% |
| Lab ec8f05: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | +0.00% |
| Lab ee2b7a: ((rank(price_above_sma200) > 0.8819 and price_ab | lab_search | 2026-09-24 | +0.00% |
| Lab ef7060: ((rank(price_above_sma50) > 0.4314 and atr_14 >  | lab_search | 2026-09-24 | +0.00% |
| Lab f0fb0a: ((rank(price_above_sma50) > 0.4657 and price_abo | lab_search | 2026-09-24 | +0.00% |
| Lab f10a90: ((rank(golden_cross) > 0.8445 and macd < 0.5) an | lab_search | 2026-09-24 | +0.00% |
| Lab f21310: ((rank(price_above_sma50) > 0.4241 and price_abo | lab_search | 2026-09-24 | +0.00% |
| Lab f46383: (((cci_20 < -2.9715 or crosses_below(price_above | lab_search | 2026-09-24 | +0.00% |
| Lab f52fcb: not((rank(stoch_d) < 0.6626 or (cci_20 > macd or | lab_search | 2026-09-24 | +0.00% |
| Lab f5f05c: ((rank(golden_cross) > 0.8445 and vol_ratio > 0. | lab_search | 2026-09-24 | +0.00% |
| Lab f6eea5: (((crosses_below(roc_10, -2.9715) or atr_14 > 1) | lab_search | 2026-09-24 | +0.00% |
| Lab f724b2: ((rank(price_above_sma200) > 0.4638 and price_ab | lab_search | 2026-09-24 | +0.00% |
| Lab f7a5b4: ((rank(golden_cross) > 0.8445 and golden_cross > | lab_search | 2026-09-24 | +0.00% |
| Lab f99315: ((rank(price_above_sma50) > 0.4414 and golden_cr | lab_search | 2026-09-24 | +0.00% |
| Lab fa547c: ((rank(price_above_sma50) > 0.4343 and atr_14 >  | lab_search | 2026-09-24 | +0.00% |
| Lab faf9c7: ((rank(price_above_sma50) > 0.4494 and pct_off_5 | lab_search | 2026-09-24 | +0.00% |
| Lab fc5899: ((rank(price_above_sma200) > 0.4638 and golden_c | lab_search | 2026-09-24 | +0.00% |
| Lab fdf5e0: ((rank(golden_cross) > 0.8445 and golden_cross > | lab_search | 2026-09-24 | +0.00% |
| Lab ff9ebd: ((rank(price_above_sma50) > 0.478 and price_abov | lab_search | 2026-09-24 | +0.00% |
| Momentum and Insider Trading · reproduction | kf_momentum | 2026-09-25 | +0.00% |
| Predicting Stock Returns of Past-Winner Stocks and Bond Retu | kf_breakout | 2026-09-25 | +0.00% |
| Price Momentum and Trading Volume · reproduction | kf_momentum | 2026-09-25 | +0.00% |
| Replicating Private Equity with Value Investing, Homemade Le | kf_value | 2026-10-16 | +0.00% |
| Size Matters, if You Control Your Junk · reproduction · univ | kf_size | 2026-10-02 | +0.00% |
| Streaks in Daily Returns · reproduction | kf_reversal | 2026-09-25 | +0.00% |
| The Efficiency of Linear Value Models for Stock Selection ac | kf_value | 2026-09-25 | +0.00% |
| The Long-Term Price-Earnings Ratio · reproduction | kf_value | 2026-09-25 | +0.00% |
| The Momentum Gap and Return Predictability · reproduction | kf_momentum | 2026-09-25 | +0.00% |
| The Stock Market Valuation of Research and Development Expen | kf_fundamental | 2026-10-08 | +0.00% |
| Value + momentum · reproduction · lookback 1.5 | kf_hybrid | 2026-10-01 | +0.00% |
| Value and Size Effect: Now You See It, Now You Don’t · repro | kf_value | 2026-10-12 | +0.00% |
| Value and Size Puzzles: A Commented Survey · reproduction ·  | kf_value | 2026-10-05 | +0.00% |
| Why momentum concentrates among overvalued stocks · reproduc | kf_momentum | 2026-10-15 | +0.00% |
| january_illiquid v1 | january_illiquid | 2026-09-24 | +0.00% |
| january_illiquid v1 | january_illiquid | 2026-09-24 | +0.00% |
| january_illiquid v1 | january_illiquid | 2026-09-24 | +0.00% |
| january_illiquid v1 | january_illiquid | 2026-09-24 | +0.00% |
| kf_hybrid v2 (longer_hold) | kf_hybrid | 2026-10-28 | +0.00% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-10-19 | +0.00% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-10-26 | +0.00% |
| kf_trend v2 (longer_hold) | kf_trend | 2026-10-02 | +0.00% |
| kf_value v2 (longer_hold) | kf_value | 2026-10-01 | +0.00% |
| kf_value v2 (longer_hold) | kf_value | 2026-10-05 | +0.00% |
| magic_formula · reproduction | kf_quality | 2026-09-25 | +0.00% |
| quality_value · reproduction · universe large_cap | kf_quality | 2026-10-22 | +0.00% |
| quality_value · reproduction · universe liquid | kf_quality | 2026-10-22 | +0.00% |
| A Tale of Two Strategies: Cash Flow, Accruals and the · repr | kf_quality | 2026-10-09 | -0.01% |
| etf_rotation_sectors v1 | etf_rotation_sectors | 2026-09-24 | -0.01% |
| Fcf To Price hold=40 q=0.9 stop=5 · stop 6x ATR | fcf_to_price_stop6x | 2026-10-20 | -0.02% |
| Fcf To Price hold=60 q=0.9 stop=5 · stop 6x ATR | fcf_to_price_stop6x | 2026-10-20 | -0.02% |
| Is the Growth-value Anomaly Related to the Asset Growth Anom | kf_value | 2026-10-22 | -0.03% |
| Trading volume, Price Momentum, and the 52-week High Price M | kf_momentum | 2026-10-20 | -0.04% |
| Value Quality hold=40 q=0.8 stop=3 | value_quality | 2026-09-24 | -0.05% |
| Factor investing: get your exposures right! · reproduction | kf_factor | 2026-09-25 | -0.06% |
| The Cross-Section of Stock Returns: Rank-Based, Linear, and  | kf_quality | 2026-09-25 | -0.06% |
| An Alternative Three-Factor Model · reproduction · holding_p | kf_factor | 2026-10-08 | -0.07% |
| Lab 78693d: ((rank(roc_10) > 0.4603 and golden_cross < 0.647 | lab_search | 2026-09-24 | -0.08% |
| Lab 53c0ae: (rsi_14 < 33.7551 and pct_off_52w_low > 0.5225) | lab_search | 2026-09-24 | -0.08% |
| Earnings Surprise age=5 hold=40 q=0.8 · stop 6x ATR | earnings_surprise_stop6x | 2026-10-20 | -0.09% |
| Earnings Surprise age=5 hold=60 q=0.8 · stop 6x ATR | earnings_surprise_stop6x | 2026-10-20 | -0.09% |
| Breakout 52W hold=10 near=0.97 stop=3 | breakout_52w | 2026-09-24 | -0.10% |
| etf_rotation_sectors v1 | etf_rotation_sectors | 2026-09-24 | -0.10% |
| Extrapolators at the Gate: Market-wide Misvaluation and the  | kf_value | 2026-09-25 | -0.10% |
| kf_kalman_e | - | 2026-10-02 | -0.11% |
| Lab 8373f2: ((rank(roc_10) > 0.5106 and atr_14 > 0.5) and rs | lab_search | 2026-09-24 | -0.11% |
| Lab 69b433: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | -0.11% |
| kf_hybrid v2 (longer_hold) | kf_hybrid | 2026-11-05 | -0.12% |
| Finding Consistent Trends with Strong Momentum – Rsi for Tre | kf_momentum | 2026-10-29 | -0.12% |
| Finding Consistent Trends with Strong Momentum – Rsi for Tre | kf_momentum | 2026-10-29 | -0.12% |
| Rsi Reversion hold=10 rsi=30 stop=2 | rsi_reversion | 2026-09-24 | -0.13% |
| kf_hybrid v3 (trend_filter) | kf_hybrid | 2026-11-24 | -0.13% |
| Further Evidence on Analyst and Investor Mis-Weighting of  P | kf_analyst_revision | 2026-09-25 | -0.14% |
| Further Evidence on Analyst and Investor Mis-Weighting of  P | kf_analyst_revision | 2026-09-25 | -0.14% |
| Identifying Expectation Errors in Value/Glamour Strategies:  | kf_value | 2026-10-12 | -0.14% |
| Lab e48b1d: not(((chaikin_osc > -952682 or willr_14 > -86.53 | lab_search | 2026-09-24 | -0.15% |
| Rising 200 · Stop 3.3 | momentum | 2026-09-04 | -0.15% |
| Earnings management and the post-earnings announcement drift | kf_earnings_surprise | 2026-10-06 | -0.15% |
| Earnings management and the post-earnings announcement drift | kf_earnings_surprise | 2026-10-06 | -0.15% |
| Is the Growth-value Anomaly Related to the Asset Growth Anom | kf_value | 2026-10-22 | -0.15% |
| Lab ce07eb: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | -0.16% |
| Lab 1759e0: ((rank(price_above_sma50) > 0.2774 and pct_off_5 | lab_search | 2026-09-24 | -0.17% |
| etf_rotation_sectors v1 | etf_rotation_sectors | 2026-09-24 | -0.18% |
| buyback v3 (trend_filter) | buyback | 2026-09-25 | -0.19% |
| buyback v3 (trend_filter) | buyback | 2026-09-25 | -0.19% |
| Lab ad31e2: ((rank(price_above_sma50) > 0.4414 and pct_off_5 | lab_search | 2026-09-24 | -0.21% |
| kf_reversal v2 (longer_hold) | kf_reversal | 2026-11-02 | -0.21% |
| Lab aab714: ((rank(pct_of_52w_high) > 0.7 and price_above_sm | lab_search | 2026-09-24 | -0.22% |
| Psychological Barriers, Expectational Errors, and Underreact | kf_earnings_surprise | 2026-09-25 | -0.23% |
| Earnings management and the post-earnings announcement drift | kf_earnings_surprise | 2026-10-06 | -0.23% |
| Value + momentum · reproduction · universe liquid | kf_hybrid | 2026-10-01 | -0.24% |
| Lab 4fbdc8: ((rank(rsi_14) > 0.2884 and drawdown_200 > 0.326 | lab_search | 2026-09-24 | -0.24% |
| Further Evidence on Analyst and Investor Mis-Weighting of  P | kf_analyst_revision | 2026-09-25 | -0.25% |
| Teaching Slides on Short and Long Horizon Behavioral Factors | kf_hybrid | 2026-10-01 | -0.25% |
| bollinger_breakout · reproduction | kf_breakout | 2026-09-25 | -0.25% |
| Is the Growth-value Anomaly Related to the Asset Growth Anom | kf_value | 2026-10-22 | -0.26% |
| Lab 99a69b: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | -0.26% |
| Fundamental Momentum hold=40 n=63 stop=5 | fundamental_momentum | 2026-09-24 | -0.26% |
| Tax expense momentum · reproduction · exit 3.0 | kf_earnings_surprise | 2026-10-07 | -0.27% |
| Tax expense momentum · reproduction · holding_period 2.0 | kf_earnings_surprise | 2026-10-07 | -0.27% |
| Tax expense momentum · reproduction · universe liquid | kf_earnings_surprise | 2026-10-07 | -0.27% |
| Finding Consistent Trends with Strong Momentum – Rsi for Tre | kf_momentum | 2026-10-29 | -0.27% |
| Finding Consistent Trends with Strong Momentum – Rsi for Tre | kf_momentum | 2026-10-29 | -0.27% |
| Lab 806b6f: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | -0.28% |
| Value book to market factor · reproduction | kf_value | 2026-09-25 | -0.28% |
| Analysis of the Bollinger bands and Ornstein-Uhlenbeck Model | kf_mean_reversion | 2026-09-25 | -0.29% |
| Can the representativeness heuristic explain the asset growt | kf_fundamental | 2026-09-29 | -0.30% |
| COMBINING VALUE AND MOMENTUM · reproduction · universe liqui | kf_hybrid | 2026-09-25 | -0.32% |
| golden_cross · reproduction · universe large_cap | kf_trend | 2026-10-20 | -0.33% |
| An Alternative Three-Factor Model · reproduction · exit 3.0 | kf_factor | 2026-10-08 | -0.33% |
| Market Power, Technology Shocks, and the Profitability Premi | kf_quality | 2026-09-25 | -0.33% |
| The Cross-Section of Stock Returns: Rank-Based, Linear, and  | kf_quality | 2026-10-09 | -0.33% |
| A Tale of Two Strategies: Cash Flow, Accruals and the · repr | kf_quality | 2026-10-09 | -0.33% |
| Lab a33230: ((rank(roc_10) > 0.678 and price_above_sma200 <  | lab_search | 2026-09-24 | -0.33% |
| Lab e63306: ((rank(bb_pct) > 0.3415 and pct_off_52w_low > 0. | lab_search | 2026-09-24 | -0.34% |
| Lab a7226c: ((rank(rsi_14) > 0.2241 and pct_off_52w_low > 0. | lab_search | 2026-09-24 | -0.34% |
| kf_trend v2 (longer_hold) | kf_trend | 2026-10-13 | -0.35% |
| Multi Signal hold=20 q=0.95 stop=4 | multi_signal | 2026-09-25 | -0.36% |
| Lab dcedd0: ((rank(price_above_sma50) > 0.2787 and pct_off_5 | lab_search | 2026-09-24 | -0.36% |
| Earnings, Business Cycle and Stock Returns · reproduction ·  | kf_earnings_surprise | 2026-10-02 | -0.37% |
| Lab d3cf75: ((rank(rsi_14) > 0.451 and chaikin_osc < 0.4258) | lab_search | 2026-09-24 | -0.39% |
| earnings_surprise v1 | earnings_surprise | 2026-09-24 | -0.39% |
| Identifying Expectation Errors in Value/Glamour Strategies:  | kf_value | 2026-10-12 | -0.39% |
| Identifying Expectation Errors in Value/Glamour Strategies:  | kf_value | 2026-10-12 | -0.39% |
| Earnings Quality, Insider Trading, and Cost of Capital · rep | kf_quality | 2026-09-25 | -0.41% |
| Company Fundamentals and Equity Returns in India · reproduct | kf_value | 2026-10-22 | -0.42% |
| Lab 5918e2: ((rank(rsi_14) > 0.4593 and price_above_sma200 < | lab_search | 2026-09-24 | -0.42% |
| Breakout 52W hold=10 near=0.97 stop=2 | breakout_52w | 2026-09-24 | -0.42% |
| Earnings, Business Cycle and Stock Returns · reproduction ·  | kf_earnings_surprise | 2026-10-02 | -0.43% |
| Earnings, Business Cycle and Stock Returns · reproduction ·  | kf_earnings_surprise | 2026-10-02 | -0.43% |
| kf_fundamental v2 (longer_hold) | kf_fundamental | 2026-11-30 | -0.44% |
| fundamental_price_momentum v1 | fundamental_price_momentum | 2026-09-22 | -0.44% |
| kf_analyst_revision v1 | kf_analyst_revision | 2026-09-24 | -0.44% |
| Factoring Profitability · reproduction · stop 1.0 | kf_quality | 2026-09-30 | -0.45% |
| An Alternative Three-Factor Model · reproduction · stop 1.0 | kf_factor | 2026-10-08 | -0.45% |
| Multi Signal hold=60 q=0.9 stop=4 | multi_signal | 2026-09-25 | -0.47% |
| Lab b891ee: ((rank(rsi_14) > 0.38 and drawdown_200 > 0.3668) | lab_search | 2026-09-24 | -0.47% |
| Factoring Profitability · reproduction | kf_quality | 2026-09-25 | -0.48% |
| Market Power, Technology Shocks, and the Profitability Premi | kf_quality | 2026-09-25 | -0.48% |
| Market Power, Technology Shocks, and the Profitability Premi | kf_quality | 2026-09-25 | -0.48% |
| Market Power, Technology Shocks, and the Profitability Premi | kf_quality | 2026-09-25 | -0.48% |
| kf_factor v2 (longer_hold) | kf_factor | 2026-11-25 | -0.48% |
| Lab 34a19c: not(((chaikin_osc > -920228 or willr_14 > -86.53 | lab_search | 2026-09-24 | -0.49% |
| etf_rotation_assets v1 | etf_rotation_assets | 2026-09-24 | -0.49% |
| Identifying Expectation Errors in Value/Glamour Strategies:  | kf_value | 2026-10-12 | -0.50% |
| Identifying Expectation Errors in Value/Glamour Strategies:  | kf_value | 2026-10-12 | -0.50% |
| Lab 0328d1: not(((chaikin_osc > -952682 or willr_14 > -94.59 | lab_search | 2026-09-24 | -0.50% |
| etf_rotation_sectors v1 | etf_rotation_sectors | 2026-09-24 | -0.51% |
| etf_rotation_assets v1 | etf_rotation_assets | 2026-09-24 | -0.51% |
| etf_rotation_assets v1 | etf_rotation_assets | 2026-09-24 | -0.52% |
| Further Evidence on Analyst and Investor Mis-Weighting of  P | kf_analyst_revision | 2026-09-25 | -0.53% |
| bollinger_breakout · reproduction · holding_period 0.5 | kf_breakout | 2026-10-01 | -0.53% |
| The Valuation of Loss Firms: A Stock Market Perspective · re | kf_value | 2026-10-01 | -0.54% |
| Factor investing: get your exposures right! · reproduction · | kf_factor | 2026-10-07 | -0.58% |
| st_volume_shock v2 (longer_hold) | st_volume_shock | 2026-09-24 | -0.58% |
| Equity Performance of Zero Debt Firms vis-àvis Their Leverag | kf_quality | 2026-10-13 | -0.59% |
| earnings_surprise v1 | earnings_surprise | 2026-09-24 | -0.60% |
| kf_breakout v1 | kf_breakout | 2026-09-24 | -0.60% |
| Decile-Based Quantitative Portfolio Strategies from SEC Fund | kf_hybrid | 2026-09-30 | -0.60% |
| Relative Strength hold=20 q=0.95 stop=2.5 | relative_strength | 2026-09-24 | -0.61% |
| The Value Relevance of Changes in Financial Leverage · repro | kf_value | 2026-10-13 | -0.61% |
| Lab e372d2: ((rank(rsi_14) > 0.2712 and pct_off_52w_low > 0. | lab_search | 2026-09-24 | -0.61% |
| MACD Pullback | momentum | 2026-09-11 | -0.61% |
| Lab db64a5: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | -0.62% |
| kf_trend v2 (longer_hold) | kf_trend | 2026-09-25 | -0.64% |
| Lab fc6f3e: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | -0.67% |
| Company Fundamentals and Equity Returns in India · reproduct | kf_value | 2026-10-22 | -0.68% |
| Further Evidence on Analyst and Investor Mis-Weighting of  P | kf_analyst_revision | 2026-09-25 | -0.69% |
| The Conservative Formula: Quantitative Investing Made Easy · | kf_hybrid | 2026-09-25 | -0.70% |
| Lab 7a74b7: ((rank(dollar_volume_20) > 0.7 and price_above_s | lab_search | 2026-09-24 | -0.71% |
| Rsi Reversion hold=5 rsi=30 stop=2 | rsi_reversion | 2026-09-24 | -0.74% |
| Relative Strength hold=40 q=0.85 stop=3.5 | relative_strength | 2026-09-24 | -0.74% |
| Lab 89f6c3: ((not(price_above_sma200 < 0) and crosses_below( | lab_search | 2026-09-24 | -0.75% |
| Is the Growth-value Anomaly Related to the Asset Growth Anom | kf_value | 2026-10-22 | -0.75% |
| Is the Growth-value Anomaly Related to the Asset Growth Anom | kf_value | 2026-10-22 | -0.75% |
| Lab 55cc79: ((rank(price_above_sma50) > 0.4844 and pct_off_5 | lab_search | 2026-09-24 | -0.77% |
| Factor investing: get your exposures right! · reproduction · | kf_factor | 2026-10-07 | -0.77% |
| Factor investing: get your exposures right! · reproduction · | kf_factor | 2026-10-07 | -0.78% |
| Equity Performance of Zero Debt Firms vis-àvis Their Leverag | kf_quality | 2026-10-13 | -0.79% |
| kf_low_volatility v2 (longer_hold) | kf_low_volatility | 2026-11-27 | -0.79% |
| Is the Growth-value Anomaly Related to the Asset Growth Anom | kf_value | 2026-09-25 | -0.80% |
| An Alternative Three-Factor Model · reproduction · universe  | kf_factor | 2026-10-08 | -0.80% |
| ACCRUAL ANOMALY AND IDIOSYNCRATIC RISK: INTERNATIONAL EVIDEN | kf_quality | 2026-10-15 | -0.81% |
| A Tale of Two Strategies: Cash Flow, Accruals and the · repr | kf_quality_stop6x | 2026-10-20 | -0.81% |
| Lab 1f0f68: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | -0.82% |
| Earnings, Business Cycle and Stock Returns · reproduction ·  | kf_earnings_surprise | 2026-10-02 | -0.82% |
| Finding Consistent Trends with Strong Momentum – Rsi for Tre | kf_momentum | 2026-10-29 | -0.82% |
| Agency Theory of Overvalued Equity as an · reproduction | kf_fundamental | 2026-09-25 | -0.83% |
| Agency Theory of Overvalued Equity as an · reproduction · ex | kf_fundamental | 2026-09-28 | -0.83% |
| Agency Theory of Overvalued Equity as an · reproduction · ho | kf_fundamental | 2026-09-28 | -0.83% |
| Agency Theory of Overvalued Equity as an · reproduction · un | kf_fundamental | 2026-09-28 | -0.83% |
| buyback v3 (trend_filter) | buyback | 2026-09-25 | -0.83% |
| Free Cash Flows and Price Momentum · reproduction · universe | kf_momentum | 2026-10-21 | -0.86% |
| Free Cash Flows and Price Momentum · reproduction · universe | kf_momentum | 2026-10-21 | -0.86% |
| Lab 4b918a: ((rank(price_above_sma50) > 0.4775 and macd_sign | lab_search | 2026-09-24 | -0.86% |
| An Alternative Three-Factor Model · reproduction · stop -1.0 | kf_factor | 2026-10-08 | -0.86% |
| Lab cae5fe: not(((chaikin_osc > -919416 or willr_14 > -94.59 | lab_search | 2026-09-24 | -0.86% |
| Standardized Unexpected Earnings · reproduction · stop -1.0 | kf_earnings_surprise | 2026-09-25 | -0.87% |
| Lab 096254: ((rank(pct_of_52w_high) > 0.7 and price_above_sm | lab_search | 2026-09-24 | -0.89% |
| Lab f1af25: ((rank(bb_pct) > 0.6337 and price_above_sma200 < | lab_search | 2026-09-24 | -0.90% |
| kf_hybrid v2 (longer_hold) | kf_hybrid | 2026-10-30 | -0.90% |
| Lab 127f18: not(((chaikin_osc > -952682 or willr_14 > -94.59 | lab_search | 2026-09-24 | -0.91% |
| macd_cross v3 (trend_filter) | macd_cross | 2026-09-25 | -0.91% |
| payday v2 (longer_hold) | payday | 2026-09-24 | -0.92% |
| Identifying Expectation Errors in Value/Glamour Strategies:  | kf_value | 2026-10-12 | -0.93% |
| Lab 6a764a: ((rank(pct_of_52w_high) > 0.6932 and price_above | lab_search | 2026-09-24 | -0.93% |
| Analog Stop hold=20 q=0.9 stop=3 | analog_stop | 2026-09-25 | -0.95% |
| Lab ad2231: ((rank(rsi_14) > 0.4238 and drawdown_200 > 0.251 | lab_search | 2026-09-24 | -0.96% |
| bollinger_breakout · reproduction · stop -1.0 | kf_breakout | 2026-10-01 | -0.96% |
| Lab e99b03: (rsi_14 < 33.7551 and pct_off_52w_low > 0.5575) | lab_search | 2026-09-24 | -0.97% |
| Can the representativeness heuristic explain the asset growt | kf_fundamental | 2026-09-29 | -0.97% |
| Finding Consistent Trends with Strong Momentum – Rsi for Tre | kf_momentum | 2026-10-29 | -0.97% |
| Lab 5fe0e3: ((rank(pct_of_52w_high) > 0.7 or crosses_above(g | lab_search | 2026-09-24 | -0.98% |
| Deflating Profitability · reproduction | kf_quality | 2026-09-25 | -0.99% |
| Operating Hedge and Gross Profitability Premium · reproducti | kf_quality | 2026-09-25 | -0.99% |
| The Other Side of Value: The Gross Profitability Premium · r | kf_quality | 2026-09-25 | -0.99% |
| Why does operating profitability predict returns? New eviden | kf_quality | 2026-09-25 | -0.99% |
| kf_mean_reversion v2 (longer_hold) | kf_mean_reversion | 2026-10-06 | -0.99% |
| Further Evidence on Analyst and Investor Mis-Weighting of  P | kf_analyst_revision | 2026-09-25 | -1.01% |
| Quality Piotroski f=8 hold=40 stop=5 | quality_piotroski | 2026-09-24 | -1.01% |
| Lab 2b13bf: ((rank(bb_pct) > 0.2818 and pct_off_52w_low > 0. | lab_search | 2026-09-24 | -1.01% |
| Lab c10853: ((rank(price_above_sma50) > 0.4238 and bb_pct <  | lab_search | 2026-09-24 | -1.02% |
| Short- and Long-Horizon Behavioral Factors · reproduction ·  | kf_factor | 2026-10-08 | -1.04% |
| bollinger_breakout · reproduction · exit 3.0 | kf_breakout | 2026-10-01 | -1.06% |
| Multifactor Asset Pricing Analysis of International Value In | kf_value | 2026-10-15 | -1.06% |
| kf_trend v2 (longer_hold) | kf_trend | 2026-10-20 | -1.06% |
| Earnings management and the post-earnings announcement drift | kf_earnings_surprise | 2026-09-25 | -1.06% |
| payday v2 (longer_hold) | payday | 2026-09-24 | -1.06% |
| kf_hybrid v2 (longer_hold) | kf_hybrid | 2026-09-30 | -1.07% |
| Lab 8ef456: ((rank(rsi_14) > 0.4238 and drawdown_200 > 0.326 | lab_search | 2026-09-24 | -1.08% |
| Lab 306c6c: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | -1.08% |
| Lab 94209b: (rsi_14 < 33.7551 and pct_off_52w_low > 0.5907) | lab_search | 2026-09-24 | -1.09% |
| Changes in Price-Earnings Ratios and Excess Returns on the   | kf_value | 2026-09-25 | -1.10% |
| Earnings Quality, Insider Trading, and Cost of Capital · rep | kf_quality | 2026-09-25 | -1.10% |
| Lab 883165: (((log_dollar_volume > 7.229 and chaikin_osc < - | lab_search | 2026-09-24 | -1.11% |
| Defensive · reproduction · universe large_cap | kf_low_volatility | 2026-10-01 | -1.11% |
| Earnings Surprise age=10 hold=40 q=0.8 | earnings_surprise | 2026-09-24 | -1.12% |
| Relative Strength hold=20 q=0.95 stop=3.5 | relative_strength | 2026-09-25 | -1.14% |
| Lab afe7b4: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | -1.15% |
| Multifactor Asset Pricing Analysis of International Value In | kf_value | 2026-10-15 | -1.15% |
| etf_rotation_assets v1 | etf_rotation_assets | 2026-09-24 | -1.17% |
| A Tale of Two Strategies: Cash Flow, Accruals and the · repr | kf_quality_stop6x | 2026-10-20 | -1.18% |
| Lab 45c4cb: ((rank(price_above_sma50) > 0.438 and pct_off_52 | lab_search | 2026-09-24 | -1.19% |
| A Tale of Two Strategies: Cash Flow, Accruals and the · repr | kf_quality | 2026-10-09 | -1.19% |
| Quality Piotroski f=8 hold=40 stop=3 | quality_piotroski | 2026-09-24 | -1.19% |
| Value + momentum · reproduction · universe large_cap | kf_hybrid | 2026-10-01 | -1.19% |
| Equity Book-to-Market Ratios Above One and Recession Risk ·  | kf_value | 2026-10-15 | -1.20% |
| Lab c9b889: ((rank(rsi_14) > 0.7 and chaikin_osc < 0.4538) a | lab_search | 2026-09-24 | -1.20% |
| etf_rotation_assets v1 | etf_rotation_assets | 2026-09-24 | -1.20% |
| earnings_surprise v1 | earnings_surprise | 2026-09-24 | -1.20% |
| earnings_surprise v1 | earnings_surprise | 2026-09-24 | -1.20% |
| earnings_surprise v1 | earnings_surprise | 2026-09-24 | -1.20% |
| earnings_surprise v2 (longer_hold) | earnings_surprise | 2026-09-24 | -1.20% |
| Lab 943dd7: ((rank(rsi_14) > 0.4238 and drawdown_200 > 0.395 | lab_search | 2026-09-24 | -1.20% |
| Turnover: Liquidity or Uncertainty? · reproduction · univers | kf_liquidity | 2026-09-25 | -1.22% |
| Costly External Finance: · reproduction · universe liquid | kf_fundamental | 2026-10-08 | -1.25% |
| The Cross-Section of Stock Returns: Rank-Based, Linear, and  | kf_quality | 2026-10-09 | -1.26% |
| Lab 430883: ((rank(bb_pct) > 0.694 and golden_cross < 0.5) a | lab_search | 2026-09-24 | -1.26% |
| Lab 1ed6bd: ((rank(price_above_sma50) > 0.3138 and pct_off_5 | lab_search | 2026-09-24 | -1.26% |
| Rsi Reversion hold=5 rsi=30 stop=3 | rsi_reversion | 2026-09-24 | -1.26% |
| The Stock Market Valuation of Research and Development Expen | kf_fundamental | 2026-10-08 | -1.27% |
| Defensive · reproduction · exit 3.0 | kf_low_volatility | 2026-10-01 | -1.28% |
| Defensive · reproduction · holding_period 0.5 | kf_low_volatility | 2026-10-01 | -1.28% |
| Defensive · reproduction · holding_period 2.0 | kf_low_volatility | 2026-10-01 | -1.28% |
| volatility_breakout v3 (trend_filter) | volatility_breakout | 2026-09-25 | -1.28% |
| Lab 23d03e: (rsi_14 < 33.7551 and pct_off_52w_low > 0.3877) | lab_search | 2026-09-24 | -1.30% |
| Identifying Expectation Errors in Value/Glamour Strategies:  | kf_value | 2026-09-25 | -1.30% |
| Earnings Surprise age=5 hold=40 q=0.9 · stop 6x ATR | earnings_surprise_stop6x | 2026-10-20 | -1.31% |
| Earnings Surprise age=5 hold=60 q=0.9 · stop 6x ATR | earnings_surprise_stop6x | 2026-10-20 | -1.31% |
| COMBINING VALUE AND MOMENTUM · reproduction · universe large | kf_hybrid | 2026-09-25 | -1.31% |
| IMPACT OF CASH HOLDINGS ON INVESTMENT VALUE · reproduction · | kf_value | 2026-10-21 | -1.33% |
| etf_rotation_assets v1 | etf_rotation_assets | 2026-09-24 | -1.33% |
| kf_trend v3 (trend_filter) | kf_trend | 2026-10-26 | -1.34% |
| piotroski_value · reproduction · universe large_cap | kf_quality | 2026-10-23 | -1.35% |
| Factor investing: get your exposures right! · reproduction · | kf_factor | 2026-10-07 | -1.35% |
| An Alternative Three-Factor Model · reproduction · stop 6x A | kf_factor_stop6x | 2026-10-20 | -1.36% |
| Is the Growth-value Anomaly Related to the Asset Growth Anom | kf_value | 2026-10-22 | -1.38% |
| Relative Strength hold=20 q=0.95 stop=2.5 | relative_strength | 2026-09-25 | -1.38% |
| Value vs. Growth: What Drives the Value Premium? · reproduct | kf_value | 2026-10-21 | -1.38% |
| Value vs. Growth: What Drives the Value Premium? · reproduct | kf_value | 2026-10-21 | -1.38% |
| Value vs. Growth: What Drives the Value Premium? · reproduct | kf_value | 2026-10-21 | -1.38% |
| Lab 1dedae: ((rank(pct_of_52w_high) > 0.7 and price_above_sm | lab_search | 2026-09-24 | -1.38% |
| Discussion of Value Investing: The Use of Historical Financi | kf_fundamental | 2026-09-25 | -1.39% |
| kf_fundamental v2 (longer_hold) | kf_fundamental | 2026-10-12 | -1.39% |
| kf_quality v2 (longer_hold) | kf_quality | 2026-11-10 | -1.40% |
| The Other Side of Value: The Gross Profitability Premium · r | kf_quality | 2026-09-30 | -1.41% |
| The Sophisticated and the Simple: the profitability of contr | kf_reversal | 2026-09-30 | -1.41% |
| Breakout 52W hold=20 near=0.99 stop=3 | breakout_52w | 2026-09-24 | -1.41% |
| breakout_52w v2 (longer_hold) | breakout_52w | 2026-09-24 | -1.41% |
| momentum_pullback · reproduction · holding_period 0.5 | kf_momentum | 2026-10-30 | -1.42% |
| Lab 0317bd: ((rank(rsi_14) > 0.7 or pct_off_52w_low > 0.5) a | lab_search | 2026-09-24 | -1.44% |
| Lab 236b16: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | -1.46% |
| Debt Reduction hold=60 n=63 stop=3 | debt_reduction | 2026-09-24 | -1.46% |
| Lab 87abb2: not(((chaikin_osc > -952682 or willr_14 > -94.59 | lab_search | 2026-09-24 | -1.47% |
| Fundamental momentum · reproduction · universe large_cap | kf_earnings_surprise | 2026-10-16 | -1.47% |
| Post-earnings announcement drift · reproduction · universe l | kf_earnings_surprise | 2026-10-16 | -1.47% |
| Breakout 52W hold=20 near=0.97 stop=2 | breakout_52w | 2026-09-24 | -1.47% |
| breakout_52w v2 (longer_hold) | breakout_52w | 2026-09-24 | -1.47% |
| Debt Reduction hold=40 n=63 stop=3 | debt_reduction | 2026-09-24 | -1.50% |
| COMBINING VALUE AND MOMENTUM · reproduction · holding_period | kf_hybrid | 2026-09-25 | -1.51% |
| Fcf To Price hold=40 q=0.8 stop=5 · stop 6x ATR | fcf_to_price_stop6x | 2026-10-20 | -1.52% |
| Lab 315b9e: (rsi_14 < 33.7551 and pct_off_52w_low > 0.4963) | lab_search | 2026-09-24 | -1.52% |
| Costly External Finance: · reproduction | kf_fundamental | 2026-09-25 | -1.52% |
| The Valuation of Loss Firms: A Stock Market Perspective · re | kf_value | 2026-10-01 | -1.54% |
| Lab 973ca5: ((rank(dollar_volume_20) > 0.6096 and price_abov | lab_search | 2026-09-24 | -1.54% |
| Standardized Unexpected Earnings · reproduction · stop 1.0 | kf_earnings_surprise | 2026-09-25 | -1.55% |
| ACCRUALS, CASH FLOWS AND THE POST-EARNINGS ANNOUNCEMENT DRIF | kf_earnings_surprise | 2026-09-25 | -1.56% |
| Free Cash Flows and Price Momentum · reproduction · lookback | kf_momentum | 2026-10-21 | -1.57% |
| ma_cross v2 (longer_hold) | ma_cross | 2026-09-24 | -1.57% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-10-16 | -1.57% |
| Volatility Breakout hold=10 stop=3 vr=2 | volatility_breakout | 2026-09-25 | -1.57% |
| kf_volatility v3 (trend_filter) | kf_volatility | 2026-10-15 | -1.58% |
| St Rsi Oversold hold=3 rsi=25 stop=2.5 | st_rsi_oversold | 2026-09-24 | -1.59% |
| Lab 5d9801: not(((chaikin_osc > -919416 or crosses_above(wil | lab_search | 2026-09-24 | -1.59% |
| Lab 7e8abb: ((rank(roc_10) > 0.7 and roc_10 < 0.5) and rsi_1 | lab_search | 2026-09-24 | -1.60% |
| Debt Reduction hold=40 n=63 stop=5 · stop 6x ATR | debt_reduction_stop6x | 2026-10-20 | -1.60% |
| Debt Reduction hold=60 n=63 stop=5 · stop 6x ATR | debt_reduction_stop6x | 2026-10-20 | -1.60% |
| Politician Buying buyers=2 hold=60 stop=3 | politician_buying | 2026-09-25 | -1.62% |
| Lab 5bb901: not(((chaikin_osc > -952682 or crosses_above(cha | lab_search | 2026-09-24 | -1.63% |
| fcf_to_price v1 | fcf_to_price | 2026-09-24 | -1.64% |
| Lab d80cd9: ((rank(price_above_sma50) > 0.2628 and pct_off_5 | lab_search | 2026-09-24 | -1.65% |
| Lab 06670a: ((rank(drawdown_200) < 0.7886 and pct_off_52w_lo | lab_search | 2026-09-24 | -1.67% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-11-06 | -1.67% |
| Returns to Value Investing: Fundamentals or Limits to Arbitr | kf_fundamental | 2026-10-13 | -1.67% |
| Teaching Slides on Short and Long Horizon Behavioral Factors | kf_hybrid | 2026-10-01 | -1.68% |
| Accruals, Investment, and the Accrual Anomaly · reproduction | kf_quality | 2026-10-08 | -1.68% |
| Lab dcb7df: ((rank(roc_10) < 0.7 and pct_off_52w_low > 0.500 | lab_search | 2026-09-24 | -1.68% |
| Returns to Value Investing: Fundamentals or Limits to Arbitr | kf_fundamental | 2026-09-25 | -1.69% |
| THE VALUE IN FUNDAMENTAL ACCOUNTING INFORMATION · reproducti | kf_value | 2026-09-25 | -1.69% |
| Equity Book-to-Market Ratios Above One and Recession Risk ·  | kf_value | 2026-10-15 | -1.72% |
| Equity Book-to-Market Ratios Above One and Recession Risk ·  | kf_value | 2026-10-15 | -1.72% |
| Equity Book-to-Market Ratios Above One and Recession Risk ·  | kf_value | 2026-10-15 | -1.72% |
| Factoring in the Low-Volatility Factor · reproduction · stop | kf_low_volatility | 2026-09-30 | -1.77% |
| Frog in the Pan: Continuous Information and Momentum · repro | kf_momentum | 2026-10-23 | -1.78% |
| Earnings Quality, Insider Trading, and Cost of Capital · rep | kf_quality | 2026-09-25 | -1.79% |
| rsi_reversion v3 (trend_filter) | rsi_reversion | 2026-09-25 | -1.79% |
| Value vs. Growth: What Drives the Value Premium? · reproduct | kf_value | 2026-10-21 | -1.79% |
| Earnings, Business Cycle and Stock Returns · reproduction ·  | kf_earnings_surprise | 2026-10-02 | -1.80% |
| Earnings Surprise age=10 hold=60 q=0.8 · stop 6x ATR | earnings_surprise_stop6x | 2026-10-20 | -1.81% |
| earnings_surprise v2 (longer_hold) · stop 6x ATR | earnings_surprise_stop6x | 2026-10-20 | -1.81% |
| ACCRUAL ANOMALY AND IDIOSYNCRATIC RISK: INTERNATIONAL EVIDEN | kf_quality | 2026-09-25 | -1.83% |
| Agency Theory of Overvalued Equity as an · reproduction · st | kf_fundamental | 2026-09-28 | -1.83% |
| The role of accruals in predicting future cash flows and sto | kf_quality | 2026-09-25 | -1.83% |
| Tax expense momentum · reproduction · stop -1.0 | kf_earnings_surprise | 2026-10-07 | -1.84% |
| bollinger_breakout · reproduction · universe liquid | kf_breakout | 2026-10-01 | -1.84% |
| bollinger_breakout · reproduction · stop 1.0 | kf_breakout | 2026-10-01 | -1.85% |
| Portfolio constituency rules and the value premium in the sm | kf_value | 2026-10-23 | -1.86% |
| Further Evidence on Analyst and Investor Mis-Weighting of  P | kf_analyst_revision | 2026-09-25 | -1.86% |
| On the Performance of Cyclically Adjusted Valuation Measures | kf_value | 2026-10-14 | -1.87% |
| Lab 58897c: ((rank(roc_10) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | -1.88% |
| trend_following v2 (longer_hold) | trend_following | 2026-09-24 | -1.88% |
| Free Cash Flows and Price Momentum · reproduction · holding_ | kf_momentum | 2026-10-21 | -1.89% |
| Equity Book-to-Market Ratios Above One and Recession Risk ·  | kf_value | 2026-10-15 | -1.90% |
| kf_quality v2 (longer_hold) | kf_quality | 2026-12-01 | -1.90% |
| 52 weeks high effect in stocks · reproduction · exit 3.0 | kf_breakout | 2026-09-25 | -1.91% |
| 52 weeks high effect in stocks · reproduction · holding_peri | kf_breakout | 2026-09-25 | -1.91% |
| 52 weeks high effect in stocks · reproduction · universe liq | kf_breakout | 2026-09-25 | -1.91% |
| Rsi Reversion hold=10 rsi=25 stop=2 | rsi_reversion | 2026-09-25 | -1.91% |
| Lab 9be917: ((rank(price_above_sma50) > 0.4634 and vol_ratio | lab_search | 2026-09-24 | -1.91% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-10-21 | -1.91% |
| Rsi Reversion hold=10 rsi=25 stop=3 | rsi_reversion | 2026-09-25 | -1.92% |
| Trend Following hold=40 stop=2.5 | trend_following | 2026-09-24 | -1.93% |
| trend_following v2 (longer_hold) | trend_following | 2026-09-24 | -1.93% |
| trend_following v2 (longer_hold) | trend_following | 2026-09-24 | -1.95% |
| Lab 316b3e: ((rank(price_above_sma50) > 0.427 and chaikin_os | lab_search | 2026-09-24 | -1.96% |
| Value vs. Growth: What Drives the Value Premium? · reproduct | kf_value | 2026-10-21 | -1.96% |
| Lab 9d5174: (rsi_14 < 33.7551 and pct_off_52w_low > 0.5396) | lab_search | 2026-09-24 | -1.98% |
| Lab 181cc9: ((rank(roc_10) > 0.7 and atr_14 > 0.5) and rsi_1 | lab_search | 2026-09-24 | -1.98% |
| Equity Book-to-Market Ratios Above One and Recession Risk ·  | kf_value | 2026-10-15 | -1.99% |
| Lab 562cb5: ((rank(macd) > 0.7 and price_above_sma200 < 0.5) | lab_search | 2026-09-24 | -1.99% |
| Growth Valuation hold=40 q=0.7 stop=5 | growth_valuation | 2026-09-24 | -2.00% |
| Rsi Reversion hold=10 rsi=30 stop=3 | rsi_reversion | 2026-09-24 | -2.02% |
| Can the representativeness heuristic explain the asset growt | kf_fundamental | 2026-09-25 | -2.03% |
| COMBINING VALUE AND MOMENTUM · reproduction · exit 3.0 | kf_hybrid | 2026-09-25 | -2.04% |
| bollinger_breakout · reproduction · holding_period 2.0 | kf_breakout | 2026-10-01 | -2.04% |
| The Market Timing Power of Moving Averages: · reproduction | kf_trend | 2026-09-25 | -2.04% |
| Lab 174283: not(((chaikin_osc > -952682 or willr_14 > -94.59 | lab_search | 2026-09-24 | -2.08% |
| Investment momentum: A two-dimensional behavioural strategy  | kf_momentum | 2026-09-25 | -2.10% |
| COMBINING VALUE AND MOMENTUM · reproduction · stop 1.0 | kf_hybrid | 2026-09-25 | -2.10% |
| Frog in the Pan: Continuous Information and Momentum · repro | kf_momentum | 2026-10-23 | -2.10% |
| Standardized Unexpected Earnings · reproduction · universe l | kf_earnings_surprise | 2026-09-25 | -2.10% |
| ACCRUAL ANOMALY AND IDIOSYNCRATIC RISK: INTERNATIONAL EVIDEN | kf_quality | 2026-10-15 | -2.12% |
| Value and Size Effect: Now You See It, Now You Don’t · repro | kf_value | 2026-10-12 | -2.12% |
| fcf_to_price v1 | fcf_to_price | 2026-09-24 | -2.12% |
| Lab eec4e9: not(((chaikin_osc > -952682 or willr_14 > -94.59 | lab_search | 2026-09-24 | -2.13% |
| A Tale of Two Strategies: Cash Flow, Accruals and the · repr | kf_quality | 2026-10-09 | -2.13% |
| Value Quality hold=40 q=0.8 stop=5 | value_quality | 2026-09-24 | -2.14% |
| breakout_52w v2 (longer_hold) | breakout_52w | 2026-09-24 | -2.16% |
| Skewness, Individual Investor Preference, and the Cross-Sect | kf_reversal | 2026-10-13 | -2.16% |
| Costly External Finance: · reproduction · stop 1.0 | kf_fundamental | 2026-10-08 | -2.17% |
| Lab a6d0b1: ((rank(price_above_sma50) > 0.4435 and price_abo | lab_search | 2026-09-24 | -2.18% |
| Multifactor Asset Pricing Analysis of International Value In | kf_value | 2026-10-15 | -2.18% |
| Multifactor Asset Pricing Analysis of International Value In | kf_value | 2026-10-15 | -2.18% |
| Multifactor Asset Pricing Analysis of International Value In | kf_value | 2026-10-15 | -2.18% |
| VALUE PREMIUMS AND THE JANUARY EFFECT: INTERNATIONAL EVIDENC | kf_seasonality | 2026-10-15 | -2.18% |
| Lab 7e4022: ((rank(dollar_volume_20) > 0.7 and cci_20 < 0.5) | lab_search | 2026-09-24 | -2.19% |
| IMPACT OF CASH HOLDINGS ON INVESTMENT VALUE · reproduction · | kf_value | 2026-10-21 | -2.20% |
| Combining fundamental fscore and equity short term reversals | kf_reversal | 2026-09-25 | -2.23% |
| Defensive · reproduction · stop -1.0 | kf_low_volatility | 2026-10-01 | -2.23% |
| Breakout 52W hold=10 near=0.99 stop=3 | breakout_52w | 2026-09-24 | -2.23% |
| Lab bc1f23: not(((chaikin_osc > -952682 or willr_14 > -94.59 | lab_search | 2026-09-24 | -2.25% |
| Tax expense momentum · reproduction | kf_earnings_surprise | 2026-09-25 | -2.26% |
| Can the representativeness heuristic explain the asset growt | kf_fundamental | 2026-09-29 | -2.26% |
| Lab 376d42: ((rank(price_above_sma50) > 0.349 and pct_off_52 | lab_search | 2026-09-24 | -2.26% |
| MACD Pullback · exit tp=- trail=- | momentum | 2026-09-23 | -2.28% |
| The 52-week High Strategy and Information Uncertainty · repr | kf_breakout | 2026-09-25 | -2.28% |
| Turnover: Liquidity or Uncertainty? · reproduction · exit 3. | kf_liquidity | 2026-09-25 | -2.29% |
| Turnover: Liquidity or Uncertainty? · reproduction · holding | kf_liquidity | 2026-09-25 | -2.29% |
| Turnover: Liquidity or Uncertainty? · reproduction · univers | kf_liquidity | 2026-09-25 | -2.29% |
| Short- and Long-Horizon Behavioral Factors · reproduction ·  | kf_factor | 2026-10-08 | -2.29% |
| Short- and Long-Horizon Behavioral Factors · reproduction ·  | kf_factor | 2026-10-08 | -2.29% |
| Short- and Long-Horizon Behavioral Factors · reproduction ·  | kf_factor | 2026-10-08 | -2.29% |
| Ma Cross hold=20 stop=2 | ma_cross | 2026-09-24 | -2.30% |
| ma_cross v2 (longer_hold) | ma_cross | 2026-09-24 | -2.30% |
| Lab 0dd70b: (rsi_14 < 33.7551 and pct_off_52w_low > 0.5) | lab_search | 2026-09-24 | -2.31% |
| Lab fe79c0: not((rank(willr_14) < 0.805 or (crosses_above(cc | lab_search | 2026-09-24 | -2.33% |
| Costly External Finance: · reproduction · exit 3.0 | kf_fundamental | 2026-10-08 | -2.34% |
| Costly External Finance: · reproduction · holding_period 0.5 | kf_fundamental | 2026-10-08 | -2.34% |
| Value + quality · reproduction · exit 3.0 | kf_quality | 2026-10-22 | -2.35% |
| Value + quality · reproduction · holding_period 0.5 | kf_quality | 2026-10-22 | -2.35% |
| Value + quality · reproduction · universe liquid | kf_quality | 2026-10-22 | -2.35% |
| macd_crossover · reproduction | kf_trend | 2026-09-25 | -2.36% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-11-02 | -2.36% |
| The 52-week High Strategy and Information Uncertainty · repr | kf_breakout | 2026-09-25 | -2.36% |
| Lab a72b1a: ((rank(price_above_sma50) > 0.3679 and pct_off_5 | lab_search | 2026-09-24 | -2.36% |
| Turnover: Liquidity or Uncertainty? · reproduction · holding | kf_liquidity | 2026-09-25 | -2.37% |
| kf_trend v3 (trend_filter) | kf_trend | 2026-11-09 | -2.38% |
| momentum_pullback · reproduction · holding_period 2.0 | kf_momentum | 2026-10-30 | -2.38% |
| 52 weeks high effect in stocks · reproduction · universe lar | kf_breakout | 2026-09-25 | -2.39% |
| Extrapolators at the Gate: Market-wide Misvaluation and the  | kf_value | 2026-10-14 | -2.39% |
| Lab e15007: ((rank(cci_20) > 0.7 and vol_ratio > 0.5) and rs | lab_search | 2026-09-24 | -2.40% |
| Low-risk effect: evidence, explanations and approaches to en | kf_low_volatility | 2026-09-25 | -2.40% |
| Multi Signal hold=20 q=0.9 stop=4 | multi_signal | 2026-09-25 | -2.41% |
| Payday hold=3 stop=3 | payday | 2026-09-24 | -2.42% |
| rsi_reversion v2 (longer_hold) | rsi_reversion | 2026-09-24 | -2.42% |
| Relative Strength hold=20 q=0.95 stop=3.5 | relative_strength | 2026-09-24 | -2.42% |
| Trend Following hold=40 stop=3.5 | trend_following | 2026-09-24 | -2.43% |
| trend_following v2 (longer_hold) | trend_following | 2026-09-24 | -2.43% |
| Lab a8fc55: ((rank(pct_off_52w_low) > 0.7 or crosses_above(g | lab_search | 2026-09-24 | -2.43% |
| kf_other v2 (longer_hold) | kf_other | 2026-10-19 | -2.46% |
| The Cross-Section of Stock Returns: Rank-Based, Linear, and  | kf_quality | 2026-10-09 | -2.47% |
| Lab 9613d1: ((rank(rsi_14) > 0.2676 and drawdown_200 > 0.326 | lab_search | 2026-09-24 | -2.47% |
| VALUE PREMIUMS AND THE JANUARY EFFECT: INTERNATIONAL EVIDENC | kf_seasonality | 2026-10-15 | -2.49% |
| Book-to-Market Value Anomaly · reproduction · exit 3.0 | kf_value | 2026-09-25 | -2.50% |
| Book-to-Market Value Anomaly · reproduction · holding_period | kf_value | 2026-09-25 | -2.50% |
| Book-to-Market Value Anomaly · reproduction · universe liqui | kf_value | 2026-09-25 | -2.50% |
| kf_seasonality v3 (trend_filter) | kf_seasonality | 2026-11-17 | -2.50% |
| Lab 317410: ((rank(price_above_sma50) > 0.2901 and pct_off_5 | lab_search | 2026-09-24 | -2.51% |
| Lab 3202cd: ((rank(price_above_sma50) > 0.4844 and chaikin_o | lab_search | 2026-09-24 | -2.53% |
| Costly External Finance: · reproduction · stop -1.0 | kf_fundamental | 2026-10-08 | -2.54% |
| Tax expense momentum · reproduction · lookback 1.5 | kf_earnings_surprise | 2026-10-07 | -2.54% |
| piotroski_value · reproduction · universe liquid | kf_quality | 2026-10-23 | -2.55% |
| Lab 388dea: (rsi_14 < 30 and pct_off_52w_low > 0.5) | lab_search | 2026-09-24 | -2.55% |
| Lab ad7e58: ((rank(cci_20) > 0.3368 and pct_off_52w_low > 0. | lab_search | 2026-09-24 | -2.55% |
| R&D Alpha: Investment Intensity and Long-Term Stock Returns  | kf_fundamental | 2026-09-25 | -2.57% |
| Lab 82df98: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | -2.57% |
| Free Cash Flows and Price Momentum · reproduction · exit 3.0 | kf_momentum | 2026-10-21 | -2.57% |
| Lab 1ead34: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | -2.58% |
| Earnings, Business Cycle and Stock Returns · reproduction ·  | kf_earnings_surprise | 2026-10-02 | -2.59% |
| Growth Valuation hold=60 q=0.7 stop=5 | growth_valuation | 2026-09-24 | -2.60% |
| multi_signal v1 | multi_signal | 2026-09-24 | -2.60% |
| Payday hold=3 stop=2 | payday | 2026-09-24 | -2.62% |
| Lab a874d3: ((rank(price_above_sma50) > 0.424 and chaikin_os | lab_search | 2026-09-24 | -2.62% |
| The Cross-Section of Stock Returns: Rank-Based, Linear, and  | kf_quality | 2026-10-09 | -2.62% |
| The Long and Short of the Accrual Anomaly · reproduction | kf_quality | 2026-09-25 | -2.63% |
| VALUE PREMIUMS AND THE JANUARY EFFECT: INTERNATIONAL EVIDENC | kf_seasonality | 2026-10-15 | -2.63% |
| Lab 3e6b96: ((rank(price_above_sma50) > 0.4238 and macd < 0. | lab_search | 2026-09-24 | -2.63% |
| Free Cash Flows and Price Momentum · reproduction · holding_ | kf_momentum | 2026-10-21 | -2.63% |
| Lab be0486: ((rank(price_above_sma50) > 0.2785 and pct_off_5 | lab_search | 2026-09-24 | -2.66% |
| kf_quality v1 | kf_quality | 2026-09-24 | -2.67% |
| Profitability hold=40 q=0.9 stop=3 | profitability | 2026-09-24 | -2.68% |
| Earnings Surprise age=10 hold=40 q=0.9 · stop 6x ATR | earnings_surprise_stop6x | 2026-10-20 | -2.70% |
| Earnings Surprise age=10 hold=60 q=0.9 · stop 6x ATR | earnings_surprise_stop6x | 2026-10-20 | -2.70% |
| Free Cash Flows and Price Momentum · reproduction | kf_momentum | 2026-09-25 | -2.70% |
| Multifactor Asset Pricing Analysis of International Value In | kf_value | 2026-10-15 | -2.70% |
| Factoring in the Low-Volatility Factor · reproduction · exit | kf_low_volatility | 2026-09-30 | -2.72% |
| Factoring in the Low-Volatility Factor · reproduction · univ | kf_low_volatility | 2026-09-30 | -2.72% |
| Left-Tail Momentum: Underreaction to Bad News, Costly Arbitr | kf_reversal | 2026-10-13 | -2.72% |
| The Sophisticated and the Simple: the profitability of contr | kf_reversal | 2026-09-30 | -2.73% |
| COMBINING VALUE AND MOMENTUM · reproduction · holding_period | kf_hybrid | 2026-09-25 | -2.73% |
| CONSERVATISM AND CROSS-SECTIONAL VARIATION IN THE POST-EARNI | kf_earnings_surprise | 2026-10-01 | -2.74% |
| Lab 673ea6: ((rank(dollar_volume_20) > 0.5705 and price_abov | lab_search | 2026-09-24 | -2.74% |
| Replicating Private Equity with Value Investing, Homemade Le | kf_value | 2026-10-16 | -2.74% |
| Can the representativeness heuristic explain the asset growt | kf_fundamental | 2026-09-29 | -2.77% |
| Free Cash Flows and Price Momentum · reproduction · stop 1.0 | kf_momentum | 2026-10-21 | -2.78% |
| multi_signal v1 | multi_signal | 2026-09-24 | -2.78% |
| Free Cash Flows and Price Momentum · reproduction · stop -1. | kf_momentum | 2026-10-21 | -2.80% |
| Lab f90164: ((rank(price_above_sma50) > 0.2686 and pct_off_5 | lab_search | 2026-09-24 | -2.80% |
| Volatility Breakout hold=10 stop=3 vr=1.5 | volatility_breakout | 2026-09-24 | -2.81% |
| volatility_breakout v2 (longer_hold) | volatility_breakout | 2026-09-24 | -2.81% |
| Left-Tail Momentum: Underreaction to Bad News, Costly Arbitr | kf_reversal | 2026-10-13 | -2.81% |
| Left-Tail Momentum: Underreaction to Bad News, Costly Arbitr | kf_reversal | 2026-10-13 | -2.81% |
| Lab ce4e82: ((rank(roc_10) < 0.6511 and pct_off_52w_low > 0. | lab_search | 2026-09-24 | -2.83% |
| Lab 78c9a0: not(((chaikin_osc > -952682 or willr_14 > -82.26 | lab_search | 2026-09-24 | -2.83% |
| A Tale of Two Strategies: Cash Flow, Accruals and the · repr | kf_quality | 2026-10-09 | -2.86% |
| IMPACT OF CASH HOLDINGS ON INVESTMENT VALUE · reproduction · | kf_value | 2026-10-21 | -2.87% |
| IMPACT OF CASH HOLDINGS ON INVESTMENT VALUE · reproduction · | kf_value | 2026-10-21 | -2.87% |
| Lab 78095b: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | -2.88% |
| Lab 834981: ((rank(price_above_sma50) > 0.4435 and price_abo | lab_search | 2026-09-24 | -2.88% |
| Lab 0e72c2: ((rank(price_above_sma50) > 0.4314 and vol_ratio | lab_search | 2026-09-24 | -2.88% |
| fcf_to_price v1 | fcf_to_price | 2026-09-24 | -2.90% |
| Value + quality · reproduction · universe large_cap | kf_quality | 2026-10-22 | -2.92% |
| Frog in the Pan: Continuous Information and Momentum · repro | kf_momentum | 2026-10-23 | -2.92% |
| Lab 5b33f5: ((rank(price_above_sma50) > 0.3758 and pct_off_5 | lab_search | 2026-09-24 | -2.94% |
| The 52-week High Strategy and Information Uncertainty · repr | kf_breakout | 2026-09-25 | -2.94% |
| The 52-week High Strategy and Information Uncertainty · repr | kf_breakout | 2026-09-25 | -2.94% |
| Portfolio constituency rules and the value premium in the sm | kf_value | 2026-10-23 | -2.94% |
| Lab d2e5c9: ((rank(price_above_sma50) > 0.429 and vol_ratio  | lab_search | 2026-09-24 | -2.94% |
| kf_hybrid v1 | kf_hybrid | 2026-09-24 | -2.95% |
| Returns to Value Investing: Fundamentals or Limits to Arbitr | kf_fundamental | 2026-10-13 | -2.97% |
| Buffett’s Alpha · reproduction · holding_period 0.5 | kf_quality | 2026-10-20 | -2.98% |
| 52 weeks high effect in stocks · reproduction · stop -1.0 | kf_breakout | 2026-09-25 | -2.98% |
| Earnings Quality, Insider Trading, and Cost of Capital · rep | kf_quality | 2026-09-25 | -2.99% |
| Lab 0dcfbe: ((rank(price_above_sma50) > 0.4361 and atr_14 >  | lab_search | 2026-09-24 | -2.99% |
| Lab 4e2510: ((rank(chaikin_osc) < 0.7 and pct_off_52w_low >  | lab_search | 2026-09-24 | -2.99% |
| Relative Strength hold=20 q=0.85 stop=2.5 | relative_strength | 2026-09-24 | -2.99% |
| bollinger_reversion · reproduction · stop -1.0 | kf_mean_reversion | 2026-10-05 | -3.00% |
| Returns to Value Investing: Fundamentals or Limits to Arbitr | kf_fundamental | 2026-10-13 | -3.00% |
| Returns to Value Investing: Fundamentals or Limits to Arbitr | kf_fundamental | 2026-10-13 | -3.00% |
| Rsi Reversion hold=5 rsi=25 stop=3 | rsi_reversion | 2026-09-24 | -3.00% |
| A Tale of Two Strategies: Cash Flow, Accruals and the · repr | kf_quality | 2026-10-09 | -3.01% |
| A Tale of Two Strategies: Cash Flow, Accruals and the · repr | kf_quality | 2026-10-09 | -3.03% |
| Frog in the Pan: Continuous Information and Momentum · repro | kf_momentum | 2026-10-23 | -3.03% |
| Frog in the Pan: Continuous Information and Momentum · repro | kf_momentum | 2026-10-23 | -3.03% |
| Frog in the Pan: Continuous Information and Momentum · repro | kf_momentum | 2026-10-23 | -3.03% |
| Frog in the Pan: Continuous Information and Momentum · repro | kf_momentum | 2026-10-23 | -3.03% |
| Rsi Reversion hold=5 rsi=25 stop=2 | rsi_reversion | 2026-09-24 | -3.03% |
| Book-to-Market Value Anomaly · reproduction · universe large | kf_value | 2026-09-25 | -3.04% |
| Lab 2b333a: ((rank(price_above_sma50) > 0.443 and vol_ratio  | lab_search | 2026-09-24 | -3.06% |
| kf_mean_reversion v1 | kf_mean_reversion | 2026-09-24 | -3.07% |
| Lab 548bf0: ((rank(price_above_sma50) > 0.4675 and vol_ratio | lab_search | 2026-09-24 | -3.07% |
| The 52-week High Strategy and Information Uncertainty · repr | kf_breakout | 2026-09-25 | -3.09% |
| 52 weeks high effect in stocks · reproduction · holding_peri | kf_breakout | 2026-09-25 | -3.10% |
| Lab dccd58: ((rank(price_above_sma50) > 0.438 and vol_ratio  | lab_search | 2026-09-24 | -3.10% |
| Lab 4d7af7: ((rank(price_above_sma50) > 0.4695 and chaikin_o | lab_search | 2026-09-24 | -3.11% |
| Rising 200 · Stop 2.5 · exit tp=20.0 trail=- | momentum | 2026-09-23 | -3.11% |
| Lab 453bda: ((rank(rsi_14) > 0.4238 and drawdown_200 > 0.326 | lab_search | 2026-09-24 | -3.11% |
| Lab 2fff85: ((rank(price_above_sma50) > 0.4512 and atr_14 >  | lab_search | 2026-09-24 | -3.12% |
| Lab 00e0bb: ((rank(price_above_sma50) > 0.4435 and macd < 0. | lab_search | 2026-09-24 | -3.12% |
| Lab 8d2d67: ((rank(dollar_volume_20) > 0.7208 and price_abov | lab_search | 2026-09-24 | -3.13% |
| Lab 00efc7: ((rank(price_above_sma50) > 0.4241 or pct_off_52 | lab_search | 2026-09-24 | -3.17% |
| Volatility Breakout hold=10 stop=3 vr=2 | volatility_breakout | 2026-09-24 | -3.18% |
| volatility_breakout v2 (longer_hold) | volatility_breakout | 2026-09-24 | -3.18% |
| Lab 3fb684: ((rank(willr_14) > 0.6462 and drawdown_200 > 0.3 | lab_search | 2026-09-24 | -3.20% |
| Lab 6e7954: ((rank(price_above_sma50) > 0.4314 or pct_off_52 | lab_search | 2026-09-24 | -3.22% |
| Earnings Quality, Insider Trading, and Cost of Capital · rep | kf_quality | 2026-09-25 | -3.22% |
| Lab 8ea2ee: ((rank(log_dollar_volume) > 0.7 and pct_off_52w_ | lab_search | 2026-09-24 | -3.26% |
| Market Timing with Moving Averages · reproduction | kf_trend | 2026-09-25 | -3.27% |
| Returns to Value Investing: Fundamentals or Limits to Arbitr | kf_fundamental | 2026-10-13 | -3.29% |
| politician_buying v3 (trend_filter) | politician_buying | 2026-10-06 | -3.29% |
| multi_signal v1 | multi_signal | 2026-09-24 | -3.29% |
| Lab 26a349: ((rank(dollar_volume_20) > 0.8412 and price_abov | lab_search | 2026-09-24 | -3.30% |
| Lab a68c4d: ((rank(price_above_sma50) > 0.4665 and vol_ratio | lab_search | 2026-09-24 | -3.31% |
| Value + quality · reproduction · stop 1.0 | kf_quality | 2026-10-22 | -3.31% |
| Value + quality · reproduction · stop -1.0 | kf_quality | 2026-10-22 | -3.32% |
| Relative Strength hold=40 q=0.95 stop=2.5 | relative_strength | 2026-09-24 | -3.32% |
| relative_strength v2 (longer_hold) | relative_strength | 2026-09-24 | -3.32% |
| kf_value v2 (longer_hold) | kf_value | 2026-10-02 | -3.32% |
| The Sophisticated and the Simple: the profitability of contr | kf_reversal | 2026-09-30 | -3.34% |
| The Sophisticated and the Simple: the profitability of contr | kf_reversal | 2026-09-30 | -3.34% |
| The Sophisticated and the Simple: the profitability of contr | kf_reversal | 2026-09-30 | -3.34% |
| kf_other v2 (longer_hold) | kf_other | 2026-10-19 | -3.34% |
| Lab 02efc5: ((rank(price_above_sma50) > 0.427 and vol_ratio  | lab_search | 2026-09-24 | -3.35% |
| Lab 8e20ab: ((rank(rsi_14) > 0.3341 and drawdown_200 > 0.326 | lab_search | 2026-09-24 | -3.35% |
| THE VALUE IN FUNDAMENTAL ACCOUNTING INFORMATION · reproducti | kf_value | 2026-10-20 | -3.35% |
| THE VALUE IN FUNDAMENTAL ACCOUNTING INFORMATION · reproducti | kf_value | 2026-10-20 | -3.35% |
| THE VALUE IN FUNDAMENTAL ACCOUNTING INFORMATION · reproducti | kf_value | 2026-10-20 | -3.35% |
| Lab c1bb1c: ((rank(adx_14) > 0.5361 and pct_off_52w_low > 0. | lab_search | 2026-09-24 | -3.37% |
| Lab c9e472: ((rank(sma_50) < 0.7 and pct_off_52w_low > 0.535 | lab_search | 2026-09-24 | -3.37% |
| COMBINING VALUE AND MOMENTUM · reproduction · stop -1.0 | kf_hybrid | 2026-09-25 | -3.38% |
| Lab 16569d: ((rank(price_above_sma50) > 0.4314 and atr_14 >  | lab_search | 2026-09-24 | -3.39% |
| breakout_52w v2 (longer_hold) | breakout_52w | 2026-09-24 | -3.39% |
| January Effect in Stocks · reproduction · universe liquid | kf_seasonality | 2026-09-25 | -3.39% |
| Price and Earning Momentum · reproduction · holding_period 0 | kf_momentum | 2026-09-28 | -3.39% |
| Lab cabca0: (((pct_off_52w_low > 0.1661 or chaikin_osc > -2. | lab_search | 2026-09-24 | -3.40% |
| Using Firm Level Leverage as an Investment Strategy · reprod | kf_value | 2026-09-25 | -3.40% |
| Lab eca6cc: ((rank(price_above_sma50) > 0.424 and atr_14 > 0 | lab_search | 2026-09-24 | -3.40% |
| Lab b3299a: (((log_dollar_volume < 8.3866 and chaikin_osc <  | lab_search | 2026-09-24 | -3.41% |
| Lab 0fa2b8: ((rank(price_above_sma50) > 0.4241 and pct_off_5 | lab_search | 2026-09-24 | -3.43% |
| Lab dc6193: not(((chaikin_osc > -952682 or willr_14 > -86.53 | lab_search | 2026-09-24 | -3.43% |
| Lab c13726: ((rank(price_above_sma50) > 0.427 and pct_off_52 | lab_search | 2026-09-24 | -3.47% |
| Lab 5cbf57: ((rank(price_above_sma50) > 0.4291 and willr_14  | lab_search | 2026-09-24 | -3.47% |
| Lab 04bf2f: ((rank(price_above_sma50) > 0.4314 and atr_14 >  | lab_search | 2026-09-24 | -3.49% |
| Standardized Unexpected Earnings · reproduction · universe l | kf_earnings_surprise | 2026-09-25 | -3.49% |
| Lab cf4532: ((rank(dollar_volume_20) > 0.7 and price_above_s | lab_search | 2026-09-24 | -3.51% |
| Volatility Contraction hold=20 stop=2 zc=-1.5 | volatility_contraction | 2026-09-24 | -3.52% |
| volatility_contraction v2 (longer_hold) | volatility_contraction | 2026-09-24 | -3.52% |
| Corporate investment, short-term return reversal, and stock  | kf_reversal | 2026-10-12 | -3.53% |
| Factoring in the Low-Volatility Factor · reproduction · stop | kf_low_volatility | 2026-09-30 | -3.54% |
| piotroski_value · reproduction · stop 1.0 | kf_quality | 2026-10-23 | -3.54% |
| Portfolio constituency rules and the value premium in the sm | kf_value | 2026-10-23 | -3.54% |
| St Rsi Oversold hold=5 rsi=25 stop=2.5 | st_rsi_oversold | 2026-09-24 | -3.55% |
| Lab 2e2e6d: ((rank(price_above_sma50) > 0.3736 and pct_off_5 | lab_search | 2026-09-24 | -3.55% |
| Lab e6a72a: ((rank(log_dollar_volume) > 0.7374 and pct_off_5 | lab_search | 2026-09-24 | -3.56% |
| Lab ca1a53: ((rank(willr_14) > 0.3415 and pct_off_52w_low >  | lab_search | 2026-09-24 | -3.56% |
| Standardized Unexpected Earnings · reproduction · holding_pe | kf_earnings_surprise | 2026-09-25 | -3.56% |
| Lab b1ac04: ((rank(price_above_sma50) > 0.4314 and atr_14 >  | lab_search | 2026-09-24 | -3.56% |
| The 52-week High Strategy and Information Uncertainty · repr | kf_breakout | 2026-09-25 | -3.58% |
| Lab 3adc0f: ((rank(obv_rising) > 0.3247 and pct_off_52w_low  | lab_search | 2026-09-24 | -3.59% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-10-28 | -3.59% |
| Lab 202482: (rsi_14 < 33.7551 and pct_off_52w_low > 0.5038) | lab_search | 2026-09-24 | -3.61% |
| Volatility Contraction hold=20 stop=3 zc=-1.5 | volatility_contraction | 2026-09-24 | -3.62% |
| Lab a1fa73: ((rank(price_above_sma50) > 0.427 and pct_off_52 | lab_search | 2026-09-24 | -3.62% |
| Equity Performance of Zero Debt Firms vis-àvis Their Leverag | kf_quality | 2026-09-25 | -3.62% |
| Lab b25b52: ((rank(price_above_sma50) > 0.4314 and atr_14 >  | lab_search | 2026-09-24 | -3.63% |
| Lab e8d613: ((rank(price_above_sma50) > 0.3893 and atr_14 >  | lab_search | 2026-09-24 | -3.63% |
| obv_accumulation · reproduction · stop -1.0 | kf_momentum | 2026-11-03 | -3.64% |
| Lab ac2ec4: ((rank(price_above_sma50) > 0.4634 and macd < 0. | lab_search | 2026-09-24 | -3.64% |
| Lab afb147: ((rank(price_above_sma50) > 0.3619 and pct_off_5 | lab_search | 2026-09-24 | -3.64% |
| Lab bf5efd: ((rank(price_above_sma50) > 0.4414 and atr_14 >  | lab_search | 2026-09-24 | -3.64% |
| Analysis of the Bollinger bands and Ornstein-Uhlenbeck Model | kf_mean_reversion | 2026-09-25 | -3.65% |
| The Other Side of Value: The Gross Profitability Premium · r | kf_quality | 2026-09-30 | -3.65% |
| The Other Side of Value: The Gross Profitability Premium · r | kf_quality | 2026-09-30 | -3.65% |
| The Other Side of Value: The Gross Profitability Premium · r | kf_quality | 2026-09-30 | -3.65% |
| The Other Side of Value: The Gross Profitability Premium · r | kf_quality | 2026-09-30 | -3.65% |
| Lab d86bb9: ((rank(price_above_sma50) > 0.4314 and atr_14 >  | lab_search | 2026-09-24 | -3.65% |
| Lab 3ab133: ((rank(price_above_sma50) > 0.4314 and atr_14 >  | lab_search | 2026-09-24 | -3.65% |
| Lab 5465a8: ((rank(price_above_sma50) > 0.4291 and pct_off_5 | lab_search | 2026-09-24 | -3.66% |
| Quality Momentum hold=20 q=0.7 stop=3.5 | quality_momentum | 2026-09-24 | -3.66% |
| Extrapolators at the Gate: Market-wide Misvaluation and the  | kf_value | 2026-10-14 | -3.68% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-10-15 | -3.68% |
| THE VALUE IN FUNDAMENTAL ACCOUNTING INFORMATION · reproducti | kf_value | 2026-10-20 | -3.68% |
| Lab a45806: not(((chaikin_osc > -1.18925e+06 or willr_14 > - | lab_search | 2026-09-24 | -3.68% |
| Lab fb9275: ((rank(macd) > 0.7 and price_above_sma200 < 0.5) | lab_search | 2026-09-24 | -3.69% |
| Finding Consistent Trends with Strong Momentum – Rsi for Tre | kf_momentum | 2026-10-29 | -3.69% |
| st_momentum_1d v3 (trend_filter) | st_momentum_1d | 2026-09-25 | -3.70% |
| Debt Reduction hold=40 n=126 stop=5 | debt_reduction | 2026-09-24 | -3.71% |
| Returns to Value Investing: Fundamentals or Limits to Arbitr | kf_fundamental | 2026-10-13 | -3.72% |
| Lab c01e0d: ((rank(price_above_sma50) > 0.427 and atr_14 > 0 | lab_search | 2026-09-24 | -3.72% |
| volatility_breakout v2 (longer_hold) | volatility_breakout | 2026-09-24 | -3.72% |
| Lab 4b1705: ((rank(price_above_sma50) > 0.4314 and atr_14 >  | lab_search | 2026-09-24 | -3.74% |
| Lab ef9984: ((rank(log_dollar_volume) > 0.7 and pct_off_52w_ | lab_search | 2026-09-24 | -3.74% |
| Lab e92e62: ((rank(price_above_sma50) > 0.4314 and atr_14 >  | lab_search | 2026-09-24 | -3.74% |
| Lab 6d3352: ((rank(price_above_sma50) > 0.4241 and pct_off_5 | lab_search | 2026-09-24 | -3.75% |
| Lab 3dcfd0: ((rank(price_above_sma50) > 0.3971 and atr_14 >  | lab_search | 2026-09-24 | -3.75% |
| Book-to-Market Value Anomaly · reproduction · stop 1.0 | kf_value | 2026-09-25 | -3.76% |
| Can the representativeness heuristic explain the asset growt | kf_fundamental | 2026-09-29 | -3.80% |
| Factor investing: get your exposures right! · reproduction · | kf_factor | 2026-10-07 | -3.80% |
| Book-to-Market Value Anomaly · reproduction · stop -1.0 | kf_value | 2026-09-25 | -3.81% |
| kf_fundamental v2 (longer_hold) | kf_fundamental | 2026-11-10 | -3.83% |
| Does Trend Following Work on Stocks · reproduction · exit 3. | kf_trend | 2026-10-14 | -3.84% |
| Does Trend Following Work on Stocks · reproduction · univers | kf_trend | 2026-10-14 | -3.84% |
| Dividend q=0.8 | dividend | 2026-09-24 | -3.85% |
| Earnings Revision q=0.8 | earnings_revision | 2026-09-24 | -3.85% |
| Eps Growth q=0.8 | eps_growth | 2026-09-24 | -3.85% |
| Fcf Yield q=0.8 | fcf_yield | 2026-09-24 | -3.85% |
| Revenue Growth q=0.8 | revenue_growth | 2026-09-24 | -3.85% |
| Roic q=0.8 | roic | 2026-09-24 | -3.85% |
| Lab da19a8: ((not(sma_200 > 43.3409) and (obv_rising < 1 and | lab_search | 2026-09-24 | -3.86% |
| Earnings, Business Cycle and Stock Returns · reproduction ·  | kf_earnings_surprise | 2026-10-02 | -3.87% |
| piotroski_value · reproduction · stop -1.0 | kf_quality | 2026-10-23 | -3.88% |
| Skewness, Individual Investor Preference, and the Cross-Sect | kf_reversal | 2026-10-13 | -3.88% |
| Lab 76421f: ((rank(price_above_sma50) > 0.4665 and atr_14 >  | lab_search | 2026-09-24 | -3.88% |
| momentum_pullback · reproduction · stop -1.0 | kf_momentum | 2026-10-30 | -3.89% |
| THE VALUE IN FUNDAMENTAL ACCOUNTING INFORMATION · reproducti | kf_value | 2026-10-20 | -3.89% |
| Standardized Unexpected Earnings · reproduction · exit 3.0 | kf_earnings_surprise | 2026-09-25 | -3.91% |
| kf_earnings_surprise v1 | kf_earnings_surprise | 2026-09-24 | -3.91% |
| Lab bda11e: ((rank(price_above_sma50) > 0.443 and atr_14 > 0 | lab_search | 2026-09-24 | -3.91% |
| Lab 8af704: ((rank(roc_10) < 0.7 and pct_off_52w_low > 0.5)  | lab_search | 2026-09-24 | -3.92% |
| rd_intensity v3 (trend_filter) | rd_intensity | 2026-09-24 | -3.92% |
| Lab c875c0: ((rank(price_above_sma50) > 0.3963 and pct_off_5 | lab_search | 2026-09-24 | -3.93% |
| Lab e5191d: not(((chaikin_osc > -952682 or willr_14 > -86.53 | lab_search | 2026-09-24 | -3.97% |
| Trading volume, Price Momentum, and the 52-week High Price M | kf_momentum | 2026-10-20 | -3.98% |
| Lab 5fde29: ((rank(price_above_sma50) > 0.4238 and atr_14 >  | lab_search | 2026-09-24 | -3.98% |
| Value Book hold=60 q=0.8 stop=5 | value_book | 2026-09-24 | -4.00% |
| Value vs. Growth: What Drives the Value Premium? · reproduct | kf_value | 2026-10-21 | -4.00% |
| Lab 5545ba: ((rank(price_above_sma50) > 0.4414 and vol_ratio | lab_search | 2026-09-24 | -4.01% |
| Changes in Price-Earnings Ratios and Excess Returns on the   | kf_value | 2026-10-19 | -4.01% |
| Lab 3f9124: ((rank(price_above_sma50) > 0.4675 and vol_ratio | lab_search | 2026-09-24 | -4.02% |
| Rsi Reversion hold=10 rsi=25 stop=2 | rsi_reversion | 2026-09-24 | -4.03% |
| rsi_reversion v2 (longer_hold) | rsi_reversion | 2026-09-24 | -4.03% |
| Lab 543212: ((rank(price_above_sma50) > 0.2711 and pct_off_5 | lab_search | 2026-09-24 | -4.04% |
| Lab e3c18c: ((rank(price_above_sma50) > 0.4314 and atr_14 >  | lab_search | 2026-09-24 | -4.04% |
| Immediate and Subsequent Market Responses to Earnings Announ | kf_earnings_surprise | 2026-10-05 | -4.04% |
| Relative Strength hold=20 q=0.85 stop=3.5 | relative_strength | 2026-09-24 | -4.05% |
| The pricing of accruals for profit and loss firms · reproduc | kf_quality | 2026-09-25 | -4.05% |
| Do Earnings Explain the January Effect? · reproduction · sto | kf_seasonality | 2026-10-13 | -4.06% |
| Lab 2b72d7: ((rank(dollar_volume_20) > 0.9499 and price_abov | lab_search | 2026-09-24 | -4.06% |
| A Tale of Two Strategies: Cash Flow, Accruals and the · repr | kf_quality | 2026-09-25 | -4.08% |
| Lab 2cd56a: ((rank(price_above_sma50) > 0.4414 and pct_off_5 | lab_search | 2026-09-24 | -4.08% |
| VALUE PREMIUMS AND THE JANUARY EFFECT: INTERNATIONAL EVIDENC | kf_seasonality | 2026-10-15 | -4.08% |
| Value + momentum · reproduction | kf_hybrid | 2026-09-25 | -4.08% |
| piotroski_value · reproduction · exit 3.0 | kf_quality | 2026-10-23 | -4.08% |
| piotroski_value · reproduction · holding_period 0.5 | kf_quality | 2026-10-23 | -4.08% |
| Lab a8a693: ((rank(rsi_14) > 0.7 or pct_off_52w_low > 0.5) a | lab_search | 2026-09-24 | -4.10% |
| Low-risk effect: evidence, explanations and approaches to en | kf_low_volatility | 2026-09-25 | -4.10% |
| Lab 2ec418: ((rank(price_above_sma50) > 0.4185 and vol_ratio | lab_search | 2026-09-24 | -4.10% |
| On the Performance of Cyclically Adjusted Valuation Measures | kf_value | 2026-10-14 | -4.11% |
| Driven to Distraction: Extraneous Events and Underreaction t | kf_earnings_surprise | 2026-09-25 | -4.11% |
| Lab 768ac5: ((rank(roc_10) > 0.484 and golden_cross < 0.5) a | lab_search | 2026-09-24 | -4.12% |
| kf_value v2 (longer_hold) | kf_value | 2026-10-02 | -4.12% |
| Lab b2f3c1: ((rank(price_above_sma50) > 0.4675 and vol_ratio | lab_search | 2026-09-24 | -4.12% |
| The Other Side of Value: The Gross Profitability Premium · r | kf_quality | 2026-09-30 | -4.13% |
| momentum_pullback · reproduction · exit 3.0 | kf_momentum | 2026-10-30 | -4.15% |
| momentum_pullback · reproduction · universe liquid | kf_momentum | 2026-10-30 | -4.15% |
| Lab acefab: ((rank(price_above_sma50) > 0.4494 and atr_14 >  | lab_search | 2026-09-24 | -4.16% |
| momentum_pullback · reproduction · universe large_cap | kf_momentum | 2026-10-30 | -4.17% |
| Lab 517825: ((rank(price_above_sma50) > 0.4634 and vol_ratio | lab_search | 2026-09-24 | -4.20% |
| Volatility Breakout hold=10 stop=2 vr=1.5 | volatility_breakout | 2026-09-25 | -4.20% |
| Why momentum concentrates among overvalued stocks · reproduc | kf_momentum | 2026-10-15 | -4.21% |
| Lab ec24a7: ((rank(dollar_volume_20) > 0.7 and pct_off_52w_l | lab_search | 2026-09-24 | -4.21% |
| Lab 5f70ae: ((rank(price_above_sma50) > 0.4675 and vol_ratio | lab_search | 2026-09-24 | -4.21% |
| Lab a4256e: ((rank(price_above_sma50) > 0.4675 and vol_ratio | lab_search | 2026-09-24 | -4.22% |
| Profitability hold=60 q=0.9 stop=3 | profitability | 2026-09-24 | -4.22% |
| Lab 22b0ba: ((rank(price_above_sma50) > 0.4675 and vol_ratio | lab_search | 2026-09-24 | -4.23% |
| Tax expense momentum · reproduction · lookback 0.5 | kf_earnings_surprise | 2026-10-07 | -4.23% |
| Lab e11e17: ((rank(price_above_sma50) > 0.4675 and vol_ratio | lab_search | 2026-09-24 | -4.24% |
| Extrapolators at the Gate: Market-wide Misvaluation and the  | kf_value | 2026-10-14 | -4.24% |
| Lab e8a236: not(((chaikin_osc > -952682 or willr_14 > -60.09 | lab_search | 2026-09-24 | -4.24% |
| ma_cross v2 (longer_hold) | ma_cross | 2026-09-24 | -4.24% |
| Changes in Price-Earnings Ratios and Excess Returns on the   | kf_value | 2026-10-19 | -4.25% |
| Lab 80a6b4: ((rank(stoch_d) > 0.3379 and pct_off_52w_low > 0 | lab_search | 2026-09-24 | -4.25% |
| Lab 981a83: ((rank(price_above_sma50) > 0.4494 and atr_14 >  | lab_search | 2026-09-24 | -4.26% |
| Lab b5aa62: ((rank(price_above_sma50) > 0.4238 and atr_14 >  | lab_search | 2026-09-24 | -4.26% |
| Lab fc629b: ((rank(rsi_14) < 0.7 and pct_off_52w_low > 0.5)  | lab_search | 2026-09-24 | -4.26% |
| Lab d69c19: ((rank(price_above_sma50) > 0.478 and price_abov | lab_search | 2026-09-24 | -4.27% |
| Company Fundamentals and Equity Returns in India · reproduct | kf_value | 2026-10-22 | -4.27% |
| Lab a48ee7: (rsi_14 < 36.8731 and pct_off_52w_low > 0.6912) | lab_search | 2026-09-24 | -4.28% |
| Connecting book rate of return to risk and return: the infor | kf_value | 2026-10-16 | -4.28% |
| Lab 1f793a: ((rank(bb_pct) > 0.7183 and chaikin_osc < 0.5) a | lab_search | 2026-09-24 | -4.29% |
| Lab 727c7e: ((rank(price_above_sma50) > 0.4314 and atr_14 >  | lab_search | 2026-09-24 | -4.29% |
| Lab 469060: ((rank(price_above_sma50) > 0.4675 and vol_ratio | lab_search | 2026-09-24 | -4.30% |
| earnings_surprise v1 | earnings_surprise | 2026-09-24 | -4.30% |
| earnings_surprise v1 | earnings_surprise | 2026-09-24 | -4.30% |
| Lab c2aa7b: ((rank(price_above_sma50) > 0.4675 and vol_ratio | lab_search | 2026-09-24 | -4.31% |
| Portfolio constituency rules and the value premium in the sm | kf_value | 2026-10-23 | -4.31% |
| Portfolio constituency rules and the value premium in the sm | kf_value | 2026-10-23 | -4.31% |
| Portfolio constituency rules and the value premium in the sm | kf_value | 2026-10-23 | -4.31% |
| Short- and Long-Horizon Behavioral Factors · reproduction ·  | kf_factor | 2026-10-08 | -4.32% |
| obv_accumulation · reproduction · universe large_cap | kf_momentum | 2026-11-03 | -4.32% |
| Do Earnings Explain the January Effect? · reproduction · hol | kf_seasonality | 2026-10-13 | -4.34% |
| THE VALUE IN FUNDAMENTAL ACCOUNTING INFORMATION · reproducti | kf_value | 2026-10-20 | -4.35% |
| Debt Reduction hold=40 n=63 stop=5 | debt_reduction | 2026-09-24 | -4.37% |
| VALUE PREMIUMS AND THE JANUARY EFFECT: INTERNATIONAL EVIDENC | kf_seasonality | 2026-10-15 | -4.37% |
| VALUE PREMIUMS AND THE JANUARY EFFECT: INTERNATIONAL EVIDENC | kf_seasonality | 2026-10-15 | -4.37% |
| Lab 207a79: ((crosses_above(rank(rsi_14), 0.7) or pct_off_52 | lab_search | 2026-09-24 | -4.37% |
| Lab fc442d: (((pct_off_52w_low > 0.1661 or chaikin_osc > -1. | lab_search | 2026-09-24 | -4.38% |
| multi_signal v1 | multi_signal | 2026-09-24 | -4.38% |
| Deflating Profitability · reproduction · stop 1.0 | kf_quality | 2026-10-13 | -4.38% |
| kf_seasonality v2 (longer_hold) | kf_seasonality | 2026-10-22 | -4.39% |
| Lab 716ea0: ((rank(price_above_sma50) > 0.4435 and price_abo | lab_search | 2026-09-24 | -4.39% |
| Left-Tail Momentum: Underreaction to Bad News, Costly Arbitr | kf_reversal | 2026-10-13 | -4.39% |
| Immediate and Subsequent Market Responses to Earnings Announ | kf_earnings_surprise | 2026-10-05 | -4.41% |
| Low-risk effect: evidence, explanations and approaches to en | kf_low_volatility | 2026-09-25 | -4.42% |
| Lab 358491: ((rank(price_above_sma50) > 0.4238 and price_abo | lab_search | 2026-09-24 | -4.42% |
| Lab 74dd77: ((rank(price_above_sma50) > 0.4038 and price_abo | lab_search | 2026-09-24 | -4.42% |
| Lab 7942ac: ((rank(price_above_sma50) > 0.429 and price_abov | lab_search | 2026-09-24 | -4.42% |
| Lab c1f386: ((rank(price_above_sma50) > 0.429 and macd < 0.3 | lab_search | 2026-09-24 | -4.43% |
| kf_trend v2 (longer_hold) | kf_trend | 2026-10-01 | -4.44% |
| Deflating Profitability · reproduction · stop -1.0 | kf_quality | 2026-10-13 | -4.45% |
| Relative Strength hold=40 q=0.95 stop=3.5 | relative_strength | 2026-09-24 | -4.45% |
| relative_strength v2 (longer_hold) | relative_strength | 2026-09-24 | -4.45% |
| Lab af69dd: ((rank(price_above_sma50) > 0.424 and macd_signa | lab_search | 2026-09-24 | -4.46% |
| Lab c3f910: ((rank(log_dollar_volume) > 0.7 and price_above_ | lab_search | 2026-09-24 | -4.46% |
| Bollinger Reversion band=0.05 hold=10 stop=3 | bollinger_reversion | 2026-09-24 | -4.47% |
| bollinger_reversion v2 (longer_hold) | bollinger_reversion | 2026-09-24 | -4.47% |
| Factoring in the Low-Volatility Factor · reproduction · univ | kf_low_volatility | 2026-09-30 | -4.48% |
| momentum_pullback · reproduction · stop 1.0 | kf_momentum | 2026-10-30 | -4.48% |
| Lab 1745d9: ((rank(macd) > 0.7 and atr_14 > 0.5) and rsi_14  | lab_search | 2026-09-24 | -4.48% |
| Lab dfd371: ((rank(price_above_sma50) > 0.4842 and vol_ratio | lab_search | 2026-09-24 | -4.49% |
| Breakout 52W hold=20 near=0.99 stop=2 | breakout_52w | 2026-09-24 | -4.49% |
| breakout_52w v2 (longer_hold) | breakout_52w | 2026-09-24 | -4.49% |
| Finding Consistent Trends with Strong Momentum – Rsi for Tre | kf_momentum | 2026-09-25 | -4.50% |
| Lab f8f8cd: ((rank(price_above_sma50) > 0.4291 and macd_sign | lab_search | 2026-09-24 | -4.50% |
| Lab 3a34b4: not(((chaikin_osc > -952682 or willr_14 > -86.53 | lab_search | 2026-09-24 | -4.51% |
| Lab 3f12ab: not(((chaikin_osc > -952682 or willr_14 > -86.53 | lab_search | 2026-09-24 | -4.51% |
| Lab 907f7b: ((rank(price_above_sma50) > 0.4494 and vol_ratio | lab_search | 2026-09-24 | -4.52% |
| Lab 9551d6: ((rank(price_above_sma50) > 0.4514 and price_abo | lab_search | 2026-09-24 | -4.54% |
| IMPACT OF CASH HOLDINGS ON INVESTMENT VALUE · reproduction · | kf_value | 2026-10-21 | -4.55% |
| Lab 8c8b83: ((rank(price_above_sma50) > 0.4241 and price_abo | lab_search | 2026-09-24 | -4.57% |
| Lab 16a314: ((rank(price_above_sma50) > 0.429 and price_abov | lab_search | 2026-09-24 | -4.57% |
| Lab e221d9: ((rank(price_above_sma50) > 0.3867 and price_abo | lab_search | 2026-09-24 | -4.57% |
| Lab b427a0: ((rank(price_above_sma50) > 0.4291 and price_abo | lab_search | 2026-09-24 | -4.58% |
| Payday hold=2 stop=2 | payday | 2026-09-24 | -4.58% |
| Payday hold=2 stop=3 | payday | 2026-09-24 | -4.58% |
| kf_quality v2 (longer_hold) | kf_quality | 2026-10-16 | -4.59% |
| Factoring Profitability · reproduction · holding_period 2.0 | kf_quality | 2026-09-30 | -4.60% |
| Lab 2ffed9: ((rank(price_above_sma50) > 0.427 and golden_cro | lab_search | 2026-09-24 | -4.60% |
| Lab 1efb7e: ((rank(price_above_sma50) > 0.4688 and price_abo | lab_search | 2026-09-24 | -4.60% |
| Value + momentum · reproduction · exit 3.0 | kf_hybrid | 2026-10-01 | -4.61% |
| Value + momentum · reproduction · holding_period 0.5 | kf_hybrid | 2026-10-01 | -4.61% |
| Value + momentum · reproduction · holding_period 2.0 | kf_hybrid | 2026-10-01 | -4.61% |
| Lab cb6e77: ((rank(price_above_sma50) > 0.3978 and price_abo | lab_search | 2026-09-24 | -4.62% |
| Deflating Profitability · reproduction · exit 3.0 | kf_quality | 2026-10-13 | -4.63% |
| Deflating Profitability · reproduction · holding_period 0.5 | kf_quality | 2026-10-13 | -4.63% |
| Deflating Profitability · reproduction · universe large_cap | kf_quality | 2026-10-13 | -4.63% |
| Deflating Profitability · reproduction · universe liquid | kf_quality | 2026-10-13 | -4.63% |
| Lab 63e841: ((rank(price_above_sma50) > 0.429 and price_abov | lab_search | 2026-09-24 | -4.63% |
| Lab 0b5f03: ((rank(price_above_sma50) > 0.4238 and price_abo | lab_search | 2026-09-24 | -4.64% |
| obv_accumulation · reproduction · stop 1.0 | kf_momentum | 2026-11-03 | -4.64% |
| Left-Tail Momentum: Underreaction to Bad News, Costly Arbitr | kf_reversal | 2026-10-13 | -4.65% |
| Lab 169568: ((rank(willr_14) < 0.7 and pct_off_52w_low > 0.5 | lab_search | 2026-09-24 | -4.65% |
| Evaluating the Seasonality and Persistence of ETFs Performan | kf_seasonality | 2026-09-25 | -4.65% |
| Lab 2f8a4b: ((rank(price_above_sma50) > 0.4241 and golden_cr | lab_search | 2026-09-24 | -4.65% |
| Lab 4184d6: ((rank(price_above_sma50) > 0.424 and price_abov | lab_search | 2026-09-24 | -4.65% |
| Lab 04e5a6: ((rank(price_above_sma50) > 0.4414 and price_abo | lab_search | 2026-09-24 | -4.66% |
| Lab 7bc7e1: ((rank(price_above_sma50) > 0.4314 and price_abo | lab_search | 2026-09-24 | -4.66% |
| Lab 00db7c: ((rank(price_above_sma50) > 0.4414 and price_abo | lab_search | 2026-09-24 | -4.67% |
| Lab 8aaea8: (dollar_volume_20 > 1.69446e+07 and (crosses_bel | lab_search | 2026-09-24 | -4.67% |
| Lab c756f9: ((rank(price_above_sma50) > 0.4238 and price_abo | lab_search | 2026-09-24 | -4.67% |
| Lab 7c4e90: ((rank(price_above_sma50) > 0.4361 and atr_14 >  | lab_search | 2026-09-24 | -4.67% |
| Lab 290d13: ((rank(price_above_sma50) > 0.4634 and price_abo | lab_search | 2026-09-24 | -4.68% |
| Lab 13ba29: ((rank(price_above_sma50) > 0.443 and price_abov | lab_search | 2026-09-24 | -4.68% |
| Volatility Breakout hold=10 stop=3 vr=1.5 | volatility_breakout | 2026-09-25 | -4.68% |
| Lab 46ac4c: ((rank(price_above_sma50) > 0.4414 and golden_cr | lab_search | 2026-09-24 | -4.68% |
| Lab c212d0: ((rank(price_above_sma50) > 0.4494 and price_abo | lab_search | 2026-09-24 | -4.69% |
| Lab 9ed0b2: ((rank(price_above_sma50) > 0.443 and golden_cro | lab_search | 2026-09-24 | -4.69% |
| Lab aec70b: ((rank(price_above_sma50) > 0.4775 and price_abo | lab_search | 2026-09-24 | -4.70% |
| Lab dd3160: (rsi_14 < 34.5694 and pct_off_52w_low > 0.5) | lab_search | 2026-09-24 | -4.70% |
| Company Fundamentals and Equity Returns in India · reproduct | kf_value | 2026-10-22 | -4.70% |
| Lab 99e3a9: ((rank(price_above_sma50) > 0.437 and price_abov | lab_search | 2026-09-24 | -4.71% |
| Left-Tail Momentum: Underreaction to Bad News, Costly Arbitr | kf_reversal | 2026-10-13 | -4.71% |
| Lab 569173: ((rank(price_above_sma50) > 0.427 and price_abov | lab_search | 2026-09-24 | -4.71% |
| Company Fundamentals and Equity Returns in India · reproduct | kf_value | 2026-10-22 | -4.72% |
| Company Fundamentals and Equity Returns in India · reproduct | kf_value | 2026-10-22 | -4.72% |
| Lab 365d31: ((rank(price_above_sma50) > 0.4241 and price_abo | lab_search | 2026-09-24 | -4.72% |
| Lab 83f0f5: ((rank(price_above_sma50) > 0.4845 and price_abo | lab_search | 2026-09-24 | -4.72% |
| rsi_reversion v2 (longer_hold) | rsi_reversion | 2026-09-24 | -4.73% |
| Quality Momentum hold=20 q=0.8 stop=3.5 | quality_momentum | 2026-09-24 | -4.74% |
| Lab 3238c6: ((rank(price_above_sma50) > 0.4704 and golden_cr | lab_search | 2026-09-24 | -4.75% |
| kf_momentum v1 | kf_momentum | 2026-09-24 | -4.75% |
| Lab 4ebd1b: ((rank(price_above_sma50) > 0.4675 and price_abo | lab_search | 2026-09-24 | -4.76% |
| Debt Reduction hold=60 n=63 stop=5 | debt_reduction | 2026-09-24 | -4.76% |
| Volatility Breakout hold=10 stop=2 vr=1.5 | volatility_breakout | 2026-09-24 | -4.77% |
| volatility_breakout v2 (longer_hold) | volatility_breakout | 2026-09-24 | -4.77% |
| Lab 434a29: ((rank(price_above_sma50) > 0.424 and price_abov | lab_search | 2026-09-24 | -4.77% |
| Lab c2c7a8: ((rank(price_above_sma50) > 0.4414 and price_abo | lab_search | 2026-09-24 | -4.79% |
| Lab 9a7404: (crosses_below(rsi_14, 35.3472) and pct_off_52w_ | lab_search | 2026-09-24 | -4.79% |
| Skewness, Individual Investor Preference, and the Cross-Sect | kf_reversal | 2026-10-13 | -4.82% |
| Skewness, Individual Investor Preference, and the Cross-Sect | kf_reversal | 2026-10-13 | -4.82% |
| Skewness, Individual Investor Preference, and the Cross-Sect | kf_reversal | 2026-10-13 | -4.82% |
| Lab 35447f: ((rank(price_above_sma50) > 0.4634 and golden_cr | lab_search | 2026-09-24 | -4.82% |
| Ma Cross hold=10 stop=2 | ma_cross | 2026-09-24 | -4.82% |
| High Volatility q=0.2 | high_volatility | 2026-09-24 | -4.82% |
| Low Volatility q=0.2 | low_volatility | 2026-09-24 | -4.82% |
| Quality Momentum hold=40 q=0.8 stop=2.5 | quality_momentum | 2026-09-24 | -4.84% |
| Lab 33fff7: (((log_dollar_volume < 8.3238 and chaikin_osc <  | lab_search | 2026-09-24 | -4.85% |
| Factoring in the Low-Volatility Factor · reproduction · hold | kf_low_volatility | 2026-09-30 | -4.85% |
| Lab bd95cd: ((rank(price_above_sma50) > 0.4494 and golden_cr | lab_search | 2026-09-24 | -4.85% |
| COMBINING VALUE AND MOMENTUM · reproduction · lookback 0.5 | kf_hybrid | 2026-09-25 | -4.86% |
| Does Trend Following Work on Stocks · reproduction · stop -1 | kf_trend | 2026-10-14 | -4.86% |
| Lab 34e48e: ((rank(price_above_sma50) > 0.4795 and golden_cr | lab_search | 2026-09-24 | -4.86% |
| Lab 53acb3: ((rank(price_above_sma50) > 0.4494 and golden_cr | lab_search | 2026-09-24 | -4.87% |
| Lab 22f26c: ((rank(price_above_sma50) > 0.4146 and price_abo | lab_search | 2026-09-24 | -4.87% |
| Lab 9bdf34: ((rank(price_above_sma50) > 0.4449 and price_abo | lab_search | 2026-09-24 | -4.89% |
| Lab 1d3621: ((rank(price_above_sma50) > 0.443 and price_abov | lab_search | 2026-09-24 | -4.89% |
| Lab ca484f: ((rank(price_above_sma50) > 0.4494 and price_abo | lab_search | 2026-09-24 | -4.89% |
| The Long and Short of the Accrual Anomaly · reproduction · h | kf_quality | 2026-10-15 | -4.90% |
| Rsi Reversion hold=10 rsi=25 stop=3 | rsi_reversion | 2026-09-24 | -4.91% |
| rsi_reversion v2 (longer_hold) | rsi_reversion | 2026-09-24 | -4.91% |
| Lab c5b122: ((rank(macd) > 0.7 and roc_10 < 0.5) and rsi_14  | lab_search | 2026-09-24 | -4.93% |
| Lab 8e10e6: ((rank(price_above_sma50) > 0.4414 and pct_off_5 | lab_search | 2026-09-24 | -4.93% |
| St Stoch Oversold hold=3 k=20 stop=2.5 | st_stoch_oversold | 2026-09-24 | -4.94% |
| The Optimism Cycle: Sell in May · reproduction · stop -1.0 | kf_seasonality | 2026-10-13 | -4.95% |
| Lab f1d94c: ((rank(rsi_14) > 0.7 or pct_off_52w_low > 0.5) a | lab_search | 2026-09-24 | -4.96% |
| Multifactor Asset Pricing Analysis of International Value In | kf_value | 2026-09-25 | -4.98% |
| Portfolio constituency rules and the value premium in the sm | kf_value | 2026-09-25 | -4.98% |
| The Sophisticated and the Simple: the profitability of contr | kf_reversal | 2026-09-25 | -4.98% |
| Value vs. Growth: What Drives the Value Premium? · reproduct | kf_value | 2026-09-25 | -4.98% |
| Relevansi Informasi Anomali Akrual dalam Pembentukan Portofo | kf_fundamental | 2026-09-28 | -4.98% |
| The Persistence of the Accruals Anomaly · reproduction · uni | kf_mean_reversion | 2026-09-25 | -4.98% |
| kf_trend v2 (longer_hold) | kf_trend | 2026-10-14 | -5.01% |
| Lab ec9ddb: ((rank(log_dollar_volume) > 0.7 and price_above_ | lab_search | 2026-09-24 | -5.01% |
| The Halloween Effect in US Sectors · reproduction · stop -1. | kf_seasonality | 2026-09-25 | -5.02% |
| Lab cd855b: ((rank(dollar_volume_20) > 0.7477 and price_abov | lab_search | 2026-09-24 | -5.02% |
| Fundamental momentum · reproduction · universe liquid | kf_earnings_surprise | 2026-10-16 | -5.02% |
| Post-earnings announcement drift · reproduction · universe l | kf_earnings_surprise | 2026-10-16 | -5.02% |
| Lab 89e17a: ((rank(price_above_sma50) > 0.4435 and price_abo | lab_search | 2026-09-24 | -5.03% |
| Lab be86fb: ((rank(price_above_sma50) > 0.4498 and price_abo | lab_search | 2026-09-24 | -5.03% |
| Lab f8edc5: ((rank(price_above_sma50) > 0.3501 and pct_off_5 | lab_search | 2026-09-24 | -5.05% |
| Lab 5ea000: ((rank(dollar_volume_20) > 0.6638 and price_abov | lab_search | 2026-09-24 | -5.05% |
| Lab 18338f: not(((chaikin_osc > -952682 or chaikin_osc > -10 | lab_search | 2026-09-24 | -5.05% |
| Lab ff214f: not(((chaikin_osc > -919416 or crosses_above(wil | lab_search | 2026-09-24 | -5.05% |
| Price and Earning Momentum · reproduction · stop -1.0 | kf_momentum | 2026-09-28 | -5.06% |
| value_book v1 | value_book | 2026-09-24 | -5.06% |
| St Bollinger Low hold=3 stop=2.5 | st_bollinger_low | 2026-09-24 | -5.07% |
| CONSERVATISM AND CROSS-SECTIONAL VARIATION IN THE POST-EARNI | kf_earnings_surprise | 2026-10-01 | -5.07% |
| The Halloween Effect in US Sectors · reproduction · exit 3.0 | kf_seasonality | 2026-09-25 | -5.07% |
| The Halloween Effect in US Sectors · reproduction · holding_ | kf_seasonality | 2026-09-25 | -5.07% |
| The Halloween Effect in US Sectors · reproduction · holding_ | kf_seasonality | 2026-09-25 | -5.07% |
| The Halloween Effect in US Sectors · reproduction · universe | kf_seasonality | 2026-09-25 | -5.07% |
| kf_seasonality v1 | kf_seasonality | 2026-09-24 | -5.07% |
| piotroski_value · reproduction | kf_quality | 2026-09-25 | -5.08% |
| Rising 200 · Stop 5.0 c | momentum | 2026-09-04 | -5.08% |
| obv_accumulation · reproduction · exit 3.0 | kf_momentum | 2026-11-03 | -5.08% |
| obv_accumulation · reproduction · holding_period 0.5 | kf_momentum | 2026-11-03 | -5.08% |
| obv_accumulation · reproduction · holding_period 2.0 | kf_momentum | 2026-11-03 | -5.08% |
| obv_accumulation · reproduction · universe liquid | kf_momentum | 2026-11-03 | -5.08% |
| The Halloween Effect in US Sectors · reproduction · universe | kf_seasonality | 2026-09-25 | -5.08% |
| Accruals, Investment, and the Accrual Anomaly · reproduction | kf_quality | 2026-10-08 | -5.09% |
| Turn Of Month last=2 stop=2 | turn_of_month | 2026-09-24 | -5.09% |
| turn_of_month v2 (longer_hold) | turn_of_month | 2026-09-24 | -5.09% |
| Lab 83a930: ((rank(pct_off_52w_low) > 0.7 and macd < 0.5) an | lab_search | 2026-09-24 | -5.10% |
| Debt Reduction hold=40 n=126 stop=3 | debt_reduction | 2026-09-24 | -5.10% |
| Breakout 52W hold=20 near=0.97 stop=2 | breakout_52w | 2026-09-25 | -5.11% |
| Stock market anomalies: What can we learn from repurchases   | kf_hybrid | 2026-09-25 | -5.11% |
| Lab a795b8: (chaikin_osc < -1.4965e+06 and (rank(price_above | lab_search | 2026-09-24 | -5.13% |
| rsi_reversion v2 (longer_hold) | rsi_reversion | 2026-09-24 | -5.16% |
| Lab 529335: (chaikin_osc < -2.24838e+06 and (rank(price_abov | lab_search | 2026-09-24 | -5.18% |
| Equity Book-to-Market Ratios Above One and Recession Risk ·  | kf_value | 2026-09-25 | -5.19% |
| Lab 9e40bd: ((rank(price_above_sma50) > 0.4314 and vol_ratio | lab_search | 2026-09-24 | -5.19% |
| Lab 2f660d: ((rank(price_above_sma50) > 0.4634 and price_abo | lab_search | 2026-09-24 | -5.19% |
| Lab 650a37: ((rank(price_above_sma50) > 0.355 and chaikin_os | lab_search | 2026-09-24 | -5.22% |
| Corporate investment, short-term return reversal, and stock  | kf_reversal | 2026-10-12 | -5.22% |
| The Value of Low Volatility · reproduction · stop -1.0 | kf_low_volatility | 2026-09-30 | -5.23% |
| Connecting book rate of return to risk and return: the infor | kf_value | 2026-10-16 | -5.23% |
| Connecting book rate of return to risk and return: the infor | kf_value | 2026-10-16 | -5.23% |
| Connecting book rate of return to risk and return: the infor | kf_value | 2026-10-16 | -5.23% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-10-22 | -5.25% |
| Lab 185b6f: ((rank(price_above_sma50) > 0.3368 and pct_off_5 | lab_search | 2026-09-24 | -5.26% |
| Testing the accruals anomaly based on the speed of price adj | kf_quality | 2026-09-29 | -5.26% |
| rsi_oversold · reproduction · holding_period 0.5 | kf_mean_reversion | 2026-10-02 | -5.27% |
| Lab bd7dc4: ((rank(dollar_volume_20) > 0.8594 and chaikin_os | lab_search | 2026-09-24 | -5.28% |
| Lab f4ac61: ((rank(log_dollar_volume) > 0.7 and pct_off_52w_ | lab_search | 2026-09-24 | -5.29% |
| The Sophisticated and the Simple: the profitability of contr | kf_reversal | 2026-09-30 | -5.29% |
| On the Performance of Cyclically Adjusted Valuation Measures | kf_value | 2026-10-14 | -5.29% |
| st_bollinger_low v2 (longer_hold) | st_bollinger_low | 2026-09-24 | -5.30% |
| st_bollinger_low v3 (trend_filter) | st_bollinger_low | 2026-09-24 | -5.30% |
| Lab fefab7: ((rank(dollar_volume_20) > 0.8927 and price_abov | lab_search | 2026-09-24 | -5.30% |
| Changes in Price-Earnings Ratios and Excess Returns on the   | kf_value | 2026-10-19 | -5.31% |
| Lab 073e58: ((rank(log_dollar_volume) > 0.7 and pct_off_52w_ | lab_search | 2026-09-24 | -5.32% |
| The Value of Low Volatility · reproduction · stop 1.0 | kf_low_volatility | 2026-09-30 | -5.34% |
| Do Earnings Explain the January Effect? · reproduction | kf_seasonality | 2026-09-25 | -5.34% |
| Immediate and Subsequent Market Responses to Earnings Announ | kf_earnings_surprise | 2026-10-05 | -5.35% |
| Immediate and Subsequent Market Responses to Earnings Announ | kf_earnings_surprise | 2026-10-05 | -5.35% |
| Immediate and Subsequent Market Responses to Earnings Announ | kf_earnings_surprise | 2026-10-05 | -5.35% |
| Immediate and Subsequent Market Responses to Earnings Announ | kf_earnings_surprise | 2026-10-05 | -5.35% |
| Changes in Price-Earnings Ratios and Excess Returns on the   | kf_value | 2026-10-19 | -5.35% |
| Lab 8685a7: ((rank(price_above_sma50) > 0.4634 and price_abo | lab_search | 2026-09-24 | -5.37% |
| The 52-week High Strategy and Information Uncertainty · repr | kf_breakout | 2026-09-25 | -5.38% |
| Lab 9ffb66: ((rank(dollar_volume_20) > 0.424 and price_above | lab_search | 2026-09-24 | -5.39% |
| Quality Momentum hold=40 q=0.7 stop=2.5 | quality_momentum | 2026-09-24 | -5.41% |
| Lab aece8e: ((rank(price_above_sma50) > 0.4238 and price_abo | lab_search | 2026-09-24 | -5.43% |
| Volatility Breakout hold=5 stop=3 vr=1.5 | volatility_breakout | 2026-09-24 | -5.44% |
| Value Book hold=60 q=0.8 stop=3 | value_book | 2026-09-24 | -5.45% |
| Value and Size Puzzles: A Commented Survey · reproduction ·  | kf_value | 2026-10-05 | -5.45% |
| Fundamental Momentum hold=60 n=63 stop=5 | fundamental_momentum | 2026-09-24 | -5.46% |
| Post-earnings announcement drift · reproduction · holding_pe | kf_earnings_surprise | 2026-10-16 | -5.47% |
| kf_seasonality v2 (longer_hold) | kf_seasonality | 2026-10-09 | -5.48% |
| “Sell in May and Go Away” Just Won’t Go Away · reproduction | kf_seasonality | 2026-09-25 | -5.48% |
| chaikin_oscillator · reproduction | kf_momentum | 2026-09-25 | -5.50% |
| On the Performance of Cyclically Adjusted Valuation Measures | kf_value | 2026-10-14 | -5.50% |
| On the Performance of Cyclically Adjusted Valuation Measures | kf_value | 2026-10-14 | -5.50% |
| Factoring in the Low-Volatility Factor · reproduction · hold | kf_low_volatility | 2026-09-30 | -5.51% |
| Does Trend Following Work on Stocks · reproduction · univers | kf_trend | 2026-10-14 | -5.52% |
| Why momentum concentrates among overvalued stocks · reproduc | kf_momentum | 2026-09-25 | -5.52% |
| Buyback hold=60 iss=-0.01 stop=3 | buyback | 2026-09-24 | -5.52% |
| The Halloween Effect in US Sectors · reproduction · stop 1.0 | kf_seasonality | 2026-09-25 | -5.53% |
| Extrapolators at the Gate: Market-wide Misvaluation and the  | kf_value | 2026-10-14 | -5.57% |
| Extrapolators at the Gate: Market-wide Misvaluation and the  | kf_value | 2026-10-14 | -5.57% |
| Buyback hold=40 iss=-0.01 stop=3 | buyback | 2026-09-24 | -5.59% |
| Lab df8d32: ((rank(price_above_sma50) > 0.4844 and macd < 0. | lab_search | 2026-09-24 | -5.59% |
| Lab 8bea1b: ((rank(log_dollar_volume) > 0.6829 and pct_off_5 | lab_search | 2026-09-24 | -5.59% |
| CONSERVATISM AND CROSS-SECTIONAL VARIATION IN THE POST-EARNI | kf_earnings_surprise | 2026-10-01 | -5.62% |
| CONSERVATISM AND CROSS-SECTIONAL VARIATION IN THE POST-EARNI | kf_earnings_surprise | 2026-10-01 | -5.62% |
| CONSERVATISM AND CROSS-SECTIONAL VARIATION IN THE POST-EARNI | kf_earnings_surprise | 2026-10-01 | -5.62% |
| CONSERVATISM AND CROSS-SECTIONAL VARIATION IN THE POST-EARNI | kf_earnings_surprise | 2026-10-01 | -5.62% |
| Do Investors Overvalue Firms with Bloated Balance Sheets? ·  | kf_value | 2026-09-25 | -5.67% |
| Lab 9fdf7a: ((rank(price_above_sma50) > 0.3346 and pct_off_5 | lab_search | 2026-09-24 | -5.67% |
| Lab 189966: ((rank(dollar_volume_20) > 0.7 and price_above_s | lab_search | 2026-09-24 | -5.68% |
| volatility_breakout v2 (longer_hold) | volatility_breakout | 2026-09-24 | -5.68% |
| Lab 02ee6b: ((rank(price_above_sma50) > 0.4414 or pct_off_52 | lab_search | 2026-09-24 | -5.71% |
| Lab b7892e: ((rank(price_above_sma200) > 0.6404 and pct_off_ | lab_search | 2026-09-24 | -5.71% |
| rsi_reversion v3 (trend_filter) | rsi_reversion | 2026-09-25 | -5.72% |
| Lab 0210d3: ((rank(price_above_sma50) > 0.443 and price_abov | lab_search | 2026-09-24 | -5.72% |
| golden_cross · reproduction · stop -1.0 | kf_trend | 2026-10-20 | -5.73% |
| Lab 5ae059: not((not(cci_20 < 179.864) or pct_change(sma_200 | lab_search | 2026-09-24 | -5.73% |
| st_stoch_oversold v3 (trend_filter) | st_stoch_oversold | 2026-09-25 | -5.74% |
| Lab dc098d: ((rank(price_above_sma50) > 0.424 and price_abov | lab_search | 2026-09-24 | -5.74% |
| Quality Piotroski f=7 hold=60 stop=3 | quality_piotroski | 2026-09-24 | -5.75% |
| st_stoch_oversold v2 (longer_hold) | st_stoch_oversold | 2026-09-24 | -5.76% |
| Lab a7ca04: ((rank(macd) < 0.7 and pct_off_52w_low > 0.5) an | lab_search | 2026-09-24 | -5.76% |
| Lab 315b74: ((rank(price_above_sma50) > 0.344 and pct_off_52 | lab_search | 2026-09-24 | -5.77% |
| Does Trend Following Work on Stocks · reproduction · stop 1. | kf_trend | 2026-10-14 | -5.78% |
| St Stoch Oversold hold=2 k=10 stop=2.5 | st_stoch_oversold | 2026-09-24 | -5.79% |
| Operating Hedge and Gross Profitability Premium · reproducti | kf_quality | 2026-10-21 | -5.79% |
| Operating Hedge and Gross Profitability Premium · reproducti | kf_quality | 2026-10-21 | -5.79% |
| Operating Hedge and Gross Profitability Premium · reproducti | kf_quality | 2026-10-21 | -5.79% |
| Operating Hedge and Gross Profitability Premium · reproducti | kf_quality | 2026-10-21 | -5.79% |
| Why does operating profitability predict returns? New eviden | kf_quality | 2026-10-21 | -5.79% |
| Why does operating profitability predict returns? New eviden | kf_quality | 2026-10-21 | -5.79% |
| Why does operating profitability predict returns? New eviden | kf_quality | 2026-10-21 | -5.79% |
| Why does operating profitability predict returns? New eviden | kf_quality | 2026-10-21 | -5.79% |
| Lab 19a283: (not(not(stoch_k < 9.3633)) or ((chaikin_osc > 3 | lab_search | 2026-09-24 | -5.81% |
| St Stoch Oversold hold=2 k=20 stop=2.5 | st_stoch_oversold | 2026-09-24 | -5.81% |
| Lab 98fb7c: crosses_below(pct_of_52w_high, rank(close)) | lab_search | 2026-09-24 | -5.82% |
| value_book v1 | value_book | 2026-09-24 | -5.83% |
| momentum_pullback · reproduction | kf_momentum | 2026-09-25 | -5.83% |
| Value Investing: Investing for Grown Ups? · reproduction · u | kf_value | 2026-10-19 | -5.86% |
| kf_seasonality v3 (trend_filter) | kf_seasonality | 2026-10-21 | -5.87% |
| Why momentum concentrates among overvalued stocks · reproduc | kf_momentum | 2026-10-15 | -5.87% |
| quality_piotroski v1 | quality_piotroski | 2026-09-24 | -5.88% |
| Lab 15eb09: ((rank(log_dollar_volume) > 0.796 and pct_off_52 | lab_search | 2026-09-24 | -5.89% |
| Quality Momentum hold=40 q=0.8 stop=3.5 | quality_momentum | 2026-09-24 | -5.89% |
| Why momentum concentrates among overvalued stocks · reproduc | kf_momentum | 2026-10-15 | -5.89% |
| Operating Hedge and Gross Profitability Premium · reproducti | kf_quality | 2026-10-21 | -5.89% |
| Why does operating profitability predict returns? New eviden | kf_quality | 2026-10-21 | -5.89% |
| trend_following_adx · reproduction | kf_trend | 2026-09-25 | -5.92% |
| Volatility Breakout hold=5 stop=2 vr=1.5 | volatility_breakout | 2026-09-24 | -5.92% |
| rsi_reversion v3 (trend_filter) | rsi_reversion | 2026-09-25 | -5.94% |
| Corporate investment, short-term return reversal, and stock  | kf_reversal | 2026-10-12 | -5.95% |
| Lab e9e4b0: ((rank(price_above_sma50) > 0.3187 and atr_14 >  | lab_search | 2026-09-24 | -5.95% |
| Knowledge is Power: A Field Experiment in the Chinese and US | kf_fundamental | 2026-10-07 | -5.96% |
| Analysis of the Bollinger bands and Ornstein-Uhlenbeck Model | kf_mean_reversion | 2026-09-25 | -5.98% |
| Analysis of the Bollinger bands and Ornstein-Uhlenbeck Model | kf_mean_reversion | 2026-09-25 | -5.98% |
| Analysis of the Bollinger bands and Ornstein-Uhlenbeck Model | kf_mean_reversion | 2026-09-25 | -5.98% |
| Lab aadfc9: pct_change(sma_50, 3) < -0.0236 | lab_search | 2026-09-24 | -5.99% |
| Politician Buying buyers=2 hold=20 stop=3 | politician_buying | 2026-09-25 | -6.00% |
| Lab 442667: ((rank(log_dollar_volume) > 0.7 and pct_off_52w_ | lab_search | 2026-09-24 | -6.01% |
| Why is the Accrual Anomaly not Arbitraged Away? · reproducti | kf_fundamental | 2026-09-25 | -6.04% |
| Why is the Accrual Anomaly not Arbitraged Away? · reproducti | kf_fundamental | 2026-09-25 | -6.04% |
| Why is the Accrual Anomaly not Arbitraged Away? · reproducti | kf_fundamental | 2026-09-25 | -6.04% |
| Why is the Accrual Anomaly not Arbitraged Away? · reproducti | kf_fundamental | 2026-09-25 | -6.04% |
| Volatility Contraction hold=10 stop=2 zc=-1 | volatility_contraction | 2026-09-24 | -6.04% |
| Momentum Volume hold=10 q=0.8 stop=2 | momentum_volume | 2026-09-24 | -6.07% |
| A New Anomaly: The Cross-Sectional Profitability of Technica | kf_volatility | 2026-09-25 | -6.07% |
| kf_volatility v2 (longer_hold) | kf_volatility | 2026-09-25 | -6.07% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-11-02 | -6.08% |
| Low Investment hold=40 q=0.2 stop=3 | low_investment | 2026-09-24 | -6.08% |
| Balance Sheet hold=40 q=0.3 stop=3 | balance_sheet | 2026-09-24 | -6.09% |
| Volatility Contraction hold=10 stop=3 zc=-1 | volatility_contraction | 2026-09-24 | -6.09% |
| Momentum and reversal combined with volatility effect in sto | kf_momentum | 2026-09-25 | -6.10% |
| Operating Hedge and Gross Profitability Premium · reproducti | kf_quality | 2026-10-21 | -6.10% |
| Why does operating profitability predict returns? New eviden | kf_quality | 2026-10-21 | -6.10% |
| The Greater Market Mis-valuation of Accruals when the Stock  | kf_quality | 2026-09-25 | -6.11% |
| kf_value v1 | kf_value | 2026-09-24 | -6.14% |
| Changes in Price-Earnings Ratios and Excess Returns on the   | kf_value | 2026-10-19 | -6.15% |
| Can the representativeness heuristic explain the asset growt | kf_fundamental | 2026-09-29 | -6.17% |
| Momentum and reversal combined with volatility effect in sto | kf_momentum | 2026-09-25 | -6.18% |
| kf_reversal v2 (longer_hold) | kf_reversal | 2026-11-10 | -6.19% |
| Momentum and Reversal Combined with Volatility Effect in Sto | kf_momentum | 2026-09-25 | -6.19% |
| Lab 417044: ((rank(stoch_d) > 0.3247 and pct_off_52w_low > 0 | lab_search | 2026-09-24 | -6.20% |
| st_bollinger_low v2 | st_bollinger_low | 2026-09-24 | -6.24% |
| Breakout 52W hold=10 near=0.99 stop=2 | breakout_52w | 2026-09-24 | -6.25% |
| The predictive power of investment and accruals · reproducti | kf_quality | 2026-10-08 | -6.29% |
| Accruals, Investment, and the Accrual Anomaly · reproduction | kf_quality | 2026-10-08 | -6.29% |
| Accruals, Investment, and the Accrual Anomaly · reproduction | kf_quality | 2026-10-08 | -6.29% |
| Accruals, Investment, and the Accrual Anomaly · reproduction | kf_quality | 2026-09-25 | -6.30% |
| Extrapolators at the Gate: Market-wide Misvaluation and the  | kf_value | 2026-10-14 | -6.31% |
| Lab 1e420a: ((rank(price_above_sma50) > 0.35 and pct_off_52w | lab_search | 2026-09-24 | -6.33% |
| kf_earnings_surprise v2 (longer_hold) | kf_earnings_surprise | 2026-10-01 | -6.34% |
| The Optimism Cycle: Sell in May · reproduction | kf_seasonality | 2026-09-25 | -6.34% |
| The Optimism Cycle: Sell in May · reproduction · exit 3.0 | kf_seasonality | 2026-10-13 | -6.34% |
| The Optimism Cycle: Sell in May · reproduction · holding_per | kf_seasonality | 2026-10-13 | -6.34% |
| The Optimism Cycle: Sell in May · reproduction · holding_per | kf_seasonality | 2026-10-13 | -6.34% |
| The Optimism Cycle: Sell in May · reproduction · universe li | kf_seasonality | 2026-10-13 | -6.34% |
| Changes in Price-Earnings Ratios and Excess Returns on the   | kf_value | 2026-10-19 | -6.35% |
| Changes in Price-Earnings Ratios and Excess Returns on the   | kf_value | 2026-10-19 | -6.35% |
| Changes in Price-Earnings Ratios and Excess Returns on the   | kf_value | 2026-10-19 | -6.35% |
| The Value Relevance of Changes in Financial Leverage · repro | kf_value | 2026-10-13 | -6.35% |
| Volatility Breakout hold=10 stop=2 vr=2 | volatility_breakout | 2026-09-24 | -6.36% |
| volatility_breakout v2 (longer_hold) | volatility_breakout | 2026-09-24 | -6.36% |
| Skewness, Individual Investor Preference, and the Cross-Sect | kf_reversal | 2026-10-13 | -6.36% |
| Timing the Market with a Combination of Moving Averages · re | kf_trend | 2026-09-28 | -6.37% |
| kf_breakout v1 | kf_breakout | 2026-09-24 | -6.37% |
| Lab db85e9: not(((chaikin_osc > -952682 or willr_14 > -70.01 | lab_search | 2026-09-24 | -6.39% |
| kf_seasonality v2 (longer_hold) | kf_seasonality | 2026-10-12 | -6.39% |
| Lab daa581: ((rank(price_above_sma50) > 0.429 and price_abov | lab_search | 2026-09-24 | -6.40% |
| Accruals, Investment, and the Accrual Anomaly · reproduction | kf_quality | 2026-10-08 | -6.41% |
| Connecting book rate of return to risk and return: the infor | kf_value | 2026-10-16 | -6.42% |
| Value + momentum · reproduction · stop -1.0 | kf_hybrid | 2026-10-01 | -6.43% |
| Size Matters, if You Control Your Junk · reproduction · univ | kf_size | 2026-10-02 | -6.43% |
| golden_cross · reproduction · stop 1.0 | kf_trend | 2026-10-20 | -6.44% |
| The Value of Low Volatility · reproduction · exit 3.0 | kf_low_volatility | 2026-09-30 | -6.44% |
| The Value of Low Volatility · reproduction · universe liquid | kf_low_volatility | 2026-09-30 | -6.44% |
| Lab 2fe738: ((rank(log_dollar_volume) > 0.754 and price_abov | lab_search | 2026-09-24 | -6.47% |
| Fundamental momentum · reproduction · exit 3.0 | kf_earnings_surprise | 2026-10-16 | -6.47% |
| Fundamental momentum · reproduction · holding_period 2.0 | kf_earnings_surprise | 2026-10-16 | -6.47% |
| Post-earnings announcement drift · reproduction · exit 3.0 | kf_earnings_surprise | 2026-10-16 | -6.47% |
| Post-earnings announcement drift · reproduction · holding_pe | kf_earnings_surprise | 2026-10-16 | -6.47% |
| Corporate investment, short-term return reversal, and stock  | kf_reversal | 2026-10-12 | -6.49% |
| Turn Of Month last=2 stop=3 | turn_of_month | 2026-09-24 | -6.51% |
| turn_of_month v2 (longer_hold) | turn_of_month | 2026-09-24 | -6.51% |
| CONSERVATISM AND CROSS-SECTIONAL VARIATION IN THE POST-EARNI | kf_earnings_surprise | 2026-10-01 | -6.52% |
| Bollinger Reversion band=0.05 hold=5 stop=3 | bollinger_reversion | 2026-09-25 | -6.52% |
| Lab a50d97: not(((chaikin_osc > -1.18213e+06 or crosses_abov | lab_search | 2026-09-24 | -6.53% |
| St Rsi Oversold hold=3 rsi=30 stop=2.5 | st_rsi_oversold | 2026-09-24 | -6.53% |
| Low Investment hold=60 q=0.2 stop=3 | low_investment | 2026-09-24 | -6.54% |
| The Optimism Cycle: Sell in May · reproduction · stop 1.0 | kf_seasonality | 2026-10-13 | -6.55% |
| Fundamental momentum · reproduction · holding_period 0.5 | kf_earnings_surprise | 2026-10-16 | -6.56% |
| Lab f9e829: ((rank(macd) > 0.5898 and golden_cross < 0.5) an | lab_search | 2026-09-24 | -6.58% |
| Lab 259b4c: ((rank(log_dollar_volume) > 0.9258 and atr_14 >  | lab_search | 2026-09-24 | -6.58% |
| Lab 6b39de: ((rank(dollar_volume_20) > 0.5906 and price_abov | lab_search | 2026-09-24 | -6.58% |
| Lab cb9e05: ((rank(rsi_14) > 0.4263 and pct_off_52w_low > 0. | lab_search | 2026-09-24 | -6.59% |
| The Optimism Cycle: Sell in May · reproduction · universe la | kf_seasonality | 2026-10-13 | -6.59% |
| Lab a2b277: ((rank(log_dollar_volume) > 0.7 and price_above_ | lab_search | 2026-09-24 | -6.59% |
| Immediate and Subsequent Market Responses to Earnings Announ | kf_earnings_surprise | 2026-09-25 | -6.60% |
| Timing the Market with a Combination of Moving Averages · re | kf_trend | 2026-09-25 | -6.61% |
| Timing the Market with a Combination of Moving Averages · re | kf_trend | 2026-09-28 | -6.61% |
| Timing the Market with a Combination of Moving Averages · re | kf_trend | 2026-09-28 | -6.61% |
| Timing the Market with a Combination of Moving Averages · re | kf_trend | 2026-09-28 | -6.61% |
| Timing the Market with a Combination of Moving Averages · re | kf_trend | 2026-09-28 | -6.61% |
| Lab 532093: ((rank(macd_signal) > 0.7 and vol_ratio > 0.5) a | lab_search | 2026-09-24 | -6.62% |
| 52 weeks high effect in stocks · reproduction · stop 1.0 | kf_breakout | 2026-09-25 | -6.63% |
| kf_other v2 (longer_hold) | kf_other | 2026-10-20 | -6.63% |
| Lab fd2638: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | -6.66% |
| Lab da02f3: ((rank(sma_200) > 0.511 and pct_off_52w_low > 0. | lab_search | 2026-09-24 | -6.66% |
| Price and Earning Momentum · reproduction | kf_momentum | 2026-09-25 | -6.67% |
| Price and Earning Momentum · reproduction · exit 3.0 | kf_momentum | 2026-09-28 | -6.67% |
| Price and Earning Momentum · reproduction · holding_period 2 | kf_momentum | 2026-09-28 | -6.67% |
| Market Timing with Moving Averages · reproduction | kf_trend | 2026-09-25 | -6.68% |
| Lab 6de693: not(((chaikin_osc > -1.04255e+06 or willr_14 > - | lab_search | 2026-09-24 | -6.68% |
| Lab 2c8d41: ((rank(log_dollar_volume) > 0.7 and pct_off_52w_ | lab_search | 2026-09-24 | -6.68% |
| Earnings Yield hold=60 q=0.8 stop=5 | earnings_yield | 2026-09-24 | -6.68% |
| Lab ffeacf: ((rank(price_above_sma200) > 0.4843 and pct_off_ | lab_search | 2026-09-24 | -6.72% |
| Lab d1a7ca: ((rank(log_dollar_volume) > 0.7 and pct_off_52w_ | lab_search | 2026-09-24 | -6.74% |
| Lab fedb19: (((log_dollar_volume < 8.3926 and chaikin_osc <  | lab_search | 2026-09-24 | -6.74% |
| Accruals, Investment, and the Accrual Anomaly · reproduction | kf_quality | 2026-10-08 | -6.74% |
| Lab 976f08: ((rank(dollar_volume_20) > 0.6574 and price_abov | lab_search | 2026-09-24 | -6.75% |
| CONSERVATISM AND CROSS-SECTIONAL VARIATION IN THE POST-EARNI | kf_earnings_surprise | 2026-09-25 | -6.77% |
| Fundamental momentum · reproduction | kf_earnings_surprise | 2026-09-25 | -6.77% |
| Implications of Transaction Costs for the Post-Earnings-Anno | kf_earnings_surprise | 2026-09-25 | -6.77% |
| Post-earnings announcement drift · reproduction | kf_earnings_surprise | 2026-09-25 | -6.77% |
| Lab f95ab4: ((rank(price_above_sma50) > 0.443 and atr_14 > 0 | lab_search | 2026-09-24 | -6.78% |
| Lab f08b07: ((rank(pct_off_52w_low) > 0.7 and price_above_sm | lab_search | 2026-09-24 | -6.78% |
| Lab 0099cb: ((rank(log_dollar_volume) > 0.7 and price_above_ | lab_search | 2026-09-24 | -6.78% |
| Lab b33f84: ((rank(log_dollar_volume) > 0.7 and price_above_ | lab_search | 2026-09-24 | -6.78% |
| Breakout 52W hold=20 near=0.99 stop=2 | breakout_52w | 2026-09-25 | -6.79% |
| Does Trend Following Work on Stocks · reproduction · holding | kf_trend | 2026-10-14 | -6.80% |
| Do Earnings Explain the January Effect? · reproduction · exi | kf_seasonality | 2026-10-13 | -6.80% |
| Do Earnings Explain the January Effect? · reproduction · uni | kf_seasonality | 2026-10-13 | -6.80% |
| Do Earnings Explain the January Effect? · reproduction · uni | kf_seasonality | 2026-10-13 | -6.80% |
| Absolute Momentum: A Simple Rule-Based Strategy and Universa | kf_trend | 2026-09-25 | -6.81% |
| Testing the accruals anomaly based on the speed of price adj | kf_quality | 2026-09-29 | -6.81% |
| cci_extreme · reproduction · holding_period 2.0 | kf_mean_reversion | 2026-10-01 | -6.81% |
| Stock market anomalies: What can we learn from repurchases   | kf_hybrid | 2026-09-25 | -6.82% |
| rsi_reversion v2 (longer_hold) | rsi_reversion | 2026-09-24 | -6.82% |
| liquidity_premium v1 | liquidity_premium | 2026-09-24 | -6.83% |
| Lab 528ec9: ((rank(price_above_sma50) > 0.4238 and atr_14 >  | lab_search | 2026-09-24 | -6.83% |
| quality_momentum v1 | quality_momentum | 2026-09-22 | -6.86% |
| Lab d060fa: ((rank(log_dollar_volume) > 0.5645 and pct_off_5 | lab_search | 2026-09-24 | -6.86% |
| Lab 65b7b9: ((rank(dollar_volume_20) > 0.7 and price_above_s | lab_search | 2026-09-24 | -6.88% |
| Price and Earning Momentum · reproduction · universe liquid | kf_momentum | 2026-09-28 | -6.89% |
| Turnover: Liquidity or Uncertainty? · reproduction · stop 1. | kf_liquidity | 2026-09-25 | -6.89% |
| ON THE PROFITABILITY OF 12 FUNDAMENTAL ANALYSIS STRATEGIES O | kf_value | 2026-09-25 | -6.89% |
| Short Interest q=0.1 | short_interest | 2026-09-24 | -6.90% |
| Short Interest q=0.1 | short_interest | 2026-09-24 | -6.90% |
| Corporate investment, short-term return reversal, and stock  | kf_reversal | 2026-10-12 | -6.91% |
| Turn Of Month last=1 stop=2 | turn_of_month | 2026-09-24 | -6.92% |
| turn_of_month v2 (longer_hold) | turn_of_month | 2026-09-24 | -6.92% |
| Lab 2bea0a: ((rank(price_above_sma200) < 0.9258 and pct_off_ | lab_search | 2026-09-24 | -6.92% |
| Implications of Transaction Costs for the Post-Earnings-Anno | kf_earnings_surprise | 2026-10-05 | -6.94% |
| Lab c9fb52: ((rank(price_above_sma50) > 0.4314 and atr_14 >  | lab_search | 2026-09-24 | -6.94% |
| Lab 4feff8: ((rank(log_dollar_volume) > 0.8863 and price_abo | lab_search | 2026-09-24 | -6.95% |
| Buffett’s Alpha · reproduction · stop -1.0 | kf_quality | 2026-10-20 | -6.95% |
| Lab e364e1: ((rank(price_above_sma50) > 0.3524 and pct_off_5 | lab_search | 2026-09-24 | -6.98% |
| Lab 4cd8ca: ((rank(sma_200) > 0.7 and price_above_sma200 > 0 | lab_search | 2026-09-24 | -6.99% |
| Accrual anomaly · reproduction | kf_quality | 2026-09-25 | -7.00% |
| Relevansi Informasi Anomali Akrual dalam Pembentukan Portofo | kf_fundamental | 2026-09-25 | -7.00% |
| Relevansi Informasi Anomali Akrual dalam Pembentukan Portofo | kf_fundamental | 2026-09-28 | -7.00% |
| Relevansi Informasi Anomali Akrual dalam Pembentukan Portofo | kf_fundamental | 2026-09-28 | -7.00% |
| Testing the accruals anomaly based on the speed of price adj | kf_quality | 2026-09-25 | -7.00% |
| The Persistence of the Accruals Anomaly · reproduction · exi | kf_mean_reversion | 2026-09-25 | -7.00% |
| The Persistence of the Accruals Anomaly · reproduction · hol | kf_mean_reversion | 2026-09-25 | -7.00% |
| momentum_volume v2 (longer_hold) | momentum_volume | 2026-09-24 | -7.01% |
| Buffett’s Alpha · reproduction | kf_quality | 2026-09-25 | -7.01% |
| The Long and Short of the Accrual Anomaly · reproduction · s | kf_quality | 2026-10-15 | -7.03% |
| Momentum Volume hold=10 q=0.8 stop=3 | momentum_volume | 2026-09-24 | -7.05% |
| Lab 15894a: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | -7.06% |
| Lab d0fe10: ((rank(golden_cross) > 0.7 and price_above_sma20 | lab_search | 2026-09-24 | -7.07% |
| Analysis of the Bollinger bands and Ornstein-Uhlenbeck Model | kf_mean_reversion | 2026-09-25 | -7.11% |
| Factoring in the Low-Volatility Factor · reproduction | kf_low_volatility | 2026-09-25 | -7.12% |
| Lab 98ac86: (rsi_14 < 34.3515 and pct_off_52w_low > 0.5) | lab_search | 2026-09-24 | -7.14% |
| Lab 0ce541: ((rank(price_above_sma200) < 0.7 and pct_off_52w | lab_search | 2026-09-24 | -7.14% |
| The Value of Low Volatility · reproduction · universe large_ | kf_low_volatility | 2026-09-30 | -7.15% |
| Fundamental momentum · reproduction · stop 1.0 | kf_earnings_surprise | 2026-10-16 | -7.15% |
| Post-earnings announcement drift · reproduction · stop 1.0 | kf_earnings_surprise | 2026-10-16 | -7.15% |
| Corporate investment, short-term return reversal, and stock  | kf_reversal | 2026-10-12 | -7.16% |
| Turn Of Month last=1 stop=3 | turn_of_month | 2026-09-24 | -7.19% |
| turn_of_month v2 (longer_hold) | turn_of_month | 2026-09-24 | -7.19% |
| Do Investors Under-React to ROE? · reproduction · stop 1.0 | kf_quality | 2026-10-16 | -7.19% |
| Lab 6bc783: (not((crosses_above(price_above_sma50, macd_sign | lab_search | 2026-09-24 | -7.22% |
| Lab 887628: ((rank(price_above_sma50) > 0.443 and price_abov | lab_search | 2026-09-24 | -7.22% |
| volatility_breakout v2 (longer_hold) | volatility_breakout | 2026-09-24 | -7.27% |
| Lab 59c1b9: (rsi_14 < 35.821 and pct_off_52w_low > 0.5) | lab_search | 2026-09-24 | -7.27% |
| Decomposing the accrual premium: The evidence from two marke | kf_quality | 2026-10-07 | -7.27% |
| Lab 7721c2: ((rank(price_above_sma50) > 0.4241 and pct_off_5 | lab_search | 2026-09-24 | -7.28% |
| Lab 1bfc79: ((rank(dollar_volume_20) > 0.7 and golden_cross  | lab_search | 2026-09-24 | -7.33% |
| Lab 8f8d77: ((rank(log_dollar_volume) < 0.7 and pct_off_52w_ | lab_search | 2026-09-24 | -7.33% |
| payday v2 (longer_hold) | payday | 2026-09-24 | -7.34% |
| Relevansi Informasi Anomali Akrual dalam Pembentukan Portofo | kf_fundamental | 2026-09-28 | -7.36% |
| The Persistence of the Accruals Anomaly · reproduction · sto | kf_mean_reversion | 2026-09-25 | -7.36% |
| Lab 0b37ef: not(((chaikin_osc > -952682 or crosses_above(wil | lab_search | 2026-09-24 | -7.38% |
| Earnings Quality, Insider Trading, and Cost of Capital · rep | kf_quality | 2026-09-25 | -7.39% |
| earnings_yield v1 | earnings_yield | 2026-09-24 | -7.40% |
| Lab 0cee71: ((rank(dollar_volume_20) > 0.8803 and price_abov | lab_search | 2026-09-24 | -7.42% |
| stochastic_crossover · reproduction | kf_momentum | 2026-09-25 | -7.43% |
| Lab d90e41: ((rank(price_above_sma50) > 0.3577 and pct_off_5 | lab_search | 2026-09-24 | -7.43% |
| Lab ee0632: ((rank(dollar_volume_20) > 0.6044 and price_abov | lab_search | 2026-09-24 | -7.45% |
| Lab e48689: not(((chaikin_osc > -952682 or willr_14 > -73.04 | lab_search | 2026-09-24 | -7.45% |
| Short- and Long-Horizon Behavioral Factors · reproduction ·  | kf_factor | 2026-10-08 | -7.46% |
| On the Performance of Cyclically Adjusted Valuation Measures | kf_value | 2026-10-14 | -7.46% |
| Stock market anomalies: What can we learn from repurchases   | kf_hybrid | 2026-09-25 | -7.50% |
| Stock market anomalies: What can we learn from repurchases   | kf_hybrid | 2026-09-25 | -7.50% |
| Stock market anomalies: What can we learn from repurchases   | kf_hybrid | 2026-09-25 | -7.50% |
| Stock market anomalies: What can we learn from repurchases   | kf_hybrid | 2026-09-25 | -7.50% |
| Lab 073b3c: ((rank(price_above_sma50) > 0.2694 and pct_off_5 | lab_search | 2026-09-24 | -7.51% |
| liquidity_premium v1 | liquidity_premium | 2026-09-24 | -7.52% |
| Quality Momentum hold=40 q=0.7 stop=3.5 | quality_momentum | 2026-09-24 | -7.54% |
| Growth Valuation hold=40 q=0.6 stop=5 | growth_valuation | 2026-09-24 | -7.56% |
| kf_fundamental v2 (longer_hold) | kf_fundamental | 2026-10-09 | -7.56% |
| payday v2 (longer_hold) | payday | 2026-09-24 | -7.57% |
| Bollinger Reversion band=0 hold=5 stop=2 | bollinger_reversion | 2026-09-24 | -7.58% |
| Lab 783471: (crosses_above(pct_change(close, 50), pct_change | lab_search | 2026-09-24 | -7.58% |
| Inflation Illusion and Post-earnings-announcement Drift · re | kf_earnings_surprise | 2026-10-02 | -7.59% |
| Lab a4ba8a: ((rank(close) > 0.7 and price_above_sma200 > 0.5 | lab_search | 2026-09-24 | -7.60% |
| Lab b01158: (((log_dollar_volume < 8.2379 and chaikin_osc <  | lab_search | 2026-09-24 | -7.62% |
| Lab 139405: (roc_10 < -10.9569 and crosses_above(pct_change( | lab_search | 2026-09-24 | -7.62% |
| Value + momentum · reproduction · stop 1.0 | kf_hybrid | 2026-10-01 | -7.62% |
| Lab 178add: ((rank(log_dollar_volume) > 0.7 and atr_14 > 0.5 | lab_search | 2026-09-24 | -7.64% |
| Rising 200 · Stop 5.0 b | momentum | 2026-09-04 | -7.65% |
| Do Investors Under-React to ROE? · reproduction · holding_pe | kf_quality | 2026-10-16 | -7.66% |
| bollinger_reversion · reproduction | kf_mean_reversion | 2026-09-25 | -7.68% |
| Do Investors Under-React to ROE? · reproduction · exit 3.0 | kf_quality | 2026-10-16 | -7.71% |
| Do Investors Under-React to ROE? · reproduction · holding_pe | kf_quality | 2026-10-16 | -7.71% |
| Do Investors Under-React to ROE? · reproduction · universe l | kf_quality | 2026-10-16 | -7.71% |
| Fundamental Price Momentum hold=40 n=63 q=0.8 stop=3 | fundamental_price_momentum | 2026-09-24 | -7.71% |
| The Acceleration Effect and Gamma Factor in Asset Pricing ·  | kf_momentum | 2026-09-25 | -7.72% |
| Corporate investment, short-term return reversal, and stock  | kf_reversal | 2026-10-12 | -7.72% |
| kf_low_volatility v1 | kf_low_volatility | 2026-09-24 | -7.73% |
| Lab 3f0e2a: ((rank(price_above_sma50) > 0.3309 and pct_off_5 | lab_search | 2026-09-24 | -7.73% |
| The predictive power of investment and accruals · reproducti | kf_quality | 2026-09-25 | -7.73% |
| Rising 200 · Stop 5.0 a | momentum | 2026-09-04 | -7.74% |
| Lab 5b41fa: ((rank(price_above_sma200) > 0.4238 and drawdown | lab_search | 2026-09-24 | -7.75% |
| Price and Earning Momentum · reproduction · lookback 0.5 | kf_momentum | 2026-09-28 | -7.76% |
| volatility_breakout v2 (longer_hold) | volatility_breakout | 2026-09-24 | -7.76% |
| Lab 94f083: ((rank(log_dollar_volume) > 0.571 and price_abov | lab_search | 2026-09-24 | -7.79% |
| Buffett’s Alpha · reproduction · exit 3.0 | kf_quality | 2026-10-20 | -7.80% |
| Fundamental momentum · reproduction · stop -1.0 | kf_earnings_surprise | 2026-10-16 | -7.80% |
| Post-earnings announcement drift · reproduction · stop -1.0 | kf_earnings_surprise | 2026-10-16 | -7.80% |
| Lab f6f019: ((rank(log_dollar_volume) > 0.4995 and pct_off_5 | lab_search | 2026-09-24 | -7.80% |
| Lab d8eed8: ((rank(stoch_d) > 0.3415 and pct_off_52w_low > 0 | lab_search | 2026-09-24 | -7.81% |
| Frog in the Pan: Continuous Information and Momentum · repro | kf_momentum | 2026-10-23 | -7.82% |
| Lab d6d7e3: ((rank(dollar_volume_20) > 0.8099 and price_abov | lab_search | 2026-09-24 | -7.86% |
| IMPACT OF CASH HOLDINGS ON INVESTMENT VALUE · reproduction · | kf_value | 2026-10-21 | -7.86% |
| Lab 42f799: ((rank(log_dollar_volume) > 0.7876 and pct_off_5 | lab_search | 2026-09-24 | -7.87% |
| st_volume_shock v3 (trend_filter) | st_volume_shock | 2026-09-24 | -7.88% |
| Balance Sheet hold=60 q=0.2 stop=3 | balance_sheet | 2026-09-24 | -7.89% |
| The Stock Market Valuation of Research and Development Expen | kf_fundamental | 2026-09-25 | -7.89% |
| Low-risk effect: evidence, explanations and approaches to en | kf_low_volatility | 2026-09-25 | -7.90% |
| Profitability hold=40 q=0.9 stop=5 | profitability | 2026-09-24 | -7.92% |
| Price and Earning Momentum · reproduction · stop 1.0 | kf_momentum | 2026-09-28 | -7.92% |
| Lab dbe8a6: ((rank(roc_10) < 0.4786 and pct_off_52w_low > 0. | lab_search | 2026-09-24 | -7.92% |
| Why is the Accrual Anomaly not Arbitraged Away? · reproducti | kf_fundamental | 2026-09-25 | -7.93% |
| Lab c75b9c: ((rank(price_above_sma50) > 0.438 and pct_off_52 | lab_search | 2026-09-24 | -7.95% |
| Lab b615d2: ((rank(price_above_sma50) > 0.4291 or pct_off_52 | lab_search | 2026-09-24 | -7.96% |
| dual_momentum · reproduction | kf_momentum | 2026-09-25 | -7.97% |
| Lab 90189c: (pct_change(sma_200, 20) < -0.0964 or crosses_be | lab_search | 2026-09-24 | -7.98% |
| Lab 1fed70: ((rank(dollar_volume_20) > 0.9538 and golden_cro | lab_search | 2026-09-24 | -7.99% |
| Timing the Market with a Combination of Moving Averages · re | kf_trend | 2026-09-28 | -7.99% |
| Lab 4d5230: ((rank(price_above_sma50) > 0.427 and pct_off_52 | lab_search | 2026-09-24 | -8.00% |
| Buffett’s Alpha · reproduction · stop 1.0 | kf_quality | 2026-10-20 | -8.01% |
| Corporate investment, short-term return reversal, and stock  | kf_reversal | 2026-10-12 | -8.02% |
| Low Investment hold=60 q=0.2 stop=5 | low_investment | 2026-09-24 | -8.03% |
| politician_buying v2 (longer_hold) | politician_buying | 2026-10-05 | -8.04% |
| Profitability hold=60 q=0.9 stop=5 | profitability | 2026-09-24 | -8.06% |
| Lab 9a9842: ((rank(log_dollar_volume) > 0.7 and price_above_ | lab_search | 2026-09-24 | -8.07% |
| Fundamental Momentum hold=40 n=126 stop=5 | fundamental_momentum | 2026-09-24 | -8.08% |
| Lab 1a9b7e: not(((chaikin_osc > -1.18213e+06 or crosses_abov | lab_search | 2026-09-24 | -8.08% |
| Lab 32e3e6: ((rank(dollar_volume_20) > 0.7451 and price_abov | lab_search | 2026-09-24 | -8.10% |
| Why momentum concentrates among overvalued stocks · reproduc | kf_momentum | 2026-10-15 | -8.11% |
| Why momentum concentrates among overvalued stocks · reproduc | kf_momentum | 2026-10-15 | -8.11% |
| Lab 24c393: ((rank(log_dollar_volume) > 0.8478 and price_abo | lab_search | 2026-09-24 | -8.12% |
| xs_momentum v2 (longer_hold) | xs_momentum | 2026-09-24 | -8.12% |
| Value Investing: Investing for Grown Ups? · reproduction | kf_value | 2026-09-25 | -8.12% |
| Lab b1b21f: ((rank(rsi_14) > 0.529 or pct_off_52w_low > 0.5) | lab_search | 2026-09-24 | -8.13% |
| Lab c44f57: ((rank(log_dollar_volume) > 0.7 and pct_off_52w_ | lab_search | 2026-09-24 | -8.14% |
| kf_regime v3 (trend_filter) | kf_regime | 2026-10-15 | -8.16% |
| Return-based Investment Strategies in the New Zealand Stock  | kf_momentum | 2026-10-26 | -8.18% |
| quality_value · reproduction | kf_quality | 2026-09-25 | -8.18% |
| Do Investors Under-React to ROE? · reproduction · universe l | kf_quality | 2026-10-16 | -8.20% |
| Lab 29908c: ((rank(close) > 0.7 and price_above_sma200 > 0.5 | lab_search | 2026-09-24 | -8.23% |
| Low Investment hold=40 q=0.2 stop=5 | low_investment | 2026-09-24 | -8.26% |
| Xs Momentum hold=20 q=0.8 stop=3 | xs_momentum | 2026-09-24 | -8.27% |
| xs_momentum v2 (longer_hold) | xs_momentum | 2026-09-24 | -8.27% |
| Quality Piotroski f=7 hold=60 stop=5 | quality_piotroski | 2026-09-24 | -8.27% |
| Ma Cross hold=20 stop=3 | ma_cross | 2026-09-24 | -8.28% |
| ma_cross v2 (longer_hold) | ma_cross | 2026-09-24 | -8.28% |
| Low-risk effect: evidence, explanations and approaches to en | kf_low_volatility | 2026-09-25 | -8.30% |
| Low-risk effect: evidence, explanations and approaches to en | kf_low_volatility | 2026-09-25 | -8.30% |
| Lab 12ef5e: ((rank(log_dollar_volume) > 0.7 and price_above_ | lab_search | 2026-09-24 | -8.30% |
| golden_cross · reproduction · exit 3.0 | kf_trend | 2026-10-20 | -8.31% |
| golden_cross · reproduction · holding_period 0.5 | kf_trend | 2026-10-20 | -8.31% |
| Knowledge is Power: A Field Experiment in the Chinese and US | kf_fundamental | 2026-09-25 | -8.32% |
| Value + quality · reproduction | kf_quality | 2026-09-25 | -8.34% |
| Low-risk effect: evidence, explanations and approaches to en | kf_low_volatility | 2026-09-25 | -8.35% |
| Lab f8bcb7: (crosses_above(rank(vol_ratio), cci_20) and not( | lab_search | 2026-09-24 | -8.35% |
| Lab f36e61: (((log_dollar_volume < 8.3238 and chaikin_osc <  | lab_search | 2026-09-24 | -8.36% |
| Inflation Illusion and Post-earnings-announcement Drift · re | kf_earnings_surprise | 2026-10-02 | -8.38% |
| Bollinger Reversion band=0.05 hold=5 stop=2 | bollinger_reversion | 2026-09-25 | -8.40% |
| Lab 32d01e: ((rank(rsi_14) < 0.529 and pct_off_52w_low > 0.5 | lab_search | 2026-09-24 | -8.40% |
| Debt Reduction hold=60 n=126 stop=5 | debt_reduction | 2026-09-24 | -8.41% |
| St Stoch Oversold hold=3 k=10 stop=2.5 | st_stoch_oversold | 2026-09-24 | -8.43% |
| Lab b20a4c: ((rank(macd_signal) > 0.5009 and drawdown_200 >  | lab_search | 2026-09-24 | -8.44% |
| Immediate and Subsequent Market Responses to Earnings Announ | kf_earnings_surprise | 2026-10-05 | -8.44% |
| Lab 56f07a: ((rank(chaikin_osc) > 0.6404 and pct_off_52w_low | lab_search | 2026-09-24 | -8.45% |
| Fundamental Price Momentum hold=40 n=63 q=0.7 stop=3 | fundamental_price_momentum | 2026-09-24 | -8.45% |
| Lab 474902: (rsi_14 < 33.7551 and pct_off_52w_low > 0.5298) | lab_search | 2026-09-24 | -8.46% |
| Lab 4b23c2: ((rank(dollar_volume_20) > 0.8408 and price_abov | lab_search | 2026-09-24 | -8.51% |
| The Long and Short of the Accrual Anomaly · reproduction · u | kf_quality | 2026-10-15 | -8.53% |
| momentum_volume v2 (longer_hold) | momentum_volume | 2026-09-24 | -8.54% |
| Lab 643589: ((rank(log_dollar_volume) > 0.7 and price_above_ | lab_search | 2026-09-24 | -8.54% |
| xs_momentum v2 (longer_hold) | xs_momentum | 2026-09-24 | -8.54% |
| kf_factor v3 (trend_filter) | kf_factor | 2026-10-23 | -8.55% |
| balance_sheet v1 | balance_sheet | 2026-09-24 | -8.55% |
| kf_quality v2 (longer_hold) | kf_quality | 2026-10-19 | -8.56% |
| Momentum Volume hold=20 q=0.9 stop=3 | momentum_volume | 2026-09-24 | -8.56% |
| momentum_volume v2 (longer_hold) | momentum_volume | 2026-09-24 | -8.56% |
| Lab 549467: ((rank(dollar_volume_20) > 0.8523 and price_abov | lab_search | 2026-09-24 | -8.57% |
| quality_piotroski v1 | quality_piotroski | 2026-09-24 | -8.57% |
| St Rsi Oversold hold=5 rsi=30 stop=2.5 | st_rsi_oversold | 2026-09-24 | -8.58% |
| Buffett’s Alpha · reproduction · holding_period 2.0 | kf_quality | 2026-10-20 | -8.60% |
| Growth Valuation hold=60 q=0.6 stop=5 | growth_valuation | 2026-09-24 | -8.60% |
| Testing the accruals anomaly based on the speed of price adj | kf_quality | 2026-09-29 | -8.60% |
| Lab b5482a: ((rank(dollar_volume_20) > 0.6006 and price_abov | lab_search | 2026-09-24 | -8.62% |
| macd_cross v3 (trend_filter) | macd_cross | 2026-09-25 | -8.63% |
| Why momentum concentrates among overvalued stocks · reproduc | kf_momentum | 2026-10-15 | -8.63% |
| Value Book hold=40 q=0.9 stop=5 | value_book | 2026-09-24 | -8.67% |
| Momentum Volume hold=20 q=0.8 stop=3 | momentum_volume | 2026-09-24 | -8.68% |
| momentum_volume v2 (longer_hold) | momentum_volume | 2026-09-24 | -8.68% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-10-22 | -8.70% |
| Lab 595d14: ((rank(price_above_sma50) > 0.4314 or pct_off_52 | lab_search | 2026-09-24 | -8.72% |
| Bollinger Reversion band=0 hold=10 stop=3 | bollinger_reversion | 2026-09-24 | -8.72% |
| bollinger_reversion v2 (longer_hold) | bollinger_reversion | 2026-09-24 | -8.72% |
| Inflation Illusion and Post-earnings-announcement Drift · re | kf_earnings_surprise | 2026-10-02 | -8.73% |
| Inflation Illusion and Post-earnings-announcement Drift · re | kf_earnings_surprise | 2026-10-02 | -8.73% |
| Inflation Illusion and Post-earnings-announcement Drift · re | kf_earnings_surprise | 2026-10-02 | -8.73% |
| The Long and Short of the Accrual Anomaly · reproduction · e | kf_quality | 2026-10-15 | -8.74% |
| The Long and Short of the Accrual Anomaly · reproduction · u | kf_quality | 2026-10-15 | -8.74% |
| Connecting book rate of return to risk and return: the infor | kf_value | 2026-10-16 | -8.78% |
| Lab ef6c8d: ((rank(dollar_volume_20) > 0.7704 and price_abov | lab_search | 2026-09-24 | -8.80% |
| The Volatility Effect Revisited · reproduction · lookback 1. | kf_low_volatility | 2026-09-29 | -8.82% |
| Value Investing: Investing for Grown Ups? · reproduction · s | kf_value | 2026-10-19 | -8.84% |
| st_momentum_1d v2 (longer_hold) | st_momentum_1d | 2026-09-24 | -8.85% |
| Buyback hold=60 iss=-0.01 stop=5 | buyback | 2026-09-24 | -8.87% |
| Earnings Surprise q=0.8 | earnings_surprise | 2026-09-24 | -8.87% |
| Lab 2d2dbe: ((rank(log_dollar_volume) > 0.6404 and vol_ratio | lab_search | 2026-09-24 | -8.88% |
| Lab 0ee23a: ((rank(dollar_volume_20) > 0.8727 and price_abov | lab_search | 2026-09-24 | -8.89% |
| Balance Sheet hold=60 q=0.3 stop=3 | balance_sheet | 2026-09-24 | -8.90% |
| Buyback hold=40 iss=-0.01 stop=5 | buyback | 2026-09-24 | -8.91% |
| Xs Momentum hold=10 q=0.8 stop=3 | xs_momentum | 2026-09-24 | -8.91% |
| Momentum and reversal combined with volatility effect in sto | kf_momentum | 2026-09-25 | -8.92% |
| Lab eb5a4f: ((rank(macd) > 0.7 and price_above_sma200 < 0.5) | lab_search | 2026-09-24 | -8.92% |
| Turnover: Liquidity or Uncertainty? · reproduction · stop -1 | kf_liquidity | 2026-09-25 | -8.94% |
| Lab a437d7: ((rank(roc_10) < 0.7535 and pct_off_52w_low > 0. | lab_search | 2026-09-24 | -8.95% |
| Price and Earning Momentum · reproduction · universe large_c | kf_momentum | 2026-09-28 | -8.95% |
| Lab c4e3ea: ((rank(chaikin_osc) < 0.7 and pct_off_52w_low >  | lab_search | 2026-09-24 | -8.95% |
| Corporate investment, short-term return reversal, and stock  | kf_reversal | 2026-10-12 | -8.99% |
| Value Investing: Investing for Grown Ups? · reproduction · e | kf_value | 2026-10-19 | -8.99% |
| Value Investing: Investing for Grown Ups? · reproduction · h | kf_value | 2026-10-19 | -8.99% |
| Value Investing: Investing for Grown Ups? · reproduction · u | kf_value | 2026-10-19 | -8.99% |
| Lab 060e78: ((rank(price_above_sma50) > 0.427 or pct_off_52w | lab_search | 2026-09-24 | -9.03% |
| kf_low_volatility v1 | kf_low_volatility | 2026-09-24 | -9.05% |
| Value Book hold=60 q=0.9 stop=3 | value_book | 2026-09-24 | -9.05% |
| Lab 0515a0: (pct_change(sma_200, 20) < -0.0964 or stoch_d <  | lab_search | 2026-09-24 | -9.06% |
| Lab 2a330c: ((rank(price_above_sma50) > 0.4238 and bb_pct <  | lab_search | 2026-09-24 | -9.06% |
| Earnings Yield hold=60 q=0.8 stop=3 | earnings_yield | 2026-09-24 | -9.11% |
| Lab 0aca85: (pct_change(sma_200, 20) < -0.0964 or sma_50 < p | lab_search | 2026-09-24 | -9.12% |
| quality_value · reproduction · exit 3.0 | kf_quality | 2026-10-22 | -9.13% |
| quality_value · reproduction · holding_period 0.5 | kf_quality | 2026-10-22 | -9.13% |
| st_stoch_oversold v2 (longer_hold) | st_stoch_oversold | 2026-09-24 | -9.13% |
| Why momentum concentrates among overvalued stocks · reproduc | kf_momentum | 2026-10-15 | -9.15% |
| Momentum in Mutual Fund Returns · reproduction · lookback 0. | kf_momentum | 2026-09-25 | -9.16% |
| Relevansi Informasi Anomali Akrual dalam Pembentukan Portofo | kf_fundamental | 2026-09-28 | -9.16% |
| The Persistence of the Accruals Anomaly · reproduction · uni | kf_mean_reversion | 2026-09-25 | -9.16% |
| earnings_yield v1 | earnings_yield | 2026-09-24 | -9.18% |
| Lab 381fba: roc_10 < -9.1019 | lab_search | 2026-09-24 | -9.19% |
| Momentum Volume hold=20 q=0.9 stop=2 | momentum_volume | 2026-09-25 | -9.20% |
| Testing the accruals anomaly based on the speed of price adj | kf_quality | 2026-09-29 | -9.21% |
| Testing the accruals anomaly based on the speed of price adj | kf_quality | 2026-09-29 | -9.21% |
| Decomposing the accrual premium: The evidence from two marke | kf_quality | 2026-09-25 | -9.24% |
| Are Institutions Momentum Traders? · reproduction · lookback | kf_momentum | 2026-10-23 | -9.25% |
| Optimal Trend-Following in a Markov Switching Model · reprod | kf_trend | 2026-10-02 | -9.26% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-10-16 | -9.26% |
| Value Book hold=40 q=0.9 stop=3 | value_book | 2026-09-24 | -9.29% |
| Inflation Illusion and Post-earnings-announcement Drift · re | kf_earnings_surprise | 2026-10-02 | -9.37% |
| The Low Volatility Anomaly in Equity Sectors – 10 Years Late | kf_low_volatility | 2026-09-25 | -9.40% |
| Lab c295cf: (((close < 11.2649 and chaikin_osc < -955749) an | lab_search | 2026-09-24 | -9.42% |
| Lab 1c647b: ((rank(dollar_volume_20) > 0.7979 and price_abov | lab_search | 2026-09-24 | -9.44% |
| Momentum Volume hold=20 q=0.9 stop=2 | momentum_volume | 2026-09-24 | -9.44% |
| momentum_volume v2 (longer_hold) | momentum_volume | 2026-09-24 | -9.44% |
| Consistent momentum strategy · reproduction · lookback 0.5 | kf_momentum | 2026-09-25 | -9.44% |
| Lab ded2b6: ((rank(log_dollar_volume) > 0.7 and pct_off_52w_ | lab_search | 2026-09-24 | -9.47% |
| momentum_volume v3 (trend_filter) | momentum_volume | 2026-09-25 | -9.49% |
| kf_fundamental v2 (longer_hold) | kf_fundamental | 2026-10-12 | -9.50% |
| Value Investing: Investing for Grown Ups? · reproduction · s | kf_value | 2026-10-19 | -9.51% |
| Momentum and reversal combined with volatility effect in sto | kf_momentum | 2026-09-25 | -9.51% |
| Optimal Trend Following Rules in Two-State Regime-Switching  | kf_trend | 2026-09-25 | -9.51% |
| The Volatility Effect Revisited · reproduction · holding_per | kf_low_volatility | 2026-09-29 | -9.52% |
| Growth Valuation hold=40 q=0.6 stop=3 | growth_valuation | 2026-09-24 | -9.54% |
| cci_extreme · reproduction · holding_period 0.5 | kf_mean_reversion | 2026-10-01 | -9.54% |
| Lab baee3b: ((rank(pct_off_52w_low) > 0.7 or pct_off_52w_low | lab_search | 2026-09-24 | -9.55% |
| Lab 093693: ((rank(log_dollar_volume) > 0.8819 and price_abo | lab_search | 2026-09-24 | -9.55% |
| The pricing of accruals for profit and loss firms · reproduc | kf_quality | 2026-10-19 | -9.58% |
| Stock market anomalies: What can we learn from repurchases   | kf_hybrid | 2026-09-25 | -9.58% |
| Bollinger Reversion band=0.05 hold=10 stop=2 | bollinger_reversion | 2026-09-24 | -9.63% |
| bollinger_reversion v2 (longer_hold) | bollinger_reversion | 2026-09-24 | -9.63% |
| Bollinger Reversion band=0 hold=5 stop=3 | bollinger_reversion | 2026-09-24 | -9.64% |
| Momentum Volume hold=10 q=0.9 stop=2 | momentum_volume | 2026-09-24 | -9.64% |
| Return-based Investment Strategies in the New Zealand Stock  | kf_momentum | 2026-10-26 | -9.65% |
| The Value Relevance of Changes in Financial Leverage · repro | kf_value | 2026-10-13 | -9.66% |
| Relevansi Informasi Anomali Akrual dalam Pembentukan Portofo | kf_fundamental | 2026-09-28 | -9.67% |
| The Persistence of the Accruals Anomaly · reproduction · sto | kf_mean_reversion | 2026-09-25 | -9.67% |
| value_momentum v3 (trend_filter) | value_momentum | 2026-09-25 | -9.69% |
| BREAKING INTO THE BLACKBOX: Trend Following, Stop Losses, an | kf_trend | 2026-10-13 | -9.71% |
| The Volatility Effect Revisited · reproduction · stop 1.0 | kf_low_volatility | 2026-09-29 | -9.73% |
| Return-based Investment Strategies in the New Zealand Stock  | kf_momentum | 2026-10-26 | -9.74% |
| Return-based Investment Strategies in the New Zealand Stock  | kf_momentum | 2026-10-26 | -9.74% |
| Return-based Investment Strategies in the New Zealand Stock  | kf_momentum | 2026-10-26 | -9.74% |
| Return-based Investment Strategies in the New Zealand Stock  | kf_momentum | 2026-10-26 | -9.74% |
| Lab a8cc0a: (((log_dollar_volume < 7.8318 and chaikin_osc <  | lab_search | 2026-09-24 | -9.77% |
| Testing the accruals anomaly based on the speed of price adj | kf_quality | 2026-09-29 | -9.77% |
| Bollinger Reversion band=0 hold=10 stop=2 | bollinger_reversion | 2026-09-24 | -9.79% |
| bollinger_reversion v2 (longer_hold) | bollinger_reversion | 2026-09-24 | -9.79% |
| quality_value · reproduction · stop -1.0 | kf_quality | 2026-10-22 | -9.80% |
| Why momentum concentrates among overvalued stocks · reproduc | kf_momentum | 2026-10-15 | -9.82% |
| Lab a7d5e9: ((rank(log_dollar_volume) > 0.5645 and pct_off_5 | lab_search | 2026-09-24 | -9.82% |
| williams_r_oversold · reproduction · holding_period 0.5 | kf_mean_reversion | 2026-10-02 | -9.83% |
| Debt Reduction hold=60 n=126 stop=3 | debt_reduction | 2026-09-24 | -9.86% |
| balance_sheet v1 | balance_sheet | 2026-09-24 | -9.87% |
| Lab 28accc: (roc_10 < -10.9569 or crosses_above(pct_change(m | lab_search | 2026-09-24 | -9.91% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-10-27 | -9.91% |
| liquidity_premium v1 | liquidity_premium | 2026-09-24 | -9.99% |
| Do Earnings Explain the January Effect? · reproduction · sto | kf_seasonality | 2026-10-13 | -10.00% |
| Momentum and reversal combined with volatility effect in sto | kf_momentum | 2026-09-25 | -10.00% |
| value_momentum v3 (trend_filter) | value_momentum | 2026-09-25 | -10.01% |
| Price and Earning Momentum · reproduction · lookback 1.5 | kf_momentum | 2026-09-28 | -10.02% |
| Xs Momentum hold=10 q=0.8 stop=2 | xs_momentum | 2026-09-24 | -10.03% |
| Value Momentum hold=40 q=0.7 stop=4 | value_momentum | 2026-09-25 | -10.03% |
| Lab 28f412: (rsi_14 < 33.7551 and pct_off_52w_low > 0.5389) | lab_search | 2026-09-24 | -10.05% |
| Lab 946b6e: ((rank(dollar_volume_20) > 0.8962 and price_abov | lab_search | 2026-09-24 | -10.06% |
| Lab caa303: ((rank(dollar_volume_20) > 0.7 and pct_off_52w_l | lab_search | 2026-09-24 | -10.07% |
| The Rehabilitation of Glidepath Investing · reproduction | kf_trend | 2026-09-25 | -10.07% |
| Lab a4b55f: ((rank(rsi_14) < 0.7 and pct_off_52w_low > 0.5)  | lab_search | 2026-09-24 | -10.07% |
| Lab 674040: ((rank(price_above_sma50) > 0.427 or pct_off_52w | lab_search | 2026-09-24 | -10.11% |
| Lab 727f99: ((rank(dollar_volume_20) > 0.8277 and price_abov | lab_search | 2026-09-24 | -10.11% |
| value_momentum v2 (longer_hold) | value_momentum | 2026-09-24 | -10.12% |
| st_momentum_1d v3 (trend_filter) | st_momentum_1d | 2026-09-25 | -10.12% |
| Lab 826f90: ((rank(dollar_volume_20) > 0.8452 and price_abov | lab_search | 2026-09-24 | -10.14% |
| Optimal Trend-Following in a Markov Switching Model · reprod | kf_trend | 2026-10-02 | -10.15% |
| Fundamental Momentum hold=40 n=126 stop=3 | fundamental_momentum | 2026-09-24 | -10.15% |
| Value Momentum hold=40 q=0.7 stop=3 | value_momentum | 2026-09-25 | -10.17% |
| Low-risk effect: evidence, explanations and approaches to en | kf_low_volatility | 2026-09-25 | -10.19% |
| Value Book hold=60 q=0.9 stop=5 | value_book | 2026-09-24 | -10.19% |
| Lab 6bdd78: not((rank(bb_pct) < 0.805 or (crosses_below(cci_ | lab_search | 2026-09-24 | -10.20% |
| Optimal Trend-Following in a Markov Switching Model · reprod | kf_trend | 2026-10-02 | -10.22% |
| Optimal Trend-Following in a Markov Switching Model · reprod | kf_trend | 2026-10-02 | -10.22% |
| Lab da7c48: ((rank(price_above_sma50) > 0.4248 or price_abov | lab_search | 2026-09-24 | -10.25% |
| Are Institutions Momentum Traders? · reproduction · lookback | kf_momentum | 2026-10-23 | -10.25% |
| Why is the Accrual Anomaly not Arbitraged Away? · reproducti | kf_fundamental | 2026-09-25 | -10.26% |
| Return-based Investment Strategies in the New Zealand Stock  | kf_momentum | 2026-10-26 | -10.28% |
| xs_momentum v2 (longer_hold) | xs_momentum | 2026-09-24 | -10.29% |
| Lab da0f82: pct_change(pct_of_52w_high, 5) < -0.1596 | lab_search | 2026-09-24 | -10.30% |
| Xs Momentum hold=20 q=0.8 stop=2 | xs_momentum | 2026-09-25 | -10.32% |
| momentum_volume v2 (longer_hold) | momentum_volume | 2026-09-24 | -10.32% |
| The Value Relevance of Changes in Financial Leverage · repro | kf_value | 2026-10-13 | -10.34% |
| quality_value · reproduction · stop 1.0 | kf_quality | 2026-10-22 | -10.34% |
| Lab 6354ef: ((rank(dollar_volume_20) > 0.7 and atr_14 > 0.5) | lab_search | 2026-09-24 | -10.37% |
| Balance Sheet hold=60 q=0.3 stop=5 | balance_sheet | 2026-09-24 | -10.37% |
| Information in Accruals about the Quality of Earnings · repr | kf_quality | 2026-09-25 | -10.41% |
| The Low Volatility Anomaly in Equity Sectors – 10 Years Late | kf_low_volatility | 2026-09-25 | -10.45% |
| Lab 98c9bd: ((rank(rsi_14) > 0.7 or pct_off_52w_low > 0.5) a | lab_search | 2026-09-24 | -10.46% |
| BREAKING INTO THE BLACKBOX: Trend Following, Stop Losses, an | kf_trend | 2026-10-13 | -10.47% |
| BREAKING INTO THE BLACKBOX: Trend Following, Stop Losses, an | kf_trend | 2026-10-13 | -10.47% |
| BREAKING INTO THE BLACKBOX: Trend Following, Stop Losses, an | kf_trend | 2026-10-13 | -10.47% |
| BREAKING INTO THE BLACKBOX: Trend Following, Stop Losses, an | kf_trend | 2026-10-13 | -10.47% |
| The Value Relevance of Changes in Financial Leverage · repro | kf_value | 2026-10-13 | -10.48% |
| The Value Relevance of Changes in Financial Leverage · repro | kf_value | 2026-10-13 | -10.48% |
| The Value Relevance of Changes in Financial Leverage · repro | kf_value | 2026-10-13 | -10.48% |
| Lab 0c3f21: ((rank(golden_cross) > 0.7 and bb_pct < 0.7128)  | lab_search | 2026-09-24 | -10.49% |
| Momentum Volume hold=20 q=0.8 stop=3 | momentum_volume | 2026-09-25 | -10.49% |
| Lab f2704b: (roc_10 < -10.9569 and pct_change(macd, 10) < ra | lab_search | 2026-09-24 | -10.50% |
| Lab c23439: not((rank(stoch_k) < 0.6134 or (crosses_below(cc | lab_search | 2026-09-24 | -10.52% |
| momentum_volume v2 (longer_hold) | momentum_volume | 2026-09-24 | -10.54% |
| obv_accumulation · reproduction | kf_momentum | 2026-09-25 | -10.54% |
| Lab ceb4fd: ((rank(log_dollar_volume) > 0.7 and pct_off_52w_ | lab_search | 2026-09-24 | -10.55% |
| Xs Momentum hold=20 q=0.8 stop=3 | xs_momentum | 2026-09-25 | -10.60% |
| Volatility Contraction hold=20 stop=2 zc=-1 | volatility_contraction | 2026-09-24 | -10.60% |
| volatility_contraction v2 (longer_hold) | volatility_contraction | 2026-09-24 | -10.60% |
| Replicating Private Equity with Value Investing, Homemade Le | kf_value | 2026-09-25 | -10.61% |
| The Low Volatility Anomaly in Equity Sectors – 10 Years Late | kf_low_volatility | 2026-09-25 | -10.63% |
| Stock Selection Strategy Based on Fundamental Factors · repr | kf_fundamental | 2026-09-25 | -10.65% |
| The Low Volatility Anomaly in Equity Sectors – 10 Years Late | kf_low_volatility | 2026-09-25 | -10.68% |
| Growth Valuation hold=60 q=0.6 stop=3 | growth_valuation | 2026-09-24 | -10.69% |
| Testing the accruals anomaly based on the speed of price adj | kf_quality | 2026-09-29 | -10.70% |
| Lab e9cd0a: ((rank(log_dollar_volume) > 0.7 and pct_off_52w_ | lab_search | 2026-09-24 | -10.71% |
| Implications of Transaction Costs for the Post-Earnings-Anno | kf_earnings_surprise | 2026-10-05 | -10.73% |
| Momentum and reversal combined with volatility effect in sto | kf_momentum | 2026-09-25 | -10.73% |
| Momentum and reversal combined with volatility effect in sto | kf_momentum | 2026-09-25 | -10.73% |
| Momentum and reversal combined with volatility effect in sto | kf_momentum | 2026-09-25 | -10.73% |
| Momentum and reversal combined with volatility effect in sto | kf_momentum | 2026-09-25 | -10.73% |
| Momentum and reversal combined with volatility effect in sto | kf_momentum | 2026-09-25 | -10.73% |
| Lab 9d224f: ((rank(golden_cross) > 0.7 and price_above_sma20 | lab_search | 2026-09-24 | -10.75% |
| Lab 2a40b3: ((crosses_above(rank(roc_10), 0.7) or pct_off_52 | lab_search | 2026-09-24 | -10.76% |
| Can Book-to-Market, Size and Momentum Be Risk Factors That P | kf_factor | 2026-09-25 | -10.78% |
| Lab d2076e: ((rank(price_above_sma50) > 0.424 and atr_14 > 0 | lab_search | 2026-09-24 | -10.79% |
| Inflation Illusion and Post-earnings-announcement Drift · re | kf_earnings_surprise | 2026-10-02 | -10.82% |
| Lab cb2afd: ((rank(log_dollar_volume) > 0.8819 and price_abo | lab_search | 2026-09-24 | -10.83% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-10-28 | -10.84% |
| Do Earnings Explain the January Effect? · reproduction · hol | kf_seasonality | 2026-10-13 | -10.87% |
| Implications of Transaction Costs for the Post-Earnings-Anno | kf_earnings_surprise | 2026-10-05 | -10.88% |
| Fundamental Momentum hold=60 n=126 stop=5 | fundamental_momentum | 2026-09-24 | -10.89% |
| Does Trend Following Work on Stocks · reproduction · holding | kf_trend | 2026-10-14 | -10.90% |
| Lab 067153: ((rank(price_above_sma50) > 0.3519 and pct_off_5 | lab_search | 2026-09-24 | -10.93% |
| Balance Sheet hold=40 q=0.3 stop=5 | balance_sheet | 2026-09-24 | -10.98% |
| The Volatility Effect Revisited · reproduction · universe la | kf_low_volatility | 2026-09-29 | -11.00% |
| Low Accruals hold=60 q=0.1 stop=5 | low_accruals | 2026-09-24 | -11.01% |
| Rankings of published price-earnings ratios and value invest | kf_value | 2026-10-20 | -11.01% |
| Rankings of published price-earnings ratios and value invest | kf_value | 2026-10-20 | -11.01% |
| Rankings of published price-earnings ratios and value invest | kf_value | 2026-10-20 | -11.01% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-10-29 | -11.03% |
| Lab e748a8: ((rank(pct_off_52w_low) > 0.7 and price_above_sm | lab_search | 2026-09-24 | -11.03% |
| Roa effect within stocks · reproduction · exit 3.0 | kf_quality | 2026-09-25 | -11.07% |
| Roa effect within stocks · reproduction · universe liquid | kf_quality | 2026-09-25 | -11.07% |
| Bollinger Reversion band=0.05 hold=5 stop=3 | bollinger_reversion | 2026-09-24 | -11.13% |
| kf_seasonality v2 (longer_hold) | kf_seasonality | 2026-10-12 | -11.15% |
| Balance Sheet hold=60 q=0.2 stop=5 | balance_sheet | 2026-09-24 | -11.16% |
| Lab 0e3bfe: ((rank(price_above_sma50) > 0.424 and pct_off_52 | lab_search | 2026-09-24 | -11.16% |
| st_stoch_oversold v2 (longer_hold) | st_stoch_oversold | 2026-09-24 | -11.17% |
| st_stoch_oversold v3 (trend_filter) | st_stoch_oversold | 2026-09-24 | -11.17% |
| Optimal Trend-Following in a Markov Switching Model · reprod | kf_trend | 2026-10-02 | -11.20% |
| volatility_breakout v3 (trend_filter) | volatility_breakout | 2026-09-25 | -11.24% |
| Lab b219ef: pct_change(sma_200, 3) > 0.0257 | lab_search | 2026-09-24 | -11.24% |
| Momentum in Mutual Fund Returns · reproduction · stop -1.0 | kf_momentum | 2026-09-25 | -11.26% |
| St Bollinger Low hold=2 stop=2.5 | st_bollinger_low | 2026-09-24 | -11.28% |
| Lab f1c96c: ((rank(price_above_sma50) > 0.4241 and price_abo | lab_search | 2026-09-24 | -11.35% |
| Lab c4099f: (pct_change(sma_200, 20) < -0.1747 or crosses_ab | lab_search | 2026-09-24 | -11.38% |
| Lab 24c66e: ((rank(pct_off_52w_low) > 0.7 and price_above_sm | lab_search | 2026-09-24 | -11.39% |
| xs_momentum v2 (longer_hold) | xs_momentum | 2026-09-24 | -11.39% |
| Short-sellers, fundamental analysis and stock returns · repr | kf_fundamental | 2026-09-25 | -11.39% |
| kf_other v1 | kf_other | 2026-09-24 | -11.40% |
| kf_reversal v2 (longer_hold) | kf_reversal | 2026-11-09 | -11.42% |
| Corporate investment, short-term return reversal, and stock  | kf_reversal | 2026-09-25 | -11.43% |
| Momentum in Mutual Fund Returns · reproduction · stop 1.0 | kf_momentum | 2026-09-25 | -11.44% |
| Hot Potatoes: Underpricing of Stocks following Extreme Negat | kf_reversal | 2026-09-25 | -11.45% |
| Hot Potatoes: Underpricing of Stocks following Extreme Negat | kf_reversal | 2026-09-25 | -11.45% |
| Xs Momentum hold=20 q=0.9 stop=3 | xs_momentum | 2026-09-24 | -11.46% |
| xs_momentum v2 (longer_hold) | xs_momentum | 2026-09-24 | -11.46% |
| cci_extreme · reproduction · universe large_cap | kf_mean_reversion | 2026-10-01 | -11.47% |
| Value Momentum hold=40 q=0.7 stop=4 | value_momentum | 2026-09-24 | -11.48% |
| value_momentum v2 (longer_hold) | value_momentum | 2026-09-24 | -11.48% |
| Bollinger Reversion band=0.05 hold=5 stop=2 | bollinger_reversion | 2026-09-24 | -11.48% |
| Lab 223c1a: ((rank(roc_10) < 0.8066 and pct_off_52w_low > 0. | lab_search | 2026-09-24 | -11.50% |
| Rd Intensity q=0.8 | rd_intensity | 2026-09-24 | -11.50% |
| rd_intensity v2 (longer_hold) | rd_intensity | 2026-09-24 | -11.50% |
| Low-risk effect: evidence, explanations and approaches to en | kf_low_volatility | 2026-09-25 | -11.51% |
| Momentum Volume hold=10 q=0.9 stop=3 | momentum_volume | 2026-09-24 | -11.51% |
| Lab 2a148c: ((rank(dollar_volume_20) > 0.8623 and atr_14 > 0 | lab_search | 2026-09-24 | -11.51% |
| Lab e146f9: ((rank(rsi_14) < 0.7 and pct_off_52w_low > 0.5)  | lab_search | 2026-09-24 | -11.54% |
| value_momentum v2 (longer_hold) | value_momentum | 2026-09-24 | -11.55% |
| Lab a6126b: ((rank(sma_50) > 0.7 and pct_off_52w_low > 0.5)  | lab_search | 2026-09-24 | -11.56% |
| The Volatility Effect Revisited · reproduction · stop -1.0 | kf_low_volatility | 2026-09-29 | -11.56% |
| The Value Relevance of Changes in Financial Leverage · repro | kf_value | 2026-10-13 | -11.58% |
| Left-Tail Momentum: Underreaction to Bad News, Costly Arbitr | kf_reversal | 2026-09-25 | -11.58% |
| The Low Volatility Anomaly in Equity Sectors – 10 Years Late | kf_low_volatility | 2026-09-25 | -11.58% |
| The Low Volatility Anomaly in Equity Sectors – 10 Years Late | kf_low_volatility | 2026-09-25 | -11.58% |
| The Value of Low Volatility · reproduction | kf_low_volatility | 2026-09-25 | -11.58% |
| Xs Momentum hold=20 q=0.8 stop=2 | xs_momentum | 2026-09-24 | -11.58% |
| xs_momentum v2 (longer_hold) | xs_momentum | 2026-09-24 | -11.58% |
| Xs Momentum hold=20 q=0.9 stop=2 | xs_momentum | 2026-09-24 | -11.60% |
| xs_momentum v2 (longer_hold) | xs_momentum | 2026-09-24 | -11.60% |
| Rankings of published price-earnings ratios and value invest | kf_value | 2026-10-20 | -11.61% |
| quality_momentum v1 | quality_momentum | 2026-09-22 | -11.61% |
| The Long and Short of the Accrual Anomaly · reproduction · s | kf_quality | 2026-10-15 | -11.63% |
| kf_reversal v3 (trend_filter) | kf_reversal | 2026-10-21 | -11.65% |
| Rankings of published price-earnings ratios and value invest | kf_value | 2026-09-25 | -11.67% |
| st_uptrend_pullback v2 (longer_hold) | st_uptrend_pullback | 2026-09-24 | -11.67% |
| Lab 95656c: ((rank(stoch_d) > 0.8323 or pct_off_52w_low > 0. | lab_search | 2026-09-24 | -11.70% |
| Momentum Volume hold=20 q=0.8 stop=2 | momentum_volume | 2026-09-24 | -11.70% |
| momentum_volume v2 (longer_hold) | momentum_volume | 2026-09-24 | -11.70% |
| kf_seasonality v2 (longer_hold) | kf_seasonality | 2026-10-15 | -11.70% |
| Volatility Contraction hold=20 stop=3 zc=-1 | volatility_contraction | 2026-09-24 | -11.74% |
| volatility_contraction v2 (longer_hold) | volatility_contraction | 2026-09-24 | -11.74% |
| Predicting Stock Returns Using Industry-Relative Firm Charac | kf_momentum | 2026-10-08 | -11.74% |
| The Information Content of Changes in Financial Leverage · r | kf_fundamental | 2026-09-25 | -11.77% |
| Company Fundamentals and Equity Returns in India · reproduct | kf_value | 2026-09-25 | -11.78% |
| Lab 86f85e: ((rank(rsi_14) > 0.4743 and pct_off_52w_low > 0. | lab_search | 2026-09-24 | -11.81% |
| Fundamental Momentum hold=60 n=126 stop=3 | fundamental_momentum | 2026-09-24 | -11.82% |
| Lab 1dc1b6: pct_change(sma_200, 3) > 0.0263 | lab_search | 2026-09-24 | -11.82% |
| The pricing of accruals for profit and loss firms · reproduc | kf_quality | 2026-10-19 | -11.84% |
| The pricing of accruals for profit and loss firms · reproduc | kf_quality | 2026-10-19 | -11.84% |
| The pricing of accruals for profit and loss firms · reproduc | kf_quality | 2026-10-19 | -11.84% |
| The pricing of accruals for profit and loss firms · reproduc | kf_quality | 2026-10-19 | -11.84% |
| Macd Cross hold=5 stop=3 | macd_cross | 2026-09-24 | -11.84% |
| Crisis-Proof Alpha Portfolio Dynamic Sector Rotation Strateg | kf_momentum | 2026-09-25 | -11.85% |
| rsi_oversold · reproduction | kf_mean_reversion | 2026-09-25 | -11.88% |
| Lab cefc6a: ((rank(log_dollar_volume) > 0.7 and pct_off_52w_ | lab_search | 2026-09-24 | -11.88% |
| The Long and Short of the Accrual Anomaly · reproduction · h | kf_quality | 2026-10-15 | -11.88% |
| Knowledge is Power: A Field Experiment in the Chinese and US | kf_fundamental | 2026-10-07 | -11.88% |
| Crash Buyer 20d b | crash | 2026-09-04 | -11.89% |
| Value Momentum hold=40 q=0.7 stop=3 | value_momentum | 2026-09-24 | -11.89% |
| value_momentum v2 (longer_hold) | value_momentum | 2026-09-24 | -11.89% |
| kf_size v3 (trend_filter) | kf_size | 2026-10-15 | -11.90% |
| kf_trend v2 (longer_hold) | kf_trend | 2026-09-25 | -11.90% |
| Implications of Transaction Costs for the Post-Earnings-Anno | kf_earnings_surprise | 2026-10-05 | -11.96% |
| Implications of Transaction Costs for the Post-Earnings-Anno | kf_earnings_surprise | 2026-10-05 | -11.96% |
| Implications of Transaction Costs for the Post-Earnings-Anno | kf_earnings_surprise | 2026-10-05 | -11.96% |
| Implications of Transaction Costs for the Post-Earnings-Anno | kf_earnings_surprise | 2026-10-05 | -11.96% |
| Decomposing the accrual premium: The evidence from two marke | kf_quality | 2026-10-07 | -11.98% |
| The predictive power of investment and accruals · reproducti | kf_quality | 2026-10-08 | -11.98% |
| Lab 3bf2c1: ((rank(chaikin_osc) < 0.7 and pct_off_52w_low >  | lab_search | 2026-09-24 | -12.00% |
| Lab 878ac0: ((rank(rsi_14) > 0.7 and price_above_sma200 < 0. | lab_search | 2026-09-24 | -12.00% |
| Low Accruals hold=40 q=0.1 stop=5 | low_accruals | 2026-09-24 | -12.02% |
| BREAKING INTO THE BLACKBOX: Trend Following, Stop Losses, an | kf_trend | 2026-10-13 | -12.02% |
| cci_extreme · reproduction · exit 3.0 | kf_mean_reversion | 2026-10-01 | -12.03% |
| cci_extreme · reproduction · universe liquid | kf_mean_reversion | 2026-10-01 | -12.03% |
| Macd Cross hold=5 stop=2 | macd_cross | 2026-09-24 | -12.04% |
| kf_mean_reversion v1 | kf_mean_reversion | 2026-09-24 | -12.05% |
| liquidity_premium v1 | liquidity_premium | 2026-09-24 | -12.05% |
| Lab 90e85f: ((crosses_above(rank(price_above_sma200), 0.7) o | lab_search | 2026-09-24 | -12.08% |
| St Bollinger Low hold=5 stop=2.5 | st_bollinger_low | 2026-09-24 | -12.10% |
| Lab b728d5: not(((crosses_above(dollar_volume_20, 1.69167e+0 | lab_search | 2026-09-24 | -12.11% |
| Company-Size Effect on the Polish Stock Market · reproductio | kf_size | 2026-09-25 | -12.12% |
| Low Accruals hold=60 q=0.2 stop=5 | low_accruals | 2026-09-24 | -12.16% |
| Do Investors Under-React to ROE? · reproduction · stop -1.0 | kf_quality | 2026-10-16 | -12.16% |
| Profitability hold=40 q=0.8 stop=5 | profitability | 2026-09-24 | -12.18% |
| Lab e764f7: (rsi_14 < 35.821 and pct_off_52w_low > 0.5907) | lab_search | 2026-09-24 | -12.21% |
| Are Institutions Momentum Traders? · reproduction · universe | kf_momentum | 2026-10-23 | -12.23% |
| Lab 21a4ce: (not(not(chaikin_osc < -2.07956e+06)) and (cross | lab_search | 2026-09-24 | -12.26% |
| Lab cdad29: ((rank(pct_of_52w_high) < 0.7 and pct_off_52w_lo | lab_search | 2026-09-24 | -12.27% |
| Momentum Volume hold=20 q=0.8 stop=2 | momentum_volume | 2026-09-25 | -12.28% |
| Lab c9f4fc: ((rank(log_dollar_volume) > 0.7742 and price_abo | lab_search | 2026-09-24 | -12.29% |
| Skewness, Individual Investor Preference, and the Cross-Sect | kf_reversal | 2026-10-13 | -12.30% |
| st_volume_shock v2 (longer_hold) | st_volume_shock | 2026-09-24 | -12.37% |
| Lab 0235ee: ((rank(log_dollar_volume) > 0.6761 and pct_off_5 | lab_search | 2026-09-24 | -12.39% |
| Momentum in Mutual Fund Returns · reproduction · exit 3.0 | kf_momentum | 2026-09-25 | -12.40% |
| Momentum in Mutual Fund Returns · reproduction · holding_per | kf_momentum | 2026-09-25 | -12.40% |
| Momentum in Mutual Fund Returns · reproduction · holding_per | kf_momentum | 2026-09-25 | -12.40% |
| Momentum in Mutual Fund Returns · reproduction · universe li | kf_momentum | 2026-09-25 | -12.40% |
| Lab 91790f: (roc_10 < -10.9569 and crosses_above(pct_change( | lab_search | 2026-09-24 | -12.44% |
| liquidity_premium v1 | liquidity_premium | 2026-09-24 | -12.44% |
| Lab 2c9d40: ((delta(macd, 5) < -0.1815 and lag(cci_20, 10) < | lab_search | 2026-09-24 | -12.44% |
| kf_fundamental v2 (longer_hold) | kf_fundamental | 2026-10-21 | -12.45% |
| Size Matters, if You Control Your Junk · reproduction · hold | kf_size | 2026-10-02 | -12.49% |
| Low Accruals hold=60 q=0.2 stop=3 | low_accruals | 2026-09-24 | -12.49% |
| Lab 2f31b0: ((rank(golden_cross) > 0.7 and price_above_sma20 | lab_search | 2026-09-24 | -12.50% |
| Lab 331406: ((rank(golden_cross) > 0.7 and vol_ratio > 0.5)  | lab_search | 2026-09-24 | -12.51% |
| cci_extreme · reproduction | kf_mean_reversion | 2026-09-25 | -12.52% |
| st_stoch_oversold v2 | st_stoch_oversold | 2026-09-24 | -12.54% |
| kf_seasonality v2 (longer_hold) | kf_seasonality | 2026-09-25 | -12.55% |
| Predicting Stock Returns Using Industry-Relative Firm Charac | kf_momentum | 2026-10-08 | -12.55% |
| Roa effect within stocks · reproduction · universe large_cap | kf_quality | 2026-09-25 | -12.59% |
| Lab 982b9e: ((rank(log_dollar_volume) > 0.7 and pct_off_52w_ | lab_search | 2026-09-24 | -12.61% |
| Optimal trading with a trailing stop · reproduction · stop 1 | kf_other | 2026-09-25 | -12.66% |
| The Value of Low Volatility · reproduction · holding_period  | kf_low_volatility | 2026-09-30 | -12.67% |
| Momentum in Mutual Fund Returns · reproduction · universe la | kf_momentum | 2026-09-25 | -12.69% |
| Optimal Trend-Following in a Markov Switching Model · reprod | kf_trend | 2026-10-02 | -12.72% |
| Optimal Trend-Following in a Markov Switching Model · reprod | kf_trend | 2026-10-02 | -12.72% |
| Ma Cross hold=10 stop=3 | ma_cross | 2026-09-24 | -12.76% |
| Xs Momentum hold=20 q=0.9 stop=2 | xs_momentum | 2026-09-25 | -12.77% |
| Rankings of published price-earnings ratios and value invest | kf_value | 2026-10-20 | -12.77% |
| BREAKING INTO THE BLACKBOX: Trend Following, Stop Losses, an | kf_trend | 2026-10-13 | -12.78% |
| Are Institutions Momentum Traders? · reproduction · stop -1. | kf_momentum | 2026-10-23 | -12.78% |
| Lab 580984: pct_change(sma_200, 3) > 0.0199 | lab_search | 2026-09-24 | -12.82% |
| seasonality_12m v2 (longer_hold) | seasonality_12m | 2026-09-24 | -12.83% |
| St Momentum 1D hold=2 q=0.9 stop=2 | st_momentum_1d | 2026-09-24 | -12.83% |
| st_momentum_1d v2 (longer_hold) | st_momentum_1d | 2026-09-24 | -12.83% |
| Lab fb58a5: ((rank(log_dollar_volume) > 0.7 and pct_off_52w_ | lab_search | 2026-09-24 | -12.84% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-10-27 | -12.85% |
| Roa effect within stocks · reproduction · holding_period 0.5 | kf_quality | 2026-09-25 | -12.88% |
| Lab fd5140: ((crosses_above(rank(macd_signal), 0.7) or pct_o | lab_search | 2026-09-24 | -12.90% |
| The Volatility Effect Revisited · reproduction · exit 3.0 | kf_low_volatility | 2026-09-29 | -12.91% |
| The Volatility Effect Revisited · reproduction · universe li | kf_low_volatility | 2026-09-29 | -12.91% |
| Lab bc9393: ((rank(log_dollar_volume) > 0.7146 and pct_off_5 | lab_search | 2026-09-24 | -12.94% |
| macd_cross v2 (longer_hold) | macd_cross | 2026-09-24 | -12.94% |
| Dissecting Anomalies · reproduction · lookback 1.5 | kf_factor | 2026-09-29 | -13.01% |
| The Value Relevance of Changes in Financial Leverage · repro | kf_value | 2026-09-25 | -13.05% |
| Xs Momentum hold=10 q=0.9 stop=2 | xs_momentum | 2026-09-24 | -13.06% |
| Low Accruals hold=40 q=0.2 stop=5 | low_accruals | 2026-09-24 | -13.07% |
| Lab 4a6a4c: ((rank(macd_signal) > 0.7 or crosses_above(price | lab_search | 2026-09-24 | -13.08% |
| What makes investors overreact in the short-run? · reproduct | kf_reversal | 2026-09-25 | -13.09% |
| Rankings of published price-earnings ratios and value invest | kf_value | 2026-10-20 | -13.09% |
| The predictive power of investment and accruals · reproducti | kf_quality | 2026-10-08 | -13.10% |
| Value and Size Puzzles: A Commented Survey · reproduction ·  | kf_value | 2026-10-05 | -13.13% |
| Predicting Stock Returns Using Industry-Relative Firm Charac | kf_momentum | 2026-10-08 | -13.13% |
| Short term reversal in stocks · reproduction | kf_reversal | 2026-09-25 | -13.15% |
| Lab 32aa9c: ((rank(pct_off_52w_low) > 0.7 and roc_10 < 0.5)  | lab_search | 2026-09-24 | -13.16% |
| Lab 62fd61: ((rank(roc_10) < 0.6138 and pct_off_52w_low > 0. | lab_search | 2026-09-24 | -13.20% |
| The returns of US capital market in the first days of purcha | kf_seasonality | 2026-09-25 | -13.21% |
| Another look at trading costs and short-term reversal profit | kf_reversal | 2026-09-25 | -13.22% |
| Roa effect within stocks · reproduction · holding_period 2.0 | kf_quality | 2026-09-25 | -13.23% |
| Does Trend Following Work on Stocks · reproduction | kf_trend | 2026-09-25 | -13.24% |
| Optimal trading with a trailing stop · reproduction · exit 3 | kf_other | 2026-09-25 | -13.24% |
| Optimal trading with a trailing stop · reproduction · univer | kf_other | 2026-09-25 | -13.24% |
| The Low Volatility Anomaly in Equity Sectors – 10 Years Late | kf_low_volatility | 2026-09-25 | -13.25% |
| Lab 307d3c: ((rank(pct_off_52w_low) > 0.8594 and macd < 0.5) | lab_search | 2026-09-24 | -13.26% |
| Lab f9a02c: ((rank(atr_14) > 0.7 and pct_off_52w_low > 0.5)  | lab_search | 2026-09-24 | -13.27% |
| Lab 6d2829: ((rank(log_dollar_volume) > 0.9258 and golden_cr | lab_search | 2026-09-24 | -13.32% |
| Rankings of published price-earnings ratios and value invest | kf_value | 2026-10-20 | -13.32% |
| The predictive power of investment and accruals · reproducti | kf_quality | 2026-10-08 | -13.32% |
| Lab 4d0ee7: ((crosses_above(rank(atr_14), 0.7) or pct_off_52 | lab_search | 2026-09-24 | -13.34% |
| Optimal trading with a trailing stop · reproduction · univer | kf_other | 2026-09-25 | -13.34% |
| Lab 6120b9: ((rank(log_dollar_volume) > 0.7 and pct_off_52w_ | lab_search | 2026-09-24 | -13.35% |
| Are Institutions Momentum Traders? · reproduction · stop 1.0 | kf_momentum | 2026-10-23 | -13.36% |
| Roa effect within stocks · reproduction · stop 1.0 | kf_quality | 2026-09-25 | -13.37% |
| kf_seasonality v2 (longer_hold) | kf_seasonality | 2026-09-30 | -13.38% |
| Lab 381464: (roc_10 < -10.9569 and crosses_below(pct_change( | lab_search | 2026-09-24 | -13.40% |
| Lab c5a6e1: (not((crosses_above(macd, macd_signal) or crosse | lab_search | 2026-09-24 | -13.46% |
| macd_cross v2 (longer_hold) | macd_cross | 2026-09-24 | -13.47% |
| Momentum Volume hold=20 q=0.9 stop=3 | momentum_volume | 2026-09-25 | -13.52% |
| Optimal trading with a trailing stop · reproduction · stop - | kf_other | 2026-09-25 | -13.52% |
| Value Momentum hold=20 q=0.7 stop=4 | value_momentum | 2026-09-24 | -13.52% |
| Lab 3a26ae: ((rank(bb_pct) < 0.6404 and pct_off_52w_low > 0. | lab_search | 2026-09-24 | -13.54% |
| The predictive power of investment and accruals · reproducti | kf_quality | 2026-10-08 | -13.56% |
| The pricing of accruals for profit and loss firms · reproduc | kf_quality | 2026-10-19 | -13.57% |
| Lab 47cfc9: ((rank(log_dollar_volume) > 0.7 and pct_off_52w_ | lab_search | 2026-09-24 | -13.63% |
| Return-based Investment Strategies in the New Zealand Stock  | kf_momentum | 2026-10-26 | -13.65% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-09-29 | -13.67% |
| bollinger_reversion · reproduction · holding_period 0.5 | kf_mean_reversion | 2026-10-05 | -13.71% |
| The Volatility Effect Revisited · reproduction · lookback 0. | kf_low_volatility | 2026-09-29 | -13.74% |
| Decomposing Momentum Spread · reproduction · exit 3.0 | kf_momentum | 2026-10-13 | -13.75% |
| Decomposing Momentum Spread · reproduction · holding_period  | kf_momentum | 2026-10-13 | -13.75% |
| Decomposing Momentum Spread · reproduction · holding_period  | kf_momentum | 2026-10-13 | -13.75% |
| Decomposing Momentum Spread · reproduction · universe liquid | kf_momentum | 2026-10-13 | -13.75% |
| kf_quality v2 (longer_hold) | kf_quality | 2026-10-20 | -13.78% |
| Xs Momentum hold=20 q=0.9 stop=3 | xs_momentum | 2026-09-25 | -13.78% |
| Volatility Breakout hold=10 stop=2 vr=2 | volatility_breakout | 2026-09-25 | -13.79% |
| Lab 6f2892: ((rank(log_dollar_volume) > 0.7 and pct_off_52w_ | lab_search | 2026-09-24 | -13.79% |
| Decomposing Momentum Spread · reproduction · stop -1.0 | kf_momentum | 2026-10-13 | -13.80% |
| Decomposing the accrual premium: The evidence from two marke | kf_quality | 2026-10-07 | -13.87% |
| Quality Roa hold=60 q=0.8 stop=3 | quality_roa | 2026-09-24 | -13.91% |
| Volatility Breakout hold=5 stop=3 vr=2 | volatility_breakout | 2026-09-24 | -13.91% |
| kf_seasonality v3 (trend_filter) | kf_seasonality | 2026-10-27 | -13.96% |
| liquidity_premium v1 | liquidity_premium | 2026-09-24 | -14.00% |
| Quality Roa hold=40 q=0.9 stop=5 | quality_roa | 2026-09-24 | -14.02% |
| An Anatomy of Calendar Effects · reproduction · holding_peri | kf_seasonality | 2026-10-14 | -14.04% |
| Predicting Stock Returns Using Industry-Relative Firm Charac | kf_momentum | 2026-10-08 | -14.04% |
| Return-based Investment Strategies in the New Zealand Stock  | kf_momentum | 2026-10-26 | -14.12% |
| liquidity_premium v1 | liquidity_premium | 2026-09-24 | -14.15% |
| Are Institutions Momentum Traders? · reproduction · exit 3.0 | kf_momentum | 2026-10-23 | -14.16% |
| Are Institutions Momentum Traders? · reproduction · holding_ | kf_momentum | 2026-10-23 | -14.16% |
| Are Institutions Momentum Traders? · reproduction · holding_ | kf_momentum | 2026-10-23 | -14.16% |
| Are Institutions Momentum Traders? · reproduction · universe | kf_momentum | 2026-10-23 | -14.16% |
| Lab 7203e4: (((log_dollar_volume < 8.3148 and chaikin_osc <  | lab_search | 2026-09-24 | -14.16% |
| Why Does an Equal-Weighted Portfolio Outperform Value- and P | kf_factor | 2026-09-25 | -14.17% |
| Predicting Stock Returns Using Industry-Relative Firm Charac | kf_momentum | 2026-10-08 | -14.17% |
| Predicting Stock Returns Using Industry-Relative Firm Charac | kf_momentum | 2026-10-08 | -14.17% |
| Left-Tail Momentum: Underreaction to Bad News, Costly Arbitr | kf_reversal | 2026-10-13 | -14.18% |
| value_quality_momentum v1 | value_quality_momentum | 2026-09-22 | -14.18% |
| Decomposing Momentum Spread · reproduction · lookback 0.5 | kf_momentum | 2026-10-13 | -14.18% |
| The Low Volatility Anomaly in Equity Sectors – 10 Years Late | kf_low_volatility | 2026-09-25 | -14.18% |
| Decomposing Momentum Spread · reproduction · universe large_ | kf_momentum | 2026-10-13 | -14.19% |
| Lab 19994f: ((rank(log_dollar_volume) > 0.7 and price_above_ | lab_search | 2026-09-24 | -14.22% |
| st_volume_shock v3 (trend_filter) | st_volume_shock | 2026-09-24 | -14.25% |
| st_momentum_1d v3 (trend_filter) | st_momentum_1d | 2026-09-24 | -14.32% |
| Quality Roa hold=40 q=0.8 stop=3 | quality_roa | 2026-09-24 | -14.33% |
| williams_r_oversold · reproduction · stop -1.0 | kf_mean_reversion | 2026-10-02 | -14.33% |
| Optimal Trend-Following in a Markov Switching Model · reprod | kf_trend | 2026-09-25 | -14.37% |
| kf_reversal v1 | kf_reversal | 2026-09-24 | -14.48% |
| Decomposing the accrual premium: The evidence from two marke | kf_quality | 2026-10-07 | -14.51% |
| st_uptrend_pullback v2 (longer_hold) | st_uptrend_pullback | 2026-09-24 | -14.51% |
| Value Momentum hold=20 q=0.7 stop=3 | value_momentum | 2026-09-24 | -14.53% |
| Optimal trading with a trailing stop · reproduction · holdin | kf_other | 2026-09-25 | -14.56% |
| Lab 446925: (roc_10 < -10.9569 or crosses_above(pct_change(m | lab_search | 2026-09-24 | -14.57% |
| Short-sellers, fundamental analysis and stock returns · repr | kf_fundamental | 2026-09-25 | -14.64% |
| The predictive power of investment and accruals · reproducti | kf_quality | 2026-10-08 | -14.67% |
| Quality Roa hold=40 q=0.8 stop=5 | quality_roa | 2026-09-24 | -14.72% |
| Low Accruals hold=40 q=0.2 stop=3 | low_accruals | 2026-09-24 | -14.72% |
| Lab 7e5397: pct_change(sma_200, 3) > 0.0221 | lab_search | 2026-09-24 | -14.73% |
| kf_hybrid v1 | kf_hybrid | 2026-09-24 | -14.76% |
| Lab fda710: (roc_10 < -10.9569 and pct_change(stoch_k, 10) < | lab_search | 2026-09-24 | -14.78% |
| kf_factor v1 | kf_factor | 2026-09-24 | -14.79% |
| st_volume_shock v3 (trend_filter) | st_volume_shock | 2026-09-24 | -14.81% |
| Momentum in Mutual Fund Returns · reproduction · lookback 1. | kf_momentum | 2026-09-25 | -14.83% |
| Lab d56cb8: not((not(cci_20 < 154.905) or pct_change(sma_200 | lab_search | 2026-09-24 | -14.85% |
| Short Interest q=0.2 | short_interest | 2026-09-24 | -14.88% |
| Short Interest q=0.2 | short_interest | 2026-09-24 | -14.88% |
| williams_r_oversold · reproduction · universe large_cap | kf_mean_reversion | 2026-10-02 | -14.89% |
| Value Momentum hold=40 q=0.8 stop=4 | value_momentum | 2026-09-24 | -14.89% |
| Lab 8afa25: (roc_10 < -10.9569 or crosses_above(pct_change(m | lab_search | 2026-09-24 | -14.90% |
| Predicting Stock Returns Using Industry-Relative Firm Charac | kf_momentum | 2026-10-08 | -14.91% |
| Overreaction Evidence from Large-Cap Stocks · reproduction | kf_reversal | 2026-09-25 | -14.91% |
| kf_fundamental v2 (longer_hold) | kf_fundamental | 2026-10-23 | -14.92% |
| Macd Cross hold=20 stop=2 | macd_cross | 2026-09-25 | -15.02% |
| Lab 957113: (((log_dollar_volume > 7.229 and chaikin_osc < - | lab_search | 2026-09-24 | -15.03% |
| Value Momentum hold=40 q=0.8 stop=3 | value_momentum | 2026-09-24 | -15.06% |
| value_quality v1 | value_quality | 2026-09-22 | -15.07% |
| liquidity_premium v1 | liquidity_premium | 2026-09-24 | -15.08% |
| Stock Price Anchoring · reproduction · universe large_cap | kf_reversal | 2026-09-30 | -15.16% |
| Knowledge is Power: A Field Experiment in the Chinese and US | kf_fundamental | 2026-10-07 | -15.17% |
| Lab 002b3c: ((rank(dollar_volume_20) > 0.9258 and atr_14 > 0 | lab_search | 2026-09-24 | -15.17% |
| Decomposing the accrual premium: The evidence from two marke | kf_quality | 2026-10-07 | -15.19% |
| Lab d506e5: ((rank(log_dollar_volume) > 0.7 and pct_off_52w_ | lab_search | 2026-09-24 | -15.20% |
| Lab c0a0df: (not((crosses_above(price_above_sma200, macd_sig | lab_search | 2026-09-24 | -15.25% |
| kf_quality v2 (longer_hold) | kf_quality | 2026-10-14 | -15.33% |
| The Volatility Effect Revisited · reproduction · holding_per | kf_low_volatility | 2026-09-29 | -15.35% |
| Knowledge is Power: A Field Experiment in the Chinese and US | kf_fundamental | 2026-10-07 | -15.38% |
| Knowledge is Power: A Field Experiment in the Chinese and US | kf_fundamental | 2026-10-07 | -15.38% |
| 12 Month Cycle in Cross-Section of Stocks Returns · reproduc | kf_seasonality | 2026-09-25 | -15.41% |
| Predicting Stock Returns Using Industry-Relative Firm Charac | kf_momentum | 2026-09-25 | -15.41% |
| Are Institutions Momentum Traders? · reproduction | kf_momentum | 2026-09-25 | -15.44% |
| Value and Size Effect: Now You See It, Now You Don’t · repro | kf_value | 2026-10-12 | -15.45% |
| Xs Momentum hold=10 q=0.9 stop=3 | xs_momentum | 2026-09-24 | -15.48% |
| Quality Roa hold=40 q=0.9 stop=3 | quality_roa | 2026-09-24 | -15.49% |
| The predictive power of investment and accruals · reproducti | kf_quality | 2026-10-08 | -15.50% |
| BREAKING INTO THE BLACKBOX: Trend Following, Stop Losses, an | kf_trend | 2026-09-25 | -15.50% |
| Leverage for the Long Run: A Systematic Approach to Managing | kf_trend | 2026-09-25 | -15.50% |
| Volatility Contraction hold=10 stop=3 zc=-1.5 | volatility_contraction | 2026-09-24 | -15.51% |
| Macd Cross hold=10 stop=2 | macd_cross | 2026-09-24 | -15.59% |
| macd_cross v2 (longer_hold) | macd_cross | 2026-09-24 | -15.59% |
| St Volume Shock hold=3 stop=2.5 | st_volume_shock | 2026-09-24 | -15.60% |
| Lab 08d0a4: ((rank(price_above_sma50) > 0.427 or pct_off_52w | lab_search | 2026-09-24 | -15.65% |
| Value and Size Puzzles: A Commented Survey · reproduction ·  | kf_value | 2026-10-05 | -15.67% |
| Lab 225c83: (((log_dollar_volume > 7.229 and chaikin_osc < - | lab_search | 2026-09-24 | -15.71% |
| An Anatomy of Calendar Effects · reproduction · exit 3.0 | kf_seasonality | 2026-10-14 | -15.73% |
| An Anatomy of Calendar Effects · reproduction · universe liq | kf_seasonality | 2026-10-14 | -15.73% |
| Lab 7a255d: (rsi_14 < 32.5959 and pct_off_52w_low > 0.7341) | lab_search | 2026-09-24 | -15.75% |
| Quality Roa hold=60 q=0.9 stop=5 | quality_roa | 2026-09-24 | -15.78% |
| Profitability hold=60 q=0.8 stop=5 | profitability | 2026-09-24 | -15.83% |
| Do Investors Under-React to ROE? · reproduction | kf_quality | 2026-09-25 | -15.85% |
| kf_momentum v1 | kf_momentum | 2026-09-24 | -15.88% |
| Lab 3df36f: (pct_change(sma_200, 10) < -0.063 or crosses_abo | lab_search | 2026-09-24 | -15.88% |
| kf_fundamental v1 | kf_fundamental | 2026-09-24 | -15.89% |
| Value and Size Puzzles: A Commented Survey · reproduction ·  | kf_value | 2026-10-05 | -15.91% |
| Lab eb97c7: ((rank(golden_cross) > 0.7 and atr_14 > 0.3523)  | lab_search | 2026-09-24 | -15.92% |
| An Anatomy of Calendar Effects · reproduction · stop -1.0 | kf_seasonality | 2026-10-14 | -15.99% |
| St Uptrend Pullback hold=3 q=0.05 stop=2.5 | st_uptrend_pullback | 2026-09-24 | -16.00% |
| kf_quality v1 | kf_quality | 2026-09-24 | -16.01% |
| cci_extreme · reproduction · stop 1.0 | kf_mean_reversion | 2026-10-01 | -16.02% |
| kf_quality v1 | kf_quality | 2026-09-24 | -16.03% |
| fundamental_price_momentum v1 | fundamental_price_momentum | 2026-09-22 | -16.09% |
| kf_reversal v2 (longer_hold) | kf_reversal | 2026-10-09 | -16.09% |
| St Reversal 5D hold=5 q=0.1 stop=2.5 | st_reversal_5d | 2026-09-24 | -16.09% |
| Fcf Quality q=0.8 | fcf_quality | 2026-09-24 | -16.11% |
| Quality Low Volatility q=0.8 | quality_low_volatility | 2026-09-24 | -16.11% |
| Roic Valuation q=0.8 | roic_valuation | 2026-09-24 | -16.11% |
| kf_liquidity v3 (trend_filter) | kf_liquidity | 2026-09-25 | -16.12% |
| Volatility Breakout hold=5 stop=2 vr=2 | volatility_breakout | 2026-09-24 | -16.16% |
| Quality Roa hold=60 q=0.8 stop=5 | quality_roa | 2026-09-24 | -16.17% |
| Decomposing the accrual premium: The evidence from two marke | kf_quality | 2026-10-07 | -16.20% |
| Stock Selection Strategy Based on Fundamental Factors · repr | kf_fundamental | 2026-09-25 | -16.23% |
| Stock Selection Strategy Based on Fundamental Factors · repr | kf_fundamental | 2026-09-25 | -16.23% |
| Stock Selection Strategy Based on Fundamental Factors · repr | kf_fundamental | 2026-09-25 | -16.23% |
| St Momentum 1D hold=1 q=0.9 stop=2 | st_momentum_1d | 2026-09-24 | -16.26% |
| st_momentum_1d v2 (longer_hold) | st_momentum_1d | 2026-09-24 | -16.27% |
| Lab f1c848: ((rank(price_above_sma50) > 0.438 or pct_off_52w | lab_search | 2026-09-24 | -16.31% |
| Lab 3722ff: ((rank(pct_off_52w_low) > 0.7 and price_above_sm | lab_search | 2026-09-24 | -16.32% |
| st_uptrend_pullback v2 (longer_hold) | st_uptrend_pullback | 2026-09-24 | -16.34% |
| Lab b7fcb0: (roc_10 < -10.9569 and pct_change(macd, 10) < ra | lab_search | 2026-09-24 | -16.40% |
| Roa effect within stocks · reproduction · stop -1.0 | kf_quality | 2026-09-25 | -16.41% |
| Value Momentum hold=20 q=0.8 stop=4 | value_momentum | 2026-09-24 | -16.46% |
| kf_seasonality v2 (longer_hold) | kf_seasonality | 2026-09-28 | -16.46% |
| Equity Returns at the Turn of the Month · reproduction | kf_seasonality | 2026-09-25 | -16.48% |
| St Momentum 1D hold=2 q=0.95 stop=2 | st_momentum_1d | 2026-09-24 | -16.50% |
| st_momentum_1d v2 (longer_hold) | st_momentum_1d | 2026-09-24 | -16.50% |
| Lab e4785f: ((rank(price_above_sma50) > 0.424 or pct_off_52w | lab_search | 2026-09-24 | -16.51% |
| williams_r_oversold · reproduction · stop 1.0 | kf_mean_reversion | 2026-10-02 | -16.52% |
| Optimal Trend-Following in a Markov Switching Model · reprod | kf_trend | 2026-10-02 | -16.59% |
| Lab 5dc066: (((log_dollar_volume > 7.229 and chaikin_osc < - | lab_search | 2026-09-24 | -16.63% |
| Macd Cross hold=10 stop=3 | macd_cross | 2026-09-24 | -16.65% |
| macd_cross v2 (longer_hold) | macd_cross | 2026-09-24 | -16.65% |
| Optimal trading with a trailing stop · reproduction · holdin | kf_other | 2026-09-25 | -16.66% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-10-14 | -16.67% |
| Quality Roa hold=60 q=0.9 stop=3 | quality_roa | 2026-09-24 | -16.70% |
| Value Momentum hold=20 q=0.8 stop=3 | value_momentum | 2026-09-24 | -16.71% |
| Lab 5ec095: not((not(cci_20 < 179.864) or pct_change(sma_200 | lab_search | 2026-09-24 | -16.72% |
| Lab 105c2c: (rsi_14 < 34.6622 and pct_off_52w_low > 0.5) | lab_search | 2026-09-24 | -16.76% |
| Profitability hold=40 q=0.8 stop=3 | profitability | 2026-09-24 | -16.77% |
| Connecting book rate of return to risk and return: the infor | kf_value | 2026-09-25 | -16.77% |
| Macd Cross hold=20 stop=2 | macd_cross | 2026-09-24 | -16.83% |
| macd_cross v2 (longer_hold) | macd_cross | 2026-09-24 | -16.83% |
| Lab 92e4d6: (not((crosses_above(price_above_sma200, macd_sig | lab_search | 2026-09-24 | -16.92% |
| Politician Buying buyers=1 hold=60 stop=3 | politician_buying | 2026-09-25 | -16.92% |
| An Anatomy of Calendar Effects · reproduction · holding_peri | kf_seasonality | 2026-10-14 | -16.97% |
| Lab 775598: pct_change(sma_200, 3) > 0.0232 | lab_search | 2026-09-24 | -16.97% |
| seasonality_12m v2 (longer_hold) | seasonality_12m | 2026-09-24 | -16.98% |
| Lab e1963e: ((rank(log_dollar_volume) > 0.7 and price_above_ | lab_search | 2026-09-24 | -17.04% |
| Decomposing Momentum Spread · reproduction · lookback 1.5 | kf_momentum | 2026-10-13 | -17.07% |
| Volatility Contraction hold=10 stop=2 zc=-1.5 | volatility_contraction | 2026-09-24 | -17.09% |
| An Anatomy of Calendar Effects · reproduction · stop 1.0 | kf_seasonality | 2026-10-14 | -17.10% |
| St Uptrend Pullback hold=5 q=0.1 stop=2.5 | st_uptrend_pullback | 2026-09-24 | -17.13% |
| Low Accruals hold=60 q=0.1 stop=3 | low_accruals | 2026-09-24 | -17.14% |
| An Anatomy of Calendar Effects · reproduction · universe lar | kf_seasonality | 2026-10-14 | -17.14% |
| Lab 7caea5: ((rank(log_dollar_volume) > 0.7 and pct_off_52w_ | lab_search | 2026-09-24 | -17.14% |
| Lab 37c34e: (not((crosses_above(price_above_sma200, macd_sig | lab_search | 2026-09-24 | -17.20% |
| Decomposing Momentum Spread · reproduction · stop 1.0 | kf_momentum | 2026-10-13 | -17.20% |
| Lab 7eb6cd: ((rank(rsi_14) > 0.7 or pct_off_52w_low > 0.5) a | lab_search | 2026-09-24 | -17.22% |
| cci_extreme · reproduction · stop -1.0 | kf_mean_reversion | 2026-10-01 | -17.23% |
| Lab 54ef0c: pct_change(sma_50, 3) < -0.0264 | lab_search | 2026-09-24 | -17.33% |
| Size and Momentum Profitability in International Stock Marke | kf_momentum | 2026-09-25 | -17.35% |
| Predicting Stock Returns Using Industry-Relative Firm Charac | kf_momentum | 2026-10-08 | -17.38% |
| Knowledge is Power: A Field Experiment in the Chinese and US | kf_fundamental | 2026-10-07 | -17.41% |
| The Enduring Effect of Time-Series Momentum on Stock Returns | kf_momentum | 2026-09-25 | -17.43% |
| Size Matters, if You Control Your Junk · reproduction · exit | kf_size | 2026-10-02 | -17.43% |
| Lab 8f1143: pct_change(sma_200, 3) > 0.0216 | lab_search | 2026-09-24 | -17.46% |
| Short-sellers, fundamental analysis and stock returns · repr | kf_fundamental | 2026-09-25 | -17.48% |
| Short-sellers, fundamental analysis and stock returns · repr | kf_fundamental | 2026-09-25 | -17.48% |
| Short-sellers, fundamental analysis and stock returns · repr | kf_fundamental | 2026-09-25 | -17.48% |
| Skewness, Individual Investor Preference, and the Cross-Sect | kf_reversal | 2026-10-13 | -17.50% |
| Lab 403de7: (rsi_14 < 33.7551 and pct_off_52w_low > 0.7037) | lab_search | 2026-09-24 | -17.52% |
| Leverage for the Long Run: A Systematic Approach to Managing | kf_trend | 2026-10-01 | -17.58% |
| Leverage for the Long Run: A Systematic Approach to Managing | kf_trend | 2026-10-01 | -17.58% |
| Leverage for the Long Run: A Systematic Approach to Managing | kf_trend | 2026-10-01 | -17.58% |
| kf_reversal v2 (longer_hold) | kf_reversal | 2026-10-14 | -17.70% |
| St Uptrend Pullback hold=3 q=0.1 stop=2.5 | st_uptrend_pullback | 2026-09-24 | -17.72% |
| Lab 47bf48: ((rank(log_dollar_volume) > 0.7 and pct_off_52w_ | lab_search | 2026-09-24 | -17.73% |
| Lab f99ecd: pct_change(sma_200, 3) > 0.0266 | lab_search | 2026-09-24 | -17.76% |
| Skewness, Individual Investor Preference, and the Cross-Sect | kf_reversal | 2026-09-25 | -17.77% |
| Quality Minus Junk · reproduction | kf_quality | 2026-09-25 | -17.78% |
| St Volume Shock hold=1 stop=2.5 | st_volume_shock | 2026-09-24 | -17.85% |
| Politician Buying buyers=1 hold=20 stop=3 | politician_buying | 2026-09-25 | -17.87% |
| kf_low_volatility v2 (longer_hold) | kf_low_volatility | 2026-09-29 | -17.88% |
| st_reversal_1d v3 (trend_filter) | st_reversal_1d | 2026-09-25 | -17.91% |
| St Volume Shock hold=2 stop=2.5 | st_volume_shock | 2026-09-24 | -17.95% |
| st_volume_shock v2 (longer_hold) | st_volume_shock | 2026-09-24 | -17.95% |
| Decomposing the accrual premium: The evidence from two marke | kf_quality | 2026-10-07 | -17.99% |
| Leverage for the Long Run: A Systematic Approach to Managing | kf_trend | 2026-10-01 | -18.05% |
| Lab c0528d: (((chaikin_osc < 7.229 and chaikin_osc < -955749 | lab_search | 2026-09-24 | -18.10% |
| Consistent momentum strategy · reproduction · stop -1.0 | kf_momentum | 2026-09-25 | -18.11% |
| Lab 08f84a: stoch_k < 14.2013 | lab_search | 2026-09-24 | -18.11% |
| Size Matters, if You Control Your Junk · reproduction · stop | kf_size | 2026-10-02 | -18.12% |
| Lab ef58ab: roc_10 < -9.0847 | lab_search | 2026-09-24 | -18.13% |
| What makes investors overreact in the short-run? · reproduct | kf_reversal | 2026-10-14 | -18.14% |
| An Anatomy of Calendar Effects · reproduction | kf_seasonality | 2026-09-25 | -18.15% |
| Lab 87d69e: (pct_change(sma_200, 20) < -0.1277 or sma_50 < p | lab_search | 2026-09-24 | -18.16% |
| Ts Momentum hold=40 slope=0.01 stop=2.5 | ts_momentum | 2026-09-24 | -18.17% |
| Low Accruals hold=40 q=0.1 stop=3 | low_accruals | 2026-09-24 | -18.20% |
| williams_r_oversold · reproduction | kf_mean_reversion | 2026-09-25 | -18.21% |
| Size Matters, if You Control Your Junk · reproduction · stop | kf_size | 2026-10-02 | -18.22% |
| Predicting Stock Returns Using Industry-Relative Firm Charac | kf_momentum | 2026-10-08 | -18.23% |
| Leverage for the Long Run: A Systematic Approach to Managing | kf_trend | 2026-10-01 | -18.24% |
| Rising 200 · Stop 2.6 | momentum | 2026-09-04 | -18.24% |
| Firm’s Cash Holdings and the Cross–Section of · reproduction | kf_fundamental | 2026-09-25 | -18.25% |
| Left-Tail Momentum: Underreaction to Bad News, Costly Arbitr | kf_reversal | 2026-10-13 | -18.25% |
| Profitability hold=60 q=0.8 stop=3 | profitability | 2026-09-24 | -18.29% |
| Macd Cross hold=20 stop=3 | macd_cross | 2026-09-24 | -18.31% |
| macd_cross v2 (longer_hold) | macd_cross | 2026-09-24 | -18.31% |
| st_reversal_1d v3 (trend_filter) | st_reversal_1d | 2026-09-25 | -18.31% |
| January Effect in Stocks · reproduction · holding_period 2.0 | kf_seasonality | 2026-09-25 | -18.42% |
| Lab e01601: ((rank(log_dollar_volume) > 0.7 and pct_off_52w_ | lab_search | 2026-09-24 | -18.43% |
| Lab 2cf2b9: ((rank(rsi_14) > 0.4238 and drawdown_200 > 0.326 | lab_search | 2026-09-24 | -18.44% |
| Macd Cross hold=20 stop=3 | macd_cross | 2026-09-25 | -18.45% |
| Optimal Trend-Following in a Markov Switching Model · reprod | kf_trend | 2026-10-02 | -18.46% |
| Company-Size Effect on the Polish Stock Market · reproductio | kf_size | 2026-09-25 | -18.48% |
| Ts Momentum hold=40 slope=0.01 stop=4 | ts_momentum | 2026-09-24 | -18.51% |
| What makes investors overreact in the short-run? · reproduct | kf_reversal | 2026-10-14 | -18.59% |
| mean_reversion_to_sma · reproduction · universe large_cap | kf_mean_reversion | 2026-10-05 | -18.70% |
| What makes investors overreact in the short-run? · reproduct | kf_reversal | 2026-10-14 | -18.71% |
| Decile-Based Quantitative Portfolio Strategies from SEC Fund | kf_hybrid | 2026-09-30 | -18.72% |
| Lab 308218: ((rank(pct_off_52w_low) > 0.7 and price_above_sm | lab_search | 2026-09-24 | -18.83% |
| Hot Potatoes: Underpricing of Stocks following Extreme Negat | kf_reversal | 2026-09-25 | -18.85% |
| Momentum 9 1 q=0.8 stop=4 · stop 6x ATR | momentum_9_1_stop6x | 2026-10-20 | -18.87% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-09-29 | -18.88% |
| What makes investors overreact in the short-run? · reproduct | kf_reversal | 2026-10-14 | -18.95% |
| williams_r_oversold · reproduction · holding_period 2.0 | kf_mean_reversion | 2026-10-02 | -18.98% |
| Acceleration Strategies · reproduction | kf_momentum | 2026-09-25 | -19.00% |
| Small Cap q=0.2 | small_cap | 2026-09-24 | -19.03% |
| Can Book-to-Market, Size and Momentum Be Risk Factors That P | kf_factor | 2026-09-25 | -19.03% |
| williams_r_oversold · reproduction · exit 3.0 | kf_mean_reversion | 2026-10-02 | -19.03% |
| williams_r_oversold · reproduction · universe liquid | kf_mean_reversion | 2026-10-02 | -19.03% |
| Lab 900674: pct_change(sma_200, 3) > 0.024 | lab_search | 2026-09-24 | -19.11% |
| value_quality_momentum v1 | value_quality_momentum | 2026-09-22 | -19.11% |
| st_reversal_1d v2 (longer_hold) | st_reversal_1d | 2026-09-24 | -19.13% |
| Ts Momentum hold=40 slope=0.02 stop=4 | ts_momentum | 2026-09-24 | -19.17% |
| Seasonality 12M q=0.9 stop=3 | seasonality_12m | 2026-09-24 | -19.26% |
| Frog in the Pan: Continuous Information and Momentum · repro | kf_momentum | 2026-09-25 | -19.31% |
| What makes investors overreact in the short-run? · reproduct | kf_reversal | 2026-10-14 | -19.32% |
| What makes investors overreact in the short-run? · reproduct | kf_reversal | 2026-10-14 | -19.32% |
| Leverage for the Long Run: A Systematic Approach to Managing | kf_trend | 2026-10-01 | -19.32% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-10-13 | -19.34% |
| Seasonality 12M q=0.9 stop=4 | seasonality_12m | 2026-09-24 | -19.36% |
| st_uptrend_pullback v3 (trend_filter) | st_uptrend_pullback | 2026-09-25 | -19.40% |
| Value and Size Puzzles: A Commented Survey · reproduction ·  | kf_value | 2026-10-05 | -19.42% |
| kf_factor v2 (longer_hold) | kf_factor | 2026-09-25 | -19.47% |
| Lab 776276: (dollar_volume_20 > 1.69446e+07 and (crosses_bel | lab_search | 2026-09-24 | -19.51% |
| Lab 988e3c: (pct_change(sma_200, 20) < -0.1277 or crosses_ab | lab_search | 2026-09-24 | -19.52% |
| Lab 0eb4fe: chaikin_osc < -1.3828e+06 | lab_search | 2026-09-24 | -19.53% |
| Lab 9a5e9b: not((crosses_above(rank(willr_14), 0.805) or (cr | lab_search | 2026-09-24 | -19.54% |
| Stock Selection Strategy Based on Fundamental Factors · repr | kf_fundamental | 2026-09-25 | -19.61% |
| Short-sellers, fundamental analysis and stock returns · repr | kf_fundamental | 2026-09-25 | -19.61% |
| Lab a8935a: (roc_10 < -10.9569 or crosses_above(pct_change(m | lab_search | 2026-09-24 | -19.63% |
| Rising 50 | momentum | 2026-09-04 | -19.63% |
| Momentum 12 1 q=0.8 stop=4 | momentum_12_1 | 2026-09-24 | -19.69% |
| What makes investors overreact in the short-run? · reproduct | kf_reversal | 2026-10-14 | -19.79% |
| kf_trend v2 (longer_hold) | kf_trend | 2026-10-12 | -19.84% |
| Abnormal Returns with Momentum/Contrarian Strategies Using E | kf_reversal | 2026-09-28 | -19.86% |
| Lab c887db: ((rank(pct_off_52w_low) > 0.7 and price_above_sm | lab_search | 2026-09-24 | -19.88% |
| st_uptrend_pullback v2 (longer_hold) | st_uptrend_pullback | 2026-09-24 | -19.93% |
| mean_reversion_to_sma · reproduction | kf_mean_reversion | 2026-09-25 | -19.93% |
| Consistent momentum strategy · reproduction · exit 3.0 | kf_momentum | 2026-09-25 | -20.03% |
| Consistent momentum strategy · reproduction · holding_period | kf_momentum | 2026-09-25 | -20.03% |
| Consistent momentum strategy · reproduction · holding_period | kf_momentum | 2026-09-25 | -20.03% |
| Consistent momentum strategy · reproduction · universe liqui | kf_momentum | 2026-09-25 | -20.03% |
| Hot Potatoes: Underpricing of Stocks following Extreme Negat | kf_reversal | 2026-09-25 | -20.05% |
| Consistent momentum strategy · reproduction · universe large | kf_momentum | 2026-09-25 | -20.07% |
| Turn of the month in equity indexes · reproduction | kf_seasonality | 2026-09-25 | -20.15% |
| Capm Alpha q=0.8 | capm_alpha | 2026-09-24 | -20.22% |
| Capm Alpha q=0.8 | capm_alpha | 2026-09-24 | -20.22% |
| Decomposing Momentum Spread · reproduction | kf_momentum | 2026-09-25 | -20.22% |
| Return-based Investment Strategies in the New Zealand Stock  | kf_momentum | 2026-09-25 | -20.22% |
| Value and Size Effect: Now You See It, Now You Don’t · repro | kf_value | 2026-10-12 | -20.25% |
| Lab f7613f: pct_change(sma_200, 3) > 0.0257 | lab_search | 2026-09-24 | -20.26% |
| Lab b6250d: (not(not(chaikin_osc < -2.07956e+06)) and (cross | lab_search | 2026-09-24 | -20.30% |
| January Effect in Stocks · reproduction · stop 1.0 | kf_seasonality | 2026-09-25 | -20.44% |
| momentum_12_1 v2 (longer_hold) | momentum_12_1 | 2026-09-24 | -20.44% |
| Stock Selection Strategy Based on Fundamental Factors · repr | kf_fundamental | 2026-09-25 | -20.48% |
| st_uptrend_pullback v2 (longer_hold) | st_uptrend_pullback | 2026-09-24 | -20.50% |
| Combining Momentum Effect with Volume · reproduction | kf_momentum | 2026-09-25 | -20.51% |
| Abnormal Returns with Momentum/Contrarian Strategies Using E | kf_reversal | 2026-09-28 | -20.55% |
| January Effect in Stocks · reproduction · exit 3.0 | kf_seasonality | 2026-09-25 | -20.56% |
| The Global Relation Between Financial Distress and Equity Re | kf_factor | 2026-10-07 | -20.60% |
| Skewness, Individual Investor Preference, and the Cross-Sect | kf_reversal | 2026-10-13 | -20.73% |
| Lab 5c6786: (not(not(chaikin_osc < -2.07956e+06)) and (cross | lab_search | 2026-09-24 | -20.74% |
| ROA Effect within Stocks · reproduction | kf_quality | 2026-09-25 | -20.78% |
| Abnormal Returns with Momentum/Contrarian Strategies Using E | kf_reversal | 2026-09-25 | -20.88% |
| Abnormal Returns with Momentum/Contrarian Strategies Using E | kf_reversal | 2026-09-28 | -20.88% |
| Abnormal Returns with Momentum/Contrarian Strategies Using E | kf_reversal | 2026-09-28 | -20.88% |
| Abnormal Returns with Momentum/Contrarian Strategies Using E | kf_reversal | 2026-09-28 | -20.88% |
| Abnormal Returns with Momentum/Contrarian Strategies Using E | kf_reversal | 2026-09-28 | -20.88% |
| Ts Momentum hold=20 slope=0.02 stop=4 | ts_momentum | 2026-09-24 | -20.98% |
| st_momentum_1d v3 (trend_filter) | st_momentum_1d | 2026-09-24 | -21.02% |
| Seasonality 12M q=0.95 stop=3 | seasonality_12m | 2026-09-24 | -21.04% |
| St Reversal 5D hold=5 q=0.05 stop=2.5 | st_reversal_5d | 2026-09-24 | -21.06% |
| kf_fundamental v1 | kf_fundamental | 2026-09-24 | -21.13% |
| Persistency of the Momentum Effect · reproduction | kf_momentum | 2026-09-25 | -21.13% |
| Lab 82a944: (((log_dollar_volume < 8.2105 and chaikin_osc <  | lab_search | 2026-09-24 | -21.16% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-10-12 | -21.23% |
| cross_sectional_momentum · reproduction | kf_momentum | 2026-09-25 | -21.39% |
| Abnormal Returns with Momentum/Contrarian Strategies Using E | kf_reversal | 2026-09-28 | -21.40% |
| Turn of the Month in Equity Indexes · reproduction | kf_seasonality | 2026-09-25 | -21.42% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-10-12 | -21.42% |
| Does Probability Weighting Drive Skewness Preferences? · rep | kf_reversal | 2026-10-12 | -21.49% |
| Short Term Reversal · reproduction | kf_reversal | 2026-09-25 | -21.57% |
| st_reversal_5d v2 (longer_hold) | st_reversal_5d | 2026-09-24 | -21.57% |
| What makes investors overreact in the short-run? · reproduct | kf_reversal | 2026-10-14 | -21.70% |
| Lab 5924db: (((chaikin_osc < 7.229 and chaikin_osc < -955749 | lab_search | 2026-09-24 | -21.79% |
| What's the Best Way to Trade Using the January Barometer? ·  | kf_seasonality | 2026-09-30 | -21.79% |
| January Effect in Stocks · reproduction · stop -1.0 | kf_seasonality | 2026-09-25 | -21.84% |
| mean_reversion_to_sma · reproduction · stop -1.0 | kf_mean_reversion | 2026-10-05 | -21.85% |
| Value and Size Effect: Now You See It, Now You Don’t · repro | kf_value | 2026-10-12 | -21.85% |
| Value and Size Effect: Now You See It, Now You Don’t · repro | kf_value | 2026-10-12 | -21.85% |
| Size Matters, if You Control Your Junk · reproduction · hold | kf_size | 2026-10-02 | -21.87% |
| Decile-Based Quantitative Portfolio Strategies from SEC Fund | kf_hybrid | 2026-09-25 | -21.87% |
| st_reversal_1d v2 (longer_hold) | st_reversal_1d | 2026-09-24 | -21.88% |
| mean_reversion_to_sma · reproduction · holding_period 0.5 | kf_mean_reversion | 2026-10-05 | -21.88% |
| mean_reversion_to_sma · reproduction · stop 1.0 | kf_mean_reversion | 2026-10-05 | -21.88% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-09-28 | -21.92% |
| Hot Potatoes: Underpricing of Stocks following Extreme Negat | kf_reversal | 2026-09-25 | -21.96% |
| Hot Potatoes: Underpricing of Stocks following Extreme Negat | kf_reversal | 2026-09-25 | -21.96% |
| Value and Size Puzzles: A Commented Survey · reproduction ·  | kf_value | 2026-10-05 | -21.99% |
| Lab b71720: not((rank(bb_pct) > 0.805 or (crosses_below(cci_ | lab_search | 2026-09-24 | -22.05% |
| Abnormal Returns with Momentum/Contrarian Strategies Using E | kf_reversal | 2026-09-28 | -22.06% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-09-25 | -22.07% |
| momentum_12_1 v2 (longer_hold) | momentum_12_1 | 2026-09-24 | -22.09% |
| Momentum Effect in REITs · reproduction | kf_momentum | 2026-09-25 | -22.11% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-09-25 | -22.11% |
| International Momentum Strategies · reproduction | kf_momentum | 2026-09-25 | -22.12% |
| Momentum Effect in Stocks in Small Portfolios · reproduction | kf_momentum | 2026-09-25 | -22.12% |
| Momentum · reproduction | kf_momentum | 2026-09-25 | -22.12% |
| Lab d837e1: (((cci_20 < 7.229 and chaikin_osc < -955749) and | lab_search | 2026-09-24 | -22.16% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-10-08 | -22.19% |
| January Effect in Stocks · reproduction · holding_period 0.5 | kf_seasonality | 2026-09-25 | -22.25% |
| st_reversal_1d v2 (longer_hold) | st_reversal_1d | 2026-09-24 | -22.28% |
| kf_seasonality v1 | kf_seasonality | 2026-09-24 | -22.30% |
| Stock Price Anchoring · reproduction · exit 3.0 | kf_reversal | 2026-09-30 | -22.32% |
| Stock Price Anchoring · reproduction · holding_period 0.5 | kf_reversal | 2026-09-30 | -22.32% |
| Stock Price Anchoring · reproduction · universe liquid | kf_reversal | 2026-09-30 | -22.32% |
| Abnormal Returns with Momentum/Contrarian Strategies Using E | kf_reversal | 2026-09-28 | -22.43% |
| Household wealth and portfolio choice when tail events are s | kf_regime | 2026-09-25 | -22.45% |
| kf_regime v2 (longer_hold) | kf_regime | 2026-09-25 | -22.45% |
| Sector momentum rotational system · reproduction | kf_momentum | 2026-09-25 | -22.45% |
| Contraction Options: Implications for the Profitability-Retu | kf_momentum | 2026-09-25 | -22.60% |
| Company-Size Effect on the Polish Stock Market · reproductio | kf_size | 2026-09-25 | -22.62% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-10-09 | -22.78% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-10-09 | -22.78% |
| Dissecting Anomalies · reproduction · holding_period 0.5 | kf_factor | 2026-09-29 | -22.81% |
| The Role of Beta and Size in the Cross-Section of European S | kf_size | 2026-09-25 | -22.88% |
| Consistent momentum strategy · reproduction · lookback 1.5 | kf_momentum | 2026-09-25 | -23.00% |
| Momentum and Style Rotation Effect · reproduction | kf_momentum | 2026-09-25 | -23.06% |
| Value and Size Puzzles: A Commented Survey · reproduction | kf_value | 2026-09-25 | -23.06% |
| momentum_9_1 v1 | momentum_9_1 | 2026-09-24 | -23.11% |
| momentum_12_1 v2 (longer_hold) | momentum_12_1 | 2026-09-24 | -23.13% |
| st_reversal_5d v3 (trend_filter) | st_reversal_5d | 2026-09-25 | -23.18% |
| Ts Momentum hold=40 slope=0.02 stop=2.5 | ts_momentum | 2026-09-24 | -23.23% |
| ts_momentum v2 (longer_hold) | ts_momentum | 2026-09-24 | -23.23% |
| Decile-Based Quantitative Portfolio Strategies from SEC Fund | kf_hybrid | 2026-09-30 | -23.24% |
| Decile-Based Quantitative Portfolio Strategies from SEC Fund | kf_hybrid | 2026-09-30 | -23.29% |
| Lab 835874: ((rank(pct_off_52w_low) > 0.7 and price_above_sm | lab_search | 2026-09-24 | -23.38% |
| St Momentum 1D hold=1 q=0.95 stop=2 | st_momentum_1d | 2026-09-24 | -23.41% |
| st_reversal_5d v2 (longer_hold) | st_reversal_5d | 2026-09-24 | -23.42% |
| The Global Relation Between Financial Distress and Equity Re | kf_factor | 2026-10-07 | -23.43% |
| seasonality_12m v2 (longer_hold) | seasonality_12m | 2026-09-24 | -23.44% |
| Does Probability Weighting Drive Skewness Preferences? · rep | kf_reversal | 2026-10-12 | -23.45% |
| Does Probability Weighting Drive Skewness Preferences? · rep | kf_reversal | 2026-10-12 | -23.46% |
| Does Probability Weighting Drive Skewness Preferences? · rep | kf_reversal | 2026-10-12 | -23.46% |
| Liquidity Effect in Stocks · reproduction | kf_liquidity | 2026-09-25 | -23.46% |
| kf_liquidity v2 (longer_hold) | kf_liquidity | 2026-09-25 | -23.46% |
| Lab 991aae: (rsi_14 < 34.6622 and pct_off_52w_low > 0.7108) | lab_search | 2026-09-24 | -23.51% |
| Does Probability Weighting Drive Skewness Preferences? · rep | kf_reversal | 2026-10-12 | -23.54% |
| st_reversal_5d v2 (longer_hold) | st_reversal_5d | 2026-09-24 | -23.55% |
| momentum_12_1 v2 (longer_hold) | momentum_12_1 | 2026-09-24 | -23.58% |
| Lab 50237e: pct_change(sma_200, 3) > 0.0199 | lab_search | 2026-09-24 | -23.58% |
| Seasonality 12M q=0.95 stop=4 | seasonality_12m | 2026-09-24 | -23.62% |
| Momentum factor effect in stocks · reproduction | kf_momentum | 2026-09-25 | -23.66% |
| Size Matters, if You Control Your Junk · reproduction | kf_size | 2026-09-25 | -23.82% |
| st_uptrend_pullback v2 (longer_hold) | st_uptrend_pullback | 2026-09-24 | -23.84% |
| Dissecting Anomalies · reproduction · lookback 0.5 | kf_factor | 2026-09-29 | -23.85% |
| What makes investors overreact in the short-run? · reproduct | kf_reversal | 2026-10-14 | -23.86% |
| Company-Size Effect on the Polish Stock Market · reproductio | kf_size | 2026-09-25 | -23.87% |
| Company-Size Effect on the Polish Stock Market · reproductio | kf_size | 2026-09-25 | -23.87% |
| Momentum 12 1 q=0.8 stop=3 | momentum_12_1 | 2026-09-24 | -23.91% |
| Can Book-to-Market, Size and Momentum Be Risk Factors That P | kf_factor | 2026-09-25 | -24.00% |
| Can Book-to-Market, Size and Momentum Be Risk Factors That P | kf_factor | 2026-09-25 | -24.00% |
| Can Book-to-Market, Size and Momentum Be Risk Factors That P | kf_factor | 2026-09-25 | -24.00% |
| Value and Size Effect: Now You See It, Now You Don’t · repro | kf_value | 2026-09-25 | -24.00% |
| Hot Potatoes: Underpricing of Stocks following Extreme Negat | kf_reversal | 2026-09-25 | -24.01% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-10-07 | -24.09% |
| Reversal of 3-Day Losers and Continuation of 3-Day Winners o | kf_reversal | 2026-09-25 | -24.10% |
| Consistent momentum strategy · reproduction · stop 1.0 | kf_momentum | 2026-09-25 | -24.12% |
| kf_fundamental v1 | kf_fundamental | 2026-09-24 | -24.14% |
| Crash Buyer 20d a | crash | 2026-09-04 | -24.24% |
| mean_reversion_to_sma · reproduction · exit 3.0 | kf_mean_reversion | 2026-10-05 | -24.25% |
| mean_reversion_to_sma · reproduction · universe liquid | kf_mean_reversion | 2026-10-05 | -24.25% |
| Ts Momentum hold=20 slope=0.02 stop=2.5 | ts_momentum | 2026-09-24 | -24.40% |
| Stock Price Anchoring · reproduction · stop -1.0 | kf_reversal | 2026-09-30 | -24.41% |
| kf_size v2 (longer_hold) | kf_size | 2026-09-25 | -24.47% |
| Asset Class Momentum · reproduction | kf_momentum | 2026-09-25 | -24.49% |
| Does Probability Weighting Drive Skewness Preferences? · rep | kf_reversal | 2026-10-12 | -24.57% |
| Decile-Based Quantitative Portfolio Strategies from SEC Fund | kf_hybrid | 2026-09-30 | -24.62% |
| Decile-Based Quantitative Portfolio Strategies from SEC Fund | kf_hybrid | 2026-09-30 | -24.62% |
| Decile-Based Quantitative Portfolio Strategies from SEC Fund | kf_hybrid | 2026-09-30 | -24.62% |
| What's the Best Way to Trade Using the January Barometer? ·  | kf_seasonality | 2026-09-25 | -24.65% |
| Does Probability Weighting Drive Skewness Preferences? · rep | kf_reversal | 2026-09-25 | -24.65% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-10-14 | -24.68% |
| st_reversal_1d v3 (trend_filter) | st_reversal_1d | 2026-09-25 | -24.68% |
| mean_reversion_to_sma · reproduction · holding_period 2.0 | kf_mean_reversion | 2026-10-05 | -24.80% |
| What's the Best Way to Trade Using the January Barometer? ·  | kf_seasonality | 2026-09-30 | -24.86% |
| seasonality_12m v2 (longer_hold) | seasonality_12m | 2026-09-24 | -24.90% |
| Hot Potatoes: Underpricing of Stocks following Extreme Negat | kf_reversal | 2026-09-25 | -24.94% |
| Stock Price Anchoring · reproduction · stop 1.0 | kf_reversal | 2026-09-30 | -25.06% |
| st_reversal_1d v3 (trend_filter) | st_reversal_1d | 2026-09-25 | -25.12% |
| Stock Selection Strategy Based on Fundamental Factors · repr | kf_fundamental | 2026-09-25 | -25.13% |
| Dissecting Anomalies · reproduction · stop 1.0 | kf_factor | 2026-09-29 | -25.13% |
| St Reversal 5D hold=2 q=0.05 stop=2.5 | st_reversal_5d | 2026-09-24 | -25.16% |
| Profitability Anomaly and Aggregate Volatility Risk · reprod | kf_quality | 2026-09-25 | -25.18% |
| Cross-Sectional and Time-Series Momentum Returns and Market  | kf_momentum | 2026-09-25 | -25.19% |
| Momentum Effect in Stocks · reproduction | kf_momentum | 2026-09-25 | -25.19% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-10-06 | -25.20% |
| Can Book-to-Market, Size and Momentum Be Risk Factors That P | kf_factor | 2026-09-25 | -25.26% |
| Lab f58102: pct_change(sma_200, 3) > 0.0266 | lab_search | 2026-09-24 | -25.45% |
| st_reversal_1d v2 (longer_hold) | st_reversal_1d | 2026-09-24 | -25.52% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-10-07 | -25.60% |
| A Structural Model of Short-term Reversals · reproduction | kf_reversal | 2026-09-25 | -25.66% |
| Lab 3b4fb8: pct_change(sma_200, 3) > 0.0221 | lab_search | 2026-09-24 | -25.66% |
| kf_reversal v2 (longer_hold) | kf_reversal | 2026-09-25 | -25.71% |
| momentum_9_1 v1 | momentum_9_1 | 2026-09-24 | -25.92% |
| What's the Best Way to Trade Using the January Barometer? ·  | kf_seasonality | 2026-09-30 | -26.05% |
| What's the Best Way to Trade Using the January Barometer? ·  | kf_seasonality | 2026-09-30 | -26.05% |
| Does Probability Weighting Drive Skewness Preferences? · rep | kf_reversal | 2026-10-12 | -26.06% |
| St Reversal 5D hold=3 q=0.05 stop=2.5 | st_reversal_5d | 2026-09-24 | -26.06% |
| Predicting Equity Returns in Emerging Markets · reproduction | kf_momentum | 2026-09-25 | -26.07% |
| kf_reversal v2 (longer_hold) | kf_reversal | 2026-10-09 | -26.11% |
| Lab d10765: not((not(cci_20 < 179.864) or pct_change(sma_200 | lab_search | 2026-09-24 | -26.16% |
| Crash Buyer 5d | crash | 2026-09-04 | -26.20% |
| The Global Relation Between Financial Distress and Equity Re | kf_factor | 2026-10-07 | -26.20% |
| The Global Relation Between Financial Distress and Equity Re | kf_factor | 2026-10-07 | -26.20% |
| st_reversal_5d v2 (longer_hold) | st_reversal_5d | 2026-09-24 | -26.25% |
| st_uptrend_pullback v3 (trend_filter) | st_uptrend_pullback | 2026-09-25 | -26.28% |
| ts_momentum v1 | ts_momentum | 2026-09-23 | -26.29% |
| growth_valuation v1 | growth_valuation | 2026-09-22 | -26.41% |
| growth_valuation v1 | growth_valuation | 2026-09-22 | -26.41% |
| Decile-Based Quantitative Portfolio Strategies from SEC Fund | kf_hybrid | 2026-09-30 | -26.41% |
| kf_reversal v2 (longer_hold) | kf_reversal | 2026-09-28 | -26.41% |
| Stock Price Anchoring · reproduction | kf_reversal | 2026-09-25 | -26.42% |
| Lab 2e23fe: (dollar_volume_20 > 1.69446e+07 and (crosses_bel | lab_search | 2026-09-24 | -26.47% |
| The Global Relation Between Financial Distress and Equity Re | kf_factor | 2026-10-07 | -26.54% |
| Taming Momentum Crashes: A Simple Stop-Loss Strategy · repro | kf_momentum | 2026-09-25 | -26.63% |
| Dissecting Anomalies · reproduction · exit 3.0 | kf_factor | 2026-09-29 | -26.71% |
| Dissecting Anomalies · reproduction · universe liquid | kf_factor | 2026-09-29 | -26.71% |
| Hot Potatoes: Underpricing of Stocks following Extreme Negat | kf_reversal | 2026-09-25 | -26.72% |
| Lab de24f6: pct_change(sma_200, 3) > 0.0221 | lab_search | 2026-09-24 | -26.81% |
| Momentum is Really Short-term Momentum · reproduction | kf_momentum | 2026-09-25 | -26.88% |
| The Global Relation Between Financial Distress and Equity Re | kf_factor | 2026-10-07 | -27.06% |
| Lab d10844: (((chaikin_osc < 7.229 and chaikin_osc < -955749 | lab_search | 2026-09-24 | -27.06% |
| The Global Relation Between Financial Distress and Equity Re | kf_factor | 2026-10-07 | -27.17% |
| st_reversal_5d v2 (longer_hold) | st_reversal_5d | 2026-09-24 | -27.23% |
| St Reversal 5D hold=3 q=0.1 stop=2.5 | st_reversal_5d | 2026-09-24 | -27.31% |
| Dissecting Anomalies · reproduction · holding_period 2.0 | kf_factor | 2026-09-29 | -27.54% |
| Dissecting Anomalies · reproduction · universe large_cap | kf_factor | 2026-09-29 | -27.64% |
| Momentum 12 1 q=0.9 stop=3 | momentum_12_1 | 2026-09-24 | -27.71% |
| Dissecting Anomalies · reproduction · stop -1.0 | kf_factor | 2026-09-29 | -27.77% |
| Momentum 12 1 q=0.9 stop=4 | momentum_12_1 | 2026-09-24 | -27.86% |
| value_quality v1 | value_quality | 2026-09-22 | -28.03% |
| Lab 2309cc: ((rank(pct_off_52w_low) > 0.7 and price_above_sm | lab_search | 2026-09-24 | -28.06% |
| st_reversal_1d v3 (trend_filter) | st_reversal_1d | 2026-09-25 | -28.12% |
| Crash Buyer 20d c | crash | 2026-09-04 | -28.13% |
| Lab 2d1483: (((close < 11.2649 and chaikin_osc < -955749) an | lab_search | 2026-09-24 | -28.18% |
| St Uptrend Pullback hold=2 q=0.05 stop=2.5 | st_uptrend_pullback | 2026-09-24 | -28.23% |
| kf_momentum v2 (longer_hold) | kf_momentum | 2026-10-06 | -28.46% |
| St Reversal 1D hold=1 q=0.1 stop=2 | st_reversal_1d | 2026-09-24 | -28.50% |
| St Reversal 1D hold=1 q=0.05 stop=2 | st_reversal_1d | 2026-09-24 | -28.56% |
| St Uptrend Pullback hold=5 q=0.05 stop=2.5 | st_uptrend_pullback | 2026-09-24 | -28.61% |
| Lab 4d6645: pct_change(sma_200, 3) > 0.0199 | lab_search | 2026-09-24 | -28.75% |
| Asymmetric Momentum Effects Under Uncertainty · reproduction | kf_momentum | 2026-09-25 | -28.79% |
| Can exchange traded funds be used to exploit  country and in | kf_momentum | 2026-09-25 | -28.79% |
| Cross-Sectional and Time-Series Momentum Returns: Are Islami | kf_momentum | 2026-09-25 | -28.79% |
| Momentum factor and style rotation effect · reproduction | kf_momentum | 2026-09-25 | -28.79% |
| The Seasonality of Momentum: Analysis of Tradability · repro | kf_seasonality | 2026-09-25 | -28.79% |
| Two Centuries of Price Return Momentum · reproduction | kf_momentum | 2026-09-25 | -28.79% |
| Short-Term Reversal Strategy in Stocks · reproduction | kf_reversal | 2026-09-25 | -28.97% |
| momentum_9_1 v1 | momentum_9_1 | 2026-09-24 | -29.08% |
| St Reversal 5D hold=2 q=0.1 stop=2.5 | st_reversal_5d | 2026-09-24 | -29.09% |
| momentum_9_1 v1 | momentum_9_1 | 2026-09-24 | -29.20% |
| Dissecting Anomalies · reproduction | kf_factor | 2026-09-25 | -29.25% |
| Lab da7e5b: pct_change(sma_200, 3) > 0.0234 | lab_search | 2026-09-24 | -29.39% |
| St Uptrend Pullback hold=2 q=0.1 stop=2.5 | st_uptrend_pullback | 2026-09-24 | -29.94% |
| 12 month cycle in cross section of stocks returns · reproduc | kf_seasonality | 2026-09-25 | -29.99% |
| kf_seasonality v2 (longer_hold) | kf_seasonality | 2026-09-25 | -29.99% |
| What's the Best Way to Trade Using the January Barometer? ·  | kf_seasonality | 2026-09-30 | -30.45% |
| kf_reversal v2 (longer_hold) | kf_reversal | 2026-09-25 | -30.53% |
| What's the Best Way to Trade Using the January Barometer? ·  | kf_seasonality | 2026-09-30 | -30.59% |
| What's the Best Way to Trade Using the January Barometer? ·  | kf_seasonality | 2026-09-30 | -30.59% |
| What's the Best Way to Trade Using the January Barometer? ·  | kf_seasonality | 2026-09-30 | -30.59% |
| What's the Best Way to Trade Using the January Barometer? ·  | kf_seasonality | 2026-09-30 | -30.59% |
| St Reversal 1D hold=2 q=0.1 stop=2 | st_reversal_1d | 2026-09-24 | -30.64% |
| st_reversal_1d v2 (longer_hold) | st_reversal_1d | 2026-09-24 | -30.64% |
| st_uptrend_pullback v3 (trend_filter) | st_uptrend_pullback | 2026-09-25 | -30.86% |
| Maximizing Momentum with Double-Sorting · reproduction | kf_momentum | 2026-09-25 | -30.97% |
| The Global Relation Between Financial Distress and Equity Re | kf_factor | 2026-09-25 | -31.65% |
| kf_size v1 | kf_size | 2026-09-24 | -32.81% |
| Lab 3782ba: (pct_change(sma_200, 10) < -0.1774 or sma_50 < p | lab_search | 2026-09-24 | -33.37% |
| St Reversal 1D hold=3 q=0.1 stop=2 | st_reversal_1d | 2026-09-24 | -33.50% |
| St Reversal 1D hold=2 q=0.05 stop=2 | st_reversal_1d | 2026-09-24 | -33.57% |
| st_reversal_1d v2 (longer_hold) | st_reversal_1d | 2026-09-24 | -33.57% |
| ts_momentum v1 | ts_momentum | 2026-09-23 | -34.15% |
| st_reversal_5d v3 (trend_filter) | st_reversal_5d | 2026-09-25 | -34.43% |
| Lab 19d6fe: (pct_change(sma_200, 20) < -0.1941 or crosses_ab | lab_search | 2026-09-24 | -34.45% |
| St Reversal 1D hold=3 q=0.05 stop=2 | st_reversal_1d | 2026-09-24 | -36.32% |
| Lab 9f4f01: (((close < 7.229 and chaikin_osc < -955749) and  | lab_search | 2026-09-24 | -36.94% |
| Lab 48a282: (pct_change(sma_200, 10) < -0.0964 or crosses_ab | lab_search | 2026-09-24 | -37.68% |
| Lab 2ac5ef: (pct_change(sma_200, 10) < -0.0693 or crosses_ab | lab_search | 2026-09-24 | -37.98% |
| Lab 72cb92: (pct_change(sma_200, 20) < -0.1271 or crosses_be | lab_search | 2026-09-24 | -40.23% |
| Lab fbb335: (pct_change(sma_200, 10) < -0.07 or crosses_abov | lab_search | 2026-09-24 | -41.20% |
| Lab 8f544b: (pct_change(sma_200, 20) < -0.1164 or crosses_ab | lab_search | 2026-09-24 | -42.56% |
| Crash Buyer 10d | crash | 2026-09-04 | -42.61% |
| Lab 7347e3: (pct_change(sma_200, 10) < -0.0594 or sma_50 < p | lab_search | 2026-09-24 | -46.85% |
| Lab adf2bc: (pct_change(sma_200, 20) < -0.2732 or crosses_ab | lab_search | 2026-09-24 | -56.55% |
| XGBoost Classifier | model | 2026-09-04 | -60.59% |

**Stalled and excluded from the count** (last marked 2026-11-30, others 2026-12-04): Deep Value screen, Quality Value screen

518 of 2955 are up. **These records are days old, not years.**
A fourteen-day return is not evidence of an edge; it is the beginning of
the only measurement here with no survivorship bias and no look-ahead.

## Which apparent findings were invalidated, and why

| Finding | Why it was withdrawn |
|---|---|
| 97.9% win rate over 47 trades | shuffled train/test split over time-ordered rows |
| 66 validation survivors | market-wide null paid them for buying cheap stocks |
| 71% of Lab profit | tradeability floors were pricing exits, not just entries |
| +0.43%/trade classifier edge | close fills; gross is negative at next-open |
| momentum+pullback convergence | 231 of 455 survivors inherited a seed's constant |
| 4 searches' worth of results | each found its answer in the scoreboard, not the market |

## What evidence would be required to promote a strategy

Not yet formalised — Phase 7 defines the promotion policy. On the
evidence above, the minimum would have to include:

1. A pre-registered hypothesis, locked before the test ran.
2. Classification as INDEPENDENT by `ancestry.py` — not seed-descended.
3. Performance clearing the noise bar of ~5.3 SE, not merely positive.
4. Forward months, not days, with the strategy frozen on entry.
5. A matched-universe null, not SPY alone.
6. Costs charged inside the measurement.
7. Survivorship exposure stated for the period tested.

**No strategy in this system currently meets any of these except the last.**