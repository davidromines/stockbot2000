# "151 Trading Strategies" — plan (Stage AO)

Owner, 2026-12-25: "Add this to the project plan" (an X post by @qwinsi0x, `docs/IDEAS_LOG.md` #29, linking
`github.com/ThewindMom/151-trading-strategies`). **Rules fixed 2026-12-25, before any run. Run once the same day: 0 of 8 pass.**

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
| 5 | 3.14 | buy above the previous day's pivot, leave at resistance or back below the pivot | have |
| 6 | 3.15 | buy at the bottom of a price channel, leave at the top | have |
| 7 | 19.5 | hold the index only on days of Fed, jobs and inflation announcements | dates to collect (public) |
| 8 | 7.2, 7.3 | hold the fund that is short VIX futures while they cost more than the VIX | SVXY from 2011; 3-month VIX (FRED `VXVCLS`, from 2007) |

#8 carries a warning whatever it scores: that fund lost about 90% in one day in February 2018 and has run at half strength since.

## The exact rules

**B** = the book gives it, **C** = the book leaves it open and it is our choice, made before any run.

| # | funds | bought when | sold when |
|---:|---|---|---|
| 1 | SPY, QQQ, IWM, DIA and the nine sectors | B: the tenth of the funds (2 of 13) whose close sat lowest between the day's low and high | C: ranked again every day |
| 2 | nine sectors | B: the highest intercept of a year of daily returns on the market. C: the market alone (SPY) as the factor, and the best 3, as a tenth of nine is less than one fund | C: ranked again every month (book: 1 to 3 months) |
| 3 | nine sectors | B: first the lowest R-squared, then the highest intercept. C: the lowest 3, then the best 1 | C: every month |
| 4 | SPY | B: share held = target volatility / the VIX, never above 100%. C: target 15% | C: changed when the share moves by over 10% of itself |
| 5 | the same 13, a thirteenth each | B: close above the pivot, (high + low + close) / 3 of the day before | B: close at resistance, 2 x pivot - low, or back below the pivot |
| 6 | the same 13, a thirteenth each | B: close at or under the lowest of the last closes. C: 20 closes | B: close at or over the highest of them |
| 7 | SPY | B: Fed days. C: also jobs and inflation days, scheduled ones only | B: the end of that day |
| 8 | SVXY | B: daily roll above 0.10 | B: daily roll below 0.05 |

- **#8's roll** needs the price of the one-month VIX future, which we do not have. C: it is worked out from the VIX and the 3-month VIX (the volatility they
  imply between day 30 and day 93), less the VIX, over 21 sessions. The book's own two thresholds stay.
- **#7 is bought at the close before the day and sold at that day's close.** The dates are known weeks ahead, so nothing is peeked at, and a buy at the open
  would miss the 8:30 releases. Every other rule fills at the next open. The live trader does not buy at the close today.
- Money not in a fund earns nothing, for the rule and for random dates alike.

## Stages

| stage | what | done when |
|---|---|---|
| AO1 | the eight rules, each with the book's own settings, one version each | no rule sees a later day; hand-worked examples match |
| AO2 | one registered test, rules below | report written, all eight tries counted |
| AO3 | passers get their single look at 2023+, the stress battery and the second market, then paper trading | recorded; no passer, nothing to do |
| AO4 | #1 followed on paper, unchanged, from 2026-12-28 | `--follow` |

## The test (AO2), fixed before any run

- **Fills:** the next open (#7: see above), with the cost model.
- **The live gap (buys 0.4% worse than the open) is left to the stress battery**, which every passer must clear. It was measured on single stocks; charged
  to an index fund bought daily it would cost 100% a year and fail #1, #5 and #7 before they start. Changed 2026-12-25, before any run.
- **Windows:** 2001-2017 (#8 from October 2011), and 2018-2022, after the book. 2023+ stays sealed until AO3.
- **Compared with:** the same funds held for the same number of days at random dates, with the same number of trades: each fund's average share in
  that window times its return. An index rule that is invested half the time earns half the market's rise with no skill at all, and that must not count.
- **Pass:** profit above zero and above random dates in **both** windows, and p <= 0.05 in 2018-2022 after correcting for eight tries,
  one observation a day.
- A rule that loses is not flipped, re-tuned or combined and tried again.
- Where the book leaves a setting open, it is fixed and written down here before the run.

A passer reaches a slot only through the battery and the owner's decision. No real money is touched by this stage.

## Expectation

Low, a little better than for the 101 formulas: these are slower rules on cheap, liquid funds with no dead companies in the way. Five years holds few
independent bets for a monthly rule, so "no pass" would mean no large edge, not no edge.

## Result (AO2), 2026-12-25: 0 of 8 pass

A year, after costs. *Ahead* = over the same funds at random dates. Full table: `reports/book151_2026-12-25.md`.

| rule | 2001-2017 net / ahead | 2018-2022 net / ahead | corrected p | why it fails |
|---|---:|---:|---:|---|
| #1 closed near the day's low | -26.2% / +8.2% | -7.8% / +14.6% | 0.02 | loses money after costs |
| #5 pivot | -9.6% / -1.7% | -1.6% / +3.2% | 0.56 | loses money, not ahead before 2018 |
| #3 sectors, least like the market | +4.1% / -1.7% | +17.1% / +7.0% | 1.00 | no better than random before 2018 |
| #2 sectors, best beyond the market | +5.4% / -1.6% | +14.7% / +3.5% | 1.00 | the same |
| #8 short VIX futures | +47.7% / -8.9% | -0.7% / +12.3% | 1.00 | the same, and loses after 2018 |
| #6 channel | +2.7% / +0.9% | +4.1% / +1.3% | 1.00 | far too little to tell from luck |
| #7 announcement days | -2.0% / +1.8% | -3.1% / +0.4% | 1.00 | loses money after costs |
| #4 less of the index when it swings | +4.8% / -0.7% | +4.7% / -2.3% | 1.00 | worse than random |

AO3 has nothing to do, and 2023+ stays sealed.

**The one lead is #1.** It picks better than random in both windows (t 3.3 and 2.8) and fails only on cost, as it trades the whole stake about 200
times a year:

| a day | 2001-2017 | 2018-2022 |
|---|---:|---:|
| gain before costs | 0.070% | 0.103% |
| all 13 funds held | 0.038% | 0.045% |
| round trip it can afford | 0.085% | 0.127% |
| round trip charged | 0.220% | 0.153% |

Our own fills hint that the charge is too high for index funds: 25 live buys and 26 sells of SPY, QQQ and IWM averaged within 0.01% of the quote at the
decision. Left out: one SPY buy sent a minute after the early close of 11-27, which filled at the next open 0.50% above its quote. The hint is weak. The
quote is the last trade, the orders were mostly $5, nearly all were QQQ, and most were made between 10:00 and 13:00 ET, not at the open. So the verdict stays FAIL and
the rule is not run again on past years.

**Followed on paper from 2026-12-28, unchanged** (AO4, fixed 2026-12-25). New sessions are new evidence; a second run on old years would not be.

- `book151.py --follow` works it out from the stored prices on any day, so no nightly job is needed. It shows nothing before 60 sessions.
- It prints the lead over random dates, and the net at the model's cost and at no cost.
- If the lead is real and as large as in 2018-2022, t reaches 2 after about 640 sessions, mid-2029. Nothing is decided before that.
- It fills no slot.

**Correction after the run.** The code multiplied "no trade" by an unknown cost on SVXY's first day, which left #8's 2001-2017 net and random blank. Fixed;
all other stored figures came out identical, and #8 fails either way. The old row stays in `alpha_trials` and the restated one is added after it.
