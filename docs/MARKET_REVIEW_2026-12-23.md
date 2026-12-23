# Market review — 2026-12-23

Owner's request: review everything (logs, plans, timelines, documents, code, databases, systems, jobs) as an expert market
analyst and recommend how to improve the system and increase profits. Read for this review: the live account and every
real trade (`live_equity`, `slot_trades`, `orders`), the slot record, the shadow honest record, the 38 replicas, every
registered experiment since 12-01, the nightly run log (stage timings 12-15 to 12-23), the trader log, the 12-16 team
review and its 12-17 build, CLAUDE.md's handoffs, the roadmap and the ideas log.

Scope covered: 231 Python modules, 209 test files, 38 docs, 219 reports, 158 database tables (22 GB), 17 cron jobs,
3,013 open paper funds, 4,060 registered strategies, 4,158 library entries, 31 registered experiments, 384 live orders,
1,170 commits.

## Where the money is

| period | account | change | what drove it |
|---|---:|---:|---|
| launch 09-24 -> 12-22 (66 sessions) | $87.66 -> $76.07 | **-$11.59 (-13.2%)** | |
| swing slots (factory strategies), to 12-08 | | -$10.66 on 18 trades (mean -3.6%) | most of the loss: forced exits, volatile names, one name per slot |
| Lab strategies, to 12-08 | | -$2.06 on 12 trades | |
| Intraday Runners (now off) | | -$0.20 on 124 trades | no edge (retired 12-12) |
| since the owner's reset 12-08 | $74.90 -> $76.07 | **+$1.17 (+1.6%)** | Lab baskets closed +$2.45 on 28 trades (75% winners); open positions lag |

Today's book: 17 positions, $71, beta 1.13. QQQ is 18% of it; IONS alone 16% (slot 3's old one-name sizing); the rest $1-6
each, tech- and semiconductor-heavy in slots 5 and 6. No trader errors in the past week.

## What the evidence supports

| strategy | evidence | verdict |
|---|---|---|
| Nasdaq slot, GHM turning-point rule (slot 1) | published rule (Goulding-Harvey-Mazzoleni 2023); 2007-2026; down state in **cash**: +13.6% / +17.5% a year, max drawdown 39% / 32% (`ghm_cash_v1` PASS) | strongest in the project; same periods chose the rule |
| Published-factor basket (FCF yield, earnings yield, F-score, 12-1 momentum) | published post-publication factors; +18.5% vs +14.4% a year 2010-2022 for every eligible name, +18.4% vs +16.6% 2023-latest (`published_basket_v1` v2 PASS) | second-strongest; the 2023+ window was a second look; turnover 50%/month |
| Lab strategies (slots 2-6) | picked from ~2,700 searched candidates; sealed 2023-2026: **0 of 5 pass** (t 0.10-1.38); honest record 12-21: **2 of 5** holders clear the luck bar (slot 2 t 4.18, slot 5 t 4.31 vs 4.12), on 5-7 weeks | unproven; keep only while they clear the bar |
| Market-timing dial | shadow, corr 0.36, t 6.5 over 3,742 dates | decides ~April 2027 |
| Options, crypto, intraday, PEAD, tighter stops | registered tests | all failed: do not revive |

An analyst's reading: published, economically motivated, low-turnover rules held up on long history; data-mined short-hold
rules did not survive a look at data they were not chosen on. Capital should follow that.

## Recommendations, in order

1. **Make the nightly run reliable (today).** The options research step now takes 6-20 hours (12-17: 18 h; 12-22: 19.5 h).
   The 12-22 run was still going at 03:47 UTC (19:47 PT) and today's 07:00 run would start on top of it; the 12-21 run
   finished at 13:27 UTC, 27 minutes after the trader starts. Fix: a one-hour limit on the options step, and the money
   stages (prices, features, fundamentals, paper step, restatement, rotation, backup) before research. Options are research
   only; nothing real depends on them.
2. **Slot 1: hold cash instead of PSQ in the down state** (`ghm_cash_v1` PASS). Higher return and a shallower drawdown in
   both periods.
3. **Factor basket into slot 3, not slot 5.** Approved for slot 5 on 12-17, but the rotation changed slot 5's holder on
   12-21 and the new one clears the honest bar (t 4.31). Slot 3 is now the weakest: t 1.85, one stock (IONS, -7%),
   sealed t 1.38. The machinery is built and tested (branch `factor/basket-slot`).
4. **Let the honest record run the rotation** (its week of shadow ends 12-24): a Lab holder keeps its slot only while it
   clears the luck bar with open positions counted (slots 2 and 5 today); one that does not (4 and 6 today) is released.
5. **Put the freed money where the evidence is:** Nasdaq GHM $25, factor basket $25, the Lab holders that clear the bar
   $12.50 each (two today) — about $75, the whole account. Needs a per-slot capital setting (small build).
6. **Write the funding rule before the next deposit.** At $76, a strong year (+15%) is about $11: dollars come from
   capital, and the owner's rule is to prove profit first. Proposal: after 60 sessions on the new allocation (~mid-March
   2027), add money only if the account's own record is net > 0 and its drawdown stayed under 15%; add in steps.
7. **Test a later entry time.** Entries go in at the open (09:35 ET), where live fills measured ~0.4% worse than the open
   price (inconclusive, SE 0.3-0.6). Register a test of entries at 10:00 ET against the stored minute bars.
8. **Stop growing the search.** The luck bar rises with every candidate (4.12 at 2,719 funds); more candidates make every
   strategy harder to prove. Open no new Lab or factory candidates; finish the pending tests (timing dial, replicas).

**Keep:** the drawdown tiers, kill switches that let stops through, stale-data gate, calendar, order recovery, nightly
off-machine backup (all built 12-17). **Do not:** revive options, crypto, intraday runners or tighter stops; unfreeze the
search; raise funding on a week's result.

## Decisions for the owner

| # | decision | recommendation |
|---|---|---|
| A | 1: options time limit + money stages first | yes (research only) |
| B | 2: slot 1 cash in the down state | yes |
| C | 3: factor basket into slot 3 instead of slot 5 | yes |
| D | 4-5: honest rotation + capital to the two evidence-backed sleeves | yes, from 12-24 |
| E | 6: the funding rule | write it now |
| F | EMBJ-style stops set from bad data (D2, 12-16) | moot: slot 5's EMBJ position was sold at the 12-21 change |
