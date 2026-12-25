# Counting overlapping trades once — plan (Stage AJ)

Owner, 2026-12-25: "Add this to the project list" (ideas log #26), then "keep building".

**The problem.** The rotation fills a slot when a strategy's t beats what luck reaches (4.12 among ~2,700 paper funds). That t counts
every entry date as separate evidence. Trades held for weeks overlap, so one good month is counted many times, and random stock
picks clear the bar 5-11% of the time on a 60-session record.

## AJ1 — which t is honest (rules fixed before the run)

Four ways to turn the same trades into one number:

| method | what counts as one piece of evidence |
|---|---|
| `entry` | an entry date (today's rule) |
| `overlap` | an entry date, but two dates whose trades are held together share their evidence in proportion to the overlap |
| `daily` | a session: that day's profit on everything held. The daily profits add up to the trades' own total |
| `blocks` | a stretch as long as the usual holding time, no overlap |

**Test:** funds of random stocks with no skill. Real daily returns of stocks priced the whole of 2007-2026, each stock's own average
taken out (so the true profit is exactly zero), real days reshuffled in runs of 10 sessions (all stocks together, so they still move
together). Records of 60, 120 and 250 sessions; held 5, 21, 40 and 60 sessions, half to one and a half times that; 2 or 5 stocks an
entry date. 4,000 funds per case, seed 20261225.

**Honest** means: in every case, the share of skill-less funds that pass is at most 1.5 times what the bar promises, at the 5% bar and
at the 0.5% bar (the level each strategy faces on a list of ten).
**Chosen:** among the honest ones, the method that most often finds a real edge (0.10% a day added to every position), averaged over the
cases, at the 0.5% bar. If none is honest, none is chosen.
Also reported, deciding nothing: the same test on real unshuffled stretches of days.

### Result (2026-12-25, `overlap_t_v1`, 1,500 stocks, 5,025 sessions): `daily` is chosen

| | `entry` (today's rule) | `overlap` | `daily` | `blocks` |
|---|---:|---:|---:|---:|
| worst case, times what the bar promises | 64.1x | 3.1x | 0.9x | 1.1x |
| finds a real 0.10%-a-day edge at the 0.5% bar | 36% | 4% | 4% | 2% |
| honest | no | no | **yes** | yes |

Share of skill-less funds that pass today's rule at a bar meant to let 0.5% through (`daily`: 0.2-0.4% in every case):

| record | held 5 | 21 | 40 | 60 sessions |
|---|---:|---:|---:|---:|
| 60 sessions | 8.2% | 25.9% | 29.6% | 32.0% |
| 120 | 1.9% | 10.6% | 18.5% | 20.8% |
| 250 | 0.4% | 4.9% | 10.1% | 13.9% |

- The real unshuffled days agree: today's rule lets up to 29.5% through, `daily` 0.3%.
- The 36% is not power: today's rule passes most of those funds with or without the edge.
- **An honest t is slow.** It finds a real 0.10%-a-day edge 4% of the time within a year. A t is about the Sharpe ratio times the
  square root of the years, so 2.58 takes about 1.7 years at a Sharpe of 2 and 6.7 years at 1.

## AJ2 — beside the live rule

`profit_rotation.py` stores the chosen t next to today's t every night (`rotation_honest.t_adj`, `p_adj`) and prints it. No slot changes.

**Built 2026-12-25** (`profit_rotation.daily_record`). It counts the same trades, valued every day; for all 2,724 funds the daily profits
add up to what the live rule counts. Two things are kept each night: the best 50 by either t, and every holder. First reading:

| | t by entry date (live) | t by day | chance without skill |
|---|---:|---:|---:|
| slot 2, `paper:4aa94ad90f91` | 4.51 | 1.22 | 11.4% |
| slot 5, `paper:8b0b9f47a11b` | 4.25 | 1.50 | 6.9% |
| funds that clear the bar (0.0019%) | 2 | 0 of 971 | |

Among 971 funds, chances of 7-11% are ordinary luck.

## AJ3 — the owner's decision

Whether the chosen t replaces the live one, and what bar goes with it. With today's bar the daily t would empty slots 2 and 5, and no
fund could fill a slot for years.
