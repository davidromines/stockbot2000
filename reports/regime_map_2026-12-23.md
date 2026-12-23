# regime_map_v1: strategy results by market regime (2006-2016 and 2017-2026 must agree)

Mean net return per trade entered in each regime vs outside it; a preference needs a same-sign difference with date-clustered |t| >= 2 in both halves.

| strategy | group | trades | favor | avoid |
|---|---|---:|---|---|
| fx_bollinger_reversion_9fd718ea6a | bollinger_reversion | 162,452 | — | — |
| fx_debt_reduction_4359570578 | debt_reduction | 327,482 | state=Bear, label=risk_off | state=Bull, label=risk_on |
| fx_earnings_surprise_e6229d3e21 | earnings_surprise | 39,206 | state=Bear, label=risk_off | — |
| factor_basket | factor basket | 205 | — | — |
| fx_fcf_to_price_aedd20cf42 | fcf_to_price | 451,175 | state=Bear, label=risk_off | label=risk_on |
| QQQ | index sleeve | 250 | — | — |
| fx_kf_low_volatility_fb71295ac8 | kf_low_volatility | 539,767 | — | — |
| fx_kf_reversal_a7bc0616ab | kf_reversal | 599,886 | — | — |
| fx_kf_value_562b50d05c | kf_value | 35,014 | state=Bear, label=risk_off | label=risk_on |
| fx_momentum_9_1_6be9694eef | momentum_9_1 | 599,859 | — | — |
| fx_quality_roa_1d493ebd4b | quality_roa | 463,056 | state=Bear, label=risk_off | state=Bull, label=risk_on |
| fx_rsi_reversion_29bd81edaa | rsi_reversion | 4,212 | — | — |
| paper:4aa94ad90f91 | slot 2 holder | 193,308 | — | state=Bull |
| paper:cb04bcd1e73a | slot 4 holder | 36,626 | — | — |
| paper:8b0b9f47a11b | slot 5 holder | 169,616 | — | — |
| paper:b6a27e9712c6 | slot 6 holder | 138,460 | — | — |

## Mean net return per trade by phase (both halves)

| strategy | half | Bull | Correction | Bear | Rebound |
|---|---|---:|---:|---:|---:|
| QQQ | 2006-2016 | +1.27% (n 72) | +0.56% (n 34) | +1.77% (n 15) | +0.10% (n 10) |
| QQQ | 2017-2026 | +1.22% (n 75) | +2.30% (n 30) | — | — |
| factor_basket | 2006-2016 | +1.10% (n 55) | +2.29% (n 26) | — | — |
| factor_basket | 2017-2026 | +1.51% (n 74) | +0.66% (n 31) | — | — |
| fx_bollinger_reversion_9fd718e | 2006-2016 | +0.05% (n 35295) | +0.51% (n 25247) | +0.77% (n 4181) | +2.14% (n 1871) |
| fx_bollinger_reversion_9fd718e | 2017-2026 | +0.29% (n 59001) | +0.19% (n 29416) | +0.27% (n 4842) | -0.30% (n 2599) |
| fx_debt_reduction_4359570578 | 2006-2016 | +1.73% (n 46979) | +2.36% (n 21000) | +6.35% (n 3586) | +3.77% (n 1473) |
| fx_debt_reduction_4359570578 | 2017-2026 | +2.22% (n 162682) | +2.35% (n 64213) | +8.66% (n 13825) | +1.60% (n 13724) |
| fx_earnings_surprise_e6229d3e2 | 2006-2016 | +1.29% (n 6472) | +3.36% (n 2038) | +4.84% (n 269) | +4.75% (n 427) |
| fx_earnings_surprise_e6229d3e2 | 2017-2026 | +2.80% (n 19583) | +2.17% (n 7723) | +5.46% (n 936) | +0.92% (n 1758) |
| fx_fcf_to_price_aedd20cf42 | 2006-2016 | +1.90% (n 100538) | +3.14% (n 43072) | +8.99% (n 6995) | +5.81% (n 4045) |
| fx_fcf_to_price_aedd20cf42 | 2017-2026 | +1.80% (n 185802) | +1.79% (n 71913) | +7.61% (n 20842) | -0.98% (n 17968) |
| fx_kf_low_volatility_fb71295ac | 2006-2016 | +0.65% (n 136115) | +0.91% (n 54070) | -1.42% (n 28245) | +0.00% (n 27459) |
| fx_kf_low_volatility_fb71295ac | 2017-2026 | +0.63% (n 183536) | +0.45% (n 72806) | +2.78% (n 20795) | +0.42% (n 16741) |
| fx_kf_reversal_a7bc0616ab | 2006-2016 | +0.43% (n 135995) | +1.24% (n 102272) | -0.10% (n 44721) | +1.39% (n 17012) |
| fx_kf_reversal_a7bc0616ab | 2017-2026 | +0.55% (n 161960) | +0.57% (n 97654) | +4.84% (n 29310) | -0.55% (n 10962) |
| fx_kf_value_562b50d05c | 2006-2016 | +1.10% (n 8623) | +1.62% (n 3734) | +4.47% (n 705) | +2.97% (n 432) |
| fx_kf_value_562b50d05c | 2017-2026 | +0.97% (n 13173) | +0.74% (n 5262) | +4.08% (n 1703) | -1.22% (n 1382) |
| fx_momentum_9_1_6be9694eef | 2006-2016 | +0.56% (n 161384) | +0.76% (n 69508) | -1.99% (n 37296) | +0.41% (n 31812) |
| fx_momentum_9_1_6be9694eef | 2017-2026 | +0.49% (n 186631) | +0.81% (n 77073) | +2.72% (n 20716) | -0.69% (n 15439) |
| fx_quality_roa_1d493ebd4b | 2006-2016 | +1.40% (n 105891) | +2.42% (n 45506) | +6.20% (n 7422) | +2.01% (n 4335) |
| fx_quality_roa_1d493ebd4b | 2017-2026 | +1.14% (n 188664) | +1.62% (n 72555) | +7.13% (n 20809) | +1.45% (n 17874) |
| fx_rsi_reversion_29bd81edaa | 2006-2016 | -0.39% (n 637) | +2.04% (n 821) | +1.05% (n 103) | — |
| fx_rsi_reversion_29bd81edaa | 2017-2026 | -0.18% (n 1261) | -0.06% (n 1241) | +5.74% (n 120) | +6.09% (n 23) |
| paper:4aa94ad90f91 | 2006-2016 | -0.06% (n 8186) | +1.30% (n 28208) | +0.72% (n 22546) | -1.11% (n 1165) |
| paper:4aa94ad90f91 | 2017-2026 | -0.20% (n 31047) | -0.53% (n 64791) | +4.33% (n 35265) | +0.36% (n 2100) |
| paper:8b0b9f47a11b | 2006-2016 | +0.54% (n 5575) | +1.37% (n 33836) | +0.56% (n 29207) | -0.40% (n 1662) |
| paper:8b0b9f47a11b | 2017-2026 | +0.42% (n 11141) | -0.77% (n 47577) | +4.05% (n 37348) | +2.25% (n 3270) |
| paper:b6a27e9712c6 | 2006-2016 | +0.08% (n 3566) | +0.69% (n 29293) | +0.33% (n 25891) | -1.55% (n 1124) |
| paper:b6a27e9712c6 | 2017-2026 | -0.37% (n 5296) | -0.21% (n 38838) | +1.17% (n 33402) | -0.22% (n 1050) |
| paper:cb04bcd1e73a | 2006-2016 | +0.15% (n 931) | +0.43% (n 6359) | +1.25% (n 6571) | -5.14% (n 146) |
| paper:cb04bcd1e73a | 2017-2026 | -0.28% (n 2925) | -1.50% (n 10633) | +1.91% (n 8834) | -0.97% (n 227) |
