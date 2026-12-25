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
| Treasury yields · Cboe VIX · Chicago Fed · jobless claims | `treasury_yields` · `cboe` · `nfci` · `claims` | `ext_series` | none (AP2: the publishers behind the FRED series; the `nfci` and `claims` addresses are untried) |
| DefiLlama · mempool.space · Etherscan | `defillama` · `mempool` · `etherscan` | `ext_series` | none · none · `ETHERSCAN_API_KEY` |

The other seven of the 30:

| Source | Why there is no loader |
|---|---|
| SEC company facts, FINRA short volume, yfinance, Coinbase | already collected (`sec_facts`, `short_volume`, `prices`, `crypto_data.py`) |
| Binance | answers HTTP 451 from the US (`crypto_data.py`); Coinbase and Kraken cover it |
| Alpha Vantage | 25 requests a day: about 538 days for one pass over 13,451 tickers |
| FRED | its terms forbid storing its data or using it for machine learning without written consent, personal use included: its publishers instead, AP2 |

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
| AP1 | Inventory: every module, script, nightly stage, cron line, config block and document (`config/data_use.yaml`, `docs/DATA_USE.md`; reports are in the AQ1 list) | **done 2026-12-25:** 255 files: 8 use it, 14 to connect (each with its step), 78 have results to redo, 155 do not need it. `tests/regression/test_data_use.py` fails when a new file has no verdict |
| AP2 | **FRED replaced by the publishers** (`publisher_rates.py`): Treasury, Cboe, Labor Department, Chicago Fed. Moody's Baa has no free one, so the credit signal sits out | **built 2026-12-25, off** (`regimes.series_from: fred`). Load the four, `--compare`, then the owner switches; the steps are in the module |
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
| AQ1 | The list: **done 2026-12-25** (`config/retest.yaml`, `docs/RETEST_LIST.md`): 37 experiments, 25 other studies, 16 findings, with what each read. Run `retest_list.py` on the server for any registered since the backup |
| AQ2 | Freeze a dated copy of the data and record its version, so every retest reads the same thing |
| AQ3 | Inputs unchanged: rerun as a **reproduction**. It must match; a difference is a bug to find, not news. Few are unchanged: prices were repaired on 12-17 and fundamentals rebuilt on 12-23, so most tests before then read other values, whatever the new sources add |
| AQ4 | Inputs changed: register a **new version** with the old rule and pass mark unchanged, then run once |
| AQ5 | One report of old against new, and `FINDINGS.md`, `REFERENCE.md`, `CLAUDE.md` and the roadmap corrected where a result moved |
| AQ6 | Owner: whether anything live changes |

### Rules, fixed now

1. A retest never replaces the old record. New version, both kept.
2. The rule and the pass mark stay as they were. A better pass mark is a different experiment.
3. Every retest counts as a trial. Running about 30 again makes some pass by luck, so the bar is corrected for all of them together.
4. The sealed holdout stays used. A strategy that had its look gets no second one; the years it opened are no longer unseen.
5. A forward test cannot be rerun on the past. It keeps its result; a new one starts from its own registration date.
6. A test on data with an assumed publication day says so beside its result, and cannot by itself put money anywhere.
7. "Still fails" is a result and is written down like any other.
