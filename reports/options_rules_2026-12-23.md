# options_rules_v1: option rules of thumb, accuracy and backtests

## A. Accuracy on our data

| rule | divisor | exact | error |
|---|---:|---:|---:|
| daily move = IV / 16 | 16 | 15.8745 | +0.79% |
| weekly move = IV / 7.21 | 7.21 | 7.2111 | -0.02% |
| monthly move = IV / 3.46 | 3.46 | 3.4641 | -0.12% |

| horizon | stock-dates | moves within 1 SD (normal: 68%) | median move / expected | mean move / expected (normal: 0.80) | realised / implied variance |
|---|---:|---:|---:|---:|---:|
| daily | 105,328 | 74% | 0.58 | 0.75 | 1.18 |
| weekly | 105,328 | 71% | 0.62 | 0.81 | 1.37 |
| monthly | 105,328 | 74% | 0.59 | 0.73 | 0.93 |

- Straddle / 0.8 vs the implied 1-SD move to expiry: median ratio 1.000 (middle half 0.992-1.013), 9,236 chains.
- Rough ATM theta (premium / (2 x days)) vs the chain's theta: median ratio 0.90; by days left 7-14: 0.96, 15-30: 0.92, 31-60: 0.86 (9,232 options).
- Breakevens, time value and spread max loss / profit are identities; the engine's credit and debit returns obey them (worst credit-spread trade below vs -(width - credit) / credit).

## B. Strategies (stored chains, ask in / bid out)

| strategy | trades | dates | mean / trade | median | win | t (dates) | 2020-2022 | 2023-latest | pass | real money |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| rule_base_call | 1,115 | 1115 | -2.9% | -46.1% | 34% | -0.78 | -8.4% | +0.3% | no | yes |
| rule_be_call | 1,098 | 1098 | -3.5% | -6.4% | 42% | -2.40 | -4.6% | -2.8% | no | yes |
| rule_be_call_theta | 971 | 971 | -1.5% | -5.1% | 45% | -0.90 | -0.3% | -2.2% | no | yes |
| rule_base_call_theta | 968 | 968 | +3.5% | -45.0% | 34% | +0.81 | +1.6% | +4.6% | no | yes |
| rule_base_straddle | 342 | 81 | -12.0% | -23.5% | 27% | -4.72 | -11.6% | -12.3% | no | research |
| rule_cheap_move | 350 | 240 | -5.8% | -23.1% | 31% | -1.60 | -7.4% | -4.4% | no | research |
| rule_cheap_move_theta | 374 | 255 | -10.2% | -21.8% | 31% | -4.80 | -15.4% | -6.2% | no | research |
| rule_debit_rr | 1,109 | 1109 | -14.7% | -32.8% | 38% | -6.44 | -14.3% | -14.9% | no | research |
| rule_credit_put | 297 | 210 | -40.8% | -49.5% | 41% | -6.40 | -26.6% | -48.4% | no | research |
