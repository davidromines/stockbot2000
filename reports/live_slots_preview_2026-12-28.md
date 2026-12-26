# The ten strategies set to trade real money on Monday, December 28

From a practice run on a private copy of the database (Saturday, simulated broker, account $76.81). Buying starts at 7 AM Pacific. The nightly run on
Monday (11 PM Pacific on Sunday) sets the final list, so a few names or strategies can still change.

**The practice run worked:** 42 buys and 4 sells, $74.62 of $76.81 invested, 44 different names, no order refused.

"Per trade" is the average result of one trade on past prices, in three separate periods. Those are measurements of the past, not a forecast.

| slot | strategy | buys | sells | per trade 2016-19 / 2020-22 / 2023 on | on paper so far | held after the practice run |
|---|---|---|---|---|---|---|
| 1 | Fundamental momentum | return on assets and gross profit both higher than 3 months ago | return on assets falls; stop 3 ATR; 40 days at most | +1.2% / +2.4% / +1.3% | +3.5% (18 closed) | MSFT CSCO PANW CRWV |
| 2 | Slow reaction to earnings | the biggest 10% of positive earnings surprises | after 21 days; stop 2 ATR | +0.5% / +0.9% / +1.1% | +0.9% (59) | FAF MU AMD |
| 3 | Published-factor basket (kept from before, double size) | the 10 best on four published measures | drops out of the basket at the monthly check; stop 10 ATR | +1.6% per month (77 months of history; not split by period) | +0.9% (1) | AMN DINO DK HPQ HRL INNV KRO RNG SNDK MRVL |
| 4 | Least shorted | the 10% of stocks with the least short selling | after 20 days; stop 3 ATR | +1.1% / +0.7% / +0.2% | +0.1% (41) | NVDA AVGO AMZN GOOGL |
| 5 | Cheap on book value and cash flow | cheapest 10% on both, larger half of companies | after 21 days; stop 3 ATR | +1.0% / +1.2% / +1.3% | -0.4% (2) | HPE FIS SIRI |
| 6 | Cheap and profitable | cheapest 30% on book value and most profitable 30%, much traded | stop 3 ATR; 252 days at most | +2.2% / +4.6% / +2.7% | +0.5% (8) | CVS M PBF KSS |
| 7 | Profitable, not over-expanding | slowest 30% in asset growth and most profitable 30% | stop 3 ATR; 126 days at most | +2.1% / +2.1% / +2.2% | +2.4% (8) | PM ISRG ABNB NKE |
| 8 | Paying down debt | debt to equity falling over 3 months, sound finances | after 60 days; stop 5 ATR | +2.5% / +4.2% / +3.3% | -1.6% (19) | MA LNG CRM FTNT |
| 9 | Cheap on free cash flow | cheapest 10% on free cash flow | no longer in the cheaper half; stop 5 ATR; 40 days at most | +1.8% / +2.6% / +1.8% | -2.9% (5) | MPC GM COF ALL |
| 10 | Oversold larger companies | RSI below 30, larger half of companies | RSI above 70; stop 3 ATR; 20 days at most | +1.6% / +0.8% / +1.3% | -0.5% (53) | FIVE WSM FIG BBWI |

ATR is a stock's usual daily range: a 3 ATR stop sits three normal days' moves below the price paid. Stops are judged on the day's close and sold
at the next open; a fall of twice the stop distance sells at once.

Leaving on Monday: the Nasdaq trend pair (slot 1), and the two strategies in slots 2 and 5, all far down the list after the corrected measurements.

To hold new trades before then: `execution_mode: SIMULATION` in `config/risk.yaml`. To stop everything and sell: `touch data/KILL_SWITCH`.
