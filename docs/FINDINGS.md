# Findings — results and bugs that changed the numbers

Moved word for word out of `CLAUDE.md` on 2026-12-24. Read the relevant section before trusting an old number or
changing fills, exits, the null, fundamentals or the universe.

---

## AT&T's dividends before April 2022 read 1.32 times too high — 2026-12-26. Not changed

Yahoo adjusts AT&T's closes for the WarnerMedia spin-off (2022-04-11, ratio 1.324) but not its dividend amounts, so its yield before that date reads
1.324 times too high and its adjusted history a little too low. It is the only stock with an odd-ratio split where this happens. AT&T is among the Dow's ten
highest yields either way, so `dogs_of_the_dow` buys the same names; a yield column compared across all stocks ranks it too high in those years.

## About 100 companies lost their reports from before a merger or a new holding company — 2026-12-26. Fixed

A company that gets a new parent, or merges into a new shell, gets a new number at the SEC, and its older reports stay under the old
one. Exxon Mobil's history began in 2026, Disney's in 2019, Alphabet's in 2015, Cigna's in 2018, BlackRock's in 2024.

- **The fix.** `fix_ticker_map.earlier_numbers`: the first reports under the new number repeat last year's figures, so the reports of the
  old number are found by equal figures (at least six of them and 70% of those both state), never by name. It runs nightly for companies
  new in the last 400 days, and with `--all` for every company.
- **Size of it.** 101 old numbers, 2,685 reports joined; 22 reports of empty merger shells lost their ticker. For most of them
  the history now starts in 2009 to 2011.
- **What it did.** Rules that need years of reports could not buy these companies in the years before. 78 of the first 87 old numbers were
  also counted among the dead companies, nearly all as "acquired". `dead_evidence.py` now marks them `transfer_not_death`; the synthetic
  universe follows when it is next rebuilt.
- **Known gap.** Baker Hughes before 2017 has no reports: the first ones under its new number carry the figures of GE's oil business.
- **Also repaired with the ticker map ("193 tradeable companies", below):** 787 companies were checked for reports since July and 71 missing ones loaded; 33,817 event rows
  moved to the right ticker; a joint report of a parent and its subsidiaries stands under the parent (Southern stood under Georgia Power).

## 252 stocks held by large investors stood under another company — 2026-12-26. Fixed

A 13F names a stock as the manager typed it. Matching those names with EDGAR's list sent D R HORTON to Hortonworks, M & T BK and CREDIT ACCEP
to strangers and GM to the General Motors that went bankrupt in 2009, and it missed Disney, SanDisk and Booz Allen altogether.

- **The fix.** A 13F also gives the value and the number of shares, so the price on the quarter's last day. `inst_cols.by_price` looks for the
  stock that closed at those prices, to 0.2%, over up to 55 quarters. Four equal quarters need no name. The result is in `issuer_ciks`, and it
  goes before the name in `inst_cols` and `guru_cols`.
- **Size of it.** 5,559 issuers are known by price. 252 had been taken for another company, 225 had no company, and for 195 the prices say the
  name was wrong. In the books of the 37 famous managers 3% of the weight changed company and 1% got one for the first time.
- **What it did.** `best_record_*`, `breadth_*`, `quality_of_holders`, `neglected` and `guru_*` were measured before this. They are measured again.

## 193 tradeable companies had no filings, Alphabet among them — 2026-12-26. Fixed

A company can have twenty tickers at the SEC: the common stock, a second class, preferred shares, notes, warrants. `sec_fundamentals`
kept the last one of the SEC's list, so Alphabet's reports stood under GOOGN, Bristol-Myers' under CELG-RI, Duke Energy's under DUKU,
T-Mobile's under TMUSL, Super Micro's under SMCIP and Prologis' under PLDGP. The repair of 2026-09-22 (further down) looked for a dash
in the ticker, and Nasdaq names have none.

- **Size of it.** 505 of the 2,800 common stocks that can be traded had no filing. 193 of them for this reason, 32 because they had
  changed their ticker, 42 because the filings stood under a class that hardly trades (Comcast under CCZ, Berkshire under BRK-A).
- **What it did.** Every rule that reads reports, large investors, insiders by industry or earnings surprises could not buy these
  companies, live or in a test. No price was wrong and no result was inflated: the choice was too small, and short of large companies.
- **The fix.** `choose_tickers` takes the common stock, and of several classes the one that trades most (the one in use stays unless
  another trades twice as much, or two equal classes would swap every night). `fix_ticker_map.py`, in the nightly run since September,
  now compares every filing with that choice and works out the affected companies again. The first ticker stays in `ticker_raw`.
- **A company that changed its ticker** keeps its older reports under the old one when the older prices are there. A company that got its
  ticker in a merger (Indivior is SUPN since November 2026, before that SUPN was Supernus) gets it from the merger on.
- **Still missing:** mostly foreign companies that report on form 20-F (TSM, ASML, NVO), which this project does not read.

## Past market values were wrong, and flattered every value strategy — 2026-12-26. Fixed

`value_metrics` multiplied the shares a company reported by its close from `prices`. Those closes are adjusted for every later split
and dividend, and the `splits` table that was meant to undo it was almost empty. So a company that later split looked tiny and cheap
**before** it split, and companies split after they rise: the ratio knew the future.

| 2017-06-20 | stored | corrected | book to market, stored | corrected |
|---|---:|---:|---:|---:|
| NVDA | $2.0B | $81.1B | 3.07 | 0.08 |
| AMZN | $22.1B | $442.1B | 0.98 | 0.05 |
| AAPL | $176.7B | $765.6B | 0.76 | 0.18 |
| WMT | $69.6B | $241.6B | 1.06 | 0.31 |

- **Size of it.** In 2016, 18% of filings were stored at less than two thirds of their true value and 14% at more than one and a half
  times (reverse splits); in 2024, 1% and 7%; in 2026, under half a percent. What the system buys today was read correctly.
- **What it did to results.** Mean return over 40 sessions of the cheapest fifth of common stocks:

  | ratio | 2016-19 | 2020-22 | 2023-26 |
  |---|---|---|---|
  | book to market | 2.59% -> 2.17% | 2.28% -> 1.67% | 1.92% -> 1.50% |
  | earnings yield | 2.45% -> 2.21% | 1.84% -> 1.69% | 2.61% -> 2.50% |
  | free cash flow to price | 2.49% -> 2.35% | 2.32% -> 2.12% | 2.51% -> 2.44% |

  Cheap stocks still made money in every period, just less than was recorded.
- **A second flaw, this one live.** About 1,195 of 155,000 filings (433 companies) state their share count in thousands, in millions or
  for one class of share only. Garmin came out at $15 million, first in every "cheapest" list.
- **The fix.** `filing_prices` keeps the close and the dollar volume as they were traded on the day of each filing (`as_traded.py`, 95.5%
  of filings); a filing from 2026 on is priced once and kept. A market value is used only if the day's trading fits it (between a
  hundredth of a percent and a quarter of the company changing hands in a day); if none of the reported counts fits, it is unknown. Share-count changes no longer count a split as an issue of shares.
- **Columns affected:** `market_cap`, `book_to_market`, `earnings_yield`, `fcf_to_price`, `sales_to_price`, `fcf_yield`, `altman_z`,
  `chs_distress`, `net_share_issuance`, `piotroski_f`, the `fil_*` yields and `daily_composite`.
- **Before trusting an older result** of a strategy that reads one of them (value, buyback, size, quality with cheapness): look for a
  result recorded after 2026-12-26. Results of rules on prices alone are not affected.

## The growth columns compare a filing with the one before it, not with a year earlier — 2026-12-26. Not changed; correct ones added

`value_metrics.build` keeps each company's previous filing and measures change against that one, although its comments say "prior year".
A 10-K's full year is set against a 10-Q's quarter and the next 10-Q against the 10-K:

| Apple | 10-K for 2025 | the next 10-Q |
|---|---:|---:|
| `fundamentals.revenue_growth` | +343% | -65% |
| `filing_ratios.rev_growth` (the same period a year earlier) | +6% | +16% |

- **Affected:** `revenue_growth` and `earnings_growth` are unusable as growth rates. No rule can name them, but the quality score of `buffett.py` (the conviction funds) averages them in. `asset_growth`, `book_growth`
  and `net_share_issuance` compare balance sheets, so they are changes over one quarter, not one year. The parts of `piotroski_f` that
  measure change (margin, turnover, leverage) mix the two problems.
- **No result is invalid:** history, paper and real money all read the same column, so a strategy that made money with it made money with
  what it really reads. Its name and its paper describe something slightly different.
- **Not changed:** those columns. Changing them would alter live holders overnight without a test.
- **New strategies** read `filing_ratios.py` (`fil_*` columns): growth inside one filing, trailing years that add up, yields.

## The $5 floor of every backtest knows about later splits — 2026-12-25. It makes backtests slightly too pessimistic

`prices` are adjusted for every later split and dividend. NVDA is stored near $0.80 in January 2016 and traded at $32, so the floor
leaves it out; a stock with a 1-for-20 reverse split years later is stored at 20 times what it cost, so the floor lets it in.
Later winners split and later losers reverse-split, so this reads the future. `as_traded.py` rebuilds the prices people saw; six known
closes match (AAPL $645.57 on 2014-06-06, TSLA $2,213.40 on 2020-08-28, ...), and so does the jump on 341 of 344 split days of
stocks above the floors.

Common stock, $1M a day, the next 20 sessions from the next open (`as_traded.py --floor`):

| window | wrongly let in | their return | wrongly left out | their return | all stocks, as used | all stocks, as traded |
|---|---:|---:|---:|---:|---:|---:|
| 2007-2015 | 2.2% | -0.65% | 4.7% | +2.50% | +0.64% | +0.76% |
| 2016-2019 | 2.3% | -1.43% | 1.4% | +2.09% | +1.17% | +1.24% |
| 2020-2022 | 4.7% | -0.61% | 1.2% | +4.09% | +0.51% | +0.60% |

(shares of the stock-days inside each floor)

- **Direction:** against us. It adds later losers and drops later winners: about 0.1 points per 20 sessions, on the strategy and on the
  random names it is compared with. No earlier verdict was flattered by it on average.
- **Not covered by that average:** a rule that ranks or cuts on a dollar amount (price below $8, a change in dollars) can lean on it
  heavily in either direction. That is the older price-filter result below, and 35 of the 50 formulas of Stage AI.
- **Live is not affected:** today's price is always as traded.
- **Not changed:** the backtest floor. Moving it would re-date every stored result for 0.1 points. New tests that depend on price levels
  should use `as_traded.py`.

## 212 large caps were invisible to the fundamental screens — fixed 2026-09-22

**`sec_filings.ticker` pointed at a preferred or warrant series for 212
issuers.** The list is a who's-who: J P Morgan as `JPM-PM`, Wells Fargo as
`WFC-PZ`, AT&T as `T-PC`, Ford as `F-PD`, MetLife as `MET-PF`, Goldman as
`GS-PD`, Simon Property as `SPG-PJ`.

The consequence was not cosmetic. The conviction screens need price **and**
fundamentals under one ticker:

| | JPM | JPM-PM |
|---|---:|---:|
| price bars | 11,723 | 1,295 |
| fundamental rows | **0** | 69 |

So the screens were not ranking JPMorgan poorly. **They could not see it.**

**This is a second, independent cause of "the daily book never recommends an
S&P 500 name."** The 2026-09-14 investigation found value ranks were size ranks
in disguise and fixed that. This sat underneath it the whole time, and mostly
hit financials — the division with 1,374 tickers and the market's largest
issuers.

Repaired by `fix_ticker_map.py`, deliberately narrowly: a remap happens only
when the base ticker exists in `symbols` as common stock **and** the dashed one
does not. 260 of 305 qualify; **45 are left alone**, because `BRK-A` and `BRK-B`
are both real common stock and mapping either to `BRK` would invent a security
that does not trade. A wrong mapping attaches one company's financials to
another company's prices and nothing downstream would ever notice. Originals are
kept in `ticker_raw`.

After rebuilding `value_metrics` and `fundamental_features`: `daily_fundamentals`
grew by 456,638 rows, and **111 of the repaired issuers now appear in the
conviction panel with a median market cap of $8.0B against the panel median of
$3.2B.**

## A filed DATE is not an acceptance TIME — 2026-09-22

The SEC stamps `filed` using a **17:30 cutoff, not the 16:00 close**:

| accepted in hour | filings | share carrying the SAME filed date |
|---:|---:|---:|
| 16:00-16:59 | 139,593 | **100%** |
| 17:00-17:59 | 61,067 | 88.4% |
| 18:00+ | ~27,000 | ~1% |

So roughly **193,600 filings — 48% of the corpus — carry a date on which they
were not tradeable.** All 400,700 now store `accepted` to the minute, plus
`prevrpt` (superseded by a later amendment; the form string cannot tell you
this, since an amended 10-K is still form "10-K").

**The existing two-day lag turned out to be conservative, not leaky.** Measured
against the session the pipeline effectively uses, 2 of 20,000 filings are
optimistic and both are SEC data defects — an acceptance stamp a month and a
year after its own filed date. **Nothing was rewired to the tighter rule**: a
conservative error costs signal, an optimistic one costs the truth of every
number downstream.

`sec_fundamentals.py` now stores all of this at load time, so a future fetch
cannot reintroduce the gap.

### Two false alarms in one session, from the same mistake

Both came from a check that did not replicate a step the real code performs:

1. Comparing which value a daily row was *closest* to, to detect amendment
   look-ahead — but a 10-Q filed between a 10-K and its 10-K/A supplies a
   different number entirely. Reported 23% look-ahead; the truth, tested against
   the mechanism, was **429 of 429 correct**.
2. Comparing `first_tradeable` against raw `filed + LAG_DAYS` — but
   `merge_asof` snaps to the next **session**. Reported 3,996 of 20,000 as
   look-ahead; the true figure was **2**.

**A verification that skips a step the pipeline performs will invent a bug.**
Both checks now do the snap, and say why in the code.

## The price-filter result — 2026-09-12

**The Strategy Lab's first 66 "validation survivors" were an artifact of the
benchmark, and all 66 have been voided.** This is the clearest example so far of
the standing caution below, and worth reading before trusting any Lab output.

The search's best answers collapsed to five rule structures, 58 of them the same
idea with a different constant:

| Count | Rule shape |
|---:|---|
| 33 | `sma_200 < N` |
| 25 | `lag(sma_200, N) < N` |
| 8 | everything else |

The top five were `sma_200 < 7.05 / 7.83 / 8.27 / 8.59 / 8.59` — **"buy stocks
whose 200-day average price is under about $8."** A price filter, not a strategy.
They appeared at generations 2-5, barely evolved.

They scored well because they were benchmarked against the whole market while
trading only its cheapest corner. Re-scored against the null of the stocks they
actually bought (`rescore.py`), **0 of the top 25 still clear the gate**:

| | was | now |
|---|---|---|
| `sma_200 < 7.05` net P&L | +$26,166 | +$26,166 |
| its excess over the null | large | **-$585** |
| null charged (45d, ~$6.70 entry) | +2.46% | **+13.38%** |
| fitness | 0.387 | 0.000 |

Three things to take from it:

1. **Net P&L alone cannot tell you anything.** That strategy really did make
   $26k in the simulator. Every dollar of it was the benchmark.
2. **Cheap stocks are where survivorship bias is worst**, since the sub-$8 names
   that went to zero are absent from this database entirely. Bucketing does not
   fix that — it stops the search being *paid* for finding it.
3. **Fixing it in two stages was necessary.** Hard price bands alone were not
   enough: the search immediately moved to the bottom of the cheapest band
   (`sma_200 < 6.81`, entering at a median $6.64 against a band median of $7.59)
   and collected the within-band gradient instead. Interpolating across price,
   and extrapolating below the cheapest band rather than clamping, closed it.

`control.py` still rejects 60 of 60 random strategies after the change.

---

## The search converged on its own seed — 2026-09-22

**A result I reported as the project's most interesting finding, and then had to
retract within the hour.** It is the cleanest example of the standing caution
below, and the procedure that caught it is worth keeping.

After 1,022,905 cumulative trials the Lab produced **455 validation survivors
across 435 distinct structures** — the monoculture problem was genuinely fixed.
Reading what they *said* rather than how they were shaped:

| | |
|---|---:|
| contain a relative-strength `rank()` | 97% |
| contain an RSI oversold term | 81% |
| **contain both — momentum + pullback** | **85%** |
| **are crash buyers** | **0%** |

That looked like independent convergence, and it matched the best paper fund
(`MACD Pullback`, +2.00%) exactly. Two processes agreeing.

**They were not independent.** `seeds.py` contains a hand-written strategy,
`momentum_pullback`, whose entry is
`rank(roc_10) > 0.7 and price_above_sma200 > 0.5 and rsi_14 < 40`. `lab_loop.sh`
runs `evolve.py --seeds`, so that rule is injected into the population **every
iteration**. Of 455 survivors, **231 carry the literal constant 40** — not 39.8,
not 41.2, exactly 40. That is inheritance. And `MACD Pullback` is itself a
mutated descendant of the same seed, so the "corroboration" shared an ancestor.

The seed's own comment, written months earlier and then ignored:
*"The most 'designed' rule here, and so the most suspect."*

**What survives the retraction**, and it is much smaller:

- **Zero crash buyers out of 455 is real.** It is an absence, not a selection,
  and nothing seeds it. The exit-pricing and next-open-fill fixes killed that
  artifact for good.
- **~224 survivors use a LEARNED oversold threshold** (33.7, 32.9, 34.2) rather
  than the inherited 40. Evolution re-deriving something in that region without
  the constant handed to it is weak evidence for the shape.
- 48% carry a relative-strength `rank()` term at a threshold no seed supplies.

**What caught it**: `consensus.py` requires a term to appear in a MAJORITY of
survivors and writes the hypothesis to disk before scoring. Only one term
cleared the bar, and its interquartile range was `[40.0, 40.0]` — every survivor
using an identical constant is the signature of descent, not discovery. A lower
inclusion bar would have assembled a five-term rule and made it look like a
finding.

**The open question this leaves.** Re-run the search with seeds DISABLED and
compare. If momentum+pullback still dominates without the seed in the
population, it is real; if it evaporates, a week of results was our own
handwriting read back. `evolve.py` already takes `--seeds` as a flag, so the
work is tagging which runs were seeded and running both.

**The rule that generalises: when survivors agree on an exact constant, look for
where that constant came from before calling it a discovery.**

---

## Survivorship bias, measured per date — 2026-09-22

`pit_universe.py` answers "which securities could an investor have known about
on this date" from the 114 Internet Archive directory snapshots, and compares
that against what this database can actually price.

| date | knowable | priced | blind | coverage |
|---|---:|---:|---:|---:|
| 2008-06-30 | 3,000 | 679 | 2,321 | **22.6%** |
| 2012-06-29 | 2,487 | 831 | 1,656 | 33.4% |
| 2016-06-30 | 2,490 | 1,035 | 1,455 | 41.6% |
| 2020-06-30 | 2,568 | 1,436 | 1,132 | 55.9% |
| 2024-06-28 | 2,133 | 1,786 | 347 | **83.7%** |

**A backtest on 2008 data was looking at 22.6% of the real universe.** The
monotonic climb toward the present is the signature of the bias itself:
companies that survived keep their price history, companies that died do not.

This supersedes the ~10.4 points/year figure as the primary statement of the
problem. That number was an aggregate inferred against an external benchmark;
this is a direct per-date count of what was there against what we can see.

**`symbols.first_seen` is NOT a listing date.** It records when our own daily
snapshots first saw a ticker and ranges 2026-09-08 to 2026-09-21. The first
version of the point-in-time universe read it and returned zero knowable
securities for every historical date — an empty universe rather than an error,
which is the worst way for a data source to be wrong. The historical record
lives in `historical_listings`.

**Snapshots are sparse** — 114 over eighteen years — so a date between them uses
the most recent prior snapshot and `snapshot_lag_days` is reported with every
answer. A universe from a 144-day-old snapshot is a weaker claim than one from a
6-day-old snapshot, and callers are told which they have.

---

## The trial counter is append-only — 2026-09-22

```text
The cumulative trial count is append-only and is never reset, including when
strategies are archived or retired.
```

**Deleting records does not delete the contamination.** 1,037,005 evaluations
have already happened. Removing the rows would not un-run the searches; it would
destroy the denominator the deflated-Sharpe correction depends on, and the next
survivor would appear to have cleared a bar of one trial when it actually
cleared a bar of a million.

That is the file-drawer problem. Discarding failed experiments is not a fix for
multiple testing, it is multiple testing with the evidence removed.

So: **label, never delete.** The 284 survivors scored by the buggy simulator and
the 231 carrying the seed constant `40` are marked, not removed. Any future
rebuild or migration must carry the cumulative count forward, and a rebuilt
database starting from zero is a regression that a test should catch.

**What does start fresh is the SEARCH, not the records** — a seed-free run,
tagged, compared against the seeded distribution. Clean population, preserved
accounting.

---

## Search capacity is capped deliberately — 2026-09-12

**Do not add generations, population, or nightly evaluation budget.** The
`docs/STRATEGY_LAB.md` figure of 200,000 evaluations a night is obsolete and
should not be chased.

Four searches have now run. Every one found its result in the scoreboard rather
than in the market, and each fix revealed the next:

| Search | What it "found" | What it actually was |
|---|---|---|
| 1 | `sma_200 < 8` | a price filter, benchmarked against the whole market |
| 2 | one rule, 199 of 200 shortlist slots | monoculture; dedup compared text, not structure |
| 3 | 60 "distinct" entry rules | one rule with 60 dead branches; bloat as mutation armour |
| 4 | `pct_change(sma_200, 20) < -0.1` | buy the crash — 85% of entries in names this data has almost none of the failures for |

More search does not help because the binding constraint is not search. It is
that **5 tickers stopped trading in the whole 2006-2019 window against 9,029
companies the Internet Archive says existed.** A larger search over the same
data finds the same holes faster.

What to add instead, in order: forward paper-trading time (the only unbiased
measurement, and it accrues only in calendar time), then exposure diagnostics
like `bias_exposure.py`, then — if money is ever available — point-in-time
delisted prices at roughly $270/yr, which closes this permanently.

---

## Never version the database or its write-ahead log — 2026-09-12

`data/*.db`, `*.db-wal` and `*.db-shm` are gitignored, and must stay that way.

A tracked `-wal` is not just a large file in the repo. **`git checkout` rewrites
it underneath an open connection**, which is exactly how `market_data.db` was
corrupted: `git add -A` had swept the WAL in, and switching to a branch dropped a
stale write-ahead log onto a live 10 GB database.

Recovery worked by rebuilding into a fresh file, not repairing in place — `DROP
TABLE` cannot run on a corrupt table, because freeing its pages means walking the
tree that is broken. Prices, features, the Internet Archive snapshots, promotions
and every paper-trading run came through intact; `strategies` lost 6.3% and
`evaluations` 0.05%.

**Design note worth keeping:** `paper_runs` stores each strategy's genome inline
as JSON rather than referencing `strategies.id`. That denormalisation is why
every forward test survived a corruption that cost 5,767 strategy rows. Keep it.

---

## Long/inverse ETF switching — 2026-09-17. The mechanism works; it still loses.

**Hold whichever of a bull/bear ETF pair is rising.** The logic is sound and the
evidence supports the first half of it: switching beats the random-switch null
on every index pair tested.

| Pair | Switching | Buy & hold | vs null |
|---|---:|---:|---|
| S&P 1x (SPY/SH) | **+6.82%** | +13.27% | beats |
| S&P 2x (SSO/SDS) | **+10.63%** | +23.26% | beats |
| S&P 3x (SPXL/SPXS) | **+12.15%** | +31.69% | beats |
| Nasdaq 2x (QLD/QID) | **+12.50%** | +32.11% | beats |
| Energy 2x (ERX/ERY) | +2.29% | **-8.21%** | loses |

*(2010-2019, best method per pair, costs charged per switch, fills at next open.)*

**Three findings, in order of importance:**

1. **It loses to doing nothing.** SPY buy-and-hold made 13.27%/yr against
   switching's 6.82%. **`benchmark.py`'s random null was never enough here** —
   a strategy can beat coin-flipping comfortably and still be worse than sitting
   still, and in a rising market that is the common case. `pair_momentum.py`
   now carries buy-and-hold as a second, mandatory benchmark.

2. **It loses in the crash too, which kills the "it's insurance" defence.**
   Across 2020-2022 — COVID crash *and* the 2022 bear, precisely where going
   inverse should pay — S&P switching returned **-4.14% against buy-and-hold's
   +7.72%**. The mechanism is a V-shaped crash: a 120-day signal flips you into
   the inverse leg *after* the bottom, just in time for the recovery. Switching
   is insurance that pays out after the fire.

3. **Decay scales with leverage, as predicted.** Share of buy-and-hold captured:
   **51% at 1x, 46% at 2x, 38% at 3x.** A 2x daily-rebalanced fund loses money
   in a choppy market even when the index ends flat, so both legs bleed and
   every whipsaw is punished twice.

**Energy is the exception and it is not trustworthy.** Switching beat holding
ERX by 10 points in the bull window and 39 points through the crash — then
returned **-37.39%/yr since 2023** against buy-and-hold's +22.08%. Two wins and
a catastrophe is variance. The parameters were chosen on 2010-2019 and did not
generalise.

**Do not re-litigate ERX/ERY from scratch.** It has now been tested twice by
unrelated methods: `paired_etf.py` ran one pre-registered rule and closed FAIL;
`erx_momentum.py` searched 130 variants across five method families and every
one lost money on 2008-2019, the best at -2.2%/yr.

**The five funds were opened anyway**, at the user's explicit instruction and
with the above stated. That is a defensible call rather than a concession: the
forward record is the only measurement in this project with no survivorship bias
and no look-ahead, and a strategy nobody runs produces no evidence at all.

---

## Staleness was measured against the table being updated — fixed 2026-09-15

**The daily top-up asked "which tickers are behind `MAX(date)` in `prices`" —
the same table it exists to advance.** Circular. Level the universe at date D
and nothing is behind anything, so nothing is fetched and the database stops at
D permanently.

It never quite froze only because stragglers existed: a few tickers behind D got
fetched, their fetch returned bars past D, the max moved, and *the next morning*
everyone else finally looked stale. Measured on 2026-09-15: **12,769 tickers at
2026-09-11 against a max of 2026-09-14, SPY and AAPL among them, with 81 tickers
on the newest bar.** Features followed — 9,965 rows at 09-11 against 2 at 09-14.

So the scorer, the daily book and every paper run were working **a full session
behind, every single day, by construction** — and the pipeline reported success
throughout.

`backfill.last_market_session()` now asks the data source directly for the newest
**completed** session from a liquid ETF, and `stale_tickers` takes that as
`as_of`. Today's bar is excluded deliberately: asked during market hours the
source returns an in-progress bar, and treating it as the last session would
store 13,000 partial bars as closes.

**The general lesson, which has now cost this project three separate bugs:
never derive a freshness reference from the thing whose freshness is in
question.**

---

## A size floor, because price and volume cannot see size — 2026-09-14

The Lab and classifier paths bought **TNON**: a ~$3.5M company that had just
done a 1-for-35 reverse split to regain Nasdaq bid compliance, spiked ~70% on a
debt payoff, and cleared the $1M/day liquidity floor with **$102M/day of blowoff
volume**. It closed -29% four sessions later and was 67% of the Agentic
account's entire loss. A $3.5M company doing $100M/day is not liquidity.

**The obvious fix does not work.** TNON has no market cap in this database at
all, so "reject if below the floor" waves it through as *unmeasured*. An unknown
cap is therefore rejected too — the same rule `buffett.quality_score` already
applies to its own components: a missing measurement is not an average one.

Cost: of 3,042 names clearing the existing floors, 2,224 have a known cap and
**2,183 survive a $100M floor**. The 818 unknowns are not junk (median price
$30.74), they are issuers whose filings are unparsed here.

Scoped to the Lab and classifier paths only. The conviction screens rank within
size buckets already and require the fundamentals this derives from.

---

## Two functions shared one SQL line — 2026-09-15

Adding `include_open` to `load_training_frame` used a string replace on
`sql = (f"SELECT f.ticker, f.date, p.close, {cols} "`. **That exact line appears
in two functions.** `load_latest_features` got the `price_cols` reference too,
has no such variable, and raised `NameError` at runtime — killing the
paper-trading step and the classifier source in the daily book.

Same family as the `_load_panel` two-branch bug, inverted: that time one of two
was fixed, this time one of two was broken. **Edit near-identical SQL one
function at a time, and grep for the line before replacing it.**

---

## Fills happen on the NEXT bar — 2026-09-15. This one answers the project's question.

**Both engines bought at the close of the bar whose close produced the signal.**
Entry rules read `sma_200`, `rsi_14`, `close`; the simulator and the backtest
then filled at that same close, a price nobody can obtain until the session is
over. Exits had it too, which quietly made stops perfect: a stop detected at a
close was filled at that close, so the exit was booked at the very price that
breached it. CLAUDE.md has said for months that overnight gaps are unprotected
while the simulator assumed the opposite.

Fixed in `simulator.py`, `benchmark.py` (the null must match, or the comparison
is rigged — the second time that asymmetry has had to be closed) and
`backtest.py`. Signals fill at the next open; exits trigger on a close and fill
on the following open. `tests/test_fills.py` pins the semantics: one synthetic
trade goes from -$11.76 to **-$51.46** once the stop is allowed to gap.

### The measurement, controlled

Same model, same window (2022-07-20 -> 2026-09-11), same $20 x 5 config. **Only
the fill convention differs** — that is what `--fill close` exists for:

| | close fills | next-open fills |
|---|---:|---:|
| trades | 1,054 | 1,053 |
| **gross P&L** | **+$1.63** | **-$58.77** |
| gross per trade | +0.008% | **-0.279%** |
| trading costs | -$104.35 | -$104.29 |
| survivorship haircut | -$38.31 | -$38.27 |
| **net P&L** | **-$141.03** | **-$201.33** |
| win rate | 41.4% | 40.9% |

**The look-ahead was worth 0.287 points per trade.** Not the 0.7 estimated from
the older `baseline_top10` row — that comparison was contaminated, see below.

### Two findings, not one

1. **The signal does not survive costs, because there is no signal to survive
   them.** Gross is *negative* under honest fills. The strategy loses money
   before it pays a cent of spread. The question "does the edge survive costs"
   is answered, but not the way it was posed.

2. **The 0.43%/trade figure does not reproduce at 5 positions even WITH the
   look-ahead.** `baseline_top10` (2026-09-11) ran $10 x 10 and recorded gross
   +$90.31 over 2,109 trades = +0.428%/trade. The same model at $20 x 5 with the
   same close fills yields +0.008%/trade. **The top 5 names perform worse than
   the top 10** — a model whose ranking is not monotonic at its own top decile
   is evidence against the ranking being real, independent of fills.

**AUC 0.63 is not contradicted.** The classifier does rank better than chance;
31 of 31 walk-forward folds said so. It does not rank well enough to pay for
acting on it. Ranking skill and tradeable edge are different quantities and this
is the distance between them.

**Do not quote a per-trade return without stating its fill convention and
position count.** Both move it by more than the entire claimed edge.

---

## Size and liquidity in the fundamental screens — 2026-09-14

Two separate problems, found by asking why the daily book never recommends an
S&P 500 name. Neither was exclusion: large caps are in the universe and lose on
rank.

**1. The liquidity floor was missing from the conviction path.** `_load_panel`
filtered on `min_price` alone, so `min_dollar_volume` — the $1M/day floor the
scanner has enforced since the penny-stock result — never applied to any
fundamental screen. Only the classifier and Lab paths had it. It put **MXC at
the top of the daily book, agreed on by two systems, at $890k/day and a $15M
market cap**. Fixed; panel 2,674 -> 2,349 names. **If you add another screen,
apply both floors.**

**2. Value ranks were size ranks in disguise.** Measured on our own panel:

| metric | Spearman vs log market cap |
|---|---:|
| **book_to_market** | **-0.352** |
| earnings_yield | +0.185 |
| gross_profitability | -0.029 |
| beta | -0.026 |

B/M and EBIT/EV carry market cap in the denominator, and large companies hold
most of their worth in brand and goodwill no balance sheet records. So ranking
on B/M sorts toward small before it sorts toward cheap. Every value pick the
book made was in the bottom half by size, three of five in the bottom quartile,
from a universe whose median company is $3.1B.

**The tilt is not wrong in general and was not removed.** The size premium is
real and these screens are meant to lean small. It is wrong on *this* data:
microcaps are where the 7,062 missing delisted companies concentrate, so the
small-cap leg is the least trustworthy thing these screens do.

`conviction._rank(s, d)` now ranks within the row's size bucket. Two details
that are load-bearing:

- **Buckets are assigned within each review date, never pooled across dates.**
  The market roughly quadrupled over the backtest window, so pooled buckets
  would be a calendar variable — a company of unchanged real size would drift
  from "small" to "large" by doing nothing, and the late years would be almost
  entirely top-bucket.
- **Market cap is point-in-time.** `value_metrics._market_cap` multiplies shares
  taken *from the filing* by the price *on the filing date*. Never substitute a
  current share count: dilution is exactly what distressed companies do between
  then and now.

`buffett` was already the least affected screen — its quality and low-beta legs
pull against the value leg, and its top-10 median sat at the panel median while
the two pure value screens sat in the bottom quintile. The z-scores inside
`buffett.quality_score` are deliberately left global; their inputs correlate
-0.03 with size, so there is nothing to neutralise, and per-bucket z-scores
would thin each group until they stop meaning anything.

`daily_picks` takes at most one name per bucket, because neutral ranks still
permit three names from one corner on the days that corner holds the top
percentiles.

**Re-measured, and it helped.** `conviction_walkforward --all`, 15 rolling
2-year windows against SPY over the same dates:

| screen | was | now |
|---|---|---|
| deep_value | 6/15, -1.5% | **7/15, +0.8%** |
| quality_value | 4/15, -4.2% | **6/15, -3.6%** |
| buffett | 6/15 | 6/15, -3.7% |

Two of the three screens the book uses improved, none got worse. That is weak
evidence the small-cap tilt was costing these screens rather than paying them —
consistent with the tilt leaning on exactly the part of the sample where our
missing delistings concentrate.

**Do not read deep_value's +0.8% as an edge.** Its *median* window is -0.5%, so
a few windows carry the mean; the 15 windows overlap heavily and are nowhere
near independent; and 7 of 15 is a coin. The three screens the book does not
use remain poor — magic_formula 1/15, conservative 2/15, piotroski_value 3/15.

---

## The exit-pricing bug — 2026-09-12. Read this before trusting any old number.

**71% of the Lab's reported profit was a defect in its own simulator.**

`simulator.Panel` built its forward-price matrix by shifting within the
*filtered* panel. Tradeability floors decide what may be **bought**; they were
also deciding what an open position could be **sold** for. When a holding fell
below the $5 floor its rows left the frame, the forward price became NaN, and the
exit was booked at "the last price we have" — the last bar *above* the floor. A
company falling from $6 to $0.20 exited near $5.50 and its collapse never
happened.

Measured on the search's best strategy, 2006-2019:

| | filtered exits | true exits |
|---|---:|---:|
| net P&L | +26,065 | **+7,575** |
| mean trade return | 13.46% | **4.22%** |
| median trade return | 3.54% | **0.26%** |
| win rate | 60.7% | **49.2%** |

11.9% of its 20,000 trades had a truncated forward series; those returned -0.02%
against +15.29% for the rest.

**`benchmark.py` had the identical bug**, so the null was inflated the same way.
Both are fixed via `storage.load_exit_prices()`, and every `simulator.Panel`
construction in the project now passes unfiltered closes. **If you add another,
pass them.**

Three consequences worth holding on to:

1. **The crash-buying artifact was mostly this, not survivorship bias.** The
   search kept discovering "buy falling stocks" because the simulator refused to
   let falling stocks finish falling.
2. **The price gradient was partly this too.** The null for $5-6 names at a
   45-day hold fell from +6.19% to +3.85% once exits were priced honestly, so
   roughly half of "cheap stocks earn more" was truncation rather than a market
   fact.
3. **Noise lost its edge as well.** Random genomes beating the null fell from
   45% to 15%.

The same defect was found and fixed once before in the daily pipeline — see the
`storage.price_series` note. The Lab kept it for months. **A filter that decides
what you may buy must never decide what you may sell.**

---
