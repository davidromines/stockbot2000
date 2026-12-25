# Outside data sources — plan (Stages AO, AP, AQ)

Owner, 2026-12-24: build the free sources from @velesxbt's list of 30; then make every existing system use the new data; then
retest every earlier test and conclusion on it. In that order: AP starts when AO is loaded, AQ when AP is signed off.

## AO — the sources

Code: `external_data.py` (store, rules, command line), `external_sources.py` (one loader each), settings `external_data`.
**State: loaders built and tested on sample answers written from each source's documentation. None has been run against the real source.**

| Source | Name | Goes to | Key (in `.env`) |
|---|---|---|---|
| CFTC futures positions | `cftc` | `ext_series` | none |
| US Treasury debt, rates, auctions | `treasury` | `ext_series` | none |
| SEC full-text search | `edgar_text` | `filing_phrases` | `SEC_CONTACT` (a name and address the SEC can write to) |
| SEC 13F holdings | `sec_13f` | `f13_quarter` | `SEC_CONTACT` |
| OpenFIGI | `openfigi` | `cusip_map` | optional `OPENFIGI_API_KEY` (much faster) |
| BLS | `bls` | `ext_series` | optional `BLS_API_KEY` (20 times the allowance) |
| BEA · EIA | `bea` · `eia` | `ext_series` | `BEA_API_KEY` · `EIA_API_KEY` |
| Finnhub | `finnhub` | `ext_earnings`, `ext_news` | `FINNHUB_API_KEY` |
| Tiingo · Stooq | `tiingo` · `stooq` | `ext_prices` | `TIINGO_API_KEY` · `STOOQ_API_KEY` (a person fills in the site's form) |
| Kalshi · Polymarket · its order book | `kalshi` · `polymarket` · `polymarket_book` | `ext_snapshots` | none, read only |
| ECB · OECD · World Bank | `ecb` · `oecd` · `worldbank` | `ext_series` | none |
| Kraken | `kraken` | `ext_prices` | none |
| Deribit | `deribit` | `ext_snapshots` | none |
| CoinGecko | `coingecko` | `ext_snapshots` | `COINGECKO_API_KEY` |
| DefiLlama · mempool.space · Etherscan | `defillama` · `mempool` · `etherscan` | `ext_series` | none · none · `ETHERSCAN_API_KEY` |

The other seven of the 30:

| Source | Why there is no loader |
|---|---|
| SEC company facts, FINRA short volume, yfinance, Coinbase | already collected (`sec_facts`, `short_volume`, `prices`, `crypto_data.py`) |
| Binance | answers HTTP 451 from the US (`crypto_data.py`); Coinbase and Kraken cover it |
| Alpha Vantage | 25 requests a day: about 538 days for one pass over 13,451 tickers |
| FRED | its terms forbid storing its data or using it for machine learning without written consent, personal use included: AP2 |

### Steps

| Step | What | State |
|---|---|---|
| AO1 | Loaders, tables, tests, nightly step `[11c]` (skips a source without its key) | **done 2026-12-24, on a branch** |
| AO2 | Owner: keys and `SEC_CONTACT` into `.env` on the server | you |
| AO3 | On the server: `external_data.py --probe`. Fix whatever a real answer breaks | open |
| AO4 | Merge outside market hours, then `./run_bounded.sh ./venv/bin/python external_data.py --backfill`, one source at a time | open |
| AO5 | Five clean nights; row counts, gaps and first dates written here; `tiingo` and `stooq` compared with `prices` | open |
| AO6 | Backup. The new tables are **not** in `backup.GROUPS`: the repository is public and vendors do not allow passing their data on. Add them once it is private (Stage AN) | waits for AN |

### What the data can and cannot say

- History loaded in one go holds today's revised figures, with an assumed publication day. A test on GDP, PCE, payrolls or OECD
  history must say so; only rows with `basis='seen'` are what was really known. Those build up from the first night.
- Kalshi, Polymarket, Deribit, CoinGecko and Finnhub's estimates have no history here: it starts the first night.
- 13F is usable about 15 days after a file's last filing day (up to 5 months after the quarter end), long shares only.
- `cusip_map` gives today's ticker. Check a dead company's own dates before joining on it.
- "material weakness" and "substantial doubt" are mentions. Most filings that say the first say there was none.
- **Nothing here fills the largest hole**, prices of dead companies. AQ will not cure survivorship bias.

## AP — every existing system uses the new data

Done when every module, script, stage, report and document has one line in the AP1 table: *uses it* (which table, through what)
or *does not need it* (why). `external_data.py --usage` prints which modules read each new table; today it is none.

| Step | What | Done when |
|---|---|---|
| AP1 | Inventory: every `*.py`, `*.sh`, `daily.sh` stage, cron line, config block, report, Control Center panel and document | no file without a line; a test fails when a new module has none |
| AP2 | **FRED**: `regimes.py` (DGS3MO) and `market_regime.py` (VIXCLS, BAA10Y, T10Y3M, ICSA, NFCI) store it in `rates` now; `regime_map.py`, `regime_filter.py` and `robustness.py` build on it. Written consent, or the publishers themselves: Treasury, Cboe, Labor Department, Chicago Fed; Moody's Baa may have no free one | owner decides; the old and new series compared before the switch |
| AP3 | One way in: signals read through `as_of()` or a feature builder on it, never the tables | a test refuses direct reads elsewhere |
| AP4 | Checks: `freshness.py` watches each new table against its source's own calendar; `data_dictionary.py` rebuilt | a stopped source is noticed |
| AP5 | Prices: `ext_prices` against `prices`, daily returns, differences reported (`dataset_compare.py`) | first report |
| AP6 | Company data: 13F and filing phrases as point-in-time columns for `strategy_factory.py`, `composite.py`, `stress_battery.py`, `dead_evidence.py`; Finnhub estimates beside `sue_features.py` | columns exist; no strategy changed |
| AP7 | Market data: positions, Treasury, BLS, BEA, EIA, ECB, OECD and odds offered to `market_regime.py`, in shadow | readings recorded beside today's |
| AP8 | Crypto: Kraken, Deribit, DefiLlama, mempool, Etherscan, CoinGecko beside `crypto_data.py`; crypto trading stays off | comparison report |
| AP9 | People-facing: Control Center, `README.md`, `docs/REFERENCE.md`, the roadmap page | reviewed |

**Rule.** Connecting is not adopting. AP may not change what `ranking.py`, `profit_rotation.py`, `slots.py`, `slot_trader.py` or
`risk_engine.py` decide; a test holds that line today. Money moves only on an AQ result and the owner's word.

## AQ — every earlier test and conclusion is run again

Done when each entry in `experiment_registry`, each report in `reports/` and each result in `docs/FINDINGS.md` has a line: old
result, new result, which inputs changed, and *stands*, *changed* or *cannot be rerun* (why).

| Step | What |
|---|---|
| AQ1 | The list, from the registry on the server, and for each its inputs: did AO or AP change any? |
| AQ2 | Freeze a dated copy of the data and record its version, so every retest reads the same thing |
| AQ3 | Inputs unchanged: rerun as a **reproduction**. It must match; a difference is a bug to find, not news |
| AQ4 | Inputs changed: register a **new version** with the old rule and pass mark unchanged, then run once |
| AQ5 | One report of old against new, and `FINDINGS.md`, `REFERENCE.md`, `CLAUDE.md` and the roadmap corrected where a result moved |
| AQ6 | Owner: whether anything live changes |

At least these (AQ1 completes the list from the registry):

| Group | Tests |
|---|---|
| Real-money sleeves and the gate | `stress_battery_v1`, `second_strategy_v1`, `published_basket_v1`, `ghm_cash_v1`, `nasdaq_turning_points_v1`, second-market check, `published_shortlist_v1`, `overlap_t_v1`, `sealed_holders_v1` |
| Stops, exits, entries | `stop_width`, `stop_width_slots_v1`, `slot_stops_v1`, `slot_stops_wide_v1`, `exit_rules`, `entry_time_v1`, `earnings_skip_v1` |
| Signals and families | `alpha_bench_v1`, `alpha101_v1`, `alpha101_real_v1`, `forward_families_prospective`, `seed_free_search`, `value_score` (never run), analog forecaster, composite |
| Market timing and regimes | `regime_map_v1`, `classifier_timing_dial_v1`, `market_timing_dial_shadow_v1`, `regime_filter.py` |
| Survivorship | `twin_test_v5`, `twin_test_anchors`, `validate_v5`, French and JKP comparisons |
| Options, crypto, intraday | `options_liquid_v1`, `options_rules_v1`, option momentum, `earnings_itm_call_v1`, `crypto_swing_v1`, crypto trend grid, `pm_maker_v1`, `intraday_runner_v0_prospective` |
| Audits | Addendum F phases A–H, the Stage T funnel, the capital gate |

### Rules, fixed now

1. A retest never replaces the old record. New version, both kept.
2. The rule and the pass mark stay as they were. A better pass mark is a different experiment.
3. Every retest counts as a trial. Running about 40 again makes some pass by luck, so the bar is corrected for all of them together.
4. The sealed holdout stays used. A strategy that had its look gets no second one; the years it opened are no longer unseen.
5. A forward test cannot be rerun on the past. It keeps its result; a new one starts from its own registration date.
6. A test on data with an assumed publication day says so beside its result, and cannot by itself put money anywhere.
7. "Still fails" is a result and is written down like any other.
