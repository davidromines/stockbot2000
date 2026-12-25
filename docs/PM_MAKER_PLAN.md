# Stage AK — selling both sides of a 5-minute Bitcoin round

Owner 2026-12-25, ideas log #27 (a post claiming $13,451 in a month). Research only: no account, no order, no wallet copying.

## AK1, done 2026-12-25: can it be recorded without an account, and may the owner trade there?

| | Polymarket (international) | Polymarket US (CFTC-regulated) |
|---|---|---|
| the post's venue | yes | no |
| US residents | may not trade; the terms bar scraping | may trade, after an identity check |
| 5-minute Bitcoin rounds | yes | yes, since 2026-10-27; about 150,000 shares a round |
| data without a key | live book | book at most every 30 seconds; the live feed needs an account |
| finished rounds | | first, highest and lowest trade, volume and result stay readable |
| fee on a resting order | none | none |
| smallest order | 5 shares | 0.01 share |

So only Polymarket US is used. A live book cannot be recorded without an account, and is not needed: the post's rule leaves two offers alone
until they are taken or the round ends, and the highest and lowest trade say which were taken. That also makes two months of past
rounds testable now, instead of recording for two weeks.

The exchange's rulebook forbids passing its data on. The rounds stay in `data/polymarket/` (not in git) and reports hold averages only.
Its robots file turns away AI training crawlers and allows others; the reader names itself, sends no key and stays at 5 requests a second
(the limit is 25).

## AK2 and AK3, rules fixed 2026-12-25 before the data was read (`pm_maker.py`, `pm_maker_v1`)

- **The rule:** an offer some cents above a centre and a bid as many below, set at the start, left alone, settled at the end. One share each.
- **Eight versions:** centre at 50 cents (cost, as in the post) or at the first trade; 1, 2, 3 or 5 cents each way.
- **Taken** only when a trade happened **beyond** the price, because our place in the queue is unknown. "Taken at a touch" is shown as
  the best case.
- **Choose** on 10-28 to 11-25, the best of the eight on BTC 5m. **Judge** that one on 11-26 to 12-24.
- **PASS:** above zero in both months, p <= 0.05 in the second (one observation a day), and above zero in the second month on
  BTC 15m and ETH 5m too.

A pass would lead to a paper record, then to the owner: a new venue, an account and crypto are all the owner's decisions.

## Expectation

Low. When the price is a fair guess, a resting offer earns nothing on average, and it is taken most easily when it is wrong.

## Result, 2026-12-25: FAIL, stage closed

Run once on 38,976 rounds (38,480 usable, none missing). `reports/pm_maker_2026-12-25.md`.

| | choosing month | judging month |
|---|---:|---:|
| best of the eight on BTC 5m (first trade, 5 cents each way) | -3.78 cents a round | -3.06 (t -8.2) |
| the post's rule (50 cents, 1 cent each way) | -9.49 | -8.77 (t -26.0) |
| the best one if a touch counted as taken | | -1.21 (t -3.6) |
| the same rule on BTC 15m | | -2.07 (t -7.3) |
| the same rule on ETH 5m | | -6.47 (t -16.1) |

All eight versions lose in both months, and in the best case too.

**Why** (looked at afterwards, judging month, BTC 5m): the opening price is a fair guess, 0.07 cents from the result on average. When both
sides are taken the best rule gains 10 cents; when one is, it loses 43. It needs both in 81% of rounds and gets them in 75%.

**Not tested:** moving the offers during the round. That needs a live book, so an account. The post describes offers left alone.

No paper record, no account. Nothing further is planned.
