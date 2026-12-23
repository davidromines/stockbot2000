# Market Regime Engine — plan (Stage AF)

Owner, 2026-12-23: market experts read the whole economy and market; our system reads single stocks. Research how
professionals judge whether the market is bullish or bearish, then recommend a market-wide system that tells the
automated trader the regime, which strategies suit it, and lets that higher-level view steer decisions together with the
stock-level signals.

## How professionals judge the market

Nobody sees the future. Practitioners read a dashboard and act on rules, and the research says which readings carry
information:

| reading | what it says | evidence |
|---|---|---|
| **Trend** (index vs its 10-month / 200-day average; 12-month return) | whether the market is in an up or a down phase | Faber (2007, revisited 2018): equity-like returns with far smaller drawdowns; Moskowitz-Ooi-Pedersen (2012): the past 12-month return predicts the next, in all 58 markets tested |
| **Trend turning points** (12-month and 1-month returns together: Bull / Correction / Bear / Rebound) | when a trend is breaking | Goulding-Harvey-Mazzoleni (2023), the rule our Nasdaq slot already uses (`nasdaq_turning_points_v1` PASS) |
| **Volatility** (realised vol, VIX) | how dangerous the market is; risk-taking should shrink when it is high | Moreira-Muir (2017): scaling exposure down after volatile months raised Sharpe ratios (a 2020 re-test across 103 portfolios: about a coin flip) |
| **Credit** (high-yield / corporate bond spreads) | whether lenders are pulling back; rising spreads lead falling stocks and recessions | Gilchrist-Zakrajšek (2012): the excess bond premium predicts activity and equity prices |
| **Yield curve** (10-year minus 3-month) | recession odds about four quarters ahead; slow | Estrella-Mishkin (1998), the New York Fed's recession model |
| **Breadth** (share of stocks above their 200-day average; equal-weight vs cap-weight) | whether a rally is broad or carried by a few names | practitioner; part of Neely et al.'s technical set |
| **Macro data** (jobs, claims, PMIs) | where the cycle is | Neely-Rapach-Tu-Zhou (2014): macro variables catch the rise in expected returns near troughs, technical ones the fall near peaks; combining both beats either |

What the evidence warns:
- **Forecasting the market's direction is weak.** Goyal-Welch (2008): popular predictors, out of sample, did not beat the
  historical average; most later variables fail too (2024 update). Rapach-Strauss-Zhou (2010): an equal-weight
  *combination* of many predictors does help, modestly.
- **Experts' direction calls are poor.** Year-end S&P targets missed by ~14 points a year on average (2000-2014) and
  miss turning points.
- **The payoff is mainly smaller losses, not bigger gains**: trend rules cut drawdowns; vol scaling cuts risk.
- **Strategies depend on the regime**: momentum makes money after UP markets and loses after DOWN ones (Cooper-Gutierrez-
  Hameed 2004: +0.93% vs -0.37% a month); momentum crashes come in Rebounds after bear markets, when past losers surge
  (Daniel-Moskowitz 2016); value and momentum offset each other (Asness-Moskowitz-Pedersen 2013).
- **Our own data agrees with that last point.** Stock entries made while SPY was below its 200-day average did *better*
  over 20 sessions (+3.4% vs +0.8%, 2006-2026, `regime_filter.py --evidence`). A plain "bear market: stop buying" rule
  would have cost the stock strategies money. The regime should choose *which* strategies and *how much*, not switch
  everything off.

## What we already have

| piece | state |
|---|---|
| GHM turning-point state on QQQ (slot 1) | live; cash in the down state approved 12-23 |
| Market-timing dial (the classifier's average view of all stocks predicts SPY's next 20 sessions, corr 0.36, t 6.5) | shadow, 160 sessions logged; decides ~April 2027 |
| SPY 200-day filter for new entries | shadow; evidence says no (above) |
| Regime labels (bull/bear, high/low vol, crisis, rates) | reports only |
| Bear-window checks per strategy (`market_checks.py`) | reported, gate nothing |
| Data | SPY/QQQ/IWM/RSP, HYG/LQD/IEF/TLT/SHY, GLD, UUP, VIXY daily; every stock (breadth); 3-month T-bill (FRED) |

**Today (12-21/22 data):** SPY, QQQ, IWM all "Bull" on the GHM reading (12-month +9-12%, 1-month +2-5%), but each sits at
or below its 200-day average (QQQ -1.3%, IWM -3.9%), SPY's 20-day volatility is at its 89th percentile since 2007, only
37% of liquid stocks are above their 200-day average, credit (HYG vs IEF) is flat. A narrow, nervous bull market.

## Recommendation: build the Market Regime Engine

Three layers. Every rule is fixed before it is tested; nothing reaches real money without a registered test and the
owner's approval.

**1. Regime reading (daily, point in time)** — `market_regime.py`, table `market_regime`, a daily stage before the
rotation:
- trend: GHM state for SPY, QQQ and IWM; distance from the 200-day average; 12-month return;
- volatility: SPY 20-day realised vol percentile; VIX (FRED VIXCLS);
- credit: high-yield spread (FRED BAMLH0A0HYM2) and HYG/IEF trend;
- yield curve: 10-year minus 3-month (FRED T10Y3M) -> recession probability (New York Fed mapping);
- breadth: share of liquid stocks above their 200-day average; RSP vs SPY;
- macro: initial jobless claims vs their 12-month average (FRED ICSA).
Output: the state (Bull / Correction / Bear / Rebound), a risk score that is the equal-weight average of the indicators'
signs (the combination approach, no fitted weights), and the recession probability. Shown in the Telegram report.

**2. Strategy-by-regime map (measured, not assumed)** — for every strategy family and live sleeve, its returns in each
regime on history we already hold (2006-2026 backtests, the paper record). Estimate on 2006-2016, check on 2017-2026;
a family gets a regime preference only if the difference holds in both. Priors to test: momentum-type strategies weak in
Rebound and Bear; value/quality (the factor basket) holds up; the Nasdaq slot in cash in Bear; buying after falls pays
(our 200-day finding).

**3. Decisions (shadow first)** — the regime sets *how much* and *which*; the stock-level signals still pick the names:
- exposure: scale new buys down in high volatility (vol targeting) and in Bear, never to zero unless a test says so;
- routing: new money goes to the sleeves whose regime record is good in the current state (e.g. no new momentum-type Lab
  entries in a Rebound);
- index sleeve: the GHM rule already does this for slot 1.
Logged beside live for 60 sessions (what it would have bought or not), then the owner decides.

## Stages

| stage | what | effort |
|---|---|---|
| AF1 | FRED series (VIXCLS, BAMLH0A0HYM2, T10Y3M, ICSA, NFCI) through the existing FRED loader; breadth from our prices | half a day |
| AF2 | `market_regime.py`: the daily reading, state, risk score, recession probability; Telegram line | half a day |
| AF3 | registered `regime_map_v1`: strategy-family returns by regime, 2006-2016 vs 2017-2026 | a day |
| AF4 | shadow decisions (exposure and routing) logged daily for 60 sessions | build half a day; runs ~3 months |
| AF5 | owner decision on live use | — |

## Sources

- Goyal & Welch (2008), [NBER w10483](https://www.nber.org/papers/w10483); 2024 update, [SFI](https://www.sfi.ch/en/publications/a-comprehensive-2022-look-at-the-empirical-performance-of-equity-premium-prediction)
- Rapach, Strauss & Zhou (2010), [RePEc](https://ideas.repec.org/a/oup/rfinst/v23y2010i2p821-862.html)
- Neely, Rapach, Tu & Zhou (2014), [St. Louis Fed WP](https://files.stlouisfed.org/files/htdocs/wp/2010/2010-008.pdf)
- Faber (2007/2018), [summary](https://www.etf.com/sections/index-investor-corner/swedroe-why-financial-trends-persist)
- Moskowitz, Ooi & Pedersen (2012), [SSRN](https://papers.ssrn.com/abstract=2089463)
- Moreira & Muir (2017), [NBER w22208](https://www.nber.org/papers/w22208)
- Daniel & Moskowitz (2016), [NBER w20439](https://www.nber.org/papers/w20439)
- Cooper, Gutierrez & Hameed (2004), [summary](https://academicnewsletter.sufe.edu.cn/info/361185)
- Gilchrist & Zakrajšek (2012), [NBER w17021](https://www.nber.org/papers/w17021); recession note, [Federal Reserve](https://www.federalreserve.gov/econresdata/notes/feds-notes/2016/recession-risk-and-the-excess-bond-premium-20160408.html)
- Estrella & Mishkin, [New York Fed](https://www.newyorkfed.org/research/current_issues/ci2-7.pdf)
- Ang & Timmermann (2012), [NBER w17182](https://nber.org/papers/w17182)
- Kritzman, Page & Turkington (2012), [CFA Institute](https://rpc.cfainstitute.org/research/financial-analysts-journal/2012/regime-shifts-implications-for-dynamic-strategies-corrected)
- Asness, Moskowitz & Pedersen (2013), [AQR](https://www.aqr.com/insights/research/journal-article/value-and-momentum-everywhere)
- Strategists' forecast record, [Nationwide](https://www.nationwide.com/financial-professionals/blog/markets-economy/articles/be-skeptical-of-stock-market-predictions-for-the-coming-year), [Schwab](https://www.schwab.com/learn/story/time-season-year-end-targets)
