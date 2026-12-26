# Precious metals slot — plan (Stage AP)

Owner, 2026-12-25: "Let's make a slot for precious metals. Add to the project list. You need to read and learn about how precious metals
commodities are traded and sold and then add to the existing testing and rating and live trading a slot specific to precious metals."

**Everything under "The rules", "The test" and "Who gets the slot" was fixed on 2026-12-25, before any run.**

## How precious metals trade

| layer | what it is | what it means here |
|---|---|---|
| London, dealer to client | the wholesale market. Mostly claims on a dealer's pool of metal rather than numbered bars. Platinum and palladium settle in London or Zurich | sets the world price; not open to this account |
| the London auctions | benchmark prices: gold 10:30 and 15:00 London, silver 12:00, platinum and palladium 09:45 and 14:00 | the 15:00 gold auction is normally 10:00 in New York, the minute this system buys |
| futures in New York | gold and silver on COMEX, platinum and palladium on NYMEX, nearly 24 hours a day from Sunday to Friday | a metal fund can open well away from its last close, so a stop judged on the close can be sold lower. One contract needs more margin than this account holds |
| funds that own metal | shares backed by bars in a vault (GLD, SLV, PPLT, PALL). Large dealers swap shares for metal, which keeps the price close to it | **what the slot buys**: ordinary shares, fractions allowed, regular hours |
| mining companies | GDX, NEM and others | shares in businesses, not metal: they move with the stock market too. Left out |

- **What moves gold.** For about twenty years it was real interest rates and the dollar. That link weakened from 2022, when central bank
  buying, war and government debt mattered more. So no rule here is built on interest rates alone.
- **Silver, platinum and palladium** are also industrial metals: they swing more and follow the economy more.
- **After a large rise.** Gold that is expensive after inflation has been followed by low returns over the next ten years (Erb & Harvey).
  Gold is up a lot since 2022, so the recent record flatters every rule that owns it.
- **Tax.** Funds that hold metal are taxed as collectibles in the US: long-term gains up to 28%. The owner's matter; the system ignores it.

## What the published evidence says

| idea | evidence | here |
|---|---|---|
| **own the metal while its own trend is up, else cash** | the best supported. Moskowitz, Ooi & Pedersen (2012): the 12-month rule made money on all 58 futures they tested, gold, silver and platinum among them (to 2009, long and short, before costs). Bartsch and co-authors: on gold, 1990-2015, the few rules that beat owning it after a correction for data snooping were trend rules; the gain came from standing aside in long declines | **tested, 6 rules** |
| gold only while Treasuries rise too | Quantpedia 2026, 1969-2025: chosen on the same data it is shown on | **tested, 1 rule** |
| a season of the year | the reported autumn effect turned into a winter effect in later data | skipped |
| gold / silver ratio returns to normal | an industry claim; no independent trading test found | skipped |
| gold rises overnight | real but fading, and it needs buying at the close, which the system cannot do | skipped |
| interest-rate and other fundamental rules | none beat owning gold after the correction (Bartsch) | skipped |
| funds at 2x or 3x, short metal, futures, options | too large, or barred by `config/risk.yaml` | not possible |

Warning from the same reading: an independent repeat found commodity trends strong before 2009 and weaker after.

## The rules

All decide at the last close of a month and act at the next open. The metal or cash, nothing else. In order of published support:

| # | name | fund | hold while | from |
|---:|---|---|---|---|
| 1 | `gold_mom24` | GLD | its price is above 24 months ago (504 sessions) | Bartsch: the best of theirs |
| 2 | `gold_ma36` | GLD | its price is above its 36-month average (756 sessions) | Bartsch: level with the first |
| 3 | `gold_mom12` | GLD | its price is above 12 months ago (252) | both papers |
| 4 | `silver_mom12` | SLV | the same | Moskowitz |
| 5 | `platinum_mom12` | PPLT | the same | Moskowitz |
| 6 | `gold_ief12` | GLD | GLD **and** IEF (7-10 year Treasuries) are both above 12 months ago | Quantpedia; no unseen data behind it |
| 7 | `gold_ghm` | GLD | not down over both 12 months and 1 month | slot 1's rule, moved to gold by us |

Palladium is left out: neither paper tests it. Our own choices: sessions for months; the average taken over daily closes (the paper used
month-ends); dividends count (IEF), as stored prices include them; cash earns nothing. The slot also carries slot 1's stop, 10x ATR, with
the usual 5 sessions before buying back.

## The test (`metals_rules_v1`, one run)

- The bar of Stage AO, unchanged: net above zero **and** ahead of the same fund held as many days at random dates, in **both** windows, and
  p at most 0.05 in 2018-2022 after Holm over the seven, one observation a day.
- Windows: 2008-2017 and 2018-2022. A rule starts when its lookback is full (PPLT from 2011). 2023 onwards is not read.
- **What to expect:** five years is short for a rule that acts a few times a year. A pass is unlikely even if the rule works, and a fail does
  not prove it useless.

## Who gets the slot

1. **Slot 6, $12.50**, taken from the nightly rotation. It is empty today, so nothing is sold and the total stays $100.
2. The owner's rule for newcomers (12-24) applies: a holder must pass the **stress battery**, all five tests. It is run on data to 2022.
3. The candidate is the **first rule in the table's order** that made money in both windows and passes the battery.
4. That one rule then has its **single look at 2023 to today**: the battery again on all data. Pass: it trades live. Fail: the slot stays in
   cash. No second candidate gets a look.
5. If nothing gets through, the slot stays set aside for metals and empty, and the owner decides. (Slot 1 trades by the owner's choice
   although it fails the battery's random-version test.)

**Whatever the result, no edge is claimed.** Passing the battery means "not obviously luck or fragile", not "will make money".

## Rating

All seven open as $100 paper funds beside the six switching funds (`pair_funds`) and are marked every night, so the league and the accounting
rate them like any other. They can only ever hold the metals slot.

## Steps

| | what | status |
|---|---|---|
| AP1 | read, plan, rules fixed | **done 12-25** |
| AP2 | the rules, the metal-or-cash paper fund, the battery's support, the registered test | **done 12-25**: 0 of 7 pass (below) |
| AP3 | the metals slot | **built 12-25**: `slots.metals` in `config.yaml`, out of the rotation; empty until a holder is set |
| AP4 | merge before Monday's open; result here and in the roadmap | **done 12-25** |

## Result, 2026-12-25 (`metals_rules_v1`, run once; `reports/metals_2026-12-25.md`)

**0 of 7 pass. No rule qualifies for the slot or for the look at 2023 to today, which stays unused. Slot 6 is empty.**

| rule | a year, 2008-2017 | a year, 2018-2022 | ahead of random dates, 2018-2022 | p, corrected | beats random versions (needs 95%) | also fails |
|---|---:|---:|---:|---:|---:|---|
| gold_mom24 | +4.3% | +6.0% | +0.9% | 1.00 | 85% | |
| gold_ma36 | +2.8% | +4.7% | -0.4% | 1.00 | 44% | regimes |
| gold_mom12 | +3.6% | +2.1% | -1.3% | 1.00 | 81% | regimes |
| silver_mom12 | -0.3% | +5.6% | +3.6% | 1.00 | 47% | |
| platinum_mom12 (from 2011) | -6.7% | -0.1% | -0.5% | 1.00 | 31% | costs, delay, settings, regimes |
| gold_ief12 | +3.3% | +4.1% | +1.9% | 1.00 | 90% | |
| gold_ghm | +4.1% | +3.7% | -0.7% | 1.00 | 79% | |

- **All five gold rules made money in both windows. That came from gold rising, not from the rules' timing**: the same days held at
  random dates did about as well.
- The random-version test stops all seven. Only that one stops gold_mom24, silver_mom12, gold_ief12 and gold_ghm.
- The holders of slots 1, 2 and 5 fail the same test. They stay because they were there before the newcomer rule.
- All seven run on paper from 12-24. On that day gold_mom24 and gold_ma36 would hold gold, the other five cash.

**The owner's choice.** (a) Leave the slot empty and let the paper funds build a record. (b) Put a rule in it without a pass, by setting
`slots.metals.holder` in `config.yaml` (for example `"pair:gold_mom24"`); it buys at the next 10:00 ET.

**Decided 2026-12-26: (a).** Owner: "leave empty and keep testing". The seven paper funds keep running every night.

## Sources

- London market guide (LBMA; 2017 edition): https://www.lbma.org.uk/publications/the-otc-guide/futures-markets-and-exchange-traded-products
- Metals futures (Robinhood): https://robinhood.com/us/en/learn/articles/what-are-metals-futures/
- Moskowitz, Ooi & Pedersen 2012, "Time series momentum": https://pages.stern.nyu.edu/~lpederse/papers/TimeSeriesMomentum.pdf
- Bartsch, Baur, Dichtl & Drobetz, as set out by Quantpedia: https://quantpedia.com/an-extensive-test-of-market-timing-strategies-in-the-gold-market/
- Gold and Treasuries: https://quantpedia.com/cross-asset-price-based-regimes-for-gold/
- Erb & Harvey, "The Golden Dilemma": https://www.nber.org/papers/w18706
- What drives gold now (World Gold Council, an industry body): https://www.gold.org/goldhub/gold-focus/2025/06/you-asked-we-answered-are-fiscal-concerns-driving-gold
- Seasons in metals: https://ideas.repec.org/a/vrs/ijomae/v60y2024i3p157-172n1001.html
- Overnight gold: https://ideas.repec.org/a/spr/jecfin/v42y2018i3d10.1007_s12197-017-9403-0.html
- Collectibles tax: https://www.cnbc.com/2022/03/14/gold-silver-etf-owners-face-28-percent-top-tax-rate-on-capital-gains.html
- Not read: the CME's own guide (the page timed out).
