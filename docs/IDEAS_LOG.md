# Ideas log

External ideas the owner shares for review. Each entry: what it is, what we take,
what we do not, and why. Nothing here changes live trading. Adopted items are
tracked in the plan they attach to (currently Addendum F, Stage AB).

## 2026-10-13 #1 — "24/7 autonomous crypto trading agent" prompt (screenshot)

**What it is.** A social-media prompt for a 24/7 crypto agent: an LLM "brain" does
research and code; a fast "reflex" model (a product called Jev) scores every
candle from an order-book snapshot in ~81 ms; hard risk limits live in code; the
system rewrites its own decision schema every night; a build harness (AgentKit,
agenkit.xyz) is to be installed into Claude Code. Promotional. The products and
latency claims are unverified; no site was opened and nothing was installed.

**Does not fit this system.**
- Order-book / millisecond trading. We trade US equities on daily bars through
  market orders, and crypto is gated off with a measured ~1.9% round-trip spread,
  which kills any high-frequency edge. We have no order-book feed.
- Nightly self-rewrite and auto-ship of the live decision logic. That is the loop
  that produced this project's measurement artifacts (selection on the same data,
  1.05M-trial search, now frozen), and live changes need owner approval.
- An LLM in the live order path emitting "calibrated probabilities". No evidence
  they are calibrated; our policy keeps LLMs out of execution.
- Fractional-Kelly sizing. It needs a trustworthy edge estimate; we have none yet,
  and overestimated edge makes Kelly overbet. Stock slots stay fixed $20.
- Narrative / tokenomics "asymmetric setups". Untestable and bias-prone.

**Already how we work (confirms the design).** Hard limits in code and outside the
model (`risk_engine.py`, `killswitch.py`, `config/risk.yaml`); brain/reflex split
(research factory vs execution layer); typed signal schema (`signals.py`); "survive
over looking profitable" is the project's standing caution.

**Adopted, attached to Addendum F.**
1. **Calibration of the ranking itself** (Phase B3/F): compare each strategy's
   predicted per-20-session return with what it later realised, as reliability
   bins plus a Brier-style score, not only a mean. Parts exist
   (`degradation.py`, `live_feedback.py`, `model_calibration.py`); extend, do not
   rebuild.
2. **A mandatory "WHAT COULD BE WRONG" section** in every audit report and weekly
   digest, listing the strongest argument against the headline finding.
3. **Nightly review stays measure-only**: read fills and misses, report; never
   rewrite live logic automatically.

## 2026-10-13 #2 — Quantpedia strategy encyclopedia + "test it" recipe (social post)

**What it is.** Pick a published strategy from Quantpedia (free tier), have an AI
build and backtest it, re-run only on data after publication, re-run on a market
the paper never touched (crypto pairs), verify on TradingView, incubate 1-3
months. Claims 1,368 strategies run in 2 hours, 277 passed.

**Already how we work.** Steps 1, 3, 4 and 6 are Stage O (Knowledge Factory:
reproduce first, then declared variants), Stage L (post-publication evidence only,
adopt at t > 3), Stage AA (Chan's Kalman pairs: fail after publication) and paper
incubation before any slot. Quantpedia is already a rule-description source for a
few curated entries (calendar effects, payday anomaly: all rejected net); it is not
bulk-ingested.

**Red flags.**
- "277 of 1,368 passed" (20%) is a multiple-testing warning, not a result. Here 94%
  of 1.05M search trials were net positive in backtests and none showed a durable
  edge; the pass rate says the bar is low.
- Step 5 (try 3 crypto pairs) is a new search over many markets; "a rule works on a
  coin nobody applied it to" needs the trial count charged. Crypto here also costs
  ~1.9% round trip, and buy-and-hold beat every crypto trend variant.
- TradingView verification is redundant: our simulator already fills at the next
  open, includes costs and models dead companies.
- tradingkit.com plugin: unverified third-party tooling; not installed.
- Quantpedia's paid library and terms: bulk copying may be restricted. Check terms
  before any scripted ingestion; the free tier is for reading.

**Adopted (attach to Addendum F, Phase E1/E2).**
1. **Out-of-universe replication as a prior, counted honestly**: when a documented
   strategy passes after-publication, one pre-declared replication on a different
   market or period counts as extra evidence, and every market tried is added to
   the trial ledger.
2. **Record each strategy's publication year** in `knowledge_library` so the
   after-publication window is computed, not typed (partly exists in Stage L).
3. **Pass-rate sanity line in reports**: show the share of tested strategies that
   pass beside the share a random-rule control passes (`random_control.py`).

## 2026-10-13 #3 — "Rising yields + rising dollar: plan for the worst case" (social post)

**What it is.** A macro-fear post. Claims: 10Y yield and dollar both rising; a -57%
crash followed a similar setup; "something underneath" is the trigger (private-credit
withdrawal gates, record auto-loan and office-CMBS delinquencies, 16-year-high
corporate bankruptcies, a narrow S&P held up by a few mega-caps, six small bank
failures in 2026). Advice: raise cash gradually, hold short Treasuries or the 10Y,
watch the mega-cap leaders (NVDA, AAPL, MSFT) for a breakdown, avoid junk / zombie
companies, favour quality over momentum, do not short the top, write a plan for
-10/-20/-30% before it happens. **All figures in the post are its own claims and are
unverified here.** The framing ("most important post you'll ever see",
"multi-millionaire") is promotional; one remembered crash is one path.

**Not for this system.** Personal portfolio advice (cash, Treasuries, buying the 10Y)
is not something this project decides or Claude advises on: the system trades $20
slots in one account and touches none of the owner's other accounts. Narrative
"triggers" cannot be tested. "Raise cash when leaders crack" is market timing; the
project's own regime test (bear-market entry rule, 2006-2026) found entries below the
200-day average did better, not worse.

**Useful as testable questions (all read-only, nothing live).**
1. **Rate and dollar regimes.** `regimes.py` has SPY, volatility, crisis and a fixed
   T-bill rate regime but no yield-trend or dollar-trend regime. Add pre-declared
   10Y-trend and dollar-trend regimes from free FRED series and report forward and
   backtest results per regime. Descriptive only: few independent episodes, so it
   gates nothing. (Addendum F Phase F.)
2. **Credit-event survivability.** Show each live slot holder and the seven positive
   families under the existing worst-case survivorship mode (`zero`: every death
   -100%) beside the as-is score, since the post's thesis is more failures.
   (Addendum F Phase D1.)
3. **Drawdown playbook + stress replay.** Write down what the system does at SPY
   -10/-20/-30% (ATR stops, no shorts, daily-loss and drawdown kill switches, idle
   slots stay cash) and replay the five slots through 2008, 2020 and 2022 with the
   existing windows. (Phase G.)
4. **Mega-cap leadership breakdown** as ONE pre-declared hypothesis in the knowledge
   library (HYPOTHESIS, no parameter variants), tested like any other. Low priority.

**Already in place.** No shorts; quality and low-debt factors in the factory
(profitability, Piotroski, debt reduction); $100M market-cap and $1M/day liquidity
floors that exclude most zombie micro-caps; kill switches at $15 / 15% daily loss and
35% drawdown.

## 2026-10-13 #4 — "Technical analysis taxonomy: price breaks come before indicators" (social post)

**What it is.** A tour of technical-analysis schools (Dow, candlesticks, chart forms
such as necklines and head-and-shoulders, Elliott, Wyckoff, Gann, "chip" cost
clustering, indicator schools). Claim: price itself (a neckline or prior-high break
on volume) is the fastest signal, KDJ/RSI crosses next, MACD slowest; indicators
confirm, they do not time. The author left technicals for news and fund-flow
direction.

**What this tests, and what we already have.** "Breakout on volume" is already
several paper-tracked families (`breakout_52w`: near 52-week high + volume ratio,
`volatility_breakout`, `kf_breakout`, `momentum_volume`; Donchian seeds). Forward
paper record, whole history, plain trade-level t (iid, so overstated):

| family | n | mean net / trade | t |
|---|---:|---:|---:|
| breakout_52w | 121 | -4.96% | -7.0 |
| volatility_breakout | 345 | -4.82% | -8.1 |
| kf_breakout | 183 | -4.20% | -18.9 |
| momentum_volume | 207 | -4.02% | -9.4 |

The "fastest signal" is the most negative group in the forward record. Speed of
confirmation is a latency claim, not an edge claim: arriving earlier at a crowded
entry costs more, not less. The families that are positive forward are pullback /
reversal / momentum, the opposite of chasing a break. (Subject to Addendum F audit.)

**Not adopted.** Necklines, head-and-shoulders, Elliott, Wyckoff and Gann have no
agreed mechanical definition, so each backtest hides many choices (researcher
degrees of freedom). Only a single pre-declared mechanical definition would be
admitted, as one hypothesis with no tuned variants. Candlestick patterns likewise.

**Possible, low priority.**
1. "Chip" cost clustering (volume-at-price, share of volume traded below the current
   price): computable from daily OHLCV as ONE pre-declared hypothesis in the
   knowledge library; the exact definition must be written before any result.
2. Fund flows (ETF share-count changes) as a Stage O data candidate; needs a
   point-in-time free source first. News is not usable yet: headline dates in the
   FINSABER set are unverified.

**Data-integrity leads found while checking (for Addendum F Phase A2 / D2; nothing
changed).**
1. **Corporate actions booked as losses.** Four paper trades in `CTVA` (four funds)
   show entry 78.5-79.5 and exit 12.57 within a week, about -84%. The prices table
   now holds a back-adjusted series (11.7 on 09-28), so an unadjusted entry price was
   compared with a post-event exit price. Likely a spin-off; the true loss is near
   zero. Any split or spin-off during a hold can do this. Check how many paper trades
   span a corporate action and how they move family means.
2. **Duplicate observations.** The same ticker/date trade appears once per fund (KOD
   +170% 09-24 to 09-28 appears three times in `lab_search` alone). This is the
   effective-n problem the audit already names, now with a concrete example.
3. **Recompute mismatch.** A plain recompute from `paper_trades` over all history
   gives momentum +2.04% (t 4.2, n 416) and st_uptrend_pullback +0.36% (t 1.5, n 627)
   against the funnel's +2.69% and +1.13%. The cut (window, dedupe, definition) is
   unknown. This is exactly the A1 reproduction step; unresolved.

## 2026-10-13 #5 — "How to make money in stocks (full guide)", @SRxTrades on X (link; read in the browser pane)

**What it is.** A Qullamaggie-style momentum-breakout swing system, ending in a
sales pitch for a paid "live swing trading challenge" (not opened). Rules:
1. Market filter: SPY/QQQ above the 8/21/50 EMAs = full size; chop = smaller size.
2. Scan: price > $3, market cap > $300M, volume > 500k, up on the day, ADR > 2%,
   price above 8/21/50 EMAs; sort by volume; keep a 4-5 name focus list.
3. Setup: tight base / pennant, volume drying up, above the averages; prefer daily
   or weekly charts; first or second "staircase" of a hot theme.
4. Entry: break of a repeatedly rejected resistance level on volume (5-15 minute
   entry), or an "undercut and reclaim"; stop at the low of the day.
5. Exit: trim 1/4 at a big resistance level and move the stop to breakeven, 1/4 on a
   close below the 8 EMA, 1/4 below the 21 EMA, the rest below the 50 EMA.
Claims: "made millions", NVDA / SMCI / TSLA / ARM / DELL caught. Unverifiable and
selected winners.

**What we already test, and how it differs.** Our `breakout_52w` (near the 52-week
high + volume ratio, fixed 10-20 day hold, ATR stop) and `volatility_breakout`
(volume surge + positive 10-day move) are NOT this setup. `volatility_contraction`
(low ATR z-score, above the 50-day) is the closest "tight base" analogue. Forward
paper record (whole history, plain iid t, overstated; ~15 sessions of one market):

| family | n | mean net / trade | t |
|---|---:|---:|---:|
| volatility_contraction | 97 | -3.43% | -4.0 |
| breakout_52w | 121 | -4.96% | -7.0 |

So the closest versions we run are negative. The post's distinctive parts are not
tested here: a resistance-level trigger, 8/21/50 EMA features (we have only SMA 50 /
200 and ATR), the trailing-EMA / quarter-trim exit, and market-regime sizing.

**Why parts cannot run as written.** Intraday 5-minute entries with a stop at the
low of the day are day-trade style; the account is limited margin with 3 day trades
per 5 sessions, trades via 5-minute cron and market orders, and slots hold one $20
position with no partial trims. The edge claimed lives largely in that intraday
entry. "Hot theme", "macro tailwind" and "clean structure" are discretionary.

**Evidence we do have on the exit idea.** The registered exit sweep (P2-P3) found
early profit-taking (5-10% targets, 2-3 ATR trails) lowered net per trade; only a
wide +20% target helped, on one strategy. That fits "let winners run" but is not a
test of closing-basis EMA trailing.

**Adopted (attach to Addendum F Phase E; one pre-declared version, no tuned
variants, counted in the trial ledger).**
1. **One Stage O reproduction** of the daily-bar mechanical core: above 21 and 50
   EMA, contraction (ATR z-score) then close above the prior N-day high on volume,
   next-open entry, exit on a close below the 21 EMA. Needs EMA features added to the
   daily panel first.
2. **Exit experiment**: add closing-basis EMA-trail exits to `exit_rules` and run on
   existing slot strategies, same adoption rule as P2 (wins the window and most
   blocks).
3. **Market-trend regime**: report families by "SPY above 21 and 50 EMA" vs not, next
   to the rate/dollar regimes in entry #3. Descriptive only.
Not adopted: the intraday entry, theme / focus-list picking, options leverage, the
paid course.

## 2026-10-13 #6 — "Claude has a Stock Trading Mode: 9 prompts" (@AiWithIqra thread on X)

**What it is.** A 10-post thread (read in the browser pane; X shows each reply only
to its first ~250 characters without logging in, and I did not sign in, so the
tails of the prompts are not read). Claim: Claude has a "Stock Trading Mode" that
can "research and trade literally any stock". The nine prompts are ordinary
equity-research templates: (1) company snapshot, (2) fundamentals table (growth,
margins, EPS, free cash flow, debt, ROE), (3) latest earnings vs guidance, (4)
valuation (P/E, EV/EBITDA, P/S, FCF yield, DCF), (5) score three competitors 1-10,
(6) catalyst and risk map with low/medium/high probabilities, (7) bull / base / bear
cases, (8) technical analysis (trend, support/resistance, 20/50/200-day), (9) a
decision checklist (portfolio size, risk tolerance, maximum loss). The one reply
(a CFA) calls the "mode" nonsense.

**Assessment.** I know of no Claude "Stock Trading Mode"; this is a prompt list
presented as a hidden feature. Claude does not place trades on its own: in this
project orders go through code (signal, risk engine, kill switches, broker), never
through a model. The prompts themselves are reasonable discretionary research
templates and worth nothing as an edge: they produce narrative, and an LLM given
"current financial data" without a data feed can invent figures (prompt 8 correctly
says to use live data only if verified).

**Map to what we have.** Fundamentals and valuation (2, 4): `value_metrics.py`,
the valuation engine, value score and Value Fund. Earnings (3): `sue_features.py`
and the `earnings_surprise` family. Technicals (8): the 20 indicators and families.
Checklist and max loss (9): `risk_engine.py`, ATR stop plans, the $25 order cap,
daily-loss and drawdown kill switches. Scores 1-10 and probability words (5, 6, 7)
are not calibrated numbers and cannot be backtested.

**Adopted.** None for the system. Reaffirmed rules: no model in the order path;
LLM text becomes a strategy only when it is turned into explicit, pre-declared
mechanical rules and tested like everything else (the `knowledge_extract.py` path
with its verification pass); no scheduled job calls an LLM. For the owner's own
research on individual stocks outside this system, the templates are fine as a
starting point, with every number checked against the filing.

## 2026-10-13 #7 — NQ 3-minute choppy-market dip-buy rules (screenshot, no source or results shown)

**What it is.** Rules only: Nasdaq-100 futures (NQ), 3-minute candles, 9:00-11:00 CT,
long only, one position. Trade only when the Kaufman efficiency ratio of the last 15
closes is <= 0.35 (choppy). One second after each candle closes, rest a buy limit at
close - 1.0 x ATR(14); fill only if price trades one tick THROUGH the limit; cancel
after 9 minutes. Target the middle of the signal candle; stop 1.5 x ATR below the
fill; time stop 15 minutes after the fill; flat at 11:00 CT. Modelled with one tick of
slippage on stops and market exits, and "the losing move assumed first inside each
second". No results, sample size or source are in the image.

**Does not fit as written.** NQ is a futures contract: our broker path has no
futures. Three-minute, two-hour-window trading is day trading: the account is
limited margin with 3 day trades per 5 sessions. Robinhood dollar (fractional)
orders are market orders only; a resting limit order needs whole shares, impossible
at $20 slots in most names. Minute history here is 132,555 bars, 20 names, since
2026-09-17 (about 16 sessions), too short to test an intraday rule.
Five parameters (0.35, 1.0, 1.5, 9 min, 15 min) with no stated derivation look
tuned; without the trial count and out-of-sample result it is a hypothesis, not
evidence.

**Worth keeping: the modelling honesty.** Fill a limit only on a trade THROUGH the
price, assume the adverse move happens first inside a bar, charge slippage on stops
and market exits, cancel unfilled orders. These match this project's stance (next-open
fills, gaps booked, costs in every trade). A search of `intraday.py` shows no
equivalent rule for its same-day SHADOW book; confirm when Addendum F audits D2.

**Adopted (attach to Addendum F).**
1. **Choppiness regime.** There is no efficiency-ratio code in the repo. Add a
   pre-declared 15-day Kaufman efficiency-ratio regime (<= 0.35 choppy) on daily
   bars and report each family by it, next to the rate / dollar / SPY-EMA regimes.
   Our forward-positive families are reversion and pullback types, the kind of
   strategy this regime is meant to favour. Descriptive only, gates nothing.
2. **Limit-entry experiment, research only.** For the reversion families, compare the
   next-open fill with a limit at prior close - k x ATR filled only on a trade-through,
   counting missed trades (adverse selection: fills cluster on falling days). One
   pre-declared k, no sweep.
3. **Intraday simulation rules.** Before any same-day strategy is believed, give
   `intraday.py` the three rules above (trade-through fills, adverse-move-first,
   slippage on stops).
Not adopted: futures, the 3-minute window, live limit orders, the numeric parameters.
If the original post had a backtest, share it; the numbers matter more than the rules.

## 2026-10-13 #8 — "The Deflated Sharpe Ratio: Separating Genuine Skill from Backtest Luck" (one-page explainer, after Bailey & Lopez de Prado 2014)

**What it is.** A two-column summary: with many trials the best Sharpe is inflated
by selection; SE(SR) ~ sqrt((1 + SR^2/2)/T) (Lo 2002); expected maximum of N
skill-less Sharpes ~ sigma * sqrt(2 ln N); the Deflated Sharpe Ratio compares the
observed Sharpe with the luck benchmark SR0 and adjusts for skew and kurtosis; a
three-layer audit: deflated Sharpe, out-of-sample holdout, Monte Carlo reshuffling
of the trade sequence.

**Checked.** Formulas (1), (3) and (4) match the published ones. **One number in the
text is wrong:** "one million zero-edge strategies over a one-year sample: best
Sharpe near 1.7". The formula gives about 4.9 (exact expected maximum 4.87,
sqrt(2 ln N) = 5.26); 1.7 corresponds to only ~4 trials. The correct figure is a
stronger version of the paper's own point. Also unstated: formula (4) needs Sharpe,
skew and kurtosis in the same per-period units as T, and N should be the EFFECTIVE
number of independent trials, not the raw count (ln N grows slowly but the choice of
N moves the bar a lot, below).

**What we already have, and the gap.** `promote.py` implements the deflated Sharpe
(Euler constant, expected maximum) and applies it at the Lab ladder's sealed-holdout
stage; `multiple_testing.py` keeps the trial counter, an `effective(total, unique)`
count and `noise_max_sharpe`. A search finds NO deflation or multiple-testing use in
`funnel.py`, `ranking.py`, `slots.py`, `factory_pipeline.py` or `strategy_health.py`.
So the forward-positive families, the ranking and the live slots are not deflated at
all; this is exactly the Addendum F A4 question and the answer is "not connected".

**Why it matters for the seven families (noise-only expected maximum of N independent
standard-normal t-stats; 95% = the level the max exceeds 5% of the time):**

| N (independent tests) | expected max | 95% threshold |
|---:|---:|---:|
| 88 (families) | 2.49 | 3.25 |
| 170 (honest simulator shapes) | 2.71 | 3.43 |
| 1,405 (specs) | 3.35 | 3.97 |
| 127,652 (unique Lab structures) | 4.44 | 4.93 |
| 1,000,000 (raw trials) | 4.87 | 5.32 |

Reported t: kf_mean_reversion 2.9, bollinger_reversion 3.2, st_momentum_1d 3.4,
st_uptrend_pullback 3.7, momentum 4.8, kf_seasonality 7.1, lab_search 17.2. Even with
the generous N = 88, two to three of the seven fall inside the luck range; with
N = 1,405 the first four do. This is BEFORE correcting the iid-trade standard error,
which makes every t smaller. The `lab_search` family alone drew from ~127k unique
structures, so its relevant bar is ~4.4-4.9; 17.2 clears it only if the dependence
correction leaves it above that. Indicative, not a verdict: N is uncertain and the
families are not independent.

**Adopted (Addendum F A3/A4/B3).**
1. **Deflation column in the funnel and ranking reports** (not a gate): each family's
   t and each strategy's per-trade score beside the noise-maximum for the stated N,
   shown for three N values so the sensitivity is visible.
2. **Effective N** from `multiple_testing.effective`, documented, never the raw trial
   count.
3. **Units**: deflate on per-period (daily portfolio) return series, with skew and
   kurtosis from the same series; do not mix per-trade means with annualised Sharpe
   (the project already hit this trap in `degradation.py`).
4. **Monte Carlo layer**: block-bootstrap / reshuffle each family's trade sequence for
   fragility of the equity curve, as the paper's layer (iii).
5. Heavy tails first: the skew and kurtosis terms are meaningless while corporate-action
   artefacts (entry #4, CTVA) sit in the data; clean those before computing DSR.

## 2026-10-13 #9 — "LEAPS are the best way to grow a small account" (social post, lead-magnet)

**What it is.** A claim that buying one LEAPS call (12+ months, leveraged exposure to
100 shares, defined maximum loss, no margin, no weeklies) is the best route for a
small account; results quoted: IREN +500%, HOOD +300%, NVDA +200%, META +59% in
under five months. The actual entry and strike / expiry rules are withheld behind
"comment LEAP for my cheat sheet" (not engaged). Nothing testable is stated.

**Assessment.**
- The quoted results are four large winners of a strong period, chosen after the fact;
  no losses, trade counts or total P&L are shown. A LEAPS gain is the underlying's
  move times leverage, less time value; leverage amplifies a stock bet in both
  directions and creates no edge of its own.
- "Defined maximum loss" means up to 100% of the premium; the post itself says
  mis-timed LEAPs "bleed to zero".

**Hard limits here.**
- **No LEAP data.** `option_quotes` has 6.9M rows, 702 symbols, 2020-01-06 to
  2026-10-09, but the longest expiry in it is 77 days; zero rows are 330+ days out.
  No LEAPS strategy could be backtested; all nine option strategies use 7-60 day
  windows.
- **Contract size vs account.** One NVDA or META LEAPS call costs thousands of
  dollars. The account is ~$86, the options paper stake is $100 a trade, and
  `books.py` already rejects a contract costing more than `max_contract_cost_usd`
  ($100). Only sub-$1.00 premiums fit: deep out-of-the-money lottery tickets, the
  opposite of the post's description.
- Owner rule (09-27): long single-contract options only is allowed in principle; real
  orders stay off (`allow_options: false`, no option level, no strategy proven).
- Our short-dated option paper strategies lose (-1% to -27% per trade over
  2020-2026), consistent with the research on buying options.

**Adopted.** Nothing now. One ordering rule for Addendum F: leverage via options is
considered only AFTER the underlying stock signal has an audited edge, then tested as
"same signal, stock vs LEAPS stock-replacement", which needs a LEAPS-length data
source first (add to the data wish-list; the current DoltHub pull stops at 77 days).

## 2026-10-13 #10 — "SpaceX AI-bottleneck suppliers: 5 stocks that can 10x" (X post, cut off after item 1)

**What it is.** A stock-pick promo: a quote attributed to Elon Musk (the "easiest way
to get rich is to buy the AI bottleneck suppliers to SpaceX"), then "5 stocks that can
10x", of which only "1. $RKLB" was shared. The Musk statement is unsourced and
unverified here.

**Facts checked in our data.** `SPCX` (Space Exploration Technologies Corp., NASDAQ,
common stock) and `RKLB` (Rocket Lab) are both in the symbol directory. SPCX has 83
daily bars (2026-06-12 to 2026-10-09), so it is a ~4-month-old listing: no 200-day
average and little point-in-time fundamentals, which means most of our strategies
cannot score it. RKLB has 1,475 bars since 2020-11-24.

**Assessment.** A "can 10x" list is a theme pick: discretionary, selected after the
theme is already popular, with no rule, no entry or exit, no loss case and no track
record. Whether to own any named stock is the owner's own decision and not something
Claude advises on; the system picks by pre-declared rules through its ranking, not by
themes. A hot-theme "second-order beneficiary" idea could in principle be tested as an
event study around a large IPO, but the sample is one event, so nothing is
statistically testable.

**Adopted.** Nothing. If the full list is wanted for the record, paste it; it would be
filed as theme picks, not tested.

## 2026-10-13 #11 — "SETS Machine: self-evolving trading system kills 97% of its strategies" (X post + GitHub README, github.com/Shelpid/SETS)

**What it is.** A browser-only genetic algorithm that breeds long-only grid-DCA BTC
strategies (8 genes: family, lookback, entry z, grid levels, spacing, size multiplier,
take-profit, stop). 96 per generation: 8 random newcomers + 80 offspring; train on
70%, judge on the last 30%; gate: out-of-sample return > 1%, drawdown < 10%, >= 3
trades, win rate >= 50%; four species with quotas; the winner paper-trades, sized by
Kelly. Post says a generation takes 5 seconds. The repo README (read via fetch; nothing
cloned or run) is far more modest than the post: MIT, 257 stars, 1 commit, 2,399
hourly candles (~100 days), 30-day out-of-sample window, 0.04% fee per fill,
next-bar-open execution, adverse-first intrabar fills, no slippage, "a research toy,
not a trading bot to connect to real money". Its own results: out-of-sample +7.3% to
+8.4% over 50 generations on three seeds versus +11.4% for buy-and-hold on the same
window, and it says so.

**It is our Strategy Lab, minus the controls we added after it failed us.**
- Same loop (breed, backtest, select, repeat). We ran it to 1.05M trials, found six
  measurement artifacts, and froze it.
- The 30% holdout is reused by every generation, and the leader is chosen from gate
  passers, so the "unseen" data is consumed by selection (the README admits its numbers
  are optimistic). Our sealed holdout is evaluated once per strategy, enforced in code.
- At 5 seconds a generation the trial count passes a million in about a day; a
  noise-only maximum at that N is ~4.9 standard errors (entry #8). A 30-day, >1%
  return gate is passed by luck constantly.
- Gate "win rate >= 50%" plus a size multiplier up to 2x per grid level selects
  martingale-like grids: many small wins, rare large losses, a tail the 30-day window
  has not shown (the README concedes wide stops simply were not hit).
- Kelly sizing from a backtest edge estimate overbets when the edge is overestimated.
- Single asset, single history, ~100 days: no survivorship test, no cost stress.
- The "$650K quant" line and "kills 97%" are marketing; a high kill rate means the
  bar is low or the search is huge, not that the survivors work.

**What is good in it (and already ours).** Honest comparison with buy-and-hold
(we require it for pair funds); next-bar-open fills and adverse-first intrabar
ordering (matches entry #7); species quotas (our family caps, built after the search
collapsed to one structure); transparent gene inspection.

**Adopted.**
- Nothing for the live system; the evolutionary search stays frozen.
- If it is ever unfrozen (owner's edit), carry over: niche quotas by structure family
  inside the population, adverse-first intrabar ordering, and a fixed one-look holdout
  - not a reused 30% split.
- Not adopting: running or importing the open-source code (untrusted, BTC grid
  strategies, crypto gated off), the win-rate gate, Kelly sizing.

## 2026-10-13 #12 — Crypto research-analyst prompt (screenshot; the research half of entry #1's prompt, stand-alone)

**What it is.** A structured prompt: act as a skeptical crypto analyst; read the market
regime (BTC/ETH trend, dominance, stablecoin liquidity, funding, open interest);
build a broad candidate set and cut it to 5-10 finalists; per asset cover supply,
unlocks, insider allocations, revenue, fees, TVL, users, on-chain flows and
competitors; separate confirmed catalysts from speculation; argue the bear case;
output a comparison table with a "Research Score"; cite dated primary sources, never
invent metrics, separate fact from interpretation; end with "WHAT COULD BE WRONG
ABOUT?".

**Assessment.**
- It is a way to write a research memo, not a way to find an edge. The output (a
  score, a thesis, "asymmetric" opportunities) is narrative; nothing in it can be
  backtested, and picking 5-10 finalists from a broad set after reading the same
  data is itself a selection step with no trial count.
- A model without live data tools will fill the table with plausible but invented
  numbers; the "cite sources, never invent" rule only works with real retrieval and a
  human or code check against the source.
- No point-in-time history exists for most of it (unlock schedules, TVL, holder
  concentration as known on past dates), so it cannot be tested on the past.
- Crypto is gated off here (`allow_crypto: false`), costs ~1.9% round trip, and
  buy-and-hold beat every trend variant we tested; we hold no on-chain data feed.

**Good habits in it (already ours or already adopted).** Skepticism first; write what
evidence would invalidate the thesis before acting (our registered experiments state
the failure criterion before any result); separate facts from interpretation; dated
primary sources; a closing "what could be wrong" section (adopted from entry #1 for
all audit reports and the weekly digest).

**Adopted.** Nothing new. When Claude or DeepSeek writes the Addendum F audit report,
use this prompt's reporting rules: every figure with its source file or query and
date, facts / inferences / unknowns in separate labelled sections, and the closing
"What could be wrong" section. No crypto research is started.

## 2026-10-13 #13 — "ChatGPT is a stock trading genius: 7 prompts to automate stock trading" (@ZunairaSaeedAi thread on X, read in the browser pane)

**What it is.** Seven prompt templates (tails of some cut off by X without a login):
(1) trading idea generator: "5 high-probability setups" with entry, targets, stop,
risk/reward; (2) technical analyst: buy / hold / sell from daily and weekly charts;
(3) news to implications: "expected price variation range, recommended positioning";
(4) "perform a backtest" of a named strategy and report success rate, profit factor,
drawdown; (5) portfolio risk manager: weak points, hidden correlations, a hedge for a
20% fall; (6) journal analyzer: review my last 20 trades, find errors and give three
rules; (7) a timestamped daily trading-plan checklist. Same genre as entry #6; the one
reply calls it a scam.

**Assessment.**
- A chat model asked to "perform a backtest" (4) has no price data and no code run
  unless it is given both; the success rate and profit factor it returns are invented.
  Our rule: one backtester (`simulator.py`), real data, costs, next-open fills,
  dead companies, trial counts. Likewise "high-probability" setups, price ranges and
  buy / hold / sell calls (1-3) carry no calibration or track record.
- "Automate trading" is not what these do; they produce text a person then acts on.
  Here, execution is code behind the risk engine, never a model.

**Maps to what we have / are planning.** (5) correlated holdings: Addendum F C3
(correlation-aware slots, `strategy_diversity.py`). (6) trade review: `journal.py`,
`live_feedback.py` (expected vs actual, slippage, exit reason, regime); only ~10
closed live trades exist, too few to find "recurring errors". (7) the daily checklist
is the cron schedule plus the one-page report.

**Adopted.** Nothing. Reaffirmed: no model-generated performance numbers anywhere in a
report; every figure comes from a query or script that can be re-run.

## 2026-10-13 #14 — "Create your own mini hedge fund with Python" (@quantscience_ thread, 19 posts, read in the browser pane)

**What it is.** A beginner overview: what a hedge fund is; set a target return and a
tolerable drawdown (example: ~20% a year for ~10% drawdown; 100% a year brings 50-70%
drawdowns); diversify across asset classes (equity futures ES, oil CL); strategy types
(200-day-SMA momentum, Bollinger mean reversion, long/short pairs); a free Python stack
(OpenBB, pandas, NumPy, Zipline, Alphalens, VectorBT, Riskfolio, IBAPI); track
strategies grouped by market or aggressiveness. Ends with a YouTube series and a paid
live workshop. One reply lists what is missing: cross-validation, regime screening,
risk management, exit handling.

**Assessment.** Introductory; every item is already built here, usually deeper.
Nothing is tested or claimed beyond rules of thumb. The "return vs drawdown" pairing
is the useful habit. Futures (ES, CL) and shorting are unavailable on this account;
asset-class diversification exists as the ETF-rotation families and the (gated) crypto
funds. Tool list: Alphalens-style factor analysis is covered by `signal_decay.py` and
the funnel; portfolio optimisers (Riskfolio) need reliable expected returns we do not
have, so adding them would optimise noise; a new backtesting library would duplicate
`simulator.py`. No new dependency.

**Adopted.**
1. **Drawdown tolerance as an explicit owner input** for Addendum F Phase F: report
   maximum drawdown beside every return measure (already planned) and ask the owner
   once for the drawdown they can live with; today the only stated limits are the
   35% kill switch and $15 / 15% daily loss. No target is set, per the owner's 10-13
   ruling.
2. Nothing else. Paid workshop / courses not engaged.

## 2026-10-13 #15 — "This guy shared the code for his hedge fund's strategy live" (@quantscience_ video post)

**What it is.** A 2026-01-05 video (a code editor on screen; the video itself cannot be
read from text) captioned only "shared the code for his hedge fund's algorithmic
trading strategy live", followed by a workshop sign-up ad from the same account. No
strategy rules, results or code are in the post text; the one reply jokes that nobody
copies it.

**Assessment.** Nothing to evaluate: no rules, no numbers, no source. Same account as
entry #14 (course funnel). If the strategy matters, give the rules or a transcript and
it will be filed like the others.

**Adopted.** Nothing.

## 2026-10-13 #16 — "Stop telling ChatGPT 'act as an expert stock market trader'" (@HeyAmit_ thread, 9 prompts, read in the browser pane)

**What it is.** Nine better-written prompts than the usual list (compare #6, #13): business
and fundamentals breakdown with red flags; a 1-10 financial-health scorecard; technical
scenario mapping (bull / bear / neutral with conditions, "no buy/sell calls"); strategy fit
by investor style; a risk-first allocation framework (sizing, drawdown control,
diversification, no stock picks); news fact-versus-hype check; a reusable screening
system; a capital-protection checklist; a 10-minute daily routine. A reply: "if these
worked, you'd be on a yacht".

**Assessment.** These are research-memo and discipline templates, framed more soundly
(conditions instead of predictions, risk before picks), but they produce text, not a tested
edge; scores of 1-10 are uncalibrated and the models invent figures without data and
filings supplied. Everything maps to something we have: screening and fundamentals
(`value_metrics.py`, factory screens), position sizing and drawdown control
(`risk_engine.py`, stop plans, kill switches), the daily routine (cron + the one-page
report). No news feed here; the headline dates we hold are unverified.

**Adopted.** Nothing. The "conditions for each scenario, no calls" framing is the same
discipline as pre-declared entry and exit rules.


### Correction to entry #4, lead 3 (2026-10-13)
The "recompute mismatch" lead was wrong. `funnel.forward_families` uses the same formula as a plain recompute and reproduces
momentum +2.04% (n 416, t +4.2) exactly; the numbers compared had come from a week-old snapshot (momentum n was 331). The
retraction is recorded in `docs/ADDENDUM_F_PROFITABILITY_AUDIT.md`. The honest findings from the first audit pass (paper engine fills
at the signal-day close; `pnl_pct` is gross; 5-19 independent entry dates per family) are in the same appendix.


## 2026-10-21 #17 — Owner: "I want crypto built. It is perfect for intraday trading."

**What it is.** Intraday crypto trading through the existing Robinhood crypto path (Stage K is built, switched off).

**Assessment.** Checked against our own data before building: Robinhood's crypto buy price runs ~1.9% above its sell
price at the same moment (measured hourly since 2026-09-25, every coin), and a coin's median one-hour move is 0.2-0.5%
(Coinbase hourly bars, 2024-09..2026-10). Registered `crypto_swing_v1`: 0 of 18 breakout / momentum / dip rules held
12-48 hours make money at those prices (every cell loses 0.3-1.9% per trade, both halves). The four crypto paper
funds are -1% to -15% in four weeks.

**Adopted.** Nothing live. Intraday crypto would need a venue with much closer buy and sell prices.

## 2026-10-22 #18 — Owner: "Someone is making money on options — how are they doing it?" / "remove the $100 cap"

**What it is.** Research into who profits in options, then a re-test without the per-contract cap.

**Assessment.** The consistent winners are market makers (the buy/sell gap and order flow), volatility sellers (open-
ended losses; ruled out by the owner) and hedged quant books; retail buyers lose 5-14% around earnings (Bryzgalova,
Pavlova & Sikorskaya 2023; de Silva, Smith & So 2025). Our own quotes: contracts at or under $100 had a median gap of
72% of their price; backtest trades entered with a gap <= 5% averaged +2.1%, wide-gap ones -18% to -34%. Registered
`options_liquid_v1`: with no cap and tight gaps, 0 of 10 long call/put strategies pass (closest: insider-buying call,
+22%/trade, t 1.9).

**Adopted.** The $100 cap removed (2026-10-22). A 5% gap limit for paper is proposed, not approved.

## 2026-10-22 #19 — Owner: "Use fundamentals and value analysis to predict which stocks will beat earnings and then buy in the money calls"

**What it is.** Two steps: predict an earnings beat; buy an in-the-money call before the report.

**Assessment.** Registered `earnings_itm_call_v1`. Step one works out of sample (a walk-forward model's top fifth beat
69% of the time against 55%; last quarter's top-fifth surprise beats 73%). Step two fails: around a predicted beat the
stock moves only +0.28% against SPY over the week (t 0.9) — the predictable part is priced in (Martineau 2021 for large
stocks); actual beats move +1.2%, misses -1.7%. 16 model-selected calls lost 4.1% per trade; the free option data
covered 30 of 9,625 reports.

**Adopted.** Nothing. The missing input is analyst-consensus estimates (what the market expects), which the project
does not have historically.


## 2026-12-23 #20 — "Send this viral article to your GPT and find your AI money opportunity" (@JJBondBuilds, Chinese, read in the browser pane)

**What it is.** A prompt asking a chat model to read a ~10M-view article ("How people will make money with AI in 2027",
@dravenip) and pick three side businesses that fit the reader's skills, then a 7-day plan to a first sale.

**Assessment.** Career and side-business advice; nothing about markets, signals or risk. A reply calls it attention
arbitrage, which fits.

**Adopted.** Nothing.

## 2026-12-23 #21 — "JPMorgan's 2027 stock list" / "JPMorgan's 33 Value Picks, Explained" (@PathOfMen_ quoting @TheFinanceGuyyy, 4 images)

**What it is.** A promotional quote of four images listing 33 "value picks" attributed to JPMorgan. No link to a JPMorgan
publication; top replies say it is chat-model output and paid promotion.

**Assessment.** Unverified source and a one-off discretionary list: it has no history, so it cannot be backtested, and
"value picks" is what our own published-factor basket (published_basket_v1, PASS 12-17) already selects by rule. The only
honest test would be a forward paper fund of the 33 names from today, compared with the factor basket.

**Adopted.** Nothing yet. Can be paper-tracked as a 33-name basket if the owner wants (owner rule: paper-track ideas).

## 2026-12-23 #22 — "5 ways to make money with AI in 2027" (@loic_2002 article teaser)

**What it is.** Building apps, content and videos with AI, with a prompt to turn the article into 30 daily tasks.

**Assessment.** Not about trading.

**Adopted.** Nothing.

## 2026-12-23 #23 — Owner: option rules of thumb (expected move IV/16 etc., straddle/0.8, breakevens, time value, spread max loss/profit, rough theta)

**What it is.** Standard option arithmetic: expected moves from implied volatility, the straddle as a 1-SD gauge,
breakevens, time value, spread payoffs, a rough ATM theta.

**Tested** (`options_rules_v1`, `reports/options_rules_2026-12-23.md`). Accurate on our data (divisors within 0.8%,
straddle/0.8 = the implied 1 SD, rough theta 0.90 of the chains'); typical moves are smaller than implied but jumps make
realised variance larger than implied at daily and weekly horizons. As contract-choice rules: 0 of 9 strategies pass.
The one positive is the theta exit on longer-dated ATM signal calls (+3.5%/trade, both halves positive, t 0.81).

**Adopted.** The rules as functions (`options_rules.py`) and the theta exit (`exit_dte`) in the engine; nothing trades
(options remain off, and the account has no options approval).

## 2026-12-24 #24 — "6 quick stress tests that kill fake strategies" (owner-pasted post, no link)

**What it is.** Random permutation (beat 95% of 1,000 shuffled runs), 2x fees plus extra slippage, a one-bar signal delay,
a +/-20% parameter plateau, walk-forward across trend / chop / crash regimes, and a 50-100 trade live fill-vs-sim audit.

**Assessment.** Sound, and mostly built already: `robustness.py` has cost x2 / slippage x3, entry and exit +1 session,
+/-10% constants and regime splits; `audit_execution.py`, `live_feedback.py` and the live replicas cover fills. The gap is
where it runs: only the factory pipeline calls it, so none of the sleeves holding real money (Nasdaq GHM, factor basket,
Lab holders) went through it. Missing pieces: a per-strategy permutation p-value, costs at the measured live fill gap
(~0.4-0.7% per buy), +/-20% with a cliff check, one per-sleeve regime verdict, live vs paper per trade.

**Adopted.** Into the plan as Stage AG (`docs/STRESS_BATTERY_PLAN.md`, roadmap row AG). Built and run 2026-12-24
(`stress_battery.py`, registered `stress_battery_v1`): 1 of 4 real-money sleeves passes (the factor basket).

## 2026-12-24 #25 — "a $30 billion hedge fund's actual trading formulas are on GitHub" (X, @helicerat0x)

**What it is.** A link to `github.com/yli188/WorldQuant_alpha101_code`: Python for the paper "101 Formulaic Alphas"
(Kakushadze 2016, arXiv 1601.00991), short-term price and volume scores that WorldQuant allowed to be published.

**Assessment.** The paper is real and does say 80 of the 101 were in production. Its results (median Sharpe 2.22) are before trading
costs, on private data, for hundreds of formulas combined long and short; we hold a few stocks, long only. The repo's
code is not usable: its ranking looks at future days, one formula overwrites the prices the others read, and its own issues page says
most of the second file is wrong. 50 formulas can be computed from our data as they stand; 18 need industry groups and 1 market
cap. WorldQuant keeps the rights and our repo is public, so the formulas themselves are not committed.

**Adopted.** Into the plan as Stage AI (`docs/ALPHA101_PLAN.md`, roadmap row AI), written from the paper, one registered test
with the pass rule fixed first. **Done 2026-12-25: 0 of 50 pass, closed.**

## 2026-12-25 #26 — "the most expensive mistake in algorithmic trading is trusting a beautiful backtest" (X, @EA_ForexLAB)

**What it is.** Twelve ways a backtest misleads: overfitting, look-ahead, survivorship, selection bias, data snooping, too few
trades, unrealistic spreads, slippage, coarse data, no out-of-sample test, fragile settings, ignored regimes.

**Assessment.** A fair list, and ten of the twelve are handled: next-bar fills and `first_tradeable` (look-ahead),
`survivorship_backtest.py`, the append-only trial count and the one-look holdout (selection, snooping, out-of-sample), measured
costs, and the stress battery (settings, delay, years, regimes). Two are not fully:

- **Too few trades, counted as if independent.** The rotation's t treats every entry date as separate evidence, but trades held for weeks
  overlap and move together. Measured 2026-12-25 with random stock picks, which have no skill (2 per entry date, 2016-2026):

  | record | held | random picks above t 2.58 | above 4.12 (the rotation's bar) |
  |---|---|---:|---:|
  | 60 sessions | 5 / 21 / 60 days | 2.7 / 15.8 / 28.0% | 0.2 / 5.2 / 11.4% |
  | 120 sessions | 5 / 21 / 60 days | 0.8 / 7.3 / 19.8% | 0.0 / 0.3 / 5.3% |
  | 250 sessions | 5 / 21 / 60 days | 0.1 / 5.0 / 16.3% | 0.0 / 0.4 / 3.3% |

  So luck clears the bar far more often than the bar says, and worst for long holds on a short record.
- **Coarse data.** Backtests run on daily bars; minute bars go back only a short way. Known, and no cheap fix.

**Adopted.** The first gap, as Stage AJ in the roadmap: correct the rotation's t for overlapping trades. **Measured 2026-12-25:** only counting
profit by day keeps its promise; it runs beside the live count, and switching is the owner's decision (AJ3).

## 2026-12-25 #27 — Polymarket 5-minute Bitcoin market maker (X, @PolyDekos)

**What it is.** A bot said to have made $13,451 in a month on "Bitcoin up or down in 5 minutes". Before each round it turns $1,400 into
1,400 UP and 1,400 DOWN shares, then offers both sides for sale at a little over cost.

**Assessment.** Market making is a real business, but nothing here shows this one works.

- The proof is a cropped picture of winning rounds only and a shortened wallet link. Not verified.
- The numbers do not reconcile from the post: 33,831 fills averaging $4.48 is about $152,000 of sales, so $13,451 is 8.9% of it, while
  winning 54 rounds in 100 against a break-even of 52 is worth about 4%.
- The risk is left out: when Bitcoin moves, the winning side is bought from you and you keep the losing side.
- It does not fit us today: $1,400 a round against a $77 account, a venue we have no link to, no order-book history, crypto switched off.

**Adopted.** As research only, low priority (Stage AK): record the public order book for two weeks, with no account and no money, and
replay the rule on it. **2026-12-25:** no recording needed, finished rounds can be read back two months
(`docs/PM_MAKER_PLAN.md`). No account is opened and nothing is copied from the wallet.

**Result 2026-12-25: FAIL, declined.** Over 16,488 rounds the rule loses about 9 cents a share and round, and the best of eight versions
loses 3. The post's claim is not supported.

## 2026-12-25 #28 — "Paste this into Claude Opus 5.6 tonight" (X, @eng_khairallah1)

**What it is.** Eight pages of prompts that have Claude build a paper-trading bot: folder setup, a lead agent, a market scanner, a
strategy lab, backtest gates, a risk wall, a paper engine, scheduled night jobs. The linked article was not read.

**Assessment.** Sensible, and a beginner's version of what already runs here. No strategy and no results are offered.

| page | here |
|---|---|
| 1-2 setup, lead agent | `CLAUDE.md`, `.claude/agents/`, roadmap |
| 3-4 scanner, strategy lab | Knowledge Factory, Strategy Lab, every try logged |
| 5 backtest gates (last 30% tested once, 100+ trades, doubled costs, a second checker) | sealed holdout, stress battery; `reality-checker` agent, used by hand |
| 6 risk wall in plain code, stop file | central risk layer, `data/KILL_SWITCH` |
| 7-8 paper engine, night jobs, compare paper with backtest | paper funds, `daily.sh`, `degradation.py` |

Two things we lack: a rule must also **work on a second market**, and Claude is **blocked by settings from editing the risk limits** (here
only the written rules stop it).

**Adopted.** The second-market check, as Stage AL (**done 2026-12-25**: slot 3 holds, slots 1, 2 and 5 do not). The settings block is offered to the owner, since it is a
permission setting on the owner's machine. The prompts themselves are not run.

## 2026-12-25 #29 — "an ex-WorldQuant exec published 151 hedge fund strategies" (X, @qwinsi0x)

**What it is.** A link to `ThewindMom/151-trading-strategies`: 68 strategies from the 2018 book "151 Trading Strategies" (Kakushadze and
Serur) as small Python functions. One reply says most were tried and fail; it shows no evidence either.

**Assessment.** Useful as a checklist, not as evidence.

- The authors say the book holds no backtests or empirical studies. The post does not mention it.
- The README offers no market data, no backtest and no results.
- 16 of the 68 are already tested or answered here, 35 cannot be done in this account, 8 need data we lack.

**Adopted.** Nine new ones as eight tests on index and sector ETFs, Stage AO (`docs/BOOK151_PLAN.md`). Rules written by us from the book; the
repository's code is not used.

**Result, 2026-12-25.** 0 of 8 pass. Buying the funds that closed near their day's low beats random dates in both windows and still loses
money after costs.

## 2026-12-26 #30 — "Chart patterns are dead: Claude Opus 5.6 killed them" (X, @LintonWorm)

**What it is.** A TradingView indicator that scores LONG and SHORT from 0 to 100 on five things (trend, momentum, strength, volume, a shorter
time frame). At 70 or more on a finished candle it sends the numbers to Claude, which reads the last 30 candles and the bigger trend and
answers LONG, SHORT or WAIT with entry, stop, targets, size and why the trade could fail. The author says to paper trade it first.

**Assessment.** Two parts are worth testing; nothing in the post shows that it makes money.

- No results: no trade count, no profit figure. The proof is a 58-second video, which cannot be read here.
- No code either: "I'll share it here soon". The five formulas and their weights are not given, and step 4 is missing.
- It needs a paid TradingView plan, and TradingView bars AI agents from its scripts.
- Step 5 opens a public web address into the machine that runs Claude. This machine holds the Robinhood sign-in, so that is declined.
- SHORT is not possible in this account. We already compute all the inputs from our own prices.

**Adopted, as Stage AR** (`docs/AI_CALL_PLAN.md`). (1) The five-part score, written by us on daily bars, through the same tests as every other strategy. (2) Claude's
one-word call: before each day's paper buys Claude sees the numbers and answers BUY or WAIT; the calls are kept and scored later. That can
only be judged forward, because the model has read about the past. No outside code, no webhook, no TradingView.

## 2026-12-26 #31 — "Why can't our system find the big runs?" (owner)

Asked in chat: stocks rise 5% in a day and 10-40% over weeks; why can no rule pick them out beforehand?

**What our own data says.** The groups with three times the normal odds of a 20% rise in a month (wild, small, fallen stocks) had even more 20% falls.
Only the strongest 12-month winners had more big rises than falls (8.5% against 7.5%). The live stock Runner chased moves under way: -0.10% a trade over
461 signals, retired 12-12.

**Adopted, as Stage AQ12.** Score every stock on both sides at once: its chance of +20% in the next 20 sessions, less its chance of -20%. Buy the
highest, with a wide stop and no profit target, so that a big run is held to its time limit. Trained each year on earlier years only, then the same tests
as every other strategy.

**Result, 12-26.** 17 of 24 variants made money on every period, all 17 also with dead companies taken to zero. The highest 1% of scores rose 20% within 20
sessions two to almost five times as often as all stocks. Held 60 sessions beat 20. Table in HISTORY.
