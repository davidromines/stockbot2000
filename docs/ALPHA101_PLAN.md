# 101 Formulaic Alphas — plan (Stage AI)

Owner, 2026-12-24: "Add this guy hub to our project plan" (an X post by @helicerat0x, `docs/IDEAS_LOG.md` #25, linking
`github.com/yli188/WorldQuant_alpha101_code`). **AI1 and AI1b built 2026-12-25; AI2 run: 0 of 50 pass, and none on real companies alone. Closed.**

## What it is

The repo is one person's 2019 Python version of a paper: Kakushadze, "101 Formulaic Alphas" (arXiv 1601.00991, 2016), with
WorldQuant's permission. Each formula turns daily prices and volume into a score that ranks stocks against each other.

| claim or fact | checked against the paper |
|---|---|
| real trading formulas, 80 live in 2015, author does not say which | the paper says 80 of the 101 were in production when written |
| "$30 billion hedge fund" | not in the paper; not checked |
| performance | median Sharpe 2.22 on WorldQuant's own data, **before any trading costs**; no out-of-sample test; the data are not public |
| how they were used | combined by the hundred, long and short, netted against each other. We hold a few stocks, long only |
| holding time | 0.6 to 6.4 days, median 2.1 |
| age | public since January 2016, so anyone could have traded them away since |

## The repo's code is not usable; the paper is

Read in the browser on 2026-12-24 (nothing downloaded from the repo, nothing run).

- **It sees the future.** `rank()` in `101Alpha_code_1.py` is meant to rank stocks against each other on one day. It ranks a
  value against its own whole history, later days included. Most formulas use it. Issue #4 ("Future data leakage") is open.
- **It overwrites its own prices:** `alpha001` writes into the close series every later formula reads.
- **The second file is worse:** correlation and covariance are swapped (issue #1), and issue #2 calls most of it incorrect.
  It is written for Quantopian, which has shut down.
- 18 formulas are missing in the first file and 24 in the second. No license is shown.

So the formulas come from the paper, written by us. **WorldQuant keeps all rights to them, and our GitHub repo is public:**
the formula file stays out of git (`data/external/`, ignored) and the repo holds only our engine, the tests and the results.

## What our data can compute

| group | formulas | status |
|---|---:|---|
| open, high, low, close, volume only | 50 | **AI1** |
| the same, but traded at the same close they are computed from (#53, #54) | 2 | left out: we buy the next morning |
| need the day's average price (VWAP), no industry data | 30 | AI4; we have no VWAP, (high + low + close) / 3 is a stand-in and would be labelled as one |
| need industry groups | 18 | wait: our only industry field is the SIC code in `sec_filings`; its coverage by date is unchecked |
| need market cap (#56) | 1 | wait |

(#42 is also a same-close formula and sits in the VWAP group; #48 in the industry group.)

## Stages

| stage | what | done when |
|---|---|---|
| AI1 | `alpha101.py`: the paper's operators (rank across stocks, rolling rank, correlation, decay) and the 50 formulas | every formula gives the same value for a day after all later days are deleted; hand-worked examples match |
| AI1b | prices as traded: each stock's splits and dividends, so the other 35 can be computed in the price people saw that day | the 35 run on it, and the $5 floor is compared on both prices |
| AI2 | one registered test of the 50, rules below | report written, every trial in `alpha_trials` |
| AI3 | passers get their single look at 2023+, then the stress battery, then paper trading from that day | recorded |
| AI4 | the 29 usable VWAP formulas, **only if AI2 finds at least one passer** | registered as its own test |

## AI1, built 2026-12-25: the engine, and what it found before any test

`alpha101.py` reads the paper's own formula language. All 50 formulas run. Deleting every later day changes no score
(`tests/regression/test_alpha101.py`; the operators also match hand-worked examples and pandas). The formula text is in
`data/external/alpha101/formulas.txt`, outside git; the repo and the database name a formula by number and hash.

The paper leaves four choices open. They were fixed before any result and are listed at the top of `alpha101.py`. The one that
departs from its text: `adv20` is the average volume in shares, not dollars. In dollars, #7 is the same number for every stock.

**Our prices leak the future into 35 of the 50 formulas.** `prices` are adjusted for later splits. A stock that will do a 1-for-10
reverse split next year shows ten times its real price today, so a formula that ranks price changes in dollars picks it because of
something that has not happened yet. Test (`--units`, 2016): quote half the stocks in another unit and count how much of each day's
top 20 stays. The bar, 95%, was set before the run.

| | formulas |
|---|---|
| at least 95% stays: safe on our prices | 15: #1, 2, 6, 7, 14, 19, 21, 26, 30, 33, 35, 38, 43, 85, 99 |
| less than 95% stays (23% to 92%): not testable on adjusted prices | the other 35 |

## AI1b, built 2026-12-25: prices as traded

`as_traded.py`: 5,507 stocks, 16.4M days, 2006 to now, from Yahoo's split list. Known closes match, and the price jumps by the split
ratio on 341 of 344 split days of stocks we could have bought. The other 35 formulas run on it.

The $5 floor was compared on both prices: ours lets in later losers and leaves out later winners, so every backtest here is about 0.1
points per 20 sessions too **pessimistic** (`docs/FINDINGS.md`, first section). Nothing was changed.

## The test (AI2), fixed before any run

- **Stocks:** common stock, at least $5 and $1M a day, dead companies included (`survivorship_backtest.py`).
- **Trade:** top 20 by score, buy at the next open, hold 5 sessions, sell at the open. One holding time, so 50 tries, not 200.
- **Windows:** 2016-2019 and 2020-2022, both after publication. 2023+ stays sealed until AI3.
- **Compared with:** random picks from the same stocks on the same dates, at the measured live fill.
- **Pass:** profit above zero and above the random picks in **both** windows, and p <= 0.05 in 2020-2022 after correcting for
  all 50 (Holm).
- The formula's direction is the paper's. A formula that loses is not flipped and tried again.
- No combining of formulas after seeing which ones worked. A combination would be a new registered test.

**What this left open, settled 2026-12-25 before the run** (`alpha101_run.py`, experiment `alpha101_v1`):

- **Prices.** The 15 safe formulas read our adjusted prices, the other 35 prices as traded. A split starts a stock's history afresh,
  so no window mixes two units; the stock then has no score until the window is full again.
- **The $5 floor** is on the price people saw that day, for all 50. No price as traded: not bought.
- **Every session** buys a new top 20 with a fifth of the money. Fewer than 20 scores: no trade that day.
- **Random picks** are the average of every stock the formula could score that day, at the same opens. That is what random picking
  earns on average, without dice.
- **Costs, both sides alike:** the cost model, and each buy filled 0.4% worse than the open (the measured live gap).
- **Gains over five sessions count for at most +100%**, both sides alike: beyond that it is usually a wrong price. A stock with no
  open on the way out is sold at its last close.
- **The p-value** counts the daily difference in value, one observation a day (Stage AJ1: the only count that keeps its promise).
- **Power:** a p of 0.05 after 50 tries needs a daily t of about 3.1. In three years that is a Sharpe near 1.8 over random picks. A
  smaller edge would be missed: "no pass" means no large edge, not no edge.

## AI2 result, 2026-12-25: 0 of 50 pass

`reports/alpha101_2026-12-25.md`.

- **None makes money after costs** in either window. 10 beat random names in both, the best by 0.33 points per five-session trade (#60);
  the lowest corrected p is 0.52 (#99).
- **About half lose clearly to random names,** by up to 1.9 points. They pick extremes, mostly yesterday's biggest movers.
- **A flaw in the test, found while checking that.** In 2020-2022, 31% of the stocks on offer were synthetic dead companies, and they made up about
  half of the 20 biggest daily losers. Their prices are generated, so no real pattern can be in them. On real companies alone, buying
  yesterday's 20 biggest losers makes -0.20% in five sessions before costs instead of -1.30%.
- **The follow-up** (`alpha101_real_v1`, registered before running) repeats the test on real companies only. Those are the survivors, which
  flatters it: it can show that nothing was missed, not that a formula works. A formula meeting the rule there would be a lead.

## Real companies only, 2026-12-25: 0 of 50, no lead

`reports/alpha101_real_2026-12-25.md`.

- **None makes money after costs in either window**, although only survivors are in it. The least bad is #60 (-0.18% and -0.26% a trade).
- 31 of 50 are ahead of random names in both windows, so the clear losses above did come from the synthetic companies.
- Nearest to the rule: #26, ahead by 0.17 and 0.30 points a trade (t 3.3 and 2.9, corrected p 0.10). It still loses 0.2% a trade: what it
  gains is smaller than what a five-session trade costs.
- **AI3 and AI4 stay closed.** Holding #26 for longer would be a new idea chosen after seeing this result; it is not planned.

## Expectation

Low. Five-day price patterns are the most crowded kind, the paper's figures are before costs, and Stage Q already
paper-trades 36 strategies with 1-5 day holds. The value is a set of independent published rules with fixed settings, which is what
the strategy shortlist needs. Nothing here touches real money: a passer reaches a slot only through the rotation and a battery PASS.
