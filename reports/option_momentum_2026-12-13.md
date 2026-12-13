# Option momentum, replicated — `option_momentum_v2`

Zero-delta at-the-money straddles, month to month, quintiles on lags 2-12 (Heston et al. 2023). 61 months with a ranking (2020-10-02 to 2026-11-02), median 118 straddles ranked a month. Monthly return per $1, equally weighted; Newey-West t (3 lags).

| cost case | losers | 2 | 3 | 4 | **winners (buy only)** | winners minus losers |
|---|---:|---:|---:|---:|---:|---:|
| mid | +0.24% (+0.13) | +3.22% (+1.73) | +0.26% (+0.11) | -1.12% (-0.63) | **+1.52% (+0.68)** | +1.27% (+0.75) |
| effective | -5.53% (-2.96) | -2.50% (-1.36) | -5.25% (-2.43) | -6.54% (-3.94) | **-3.40% (-1.64)** | +2.13% (+1.34) |
| quoted | -7.26% (-3.82) | -4.22% (-2.29) | -6.91% (-3.23) | -8.16% (-4.99) | **-4.88% (-2.39)** | +2.38% (+1.51) |

Registered rule (winners alone at effective costs: mean > 0 with t >= 2): **FAIL**
