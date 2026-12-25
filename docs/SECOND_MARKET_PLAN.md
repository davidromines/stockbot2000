# Does it work where it was not found? — plan (Stage AL)

Owner, 2026-12-25: "Add this to the project list" (ideas log #28), then "keep building". A rule that found something real should not
need the exact companies it was found on. The stress battery compares a strategy with random picks on the whole US list. This asks
where the difference comes from, and whether it is there in markets no search has read.

**Rules fixed 2026-12-25, before any strategy was measured.** "Ahead" is the return per trade, after costs, less the average of random
names bought on the same dates under the same exits.

| test | strategies | what is measured | passes when |
|---|---|---|---|
| `names` | stock pickers, factor basket | 200 random halves of the company list, each against random names of the same half | ahead in at least 95% of the halves |
| `size` | the same | the heavily and the lightly traded half of each day's list (basket: larger and smaller companies by market value) | ahead in both |
| `foreign` | rules on prices alone | foreign companies listed in the US (ADRs) | ahead, and above zero after costs |
| `etfs` | rules on prices alone | stock ETFs, without leveraged, bond, option, commodity and crypto funds | ahead, and above zero after costs |
| `indexes` | the Nasdaq timing rule | the same rule and settings on SPY, DIA, IWM, MDY, EFA and EEM | beats its average shifted calendar on at least 4 of 6 |

- **Verdict.** HOLDS: `names` (or `indexes`) was measured and nothing measured failed. FAILS: something measured failed. NOT MEASURED
  is neither.
- A test with fewer than 30 trades is not measured and decides nothing.
- The ETF list is drawn by name (`second_market.NOT_STOCKS`), fixed before the run. The same floors apply as for stocks.
- Window 2007 to now. A genome that has not had its one look at 2023+ is measured to 2022-12-31.
- Who: every strategy holding a slot and every one whose newest battery is a PASS. Afterwards a nightly run (daily [9k11], at most 6)
  measures newcomers once.
- **Shadow.** It changes no slot. What a FAILS means for a slot is the owner's decision.

**What it cannot show**

- `names` and `size` use the companies and years each strategy was picked on, so they can expose a thin edge but not confirm a real one.
- `foreign` and `etfs` are new names in the same years, and they move with US stocks. A pass there is not a second period.
- Strategies that read company statements cannot be run on ADRs or ETFs: we hold almost no statements for them.
- Prices are survivors only, for the picks and the random names alike.

## Result, 2026-12-25 (`second_market_v1`, one run)

18 strategies: 12 hold, 6 fail. Full table: `reports/second_market_2026-12-25.md`.

| slot | strategy | verdict | why |
|---|---|---|---|
| 1 | Nasdaq timing rule | FAILS | on five of six other indexes it made less than the same calendar shifted at random; ahead only on EEM |
| 2 | `paper:4aa94ad90f91` | FAILS | behind random names on the US list itself, in large and in small companies; level with them on ETFs |
| 3 | factor basket | HOLDS | ahead in all 200 halves. Size had fewer than 30 holdings a side: not measured |
| 5 | `paper:8b0b9f47a11b` | FAILS | behind random names in every one of the 200 halves, on foreign companies and on ETFs |

- **Shortlist (10 frozen): 8 hold, 2 fail.** Short-term reversal (`d38c3b8707d6`) falls behind on foreign companies and ETFs; earnings
  surprise (`f2ce93db2006`) is ahead in 80% of the halves and behind in small companies.
- `paper:82a070d32cd3`, the one earlier battery pass, is behind random names on foreign companies.
- Two price-only rules hold in all four places: momentum pullback (`488c8a6afd2a`) and low volatility (`f379189d93c2`).
- The strategies that read company statements hold, but only on `names` and `size`, the weaker tests: they were picked on these
  companies and years, and there are no statements for ADRs or ETFs to try them on.
- Slots 1, 2 and 5 now fail this, the stress battery and (2 and 5) the daily count. No slot changes: the owner decides.
