# "151 Trading Strategies" — plan (Stage AO)

Owner, 2026-12-25: "Add this to the project plan" (an X post by @qwinsi0x, `docs/IDEAS_LOG.md` #29, linking
`github.com/ThewindMom/151-trading-strategies`). **Planned, nothing built or run.**

## What it is

The repository turns part of a 2018 book into code: Kakushadze and Serur, "151 Trading Strategies". The same first author wrote the 101
formulas of Stage AI (0 of 50 passed).

| claim or fact | checked |
|---|---|
| "151 hedge fund strategies" | a textbook catalogue. The authors say in the introduction that it holds no simulations, backtests or empirical studies, and that strategies which once worked can stop working |
| "68 of them are already coded" | the README lists 68; the option strategies are left out. The one file read (alpha rotation) works out weights from numbers you send it. The README offers no market data, backtest or results |
| "ex-WorldQuant exec" | not checked. The book lists the author at Quantigic Solutions and the Free University of Tbilisi |
| rights | all rights reserved on the book; the README names no licence |

Read in the browser on 2026-12-25; nothing downloaded from the repository, nothing run. GitHub was failing, so only the README and one code file
were seen, and the book's introduction in its Spanish edition (arXiv 1912.04492).

So the rules are written by us from the book. The repository's code is not used and the book's text stays out of git.

## The 68, against what is already here

| group | count | which |
|---|---:|---|
| already tested here, or answered by published returns | 16 | momentum, earnings surprise, value, low volatility, multifactor, residual momentum, pairs, one / two / three moving averages, nearest neighbours, combined signals, sector momentum, multi-asset trend, trend following, distress |
| **new, and testable on data we hold or can get free** | **9** | next table |
| needs data we lack, or a weaker copy of the above | 8 | implied volatility (option chains, from 2020 only), two industry-relative reversals, currency averages and carry, commodity roll yield and hedging pressure, macro |
| not possible for this account | 35 | 14 bond and swap trades, short selling, market making, merger deals, futures arbitrage, structured products, tax, house flipping, weather; crypto is switched off |

Two in the first group are settled by the published returns we already store: residual momentum earned +0.09 to +0.16% a month over the market after
publication (t 0.6 to 1.8), low volatility +0.02 to +0.06% (t 0.2 to 0.6). Before publication residual momentum had t near 9.

## The eight tests

VIX futures basis and volatility carry are one trade for us, so nine strategies make eight tests. All buy only, on index and sector ETFs.

| # | book | rule | data |
|---:|---|---|---|
| 1 | 4.4 | ETFs that closed near the low of their day | have |
| 2 | 4.2 | sector ETFs with the best return beyond their market exposure | have |
| 3 | 4.3 | the same, favouring sectors that move least with the market | have |
| 4 | 6.5 | hold less of the index when it swings more | have |
| 5 | 3.14 | buy above the day's pivot, leave at resistance | have |
| 6 | 3.15 | buy at the bottom of a price channel, leave at the top | have |
| 7 | 19.5 | hold the index only on days of Fed, jobs and inflation announcements | dates to collect (public) |
| 8 | 7.2, 7.3 | hold the fund that is short VIX futures while they cost more than the VIX | SVXY from 2011; 3-month VIX from FRED, to check |

#8 carries a warning whatever it scores: that fund lost about 90% in one day in February 2018 and has run at half strength since.

## Stages

| stage | what | done when |
|---|---|---|
| AO1 | the eight rules, each with the book's own settings, one version each | no rule sees a later day; hand-worked examples match |
| AO2 | one registered test, rules below | report written, all eight tries counted |
| AO3 | passers get their single look at 2023+, the stress battery and the second market, then paper trading | recorded |

## The test (AO2), fixed before any run

- **Fills:** the next open, with the cost model and the measured live gap on every buy.
- **Windows:** the start of the data to 2017, and 2018-2022, after the book. 2023+ stays sealed until AO3.
- **Compared with:** the same funds held for the same number of days at random dates. An index rule that is invested half the time earns
  half the market's rise with no skill at all, and that must not count.
- **Pass:** profit above zero and above random dates in **both** windows, and p <= 0.05 in 2018-2022 after correcting for eight tries,
  one observation a day.
- A rule that loses is not flipped, re-tuned or combined and tried again.
- Where the book leaves a setting open, it is fixed and written down here before the run.

A passer reaches a slot only through the battery and the owner's decision. No real money is touched by this stage.

## Expectation

Low, a little better than for the 101 formulas: these are slower rules on cheap, liquid funds with no dead companies in the way. Five years holds few
independent bets for a monthly rule, so "no pass" would mean no large edge, not no edge.
