# published_basket_v1: free-cash-flow yield + earnings yield + F-score + 12-1 momentum, 10 names, monthly

Registered before the run. Pass: CAGR above zero and above the equal-weighted basket of every eligible name in both windows. The 2023-latest window was looked at once.

| window | basket CAGR (net) | every eligible name, equal weight | max drawdown | turnover / month | trades | pass |
|---|---:|---:|---:|---:|---:|---|
| 2010-2022 | +18.5% | +14.4% | 33% | 50% | 635 | yes |
| 2023-latest (one look) | +18.4% | +16.6% | 17% | 50% | 187 | yes |

**Verdict: PASS** (prices to 2026-12-14; survivors-only data, so both columns are optimistic by about the same survivorship).

Version 2. v1's backtest valued a held name at $0 on any review where the screen dropped it (a factor missing, or below a floor): fake 76%/88% drawdowns. v2 marks held names from the market (conviction._held_marks). The fix was checked on 2010-2022 only. 2023-latest: v1's defective number was seen, so v2 is that window's SECOND look for this screen; read it with that in mind.
