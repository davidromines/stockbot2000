# Every known kind of trading strategy

Made by `catalogue.py --write` from `config/strategy_catalogue.yaml` and the database. One line can stand for many strategies.

| status | kinds |
|---|---|
| at least one version made money in every period measured | 106 |
| tested, every version lost in a period | 14 |
| judged forward on paper | 9 |
| tested once by its own program (report named) | 16 |
| written, waiting for its test | 93 |
| to be built | 5 |
| needs data we do not hold | 15 |
| cannot be traded in this account | 17 |
| **all** | **275** |

| papers, factors and code | entries | with a rule a program can read | tested here |
|---|---|---|---|
| pwb_papers | 3,803 | 0 | 272 |
| jkp | 153 | 153 | 47 |
| qc_library | 84 | 37 | 27 |
| pwb_coded | 60 | 33 | 14 |
| stockbot | 40 | 40 | 31 |
| opts_literature | 17 | 16 | 0 |
| owner | 1 | 1 | 0 |

## Still to be built

- **Text of filings (changed 10-K wording, Lazy Prices)** (Quality and accounting): compare each 10-K's text with the year before; EDGAR has the text
- **Famous investors' holdings (13F)** (Events): 13F filings in EDGAR, bought after each filing date
- **Dividend capture and ex-dividend drift** (Events): ex-dividend days from Yahoo
- **IPO first weeks and lock-up expiry** (Events): first trading day from prices, lock-up from the prospectus
- **Deep learning on prices (LSTM, transformers)** (Machine-made): one small network on the same columns the trees read

## Trend following

| kind | status | |
|---|---|---|
| Price above its moving average | made money | 2 written, 2 tested, 2 made money in every period |
| Moving-average crossover | made money | 15 written, 11 tested, 7 made money in every period |
| Triple moving-average crossover | queued | 2 written, 0 tested, 0 made money in every period |
| Guppy multiple moving averages | queued | 2 written, 0 tested, 0 made money in every period |
| Hull moving average | queued | 2 written, 0 tested, 0 made money in every period |
| Kaufman adaptive moving average | made money | 3 written, 1 tested, 1 made money in every period |
| Ehlers supersmoother | queued | 2 written, 0 tested, 0 made money in every period |
| Time-series momentum (own past return) | made money | 11 written, 10 tested, 5 made money in every period |
| Trend following with ADX | made money | 19 written, 13 tested, 11 made money in every period |
| MACD crossover | made money | 21 written, 13 tested, 1 made money in every period |
| Parabolic stop and reverse (Wilder) | made money | 2 written, 1 tested, 1 made money in every period |
| Supertrend | made money | 2 written, 1 tested, 1 made money in every period |
| Ichimoku cloud | made money | 3 written, 1 tested, 1 made money in every period |
| Heikin-Ashi trend | made money | 4 written, 1 tested, 1 made money in every period |
| Renko bricks | queued | 2 written, 0 tested, 0 made money in every period |
| Point and figure | queued | 2 written, 0 tested, 0 made money in every period |
| Aroon | made money | 3 written, 1 tested, 1 made money in every period |
| Vortex | queued | 2 written, 0 tested, 0 made money in every period |
| TRIX | queued | 2 written, 0 tested, 0 made money in every period |
| Know Sure Thing (Pring) | queued | 2 written, 0 tested, 0 made money in every period |
| Coppock curve | made money | 3 written, 1 tested, 1 made money in every period |
| Schaff trend cycle | queued | 3 written, 0 tested, 0 made money in every period |
| Alligator and fractals (Williams) | queued | 4 written, 0 tested, 0 made money in every period |
| Awesome oscillator (Williams) | queued | 2 written, 0 tested, 0 made money in every period |
| Elder triple screen, impulse and Elder ray | queued | 7 written, 0 tested, 0 made money in every period |
| Dow theory | made money | 1 written, 1 tested, 1 made money in every period |
| Weinstein stage analysis | queued | 2 written, 0 tested, 0 made money in every period |
| Trailing stop as the only exit (chandelier) | queued | 1 written, 0 tested, 0 made money in every period |
| Kalman filter trend | made money | 96 written, 52 tested, 36 made money in every period |
| Trend following on futures in every market (managed futures) | cannot | no futures; the ETF version is time-series momentum above |
| Managed-futures funds held by trend (DBMF, KMLM, CTA) | lost | 1 written, 1 tested, 0 made money in every period |
| Linear-regression slope as trend | queued | 8 written, 0 tested, 0 made money in every period |

## Breakout

| kind | status | |
|---|---|---|
| Turtle system one and two (Donchian 20 and 55) | made money | 4 written, 2 tested, 2 made money in every period |
| 52-week high | made money | 21 written, 15 tested, 7 made money in every period |
| Darvas box | queued | 2 written, 0 tested, 0 made money in every period |
| Volatility breakout (range plus a multiple of ATR) | made money | 31 written, 17 tested, 2 made money in every period |
| Bollinger breakout | made money | 28 written, 10 tested, 8 made money in every period |
| Bollinger and Keltner squeeze | made money | 15 written, 12 tested, 7 made money in every period |
| Keltner breakout | made money | 3 written, 1 tested, 1 made money in every period |
| Narrowest range of seven, inside day (Crabel) | queued | 4 written, 0 tested, 0 made money in every period |
| Volatility contraction pattern (Minervini) | queued | 4 written, 0 tested, 0 made money in every period |
| Pocket pivot and buyable gap (Morales, Kacher) | queued | 4 written, 0 tested, 0 made money in every period |
| Range filter (choppiness index) | queued | 2 written, 0 tested, 0 made money in every period |
| On-balance-volume breakout | queued | 2 written, 0 tested, 0 made money in every period |
| Opening-range breakout | ran | intraday_replay_2026-10-19.md |
| Breakout and first pullback (retest) | queued | 2 written, 0 tested, 0 made money in every period |
| All-time-high breakout | queued | 1 written, 0 tested, 0 made money in every period |

## Mean reversion

| kind | status | |
|---|---|---|
| RSI under 30 | made money | 28 written, 18 tested, 5 made money in every period |
| RSI(2) of Connors, cumulative RSI | made money | 6 written, 4 tested, 3 made money in every period |
| ConnorsRSI | queued | 1 written, 0 tested, 0 made money in every period |
| Double seven (Connors) | made money | 2 written, 1 tested, 1 made money in every period |
| Three down days, multiple down days | made money | 3 written, 2 tested, 2 made money in every period |
| Bollinger band reversion and percent B | made money | 27 written, 21 tested, 18 made money in every period |
| Keltner reversion | queued | 2 written, 0 tested, 0 made money in every period |
| Moving-average envelope | queued | 2 written, 0 tested, 0 made money in every period |
| Internal bar strength | made money | 2 written, 1 tested, 1 made money in every period |
| Stochastic, stochastic RSI | made money | 19 written, 15 tested, 14 made money in every period |
| Williams %R, CCI | made money | 2 written, 2 tested, 1 made money in every period |
| Money flow index, ultimate oscillator, Chande momentum | queued | 7 written, 0 tested, 0 made money in every period |
| Mass index, Fisher transform | queued | 4 written, 0 tested, 0 made money in every period |
| RSI and MACD divergence, failure swing | queued | 6 written, 0 tested, 0 made money in every period |
| Regression channel, pivot points | ran | book151_2026-12-25.md |
| One-day and one-week losers bounce | made money | 37 written, 28 tested, 11 made money in every period |
| Pullback in an uptrend | made money | 17 written, 12 tested, 1 made money in every period |
| Panic volume (selling climax) | lost | 12 written, 6 tested, 0 made money in every period |
| DeMark setup nine and countdown thirteen | queued | 4 written, 0 tested, 0 made money in every period |
| False-breakdown reversal (turtle soup, spring, hikkake) | queued | 6 written, 0 tested, 0 made money in every period |
| Gap-down reversal (oops) | queued | 4 written, 0 tested, 0 made money in every period |
| VIX stretch | made money | 1 written, 1 tested, 1 made money in every period |
| Price channel of twenty days | made money | 1 written, 1 tested, 1 made money in every period |
| Long-term losers (De Bondt and Thaler) | made money | 119 written, 57 tested, 25 made money in every period |
| Ornstein-Uhlenbeck reversion | made money | 62 written, 43 tested, 36 made money in every period |
| Buying a market crash (index down 10, 20, 30%) | made money | 1 written, 1 tested, 1 made money in every period |
| Overnight return, bought at the close and sold at the open | queued | 4 written, 0 tested, 0 made money in every period |

## Momentum and rotation

| kind | status | |
|---|---|---|
| Cross-sectional momentum (Jegadeesh and Titman) | made money | 40 written, 28 tested, 6 made money in every period |
| Relative strength | made money | 12 written, 10 tested, 9 made money in every period |
| Residual momentum and alpha | made money | 3 written, 2 tested, 2 made money in every period |
| Momentum with volume | made money | 27 written, 18 tested, 5 made money in every period |
| One-day continuation | lost | 12 written, 8 tested, 0 made money in every period |
| Dual momentum (Antonacci), global equities momentum | made money | 2 written, 2 tested, 2 made money in every period |
| Vigilant, defensive, bold, protective, hybrid allocation (Keller) | made money | 5 written, 5 tested, 5 made money in every period |
| Adaptive allocation | made money | 1 written, 1 tested, 1 made money in every period |
| Sector, country, style and size rotation | made money | 3 written, 3 tested, 3 made money in every period |
| Growth and trend timing | made money | 1 written, 1 tested, 1 made money in every period |
| Leveraged funds above the 200-day line | made money | 3 written, 3 tested, 3 made money in every period |
| Nasdaq, gold, silver, platinum, energy timing | paper | nasdaq_ghm, gold_ghm, gold_mom12, silver_mom12, platinum_mom12, energy_2x |
| CAN SLIM (O'Neil) | queued | 8 written, 0 tested, 0 made money in every period |
| Growth with momentum | queued | 8 written, 0 tested, 0 made money in every period |
| Industry momentum (Moskowitz and Grinblatt) | queued |  |
| Momentum with a crash switch (Daniel and Moskowitz) | queued |  |
| Frog in the pan (smooth momentum, Da, Gurun, Warachka) | queued | 8 written, 0 tested, 0 made money in every period |
| Lead and lag between large and small stocks (Lo and MacKinlay) | queued |  |
| Connected firms and shared analysts | needs | customer and supplier links, analyst coverage |

## Chart patterns

| kind | status | |
|---|---|---|
| Double and triple bottom | queued | 4 written, 0 tested, 0 made money in every period |
| Inverse head and shoulders | queued | 2 written, 0 tested, 0 made money in every period |
| Triangles | queued | 6 written, 0 tested, 0 made money in every period |
| Wedge, rectangle, broadening and diamond bottom | queued | 8 written, 0 tested, 0 made money in every period |
| Cup with handle, rounding bottom, flat base | queued | 6 written, 0 tested, 0 made money in every period |
| Flags and pennants | queued | 6 written, 0 tested, 0 made money in every period |
| Island, pipe, horn and V bottoms | queued | 12 written, 0 tested, 0 made money in every period |
| One-two-three, three rising valleys | queued | 4 written, 0 tested, 0 made money in every period |
| Elliott wave | queued | 2 written, 0 tested, 0 made money in every period |
| Fibonacci retracement | queued | 2 written, 0 tested, 0 made money in every period |
| Harmonic patterns (Gartley, bat, butterfly, crab, ABCD) | queued | 10 written, 0 tested, 0 made money in every period |
| Wolfe wave | queued | 2 written, 0 tested, 0 made money in every period |
| Wyckoff accumulation | queued | 4 written, 0 tested, 0 made money in every period |
| Topping patterns (head and shoulders, double top, rising wedge) | cannot | they sell short; as an exit for a holding they are the ATR stop's job |
| Gann angles and the square of nine | cannot | the books give no rule two people would draw the same way |
| Astrology and moon phases | made money | 1 written, 1 tested, 1 made money in every period |

## Candlesticks (Honma, Nison)

| kind | status | |
|---|---|---|
| Hammer, inverted hammer, dragonfly doji | queued | 6 written, 0 tested, 0 made money in every period |
| Engulfing, harami, piercing line | queued | 8 written, 0 tested, 0 made money in every period |
| Stars and abandoned baby | queued | 10 written, 0 tested, 0 made money in every period |
| Three white soldiers, three inside and outside up | queued | 6 written, 0 tested, 0 made money in every period |
| Three rising methods, mat hold, three-line strike | queued | 6 written, 0 tested, 0 made money in every period |
| Gap candles (tasuki, side by side, separating lines, kicking) | queued | 10 written, 0 tested, 0 made money in every period |
| Tweezer bottom, matching low, stick sandwich | queued | 6 written, 0 tested, 0 made money in every period |
| Belt hold, marubozu, counterattack | queued | 6 written, 0 tested, 0 made money in every period |
| Ladder bottom, breakaway, homing pigeon, last engulfing | queued | 8 written, 0 tested, 0 made money in every period |
| Rare ones (three stars in the south, unique three river, concealing baby swallow) | queued | 6 written, 0 tested, 0 made money in every period |
| High wave, spinning top | cannot | the books read them as doubt, with no direction to trade |
| Bearish candles (shooting star, hanging man, dark cloud cover) | cannot | they sell short |

## Volume

| kind | status | |
|---|---|---|
| Volume shock | lost | 9 written, 6 tested, 0 made money in every period |
| Accumulation and distribution (Chaikin, Klinger) | queued | 4 written, 0 tested, 0 made money in every period |
| Force index, ease of movement | queued | 4 written, 0 tested, 0 made money in every period |
| Negative volume index | queued | 2 written, 0 tested, 0 made money in every period |
| Up and down volume | queued | 2 written, 0 tested, 0 made money in every period |
| Volume-weighted average price | queued | 2 written, 0 tested, 0 made money in every period |
| High-volume return premium (Gervais, Kaniel, Mingelgrin) | queued | 1 written, 0 tested, 0 made money in every period |
| Market profile, volume profile | needs | intraday volume by price for past years |
| Order flow, order-book imbalance, tape reading | needs | tick and order-book history |

## Value

| kind | status | |
|---|---|---|
| Book to market | made money | 8 written, 8 tested, 7 made money in every period |
| Earnings yield | made money | 8 written, 8 tested, 8 made money in every period |
| Free cash flow yield | made money | 9 written, 9 tested, 9 made money in every period |
| Sales to price | queued | 8 written, 0 tested, 0 made money in every period |
| Acquirer's multiple (Carlisle), enterprise value | queued | 8 written, 0 tested, 0 made money in every period |
| Magic formula (Greenblatt), return on capital with cheapness | queued | 9 written, 0 tested, 0 made money in every period |
| Net-net (Graham) | queued | 8 written, 0 tested, 0 made money in every period |
| Defensive investor (Graham) | queued | 8 written, 0 tested, 0 made money in every period |
| Shareholder yield, dividends | queued | 25 written, 0 tested, 0 made money in every period |
| PEG (Lynch) | queued | 8 written, 0 tested, 0 made money in every period |
| Value with quality, value with momentum | made money | 38 written, 32 tested, 17 made money in every period |
| Growth at a price | made money | 8 written, 8 tested, 8 made money in every period |
| Intrinsic value, discounted cash flow | paper | value_fund |
| Buffett's alpha | ran | buffett |
| Dogs of the Dow | needs | the Dow's members on each past date |
| Country value (cheap markets by CAPE) | needs | past CAPE by country |
| Value spread timing | queued |  |

## Quality and accounting

| kind | status | |
|---|---|---|
| Gross profitability (Novy-Marx) | made money | 8 written, 8 tested, 8 made money in every period |
| Return on assets, return on invested capital | made money | 17 written, 8 tested, 8 made money in every period |
| Piotroski F-score | made money | 8 written, 8 tested, 8 made money in every period |
| Low accruals (Sloan) | made money | 8 written, 8 tested, 8 made money in every period |
| Low investment, asset growth | made money | 8 written, 8 tested, 4 made money in every period |
| Balance-sheet strength, falling debt | made money | 16 written, 16 tested, 16 made money in every period |
| Margin expansion | queued | 8 written, 0 tested, 0 made money in every period |
| Rule of forty | queued | 8 written, 0 tested, 0 made money in every period |
| Research and development | lost | 3 written, 2 tested, 0 made money in every period |
| Fundamental momentum | made money | 20 written, 20 tested, 20 made money in every period |
| Sales and earnings growth | queued | 18 written, 0 tested, 0 made money in every period |
| Distress risk (Altman, Campbell and others) | made money | 220 written, 86 tested, 69 made money in every period |
| Earnings manipulation (Beneish M-score) | queued |  |
| Text of filings (changed 10-K wording, Lazy Prices) | todo | compare each 10-K's text with the year before; EDGAR has the text |
| Tone of earnings calls | needs | call transcripts |

## Size, risk and liquidity

| kind | status | |
|---|---|---|
| Small companies | lost | 2 written, 2 tested, 0 made money in every period |
| Illiquid stocks | lost | 12 written, 12 tested, 0 made money in every period |
| Low volatility | made money | 19 written, 1 tested, 1 made money in every period |
| High volatility | queued | 7 written, 0 tested, 0 made money in every period |
| Low beta (betting against beta) | made money | 73 written, 61 tested, 56 made money in every period |
| Lottery stocks, skewness, idiosyncratic risk | lost | 3 written, 2 tested, 0 made money in every period |
| Volatility-managed exposure | made money | 1 written, 1 tested, 1 made money in every period |
| Risk parity, minimum variance, hierarchical risk parity | made money | 2 written, 2 tested, 1 made money in every period |
| Kelly sizing | cannot | a slot is a fixed share of the account; the sizes are the owner's |

## Events

| kind | status | |
|---|---|---|
| Earnings surprise drift | made money | 19 written, 9 tested, 8 made money in every period |
| Buyback | made money | 23 written, 19 tested, 8 made money in every period |
| Insider buying | queued | 8 written, 0 tested, 0 made money in every period |
| Politicians' trades | made money | 8 written, 7 tested, 7 made money in every period |
| Short interest | made money | 6 written, 2 tested, 2 made money in every period |
| Days before earnings (announcement premium) | ran | earnings_study_2026-10-19.md |
| Fed meeting drift | ran | book151_2026-12-25.md |
| Option-expiry week | lost | 1 written, 1 tested, 0 made money in every period |
| Spin-offs (Greenblatt) | queued |  |
| Activist stakes (13D) | queued |  |
| Famous investors' holdings (13F) | todo | 13F filings in EDGAR, bought after each filing date |
| Splits | queued |  |
| Dividend capture and ex-dividend drift | todo | ex-dividend days from Yahoo |
| Index additions and deletions | needs | past announcement dates of index changes |
| Merger arbitrage | needs | deal terms and dates; a cash deal bought below its price fits a slot |
| IPO first weeks and lock-up expiry | todo | first trading day from prices, lock-up from the prospectus |
| Analyst upgrades and estimate revisions | needs | past analyst estimates |
| Biotech approval dates | needs | past FDA calendar |
| News and social-media sentiment | needs | dated news archive |
| Google searches, web traffic, satellite, card spending | needs | bought data |

## Calendar

| kind | status | |
|---|---|---|
| Turn of the month, payday | made money | 29 written, 21 tested, 8 made money in every period |
| Before holidays | lost | 13 written, 9 tested, 0 made money in every period |
| Sell in May (Halloween) | made money | 2 written, 2 tested, 2 made money in every period |
| September, Santa Claus, January | made money | 3 written, 3 tested, 2 made money in every period |
| Weekday effects | made money | 2 written, 2 tested, 1 made money in every period |
| Presidential cycle | made money | 1 written, 1 tested, 1 made money in every period |
| Same month last year (Heston and Sadka) | lost | 12 written, 8 tested, 0 made money in every period |
| Seasons of sectors | made money | 1 written, 1 tested, 1 made money in every period |
| Seasons of commodities (natural gas, grains) | lost | 4 written, 4 tested, 0 made money in every period |
| Weather | cannot | no testable rule for a US stock fund that survives a day's delay |

## Economy and markets between them

| kind | status | |
|---|---|---|
| Credit spread, yield curve, jobless claims | made money | 3 written, 3 tested, 3 made money in every period |
| VIX term structure | made money | 1 written, 1 tested, 1 made money in every period |
| Volatility carry (short VIX futures funds) | ran | book151_2026-12-25.md |
| Utilities and beta rotation, lumber and gold, discretionary and staples | made money | 3 written, 3 tested, 2 made money in every period |
| Permanent portfolio (Browne) | made money | 1 written, 1 tested, 1 made money in every period |
| Market regime (hidden states) | paper | regimes |
| Currency and commodity carry | cannot | no futures or currency pairs |
| Dollar, oil and copper as signals for stocks | made money | 3 written, 3 tested, 3 made money in every period |
| Money supply, central-bank balance sheets | made money | 1 written, 1 tested, 1 made money in every period |
| Commitments of traders | lost | 2 written, 2 tested, 0 made money in every period |
| Put-call ratio, breadth, new highs and lows (McClellan, Zweig thrust) | made money | 5 written, 5 tested, 5 made money in every period |
| Investor surveys (AAII, NAAIM) | needs | the survey history |

## Pairs and arbitrage

| kind | status | |
|---|---|---|
| Pairs trading (distance, cointegration, Kalman) | made money | 3 written, 3 tested, 1 made money in every period |
| Statistical arbitrage, long and short baskets | cannot | sells short |
| ETF against its holdings, triangular and latency arbitrage | cannot | needs milliseconds and short sales |
| Closed-end fund discounts | needs | past net asset values |
| Holding-company and dual-class spreads | cannot | sells short |

## Options

| kind | status | |
|---|---|---|
| Buying calls on momentum | ran | option_momentum_2026-12-13.md |
| Rules on single contracts | ran | options_rules_2026-12-23.md |
| Long-dated calls instead of shares | paper | options_lab |
| Unusual option flow | needs | past option trades |
| Covered calls, wheel, credit spreads, iron condor, straddles, butterflies | cannot | more than one contract or a short option |
| Dispersion, gamma scalping, volatility arbitrage | cannot | more than one contract or a short option |

## Intraday

| kind | status | |
|---|---|---|
| Momentum of the first half hour, gap and go | ran | intraday_replay_2026-10-19.md |
| Day's leaders (Runner) | paper | intraday_runner |
| Leader of a twin pair of ETFs | paper | intraday_twin |
| Scalping, market making | cannot | needs milliseconds and rebates |

## Crypto and prediction markets

| kind | status | |
|---|---|---|
| Crypto trend | ran | crypto_trend |
| Crypto grid | ran | crypto_grid |
| Crypto swing | ran | crypto_swing_2026-10-21.md |
| Funding-rate and basis arbitrage | cannot | needs futures |
| Prediction-market ladders and market making | ran | pm_maker_2026-12-25.md |

## Rules written from papers and books

| kind | status | |
|---|---|---|
| Momentum papers | made money | 261 written, 102 tested, 45 made money in every period |
| Value papers | made money | 194 written, 57 tested, 25 made money in every period |
| Quality and fundamentals papers | made money | 372 written, 171 tested, 123 made money in every period |
| Earnings papers | made money | 113 written, 67 tested, 65 made money in every period |
| Reversal papers | made money | 179 written, 98 tested, 59 made money in every period |
| Trend and breakout papers | made money | 123 written, 61 tested, 43 made money in every period |
| Low-risk papers | made money | 76 written, 63 tested, 56 made money in every period |
| Size and liquidity papers | made money | 46 written, 21 tested, 5 made money in every period |
| Calendar papers | made money | 91 written, 47 tested, 22 made money in every period |
| Regime papers | lost | 6 written, 2 tested, 0 made money in every period |
| Several factors together | made money | 178 written, 132 tested, 49 made money in every period |

## Machine-made

| kind | status | |
|---|---|---|
| Gradient-boosted trees | paper | predict_service |
| Nearest past pattern (analog) | made money | 6 written, 4 tested, 4 made money in every period |
| 101 formulaic alphas | ran | alpha101_2026-12-25.md |
| Evolved rules (genetic search) | ran | evolve |
| Random combinations of everything above | ran | combine |
| Many signals in one score | made money | 12 written, 6 tested, 5 made money in every period |
| A language model choosing stocks | paper | claude_fund |
| Deep learning on prices (LSTM, transformers) | todo | one small network on the same columns the trees read |
| Reinforcement learning | made money | 1 written, 1 tested, 1 made money in every period |
| Self-adjusting averages of many rules (stacking) | made money | 2 written, 2 tested, 2 made money in every period |

## Money rules

| kind | status | |
|---|---|---|
| Averaging down, martingale | cannot | it removes the stop, which the owner requires |
| Adding to winners (pyramiding) | made money | 1 written, 1 tested, 1 made money in every period |
| Dollar-cost averaging, value averaging | cannot | a deposit plan, not a rule for when to buy and sell |
| Rebalancing between two assets (Shannon's demon) | made money | 1 written, 1 tested, 1 made money in every period |
| Buying and holding | paper | baselines |

## Families no line names

| kind | status | |
|---|---|---|
| earnings_revision | queued | 1 written, 0 tested, 0 made money in every period |
| etf_rotation_assets | made money | 6 written, 6 tested, 6 made money in every period |
| etf_rotation_sectors | made money | 6 written, 6 tested, 6 made money in every period |
| etf_rule_breadth | made money | 5 written, 5 tested, 5 made money in every period |
| etf_rule_calendar | made money | 16 written, 16 tested, 6 made money in every period |
| etf_rule_macro | made money | 14 written, 14 tested, 12 made money in every period |
| etf_rule_reversion | made money | 20 written, 20 tested, 16 made money in every period |
| etf_rule_rotation | made money | 25 written, 25 tested, 23 made money in every period |
| etf_rule_trend | made money | 24 written, 24 tested, 23 made money in every period |
| fcf_quality | queued | 1 written, 0 tested, 0 made money in every period |
| fcf_yield | queued | 1 written, 0 tested, 0 made money in every period |
| pat_chart_gap_up_breakout | queued | 2 written, 0 tested, 0 made money in every period |
| pat_ind_rsi_fifty_cross | queued | 2 written, 0 tested, 0 made money in every period |
| pat_setup_key_reversal | queued | 2 written, 0 tested, 0 made money in every period |
| pat_setup_the_anti | queued | 3 written, 0 tested, 0 made money in every period |
| ETF rule sector_low_r2 | made money | 1 written, 1 tested, 1 made money in every period |

