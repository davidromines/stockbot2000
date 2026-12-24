# Stress battery for the real-money sleeves — plan (Stage AG)

Owner, 2026-12-24: "Add this to the project plan" — six stress tests that kill fake strategies before they touch real
money (an outside post, `docs/IDEAS_LOG.md` #24): random permutation, 2x costs, signal delay, parameter plateau,
multi-regime walk-forward, live fill-vs-sim audit.

## What we already have, and the gap

`robustness.py` (Phase 13 §28, built 2026-09-24) already runs most of these, but **only the factory pipeline calls it**.
None of the strategies holding real money went through it:

| sleeve | how it got its slot | battery run? |
|---|---|---|
| slot 1 Nasdaq GHM (pair fund) | registered tests `nasdaq_turning_points_v1`, `ghm_cash_v1`, `slot_stops_wide_v1` | no (not a genome) |
| slot 3 published-factor basket (conviction fund) | `published_basket_v1` v3 | no (not a genome) |
| slots 2, 4, 5, 6 Lab holders (profit rotation) | evolutionary search -> paper record -> honest luck bar | no (search survivors skip the factory) |

| # | test in the post | what exists | where | gap |
|---:|---|---|---|---|
| 1 | random permutation, beat 95% of 1,000 shuffles | random-entry null (`benchmark.py`), random genomes through the gates (`control.py`), max-T sign-flip on forward excess (`audit_selection.py`), trade-order shuffle (drawdown only, `robustness.py`) | research | no per-strategy test on shuffled data with a p-value |
| 2 | 2x costs + extra slippage | spread x2 + slippage x2, slippage x3 | `robustness.py` | not run on live sleeves; not at the **measured** live fill gap (buys at the open filled ~0.4% worse than the open, `audit_execution.py`; `entry_time_v1`: 0.74% vs the 10:00 price, 142 buys) |
| 3 | signal delay | entry +1 session, exit +1 session | `robustness.py` | not run on live sleeves; no intraday delay test for the 10:00 buy |
| 4 | parameter plateau +/-20% | +/-10% on the entry constants and the stop, holding period x0.5 / x1.5 | `robustness.py` | +/-10% only; no cliff check (smooth fall-off) |
| 5 | multi-regime walk-forward | two-period rules on every registered test; sealed 2023+ (`sealed_holders_v1`: 0 of 5 Lab holders pass); `regime_map_v1` (bull / correction / bear / rebound, risk on/off); bear-window checks (`market_checks.py`) | several modules | no single per-sleeve verdict across rolling yearly windows and regimes |
| 6 | live fill-vs-sim audit, 50-100 tiny real trades | fill vs open (`audit_execution.py`), expected vs actual per trade (`live_feedback.py`), live replicas in paper (`profit_rotation.ensure_replicas`, 12-17) | research | no per-sleeve comparison of each live trade with the same trade in its paper record |

Live trades since 12-08 per slot (buys): slot 1 2, slot 2 8, slot 3 1, slot 4 9, slot 5 12, slot 6 14. Test 6 reaches 50
trades per sleeve only for the busy Lab slots, in about two months; fill gaps can be pooled across sleeves now.

## The battery (`stress_battery.py`, built 2026-12-24)

One runner, one verdict per sleeve, every number stored (table `stress_battery`, in the backup). Adapters so every kind
of sleeve can be tested: a genome (Lab holders, factory strategies) through `simulator.simulate`, every signal it gives;
the GHM slot as it trades (QQQ or cash, 10x ATR stop) through `risk_sweep.pair_with_stop`; the factor basket through
`conviction.backtest`.

**Settled while building, before any sleeve was run:**

- **Net** is the sum of returns on a constant stake, so compounding cannot hide a bad year.
- **The cliff rule (test 4) reads a stock picker per trade.** A tighter threshold trades less, so its total falls even when
  each trade is as good; on totals nearly every stock picker would fail for that reason alone. It cuts both ways: a looser
  threshold that adds many poor trades is now a cliff. A variant that never trades counts as a failure.
- A threshold on a rank scales the share of names it selects (top 10% at 1.2 is the top 12%).
- **The sealed window stays sealed:** a genome without its one look at 2023+ is run to 2022-12-31 only (slot 5's holder).
- A test that cannot run is not a pass.
- **Not covered:** prices are survivors-only for the genomes and the basket (the null carries the same bias, the other tests
  are flattered); a genome is tested on all its signals while its slot holds 3 to 4 names; the basket slot's 10x ATR stop is
  not in its backtest; the timing rule trades too rarely for the 20-trade regime check to bite.

| # | test | how | proposed pass rule (fixed at registration) |
|---:|---|---|---|
| 1 | permutation | stock pickers: each date's picks replaced by the same number of random names from that date's eligible list (keeps timing and market, removes the selection), 1,000 runs. Timing rules (GHM): the signal's dates shifted in whole blocks (circular shift), 1,000 runs. Also the post's literal version (each ticker's returns shuffled), reported only. | real net beats >= 95% of runs (p <= 0.05) |
| 2 | costs | costs x2, and every buy charged the measured live fill gap | net > 0 in both |
| 3 | delay | entry +1 session, exit +1 session; for the 10:00 buy, +30 minutes on stored minute bars (reported while minute history is short) | net > 0 at +1 session |
| 4 | plateau | every constant, lookback, stop and hold at -20%, -10%, +10%, +20% | >= 75% of variants net > 0, and no variant at +/-20% below half the base net (no cliff) |
| 5 | regimes | yearly walk-forward windows 2007-2026 (each year out of sample for anything chosen before it) and `market_regime` labels at entry | net > 0 in >= 60% of years; no regime with >= 20 trades below -1%/trade |
| 6 | live vs sim | each live trade against the same symbol and date in its paper record (fill gap, P&L gap); pooled fill gap across sleeves | reported; a sleeve whose live result trails its paper by more than test 2's charge is flagged |

A strategy that fails the test it was chosen on (for example, a Lab holder selected for its paper record) is not
rescued by passing the others: the verdict lists every failure, and the gate counts them.

## Stages

| stage | what | effort |
|---|---|---|
| AG1 **built 2026-12-24** | `stress_battery.py`: the six tests, the three adapters, the table, regression tests (each test pinned on a synthetic strategy built to pass or fail it) | a day |
| AG2 **run 2026-12-24** | registered `stress_battery_v1` (pass rules above, fixed before the run): every real-money sleeve today plus the rotation's qualifiers; report | half a day + run |
| AG3 **built 2026-12-24**, night 1 of 20 recorded | shadow gate (`stress_gate.py`, daily.sh [9k9], table `stress_gate_shadow`): the profit rotation and any new pinned slot record the battery verdict beside each decision for 20 nights; changes nothing | half a day |
| AG4, newcomers **on since 2026-12-24** | owner: "Yes for new comers". The rotation gives a slot only to a strategy whose newest battery is a PASS (`stress_gate.block_newcomers`) | an hour |
| AG4, holders: **open** | owner decision after the 20 nights (~2027-01-20): what happens to a current holder that fails (release, halve, or keep and watch) | — |

Test 6 accrues with live trading; it is reported from AG2 on and re-read monthly.

## Result of `stress_battery_v1` (2026-12-24)

Report: `reports/stress_battery_2026-12-24.md`. Slots 4 and 6 were empty, and the rotation's only two
qualifiers already hold slots 2 and 5, so four sleeves were run. **1 of 4 passes.**

| slot | strategy | trades | permutation (needs 95%) | costs | delay | plateau | regimes | verdict |
|---|---|---:|---|---|---|---|---|---|
| 1 | Nasdaq GHM | 11 | **fail, 71.4%** | pass | pass | pass | pass | FAIL |
| 2 | Lab `4aa94ad90f91` | 191,194 | **fail, 20.1%** | pass | pass | **fail, `rsi_14 < 40` x1.2** | pass | FAIL |
| 3 | factor basket `589c667aa545` | 77 | pass, 98.8% | pass | pass | pass | pass | PASS |
| 5 | Lab `8b0b9f47a11b` | 129,675 | **fail, 0.0%** | pass | pass | pass | pass | FAIL |

- **Slots 2 and 5:** random eligible names bought on the same dates did as well or better, so the stock picking adds
  nothing. Their dates do beat random dates for the same names (100% of runs, reported only).
- **Slot 1:** 11 trades in 20 years; its calendar cannot be told from the same calendar shifted. Most of its gain is
  holding QQQ.
- **Slot 3 is a pass, not proof.** The result leans on a few holdings (checked after the run, not part of the verdict):
  without its two best it beats 93.9% of random versions, without its five best 90.6%. Survivors-only prices; the slot's
  10x ATR stop is not in the backtest; the same names from random dates did better 75% of the time.
- **Fill gap:** buys placed at the open filled 0.72% above it (59 buys, t 2.8), not the 0.4% charged in test 2. Scaled to
  that, slots 2 and 5 would keep roughly 15% and 40% of their backtest gain (an estimate, not a run). Buys moved to 10:00
  since; only 2 fills so far.

## The shadow gate, night 1 (2026-12-24)

Beside the holders it tests the five candidates closest behind the rotation's bar, so a newcomer usually has its verdict
on the night it qualifies. `stress_gate.py --report` lists the nights so far and each strategy's paper trades since.

- Holders: slot 3 would be kept; slots 1, 2 and 5 flagged.
- Next in line: 1 of 5 passes, `paper:82a070d32cd3` (+0.74% a trade against about +0.61% for random names on its dates).
  Not a finding: the Lab search saw these same years, its sealed look is unspent, and its forward record (111 trades on 29
  dates, +1.04%, t 2.71) is still under the rotation's bar of 4.12.
- For Lab strategies a fail says more than a pass: they were bred on this history, so passing it is the easy direction.

**For the holder decision:** on night 1 the only two strategies that clear the rotation's rule (slots 2 and 5) both fail the
battery. If it held a veto over holders as well as newcomers, slots 1, 2 and 5 would be in cash and only slot 3 would trade.

## The rule for newcomers (on since 2026-12-24)

- A newcomer still has to clear the rotation's own rule, and now needs a battery PASS for its current version too.
- Not tested yet, not testable, or verdicts unreadable = blocked; the slot stays empty. The gate tests qualifiers later the
  same night, so an untested one can enter the next night.
- Holders and the owner's pins are not judged by it. A holder that is released counts as a newcomer if it comes back, so
  the strategies in slots 2 and 5 could not return without a pass.
- A blocked strategy is set aside before the correlation check, so it cannot shut out a similar one that passed.
- The nightly report (`data/profit_rotation.txt`) lists each blocked qualifier and why. `block_newcomers: false` turns it off.

## What to expect

The published rules (GHM, the factor basket) have fewest constants and the longest record, so the plateau and regime
tests should be kind to them; their weak spot is test 5's bear years. The Lab holders are search survivors chosen on a
short paper record and failed the sealed 2023+ look (0 of 5), so permutation and plateau are where they are most likely
to fail. A fail is the battery working, not a reason to loosen it.
