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

## AJ2 — beside the live rule

`profit_rotation.py` stores the chosen t next to today's t every night (`rotation_honest.t_adj`, `p_adj`) and prints it. No slot changes.

## AJ3 — the owner's decision

Whether the chosen t replaces the live one, and what bar goes with it.
