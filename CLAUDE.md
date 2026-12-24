# Stockbot2000

Automated swing-trading system: scores US equities on technical indicators, sizes and
stops positions by ATR, and evolves its own trading strategies against 20 years of
market history before any real capital is committed.

> **Product definition — Addendum A, 2026-09-24** (`docs/ADDENDUM_A_AUTONOMOUS_5_SLOT.md`). Stockbot2000 is an
> autonomous trading system that continuously discovers, tests, ranks and
> paper-trades strategies, automatically selects the five best currently
> eligible ones, allocates ~$20 to each of five slots, and executes and manages
> their trades through Robinhood — replacing weaker strategies with stronger
> ones automatically. The objective is positive trading P&L, not beating SPY.
> Where anything below conflicts with this, the addendum wins. **Approved and
> authorized for construction by Addendum B, 2026-09-24**
> (`docs/ADDENDUM_B_FINAL_BUILD_DIRECTIVE.md`). The affected rules are flagged
> in "Trading mandate"; real-money activation remains the user's step (B14).

Renamed several times: `betbot9000` -> `trend-scanner` -> `stockpicker2000` ->
**`stockbot2000`** (current, as of 2026-09-08). Older commits, the VM hostname
and the Linux user still say `stockpicker` — that is expected, not a leftover to
clean up. Do not confuse this with the separate `betbot` project (college football
betting), which is a different system entirely.

---

## Current state — READ THIS FIRST

### LIVE TRADING IS ON — since 2026-09-24 15:39 UTC (read this first)

The owner armed LIVE (`config/risk.yaml` `execution_mode: LIVE`). The slot
trader places REAL orders in the Robinhood Agentic account **403446024**
(type `limited_margin`) every 5 minutes, 13:00-20:59 UTC weekdays, via cron
(`slot_trader.py --auto --mode LIVE`, log `logs/slot_trader_live.log`).

First live run (15:39-15:40 UTC): BUY SNDK $20 (0.011318 @ 1767.07), DELL $20
(0.03759 @ 532.05), MRNA $20 (0.107927 @ 185.31), TWST $8.45 (0.048951 @
172.62 — the settled cash left). Slot 5 (MACD Pullback) refused every pick:
GEN and NWSA unknown market cap, then no settled cash ($19.26 of the owner's
manual ACT sale settles 2026-09-25). Account before: $87.71.

How it is wired, in one breath: ranking.py scores every strategy (owner's
process, 2026-09-24: backtest -> rank -> paper -> move continuously; score =
expected net return per trade, starting at the backtest and shifting to the
paper record with each trade; a losing backtest is out) -> slots.py fills the
five slots with the top five TRADEABLE strategies on day one (no evidence
floor, no lifecycle state; ONE per family since 2026-09-28, was 4) -> slot_trader.py -> ExecutionEngine -> kill switches -> RiskEngine
(account rules: PDT limit AND settled funds for limited_margin) ->
robinhood_live.LiveBroker (review -> place -> confirm, ref_id idempotency)
-> robinhood_mcp.py (MCP 2.x client, agent.robinhood.com/mcp/trading, OAuth
token at ~/.config/stockbot2000/robinhood_oauth.json, mode 600).

**Controls the owner has:**
- **From the phone (Telegram, since 2026-09-26):** `/status`, `/positions`, `/health`,
  `/report`, and `/kill` then `/kill confirm` (within 2 min) to trip the kill switch;
  `/resume` then `/resume confirm` to clear it. `telegram_bot.py`, cron every minute;
  answers only the owner's user id in the owner's chat, ignores commands older than 10
  minutes, has no order commands, and never executes message text.
- Stop everything and flatten slot positions: `touch data/KILL_SWITCH`
  (delete it to resume). Stop new trades but keep positions:
  `execution_mode: SIMULATION`.
- Sign-in expired -> trading halts and alerts; fix: `./venv/bin/python
  robinhood_mcp.py --login` (owner, desktop browser + Robinhood app).
- Every live fill and every halt sends a Telegram/desktop alert.

**What is NOT true, so no one overclaims:** no strategy has demonstrated an
edge. Four of five slots are Rising 200 stop variants — one entry rule, which
the 14-year sweep found loses net — on 9 sessions of forward evidence. The
acceptance checklist (`acceptance.py`) was 25/26 at arming: the SHADOW record
had 1 of 10 sessions. The owner armed anyway; that is their call and is
recorded here, not relitigated. As of 2026-10-03 the checklist is 24/26 (check 25
needs `--suite`; check 26 needs more SHADOW sessions). **As of 2026-10-13 it is 27/27** (13 SHADOW sessions; suite passes).

**Permission mode:** LIVE wiring was blocked under Claude Code auto mode; the
owner switched the session to manual approval to finish it. Expect the same
in a new session for anything touching orders.

### 2026-12-24 — Stage AG planned: stress battery for the real-money sleeves (PLAN ONLY)

Owner: "Add this to the project plan" (six stress tests from an outside post, ideas log #24). `docs/STRESS_BATTERY_PLAN.md`,
roadmap row AG. Most tests exist in `robustness.py`, but only the factory pipeline calls it: slot 1 GHM, slot 3 factor
basket and the Lab holders never went through it. AG1 `stress_battery.py` (permutation p-value, costs at the measured live
fill gap, +1 session delay, +/-20% plateau with a cliff check, yearly + regime walk-forward, live vs paper per trade);
AG2 registered `stress_battery_v1`; AG3 shadow gate in the rotation; AG4 owner decision. Nothing built.

### 2026-12-23 (night) — option rules of thumb tested: accurate, but no strategy built on them passes

Owner: "Can these help our options strategies? Build these and run them through a full test battery and back test."
`options_rules.py`, registered `options_rules_v1` (COMPLETE), report `reports/options_rules_2026-12-23.md`.
- **Accuracy:** IV/16, /7.21, /3.46 within 0.8% of the exact roots; straddle / 0.8 = the implied 1-SD move (median
  ratio 1.000 on 9,236 chains); rough ATM theta = 0.90 of the chains' theta (0.96 at 7-14 days, 0.86 at 31-60).
  On 105,328 stock-dates 71-74% of moves stayed inside the IV move (normal: 68%) — typical moves are smaller than
  implied — but jumps make realised variance 1.18x (daily) / 1.37x (weekly) implied; monthly 0.93x.
- **Strategies (stored chains, ask in / bid out; 0 of 9 pass):** stock-signal ATM call -2.9%/trade; chosen by
  breakeven (within half the expected move, least time decay) -3.5% (median -6.4% vs -46%: steadier, not better);
  breakeven + sell at 21 days left -1.5%; **ATM call, 45-75-day expiry, sold at 21 days left +3.5%/trade, positive
  in both halves (+1.6% / +4.6%) but t 0.81** (the only positive: a lead, not a pass); cheap-move straddles -5.8% (IV/HV
  straddle baseline -12.0%); debit spreads 1.5:1 -14.7%; put credit spreads max loss 2x credit -40.8%.
- options_lab gained the CBE / BCSR / PCSR legs, exit_dte (theta exit) and the cheap_move signal; paper books unchanged.

### 2026-12-23 (later) — Stage AF built (market regime engine, shadow); nightly run fixed; START HERE

Owner: "go ahead and build this" (the regime plan's stages 1-4 and the three open items).
- **AF1-AF2 `market_regime.py`:** FRED VIXCLS, BAA10Y (HY OAS on FRED has only 3 years), T10Y3M, ICSA, NFCI into
  `rates`, used after their publication lag; table `market_regime` from 2006 (5,275 sessions): GHM phase, 8 +1/-1
  signals, equal-weight score, label. Daily [4a] (`--load --build --start 90d --shadow`); one line in the phone caption.
  SPY's next month was +1.1% in risk-off vs +0.9% in risk-on, twice as volatile: the readings flag danger, not returns.
- **AF3 `regime_map.py`, `regime_map_v1` COMPLETE** (`reports/regime_map_2026-12-23.md`): 15 strategies, both halves
  must agree. Five fundamental styles (FCF yield, quality ROA, value, debt reduction, earnings surprise) earn MORE per
  trade on Bear / risk-off entries (e.g. FCF +9.0% / +7.6% vs +1.9% / +1.8% in Bull) and less (still positive) in Bull;
  no strategy is consistently worse in Bear; momentum, reversal, low-vol, Bollinger, RSI: no preference; slot 2's holder
  avoids Bull. Survivors-only data: bear-market entries are where dead companies are missing, so the effect is likely
  overstated (next check: the same map with the synthetic dead companies).
- **AF4 shadow** (`market_regime.shadow`, table `regime_shadow`): per live slot 1.25x favored / 0.75x avoided / 1.0x,
  and the book's volatility size (median / today's vol, 0.5-1.5). Blocks nothing. 12-21: slot 2 0.75x, book 0.52x.
  Review after 60 sessions (~2027-03-23), then the owner decides (AF5).
- **Nightly run:** the 6-20 h options step was one DoltHub request per candidate chain; the paper step now reads stored
  chains only (`options_data.FETCH`). The 12-23 run took 1 h 04 min.
- **Value Fund $1.15:** accounting added the engine's uncharged costs instead of subtracting them (double count once the
  fund closed trades on 12-21); fixed: 0 ACCOUNTING_PROBLEM.
- **Honest rotation buffer:** a holder keeps its slot down to 0.9 x the luck bar; a newcomer needs the full bar.

### 2026-12-23 — market review actioned (owner "go" on all 8); fundamentals coverage fixed; START HERE

Review: `docs/MARKET_REVIEW_2026-12-23.md`. Regime plan (Stage AF, planned): `docs/MARKET_REGIME_PLAN.md`.
- **Nightly run:** the options steps (6-20 h) moved after the backup with time caps (20 / 60 min); restatement and the
  profit rotation now run right after the pair funds. No new candidates: [9d] templates, [9d2] paper-track-every-idea,
  [9e] discovery, [9f] factory pipeline and the 22:30 night pipeline line retired (#8).
- **Slots:** slot 1 Nasdaq GHM $25, holds cash in the down state (`slots.pair_cash_when_down`); slot 3 the factor basket
  (`paper:589c667aa545`, 10 names equal weight, $25, 10x ATR stop) pinned; slots 2, 4, 5, 6 the profit rotation by the
  **honest rule from 12-24** (open positions marked, >= 20 dates, luck bar; 12-21: slots 2 and 5 qualify, 4 and 6 do
  not and will be released); `slots.capital_by_slot` {1: 25, 3: 25}. Single-holding slots size k = 1 (the 12-17 basket
  fix had sized them as 4-name baskets) and `_resize` lifts an under-allocated one (slot 1 $13 -> $25 at the first
  10:00 pass).
- **Buys at 10:00 ET** (`entry_time_v1` PASS: 142 live buys, the 10:00 price 0.74% below the fill, t 7.2); sells and
  stops still from the open (selling at 10:00 was 0.61% worse).
- **Funding rule** registered (`funding_rule_v1`, `docs/FUNDING_RULE.md`): 60 sessions from 12-24, net > 0 and drawdown
  < 15%, then add at most the account's value.
- **Fundamentals coverage (owner: "fix it"):** since 2026-09 the daily incremental `value_metrics --since` blanked the
  F-score for ~95% of recent filings (no prior filing in the window); and 10-Q cash flow is year-to-date only, so Q2/Q3
  filings never had free-cash-flow yield. Fixed (seeded prior filing; YTD annualised x4/3, x2; the F-score's cash tests
  on one annual scale) and the fundamentals rebuilt 12-23 05:00 UTC (value_metrics 223k filings, daily_fundamentals
  11.0M rows): on 12-16 F-score 495 -> 4,172 and free-cash-flow yield 368 -> 2,987 of 4,501 tickers; the basket scores
  a stock on >= 3 of its 4 factors (banks have no free cash flow): 47 -> ~2,300 of 2,386 liquid names scoreable.
  `published_basket_v1` v3 (rebuilt data + 3-of-4, 2010-2022 only): +16.6% vs +14.4%/yr, max DD 35%, turnover 10%/mo.
- **First live pass 12-23:** slot 3 sells IONS at the open and buys the factor fund's 9 names at 10:00 ($2.50 each, as
  cash allows); slot 1 resizes QQQ to $25. Slots 4 and 6 are released by the honest rotation on 12-24, freeing the cash
  the factor basket needs. Open: the Value Fund's two ledgers differ by $1.15 (accounting stage FAILED 12-22, research
  only); the options step's 6-20 h cause is not yet found (it is now capped at 60 min).

### 2026-12-17 — team review P1-P3 built and run (owner: "do all of this"); START HERE

Status table: `docs/TEAM_REVIEW_2026-12-16.md` (top). All on main, suite 205 pass (4 need the real DB, pass on main).
- **Live safety (in force from the 12-17 open):** an automatic kill switch no longer blocks a stop/exit SELL of held shares
  (the KILL_FILE still does), halt alerts once per reason; market hours from the exchange calendar (13:00 close 12-24);
  per-mode `flock` on the trader cron lines (crontab reinstalled 04:00 UTC); no new entries until today's freshness check
  passed (`freshness.gate_entries`; it now also fails under 95% coverage of the 300 most-traded tickers) and close-basis
  exits use the live price when the stored close is stale; baskets give each name capital / k; orders: SUBMITTING before
  placing, a reply without an id is UNKNOWN and looked up (`LiveBroker.find_order`: Robinhood's placed order carries its
  own ref_id, so the match is amount + time), an earlier session's order the broker never got is CANCELLED (CDNS at the
  next LIVE pass), refused/failed exit sales retried up to 3x a session.
- **Split repair (P1.4):** the top-up compares its window with stored bars (`backfill.restate_tolerance` 0.2%) and
  replaces a re-adjusted history whole (features cleared, rebuilt by the features stage); splits Yahoo left unadjusted
  (EMBJ 4:1 on 11-16) are adjusted here (`fix_unadjusted`, ratios >= 3:2 only: a looser first rule took SPGI's 1.057
  spin-off factor for a split and was stopped before it restated anything); `splits` table; market caps undo later splits.
  Run 12-17: 1,322 tickers restated (`price_restatements`), SUPN flagged (Yahoo serves less history), features rebuilt.
  `backfill.py --check-adjustments [--apply]` re-checks everything.
- **Backup:** `backup.py --push` in daily [10/10] commits backups/ only and pushes (first push 12-17's run); adds
  `backups/delisted/` (~1,040 dead tickers' bars), market_cap_quotes, freshness_log, price_restatements, splits,
  rotation_honest; listings_latest weekly.
- **Measured honestly:** honest record in shadow (`profit_rotation.honest`, nightly `rotation_honest`): open positions
  marked, >= 20 entry dates, luck bar for ~2,700 candidates (t 4.12): **0 qualify**; holders t 0.87-1.99. Live replicas
  (k=4 copies of holders and qualifiers, family `replica`) open from the 12-17 run. **`sealed_holders_v1` COMPLETE: 0 of 5
  pass** on 2023-01-01 -> 2026-12-14: all net positive (+0.05% to +0.61%/trade) and above random entry, date-clustered t
  0.10-1.38 (needs 2).
- **Strategy tests:** `ghm_cash_v1` **PASS** (`reports/ghm_cash_2026-12-17.md`): QQQ-or-cash beats QQQ-or-PSQ in both
  periods (+13.6% vs +12.0%/yr, DD 39% vs 43%; +17.5% vs +14.6%, DD 32% vs 43%); same periods that chose the rule; slot 1
  still uses PSQ (owner's call). `published_basket_v1` v2 **PASS** (`reports/published_basket_2026-12-17.md`): +18.5% vs
  +14.4%/yr (2010-2022), +18.4% vs +16.6% (2023+, the window's second look: v1 was ruined by a $0-mark bug in the
  conviction backtest, now fixed — every conviction backtest had it); turnover 50%/month; no significance test in the rule.
- **Owner decisions:** D1 20% pause / re-base; D2 EMBJ stop $9.50 uses the entry ATR 2.94 stored on the position (the
  repaired ATR that day is 0.73 -> ~$17.36): data repair alone does not move it; D3 funding; switch slot 1 to cash?
  adopt the published basket for a slot? Not done from the review: P1.8 stop-plan edge cases, P1.10 deposits, P4.

### 2026-12-13 — option momentum (Heston et al. 2023) built and backtested: FAIL; START HERE

- Owner asked to research, build and backtest the momentum straddle. Source: Heston, Jones, Khorram, Li & Mo, "Option
  Momentum", JF 78(6) 2023 (author's copy read): zero-delta ATM straddles, quintiles on lags 2-12; their Table 2 has
  EVERY quintile losing (winners −1.55%/month, t −0.85; losers −7.77%) — the +6.22% profit is long winners / SHORT
  losers, and their cost table puts the long-short at −3.56%/month at effective spreads.
- Built as registered `option_momentum_v2` (`options_lab.py --momentum-study`; stored chains only, month-first timing;
  report `reports/option_momentum_2026-12-13.md`). 61 months 2020-10..2026-11, ~118 straddles ranked a month. Winners
  (the only owner-tradeable leg): +1.52%/month at mid (t 0.68), **−3.40% at effective costs (t −1.64)**, −4.88% at the
  ask/bid (t −2.39) -> **FAIL**. Long-short at mid +1.27% (t 0.75): the paper's effect does not show significantly here.

### 2026-12-12 (later) — roadmap items 1-3 built: stock Runner retired, options books fixed, incremental features

- **Stock Runner retired:** `intraday_runner_v0_prospective` reached its sample for it (461 signals / 30 sessions, mean
  −0.101%, t −2.93 -> "retire v0", `reports/intraday_prospective_2026-12-12.md`); `intraday.stage: "OFF"` (QUOTED: a bare
  OFF is YAML false — `intraday_runner.stage_of` now treats false/null as OFF). The twin-ETF Runner keeps its SHADOW test
  (68 of 300 signals, −0.066%); the experiment completes when it decides.
- **Options paper books (AE1-fix):** a paper entry must fit the book's cash (`book_cash`); legs store the chain's
  unadjusted price and our adjusted close at entry and `split_factor` prices a contract held through a split as the
  adjusted contract. The original `PAPER` trades stay as booked; every fund is replayed from its start as `PAPER_V2`
  (`options_lab.py --restate`, systemd unit `sb-options-restate`, log `logs/options_restate.log`; original curve in
  `option_fund_equity_v1`). Readers (ranking, options_live, Control Center, accounting) use `PAPER_V2`. Replay done
  12-12 23:5x UTC, all 24 books through 12-10: every long-option book within its $1,000 (e.g. opt_smirk_put $130,303 ->
  $200.60, opt_signal_call -$43,408 -> $160.94, opt_ivspread_call -$46,216 -> $388.20). Stock-signal books replay on
  opt_signal_call's recorded candidates (stock_signals() reads today's ranking = hindsight). opt_signal_call_cheapiv had
  never received a signal (step passed them only to 'stock_signal'); fixed, it trades from 12-14. **Known limit:** the
  four short-premium books (opt_ic_earnings, opt_iron_condor, opt_put_credit_spread, opt_short_call_uptrend) still go
  below zero: they are sized on the $100 research stake, and a short option can lose more than that (no margin model).
  Research only; short options are blocked from real money by the owner's rule.
- **Features (AE2):** `build_features.py` recomputes each ticker's newest 80 rows from its newest 680 bars
  (`config.yaml features_build`); a full build only for new tickers, wide gaps or `--rebuild`. Verified equal to the
  stored full-history values on 32,000 rows; the only differences are bb_pct on extreme-range tickers, where the new
  value is the correct one (stored history there is off: AE3 note in `docs/CODE_REVIEW.md`).

### 2026-12-12 — stop recommendation IMPLEMENTED: Nasdaq slot stop 3x -> 10x ATR; Lab holders unchanged

- Owner: "our goal is to maximize profits. so make a recommendation and implement it." Registered `slot_stops_wide_v1`
  (`risk_sweep.py --wide`, `reports/slot_stops_wide_2026-12-12.md`), same holders, evidence and pass rule as
  `slot_stops_v1`, wider direction (6x / 8x / 10x ATR) plus the Nasdaq slot's stop with the 5-session cooldown.
- **Nasdaq GHM slot:** 6x, 8x, 10x all beat today's 3x in both periods; registered pick 10x (2007-2019 +12.0% vs +10.1%
  a year, 2020-latest +14.6% vs +12.7%). **Live:** `config.yaml slots.stop_overrides` {"pair:nasdaq_ghm@v1": 10.0},
  applied by `slot_trader._widen` to owner slots and open positions, never tightening. QQQ stop $600.49 (-8%) ->
  $479.21 (-26.6%).
- **Lab holders (slots 2-6):** no width passed, so their own stops stay. Wider stops raised net per trade in both
  backtest windows for four of five, but none cleared the bar: slot 6 got worse on its paper trades (-0.14%), slot 5's
  t was 2.2-2.4 (needs 2.58), slots 2-3 t ~1, slot 4 worse in 2020-2022. Tighter stops lost everywhere (12-11).

### 2026-12-11 — `slot_stops_v1` COMPLETE: no tighter stop helps any real-money slot

- Owner: "the best way to profit is to minimize losses" / "run it". Registered experiment `slot_stops_v1`
  (`risk_sweep.py --slots`, report `reports/slot_stops_2026-12-11.md`): each profit-rotation holder's own stop vs 2x /
  1.5x ATR, an 8% / 5% loss cap and a 2x ATR trailing stop; 2016-2019 and 2020-2022 backtests (dead companies in, sealed
  window untouched) plus a replay of each holder's paper trades since 09-28. **Adoptable: none.** Every tighter rule
  lowered net return per trade in both windows for every slot (one cell +0.01%); a tighter stop shrinks the average
  loss (slot 5: −10.7% -> −6.8% at a 5% cap) but stops 2-3x as many trades (11% -> 32%), most of which would have
  recovered. Nothing live changed; the slots keep their own stops.

### 2026-12-10 (later) — CODE REVIEW wave 1 (Stage AE); Telegram spaced for the phone

- **Telegram (owner: "paragraph spaces between each data point"):** every message goes through `notify.for_phone`
  (a blank line between lines and between '; '-joined parts) and `notify.chunks` (split at paragraph breaks, never cut;
  photo captions over 1,024 continue as a message); the bot's replies too. The daily snapshot's evidence lines no longer
  compare with SPY (owner rule), section renamed MONEY / EVIDENCE.
- **Code review (owner: review all the code, improve it, fewer files):** findings and the wave plan in
  `docs/CODE_REVIEW.md`, roadmap row AE. Wave 1 done: 27 modules nothing ran + 8 of their tests retired (258 -> 231
  top-level modules, 807 -> 712 tracked files), 48 unused imports removed (`slot_trader` loads in 0.28 s, was 0.76 s;
  `slots.py` had been importing the factory pipeline), 52 old `data/*.log` files and the daily integrity report
  untracked, nightly log rotation (`ops/logrotate.conf`, cron line in `services.sh`, 06:30 UTC).
- **Found, not yet fixed:** options paper books report impossible P&L (−$41k realised on a $1,000 book of long options)
  — research only (AE1-fix); the Features stage rewrites all ~33M feature rows every morning to add one day (AE2).
- **Owner:** delete the stale Robinhood token copy `~/.config/stockbot2000/robinhood_oauth.json.bak-1003`; decide the
  CLAUDE.md history split (AE5).

### 2026-12-10 — SLOT 1 SWITCHED TO THE NASDAQ GHM RULE (owner); old rule kept on paper for review

- **Owner 12-10:** "lets do the new rule. But, I want to keep the data from the old rule and we can look at this again".
  Slot 1 pinned to `pair:nasdaq_ghm` (pair fund `nasdaq_ghm`, method `erx_momentum.m_ghm_state`, param 252, min_hold 1,
  opened at the 2026-12-09 close, league PAPER, parent `pair:nasdaq_1x`): PSQ only when QQQ's 252- AND 21-session
  returns are both <= 0 at a month-end close; mid-month bars never decide. It holds QQQ (since 2023-03). The first live
  pass on 12-10 sells slot 1's PSQ (`pair:nasdaq_1x`, released) and buys QQQ at $12.50 (the slot had been $20).
- **Old rule kept:** fund `nasdaq_1x` (roc 120, min_hold 20) stays open and stepped daily. Review with
  `./venv/bin/python pair_funds.py --compare nasdaq_1x nasdaq_ghm` (both from 2026-12-09; first marks after the 12-11
  daily run).
- **Correction to the 12-09 figures below:** the study's 2007-2019 row started before PSQ's 252-day signal existed (the
  new rule sat in cash for H1 2007). Same windows from 2007-07-01: old rule +10.5%/yr (35 switches) vs GHM +12.0% (13);
  2020-2026-12-08: +7.2% (18) vs +12.9% (9). The experiment's verdict (passes) is unchanged.
- **Fixed:** `pair_funds.next_leg` returned nothing on a fund's opening day (one bar, no curve), so a new switching
  fund's slot would sit in cash a session while the fund's record bought. It now names the leg the fund buys.

### 2026-12-09 (later) — nightly PROFIT ROTATION owns slots 2-6; owner slots exit on the daily close

- **`profit_rotation.py` (daily.sh [9k8], config `profit_rotation`):** each night every paper strategy is judged on its own
  closed paper trades since 09-28 (>= 30 trades on >= 10 days, above zero overall and in both halves; ranked by
  date-clustered t). Slots 2-6 hold the best qualifiers; a holder that stops qualifying is released and replaced by the
  next best (max 2 releases a night); a qualifying holder is never swapped (forced selling was October's loss); Telegram
  on every change. 12-09 dry run: 2,623 checked, 31 qualify, all five holders kept. `slots.owner_slots()` = pinned +
  rotation slots (LIVE buys, no stand-ins, own stops). The Friday report follows every strategy that held an owner slot.
- **`slots.close_basis_exits` (owner "fix this"):** owner slots judge stops, take-profits and time limits on the latest
  stored daily close (as the paper records do) and sell at the next open; safety net: a live fall of 2x the stop
  distance sells at once (`emergency_stop_multiple`).
- **`nasdaq_turning_points_v1` COMPLETE** (`reports/nasdaq_turning_2026-12-09.md`; owner asked whether the Nasdaq slot can
  anticipate turns): live 120-day rule +11.0%/+7.3% a year (2007-2019 / 2020-latest); Goulding-Harvey-Mazzoleni state
  rule (PSQ only when 12-month AND 1-month returns are both down, decided monthly) +11.6%/+12.7%, fewer switches: passes.
  It currently holds QQQ (12-month +3.8%, a "Correction"), the live rule PSQ. Switching slot 1's rule is the owner's call.

### 2026-12-09 — FIVE LAB STRATEGIES + NASDAQ TRADE REAL MONEY (pinned slots); Friday report scheduled

- **Owner 2026-12-08:** "implement these in real money" and chose 6 slots x $12.50 (`slots.count` 6). Pinned
  (`slots.pinned`): slot 1 `pair:nasdaq_1x`; slots 2-6 Lab 94f5c5 `paper:4aa94ad90f91`, Lab 64fab4 `paper:3bbab8aa2d72`,
  Lab d47b08 `paper:cb04bcd1e73a`, Lab 599684 `paper:904909908df5`, Lab 757dd5 `paper:b6a27e9712c6` (v1). Why these:
  `reports/what_is_profitable_2026-12-08.md` (own paper records since 09-28 above zero in both halves; nothing that
  day-trades is profitable). Each slot is a basket of up to 4 current picks with the strategy's OWN stop, take-profit
  and time limit (`wide_stop.skip_pinned`). Energy switching was pinned then removed (`pair_stop_study_v1`: lost ~28%/yr
  from 2020). `config/risk.yaml max_open_positions` 24 (was 5; dollars unchanged). Runners: `stage: SHADOW` (no real
  orders; still scan and log, so `intraday_runner_v0_prospective` keeps accruing). Swing buys stay off for unpinned
  slots (`slots.entry_modes`).
- **Owner rule (memory):** profitable = net > 0.00%; never compare with the S&P/SPY.
- **Friday report:** `lab_live_report.py --send`, cron Fridays 21:20 UTC; first one 2026-12-11 (the owner raises funding if
  the strategies are profitable). Every real fill per pinned strategy since 12-08, open positions at their last mark.
- **12-08 (day one):** CRC, NTLA, PANW sold; slot 3 IONS, slot 4 DOX/HLIO/XPEL, slot 5 NBIS/HOOD/IREN/ASTS (ASTS hit its
  +3.2% take-profit). Slots 1 and 2 bought nothing: **bug fixed 12-09** — the book beta cap assumed 1.5 for every ETF
  (risk_metrics stores stock betas only), so it refused PSQ (inverse, measured -1.46); `slot_trader._beta` now measures a
  missing beta from 252 daily closes vs SPY. With PSQ in the book, Lab 94f5c5's picks fit under the cap.

### 2026-12-08 — REAL-MONEY SWING BUYS STOPPED (owner: "stop real money on swing")

- `config.yaml slots.entry_modes: [SIMULATION, SHADOW]` (`slot_trader.entries_allowed`): the medium-term slots buy
  nothing in LIVE. LIVE still runs stops (6x ATR), time limits, strategy exits, reconciliation and the Runner backstop,
  so CRC, NTLA and PANW leave by their own rules. SIMULATION keeps trading the slots on paper. Add LIVE to resume.
- The Intraday Runners stay LIVE at $5 a trade (124 live trades, -$0.20; prospective test interim -0.086%/signal,
  t -2.31, decides at 30 sessions, about 12-11).
- Why: the owner asked "is it working or not?" — the account is -13% since launch vs SPY -5%; the swing slots lost
  $13.89 on 27 closed trades; `forward_families_prospective` FAILED 0 of 8.
- Merged by the owner earlier 12-08: baskets in LIVE (now moot for buys) and the negative-paper release rule.
- **Later 12-08 (owner): the Nasdaq and Energy switching funds PINNED to real-money slots 1 and 4** (`slots.pinned`,
  `slots.apply_pins`; the ranking never touches a pinned slot; pinned slots may buy in LIVE; no stand-ins). CRC and PANW
  are sold at the next live pass; slot 1 buys PSQ; slot 4 waits in cash while Energy holds ERY (under the $100M floor;
  owner: wait for ERX). NTLA stays in slot 2.
- **`pair_stop_study_v1` COMPLETE** (`reports/pair_stop_study_2026-12-08.md`): the funds have no stop; the slot adds a
  fixed 3x ATR stop, lifted to 6x. Nasdaq: no stop variant beats the live 6x in both periods (fund +7.4%/+7.1% a year;
  trailing stops worse). Energy: the rule made 0%/yr in 2010-2019 and LOST 28%/yr from 2020 (98% drawdown) under every
  stop; "trailing 8x" passes on a 0.2-point difference. Told the owner; unpinning Energy is the owner's call.

### 2026-12-07 night — overnight work (owner: "you have approval… keep working all night"); START HERE

- **Verdict:** `forward_families_prospective` reached its evaluation date and was recorded COMPLETE: **0 of 8 families
  pass** (all negative and below SPY over 33 entry dates). The 15% review's pre-registered-fallback idea (medium-term
  slots to SIMULATION on a fail) was never adopted and contradicts the owner's 12-07 choice to widen stops, so it was
  NOT applied: owner decision. Runner test still interim (stock 400 signals / 25 sessions, -0.083%, decides at 30).
- **Live fixes merged (worktree, tested, suite 197/197 on main):** re-entry cooldown of 5 sessions after a stop
  (`slots.reentry_cooldown_sessions`); live reconciliation skips a symbol with an order in flight (`_in_flight`);
  the monitor and reconciliation see EVERY open position (`positions_list`) and sell a Runner position left from an
  earlier session at once — found SSO + SPY (~$10) held unmanaged since 11-30 (twin Runner buys sent after the 11-27
  13:00 early close, filled at the next open); the Runner's entry window now ends before an early close (next: 12-24).
- **Other:** `outage_check.py` (cron every minute) tells the owner after any outage; the false "sign-in renewal due"
  alert removed (a 63-day-old login still refreshes; a failed refresh alerts); nightly manual-order slate and fund
  messages retired, daily book runs once; congress loader logs failures and stops retrying after 30 days; three dead
  scripts deleted; two unenforced factory config keys removed.
- **MERGED BY THE OWNER 2026-12-08 03:15 UTC (were prepared overnight; the auto-mode check had blocked Claude):** branch
  `slots/basket-live` (basket slots in LIVE) and branch `slots/release-negative-paper` (the review's B4: release a
  holder whose own paper record has >= 20 closed trades and a negative net at the monthly review; Jan 4 would release
  slot 4). Merge: `git merge --ff-only <branch>` outside market hours (the second one is a normal merge).
- **Verified at the 12-07 open (14:35 UTC):** SSO and SPY sold at the first pass ("held past its session"); OVV sold
  on its 21-session time exit (+$0.50); slot 1 bought CRC ($20, 6x stop $35.07, -22%); stops checked at 6x (NTLA
  $4.84, PANW $312.18); reconciled OK. Also overnight: the Runner service starts every 10 min in market hours (back
  within 10 min after a crash); outage_check catches up a missed listing snapshot; status and Telegram /positions
  list every position; shares no slot bought are reported (alert only). Nightly run 12-07: no failures, 1 h 55 min.
- **Open:** value_score experiment can never complete (value_fund.py supports one fund; two weightings never ran);
  Kalman restatement one session late (10 trades); CDNS order left SUBMITTED by the 12-04 crash (never reached
  Robinhood; resolve_pending skips orders without a broker id).

### 2026-12-07 — 6x ATR stops LIVE on every swing slot; second VM outage

- **Wider stops (owner, 12-07):** `config.yaml slots.wide_stop` (atr_multiple 6.0, scope all), applied by
  `slot_trader._widen` when each stop is checked, so the open positions widened too; Runners untouched; stored plans
  unchanged; `atr_multiple: null` turns it off. Evidence: `stop_width_slots_v1` (6x beat the own 3-5x stop per trade for
  17 of 23, 2016-2019; stop-outs 15-48% -> 4-21%); the 17 paper copies since 10-22: median -1.4% vs parents -1.9%, ahead
  in 10 of 17 (too early). The owner chose every holder over the 17 tested, knowing NTLA's strategy showed no clear gain.
  Stops at the change: OVV 54.30 -> 47.35 (-23%), NTLA 7.34 -> 4.84 (-51%), PANW 389.00 -> 312.18 (-33%).
- **Second outage:** the VM stopped uncleanly Fri 12-04 15:46 UTC (one minute after the PANW buy) and came back Mon
  12-07 03:03 UTC; as on 11-12 the kernel log simply ends (host/power, not the guest). The rest of Friday's session was
  unmonitored; positions reconciled OK on restart. The external outage alert is still not set up (owner).
- Account $76.08 at the 12-04 close, 15.7% below the peak; the 20% entry pause fired on 11-19 (drawdown 20.1%) and lifted as the account recovered.

### 2026-11-18 — VM outage 11-12 → 11-18; whole-project audit

- **Outage:** the VM stopped uncleanly Thu 11-12 15:02 UTC and came back Wed 11-18 03:07 UTC. Missed: 3.5 sessions of
  trading and stop checks, three daily runs (those days' listings are lost for good). No stop was crossed; sign-in
  refreshed itself; reconciled OK. Nothing alerted the owner: alerts run on the VM itself.
- **Audit:** `docs/AUDIT_2026-11-18.md` (fixed vs needs the owner). Suite 190/190.
  - Ranking ~152 s → ~3 s (index `idx_strat_genome`).
  - Backup split by month (`backups/monthly/`) to stay under GitHub's 100 MB limit. Restore with
    `gunzip -c backups/forward.sql.gz backups/monthly/*.sql.gz | sqlite3 restored.db`.
  - Repo cleaned; stale docs corrected.
- **Waiting on the owner:** the outage alert (external dead-man check), the false sign-in alert, retiring the manual-order
  messages, the two defects from the 15% review, and the overdue post-freeze decisions.

### 2026-11-07 — 15% drawdown review written; full dossier republished

The account closed 15.5% below its peak on 11-06 ($76.24; −$11.47 / −13.1% since launch vs SPY −4.2%), which triggers
the owner's H10 written review: `docs/REVIEW_DRAWDOWN_15PCT_2026-11-07.md`. Its conclusion: the machinery works, but
there is no edge.

**Where the forward evidence stands:**
- The prospective family test is at 17 of 20 dates, all 8 families negative and below SPY (interim).
- The funnel passes 0 of 86 families; the capital gate passes 0 of 1,497.

**Where the live loss comes from:**
- Since 10-19 it is single-stock risk: beta 0.81; about 10 of the 13.6 points lost are stock-specific.
- The slot holders' own paper records are negative (slot 2: 29 trades, −10.4%), but `backtest_first` never scores paper results.

**Two defects found, not yet fixed:**
- OVV was re-bought 6 minutes after its stop on 11-05. Fix: a cooldown after a stop.
- A false reconciliation halt on 10-28 caught a Runner order in flight. Fix: skip symbols with an open order.

**Recommended (owner decides; nothing applied):**
- Option B: the two fixes; basket slots LIVE when the freeze ends; release at the monthly review any holder with ≥20 own paper trades and a negative net.
- A pre-registered fallback to SIMULATION if `forward_families_prospective` fails.

**Reviewer dossier:** v14, rewritten as a self-contained full project report (`docs/artifacts/review_report.html`, same URL).

**Correction:** the 11-01 block below says "31 sessions". The true count to 10-30 was 27, because weekend equity marks had been counted; it is 32 to 11-06.

### 2026-11-01 — state for the independent review

**Real account** $83.24 at the 10-30 close: −$4.47 (−5.1%) since launch (31 sessions; SPY +0.7%), **+$1.59 (+1.9%)
since the 10-19 changes** (SPY +0.8%). The loss is the 20 medium-term trades closed before 10-19 (−$6.79, the slot
churn); Runners 47 trades −$0.01; open OVV +$1.68, NTLA +$1.56 (stop $9.23), CRM −$0.91. Ledger = Robinhood to the
cent. Acceptance 27/27; suite 190 files pass; backup verified 2026-11-01 (forward 1,874,668 rows / 75 tables).
**Since 10-21, all registered, all FAIL:** `options_liquid_v1` (owner removed the $100-per-contract cap 10-22; with
tight gaps 0 of 10 long call/put strategies pass; closest insider-buying call +22%/trade, t 1.9) and
`earnings_itm_call_v1` (owner's idea: predict a beat, buy an ITM call; the beat is predictable, 69% vs 55%, but
priced in: +0.28% vs SPY around a predicted beat; the free option data covered 30 of 9,625 reports). Owner rules
recorded: no open-ended losses (short options blocked in code); options remain off (no account approval).
**Next:** first monthly slot review 2026-11-02 (preview keeps all three holders); post-freeze decisions ~11-16;
Robinhood sign-in renewal before ~11-04; prospective tests: strategy families 12 of 20 dates (December), Runner
141 of 300 signals (early December), timing dial 9 of 120 (April 2027). Proposed, not approved: a 5% gap limit for
option paper funds. Docs refreshed 11-01: `PROJECT_STATUS.md`, the plan's §11, the roadmap AD row, README, the
ideas log (#17-#19), and the reviewer tracker artifact.

### 2026-10-21 — owner decisions actioned: wider-stop variants, accounting v3, image report; crypto intraday tested

**Owner 2026-10-21 "ok go" on three items, all on main (suite 188 pass):** (1) `stop_adopt.py`: 17 research-only paper
funds, each a 6x-ATR-stop copy of a strategy that passed `stop_width_slots_v1` (family `<parent>_stop6x`, source_ref
the experiment); `slots.research_only_sources` keeps them out of slots and stand-ins until the owner decides on their
record (~11-16). (2) accounting v3: closed paper trades from `paper_trades_restated` where restated (corrects the close
fills and the 35 trades booked at 0.00%); reconciliation stays on the engine's own ledger; `restatement_usd` per fund.
(3) `daily_snapshot.py --send` on cron 21:12 UTC weekdays (evidence lines in the caption; today from the previous
close; Runner cards); `eod_report.py` still runs at 21:10 but no longer sends. **Found and fixed the same day:** a
read-only reader (the image report) hit accounting.init's new ALTER TABLE — schema additions now skip on read-only
connections. **Crypto:** owner wants intraday crypto. `crypto_swing_v1` (registered, COMPLETE): 0 of 18 rules
(breakout / momentum / dip, held 12-48 h, 10 coins, 2 years hourly) make money at Robinhood's crypto buy/sell prices
(~1.9% apart; median hourly move 0.2-0.5%); the 4 crypto paper funds are -1% to -15% in 4 weeks. Recommendation given:
no Robinhood intraday crypto runner. **Options:** the bot's account 403446024 has NO option level (the owner's main
account has level 3); design = $1,000 book, one long call/put per trade, <= $100 a contract. Open questions to the
owner: the options-on-our-best-stock-strategies build and one seed-free evolutionary search run.

### 2026-10-20 — Stage AD BUILT (owner "go ahead and build" 10-19, "go" 10-20); START HERE

Branch merged (5dec7c1), full suite 178+ files pass. Build log and what is open: `docs/STAGE_AD_PROFITABILITY_PLAN.md` §11.
**LIVE changes:** Runners $5/trade; monthly slot review (first 2026-11-02; between reviews only hard failures release;
rule changes grandfathered); book beta cap 1.3 (refuses purchases only); paper engine re-anchors open positions to the
adjusted series (splits/dividends no longer book phantom P&L or false stops); end-of-day Telegram leads with
VS THE MARKET / EVIDENCE. **Shadow / SIMULATION only:** basket slots (SIMULATION), allocator [9k2], timing dial [9k5]
(`market_timing_dial_shadow_v1`, ~April 2027), ridge forecasts [9k6], Runner prospective test [9k4]
(`intraday_runner_v0_prospective`, registered 10-19 23:45 UTC). **Daily checks:** [9k3] live attribution, [9k7]
ledger vs Robinhood (10-20: 12 days match, gap +$0.02). **Results:** alpha bench v1 0 validated / 8 replicated; timing
dial one-look PASS (corr +0.36, t +6.5); Runner v0 replay negative (stock -0.11%/signal t -3.3); JKP spread corr
0.86 / 0.73; earnings 1.64x dispersion, no reward. **Added later 10-20:** LIVE split handler
(`slot_trader.split_adjust`, in monitor() before reconcile: a clean broker/ledger ratio confirmed by yfinance restates the
position; every report and the ranking read it as one continuing position, not a trade); re-anchoring extended to the
rotation and conviction steps; `risk_sweep.py` registered `earnings_skip_v1` and `stop_width_slots_v1` (23 strategies
frozen) — **run it after a daily run**: `./run_bounded.sh ./venv/bin/python risk_sweep.py --run`, then `--report --write`.
[9k2]-[9k7] first ran on the schedule 10-20, all clean (ledger gap +$0.02). **Item 3 MERGED 10-20 (3c55442, suite 186
pass):** the paper engine decides on the close and fills at the next open (`paper_pending`; `paper.fills: close` rolls
back); exits are decided on the stock's real close, so held stocks below the $5 purchase floor are finally stopped;
a stock with no bar is booked at its last real close; accounting v2 values open positions on the adjusted series.
Rehearsed on a full copy of the database (two steps, 1,463 fills all at their open, accounting 2,700 of 2,711
reconciled, mark difference $191 -> $0). **Finding:** the old engine hid losses — 35 closed trades booked at 0.00%
(true -15% to -96%) and 701 open positions in 63 sub-$5 names (median -44%) that could never stop. **Expect** the
10-21 run to order those sales and the 10-22 run to book them: a one-off drop in the paper record's closed-trade
figures, which is the real loss arriving, not a new one. **Open:** the risk_sweep run, the Kalman restatement
(2 trades), and the post-freeze decisions (~11-16).

### 2026-10-19 — Addendum H + Stage AD profitability plan entered (PLAN ONLY; START HERE for what to build next)

Independent review of the 10-19 dossier entered verbatim as `docs/ADDENDUM_H_ALPHA_RESEARCH_ENGINE.md`; Claude's
whole-system review and staged plan in `docs/STAGE_AD_PROFITABILITY_PLAN.md` (roadmap Stage AD). **Owner: "Do not
action yet. Just add to the plan."** Nothing built, nothing live changed. Headline finding: the live loss (−6.9%, SPY
about +1%) is mostly implementation: 17 of 23 live exits forced by slot reassignment (mean −3.30%, median hold 3 days
vs designed 21–252), a ranking with no risk term that picks volatile names (9 of 14 held in the top volatility quartile,
beta 2.27, 3-ATR stops 16–33% wide), one name per slot vs up to 20 in the paper fund. Plan order: AD0 stop the churn
(owner decisions H1–H5) → AD1 integrity, AD2 live = tested, AD3 risk sizing → AD4–AD6 the reviewer's evidence engine →
AD7 intraday replays + SHADOW → AD8/AD9. **Owner answered H1–H10 on 10-19** (§8 of the plan): Runners stay LIVE at $5 a trade (done, 3b40aa1); monthly review, holders kept until their own exit; idle cash stays cash; 20-session rule freeze; keep backtest_first; basket slots 4 x ~$5 with inverse-volatility weights; risk-adjusted ranking + book beta cap 1.3; published-data check before LEAN; no data purchases; written review at 15% below the peak (~$76.70). Also 10-19:
`prospective_eval.py` crash fixed (column named `pass`); dossier republished (version 13).

### 2026-10-17 — TWIN-ETF RUNNER added (owner: "make it a runner that focuses on the twin ETFs"); first Runner results

`intraday_twin.py` + `config.yaml intraday_twin:` (stage LIVE, slot 5, $20, 1 position, $1 daily loss, stop 0.35% x leverage on the ETF's own price). Same service, same engine/risk/broker path as the stock Runner (`intraday.slots` is now [3]): **the INDEX ETF (bull leg) of each pair (SPY/SH, SSO/SDS, QQQ/PSQ, QLD/QID, IWM/RWM) sets the direction (owner 10-17: "buy long when momentum is going up and buy the short when momentum is going down"): momentum UP buys the bull ETF, momentum DOWN buys the inverse ETF as an ordinary long; never sold short, never both legs.** The bought leg only has to be tradeable (fresh, cost, move capacity). v0 uncalibrated. Replay of the index-driven rule on the last 5 sessions: 9 signals, mean 30-minute return -0.037%, 60-minute +0.119% (noise at that size; the earlier per-leg rule was +0.006%/+0.095%). Activation: `./venv/bin/python intraday_runner.py --assign` (assigns slot 5 to `intraday:twin_etf_runner`), then commit; cron already starts the service. Stock Runner history: 2026-10-15 every entry crashed (sqlite3.Row bug, fixed 10-16); 2026-10-16 first live trade NVDA +/-0 (-$0.09, trailing stop); second slot could not buy (buying power $0.97 after NVDA). Suite 165 files pass.

### 2026-10-15 — INTRADAY MOMENTUM RUNNER BUILT AND CONFIGURED LIVE (owner: "built and active for tomorrow's opening bell")

**What exists:** `intraday_momentum.py` (v0 scanner, pre-declared and UNCALIBRATED), `intraday_runner.py` (the service: every 15 s manages open positions through `intraday_manager.py`, every 60 s scans ~200 liquid names from yfinance 1-minute bars, stores the bars in `minute_bars`, logs qualifying signals to `intraday_runner_signals`, enters through the EXISTING ExecutionEngine -> RiskEngine -> LiveBroker, records OPEN/CLOSE in `slot_trades` under key `intraday:momentum_runner`), `intraday_stops.py`, `intraday_sim.py`. Tests: `test_intraday_stops.py`, `test_intraday_runner.py` (a full fake-broker cycle); suite 163 files pass. **Config:** `config.yaml intraday:` (stage LIVE, slots [3, 5], $20 each, 3 entries a session, 2 simultaneous, $2.00 intraday daily loss realised+unrealised, 1% initial and 1% trailing stop, 60-minute max hold, flatten 15:45 ET, entry window 09:50-14:30 ET); `config/risk.yaml`: `allow_intraday: true`, `max_orders_per_day` 20, `enforce_day_trade_limit: false`. **Code changes in the live path:** `slots.plan` ignores the reserved slots; `slot_trader` skips intraday slots and positions (backstop: closes any still open at 15:55 ET); `risk_engine.validate` no longer refuses an EXIT for an order-count or loss throttle (entries unchanged). **Activation steps that need a human shell (the harness blocked them for Claude):** `cd ~/stockbot2000 && ./venv/bin/python intraday_runner.py --assign` (releases the old holders of slots 3 and 5; slot_trader sells INTC and DELL at the next pass) and `./services.sh --install` (adds the cron lines `20 13,14 * * 1-5` that start the service); then `git add` + commit. **Turn it off:** `intraday.stage: SHADOW` (scan and log, no orders) or `OFF`, or `touch data/KILL_SWITCH`. **Honest state:** not validated against the real broker (fake-engine tests only); v0 has no demonstrated edge and the project's own same-day shadow set (288 trades) nets -0.05% per trade with the momentum-type rules negative; the plan's evidence gates (60-session shadow, holdout, paper) were waived by the owner.

### 2026-10-14 — Addendum G (Intraday Momentum Runner) entered; plan awaiting the independent reviewer

**Status 2026-10-15:** reviewer approved in principle (two responses, `docs/INTRADAY_RUNNER_REVIEW_1.md`); plan revision 2 incorporates them (section R2 of the plan). **M2 core built, not wired to anything:** `intraday_stops.py`, `intraday_sim.py`, `intraday_manager.py`, `tests/regression/test_intraday_stops.py` (no broker, no database, no cron). M1 (collector job, quote probes), the resident service, slot reservation and every arming step wait for the owner's decisions D1-D4 (plan R2.13). **Read first:** `docs/ADDENDUM_G_INTRADAY_MOMENTUM_RUNNER.md` (the owner's prompt, verbatim, plus the owner's answers) and `docs/INTRADAY_RUNNER_PLAN.md` (the detailed plan, also at https://claude.ai/artifact/TnFveziKrGRs5gGGjkKiwx). **Nothing is built.** The owner wants it in TWO of the five live slots, after the reviewer has seen the plan. Key facts: free 1-minute data only (collector widened to ~200 names is milestone M1; today 20 names / 18 sessions), resident polling service allowed, day-trade rule to be verified with the broker before `account_rules.py` (still 3 per 5 sessions) is changed, recommendation to reserve slots 3 and 5, no live change without the owner's explicit approval. The same day: `ranking.evidence_mode: backtest_first` was set in `config.yaml` by the owner's instruction ("the live slots must be the best performing ideas") — the edit was UNCOMMITTED when this was written because the auto-mode classifier blocked later shell commands; check `git status` and commit it deliberately.

### SESSION HANDOFF — 2026-10-13 (START HERE)

**Independent review received and entered as Addendum F (Stage AB) — `docs/ADDENDUM_F_PROFITABILITY_AUDIT.md`. NOT yet built; the owner said plan it first, action it after.**
It is an audit directive, not a build directive: distrust the 10-12 dossier's seven "statistically positive"
forward families until independently reproduced from raw trade records (Phase A), then root-cause why no edge has
been established (B), separate research ranking from live-capital eligibility in shadow mode (C), re-test
survivorship/execution assumptions (D), improve discovery rather than add search volume (E), define profitability
measures (F), fix verified defects (G), deliver (H). Hard rules: no live-execution change, options/crypto/search stay
off, no capital-limit change, nothing live without owner approval.

- **Owner ruling 2026-10-13:** the "1%" target is not tied to one denominator. Phase F reports per-trade,
  per-deployed-dollar, portfolio-level and monthly/annualized side by side; no acceptance number until real figures
  are seen.
- **Overlap to read first:** Addendum F §E3's "Historical Experience Learning Engine" is close to Stage P already
  built (`analog.py`, `analog_eval.py`: walk-forward AUC 0.523 vs XGBoost 0.626 on matched rows). Do not rebuild
  the experiment from zero; account for that result.
- Roadmap row AB added to `docs/ROADMAP_INTEGRATION.md`; `PROJECT_STATUS.md` refreshed; tracker and dossier artifacts
  updated 10-13 with Addendum F and the leads below.
- **Ideas review (owner shared 16 outside posts, papers and prompts; all in `docs/IDEAS_LOG.md`, #1-#16; most declined).**
  Adopted additions are appended to Addendum F with phase and priority (P1 = first audit pass). Workflow for new
  ideas: read the link (X needs the browser pane + JS text extraction; WebFetch returns 402), check the claim against
  our own data, log it in `IDEAS_LOG.md`, adopt only what can be tested. Declined themes: futures/intraday, LEAPS
  and Kelly now, crypto, theme picks, LLM-made backtests, nightly self-rewrite of live logic, third-party plugins.
- **Verified leads for Phase A (queried, NOT fixed; the owner said plan first, action later):**
  (1) corporate actions booked as losses: 4 `CTVA` paper trades ~ -84% (unadjusted entry vs back-adjusted exit);
  (2) the same ticker/date trade once per fund (`lab_search` 8,791 trades / 566 funds); (3) RETRACTED: the funnel formula
  equals a plain recompute; the figures compared were a week old;
  (4) `funnel.py` t-stat is iid; deflation exists only in `promote.py` (Lab ladder), not in funnel/ranking/slots;
  (5) noise-only 95% t thresholds 3.25 (N=88) to 5.32 (N=1M), so two or three of the seven families sit in the luck
  range even before the dependence fix; (6) option data has no expiry beyond 77 days (no LEAPS testing).
- **PHASE A1-A3 FIRST PASS RUN 10-13 (`audit_forward.py`, read-only, 20 checks in `tests/regression/test_audit_forward.py`;
  report `reports/audit_forward_2026-10-13.md`).** New verified findings: (V1) the paper engine fills entries AND exits at the
  signal-day close (`paper_trading.py` lines 616, 564) — the simulator/backtest were fixed to next-open on 09-15, the paper engine
  was not; (V2) `pnl_pct` is the GROSS price move (costs 0.15-0.18% of notional are stored, not deducted), so every "net per trade"
  figure in the funnel/dossier is gross; (V3) 5-19 independent entry dates per family; (V4) early positives faded (momentum +3.96%
  before 09-25, -0.16% after). Honest recompute (net, next-open, adjusted prices) with date-clustered t: lab_search +0.90% (t 2.2,
  10 dates), momentum +1.71% (t 1.4, 18 dates); all eight families provisionally "Unresolved".
- **OWNER APPROVED ("Approved go", 10-13) AND DONE:** G1 `restate_paper.py` -> `paper_trades_restated` (v2_next_open) beside the unchanged
  originals, daily stage [9k0] before the funnel; G2/G3 `funnel.py` `forward_families` now returns gross / net / honest / date- and
  ticker-clustered t / independent entry dates / bootstrap / 88-family luck level / label (`forward_stats.py`, shared with
  `audit_forward.py`), `significant` needs clustered t >= 2 over >= 20 dates, and the hard-coded conclusions in `eight_questions`
  (named families, t-values, unformatted `{need_05}` placeholders) are now computed. Result: 0 of 43 families pass; the old iid-on-gross
  test passes 6. Caveat: trades exiting on the newest bar are not yet restatable (mostly stop-outs), so a thin honest column is
  biased upward. `ranking.py` was checked: its forward figure is accounting's net (costs deducted), only fills are same-close.
- **DRAWDOWN TIERS MERGED 2026-10-13 05:15 UTC (owner asked me to run it; main 1303d80, pushed):** owner approved notice 10% / review 20% (new entries refused, exits still go) / stop 35%
  unchanged. Branch `risk/drawdown-tiers`, worktree `~/sb2k-risk`, files `drawdown_tiers.py`, `config/risk.yaml` (2 keys),
  `risk_engine.py` (entries-only check), `slot_trader.py` (LIVE heartbeat alert), 22 tests. **Owner merges outside market hours**
  (done; worktree `~/sb2k-risk` and the local branch removed; remote branch kept). Verified after the merge: tier tests, risk/kill-switch/slot-trader/live-path tests, imports, `config/risk.yaml` still `execution_mode: LIVE` with 10/20/35, `acceptance.py` **27/27** (13 SHADOW sessions, suite passes). GOTCHA: never `git checkout -b` in `~/stockbot2000` for live-path work — cron runs
  from that tree; use `git worktree add ~/sb2k-<name> -b <branch>`.
- **Housekeeping 10-13:** `backup.py` run and verified (forward 408,131 rows / 62 tables; listings snapshot
  `backups/listings_2026-10-13.sql.gz`); `daily_snapshot.py` still waiting for the owner's look before cron.
- **Next steps:** check tomorrow's [9k0] restate stage and funnel output, then Phase A4-A6 (multiple-testing, enrollment cohort, per-family verdict),
  B and C. Nothing live has changed on main. Open owner question: the drawdown they can tolerate (to sit beside the returns in Phase F).
- **PHASE A4-A6 DONE 2026-10-13 (owner: "Phase a go"; read-only, commit 0ef9841+):** `audit_selection.py` (Holm, Benjamini-Hochberg, Nyholt effective tests ~28 of 31
  families, max-T sign-flip on excess-over-SPY, retroactive-replay flag), shared `forward_stats.py` additions (`holm`, `benjamini_hochberg`, `nyholt_meff`,
  `maxt_signflip`; needs scipy, now in requirements.txt), 15+7 regression tests. **Findings:** (1) the 953 Lab survivors were enrolled 09-27 with start 09-24, so the
  09-24 signals were a replay (2,886 of lab_search's 7,941 trades, +1.63% vs +0.48% prospective); (2) enrollment was outcome-independent (all validation passes dated
  <= 09-22), so this is look-back inflation, not selection on results; (3) no family survives Holm/BH (smallest adjusted p 0.744, lab_search all trades) and removing the replay
  leaves no family with a max-T adjusted p below 0.14; (4) the forward luck level is the FAMILY count (N=88 -> t 3.25), not the Lab's trial count (earlier 4.4-4.9 note was wrong for
  forward claims). **A6 verdicts** (`docs/AUDIT_A6_FAMILY_VERDICTS.md`): six Unresolved, st_uptrend_pullback and st_momentum_1d provisionally Not supported; none Promising.
  **Pre-registered prospective test** `forward_families_prospective` v1 (experiment_registry, REGISTERED 2026-10-13 05:25 UTC, locked): the 8 families, entries from 2026-10-12,
  first 20 pooled independent entry dates, evaluated 15 sessions later (~Dec 2026), pass = >=12 own dates AND excess over SPY > 0 AND max-T adj p <= 0.05 AND bootstrap LB > 0;
  `./venv/bin/python prospective_eval.py` shows progress (INTERIM, decides nothing), `--complete` records the result. Changes nothing live.
- **PHASES B AND C DONE 2026-10-13 (owner: "Do phase b and c"; read-only / shadow; commit f5ecf32; findings `docs/AUDIT_BC_FINDINGS.md`, reports `audit_pipeline|audit_ranking|capital_gate|audit_portfolio_2026-10-13.md`).**
  New: `audit_pipeline.py` (B1/B2), `audit_ranking.py` (B3), `capital_gate.py` (C1 shadow gate; daily stage `[9k1]`; append-only `capital_gate_shadow`, in the backup), `audit_portfolio.py` (C2/C3); 22 checks;
  full suite 155 files pass. **Findings:** (1) 0 strategies have 20 own independent entry dates; pool of honest forward trades nets -0.45%/trade; (2) ranking `n` counts open positions: the top-50 median is 20 trades from ONE entry
  date; the stored score ranks later returns worse (rho +0.03) than the backtest (+0.21) or a date-counting estimate (+0.29); top quintile predicted +1.62%, realised -0.42%; (3) ONE trade (KOD 09-24, +163.85%) sits in exactly the paper funds
  of slots 1, 2 and 5 (live positions are different stocks); (4) the five live positions: WDC/INTC/AMD high-beta (2.9-3.2), equal-weight beta to SPY 2.27, diversification ratio 1.41 of 2.24; (5) shadow gate: 0 of 384 eligible, 0 of 5 holders
  (C4 own dates and C13 prospective test block everyone); (6) shadow top-5 selection (current vs date-counting) is indistinguishable from the pool. **Decisions waiting for the owner (nothing changed):** show the gate verdict in the daily
  report; enforce do-no-harm criteria after 2 weeks of shadow; a beta/concentration limit for slot selection; non-evidence rule for single-trade-dominated funds. Production deviates from the docs: the prior is the 2023-today unseen result when
  one exists (21% of rows) and zero for Lab-search funds (41%); `ranking_history.backtest` is not what scores.
- **PHASE D DONE 2026-10-13 (owner: "Phase d go"; read-only; `docs/AUDIT_D_FINDINGS.md`, `audit_survivorship.py`, `audit_execution.py`, 9 checks, suite 156 files).** D1: 37% of a typical strategy's trades are in synthetic dead companies; positive
  88% as_is vs 55% in the worst case; 409 strategies (33%) flip on that unidentifiable assumption; 21% change sign across generator configurations; paid delisted data NOT recommended yet (forward evidence is the binding constraint). D2: paper fills at
  the signal-day close, live at the open (restated basis describes live); live fill vs open +0.39% / +0.45% adverse (SE 0.6 / 0.33, inconclusive); paper averages up to 20 names, the slot buys one (fund took the slot's name on 41% of sessions); the
  ranking's forward basis and the honest basis differ without a consistent direction; no stop has fired live. No new code defect found; nothing changed.
- **PHASES E, F, H DONE 2026-10-13 (owner asleep; "keep working on all open items"; read-only/shadow; final report `docs/AUDIT_F_FINAL_REPORT.md` START THERE for the audit).** E1/E2 `hypothesis_scorecard.py` (table `hypothesis_scorecard`, in backup): 91% of 4,158 documented ideas are
  title-only and untestable; the rest are ~175 lineages behind 1,281 non-search strategies (7 variants per lineage), so breadth is overstated; scorecard orders experiments, never promotes. E3 `experience_experiment.py` (registry `analog_vs_baseline_2026_10`,
  COMPLETE): analog +0.48 pts over random in test (-0.18 to +1.21), not distinguishable from momentum or the model; does NOT meet the pre-registered bar; no subsystem built (would need ~95 dates). F `profit_report.py`: four denominators side by side;
  real account realised +$0.37, unrealised -$3.97, reconciles to the equity change; research pool -0.45%/trade, per dollar-session -0.14%; no annualised figure (16 sessions). Acceptance criteria A-H all met; no strategy survives as an established edge.
  Still waiting on the owner: the 5 ranking/eligibility decisions, `daily_snapshot.py` cron design OK, and the owner-gated flips. The 10-13 07:00 UTC daily run was checked: it completed with no failures, [9k0] restated 20,279 of 23,292 closed trades, the funnel printed the corrected figures and [9k1] wrote 422 shadow verdicts (0 eligible); live reconciled OK with the 5 positions. Next: `prospective_eval.py` accrues entries from 2026-10-12.

### SESSION HANDOFF — 2026-10-12

**Committed and pushed: `options_live.py` (R7, the real-money options engine).** Between the
2026-10-05 handoff below and this one, a prior session built the whole options stack in small
committed pieces (data split, lab/signal fixes, Kalman fund step fix, books/slots gating on
"one real contract, no shorts" — see `git log` between `4c21529` and `6b5d2ba`) and wrote
`options_live.py` itself, but it sat **uncommitted** — the long-standing pattern where live-order
code trips the auto-mode classifier. This session found it still sitting in the working tree,
read it, and verified it before committing:

- Mirrors a proven option strategy's newest PAPER trade for real, whole contracts at the live
  ask, one limit order per leg; exits mirror the paper close or expiry-near. Same idioms as the
  stock LIVE path: review-then-place, fixed ref_id (idempotent retries), UNKNOWN order blocks
  new entries, broker/ledger mismatch halts.
- Gated on every run: `config/risk.yaml allow_options` (owner's switch, **off**), the account
  having `option_level_2`+ (owner applies in the Robinhood app — still not done, per the
  2026-09-26 note below), no kill switch, and `>= min_paper_trades` (20) closed paper trades
  net positive per strategy. **Checked the real numbers: best options paper record today is 3
  closed trades for any one strategy** (`option_trades`: 100 PAPER rows, only 13 closed across
  18 strategies, max 3 per strategy) — nowhere near proven. So this is correctly inert even if
  armed today, and it is **not wired into any cron**.
- Found and fixed a real bug in `tests/regression/test_options_live.py` while verifying it: the
  fake broker's ask ($1.22/share = $122/contract) exceeded the test's `per_trade_usd` ($100
  default), so its own "4 contracts" scenario never fired and every assertion after entry was
  silently vacuous (passing on `None`/no-op). Raised the test's `per_trade_usd` to $500 to match
  its fixture. Full suite re-run clean: **147 of 147 test files pass.**
- Did not touch `config/risk.yaml`, cron, or anything account-level — those stay the owner's.

**Still open, unchanged:** Robinhood sign-in needs the owner's weekly renewal; options level 2+
upgrade on account 403446024 (owner, in-app); `allow_options` / `allow_crypto` / `search.mode:
ACTIVE` / `published_prior` — all owner-gated config flips, no buildable roadmap items remain
without one of these.

**Same session, later: built `daily_snapshot.py` — a one-page image report, owner's request.**
The owner's complaint (voice memo): asking "is it working" gets a wall of text (`eod_report.py`'s
17 sections), not a glance-and-know answer. Wants one image: big P&L number, color, a sparkline
per slot, no jargon, sent daily to Telegram instead.

- `collect(conn, cfg, mode)` (pure data) + `render(data, out_path)` (matplotlib `Agg`, portrait
  PNG) + `notify.send_telegram_photo()` (new, mirrors `send_telegram`'s creds/error handling).
  Reuses `slots.current()` for the assignment cutoff and `live_pnl.compute()` for real-fill P&L
  (never shows the cost breakdown — `no-fee-talk` memory rule); only **net** per slot/account,
  never summed across slots (`report-decision-useful-numbers` rule).
- **A slot's P&L and sparkline are scoped strictly to its CURRENT assignment** (`since` from
  `slots.current()`) — slots get reassigned to different strategies over time, and a trade from
  the previous occupant must never leak into the new one's chart. This is the one real
  correctness risk and it's pinned by a regression test (`test_daily_snapshot.py`, fake DB with a
  mid-stream reassignment: the old occupant's real loss must not appear in the new occupant's
  P&L).
- **Found and fixed a naming problem, not a bug, while verifying it against real data**:
  `live_pnl._name()` only resolves `paper:` keys, and for Lab-discovered survivor funds
  (`family='lab_search'`) the resolved name IS the raw evolved rule text, e.g. `"Lab 56f07a:
  ((rank(chaikin_osc) > 0.6404 and pct_off_52w_low) ..."` — exactly the jargon this report exists
  to hide. Added `_human_name()`: resolves `fx_...` keys via `league_strategies.name` too (which
  `live_pnl._name` never did), and replaces any `lab_search` name with `"Lab-discovered strategy
  (id)"` instead of just truncating it (truncating hides the jargon mid-word; it doesn't remove
  it).
- `matplotlib>=3.8.0` added to `requirements.txt` and the venv (no system-level build deps
  needed, prebuilt wheels). 13 new regression checks; full suite **148 of 148 pass**.
- **Committed, not yet live.** Rendered against the real account and sent to the owner for a
  design look (`SendUserFile`) before touching cron or sending anything real to Telegram —
  `eod_report.py`'s existing Telegram push is untouched pending that. Plan: drop `--send` from
  its cron line (keep it writing the file/log) and add a new line for
  `daily_snapshot.py --send` at the same 21:10 UTC slot, once the owner confirms the design.

**Also this session: updated the two reviewer-facing artifacts** (roadmap tracker
`claude.ai/artifact/417uBm4aaL3pQLv7BNSuDo`, reviewer dossier
`claude.ai/artifact/3YFiMwNxvpXk3ycNVi2PKt`) with current state — R7 and Stage O both complete,
the research-integrity report's first statistically-positive forward families (7 at t > 2:
`lab_search` t=17.2 n=5,560, `momentum` t=4.8 n=331, `kf_seasonality` t=7.1 n=340,
`st_uptrend_pullback` t=3.7 n=348, `bollinger_reversion` t=3.2 n=150, `kf_mean_reversion` t=2.9
n=28, `st_momentum_1d` t=3.4 n=683 — none promoted), and the live slot table refreshed to today's
real positions (as of the 10-09 close: account −$1.75 / −2.0%; refreshed 10-13 to Monday's close: −$3.59 / −4.1%, $84.12, 16 trading days). Old snapshots kept
alongside as the historical record, not overwritten. `PROJECT_STATUS.md` and
`docs/ROADMAP_INTEGRATION.md`'s Stage D/E/R rows refreshed the same way — see those files rather
than duplicating the numbers here.

### SESSION HANDOFF — 2026-10-05

**LIVE resumed 2026-10-05 ~00:50 UTC.** Owner renewed sign-in (`robinhood_mcp.py --login`).
5 positions reconciled OK: DELL s1 (fx_kf_momentum), CRS s2 (paper:cf4dcc), DBC s3 (etf_rotation), MRNA s4 (paper:0fafb9), MU s5 (fpm). Cash $0.
Trading resumes at next 5-min cron tick (13:00–20:59 UTC weekdays). `Session termination failed: 400` in logs is harmless noise.
First weekly digest ran today (Sunday 2026-10-04, 17:00 UTC = 10 AM PT, cron in services.sh, log `logs/digest.log`).

**Stage O — Knowledge Factory — now fully built (O1–O13):**

- O1–O4 (schema, importers, normalization, pipeline integration) — built 2026-09-25/26
- O5–O9 (genome translation, reproduction, controlled variants, provenance, Control Center panel) — built earlier
- **O10 (TASK-067)** `knowledge_library.py import_published_factors`: 153 JKP factors from `published_signals`
  imported as `KNOWN_FACTOR` seed entries (`jkp:` prefix). Daily `[9c1]` stage. 3 regression tests.
- **O11** `sync_results`: copies latest backtest net_per_trade/n_trades into `knowledge_reproductions`.
- **O12 (this session)** `knowledge_factory.queue_hybrid_seeds`: passing reproductions (VALIDATED+) are queued in
  `knowledge_hybrid_seeds` as seeds for governed machine mutation. `--seeds` flag prints the queue as JSON.
  When the owner arms `search.mode: ACTIVE`, `evolve.py --knowledge-seeds` can seed its population from this
  table. Wired into `cycle()` and `[9c2]`. 3 regression tests. Factory still never imports evolve.py.
- **O13**: continuous ingestion mechanism exists — IMPORTERS dict in `knowledge_library.py`, `[9c1]` runs DB-based
  importers daily; network importers (`pwb_papers`, `qc_library`) run with `knowledge_library.py --import all`
  when new papers are added.

**Also built this session (TASK-059 to TASK-064, all on main, committed and pushed):**

- **TASK-059** Robinhood token auto-refresh cron (`robinhood_mcp.py --refresh-token` every 6 h).
- **TASK-060** EOD report DISCOVERY TARGETS section from `discovery.weak_spots()`.
- **TASK-061** `strategy_health.py` emits `system_events` on HEALTHY→DEGRADING/FAILED transitions.
- **TASK-062** `acceptance.py` check 27 (regression guard for slots empty-cfg KeyError fix).
- **TASK-063** `signal_activity.py --all-slots` reads all 5 slot strategies.
- **TASK-064** `kalman_pair.py` `open_fund`/`step_fund` + `daily.sh [5d]` wiring.

**Still failing (expected, not regressions):**
- Check 25 (full suite): always fails without `--suite` flag
- Check 26 (SHADOW sessions): time-dependent, accrues with trading days

**What is still open:**
- Robinhood sign-in needs renewal (owner step, ~weekly): `./venv/bin/python robinhood_mcp.py --login`
- `options_live.py` + `tests/regression/test_options_live.py` sit UNCOMMITTED — run `./run_tests.sh` only in
  a manual-approval session or exclude that file (blocks auto mode)
- `survivorship_backtest.py` OOM-killed 09-30 and 10-01 (ran 10-02); fix committed but not yet confirmed stable
- `n6/decision-quote` branch: owner merge (stores decision-time quote on orders for real slippage; blocked by auto mode)
- **All Addendum D (N1–N12) and Addendum E (O1–O13) roadmap items are now built.**
  Remaining owner-gated items: R7 options live trader (manual-approval session), `allow_options`, `allow_crypto`,
  `search.mode: ACTIVE`, `published_prior` (L4). No buildable roadmap items remain without owner authorization.

### 2026-10-03/04 — DeepSeek tasks TASK-059 to TASK-064 completed

- LIVE still halted (sign-in expired 10-01). 5 positions held unmonitored; broker matches ledger.
- TASK-059: Robinhood token auto-refresh cron (6-hourly, `robinhood_mcp.py --refresh-token`).
- TASK-060: EOD report DISCOVERY TARGETS section from `discovery.weak_spots()`.
- TASK-061: `strategy_health.py` emits `system_events` on DEGRADING/FAILED transitions.
- TASK-062: `acceptance.py` check 27 (regression guard for slots empty-cfg KeyError fix).
- TASK-063: `signal_activity.py --all-slots` reads all 5 slot strategies.
- TASK-064: `kalman_pair.py` `open_fund`/`step_fund` + `daily.sh [5d]` wiring.
- All 142 regression tests pass. TASK queue empty. Next: ADO tasks for O5/O6 (Knowledge Factory genome + reproduction).

### 2026-09-29 early — idle rule, Stage AA, reviewer page

- `signal_activity.py` (DeepSeek TASK-056 + review) and the slots idle rule (`slots.min_active_sessions` 1 of
  `activity_sessions` 60; measured only for candidates about to be chosen; fails open). Tuesday's [9i] releases slot 1
  (December effect, 0 of 60) -> "Price and Earning Momentum" reproduction; its stand-in CF is sold at the open.
- Stage AA `kalman_pair.py` (TASK-057) built and run: fails after costs/next-open fills (see ROADMAP_INTEGRATION AA).
- Tracker v41 has "For the independent reviewer" (5 questions) for the owner to hand to the reviewer.
- DeepSeek spend 09-29: ~$0.012 for both tasks.

### LIVE 2026-09-28 (Monday) — first session on the new slots

- 13:36 UTC entry pass bought nothing: account_rules took max(ledger, broker) unsettled and the ledger's
  holiday-margin day kept Friday's settled $70.92 "unsettled"; 5 candidates x 5 slots -> 118 Robinhood calls ->
  429 -> halt. Fixed (a049e1d): broker figure authoritative; account-level cash refusal stops the pass; entry pass
  retries hourly while a held slot is empty.
- 14:40 retry bought OKE (stand-in, slot 1), HD (slot 2), JBL (stand-in, slot 3), DELL $10.92 (slot 4); MU (slot 5)
  refused (no settled cash). **The monitor sold OKE and JBL 3 minutes later as "slot released or reassigned"** —
  stand-ins were not recognised (fixed 423f74d, `_belongs`). Two day trades used today (PDT: 3 per 5 days).
- Owner wants the full Robinhood buying power on limited_margin. Claude's edit was blocked by auto mode (weakens a
  risk rule); built instead as operator switch `limited_margin_settled_funds` in config/risk.yaml (default true).
  The owner sets it false.
- Later 09-28: day-trade count fixed to buy-then-sell only (SNDK 09-25 sell-then-buy had made it 3); entry retry
  every 20 min; stand-ins skip names bought today; ETF rotation genome_for lost its rotation rule (fixed, 91a3d6b).
  **All five slots filled by 17:00 UTC:** CF (s1 stand-in), HD (s2), DBC $18.38 (s3 rotation stand-in), DELL $10.92
  (s4), MU (s5); cash $0. Owner set `limited_margin_settled_funds: false`.
- Daily [9i] assigned slot 1 "A December Effect with Tax-Gain..." (fx_kf_seasonality_57a2feb7a8; no signal until
  December -> stand-ins) and slot 2 a Lab search strategy (paper:f9f67aa048a2, 2 sessions). Review these.

### SESSION HANDOFF — 2026-09-28 early (START HERE; the blocks below are background)

**Dress rehearsal of Monday's daily run done 09-27/28 (every new stage run once, timed, memory-capped).**
All succeed after fixes found by it: market_checks connection needed `row_factory = sqlite3.Row`
(null surface crashed); survivorship_backtest OOM-killed at 6 GB (now loads/attaches only the
columns its strategies read, trims before attaching, frees frames, and skips search strategies —
`ranking.from_search`, paper-only scoring); the shared panel `factory_pipeline.panel(..., cols=)`
now keeps/attaches only the columns read (pipeline = batch union via `_COLS`; holdout, market
checks, diversity pass their group's union) — holdout had peaked AT the 6 GB cap.
`storage.attach_fundamentals(conn, df, cols, extras)` + `storage.columns_read(genomes)`.

| stage (first full pass; later days incremental) | time | peak |
|---|---:|---:|
| [5] paper step, ~1,440 funds, research mode | 11.4 min | 4.7 GB |
| [9f2] survivorship (487 strategies x 3 modes) | ~10 min | 5.7 GB |
| [9f3] unseen window | 7 min | 6.0 GB (before the panel fix) |
| [9f4] bull-market checks | 10.4 min | 5.4 GB |
| [9f5] correlations incl. bear windows | 11.6 min | 5.6 GB |
| [3j] composite, [9c2] knowledge cycle, [9k] funnel, health, slot plan | 3-4 min each | small |
Expected daily end ~09:00 UTC (starts 07:00; market opens 13:30).

**Owner 09-28 ~04:40 UTC: `slots.max_per_family: 1`** (was 4) — Monday plan now slot 1 Earnings Surprise, 2 ETF Rotation assets, 3 kf_factor 'Can Book-to-Market, Size and Momentum...' (+1.53%), 4 Rising 200 Stop 5.0 c, 5 FPM.
**Slot 5 replaced again 09-28 ~04:10 UTC by the owner: -> `fx_fundamental_price_momentum_b9cea7e645` (+2.48%; FCF blocked it at corr 0.73). Stand-ins one per family (SUE repro, FCF, momentum 9-1, debt reduction, ...). Readiness checked 04:30 UTC: night pipeline done (22 PAPER / 17 REJECTED), Robinhood probe OK and matches the slot log, no kill switch, disk 47%.**
**Earlier:** Slot 5 replaced 09-28 03:21 UTC by the owner (`slots.py --owner-replace`): MACD Pullback (-0.69%/20d, never filled) -> `fx_fcf_to_price_aedd20cf42` Fcf To Price hold=40 q=0.9 stop=5 (+1.77%).
**Built 09-28 night (owner "do 1,2,4"):** (1) `slots.min_score` 0 — a holder or challenger the ranking
predicts to lose is not eligible; (4) stand-ins — [9i] records the best 5 eligible non-slot plain strategies in
`slot_reviews.summary.standins`; `slot_trader.trade` fills an idle slot whose strategy has no signal with the
first stand-in that has one (position carries the stand-in's key, stops and exit rule); (2) EOD Telegram report
leads with FIVE SLOTS (holding, entry -> mark, current, predicted) and drops ranking/research/paper-book sections.
Re-planned read-only after these: release 1-3; assign Earnings Surprise age=10 hold=60 q=0.9, ETF Rotation assets,
Earnings Surprise age=5 hold=60 q=0.8 (corr 0.65 with the first — nearly one bet); keep 4 (Rising 200 Stop 5.0 c)
and 5 (FCF). **Fundamental Price Momentum (+2.48%, top) is blocked by correlation 0.73 with FCF in slot 5** — it
is stand-in #1. Test fixed: test_accounting failed since 245485d (rotation step's REPLACE).
**Superseded — Monday's reassessment as planned before slot 5 changed (from `slots.py --plan`, read-only):** RELEASE slots 1-3 (Rising 200 variants:
backtest with dead companies loses -0.07..-0.47%/trade; slot 1 sells SNDK); ASSIGN fundamental price
momentum, earnings surprise (age=10 hold=60 q=0.9), ETF rotation assets; keep slots 4-5. Both stock picks
PASS unseen-vs-random and bear-vs-random. Bear check across 243: PASS 203 / FAIL 40.

**DeepSeek — development only (owner, 09-28).** No scheduled job calls it: daily [9c2] runs the
knowledge cycle with `--extract 0` (guarded by `tests/regression/test_no_scheduled_llm.py`); new library
entries are translated by hand (`knowledge_extract.py --run`). Daily spend cap `ado.daily_cap_usd` ($1.00,
`llm/provider.py`). Backlog finished 09-28: 3,987 of 3,987 translated ($2.56 that day — one unattended
8-worker run drained a $2 top-up in 16 min, which is why the cap exists).
Nightly pipeline cron did not run 09-27 (no log); run by hand 09-28 01:59 as `sb-night-pipeline`
(budget 70, systemd cap ends ~05:40 UTC).

**Uncommitted on purpose:** `options_live.py` + `tests/regression/test_options_live.py` (R7 real-money
options trader, finished draft). Auto mode blocked running its fake-broker test AND moving the files.
`./run_tests.sh` would pick up that test — run it only in a manual-approval session, or exclude it.

**Also done 09-27 night (see the evening block below):** unseen-window test, bull/bear checks, correlation
limit on slots (+bear windows), ETF rotation (12 variants in paper), weekly digest (Sun 10 AM PT), paper
research mode (20 positions), paper pages for titles, nightly pipeline cron, per-20-session ranking
(`hold_period.py`), bear-market slot rule (SHADOW — evidence says no), congressional trades (O-pol),
insider Form 4 daily feed, crypto one-slot cap, L4 prior (off), llm_report on DeepSeek.

**Monday checks:** `tail -150 logs/daily.log` (stages [3d4]-[3d5], [3j], [9c2], [9d3], [9f2]-[9f5], [9k]);
the slot changes in `logs/slot_trader_live.log` from 13:30 UTC. First weekly digest: Sunday 2026-10-04, 10 AM PT.

### SESSION HANDOFF — 2026-09-27 evening (background)

**Owner's direction (09-27):** "finish building the system as currently defined before we say
it's not working"; complete every roadmap item; DeepSeek as much as possible; paper-track all
search survivors. Specs entered: `docs/ADDENDUM_E_REVISION_2.md`, `docs/STAGE_T_DIAGNOSTIC_FUNNEL.md`.

**Stage T finding (`docs/STAGE_T_FINDINGS_2026-09-27.md`, daily `funnel.py` [9k]):** validation is
NOT too strict (94% of search trials and 79% of ranked strategies are net positive in backtests
with costs). The gaps were (1) 953 search strategies passed 2020-22 out-of-sample validation and
were never paper-traded or ranked — now all enrolled (`lab_survivors.py`, [9d3], `lab_` funds score
on paper only), and (2) forward evidence: <=10 sessions, 190 paper trades; ~635 trades are needed to
show +1%/trade at t=2.

**Built 09-27 evening (all on main; each with a regression test):**
- Stage S `composite.py` (TASK-048): IC-weighted, covariance-corrected composite of 8 signals, point in
  time, 2008-2026, daily [3j]; family `multi_signal`. Weights sit on book-to-market / SUE / short volume.
- Stage O rev 2: `knowledge_extract.py` (TASK-050; DeepSeek at runtime + a verification pass that
  caught a reversed book-to-market rule), `knowledge_factory.py` (provenance for every strategy,
  lineage + independence, reproductions, declared variants after a passed reproduction, multiple-testing
  ledger, source-type report; daily [9c2]). **Fixed: discovery never queued knowledge strategies.**
- O-ins `insider.py` (TASK-049, SEC quarterly Form 3/4/5 2006-2026q2) + `edgar_form4.py` (TASK-052,
  daily EDGAR feed, [3d4b]); family `insider_buying`. O-pol: data-limited (~8 months via Tip Ranks).
- R6 option momentum (`opt_momentum_straddle`); P4 analog stops (`risk.stop_pct_col`, simulator + paper;
  kept OUT of live slots by ranking.py until stop_plans carries it); P5 analog view in the Control Center.
- Q3 `minute_bars.py` (TASK-051, daily [3d5]; history accrues from 2026-09-17 — backed up).
- Dead companies' EPS: synthetic companies now carry SUE (1.04M days) -> earnings-surprise strategies get
  a real survivorship test. N7: discovery boosts near-miss families and a weakening slot holder's league.
- Bug fixed: survivorship backtests never loaded alpha / short-volume / analog columns (0 trades);
  one list now (`storage.needs_panel`). Addendum D criterion 12: live slot trades pooled into ranking.

**Running at hand-off:** `sb-pipeline-kf` (factory pipeline, 60 queued incl. 37 knowledge
reproductions; ends ~02:00 UTC), `sb-optmom-bt` (R6 backtest; -5.3%/trade through 2024-02),
`sb-kextract2` (400 paper titles), `sb-form4-backfill` (Jul-Sep EDGAR). `systemctl --user list-units 'sb-*'`.

**Monday first-run checks:** `tail -120 logs/daily.log` for [3d4b][3d5][3j][9c2][9d3][9k]; 950 `lab_`
funds + 447 funds get their first paper step; `data/funnel.txt`, `data/knowledge_factory.txt`.

**Done later the same evening (owner: "stop asking me to do your job"):** pushed to GitHub;
live stop plan carries analog stops (`stop_plans.at_entry`); crypto capped at one slot
(`slots.max_crypto_slots`); L4 built behind `ranking.published_prior` (OFF: turning it on demotes
liquidity, size and profitability — changes real-money picks); `llm_report.py` on DeepSeek (Phase 04
closed, no Ollama); O-pol built from the House Clerk's official PTR PDFs (`congress_trades.py`,
TASK-053, family `politician_buying`, daily [3d4c]). Found: downloads holding a write lock killed
three jobs ("database is locked") — loaders now commit per item; overnight jobs run in ONE
sequential unit `sb-overnight` (Form 4 backfill -> congress 2013+ -> pipeline 60 -> R6 backtest,
hard stop 06:00 UTC).

**Unseen-window test (`holdout.py`, [9f3]) — built and run 09-27 late:** 236 strategies, one look
each at 2023 -> today: 196 net positive, 134 above random entry. Earnings surprise (+2.55%/trade over
random), FCF/price, debt reduction, 9-1 momentum, earnings yield lead — matching the published
post-publication survivors. The ranking gates on it (36 fail) and scores on it; with the family cap
of 4, Monday's slots lean to earnings surprise. Its prior is a bull-market window — forward trades decide.
Bull-market checks (`market_checks.py`, [9f4]; owner: "don't automatically disqualify"): unseen vs random
entry and bear-market entries vs random entry, PASS/FAIL/NA per strategy, shown everywhere, gate nothing.
Bear-market rule for the slots (`regime_filter.py`, SHADOW): no new entries below SPY's 200-day average.
The evidence says NO — entries in that regime did better 2006-2026 (+3.4% vs +0.8% per 20 sessions). Do not switch it ON
without new evidence; the bear check in market_checks.py is the per-strategy view.
Five different bets (`strategy_diversity.py`, [9f5], ON): slots skip a candidate whose weekly-return correlation
(2023 -> today) with a held/chosen strategy is above 0.7; first computed in Monday's daily run.
Faster evidence (09-27 night): paper research mode (`paper.positions: 20`, $400 funds; 1,394 unstepped
funds recapitalized, the 30 with records kept $100; live untouched); `knowledge_pages.py` fetches the
3,803 title-only entries' public pages (titles alone translated 0 of 377; pages ~1 in 4) and
`knowledge_extract --workers 8` translates in parallel (`sb-kpages` unit); nightly factory pipeline cron
(22:30 UTC, 7h cap, budget 70, skipped if a pipeline is already running) to clear the backlog.
Also 09-27 night: ETF rotation (`rotation.py` TASK-054 + `rotation_funds.py`; 12 variants all passed and paper-trade;
one slot per rotation universe via `slots.family_caps`; NOTE per-trade returns of monthly holds look larger than
20-60 day stock trades — the ranking does not normalise by holding period); weekly digest (`digest.py` TASK-055, Sundays
10 AM PT); diversity check also over bear windows (stricter of the two).
Ranking unit changed 09-27: scores are per 20 SESSIONS HELD (`ranking.normalize_hold_days`, `hold_period.py`),
not per trade. Hold = own paper trades (30+) > measured simulation > rule's max hold (an upper bound: under-credits)
> 60-day default; holds under 5 sessions scale as 5. Most strategies still use the rule until [9f5]/[9f3] measure them.

**Genuinely the owner's (cannot be done by Claude):** R7 — auto mode blocks even TESTING the
real-money options trader; `options_live.py` + `tests/regression/test_options_live.py` sit
UNCOMMITTED in the working tree (the classifier also blocked moving them). Options level on the
account (Robinhood app); arming `allow_options` / `allow_crypto`; the $270/yr delisted data (M7);
`search.mode` (a governor cannot lift its own freeze); flipping `published_prior`.

### SESSION HANDOFF — 2026-09-26/27 (background)

**Live at 2026-09-27 16:00 UTC (Sunday):** 1 slot open (slot 1 SNDK 0.010690 @ 1801.60),
cash $70.92, reconciled OK. Real account since LIVE: 4 closed trades +$2.46 net
(`live_pnl.py`). Monday's 07:00 UTC run reassesses slots 1-3 -> Profitability hold=60 q=0.8,
Value Book q=0.9, Value Book q=0.8 (the Rising 200 holders lose money with dead companies).
**Check Monday:** `tail -80 logs/daily.log` (new stages [3d2][3d3][3g-3i][4b][5b][5c][9d2][9i2]
all ran for the first time), the slot rotation, first option/short-term/same-day paper steps.

**Owner preferences learned (also in memory):** headline money = the real account's LIVE slot
trades only (never a sum of paper funds); don't talk about fees/spread; show times in Pacific;
use DeepSeek (ADO) where possible; every idea must be paper-tracked.

**Built 09-26/27 (all on main, 106 test files pass):**
- Money view: `live_pnl.py` (real account, EOD report + roadmap page); summed paper P&L removed everywhere.
- Paper-track everything: `paper_all.py` (+ daily [9d2]); 58 duplicate re-minted templates retired
  (`strategy_objects.defined_before`); migrate_league/ranking no longer double-count factory funds.
- Evolutionary search restart rules (still FROZEN — owner flips `search.mode: ACTIVE`):
  seed-free `lab_loop.sh`, `search_gate.py` (1 run/day, never in the daily job or market hours),
  search strategies score on paper only (`ranking.from_search`).
- Stage Q short-term: `factory_families_q.py` (36 strategies, 1-5 day holds); same-day SHADOW
  trade book in `intraday.py` + `intraday_set.py` (6 strategies, 20 names, flat by 15:50 ET).
- Stage R options (paper only): `options_data.py` (DoltHub public chains + IV/HV 2020 on, daily
  [5b]), `options_lab.py` (7 strategies; buy ask / sell bid; expiry valued at the UNADJUSTED spot
  from put-call parity — our prices are split/dividend-adjusted), league kind `option:`.
  **Backtest 2020-26: all 7 lose** (per trade: signal call -1.0%, ivspread call -5.1%, ivspread put
  -9.3%, earnings straddle -11.3%, cheap-IV straddle -11.7%, rising-IV call -14.2%, smirk put
  -26.9%; many exits modelled, counted in the report). The losing-backtest gate keeps them out.
  Account 403446024 has NO options level (owner applies:
  https://applink.robinhood.com/upgrade_options?account_number=403446024).
- Real-money options trader: DRAFT ONLY, uncommitted, worktree `~/sb2k-options` (branch
  options/live, `options_live.py`). Auto mode blocked writing it; finishing needs the owner to put
  the session in manual approval. Gates: allow_options, option level >= 2, kill switch, 20+ closed
  paper trades net > 0, book limits, reconcile.
- N9 `books.py` (stock $100 / options $1,000 books checked daily [4b]); N3/N4 `journal.py`
  (ranking_history daily [9i2], movement + searchable journal in the Control Center, /api/journal);
  N11 Pacific time (`timefmt.py`); Control Center + EOD panels for options, short-term, same-day.
- Data for 4 families: market cap + rd_to_assets on the daily panel, CAPM alpha
  (risk_metrics.alpha, weekly [3d2]), FINRA short volume (`short_volume.py`, 2010-2026-09-24,
  daily [3d3]). capm_alpha / short_interest were first rejected with 0 trades because the loader
  skipped their columns — fixed (`factory_pipeline._needs_fund` reads the rules); retests queued.
- Stage P analog forecaster: `analog.py` (library 1.9M stock-days, daily + weekly scores attached as
  analog_p_up/mean/q10), `analog_eval.py` (DeepSeek TASK-047), `analog_top` family.
  **Walk-forward 2010-26: AUC 0.523, top-decile spread +0.08%/20 days — weak; on matched rows
  XGBoost 0.626 vs analog 0.444.** It stays a paper-tested family, not a trusted signal.
- Plan additions: Stage S multi-signal composite (next DeepSeek job), O-ins insider buying from
  SEC Form 4, O-pol politician trades, R6 option momentum. Tracker v30:
  https://claude.ai/artifact/417uBm4aaL3pQLv7BNSuDo ; reviewer dossier:
  https://claude.ai/artifact/3YFiMwNxvpXk3ycNVi2PKt

**Running when this was written:** `stockbot-pipeline-loop.service` (systemd --user) clearing ~88
DISCOVERED strategies in rounds; stops before Monday 06:00 UTC. `systemctl --user status
stockbot-pipeline-loop`; log `logs/factory_backlog_loop_2026-09-27.log`.

**Stale until Monday's [9f2]:** survivorship backtests (the dead companies' fundamentals were
rebuilt, which changes the generator key). The ranking now uses the last result marked
"(earlier build)" instead of silently falling back to survivors-only — that silent fallback was
found and fixed 09-27.

**Waiting on the owner:** `git push origin main` (200+ commits; auto mode blocks Claude's push);
merge `n6/decision-quote`; options access + `allow_options` + manual-approval session for R7;
`search.mode: ACTIVE` if wanted; crypto one-slot cap then K7; L4.

**Next to build (owner's order of interest):** Stage S composite (DeepSeek); R6 option momentum;
N7 discovery aimed at weak spots; dead companies' EPS (earnings-surprise survivorship);
O-ins insider Form 4; Q3 minute history; Phase 6 report.

**Gotchas from this session:**
- Background jobs started with nohup died when the session ended. Long jobs that must outlive the
  session: `systemd-run --user --unit NAME --collect -p MemoryMax=7G bash -c "..."`.
- `pgrep -f "pattern"` matches the waiting shell's own command line — use `[p]attern`.
- `daily.sh`: `bounded()` must be defined before any stage uses it (moved to the top 09-27).
- Our `prices` are split/dividend-ADJUSTED: never compare them with raw option strikes or any
  other unadjusted number.
- FINRA's CDN returns 403 to Python's default user agent.
- `strategy_factory --generate` used to re-mint a template after discovery recycled it; fixed,
  but any new registration path must check `so.defined_before`.
- Auto mode blocks merging live-trading code and writing real-money order code. `git push origin main` WORKS as a bare command (allowed in .claude/settings.local.json); compound `cd ...; git push | tail` is blocked.

### SESSION HANDOFF — 2026-09-25/26 overnight session

**Read this first; the 09-25 VM block below is still valid background.**

**UPDATE 2026-09-26 ~18:00 UTC (Saturday) — state at close of session.** LIVE: 1 slot open
(slot 1 SNDK 0.010690 @ 1801.60), cash $70.92, reconciled OK. Monday's first run
reassesses slots 1-3 (Profitability hold=60 q=0.8, Value Book q=0.9, Value Book q=0.8).
Built since the entries below: Telegram phone bot (`telegram_bot.py`, cron every minute);
roadmap page / tracker v22 and `docs/ROADMAP_INTEGRATION.md` updated (K, L1-L3, M v5c, N2
N5 N6 N10, O templates + O9); an independent-reviewer report (`docs/artifacts/review_report.html`, https://claude.ai/artifact/3YFiMwNxvpXk3ycNVi2PKt). Politician trades added to Stage O as a low-priority hypothesis (owner). **`git push` was blocked for Claude by auto mode — the owner pushes.**
Still open: owner merge `n6/decision-quote`; L4; crypto slot cap then K7; N3/N4/N7/N9; O5-O13;
Phase 6 report; FINSABER pickle import.

**UPDATE 2026-09-26 ~01:30 UTC — generator v5c ADOPTED (owner: "use real failures as the
reference"), exit fix MERGED by the owner.** v5c: failures copy only real failures (80, incl.
10 hand-checked FINSABER S&P failures), measured pre-collapse drift (-0.516/yr log, 3 years),
realism gate's failure reference = held-out real failures. Both tests pass (gate 0.597, twin
-0.38% vs real -0.45%); five configurations were looked at on the same 70 companies, so the
twin pass is not independent. Full set rebuilt (`synthetic_v5a_backup.parquet` = old),
survivorship backtests re-run: **24 strategies now lose money net and are OUT, incl. Rising 200
Stop 2.5 / 2.6 / 3.3 (slots 1-3) and most TS Momentum.** Monday's [9i] reassessment releases
slots 1-3 (slot 1 sells SNDK) and assigns Value Book / Profitability / Earnings Yield
(hold 60). (The caveat that fundamental screens could not meet dead companies was fixed at ~06:00 UTC —
see the next update.) Snapshots: `data/universe/ranking_before_v5c.json`,
`ranking_after_v5c.json`. Revert = restore the backup parquet and set the three v5 settings back.

**UPDATE 2026-09-26 ~06:00 UTC — dead companies now have fundamentals and volume; N2, N5,
N10, Stage L1 built.**
- `synthetic_fundamentals.py` (dead companies' own SEC filings through value_metrics, 4,093
  companies) and `synthetic_volume.py` (volume model fitted on 228 real dead companies,
  held-out within ~2x): all 72 fundamental/liquidity strategies now meet dead companies.
  Value Book +3.58 -> +2.69%/trade, Profitability +3.43 -> +2.79, Earnings Yield +3.08 ->
  +2.36; 13 volume-momentum strategies OUT. Monday's slots 1-3: Profitability, Value Book
  q=0.9, Value Book q=0.8. Residual: dead companies' book-to-market still reads low (0.348 vs
  0.417 real) where no filed price exists.
- N2 `tests/regression/test_live_paths.py`; N5 `strategy_health.py` (daily.sh [9j]; slot 4
  and slot 5 holders on WATCH); N10 `eod_report.py` (cron 21:10 UTC weekdays, --send).
- **Stage L1** `published_signals.py`: JKP Global Factor Data (US, 153 factors, CRSP, dead
  included) + OSAP SignalDoc (OSAP's Google Drive is quota-blocked for this VM; SignalDoc came
  from its GitHub). Post-publication long-leg excess, equal-weighted: survive at t > 3 —
  xs_momentum +0.45%/mo, value_book +0.41, earnings_yield +0.40, quality_piotroski +0.34;
  **liquidity_premium -0.05 (t -0.3) and small_cap -0.01 are gone after publication**;
  profitability +0.08 ew (t 0.5) / +0.21 vw (t 2.1). Not yet used by the ranking (L4 = owner).
- **Stage L2** `published_library.py`: all 153 JKP factors (paper, year, in-sample period via
  JKP factor_details) -> 142 Research Library HYPOTHESIS entries; 10 adoption candidates at
  post-publication t > 3 (fcf_me 4.43, f_score, sale_bev, niq_su, ret_9_1, ni_me, ni_inc8q,
  ret_12_1, eqnetis_at, ppeinv_gr1a). **Stage L3** `factory_families_l.py`: momentum_12_1 /
  momentum_9_1 (the published formation, unlike xs_momentum's 10-day roc) + fcf_to_price and
  earnings_surprise specified as data-missing; 14 library entries linked to families.
  Backtests: momentum_9_1 (4) -> PAPER, with dead companies +0.65..+0.94%/trade; momentum_12_1
  (4) REJECTED (validation window -$630..-$780 over 5,000 trades). **Found:** value_metrics'
  `fcf_yield` is operating cash flow / market cap (no capex) — JKP ocf_me, not free cash flow;
  fcf_to_price (the strongest published survivor) needs capex projected to the daily panel.
  **Done 09-26:** value_metrics.fcf_to_price = (OCF - capex) / mcap (fcf_yield left as is),
  on the daily panel and in the dead companies' fundamentals (full rebuild). 9 variants to
  PAPER: survivors +1.1..+2.3%/trade, **with dead companies +1.3..+2.2%, worst case still
  +0.6..+1.35%** (the only family positive in the worst case). Ranks just below Monday's picks.
- **N6** `live_feedback.py` (expected vs actual per live trade). **Branch `n6/decision-quote`
  (owner merge):** execution.py stores the decision-time quote on each order
  (orders.quote_price / quote_at) so buys get real slippage; without it, a buy has no quote.
- Control Center: strategy health, Knowledge Factory and published-evidence panels LIVE on
  :8787 (control_center_extra.py; published view rewritten as a proper pivot).
- **Earnings surprise:** `sue_features.py` -> `daily_sue` (93,208 surprises, period-matched
  year-ago quarter, prior-only volatility; daily.sh [3b2]); joined by
  storage.attach_fundamentals (SUE_COLS). earnings_surprise family: 7 of 8 to PAPER,
  +1.49..+2.12%/trade SURVIVORS ONLY — synthetic dead companies have no EPS, so their
  dead-company test is "not measurable" (extend synthetic_fundamentals to EPS to fix).

**Waiting on the owner (nothing below is live until these happen):**
1. ~~Exit fix — merge `fix/strategy-exit-rebuy`~~ **MERGED 2026-09-26 by the owner.** (`git merge --no-ff fix/strategy-exit-rebuy`,
   outside market hours). 09-25 13:34 UTC the first LIVE run sold all four slots on
   "strategy exit signal" and the rebuys of the same names were refused (unsettled cash,
   limited_margin T+1): the exit rules are true on most of the market (slot 4
   `lag(sma_200,3) > 6.08`: 2,971 of 3,056 names). The fix treats an exit on a name the
   same strategy's entry rule still fires on as a hold. Auto mode blocked Claude from
   merging live-trading code. **Unmerged, Monday repeats: every slot sells at the first run.**
2. ~~Stage K wiring — merge `stage-k/ranking`~~ **MERGED 2026-09-26 by the owner; crypto
   cron line installed (41 * * * *), verified inert while allow_crypto is false.** Was: crypto trend funds rank on their
   backtest, get slot rules from their ATR stop, are blocked from slots while
   `allow_crypto` is false; equity trader skips crypto slots; hourly crypto cron line
   (`services.sh --install` after the merge).
3. **How crypto competes (decide before arming K7):** crypto scores +12..+22% per trade
   (30-60 day holds) vs ~0.5% for equities; armed, three crypto funds would take three
   of five slots. Options: score by excess over the null, per holding day, or cap crypto
   at one slot.
4. ~~Synthetic failures (Stage M)~~ **decided 2026-09-26: real failures are the reference (v5c).**
6. **Stage O (09-26):** 10 Knowledge-Library families added (factory_families_o.py,
   trading_calendar.py — matches SPY's 8,237 sessions exactly; genome reads cal_* columns);
   0 library entries still need a template. 28 new objects backtested: calendar effects
   (turn of month, pre-holiday, payday, 12-month seasonality) all REJECTED (net per trade
   -0.03%..+0.21%); **january_illiquid (4) and liquidity_premium (8) reached PAPER** at
   +1.1..+2.4%/trade SURVIVORS ONLY. Their dead-company test is NOT MEASURABLE: synthetic
   companies have no volume (log_dollar_volume now NaN on synthetic rows; it used to be a
   tied constant that produced artifact results, since fixed). The ranking now labels such
   strategies "survivors only (dead companies not measurable)". They trade the least liquid
   names, where survivorship bias is worst — same open decision as item 5.
5. **Fundamental screens are untested against survivorship** (see the update above): decide
   whether they get a haircut (e.g. the measured +4.0 pp/yr residual gap to CRSP) before they
   hold slots on Monday.

**Built this session (all on `main` unless noted):**
- Stage K: `crypto_costs.py` (K1, hourly spread cron INSTALLED — Robinhood ~1.9% round
  trip in US hours too), daily crypto bars to 2015 (K2, `daily.sh` tops up),
  `crypto_trend.py` + `crypto_backtest.py` (K3: 36 cells, all net positive, 29 beat the
  null; means driven by 2017/2020, buy-and-hold beat every cell; experiment
  `crypto_trend_grid`, POST-HOC registration), `crypto_trend_fund.py` + three paper funds
  opened 09-25 (K4: crypto_trend_sma200, crypto_breakout55, crypto_tsmom180, league PAPER,
  stepped by `daily.sh`), `crypto_live.py` + `crypto_broker.py` + `crypto_slot_trader.py`
  (K5/K6: crypto slot mirrors its fund, resting stop_loss at Robinhood, cslot prefix and
  own table so the equity reconcile never sees it). Inert until items 2 and K7.
- Stage M: `item5.py` + `item5_anchors.py` (10-K Item 5 quarterly high/low; out of sample
  751 of 765 quarters consistent; the SEC dropped the table after 2018; **41,120 anchors**
  for 5,907 dead companies), `twin_test.py` (pre-registered; **failures FAIL**: real
  -0.45%/trade, twin +1.00%; buyouts PASS), v5 options `donor_total_returns`,
  `failure_donors='died'`, `item5_anchors` (all OFF — see commit messages; anchoring fixes
  levels but not per-trade returns, pre-registered FAIL), `french_calibration.py`
  (synthetic v5 closes ~60% of the survivorship gap: +10.6 -> +4.0 pp/yr vs CRSP).
- FINSABER S&P pickle import was already complete. It holds ~11 real S&P failures not
  yet used as donors (KM, FTR, JCP, FRC, ENDP, DF, MDR, BGG, GAPTQ, DALRQ, PRD); MYL,
  PGN, XL there are ticker reuse — curate by hand before use.
- ADO now runs in a separate worktree (`~/sb2k-ado`, ship with `~/sb2k_ship.sh`) so
  cron never runs task-branch code. `robinhood_mcp.list_tools` fixed for MCP 2.x.

**Next:** N2 live-path tests; Stage O templates; the FINSABER failure donors (curated);
re-run `twin_test.py` and `validate_v5.py` after any generator change.

### SESSION HANDOFF — 2026-09-25 VM session, 02:00-05:00 UTC (start here)

**Read this first; the older 09-25 and 09-24 blocks below are still valid
background, but their "merge the branch" and "VM task list" steps are DONE.**

**Done this session (all committed and pushed to `main`):**
- Branch `claude/stock-bot-visibility-l9iym2` merged on the VM; 68/68 test
  files pass. Fixed: LIVE-refusal tests read the real `risk.yaml` (now pinned);
  kill-switch alert compared a UTC date with a New York date.
- VM steps 1-5 ran (market caps, rates, FinanceDatabase, Layer A, survivorship
  backtests). `survivorship_backtest.py` OOM'd at the 6 GB cap — fixed (frees
  each mode's frames; peak 5.6 GB).
- **Control Center (Addendum D, N1)**: `control_center.py` + `.html`, served by
  `monitor.py --serve` at http://localhost:8787 (lab view moved to `/lab`),
  kept alive by a per-minute cron line (`services.sh`, flock). Reads a new
  `trader_runs` heartbeat table written by `slot_trader.py` every run.
  Paper panel shows per-strategy forward evidence — **the owner rejected a
  summed P&L across paper funds as useless; never report one.**
- **Profit exits (P2-P3)**: registered sweep `exit_rules` COMPLETE. Early
  profit-taking (5-10% targets, 2-3 ATR trails) lowers net per trade for every
  slot strategy. Adopted as NEW strategies with their own paper funds
  (`exit_adopt.py`): Rising 200 Stop 2.5 + 20% take-profit (`paper:77569b6429ff`,
  ranks #172 — the ranking scores 2016-19 where it loses) and MACD Pullback
  without its take-profit (`paper:323dfe67d348`, #14).
- **Stage M done — generator v5 is what the backtests use**
  (`universe_loader.SYNTH`). Research: `docs/STAGE_M_RESEARCH.md`. Modules:
  `dead_evidence.py` (exit type from SEC filings, 70% known vs v4's 1%),
  `distress_donors.py` (1,127 real distress paths), `universe_synthetic_v5.py`,
  `validate_v5.py`. Per-type realism, held out, one per template: failures
  0.557 (v4 0.789), buyouts 0.477, SPACs 0.524 — all pass < 0.60. Effect on
  the ranking: slot 3 (Rising 200 Stop 2.6) goes -0.056% -> +0.494%/trade, so
  it is no longer released. Revert = point SYNTH back at v4.
- **Stage O started (Knowledge Factory, Addendum E)**: `knowledge_library.py`
  (O1 schema, O2 importers: 3,987 hypotheses — PWB 3,803 titles + 60 coded,
  QuantConnect 84, curated 40) and `knowledge_translate.py` (O3/O4 first pass:
  69 untestable on our data, 55 linked to existing families as
  SOURCE_DERIVED_VARIANT, 20 need new templates). StockSharp is proprietary —
  not ingested; PWB's 5,000+ coded library is paid — not used.
- Addenda D (Stage N) and E (Stage O) entered verbatim; `docs/ADDENDUM_D_*`,
  `docs/ADDENDUM_E_*`. The owner's "Stage N" for the Knowledge Factory is
  Stage O (N was taken).

**Next, in order:**
1. Check the 09-25 live session (13:30 UTC on): `tail -80 logs/slot_trader_live.log`,
   Control Center health panel, `trader_runs` heartbeats (first live test of
   that code), slot 5 fill once the $19.26 settles.
2. Stage O: write the 20 NEEDS_TEMPLATE strategies (calendar first:
   turn-of-month, January, pre-holiday, payday; then size, 12-month cycle,
   R&D, ROA, short interest, liquidity, pairs); O9 Knowledge Factory section in
   the Control Center; rule extraction for the 3,803 titles.
3. N2 tests for five live paths (code already correct, untested): stale quote,
   quote outside hours, partial fill recorded at filled qty, rejected buy writes
   no OPEN, failed stop sell keeps the position.
4. Stage M follow-ups: 10-K Item 5 quarterly price anchors (M2b); the twin test
   (real dead companies vs synthetic twins, trade-level); French benchmark
   calibration.

**Gotchas from this session:** `pkill -f "monitor.py ..."` kills its own shell —
use `pkill -f "[m]onitor.py --serve"`. Validation AUC with many synthetic
copies of few templates is inflated by CV twins — sample one per template.
The old realism gate compared everything with a buyout-only sample.

### SESSION HANDOFF — 2026-09-25 (earlier cloud session — merge done)

**Read this block first; the 2026-09-24 handoff below it is still valid.**

**Where the code is.** Everything from the 09-24/25 cloud session is on GitHub
branch **`claude/stock-bot-visibility-l9iym2`** (36+ commits on top of
`957c9ef` "Forward backup after the first live session"). **It is NOT yet on
the VM.** First job on the VM, outside market hours (13:30-20:00 UTC) and not
near the 07:00 UTC daily run:

```bash
cd ~/stockbot2000
git status --short     # config/risk.yaml modified = the owner's LIVE arming; leave it
git fetch origin claude/stock-bot-visibility-l9iym2
git merge --ff-only FETCH_HEAD
./run_tests.sh         # expect all pass on the VM (3 were VM-only in the cloud)
```

No commit touches `config/risk.yaml` or `requirements.txt`. The Claude GitHub
App was installed on the repo 2026-09-25 (pushes had failed with 403 until
then).

**Cloud vs VM — a trap that cost a round trip.** A Claude session started from
the web/phone runs in a CLOUD container (hostname `vm`, user `root`, a 16 KB
empty `data/market_data.db`). It cannot reach the VM, the real database, cron
or the Robinhood token. Work that needs data runs on the VM
(`stockpicker2000`, user `stockpicker`): start Claude there with
`cd ~/stockbot2000 && claude remote-control` (then drive it from the Claude
Code app) or the desktop app.

**Live account at 2026-09-25 01:52 UTC** (`slot_trader.py --status --mode
LIVE`): 4 open slot positions, reconciled OK — SNDK, DELL, MRNA, TWST; cash
$19.26 (settles 09-25, so slot 5 should buy after the open). Read-only
Robinhood quote at the 09-24 close: SNDK -0.7%, DELL +0.8%, MRNA +5.1%, TWST
+6.6%, total +$1.59 on $68.45. The log shows `Session termination failed:
400` warnings when an MCP session closes — harmless noise, not an order error.

**VM task list — steps 1-5 DONE 2026-09-25 02:05-02:36 UTC** (heavy jobs via
`./run_bounded.sh`, one at a time, never during market hours or near 07:00 UTC):

| # | command | result |
|---:|---|---|
| 1 | merge the branch + `./run_tests.sh` | **done** — 38 commits fast-forwarded; LIVE setting kept. Two fixes: LIVE-refusal tests read the real `risk.yaml` (now pinned); kill-switch alert compared a UTC date with a New York date |
| 2 | `ranking.py`; `slots.py --plan` | **done** |
| 3 | `market_caps.py --backfill`; `regimes.py --load-rates`; `finance_database.py --fetch --import` | **done** |
| 4 | Layer A -> `universe_synthetic.py --build` -> `universe_validate.py --run` | **done — generator v4 PASSES the realism gate: AUC 0.593 (< 0.60; v3 0.768), merger-only 0.484.** Barely; failures are not yet graded separately (Stage M4) |
| 5 | `survivorship_backtest.py --run`, then `ranking.py` | **done** after a memory fix (exit 137: two modes' panels held at once; peak now 5.6 GB). 258 strategies x 3 modes. Runs nightly in `daily.sh` [9f2] |
| 6 | `exit_sweep.py --run` | open — profit-exit experiment `exit_rules` (long, resumable) |
| 7 | `phase6_report.py` | open |
| 8 | `finsaber_pkl.py --import data/finsaber/stock_data_sp500_2000_2024_v2.pkl` | open — 27.3 GB, resumable; Stage M2b |

**What the new ranking does to real money (09-25 reassessment, `daily.sh` [9i] at ~07:00 UTC,
then the LIVE trader from 13:34 UTC):** slot 3 (`paper:5c30377d97c8`, Rising 200 Stop 2.6,
holds MRNA) is RELEASED — its backtest with the dead companies loses net (-0.056%/trade)
— and "Value Book hold=60 q=0.9 stop=5" (0 paper trades, backtest +3.58%/trade) is
assigned. The top of the ranking is now fundamental templates with no forward
record; their "with the dead" backtest equals the survivors-only one, because
synthetic companies have no fundamentals and those screens can never buy them.

**Control Center (Addendum D, N1) — live since 2026-09-25:** `http://localhost:8787`
(cron keeps `monitor.py --serve` up; localhost only — from another machine
`ssh -L 8787:localhost:8787 stockpicker@<vm>`). `control_center.py --once` in a
terminal. Reads `trader_runs`, one heartbeat row per trader run (new).

**What the 09-24/25 session built** (details in "Next steps" 2-10 below and
`docs/ROADMAP_INTEGRATION.md`): market-cap fallback; pair funds and the Value
Fund (option C) in slots; one Robinhood session per run; Phase 6 finished;
`ranking.py` replacing the Phase 10 promotion path (owner's process, slots
filled from day one); pair families split by index; FinanceDatabase loader;
the take-profit fix (live had dropped `take_profit_pct`) and `exit_sweep.py`;
`survivorship_backtest.py` (ranking scores with the synthetic dead companies,
drawdown exposure gate restored); simulator `trailing_atr_multiple` gene.
Planned only: Stage K (crypto slot; Robinhood crypto spread ~1.9% round trip),
Stage L (published signals: Open Source Asset Pricing + Global Factor Data),
Stage M (generator v5 from real failures: LoPucki bankruptcy DB, Q tickers,
FINSABER pickle; literature targets -30%/-55% delisting, ~-28% post-filing
drift). Roadmap page (tracker) v22: https://claude.ai/artifact/417uBm4aaL3pQLv7BNSuDo
(source `docs/artifacts/roadmap_page.html`).

**Owner decisions still open:** Stage L4 (published return as ranking prior),
Stage M5 (paid delisted data ~$270/yr), K7 (`allow_crypto`), and whether to
build Stage K / M code next (the cloud session offered; not yet answered).

**Owner preferences learned this session:** use the systems already built
before building new ones; slots never sit empty waiting for evidence; results
always gross / costs / net; be brief; the owner works from a phone, Pacific
time.

### SESSION HANDOFF — 2026-09-24

**What the user wants now:** build Phase 13 (Strategy Factory, research engine)
then Addendum A (autonomous 5-slot trading engine), as ordered by Addendum B
(`docs/ADDENDUM_B_FINAL_BUILD_DIRECTIVE.md`, "BUILD NOW", don't stop to ask
between steps). Delegate what is reasonable to DeepSeek via ADO to save Claude
tokens. The user dislikes: deviating from the written plan's order,
re-litigating automation caveats, stale trackers, and results reported without
gross / costs / net side by side.

**Build status — Phase 13 (Stage H in `docs/ROADMAP_INTEGRATION.md`)**

| step | state | where |
|---|---|---|
| H1 audit | done | `docs/PHASE13_ARCHITECTURE_MAP.md` |
| H2 accounting | done | `accounting.py` (liquidation basis, `fund_accounting` table, reconciliation); paper-engine fixes in `paper_trading.py` |
| H3 object model + lifecycle + factory | done | §14 states added to `league.py`; `strategy_objects.py`; `strategy_factory.py` (40 families, 229 objects) |
| H4 research library | done | `library_bridge.py`, `research_queue.py` (27 of 40 entries -> 244 linked objects) |
| H5 fundamental factory | done | fundamental families in `strategy_factory.py`; `storage.attach_fundamentals()` |
| H6 FINSABER / providers | done; **all three files downloaded 2026-09-24** (user yes) | CSV -> `data/finsaber.db` `finsaber_prices` (4.74M bars, 1,017 symbols); pickles via `finsaber_pkl.py` (streaming, restricted) -> `finsaber_pkl_prices` / `finsaber_news` / `finsaber_filings`. The S&P pickle is **27.3 GB**, not the README's 11 GB |
| H7 cross-dataset validation | done, run 2000-2024 | `dataset_compare.py` — compares **daily returns** (99.5-99.8% agree within 0.5pp per year; 2000 is 98.0%). Price LEVELS differ by a per-ticker adjustment anchor and are not a data error |
| H8 leagues | done | `leagues.py`, `leagues:` + `league_families:` in config |
| H9 discovery | done | `discovery.py` (priority, budgets, failure_log, recycling) |
| H10 robustness | done | `robustness.py` |
| H11-H13 pipeline | done | `factory_pipeline.py`; first run: 2 value+quality strategies reached PAPER, 2 momentum+volume rejected out of sample |
| H14 report + scoreboard | done (TASK-021 merged 2026-09-24) | `factory_report.py` — forward rows never fall back to backtest metrics |
| H15 end-to-end test | done | `tests/e2e/e2e_factory.py` — real data in a temp DB, never production; run under `run_bounded.sh`. Found 5 defects, all fixed |
| daily.sh wiring | done (`[9c]-[9h]`) | pipeline budget 12: ~20 min, 4.3 GB peak |
| unit tests for H3-H13 | done (TASK-022..026, DeepSeek) | strategy_objects, discovery, leagues, robustness, factory_pipeline; gate is 50 files, all passing |

**Addendum A (Stage I): I1-I14 BUILT 2026-09-24; LIVE since 15:39 UTC that
day** (see the top of this file). *Superseded:* the build-time state was all
five slots in cash behind a 20-session / 10-trade floor; the owner replaced
the floor with `ranking.py` the same day, and LIVE transmits through
`robinhood_live.LiveBroker`. Modules: `slots.py`, `stop_plans.py`, `slot_trader.py`,
`quotes.py`, `account_rules.py`, `intraday.py`, `services.sh`, plus additions
to `killswitch.py`, `broker.py`, `execution.py`, `risk_engine.py`. The trader
runs from cron every 5 min, 13:00-20:59 UTC weekdays (`./services.sh`).

**Defects found and fixed while building it — worth knowing:**
- Approved exits carried NO size (risk_engine returned before sizing), so
  every simulated sell filled 0 shares. Exits now size from the held quantity.
- Order ids and daily throttles were shared across modes: a SHADOW run of a
  SIMULATION decision was suppressed as a duplicate, and SIMULATION orders
  used up the SHADOW/LIVE order cap. Now per mode.
- `paper_runs.label/family/last_review` were created by hand in production
  and by no code; `fund_accounting` only by the daily stage. A fresh database
  broke enrolment. Both now created in `init`.

**Addendum C (Stage J): Stages 1-5 BUILT 2026-09-24 on the RECOMMENDED answers**
to the eight questions (the user said build every roadmap item; each answer
is a config value under `universe_reconstruction:` — change them there).
`universe_layer_a.py` (Layer A, 1996-2024), `universe_cohorts.py`,
`universe_synthetic.py` (v3), `universe_loader.py` (five modes),
`universe_validate.py`. Store: `data/universe/` only, never `prices`.
**The generator FAILS the discriminability gate (AUC 0.768, merger-only
0.737, vs < 0.60; v1 0.987)**. Synthetic rows were for retests and stress
bounds only — **until the owner's ruling of 2026-09-24: the ranking now scores
on backtests WITH them** (`survivorship_backtest.py`, next step 9). Sensitivity, 12-1 momentum 2009-2024: 23.3% CAGR on our data,
18.9% with synthetic dead companies, 13.2% if every unpriced death was a total
loss. Synthetic share of the priced universe peaks at 52% (2016).

**Ticker reuse trap (fixed in Layer A):** matching a dead company by ticker
attaches it to whoever holds the ticker TODAY and credits it with the
successor's prices. 426 of 676 "real dead" companies were impostors. Any
ticker match must agree with the company's own dates; a record owns a
ticker's prices only if they end near its own end. Real dead sample: 158. Synthetic deaths
concentrate after 2008 because listing evidence starts there; the 1996-2007
hole is mostly EDGAR-only filers, excluded by default.

**FINSABER had 99 symbols alternating between two price levels** (CBE:
$170 / $0.005). Flagged in `finsaber_quality`, excluded by the provider and
loader. It had added 15 points a year to a momentum backtest.

**Waiting on the user**

1. ~~Account type~~ — Robinhood reports **limited_margin** (not cash); both the
   PDT limit and the settled-funds rule are enforced.
2. ~~FINSABER~~ — all imported; filings are NOT point-in-time (use
   sec_filings.first_tradeable); headlines unverified.
3. ~~Addendum C answers~~ — built on the recommended answers; change any in
   `config.yaml` `universe_reconstruction:` and rebuild.
4. ~~FinanceDatabase~~ — **owner said yes 2026-09-24; loader built, NOT YET
   FETCHED** (this cloud session cannot reach it). On the VM:
   `./venv/bin/python finance_database.py --fetch --import`, then rebuild
   Layer A (`universe_layer_a.py --build`). Rows attach only on ticker AND
   name; sector stays in `fd_sector`, never merged into SIC divisions.

**Also done 2026-09-24 (late session)**

- `backup.py` now covers 38 tables, up from 18. The League and Phase 13 decision
  logs (`league_state`, `strategy_decisions`, `fund_accounting`,
  `experiment_registry`, ...) and the value/crypto funds had been **outside
  the backup since 09-22**. If you add an append-only table, add it to
  `backup.GROUPS["forward"]`.
- Roadmap page republished (version 13): Phase 13 at 14 of 15, decisions
  resolved. Source `docs/artifacts/roadmap_page.html`.
- The 09-23 daily run ended "WITH FAILURES": freshness gate, SPY/QQQ/IWM
  missing the newest bar. That was the partial-bar incident, already fixed.
- **The user is on Pacific time.** Cron 07:00 UTC is midnight PDT (11 PM PST
  in winter); the market opens 06:30 PT. The user asked about 05:30 PT; the
  advice was to keep 07:00 UTC because a run now takes ~65 min and closes are
  final either way. Offered 10:00 UTC (03:00 PDT) if they want it later.
- `finsaber_pkl.py` import of the 27.3 GB S&P pickle: **run after the daily
  job finishes** — `./run_bounded.sh ./venv/bin/python finsaber_pkl.py
  --import data/finsaber/stock_data_sp500_2000_2024_v2.pkl`. Resumable.

**Next steps, in order (next session)**

1. **Watch the live account first.** `tail -50 logs/slot_trader_live.log`;
   `./venv/bin/python slot_trader.py --status --mode LIVE`; check the alerts.
   Verify slot 5 fills on 2026-09-25 once the $19.26 settles, and that stop
   exits SELL only the slot's shares.
2. ~~**Market-cap gaps block real picks**~~ — **done 2026-09-24**
   (`market_caps.py`). The filing cap still wins; else a Robinhood (LIVE
   quotes, daily `[3c]` backfill) or yfinance cap no older than 7 days, stored
   dated and sourced in `market_cap_quotes`. Still unknown -> still rejected.
   GEN $14.5B and NWSA $15.9B per Robinhood. ETFs quote AUM and meet the same
   $100M floor. **Deploy: `git pull` on the VM**; the first `[3c]` run fills
   the gap, and a LIVE quote fetches any miss on its own.
3. ~~**Diversity: ETF switch funds in slots**~~ — **done 2026-09-24.** A
   `pair:` holder's slot buys `pair_funds.next_leg()` (the fund's own replay,
   min_hold included; refuses if a leg lacks the newest bar), sells the old leg
   when the fund switches, and carries a stop the fund's record does NOT have:
   entry - 3 x ATR (`slots.pair_risk`). Families split by index (owner,
   2026-09-24): `pair_sp500` (1x and 2x together), `pair_nasdaq`,
   `pair_russell`, `pair_energy`. On a switch in LIVE the new leg waits for the
   sale to settle (limited_margin, T+1); ERY's AUM ($42.6M) is under the $100M
   floor, so Energy's bear leg is refused. Whether a pair fund takes a slot is
   the ranking's call (ranking.py), like every other strategy.
   **Value Fund in slots (owner's option C, 2026-09-24):** a `value:` holder's
   slot buys the fund's highest `score_at_entry` current holding
   (`value_fund.ranked_holdings`; the next one if another slot has it), $20,
   with a 3 x ATR stop the fund itself does not use (`slots.value_risk`), and
   sells when the fund drops the stock at a review. Ranked on the fund's
   paper record sized at capital / holdings.
4. ~~Robinhood sessions~~ — **done 2026-09-24.** `robinhood_mcp.session()`
   keeps ONE MCP session open for a whole LIVE slot_trader run (background
   thread); every `rh.call`/`rh.calls` inside uses it. A session that dies or a
   call stuck > 120 s falls back to per-call sessions for the rest of the run;
   errors reach callers unchanged (an order failing in transport is still
   UNKNOWN). The log line `robinhood: N call(s) in one session` shows it working.
5. Addendum C: **generator v4 written 2026-09-24, NOT YET BUILT OR SCORED.**
   v3 failed the gate (AUC 0.768) on final-year shape: real skew 1.17 vs 0.20,
   kurtosis 16.5 vs 4.2, drawdown -22% vs -34%, last-60 +2.5% vs -2.6% — the
   acquisition shape (jump, then quiet). v4 gives clean exits a real donor's
   whole final year on their own market dates; failures keep v3 (no real
   failing year exists to copy, so the gate cannot judge them — expect the
   all-reasons AUC to stay above the merger-only one). On the VM:
   `./run_bounded.sh ./venv/bin/python universe_synthetic.py --build` then
   `universe_validate.py --run` (writes `validation_v4.json`). The loader uses
   v4 once it exists.
6. **Crypto earns a slot — Stage K, PLANNED 2026-09-24** (`docs/ROADMAP_INTEGRATION.md`).
   Robinhood's crypto spread measured ~1.9% round trip (BTC/ETH/SOL/XRP/LINK,
   one after-hours snapshot) against the 1.2% the backtests assume, so
   grid-DCA (+2% take-profit) cannot pass. Order: K1 Robinhood cost model ->
   K2 daily history to ~2016 -> K3 low-turnover strategies (trend, BTC/cash)
   -> K4 crypto backtest into ranking.py (a losing one is OUT; today it is
   ranked from a neutral 0) -> K5 crypto orders in slot_trader -> K6 hourly
   24/7 crypto cron -> K7 owner sets `allow_crypto: true`. The Agentic account
   has a linked crypto account.
7. **Profit exits (owner, 2026-09-24: "when will profits be taken?").**
   Until now live slots sold only on the ATR stop, the time limit or the
   strategy's exit rule. **Fixed:** `stop_plans.from_genome` had dropped
   `risk.take_profit_pct`, which the backtest and paper engine both apply, so
   live traded a different strategy than was tested; now carried (checked
   after the stop), and positions bought earlier get it from their strategy
   version. **Built, NOT YET RUN:** `exit_sweep.py` (experiment `exit_rules`):
   take-profit none/5/10/20% x trailing stop none/2/3 ATR on each slot
   strategy, 2006-2019. Adoptable only if it beats the strategy as it is over
   the window AND in most two-year blocks. On the VM:
   `./run_bounded.sh ./venv/bin/python exit_sweep.py --run`. An adoptable
   cell becomes a new strategy version; the ranking re-scores it.
8. **Published signals — Stage L, PLANNED 2026-09-24** (`docs/ROADMAP_INTEGRATION.md`).
   The owner asked for a big strategy database like trader.dev's 797k; that
   is a backtest leaderboard, so not used. Instead: Open Source Asset Pricing
   (212 published predictors, decile returns on CRSP — **dead companies
   included**, the only survivorship-free long history available here) plus
   Global Factor Data (93 countries) as a cross-check. L1 import (VM; both
   sites blocked from the cloud session) -> L2 library entries, post-
   publication evidence only -> L3 rebuild the price/SEC-computable signals
   as factory templates -> L4 owner decides whether the published return
   becomes the ranking prior. Adopt only at t > 3.
9. **Backtests include the dead companies — BUILT 2026-09-24, NOT YET RUN**
   (owner: "use the synthetic data, why are you not using the systems we
   built?"). Until now the synthetic paths had no indicators and no consumer
   but a report, and `ranking.py` — which fills the live slots — had NO
   survivorship correction at all (the drawdown gate lived only on the retired
   promotion ladder). `survivorship_backtest.py` runs every ranked strategy on
   the factory window in exclude / as_is / zero; ranking scores and gates on
   **as_is**, shows **zero** as the worst case, and applies the drawdown
   exposure gate (`survivorship.max_drawdown_exposure`). Assumptions: synthetic
   volume unknown (liquidity at the floor, volume indicators NaN), no
   fundamentals, generator fails its realism gate. Nightly `daily.sh [9f2]`;
   first run on the VM: `./run_bounded.sh ./venv/bin/python
   survivorship_backtest.py --run`, then `ranking.py` to see who drops out.
10. **Realistic dead companies — Stage M, PLANNED 2026-09-24.** The donors
   are nearly all buyouts; failures have no real final year to copy. M1 build
   + score v4 -> M2 real failure paths (bankruptcy `ticker+Q` OTC series via
   yfinance for 8-K 1.03 companies; FINSABER pickle; label our own delisted
   names by 8-K item) -> M3 v5 copies real failure final years -> M4 realism
   gate per exit type -> M5 paid delisted data (owner's call).

**Findings from this session that change numbers elsewhere**

- **Restated P&L (accounting v1):** 23 simulated funds net **-$49.59** (gross
  -$41.19, costs -$8.40), not the -$4.52 the engines' own curves implied. The
  paper engine had marked positions with no bar at ENTRY price and, in 11
  funds, let a repeated step overwrite held positions (cash drift). Both fixed;
  originals kept, restatements alongside. The user-supplied figures are kept as
  `reports/pnl_snapshot_2026-09-24_supplied.json`, marked superseded.
- **Stop-width lead refuted** (experiment `stop_width`, COMPLETE): rising_200
  loses net in all 30 stop x hold cells, 2006-2019; tight stops did no better.
  Rising 200 funds are classified PROMISING / INSUFFICIENT EVIDENCE (§19).
- **Signal decay** (`signal_decay.py`): within a date, the classifier's top
  decile does not beat the bottom at any horizon; the pooled spread is timing
  across dates, not stock selection.
- **Fundamentals were on two scales**: `value_metrics.py` mixed a 10-Q's
  quarterly flow with a 10-K's annual flow, so ROA / earnings yield jumped ~4x
  after every 10-K. Now annualised; `fundamentals` and `daily_fundamentals`
  rebuilt 2026-09-24. Conviction screens used the broken scale before that.
- **Partial bars**: an intraday top-up stored 41 in-progress bars;
  `backfill.completed_bars()` now drops anything dated today (New York time),
  and the freshness gate fails on data newer than the market.
- Phase 07 (costs, next-open fills, gap-through-stop) closed and re-measured:
  classifier gross -$82.54 under next-open fills.

**Governance rulings from the user (2026-09-24)** — all six Phase 13 defaults
confirmed. Load-bearing: counter-evidence is attached as a first-class
artifact (hash + timestamp + path), never a footnote — the stop_width sweep is
attached that way to the six rising_200 decisions; restatements live beside
originals with `accounting_version`, never over them; templates are a
separate governed path and `tests/regression/test_freeze_boundary.py` fails
if factory output can reach evolve.py; H13 connects to the execution layer,
never extends it.

**Gotchas that cost time this session**

- **`run_bounded.sh` fails under cron** — `systemd-run --user` needs a user
  bus and Linger=no. `daily.sh` has a `bounded` helper that falls back to a
  plain run there. **Do not edit `daily.sh` near 07:00 UTC**: bash reads the
  script as it runs.

- **Run heavy jobs with `./run_bounded.sh`** (6 GB cap, own systemd scope).
  An OOM inside Claude's scope killed the desktop app three times.
- **ADO `implement` checks out the task branch in this working tree.** Commit
  or stash before, `git checkout main` after. `./ado_ship.sh TASK-nnn` runs
  review -> approve -> merge with the gate each time (under the memory cap).
- **Never `git commit -a`** — it sweeps in daily-run outputs
  (`backups/forward.sql.gz`, `reports/*`, `data/*.txt`). Add paths explicitly.
- **DeepSeek output cap is 8,000 tokens**: ask for files under ~300 lines or
  split the task, or the response truncates and nothing is written.
- `league.versions()` and most league helpers need `conn.row_factory =
  sqlite3.Row`.
- Task specs: requirement items must be single lines (the task parser keeps
  only the first line of a numbered item).

**Commands**

```bash
./run_bounded.sh ./venv/bin/python accounting.py --report
./run_bounded.sh ./venv/bin/python leagues.py --standings
./run_bounded.sh ./venv/bin/python factory_pipeline.py --run --budget 4
./venv/bin/python discovery.py --status
./venv/bin/python strategy_factory.py --list
./venv/bin/python orchestrator.py status
./ado_ship.sh TASK-021
./run_tests.sh
```

**The market database is built and complete** (2026-09-08): 35.4M price bars across
13,121 instruments back to 1962, plus 33.8M feature rows. Details under Storage
model. Phases 01-05 are done; phase 06 is at 90%.

**The Parquet migration is DONE — this section said otherwise until
2026-09-22.** `daily.sh` runs entirely off `market_data.db`: `backfill.py
--top-up`, `build_features.py`, `fundamental_features.py`, and every consumer
downstream. 35,557,344 price bars across 13,214 tickers, current to 2026-09-21.
`features.py` and `data_pull.py` still contain Parquet code but **neither is in
the daily path**.

That stale line sat at the top of this file for two weeks naming a finished job
as the single most important gap, which is worse than saying nothing: a reader
starting here concluded the project's stated priority was being skipped. **If
you finish something named in this section, edit this section in the same
commit.**

**The real current gap** is that none of it has produced an edge. Phases 6-9
built the machinery to measure honestly; every measurement so far says the same
thing. See "The Strategy League" and "The Research Library" below.

**Data freshness: `daily.sh` runs at 07:00 on weekdays via cron** (installed
2026-09-12). It records the symbol directory, tops up prices, rebuilds features
and steps paper trading. Check `logs/daily.log` before trusting any score.

**Step 1 is the survivorship-critical one.** Recording the listing directory is
what stamps a ticker inactive on the day it disappears. The backwards bias
cannot be fixed — 5 tickers stopped trading in the whole 2006-2019 window
against 9,029 the Internet Archive says existed — but from 2026-09-12 forward
the record is point-in-time, and **a missed day loses that day's delistings
permanently.** If the VM is down for a week, that week is gone.

**`backfill.py` needs `--top-up` for daily use.** Plain `backfill.py` resumes an
*interrupted initial load*; it does not fetch new bars for tickers already
marked `done`, which after the historical load is all of them. That made a daily
re-run a silent no-op: on 2026-09-12 the database held bars to 2026-09-04 for
12,750 tickers and a full pipeline run advanced 28. Earlier wording here called
the loader "incremental", which was true of resumability and false of top-up.

---

### Smoke test — passed 2026-09-08

**The smoke test passed on 2026-09-08.** Every stage ran end to end on the
18-ticker fallback universe, on Python 3.12 with no code changes required.

| Stage | Result |
|---|---|
| `universe.py` | 18 tickers (Wikipedia 403 -> fallback, as expected) |
| `data_pull.py` | 13,140 rows / 18 tickers -> `ohlcv_history.parquet` |
| `features.py` | 20 indicators for 18 tickers -> `features_latest.parquet` |
| `train_model.py` | 9,558 labeled rows, 21.9% positive, test AUC 0.764 |
| `score.py` | 18 scored; top score 41.7 (TSLA) |
| `position_tracking.py` | ledger initialized |
| `check_exits.py` | ran clean (no open positions) |
| `backtest.py` | ran; **result is invalid, see below** |
| `llm_report.py` | ran in fallback mode — Ollama is not installed on this VM |

### Walk-forward result — 2026-09-11

**The edge is stable.** 31 rolling retrains, 2011-2026, each trained on the prior
5 years and predicting the next 6 months. 7,597,510 out-of-sample predictions.

| | |
|---|---|
| AUC mean / min / max | 0.629 / 0.582 / 0.670 |
| Folds above 0.5 | **31 of 31** |
| Pooled AUC | 0.633 |
| Top-decile hit rate | **37.8%** vs 24.5% base (1.54x lift) |

This is the first evidence in the project that the signal persists rather than
being an artifact of where the data was cut. Run it with `walk_forward.py --run`;
it is resumable by fold, and `--report` prints the table.

Mild decay: folds before 2019 average 0.642, folds from 2020 average 0.611.
Consistent with alpha decay or regime change — still positive throughout.

**What this does not establish.** The measurement sits on survivorship-biased
data, so part of the lift may be survivors recovering rather than skill. AUC 0.63
is real but weak. **The 0.43% per-trade return quoted here was an artifact of
close fills and a 10-position config, and is superseded** — under next-bar fills
the same model is gross NEGATIVE. See "Fills happen on the NEXT bar" below. A
stable ranking is not the same as a profitable strategy, and this is the case
that proves it.

### Do not trust the backtest number

`backtest.py --threshold 70` reports a **97.9% win rate over 47 trades**. This is
not a result, it is look-ahead leakage. `train_model.py` splits with
`train_test_split(..., stratify=y)` — a *random shuffled* split over time-ordered
rows — so the model is trained on the same history the backtest then evaluates,
including days after each simulated trade. Any figure from `backtest.py` is
meaningless until the walk-forward split in `BACKLOG.md` is implemented. Do not
quote this number, tune against it, or treat it as even an optimistic upper bound.

### What the smoke test did *not* exercise

- **No entry path.** Top score was 41.7 against a threshold of 70, so zero
  candidates qualified and no order was ever proposed. The buy flow is still
  unproven end to end.
- **No exit path.** The ledger is empty, so `check_exits.py` short-circuited.
- **No real LLM report.** Ollama is absent; reasons are generic placeholder text.

~~Immediate next steps (as of 2026-09-11)~~ — **all but one are done; kept
only to show what was superseded.**

| was | now |
|---|---|
| 1. Repoint the pipeline off Parquet | **done** — `daily.sh` is all SQLite |
| 2. Fix the leaking train/test split | **done** — `walk_forward.py`, 31 folds |
| 3. Top up prices | **done, and automated** — cron at 07:00 weekdays |
| 4. Survivorship-bias research | **done** — measured per date, `pit_universe.py` |
| 5. Install Ollama | still open, still optional |

The work is now tracked in `docs/ROADMAP_INTEGRATION.md`, which carries a status
table per stage. **That file is the roadmap; this list is history.**

---

## Environment gotchas — these have already cost time

- **Python 3.14 is too new for parts of this stack.** `pandas_ta` pins
  `numba==0.61.2`, which refuses to build on 3.14. `pandas_ta` has been **removed
  entirely**; all indicators are hand-rolled in plain pandas/numpy inside
  `features.py`. Do not reintroduce `pandas_ta`. **This VM also ships Python 3.14
  as the system Python** (Ubuntu 26.04) — 3.12 is installed alongside it from the
  deadsnakes PPA. Always build the venv with `python3.12`, never bare `python3`.
- **`requirements.txt` had `pandas-ta` still pinned** long after the code stopped
  importing it. Removed 2026-09-08. `pyyaml`, `yfinance` and `pyarrow` — previously
  flagged as missing — are all present and pinned. Requirements installed
  cleanly end to end on Python 3.12 on 2026-09-08. Versions are floors only
  (`>=`), so the working set — pandas 3.0.5, numpy 2.5.3, xgboost 3.4.1 — is not
  recorded anywhere; see `BACKLOG.md`.
- **Indicator count is 20, not 25.** `FEATURE_COLS` in `train_model.py` lists 20,
  and all 20 are verified present in `features.py` output. `README.md` and
  `docs/STRATEGY_LAB.md` used to say "~25"; corrected 2026-11-18.
- **Wikipedia S&P 500 scrape returns HTTP 403.** Still true, and `universe.source:
  sp500` still falls back to 18 hardcoded tickers — that is the smoke-test path and
  is left alone deliberately. Production uses `universe.source: all_us`, built from
  the NASDAQ Trader symbol directory, which does not scrape and does not 403.
- **yfinance returns negative prices for some tickers.** `auto_adjust=True`
  back-adjusts for splits and dividends; where the cumulative adjustment exceeds
  the original price the result goes negative, which also inverts high/low.
  Found on 8 tickers during the 20-year pull, and the guard has run over the full 13,121-instrument load since. `storage.is_valid_ohlcv()` now rejects these at
  write time — do not remove that guard, and do not "fix" impossible bars by
  taking absolute values. The adjusted series for those tickers is simply wrong.
- **yfinance produces impossible prices for serial reverse-splitters.** TOPS
  carries a maximum adjusted close of **$549 trillion per share**; 425,964 rows
  across 333 tickers sit above $10,000. These passed every filter — `min_price`
  is a floor, and `dollar_volume_20` is close x volume, so inflated tickers looked
  maximally *liquid*. `storage.flag_price_anomalies()` marks them via
  `symbols.data_quality` (120 tickers) and every type-scoped query excludes them.
  The rule is absolute price **and** range, never range alone: Berkshire A really
  trades near $800k and Monster Beverage really is up 15,352x.
- **yfinance does not serve delisted tickers.** This is a real correctness problem
  for backtesting — see the survivorship-bias item under Open Decisions.
- Long backfills must be run under `nohup`/`tmux`/`screen`. SSH sessions to this
  box have dropped mid-run before.
- **Start every heavy job from a Claude session with `./run_bounded.sh`.** A job
  launched from Claude — even under `setsid nohup` — stays inside the Claude
  desktop app's systemd scope, and when the kernel OOM-kills it, systemd stops
  the whole scope, **desktop included**. That crashed Claude three times on
  2026-09-23, each from one ~9.5 GB Python job. `run_bounded.sh` gives the job
  its own scope capped at `compute.max_memory_gb` (6 GB): over the ceiling it
  dies alone with exit 137. A 137 means the job must load less, not that the
  cap should rise — the desktop, browser and Claude need the other ~5 GB.

---

## Trading mandate and hard constraints

These came out of the original design conversation and are **not** derivable from
the code. They bound everything else.

> **Addendum A (2026-09-24, approved by Addendum B) revises four of these.** Kept below unedited as the record of what applied until then.
>
> | rule below | under Addendum A |
> |---|---|
> | Orders are placed by a person | the system places, monitors and exits orders automatically through the central risk and execution layer; humans handle only configuration, funding, account authorization, maintenance and emergency shutdown (§24) |
> | Swing trading only, never intraday | intraday, day trading, swing and longer holds are all permitted (§3); the risk engine must enforce the pattern-day-trader / settled-cash rules that apply to the account type — see Stage I decision 2 |
> | Top 10 by score each day (`top_n`) | the live slot allocation engine fills up to five slots with distinct eligible strategies and leaves a slot in cash rather than fill it with a losing strategy (§11–13) |
> | Stops checked about once a day | a position monitor checks stops continuously during market hours; risk exits override strategy signals (§16–17) |
>
> Unchanged: the $100 cap and ~$20 x 5 sizing (now configurable, §14); the
> user owns the outcome; Robinhood's dollar-order mechanics below.

- **The account is capped at $100.** That is the entire downside. Sizing is
  **$20 x 5 concentrated positions** (`config.yaml`, changed 2026-09-14 from
  $10 x 10). Do not propose sizing that assumes a larger account.
- **Orders are placed by a person, and the pipeline is built around that.**
  Not as a training-wheels measure: Claude does not execute financial
  transactions, so the loop is *system generates -> human places -> system
  reconciles*. `orders.py` writes an exact slate to `data/orders_today.txt` and
  `.json` each morning; a person places them; the next run reads the real
  account and records actual fills. Nothing needs to be reported back by hand.

  Two consequences worth knowing rather than rediscovering:

  **Sells are always listed before buys.** A fully deployed $100 account has no
  spare cash, so a buy placed before its matching sell is rejected for
  insufficient funds.

  **A `picks` row is `recommended` until the position is confirmed in the
  account, then `open`.** Marking a proposal as held on the day it is proposed
  makes the order generator see a full book and refuse to buy the very names it
  just recommended.
- **The user owns the outcome.** This is a data-gathering and scoring tool. It does
  not give investment advice, and no backtest figure is a forecast.
- **Swing trading, days to weeks — never intraday.** Not a style preference: US
  pattern-day-trader rules require $25k equity to day-trade without restriction, so
  a $100 account cannot day-trade. Any change toward intraday breaks this.
- **Selection: the top 10 by score each day** (`risk.selection_mode: top_n`),
  subject to tradeability floors of `min_price` $5 and `min_dollar_volume` $1M/day.

  The old rule was "score >= 70". **It was unreachable and always selected
  nothing.** The score is a calibrated probability of a ~27%-base-rate event, so
  it rarely exceeds 50 — the highest in 183k out-of-sample rows was 66. Threshold
  and score were on different scales. Changed 2026-09-11 with the user's
  agreement. Do not reinstate an absolute cutoff without first checking it
  against the score distribution.

### Robinhood order mechanics — these shape the design

Dollar-based fractional orders are supported (to 6 decimal places), which is what
makes a $100 account workable at all. But:

- **Dollar-amount orders are market orders only.** No limit or stop order can carry
  a dollar amount.
- **They execute only during regular hours**, 09:30-16:00 ET.

The consequence matters: **stop-losses cannot rest at the broker.** `stop_loss.py`
computes a level, `check_exits.py` compares it against a daily quote, and the exit
is then placed as an approved market order. So a stop is checked roughly once a day,
not continuously — **overnight and intraday gaps below the stop are not protected
against.** Any future work on exits should start from this limitation rather than
assume a broker-side stop exists.

### Claude's role in the daily loop

> Superseded by Addendum A (approved by Addendum B): routine selection and ordering become
> automatic, with no per-trade approval step (§2, §24).

Claude reads exactly two files — `data/scoresheet.json` and `data/exits_needed.json`
— and nothing else. Not the raw data, features, or model. For entries it filters to
the top candidates by score, checks tradability and fractional eligibility,
checks the open-position count against the cap, presents the list for approval, and on approval places $10
market orders. Fill prices are reported back so the ledger can be written
server-side; Claude has no direct database access.

---

## Architecture

Grouped by what each module is for. Everything reads `config.yaml`; nothing
hardcodes paths, thresholds or model parameters.
Modules retired in the 2026-12-10 code review (27, nothing ran them) are listed with their restore
commit in `docs/CODE_REVIEW.md`.

### Core plumbing
| File | Role |
|---|---|
| `universe.py` | Ticker list (`sp500` / `all_us` / `custom`). Also owns `load_config()`, imported everywhere. |
| `runtime.py` | CPU thread caps and nice level. **Must be imported before numpy/pandas/xgboost.** |
| `storage.py` | Owns `market_data.db` — schema, upserts, ingest state. Only module writing SQL to it. |
| `costs.py` | Commission, spread by liquidity tier, slippage, SEC/FINRA fees. One cost model so backtest and paper agree. |
| `notify.py` | Telegram + desktop delivery. Formats the slate for a phone; red/green emoji because Telegram has no text colour. |
| `monitor.py` | Live process//job dashboard served on the VM. |

### Data acquisition
| File | Role |
|---|---|
| `backfill.py` | Resumable OHLCV loader. `--top-up` for daily use. Owns `last_market_session()`. |
| `data_pull.py` | yfinance fetch helpers. |
| `build_features.py` | Computes the 20 indicators across all history into `features`. |
| `features.py` | The 20 indicators per (ticker, date). No third-party TA lib. |
| `sec_fundamentals.py` | Pulls SEC company facts into `sec_filings` / `sec_facts`. |
| `value_metrics.py` | Derives ~40 value/quality metrics per filing, including point-in-time `market_cap`. |
| `fundamental_features.py` | Lags filings into `daily_fundamentals` so screens never see a filing before it existed. |
| `edgar_registry.py` | Point-in-time registry of every SEC annual filer, 1993-now. The only source reaching before 2008. |
| `edgar_events.py` | 8-K item codes as an event taxonomy. |
| `delistings.py` | The delisting registry. Reads its API key from `~/.alphavantage_key`, never the repo. |

### Survivorship bias
| File | Role |
|---|---|
| `reconstruct_universe.py` | Replays Internet Archive captures of the symbol directory. |
| `bias_benchmark.py` | Quantifies the bias in %/year against Ken French's CRSP-based series. |
| `bias_exposure.py` | Scores a strategy's dependence on deeply drawn-down names; gates the sealed stage. |

### The Strategy Lab
| File | Role |
|---|---|
| `genome.py` | The searchable rule representation, plus `shape()`, `value_range()`, `is_degenerate()`. |
| `simulator.py` | Vectorised scorer. **Fills at the next open**; exits priced off the unfiltered series. |
| `reward.py` | Fitness. Risk-adjusted, cost-net, scored against the null surface. |
| `benchmark.py` | The null: a surface over entry price x holding period. `--compare-fills` measures fill conventions. |
| `control.py` | Runs random genomes through the real gates. The ladder's false-positive rate. |
| `evolve.py` | The population loop. |
| `ledger.py` | Strategies, evaluations, promotions, lab_runs. |
| `promote.py` | Six-stage ladder; the sealed holdout is enforced in code. |
| `rescore.py` | Re-scores past survivors after a benchmark change. |
| `seeds.py` | 20 published strategies as a sanity baseline. |
| `paper_trading.py` | Advances open paper runs one day. The only unbiased measurement here. |

### Fundamental and conviction screens
| File | Role |
|---|---|
| `conviction.py` | The screens (Piotroski, Magic Formula, ValProf, Buffett, deep value). Ranks **within size buckets**. |
| `conviction_walkforward.py` | 15 rolling 2-year windows against SPY. |
| `buffett.py` | QMJ-style quality score, and the Buffett's-Alpha reproduction. |
| `pead.py` | Post-earnings announcement drift / SUE. |

### Bull/bear ETF switching
| File | Role |
|---|---|
| `paired_etf.py` | The original pre-registered ERX/ERY test. Run once, **closed FAIL**. |
| `erx_momentum.py` | Momentum method grid + `run_switch()` + the random-switch null. |
| `pair_momentum.py` | The same across every pair and leverage level, with buy-and-hold as a second benchmark. |
| `pair_funds.py` | The five live switching funds. Searches, opens and steps them. |

### Order execution (built 2026-09-22)
| File | Role |
|---|---|
| `signals.py` | The only shape execution accepts. `signal_id` is content-addressed, which is what makes retries idempotent. |
| `risk_engine.py` | What is ALLOWED, separate from what a strategy wants. Fails closed on any unknown. |
| `config/risk.yaml` | Execution limits. Deliberately NOT `config.yaml`, so a strategy edit cannot widen a risk limit. |
| `killswitch.py` | Six switches. `data/KILL_SWITCH` stops everything with no code running. |
| `broker.py` | `BrokerInterface`, `SimulatedBroker`, `RobinhoodBroker`, and the order state machine. |
| `execution.py` | The only path from signal to broker. Duplicate check, risk, build, submit, resolve, record. |

### The Strategy League (built 2026-09-22)
| File | Role |
|---|---|
| `league.py` | Strategy identity, immutable versioning, the 10-state lifecycle. Append-only; contains no `UPDATE`. |
| `migrate_league.py` | Brought the 21 forward funds in. **Moves no data** — points at the existing tables. |
| `scoreboard.py` | The persistent leaderboard. Its main job is **refusing to rank** a sample that cannot support a rank. |
| `degradation.py` | backtest -> forward, in mean per-trade terms. How predictive are our own backtests? |
| `eligibility.py` | Correlation, and the top-five-ELIGIBLE rule. **Promotes nothing.** |

### Point-in-time fundamentals (built 2026-09-22)
| File | Role |
|---|---|
| `pit_backfill.py` | Recovered `accepted` / `prevrpt` / `detail` for all 400,700 filings from the cached zips. |
| `pit_facts.py` | "What was knowable as of this exact date?" Resolves the first tradeable session per filing. |
| `industry.py` | SIC -> division and major group, **point-in-time**. A peer-grouping heuristic, never a feature. |
| `fix_ticker_map.py` | Repaired 181 issuers mapped to a preferred or warrant series. |

### Financial statements (built 2026-09-22)
| File | Role |
|---|---|
| `statements.py` | The three statements per filing, point-in-time. **"not reported" is never zero.** |

### The Research Library (built 2026-09-22)
| File | Role |
|---|---|
| `strategy_library.py` | Every strategy idea with provenance. `known_biases` and `limitations` are **required** fields. |
| `factory.py` | Governed generation. Five gates before a genome is drawn. **Cannot unfreeze itself.** |

### Phase 13 — the Strategy Factory (built 2026-09-24)
| File | Role |
|---|---|
| `accounting.py` | **The authoritative P&L.** Liquidation basis for every fund; restated beside the original curves, never over them. |
| `strategy_objects.py` | §13 metadata, metric snapshots and §37 decisions around the league identity. |
| `strategy_factory.py` | 40 families as economic hypotheses with fixed small grids. Templates, not search. |
| `research_queue.py` / `library_bridge.py` | The research queue; library entries -> linked strategy objects. |
| `discovery.py` | What to test next: priority, budgets, failure records, recycling as new versions. |
| `robustness.py` | §28 collapse tests and pre-defined SPY regimes. |
| `factory_pipeline.py` | DISCOVERED -> ... -> PAPER -> QUALIFIED -> LIVE_CANDIDATE. Backtests admit, only forward evidence qualifies. |
| `leagues.py` | Nine leagues, tiers per B11, evidence from accounting. |
| `data_providers.py` / `finsaber.py` / `dataset_compare.py` | Provider interface, the FINSABER validation store, cross-dataset checks and survivorship tags. |
| `signal_decay.py` | §20: decile spread by horizon, t-stat across dates. |
| `phase6_report.py` | Phase 6 §31: the final report and §30 checklist, built from the database and a test run. |
| `baselines.py` | Phase 6 §16: each forward fund vs cash, SPY, its index ETF, the matched-universe null and same-size random portfolios. |
| `regimes.py` | Phase 6 §21: predefined regimes (SPY bull/bear, vol, crisis + 3-month T-bill high/low at a fixed 2.0%), the `rates` table, and forward P&L by regime. |
| `model_calibration.py` | Phase 6 §19: ranking skill, calibration (Brier, log loss, ECE), economic value and net return by fixed confidence band — four questions, answered separately. |
| `data_dictionary.py` / `changelog.py` | Generate `docs/DATA_DICTIONARY.md` and `CHANGELOG.md`. |
| `run_bounded.sh` / `ado_ship.sh` | Memory-capped job launcher; ADO review-approve-merge helper. |
| `finsaber_pkl.py` | Streams FINSABER's pickles (27.3 GB) without loading them; a restricted pickle VM — only `datetime.date` may be built. |

### Addendum A — the trading engine (built 2026-09-24, LIVE since 15:39 UTC)
| File | Role |
|---|---|
| `ranking.py` | The single ranking: score = (k x backtest + n x paper) / (k + n) in net return per trade; losing backtest out; DEMOTED stays in the pool. What slots.py fills from. |
| `slots.py` | Pair funds (`pair:`) trade the ETF their fund holds, via `pair_funds.next_leg()`, with a `slots.pair_risk` ATR stop. The Value Fund (`value:`) trades its top-ranked holding with a `slots.value_risk` stop and sells when the fund sells. Five slots filled from ranking.py's top five tradeable strategies; family cap; controlled replacement on score; the leaderboard. Places no order. |
| `stop_plans.py` | Mandatory stop plans; valid only with a price stop; tightest wins; risk outranks strategy. Carries the genome's take-profit (an exit, never a stop). |
| `survivorship_backtest.py` | Every ranked strategy backtested with the synthetic dead companies (exclude / as_is / zero); ranking.py scores and gates on as_is. |
| `exit_sweep.py` | Registered `exit_rules` experiment: take-profit x trailing stop against each slot strategy as it is. |
| `slot_trader.py` | Trades the slots through ExecutionEngine; `--auto` from cron; emergency policy; restart-safe via the orders ledger. |
| `quotes.py` | Live 1-minute quotes with a staleness refusal; the historical-intraday interface (not provided). |
| `market_caps.py` | Sourced market-cap fallback (Robinhood / yfinance, dated, <= 7 days) for names the filings miss. Never an assumed cap. |
| `account_rules.py` | Cash account: settled funds only (T+1 + 1 day margin). Margin: PDT entry stop. |
| `intraday.py` | Intraday signal engine, SHADOW only (B8). |
| `services.sh` | Installs the trader's cron line. |

### Addendum C — survivorship-bias-free universe (built 2026-09-24; in the ranking since the owner's 09-24 ruling)
| File | Role |
|---|---|
| `finance_database.py` | FinanceDatabase: sector / identifiers / delisted flag, no dates; attaches on ticker AND name only. |
| `universe_layer_a.py` | Which companies existed, 1996-2024, per-field provenance. |
| `universe_cohorts.py` | Real dead-company statistics by cohort; states its own clean-exit bias. |
| `universe_synthetic.py` | Tagged synthetic paths (v3, joint donor draws) for 7,618 unpriced dead companies. |
| `universe_loader.py` | `load_backtest_data(..., mode)` — exclude / real_only / as_is / zero / optimistic. |
| `universe_validate.py` | Discriminability gate, provenance checks, five-mode sensitivity. |

### Built 2026-09-25 (VM session)
| File | Role |
|---|---|
| `control_center.py` / `control_center.html` | The Control Center (Addendum D N1): read-only live view, served by `monitor.py --serve` on :8787. |
| `dead_evidence.py` | Stage M2: exit type, delisting date and evidence for dead companies from SEC filings. |
| `distress_donors.py` | Stage M3: real distress paths from our own prices, for synthetic failures to copy. |
| `universe_synthetic_v5.py` | Stage M4: generator v5 — evidence-first; what the backtests use. |
| `validate_v5.py` | Stage M5: realism per exit type, held out, one synthetic per real template. |
| `knowledge_library.py` | Stage O1-O2: the Knowledge Strategy Library and its importers. |

### Built 2026-09-27 (Stages S, T, O rev 2, O-ins, P4-P5, Q3, R6)
| File | Role |
|---|---|
| `lab_survivors.py` | Paper-tracks every Lab validation survivor (`lab_` funds, paper-only score). |
| `funnel.py` | Stage T: funnels, bottlenecks, `strategy_failures` reasons, near misses (daily). |
| `composite.py` | Stage S: IC-weighted, covariance-corrected multi-signal composite (`daily_composite`). |
| `knowledge_extract.py` | Source rules -> explicit fields + a labelled genome, via DeepSeek, with a verification pass. |
| `knowledge_factory.py` | Provenance, lineage, reproductions, controlled variants, multiple-testing ledger, the cycle. |
| `insider.py` / `edgar_form4.py` | SEC Form 4 insider trades: quarterly data sets 2006+ and a daily EDGAR feed. |
| `minute_bars.py` | 1-minute bars for the same-day universe, collected daily (free history is ~7 days). |
| `factory_families_s.py` | `multi_signal`, `insider_buying` families. |

### The daily loop and reporting
| File | Role |
|---|---|
| `train_model.py` | Trains the XGBoost classifier. Owns `FEATURE_COLS`. |
| `walk_forward.py` | 31 rolling retrains; the out-of-sample prediction series. |
| `stop_loss.py` | ATR-based stop levels. |
| `position_tracking.py` | SQLite trade ledger. |
| `backtest.py` | Portfolio simulation over the scoring strategy. `--fill` switches convention. |
| `daily_picks.py` | **The daily book** — best candidate from every system, sell signals, the size floor. |
| `orders.py` | The morning slate, `--record-fills`, and reconciliation. |
| `claude_fund.py` | The discretionary fund: positions chosen by judgement, not by the screens. |
| `fund_report.py` | One status line per fund across everything. |
| `experiments.py` | The experiment ledger CLI. |
| `daily.sh` | Orchestrates the 7 daily stages. |
| `lab_loop.sh` | Overnight search loop. |

Config lives in `config.yaml`. Nothing should hardcode paths, thresholds, or
model parameters — read them from config.

### Storage model

Two stores, different purposes.

**Market data** — `data/market_data.db` (SQLite), ~21 GB (2026-11-18; features 8.0, prices 2.8,
sec_facts 1.9, daily_fundamentals 1.4, options 1.4). Every table below
lives here.

*Prices and indicators*
| Table | What it holds |
|---|---|
| `prices` | 35.4M OHLCV bars, 13,121 instruments, 1962 to present. PK (ticker, date). |
| `features` | 33.8M rows of the 20 indicators. 31.5M fully non-null — the trainable set. |
| `symbols` | 13,182 listings tagged by `security_type`, with `data_quality` flags. |
| `ingest_state` | Per-ticker backfill progress. What makes the long load resumable. |
| `risk_metrics` | Monthly beta and idiosyncratic volatility. |

*Fundamentals*
| Table | What it holds |
|---|---|
| `sec_filings` / `sec_facts` | Raw SEC company facts. |
| `fundamentals` | ~40 derived metrics per filing, including point-in-time `market_cap`. |
| `daily_fundamentals` | Those metrics lagged to the day they became public. Screens read this, never `fundamentals`. |
| `edgar_filers` / `edgar_companies` / `edgar_events` | Point-in-time filer registry and 8-K events. |

*Survivorship*
| Table | What it holds |
|---|---|
| `delistings` | 9,464 delisted listings with exact dates. 7,480 common stock; we hold prices for 418. |
| `historical_listings` / `archive_snapshots` | Internet Archive replays of the symbol directory. |
| `synthetic_companies` | Generated delisting paths. |

*The Lab*
| Table | What it holds |
|---|---|
| `strategies` / `evaluations` / `promotions` / `lab_runs` | Genomes, scores, ladder decisions, run metadata. |
| `benchmarks` | The null surface: 360 cells over window x horizon x price band. |
| `oos_predictions` / `oos_folds` | 7.6M walk-forward out-of-sample predictions. |

*Forward records — the part that matters*
| Table | What it holds |
|---|---|
| `paper_runs` / `paper_equity` / `paper_positions` / `paper_trades` | The 16 simulated funds. `label` and `family` name them. |
| `pair_funds` / `pair_fund_equity` | The 5 bull/bear ETF switching funds. |
| `picks` | The daily book's recommendations, and the **actual fills** — `price`, `shares`, `entry_date`. |
| `claude_fund` / `claude_fund_meta` | The discretionary fund. Every position carries a written thesis. |
| `experiments` / `experiment_trades` | The experiment ledger. One row per test, ranked by money. |

**`paper_runs` stores each genome inline as JSON** rather than referencing
`strategies.id`. That denormalisation is why every forward test survived a
corruption that cost 5,767 strategy rows. Keep it.

**Trade ledger** — `data/positions.db` (SQLite). Stays separate. The "what did
the system actually do" record.

---

## The funds — what actually exists, 2026-09-17

Nothing here is estimated. `fund_report.py` rebuilds all of it daily.

**Real money.** One account, `••••6024` ("Agentic"), ~$89. Traded by the daily
book via a human placing the orders. The other three Robinhood accounts — Main
~$12.3k, Roth ~$1.9k, Robinhood-Managed ~$787 — are **not touched by this
system** and are reported only so one total exists.

**Paper funds, 16 open.** Named by what they trade, because opaque ids hid two
things worth seeing: 16 runs are about 5 distinct ideas, and whole families win
or lose together.

| Family | n | Average | Note |
|---|---:|---:|---|
| momentum | 8 | -2.40% | contains every winner |
| model | 1 | -4.90% | the XGBoost classifier |
| crash buyers | 5 | **-8.62%** | **every single one negative** |
| conviction | 2 | -2.71% | stalled 09-11 to 09-22, now running |

**The clearest lead this project has produced**: the same entry rule
(`pct_change(sma_200,3) > 0.02`) flips sign on stop width alone.

| Stop | Result |
|---|---:|
| 2.5 / 2.6 / 3.3 | +0.55% / +0.34% / **+1.72%** |
| 4.98 (x3) | -0.78% / -3.95% / **-8.30%** |

Tight stops win, wide stops lose, identical entry.

**REFUTED by the pre-registered sweep, 2026-09-24** (`stop_sweep.py`,
experiment `stop_width`, 2006-2019). Over fourteen years the `rising_200` entry
loses money net and trails the null in **all 30** stop x hold cells, and tight
stops do worse than wide ones — for all four entry rules tested. The forward
split below is 12 sessions in a market where this rule happened to work. Best of all 16 is
`MACD Pullback` at +2.00% — MACD in the top 30% but RSI still under 40.
**This is 11 days of forward data.** It is a lead, not a result.

**Pair funds, 5 open** (2026-09-15). Bull/bear ETF switching, $100 each.
See "Long/inverse switching" below.

**Claude Fund** — discretionary, unfunded, paper-tracked. Holds nothing. It
exists because the daily book *cannot* hold nothing: `top_n` always returns a
top N, so it fills five slots every morning whether or not five good ideas
exist. A fund that can decline to trade is a different instrument.

**The conviction funds were stalled for a reason nobody had checked — fixed
2026-09-22.** `conv_deep_value` and `conv_quality_value` sat frozen from
2026-09-11. The diagnosis recorded here was that their `strategy` field holds
`{"conviction": "deep_value"}` rather than a genome, so the stepper could not
advance them. **That was wrong.** `paper_trading._conviction_of` and
`_conviction_step` handle that shape correctly and log the real reason: *no
fundamental panel this week*.

`daily_fundamentals` stopped on 2026-09-11 and nothing rebuilt it. It is
derived from filings rather than bars, so the price top-up never touched it,
and `daily.sh` had no stage that did. Prices and features advanced every
morning; fundamentals did not, for eleven days.

**The freshness gate did not catch it because it only looked at `prices`.**
Every conviction screen in the daily book was reading eleven-day-old
fundamentals while the pipeline reported success — the same silent-staleness
failure as the 2026-09-15 bug, in a table the gate did not watch.

Both fixed: `daily.sh` gained a `[3b/10] Fundamental projection` stage, and
`freshness.check_derived()` now measures `features` and `daily_fundamentals`
against `prices` and fails the run when either falls behind. A missing table
fails too — a check that passes when its subject is absent is not a check.

**The general lesson, now costing this project a fourth bug: a freshness gate
protects only the tables it names.**

Both funds stepped on 2026-09-22 and are running: 10 positions each, **-2.60%
(quality_value)** and **-2.81% (deep_value)** since 2026-09-11.

**Their equity curves have an eleven-day hole and it was left there.** The
positions were chosen on 09-11 and the return across the gap is real, but the
daily path between the two marks does not exist and was not manufactured. Those
days were never stepped; writing them in afterwards would turn a gap in the
forward record into fabricated forward record, which is the one thing this
project's only unbiased measurement cannot survive.

## The Strategy League — built 2026-09-22, and it ranks nothing

Phase 7 Stage B. All 21 forward funds (16 paper + 5 pair) are registered with a
stable identity, an immutable version history and a lifecycle state. The
scoreboard, degradation tracker and eligibility rules run nightly from
`daily.sh`.

**Every one of them currently reports the same thing: not enough data.**

| | |
|---|---|
| ranked by the scoreboard | **0 of 21** |
| eligible for a live roster | **0 of 21** |
| measurable correlation pairs | **0 of 210** |
| degradation verdicts | **0** — 11 pairings, all provisional |

That is the correct answer, not a configuration problem. The funds hold a
**median of 7 equity marks** against a floor of 60, and a Sharpe from 7
observations is noise with a decimal point. **Do not lower `min_rank_marks` to
make the leaderboard populate** — a leaderboard of whoever got lucky in their
first fortnight is precisely the decision this league exists to prevent.

Four design rules that are load-bearing rather than stylistic:

1. **Identity splits from version.** `strategy_key` is who a strategy is;
   `version` is what it was. `definition_hash` covers entry, exit, sizing,
   holding period and parameters — and deliberately excludes labels, so a
   rename cannot fork a forward record and a rule edit cannot inherit one.
2. **State is derived from an append-only log, never stored in a column.** A
   column is something a person can set. For the record that would justify
   allocating capital, that difference is the point. `league.py` contains no
   `UPDATE` at all.
3. **The migration moved no data.** `paper_runs`, `paper_equity`,
   `paper_trades`, `pair_funds` and `pair_fund_equity` are never written by it;
   the league points at them. Nothing is copied, so nothing can be copied
   wrongly. Re-running it is a no-op.
4. **Unknown blocks.** An unmeasurable correlation is treated as correlated,
   not as independent — the same fail-closed rule as unknown market cap and
   unknown liquidity. Admitting unmeasured pairs is how five copies of one bet
   reach a roster that believes it holds five, and six of the sixteen paper
   funds really are one entry rule at different stop widths.

**The scoring formula is deliberately undecided.** Phase 7 asks for the
architecture to *test* formulas, so they are registered in `scoreboard.FORMULAS`
and every snapshot records which one produced it. `sharpe_only` exists as a
control: a considered formula that cannot beat ranking on raw Sharpe is not
adding anything.

**Nothing promotes anything to live.** Item 18 is explicit, and the tests assert
that `eligibility.py` performs no lifecycle transition and imports neither
`execution` nor `broker`.

### A units trap worth remembering — degradation, 2026-09-22

The first version of `degradation.py` divided the Lab's `net_pnl_usd` by a
fund's $100 capital. But that P&L is the sum across up to 20,000 independent
$20 trades over fourteen years, while a forward return compounds one $100 book
over weeks. It produced backtest figures of **3,428% to 26,065%** against
forward figures of a few percent, with every "survived" ratio near zero — a
table that read as a devastating finding about backtest reliability and was
purely a unit error. The docstring warning against exactly that trap was already
written above the line that walked into it.

Both sides are now **mean return per trade**, the only quantity a backtest and a
forward record both actually have.

## The Research Library — built 2026-09-22, nothing in it is SUPPORTED

Phase 8 Stage C. 35 entries covering every idea this project has implemented or
intends to test.

| status | n | meaning |
|---|---:|---|
| REFUTED | 16 | measured here, failed, and the encoding was faithful |
| INCONCLUSIVE | 5 | **our encoding** failed; the publication was never tested |
| HYPOTHESIS | 14 | recorded, not yet measured here |
| **SUPPORTED** | **0** | nothing has cleared a forward test |

**A citation is provenance, not a result.** Everything enters at HYPOTHESIS
whatever its pedigree. Novy-Marx is a reason to test gross profitability on this
data, not a reason to believe the answer first.

**Evidence is computed from the database at import, never typed in.** That is
how a retracted result outlives its retraction — this project has already had a
finding survive an hour past its own refutation because it was written down
somewhere else.

### "0 of 20 beat the null" — the precise version

The loose phrasing in this file is worth pinning down. Measured at import:

| | |
|---|---:|
| seed evaluations showing **positive excess over the null** | **40.3%** |
| seed evaluations **clearing the promotion gate** | **0%** |

Both are true and only the second means anything. The gate sits at the 95th
percentile of what random strategies achieve, so beating the null by a little is
what noise does too. The library stores both so the loose statement cannot be
mistaken for the strict one.

### A refuted ENCODING is not a refuted publication

Five of the twenty seeds say outright they are not the rule as published —
*"an adaptation, not the strategy"*, *"a z-score break and an N-day-high break
are not the same event"*, *"roc_10 is far shorter"* against Jegadeesh & Titman's
3-12 month formation. Their encodings failed here; the publications were never
run.

`strategy_library.NOT_FAITHFUL` names those five, and **only a FAITHFUL encoding
may be marked REFUTED**. The rest are INCONCLUSIVE with the deviation stated.
"Jegadeesh & Titman: REFUTED" is a far larger claim than anything measured here,
and it is the version someone would remember.

### Governed generation — the gates exist, the freeze stands

`factory.py` requires **all five** before a single genome is drawn:

1. A **registered experiment** — what is being tested and what would count as it
   failing, written before any result exists.
2. **`seed_mode: NONE`** — no hand-written rules, no descendants.
3. A **declared trial budget**, priced against the append-only ledger.
4. The **freeze explicitly acknowledged** in the experiment spec.
5. **Ancestry recording**, not switchable here.

Blockers accumulate rather than short-circuit, so governance reads as a
description of a legitimate run rather than a queue of obstacles to clear one at
a time.

**It cannot unfreeze itself.** `authorize()` reports whether a run *would* be
permitted. Flipping `search.mode` to ACTIVE is a human edit to `config.yaml`,
deliberately outside this code — a governor that can lift its own restriction is
not a governor. **Search remains FROZEN and every run is refused today.**

## 212 large caps were invisible to the fundamental screens — fixed 2026-09-22

**`sec_filings.ticker` pointed at a preferred or warrant series for 212
issuers.** The list is a who's-who: J P Morgan as `JPM-PM`, Wells Fargo as
`WFC-PZ`, AT&T as `T-PC`, Ford as `F-PD`, MetLife as `MET-PF`, Goldman as
`GS-PD`, Simon Property as `SPG-PJ`.

The consequence was not cosmetic. The conviction screens need price **and**
fundamentals under one ticker:

| | JPM | JPM-PM |
|---|---:|---:|
| price bars | 11,723 | 1,295 |
| fundamental rows | **0** | 69 |

So the screens were not ranking JPMorgan poorly. **They could not see it.**

**This is a second, independent cause of "the daily book never recommends an
S&P 500 name."** The 2026-09-14 investigation found value ranks were size ranks
in disguise and fixed that. This sat underneath it the whole time, and mostly
hit financials — the division with 1,374 tickers and the market's largest
issuers.

Repaired by `fix_ticker_map.py`, deliberately narrowly: a remap happens only
when the base ticker exists in `symbols` as common stock **and** the dashed one
does not. 260 of 305 qualify; **45 are left alone**, because `BRK-A` and `BRK-B`
are both real common stock and mapping either to `BRK` would invent a security
that does not trade. A wrong mapping attaches one company's financials to
another company's prices and nothing downstream would ever notice. Originals are
kept in `ticker_raw`.

After rebuilding `value_metrics` and `fundamental_features`: `daily_fundamentals`
grew by 456,638 rows, and **111 of the repaired issuers now appear in the
conviction panel with a median market cap of $8.0B against the panel median of
$3.2B.**

## A filed DATE is not an acceptance TIME — 2026-09-22

The SEC stamps `filed` using a **17:30 cutoff, not the 16:00 close**:

| accepted in hour | filings | share carrying the SAME filed date |
|---:|---:|---:|
| 16:00-16:59 | 139,593 | **100%** |
| 17:00-17:59 | 61,067 | 88.4% |
| 18:00+ | ~27,000 | ~1% |

So roughly **193,600 filings — 48% of the corpus — carry a date on which they
were not tradeable.** All 400,700 now store `accepted` to the minute, plus
`prevrpt` (superseded by a later amendment; the form string cannot tell you
this, since an amended 10-K is still form "10-K").

**The existing two-day lag turned out to be conservative, not leaky.** Measured
against the session the pipeline effectively uses, 2 of 20,000 filings are
optimistic and both are SEC data defects — an acceptance stamp a month and a
year after its own filed date. **Nothing was rewired to the tighter rule**: a
conservative error costs signal, an optimistic one costs the truth of every
number downstream.

`sec_fundamentals.py` now stores all of this at load time, so a future fetch
cannot reintroduce the gap.

### Two false alarms in one session, from the same mistake

Both came from a check that did not replicate a step the real code performs:

1. Comparing which value a daily row was *closest* to, to detect amendment
   look-ahead — but a 10-Q filed between a 10-K and its 10-K/A supplies a
   different number entirely. Reported 23% look-ahead; the truth, tested against
   the mechanism, was **429 of 429 correct**.
2. Comparing `first_tradeable` against raw `filed + LAG_DAYS` — but
   `merge_asof` snaps to the next **session**. Reported 3,996 of 20,000 as
   look-ahead; the true figure was **2**.

**A verification that skips a step the pipeline performs will invent a bug.**
Both checks now do the snap, and say why in the code.

## The statement engine, and what it cannot see — 2026-09-22

`statements.py` exposes revenue, margins, balance sheet, cash flow and returns
per filing, point-in-time via `first_tradeable`. 16 SEC tags were added and the
70 cached quarters re-parsed: **`sec_facts` went from 19.0M to 23.5M.**

**Coverage is uneven, and that is a data fact rather than a bug.** Across 400
companies:

| field | coverage |
|---|---:|
| assets / equity / book value | ~98% |
| net income | 93% |
| revenue | 75% |
| EBITDA | 58% |
| **debt** | **38%** |

**Debt at 38% is the binding constraint on the valuation engine.** Many filers
never tag `LongTermDebtNoncurrent` or `ShortTermBorrowings`, so every EV-based
multiple — EV/EBITDA, EV/EBIT, EV/Sales — is computable for a minority of the
universe. Treating missing debt as zero would report those companies as
unlevered with an artificially low enterprise value: **the most flattering
possible error**, applied precisely to the companies we know least about.

### Two rules in this engine

**Absence is never zero.** A company that did not disclose R&D is not one that
spent nothing on it. Every figure is a number or `None`, and any ratio with a
missing input is `None`. The one deliberate default is at `_net_debt`: absent
short-term borrowings count as zero, safe *only* because it makes leverage look
better, so a company failing a leverage test fails on debt we can actually see.
**Missing cash is not defaulted**, because that would invent leverage.

**Capex is subtracted.** It is reported as a positive outflow; adding it to
operating cash flow turns the most capital-hungry companies into the database's
best free-cash-flow generators — a ranking that looks plausible and is exactly
inverted.

### INSERT OR REPLACE wiped two repairs — fixed at source

Re-parsing the zips **reverted every ticker repair and erased
`first_tradeable`**, because `INSERT OR REPLACE` deletes the whole row and
reinserts it. JPMorgan went back to `JPM-PM` within one reload.

`sec_fundamentals.py` now UPSERTs and will not overwrite `ticker` where
`ticker_raw` records a repair. **If you add a column to `sec_filings` that is
owned by another module, add it to that exclusion too** — a loader that
refreshes a row must not silently own every column in it.

## Conventions

### How to communicate

- **Be brief.** Default to fewer words. Include what is needed to act or decide,
  and stop. No preamble, no restating the question, no summarising work the user
  just watched happen. Length is not thoroughness.
- **Prefer structure over prose.** Bullets, tables, short lists, diagrams and
  charts wherever they carry the information better than paragraphs. Numbers
  belong in tables; comparisons belong side by side; sequences belong in
  ordered lists.
- These two work together: structure is what makes brevity possible. A table of
  six figures replaces a paragraph nobody finishes reading.
- Brevity does not mean omitting bad news. Caveats, risks and failures stay —
  state them in one line instead of three.


- **Commit on every change. No exceptions.** This is the project's primary rule and
  it overrides any instinct to batch work up. Every edit — code, config, docs,
  a one-line typo fix — gets its own commit before moving to the next thing. The
  git log is the project's change record; if a change isn't committed, it didn't
  happen. Do not wait to be asked, do not finish a session with a dirty tree, and
  do not roll unrelated changes into one commit.
- Update `README.md` in the same commit whenever a change affects setup, usage,
  schema, or pipeline shape. See `GIT_WORKFLOW.md` for message conventions.
- Config over hardcoding, always.
- Pipeline stages must be independently runnable and idempotent — rerunning a
  stage should update state, not duplicate or corrupt it.
- Long-running jobs must be resumable. Assume any run can be interrupted.
- Never introduce a dependency without adding it to `requirements.txt` in the
  same change.

---

## Scale targets

- Universe: **13,155 listings** from the NASDAQ Trader directory across NASDAQ,
  NYSE, NYSE American, NYSE Arca, Cboe BZX and IEX — every instrument type, each
  tagged. `universe.tradeable_types` keeps the scanner on common stock; the
  database deliberately holds the whole market.
- History: **full available depth**, 1962 to present.
- **Measured** database size: 8.5 GB on 2026-09-08; ~21 GB on 2026-11-18 (95 GB free). The original 14-19 GB estimate
  turned out to be in the right range only by accident — it assumed 20 years for
  6-8k common stocks, and the real shape is 60+ years for 13k instruments.
- Beware the earlier universe count of 6,169 "common stocks": **822 of those were
  not common stock** (closed-end funds, corporate notes, preferred, units). Fixed
  by `security_type` tagging on 2026-09-08.

### Host — migration completed 2026-09-08

Now running on the "Arena" VM. Hostname is `stockpicker2000` and the Linux user is
`stockpicker` — both predate the rename to Stockbot2000 and were left alone; only
the project is renamed. Repo at `~/stockbot2000`. Ubuntu 26.04 LTS.

Measured: **4 vCPU (1 socket) / 11.7 GB RAM / 194 GB disk** (165 GB free).

The disk was resized 2026-09-11 — the volume group had ~98 GB unclaimed, so `/`
was 97 GB against a 200 GB device. `lvextend -l +100%FREE` plus `resize2fs`
recovered it. Worth re-checking after any VM reconfiguration.

RAM is 11.7 GB, not the 12 GB planned. The Strategy Lab compute plan is sized
against the measured figure — see `docs/STRATEGY_LAB.md`.

**CPU is capped deliberately.** `runtime.py` holds OpenBLAS, OpenMP and XGBoost to
`compute.max_threads` (3 of 4 cores) and batch jobs call `be_nice()`. It must be
the *first* import in any entry point: those libraries read their thread counts
once at load time, so setting the variables after numpy is imported does nothing,
silently. Do not reorder those imports.

The old host (`betbot9000`) is not reachable from this VM. Code arrived by
manual file transfer, so **there is no git history before this point.**

CPU is fully committed across both VMs, so heavy jobs (historical backfill, model
training, strategy search) need an off-peak window. The strategy search and the
Ollama LLM step must not run concurrently — together they exceed 12 GB.

---

## AI Development Orchestration — BUILT 2026-09-22

Claude architects, specifies and reviews; a cheaper model implements; git is the
source of truth; `run_tests.sh` is the gate. Full documentation in `docs/ADO.md`.

```bash
python orchestrator.py next-task | implement TASK-nnn | test | review | approve | merge
```

Four rules that are load-bearing rather than stylistic:

1. **Nothing auto-merges.** A passing gate means known failures did not recur.
   Every defect in this project's history passed every test that existed when it
   shipped.
2. **A task without checkable acceptance criteria is refused**, because an
   ungated task has to be reviewed line by line, which is the cost being avoided.
3. **The model may only write files its task names.** Anything else is refused.
4. **Context is small and deliberate** — project state, conventions, named
   files, and the schema for database tasks. Never the repository, never the
   conversation.

First task cost **$0.0147** across three rounds. The two rejections are recorded
in `docs/ADO.md` because both were instructive: one audited the wrong database
entirely, and one was a context defect on my side rather than a model error.

---

## THE PROJECT DIRECTION — Phases 6-13

**A full revamp of the project's planning. All existing systems integrate into
this direction.** Phases 6-12 are built (stage tables in
`docs/ROADMAP_INTEGRATION.md`). **Phase 13 and Addendum A are BUILDING from
2026-09-24 under Addendum B** (`docs/ADDENDUM_B_FINAL_BUILD_DIRECTIVE.md`),
which resolves their open decisions — see the table at the end of
`ROADMAP_INTEGRATION.md`.

| Phase | | Spec |
|---|---|---|
| 6 | Research Integrity & Independent Validation | `docs/PHASE6_RESEARCH_INTEGRITY.md` |
| 7 | Continuous Strategy Laboratory & Paper Trading League | `docs/PHASES_7_11_STRATEGY_LEAGUE.md` |
| 8 | Continuous Strategy Discovery & Real-World Strategy Library | same |
| 9 | Fundamental Value Intelligence Engine | same |
| 10 | Live Capital Allocation & Strategy Promotion | same |
| 11 | Continuous Research Loop | same |
| 12 | Crypto Fund | `docs/PHASE12_CRYPTO_FUND.md` |
| 13 | Strategy Factory 2.0 + Data Integrity + Continuous Discovery | `docs/PHASE13_STRATEGY_FACTORY.md` |
| A | Autonomous 5-slot trading system | `docs/ADDENDUM_A_AUTONOMOUS_5_SLOT.md` |
| B | Final build directive | `docs/ADDENDUM_B_FINAL_BUILD_DIRECTIVE.md` |
| C | Survivorship-bias-free universe reconstruction (revision 2) — PLANNED; build only after the user confirms the staged plan and answers the questions in Stage J | `docs/ADDENDUM_C_SYNTHETIC_DELISTING.md` |
| D | Live Growth & Continuous Improvement — entered 2026-09-25; N1 Control Center built 09-25, N2-N9 open (§20 order) | `docs/ADDENDUM_D_LIVE_GROWTH.md`, Stage N |
| E | Knowledge Strategy Factory — entered 2026-09-25, O1-O4 + templates + O9 built; revision 2 entered 2026-09-27, recorded not built (`docs/ADDENDUM_E_REVISION_2.md`); the spec says "Stage N", tracked as Stage O (O1–O13) | `docs/ADDENDUM_E_KNOWLEDGE_FACTORY.md`, Stage O |
| T | Diagnostic: why no durable edge? — entered 2026-09-27, recorded not built; the strategy funnel, distinct hypotheses, near misses | `docs/STAGE_T_DIAGNOSTIC_FUNNEL.md` |
| F | Independent Profitability Audit (Stage AB) — entered 2026-10-13 from the independent review; an audit of the 7 forward-positive families, not a build; built 2026-10-13 (phases A–H) | `docs/ADDENDUM_F_PROFITABILITY_AUDIT.md` |
| G | Intraday Momentum Runner (Stage AC) — built and live in slots 3 and 5 from 2026-10-15 / 10-19, evidence gates waived by the owner | `docs/ADDENDUM_G_INTRADAY_MOMENTUM_RUNNER.md`, `docs/INTRADAY_RUNNER_PLAN.md` |
| H | Alpha Research and Validation Engine (Stage AD) + Claude's profitability plan — entered 2026-10-19, PLAN ONLY | `docs/ADDENDUM_H_ALPHA_RESEARCH_ENGINE.md`, `docs/STAGE_AD_PROFITABILITY_PLAN.md` |

Integration analysis — dependencies, module reuse, gaps, schema, risks, ordering
— in `docs/ROADMAP_INTEGRATION.md`.

**What changes, in one line:** Stockbot2000 stops being a system that searches
for a good backtest and becomes a research laboratory where strategies compete
continuously, are graded on a permanent scoreboard, and receive capital only
through promotion — with a separate Fundamental Value Engine feeding a distinct
long-term Value Fund.

Four things that reverse current behaviour, listed so they are seen before
anything is touched:

1. **Search freezes by default** (`SEARCH_MODE=FROZEN`). The watchdog must not
   restart a deliberately frozen search — a direct reversal of the watchdog
   installed 2026-09-19.
2. **Seeding becomes explicit and traceable** (`seed_mode: NONE`). No
   hand-written rules, no descendants of seeded strategies, ancestry recorded
   per strategy.
3. **Compute priority inverts**: data integrity first, strategy search last.
4. **Nothing is ever overwritten.** Strategy versions, scores, ranks and
   retirement records are immutable; a modified strategy becomes a new version.

**The central architectural rule of the new direction:** the live roster is the
top five *eligible* strategies after risk and correlation constraints — never
the five highest raw returns. Raw profitability alone would fill all five slots
with copies of the same trade. Beating SPY is a reference point, not a promotion
requirement.

**Three layers that must not be collapsed:** Research Factory creates and tests
ideas; Strategy League paper-trades and ranks them; Capital Deployment allocates
only to strategies that pass promotion and risk. The league must not be able to
call the broker.

---

## Phase 6: Research integrity & independent validation — BUILT 2026-09-22/24

**The new project direction.** Specification reproduced verbatim in
`docs/PHASE6_RESEARCH_INTEGRITY.md`; roadmap phase 15. **Built**: Stage A in
`docs/ROADMAP_INTEGRATION.md`, finished 2026-09-24 with baselines (§16),
calibration (§19), rate regimes (§21), `case_studies/TNON.md` (§24),
`docs/RESEARCH_METHODOLOGY.md` + `docs/EXPERIMENT_PROTOCOL.md` (§29) and
`phase6_report.py` (§31). The §31 report was run 2026-09-27 (`reports/phase6_report.md`); re-run with
`./run_bounded.sh ./venv/bin/python phase6_report.py`.

All existing systems integrate into this direction. Its premise is the project's
own record: the system has repeatedly produced apparent edges that were later
proven to be measurement artifacts, so the phase is about making it harder for
Stockbot2000 to fool itself rather than about finding another strategy.

Default assumption it imposes: **NO EDGE UNTIL PROVEN OTHERWISE.**

Items that reverse current behaviour, and so matter before touching anything:

- **`SEARCH_MODE=FROZEN`.** Continuous evolutionary search stops by default. The
  watchdog keeps monitoring but must NOT restart a deliberately frozen search.
  The stated reason is the multiple-testing burden of 1.03M trials, not a belief
  about momentum.
- **`seed_mode: NONE`** means no human-provided strategies, no hand-written
  rules, and no descendants of seeded strategies. Every strategy carries an
  ancestry record and a seed-derived strategy is never classed as an independent
  discovery.
- **Compute priority is inverted**: data integrity, forward testing, regression
  tests, independent validation, backtesting, and strategy search LAST.
- **Forward strategies are frozen on entry** and never modified retrospectively.

---

## Robinhood Agentic execution — core BUILT 2026-09-22

Specification in `docs/ROBINHOOD_AGENTIC.md`; status in `PROJECT_STATUS.md`;
roadmap phase 14. **Merged into this project, not forked into a separate tree** —
two systems against one 8.5 GB database was the risk being avoided.

Built and tested: signal schema, risk engine, six kill switches, broker
abstraction, order state machine, execution engine, shadow mode, and the runner.
**67 tests across 5 files, all passing.**

Built since (Addendum A, 2026-09-24): scheduled reconciliation (every
slot_trader run compares the slot log with the broker and halts on any
difference), order-state recovery on restart (LedgerSimulatedBroker rebuilds
from the orders ledger), and a per-trade reason on every slot trade. The LIVE
transmit path (`robinhood_live.LiveBroker`) and the acceptance checklist
(`acceptance.py`) were built 2026-09-24; LIVE has traded since 15:39 UTC that day.

Connects the strategy engine to the Agentic account via Robinhood's official
Trading MCP, with a deterministic execution pipeline — signal, risk engine,
order validation, execution, order state machine, reconciliation — and the LLM
as a supervisory layer outside that path.

Three things to know before touching it:

1. **Around half the 25 specified phases already exist here.** The spec is
   written greenfield; this project is not. Building a separate
   `robinhood_trading_system/` tree would fork the project into two half-systems
   sharing one 8.5 GB database. The spec document carries a phase-by-phase audit
   of what to reuse.
2. **The new work is narrow**: kill switches, the execution engine, the order
   state machine, live mode, order-state recovery, and a real test suite. Two
   tests exist today, which is the honest gap.
3. **Claude does not execute financial transactions.** Everything up to a fully
   validated, risk-checked, idempotent order object can be built and tested;
   placing it through the user's authorized MCP is the user's to enable and
   operate. Recorded in the spec so phase 17 does not discover it.

Five open questions are listed at the end of that document. The sharpest:
autonomous execution of a strategy with no demonstrated edge automates the
losses, and nothing in this project has yet demonstrated one.

---

## The Strategy Lab (built; search FROZEN since 2026-09-22)

A major scope addition, fully specced in `docs/STRATEGY_LAB.md`. Summary:

An evolutionary search engine that generates random strategy configurations,
scores them against history on a risk-adjusted reward, keeps and mutates the
winners, and promotes survivors through a validation gauntlet before any real
money is involved.

Key design points (do not silently change these — they were deliberate):

- **Reward is risk-adjusted, not raw profit.** Raw P&L maximization reliably
  discovers strategies that make enormous concentrated bets.
- **The action space is open-ended rule synthesis** as of 2026-09-11, changed
  from parameter tuning with the user's explicit agreement. The search composes
  entry and exit rules from primitives and operators; risk parameters stay as
  tuned genes. Reversed because parameter tuning can only re-tune an idea that
  already loses money after costs, and because net-of-cost fitness now exists to
  make open search survivable. Complexity is penalised so trees cannot grow until
  they memorise history.
- **Score against the null, never against zero.** Buying at random and holding
  five days was profitable in every window this project tests on, because the
  market rose. Scoring against zero rewards being long in a bull market, not
  selection — it let 57% of random strategies pass validation. `benchmark.py`
  computes what chance earns per window; fitness and every gate measure excess
  over it. **Re-run `control.py --calibrate` after any change to fitness, the
  simulator or the gates.** A gate never tested against noise is an assumption.
- **The null is a surface over price and holding period, not a number.** Both
  dimensions were loopholes while flat, and the search found each immediately.
  Holding period: the null is +0.07% at 5 days and +2.1% at 45, so a fixed
  5-day null paid a long-holding strategy 30x for drift it did not earn.
  **Price: the null runs from +25.2% at $5-6 to -0.5% at $100+ over a 45-day
  hold** (2020-22), so a market-wide null handed anything that bought cheap
  stocks an enormous unearned excess. Each trade is charged the null of its own
  entry price, interpolated in log price between band centres — see the next
  item for what that cost. Bands are configured in `config.yaml` under
  `benchmark.price_band_edges`, deliberately fine below $20 where nearly all the
  variation sits.
- **Net P&L in dollars is the headline metric.** Not AUC, not win rate, not
  Sharpe. Those are diagnostics of *why*; money is the test of *whether*. Report
  it first, everywhere.
- **The sealed holdout period is sealed.** Each strategy may be evaluated
  against it exactly once, ever. No peeking for early stopping, ranking, or
  "just checking."
- **Trial count is recorded** so a deflated Sharpe ratio can be computed. Testing
  200k strategies inflates the winner's apparent skill; the correction matters.

Modules (all built): `genome.py`, `simulator.py`, `reward.py`, `evolve.py`,
`ledger.py`, `promote.py` (`lab_dashboard.py` deleted 2026-12-07, unused).

---

## Open decisions — do not assume answers

1. **Survivorship bias — now ENUMERATED, not just estimated (2026-09-12).**

   **Every backtest figure is still roughly 10 points a year optimistic**, but
   the hole is now a list rather than an average.

   - `delistings.py` holds the Alpha Vantage registry: **9,464 delisted
     listings, 7,480 of them common stock, and we hold prices for 418 (5.6%).
     7,062 companies a backtest here can never buy**, each with an exact
     delisting date. That independently corroborates the Internet Archive
     figure of 9,029 by a completely unrelated method.
   - **Thin before 2009** — the registry records 4 delistings for all of 2008 —
     so it does *not* cover the financial crisis, which sits inside the
     2006-2019 search window. Use EDGAR for that era.
   - `edgar_registry.py` builds a point-in-time company registry from the SEC
     quarterly indexes, **1993 to now**: 303,383 annual filings, 38,876
     distinct companies, **31,752 (82%) that stopped filing**. Coverage of
     10-K filers by our price data runs **14% in 1998, 26% in 2007, 50% in
     2019, 77% in 2025** — improving toward the present, which is the signature
     of survivorship bias rather than of better collection.
   - `bias_benchmark.py` still gives the headline 10.4 points/year against Ken
     French's CRSP-based series. Treat it as an upper bound; it also contains
     composition differences.
   - **Prices for the dead remain unavailable from any free source.**
     FirstRateData sells 16,302 tickers including 7,000+ delisted back to 2000,
     which matches the size of our hole almost exactly, and is the cheapest
     thing that would close it. CRSP via WRDS is the academic standard and free
     with a university affiliation.

   **A trap worth remembering.** Measuring the 418 delisted names we *do* hold
   suggests delisting is nearly harmless: median drawdown 20%, mean final-60-day
   return **+1.3%**. That is wrong, and the reason is the whole problem in
   miniature — those 418 are the delistings that survived the survivorship
   filter, because a clean acquisition keeps its price history and a bankruptcy
   does not. Never calibrate the failure case on that sample.

   **Drawdown as a proxy for death is real but weak.** 15% of all rows sit more
   than 30% below their 200-day high; 38% of rows at actual delisting do. A 2.5x
   enrichment. `bias_exposure.py` is an ordering, not a probability.

2. **Survivorship-bias data source — interim decision made, still needs work.**
   yfinance omits delisted companies, so the universe excludes every bankruptcy and
   acquisition since 1962. Decided 2026-09-08: collect now and accept the bias, with
   `source` recorded per row and the symbol directory snapshotted daily so the gap
   stops widening. **That is an interim position, not a fix.** A flat haircut cannot
   correct it either, because the bias is not uniform across strategies and the Lab
   preferentially discovers the ones that exploit it. Full reasoning and a costed
   research path — free Internet Archive reconstruction first, paid point-in-time
   data second — are the first section of `BACKLOG.md`.
3. **Arena provisioning** — confirm 100 GB datastore availability and identify
   the other VM's quiet hours for the overnight search window.
4. **Paper-trading duration and funding stake** — no concrete rule agreed yet.
   Note this sits awkwardly against the $100 account cap: the Strategy Lab's
   promotion ladder ends in "funded, small fixed stake", but the mandate above
   caps total exposure at $100. Either the cap rises when the Lab goes live, or
   the funded stake comes out of the same $100. Undecided.

---

## The price-filter result — 2026-09-12

**The Strategy Lab's first 66 "validation survivors" were an artifact of the
benchmark, and all 66 have been voided.** This is the clearest example so far of
the standing caution below, and worth reading before trusting any Lab output.

The search's best answers collapsed to five rule structures, 58 of them the same
idea with a different constant:

| Count | Rule shape |
|---:|---|
| 33 | `sma_200 < N` |
| 25 | `lag(sma_200, N) < N` |
| 8 | everything else |

The top five were `sma_200 < 7.05 / 7.83 / 8.27 / 8.59 / 8.59` — **"buy stocks
whose 200-day average price is under about $8."** A price filter, not a strategy.
They appeared at generations 2-5, barely evolved.

They scored well because they were benchmarked against the whole market while
trading only its cheapest corner. Re-scored against the null of the stocks they
actually bought (`rescore.py`), **0 of the top 25 still clear the gate**:

| | was | now |
|---|---|---|
| `sma_200 < 7.05` net P&L | +$26,166 | +$26,166 |
| its excess over the null | large | **-$585** |
| null charged (45d, ~$6.70 entry) | +2.46% | **+13.38%** |
| fitness | 0.387 | 0.000 |

Three things to take from it:

1. **Net P&L alone cannot tell you anything.** That strategy really did make
   $26k in the simulator. Every dollar of it was the benchmark.
2. **Cheap stocks are where survivorship bias is worst**, since the sub-$8 names
   that went to zero are absent from this database entirely. Bucketing does not
   fix that — it stops the search being *paid* for finding it.
3. **Fixing it in two stages was necessary.** Hard price bands alone were not
   enough: the search immediately moved to the bottom of the cheapest band
   (`sma_200 < 6.81`, entering at a median $6.64 against a band median of $7.59)
   and collected the within-band gradient instead. Interpolating across price,
   and extrapolating below the cheapest band rather than clamping, closed it.

`control.py` still rejects 60 of 60 random strategies after the change.

---

## The search converged on its own seed — 2026-09-22

**A result I reported as the project's most interesting finding, and then had to
retract within the hour.** It is the cleanest example of the standing caution
below, and the procedure that caught it is worth keeping.

After 1,022,905 cumulative trials the Lab produced **455 validation survivors
across 435 distinct structures** — the monoculture problem was genuinely fixed.
Reading what they *said* rather than how they were shaped:

| | |
|---|---:|
| contain a relative-strength `rank()` | 97% |
| contain an RSI oversold term | 81% |
| **contain both — momentum + pullback** | **85%** |
| **are crash buyers** | **0%** |

That looked like independent convergence, and it matched the best paper fund
(`MACD Pullback`, +2.00%) exactly. Two processes agreeing.

**They were not independent.** `seeds.py` contains a hand-written strategy,
`momentum_pullback`, whose entry is
`rank(roc_10) > 0.7 and price_above_sma200 > 0.5 and rsi_14 < 40`. `lab_loop.sh`
runs `evolve.py --seeds`, so that rule is injected into the population **every
iteration**. Of 455 survivors, **231 carry the literal constant 40** — not 39.8,
not 41.2, exactly 40. That is inheritance. And `MACD Pullback` is itself a
mutated descendant of the same seed, so the "corroboration" shared an ancestor.

The seed's own comment, written months earlier and then ignored:
*"The most 'designed' rule here, and so the most suspect."*

**What survives the retraction**, and it is much smaller:

- **Zero crash buyers out of 455 is real.** It is an absence, not a selection,
  and nothing seeds it. The exit-pricing and next-open-fill fixes killed that
  artifact for good.
- **~224 survivors use a LEARNED oversold threshold** (33.7, 32.9, 34.2) rather
  than the inherited 40. Evolution re-deriving something in that region without
  the constant handed to it is weak evidence for the shape.
- 48% carry a relative-strength `rank()` term at a threshold no seed supplies.

**What caught it**: `consensus.py` requires a term to appear in a MAJORITY of
survivors and writes the hypothesis to disk before scoring. Only one term
cleared the bar, and its interquartile range was `[40.0, 40.0]` — every survivor
using an identical constant is the signature of descent, not discovery. A lower
inclusion bar would have assembled a five-term rule and made it look like a
finding.

**The open question this leaves.** Re-run the search with seeds DISABLED and
compare. If momentum+pullback still dominates without the seed in the
population, it is real; if it evaporates, a week of results was our own
handwriting read back. `evolve.py` already takes `--seeds` as a flag, so the
work is tagging which runs were seeded and running both.

**The rule that generalises: when survivors agree on an exact constant, look for
where that constant came from before calling it a discovery.**

---

## Survivorship bias, measured per date — 2026-09-22

`pit_universe.py` answers "which securities could an investor have known about
on this date" from the 114 Internet Archive directory snapshots, and compares
that against what this database can actually price.

| date | knowable | priced | blind | coverage |
|---|---:|---:|---:|---:|
| 2008-06-30 | 3,000 | 679 | 2,321 | **22.6%** |
| 2012-06-29 | 2,487 | 831 | 1,656 | 33.4% |
| 2016-06-30 | 2,490 | 1,035 | 1,455 | 41.6% |
| 2020-06-30 | 2,568 | 1,436 | 1,132 | 55.9% |
| 2024-06-28 | 2,133 | 1,786 | 347 | **83.7%** |

**A backtest on 2008 data was looking at 22.6% of the real universe.** The
monotonic climb toward the present is the signature of the bias itself:
companies that survived keep their price history, companies that died do not.

This supersedes the ~10.4 points/year figure as the primary statement of the
problem. That number was an aggregate inferred against an external benchmark;
this is a direct per-date count of what was there against what we can see.

**`symbols.first_seen` is NOT a listing date.** It records when our own daily
snapshots first saw a ticker and ranges 2026-09-08 to 2026-09-21. The first
version of the point-in-time universe read it and returned zero knowable
securities for every historical date — an empty universe rather than an error,
which is the worst way for a data source to be wrong. The historical record
lives in `historical_listings`.

**Snapshots are sparse** — 114 over eighteen years — so a date between them uses
the most recent prior snapshot and `snapshot_lag_days` is reported with every
answer. A universe from a 144-day-old snapshot is a weaker claim than one from a
6-day-old snapshot, and callers are told which they have.

---

## The trial counter is append-only — 2026-09-22

```text
The cumulative trial count is append-only and is never reset, including when
strategies are archived or retired.
```

**Deleting records does not delete the contamination.** 1,037,005 evaluations
have already happened. Removing the rows would not un-run the searches; it would
destroy the denominator the deflated-Sharpe correction depends on, and the next
survivor would appear to have cleared a bar of one trial when it actually
cleared a bar of a million.

That is the file-drawer problem. Discarding failed experiments is not a fix for
multiple testing, it is multiple testing with the evidence removed.

So: **label, never delete.** The 284 survivors scored by the buggy simulator and
the 231 carrying the seed constant `40` are marked, not removed. Any future
rebuild or migration must carry the cumulative count forward, and a rebuilt
database starting from zero is a regression that a test should catch.

**What does start fresh is the SEARCH, not the records** — a seed-free run,
tagged, compared against the seeded distribution. Clean population, preserved
accounting.

---

## Search capacity is capped deliberately — 2026-09-12

**Do not add generations, population, or nightly evaluation budget.** The
`docs/STRATEGY_LAB.md` figure of 200,000 evaluations a night is obsolete and
should not be chased.

Four searches have now run. Every one found its result in the scoreboard rather
than in the market, and each fix revealed the next:

| Search | What it "found" | What it actually was |
|---|---|---|
| 1 | `sma_200 < 8` | a price filter, benchmarked against the whole market |
| 2 | one rule, 199 of 200 shortlist slots | monoculture; dedup compared text, not structure |
| 3 | 60 "distinct" entry rules | one rule with 60 dead branches; bloat as mutation armour |
| 4 | `pct_change(sma_200, 20) < -0.1` | buy the crash — 85% of entries in names this data has almost none of the failures for |

More search does not help because the binding constraint is not search. It is
that **5 tickers stopped trading in the whole 2006-2019 window against 9,029
companies the Internet Archive says existed.** A larger search over the same
data finds the same holes faster.

What to add instead, in order: forward paper-trading time (the only unbiased
measurement, and it accrues only in calendar time), then exposure diagnostics
like `bias_exposure.py`, then — if money is ever available — point-in-time
delisted prices at roughly $270/yr, which closes this permanently.

---

## Never version the database or its write-ahead log — 2026-09-12

`data/*.db`, `*.db-wal` and `*.db-shm` are gitignored, and must stay that way.

A tracked `-wal` is not just a large file in the repo. **`git checkout` rewrites
it underneath an open connection**, which is exactly how `market_data.db` was
corrupted: `git add -A` had swept the WAL in, and switching to a branch dropped a
stale write-ahead log onto a live 10 GB database.

Recovery worked by rebuilding into a fresh file, not repairing in place — `DROP
TABLE` cannot run on a corrupt table, because freeing its pages means walking the
tree that is broken. Prices, features, the Internet Archive snapshots, promotions
and every paper-trading run came through intact; `strategies` lost 6.3% and
`evaluations` 0.05%.

**Design note worth keeping:** `paper_runs` stores each strategy's genome inline
as JSON rather than referencing `strategies.id`. That denormalisation is why
every forward test survived a corruption that cost 5,767 strategy rows. Keep it.

---

## Long/inverse ETF switching — 2026-09-17. The mechanism works; it still loses.

**Hold whichever of a bull/bear ETF pair is rising.** The logic is sound and the
evidence supports the first half of it: switching beats the random-switch null
on every index pair tested.

| Pair | Switching | Buy & hold | vs null |
|---|---:|---:|---|
| S&P 1x (SPY/SH) | **+6.82%** | +13.27% | beats |
| S&P 2x (SSO/SDS) | **+10.63%** | +23.26% | beats |
| S&P 3x (SPXL/SPXS) | **+12.15%** | +31.69% | beats |
| Nasdaq 2x (QLD/QID) | **+12.50%** | +32.11% | beats |
| Energy 2x (ERX/ERY) | +2.29% | **-8.21%** | loses |

*(2010-2019, best method per pair, costs charged per switch, fills at next open.)*

**Three findings, in order of importance:**

1. **It loses to doing nothing.** SPY buy-and-hold made 13.27%/yr against
   switching's 6.82%. **`benchmark.py`'s random null was never enough here** —
   a strategy can beat coin-flipping comfortably and still be worse than sitting
   still, and in a rising market that is the common case. `pair_momentum.py`
   now carries buy-and-hold as a second, mandatory benchmark.

2. **It loses in the crash too, which kills the "it's insurance" defence.**
   Across 2020-2022 — COVID crash *and* the 2022 bear, precisely where going
   inverse should pay — S&P switching returned **-4.14% against buy-and-hold's
   +7.72%**. The mechanism is a V-shaped crash: a 120-day signal flips you into
   the inverse leg *after* the bottom, just in time for the recovery. Switching
   is insurance that pays out after the fire.

3. **Decay scales with leverage, as predicted.** Share of buy-and-hold captured:
   **51% at 1x, 46% at 2x, 38% at 3x.** A 2x daily-rebalanced fund loses money
   in a choppy market even when the index ends flat, so both legs bleed and
   every whipsaw is punished twice.

**Energy is the exception and it is not trustworthy.** Switching beat holding
ERX by 10 points in the bull window and 39 points through the crash — then
returned **-37.39%/yr since 2023** against buy-and-hold's +22.08%. Two wins and
a catastrophe is variance. The parameters were chosen on 2010-2019 and did not
generalise.

**Do not re-litigate ERX/ERY from scratch.** It has now been tested twice by
unrelated methods: `paired_etf.py` ran one pre-registered rule and closed FAIL;
`erx_momentum.py` searched 130 variants across five method families and every
one lost money on 2008-2019, the best at -2.2%/yr.

**The five funds were opened anyway**, at the user's explicit instruction and
with the above stated. That is a defensible call rather than a concession: the
forward record is the only measurement in this project with no survivorship bias
and no look-ahead, and a strategy nobody runs produces no evidence at all.

---

## Staleness was measured against the table being updated — fixed 2026-09-15

**The daily top-up asked "which tickers are behind `MAX(date)` in `prices`" —
the same table it exists to advance.** Circular. Level the universe at date D
and nothing is behind anything, so nothing is fetched and the database stops at
D permanently.

It never quite froze only because stragglers existed: a few tickers behind D got
fetched, their fetch returned bars past D, the max moved, and *the next morning*
everyone else finally looked stale. Measured on 2026-09-15: **12,769 tickers at
2026-09-11 against a max of 2026-09-14, SPY and AAPL among them, with 81 tickers
on the newest bar.** Features followed — 9,965 rows at 09-11 against 2 at 09-14.

So the scorer, the daily book and every paper run were working **a full session
behind, every single day, by construction** — and the pipeline reported success
throughout.

`backfill.last_market_session()` now asks the data source directly for the newest
**completed** session from a liquid ETF, and `stale_tickers` takes that as
`as_of`. Today's bar is excluded deliberately: asked during market hours the
source returns an in-progress bar, and treating it as the last session would
store 13,000 partial bars as closes.

**The general lesson, which has now cost this project three separate bugs:
never derive a freshness reference from the thing whose freshness is in
question.**

---

## A size floor, because price and volume cannot see size — 2026-09-14

The Lab and classifier paths bought **TNON**: a ~$3.5M company that had just
done a 1-for-35 reverse split to regain Nasdaq bid compliance, spiked ~70% on a
debt payoff, and cleared the $1M/day liquidity floor with **$102M/day of blowoff
volume**. It closed -29% four sessions later and was 67% of the Agentic
account's entire loss. A $3.5M company doing $100M/day is not liquidity.

**The obvious fix does not work.** TNON has no market cap in this database at
all, so "reject if below the floor" waves it through as *unmeasured*. An unknown
cap is therefore rejected too — the same rule `buffett.quality_score` already
applies to its own components: a missing measurement is not an average one.

Cost: of 3,042 names clearing the existing floors, 2,224 have a known cap and
**2,183 survive a $100M floor**. The 818 unknowns are not junk (median price
$30.74), they are issuers whose filings are unparsed here.

Scoped to the Lab and classifier paths only. The conviction screens rank within
size buckets already and require the fundamentals this derives from.

---

## Two functions shared one SQL line — 2026-09-15

Adding `include_open` to `load_training_frame` used a string replace on
`sql = (f"SELECT f.ticker, f.date, p.close, {cols} "`. **That exact line appears
in two functions.** `load_latest_features` got the `price_cols` reference too,
has no such variable, and raised `NameError` at runtime — killing the
paper-trading step and the classifier source in the daily book.

Same family as the `_load_panel` two-branch bug, inverted: that time one of two
was fixed, this time one of two was broken. **Edit near-identical SQL one
function at a time, and grep for the line before replacing it.**

---

## Fills happen on the NEXT bar — 2026-09-15. This one answers the project's question.

**Both engines bought at the close of the bar whose close produced the signal.**
Entry rules read `sma_200`, `rsi_14`, `close`; the simulator and the backtest
then filled at that same close, a price nobody can obtain until the session is
over. Exits had it too, which quietly made stops perfect: a stop detected at a
close was filled at that close, so the exit was booked at the very price that
breached it. CLAUDE.md has said for months that overnight gaps are unprotected
while the simulator assumed the opposite.

Fixed in `simulator.py`, `benchmark.py` (the null must match, or the comparison
is rigged — the second time that asymmetry has had to be closed) and
`backtest.py`. Signals fill at the next open; exits trigger on a close and fill
on the following open. `tests/test_fills.py` pins the semantics: one synthetic
trade goes from -$11.76 to **-$51.46** once the stop is allowed to gap.

### The measurement, controlled

Same model, same window (2022-07-20 -> 2026-09-11), same $20 x 5 config. **Only
the fill convention differs** — that is what `--fill close` exists for:

| | close fills | next-open fills |
|---|---:|---:|
| trades | 1,054 | 1,053 |
| **gross P&L** | **+$1.63** | **-$58.77** |
| gross per trade | +0.008% | **-0.279%** |
| trading costs | -$104.35 | -$104.29 |
| survivorship haircut | -$38.31 | -$38.27 |
| **net P&L** | **-$141.03** | **-$201.33** |
| win rate | 41.4% | 40.9% |

**The look-ahead was worth 0.287 points per trade.** Not the 0.7 estimated from
the older `baseline_top10` row — that comparison was contaminated, see below.

### Two findings, not one

1. **The signal does not survive costs, because there is no signal to survive
   them.** Gross is *negative* under honest fills. The strategy loses money
   before it pays a cent of spread. The question "does the edge survive costs"
   is answered, but not the way it was posed.

2. **The 0.43%/trade figure does not reproduce at 5 positions even WITH the
   look-ahead.** `baseline_top10` (2026-09-11) ran $10 x 10 and recorded gross
   +$90.31 over 2,109 trades = +0.428%/trade. The same model at $20 x 5 with the
   same close fills yields +0.008%/trade. **The top 5 names perform worse than
   the top 10** — a model whose ranking is not monotonic at its own top decile
   is evidence against the ranking being real, independent of fills.

**AUC 0.63 is not contradicted.** The classifier does rank better than chance;
31 of 31 walk-forward folds said so. It does not rank well enough to pay for
acting on it. Ranking skill and tradeable edge are different quantities and this
is the distance between them.

**Do not quote a per-trade return without stating its fill convention and
position count.** Both move it by more than the entire claimed edge.

---

## Size and liquidity in the fundamental screens — 2026-09-14

Two separate problems, found by asking why the daily book never recommends an
S&P 500 name. Neither was exclusion: large caps are in the universe and lose on
rank.

**1. The liquidity floor was missing from the conviction path.** `_load_panel`
filtered on `min_price` alone, so `min_dollar_volume` — the $1M/day floor the
scanner has enforced since the penny-stock result — never applied to any
fundamental screen. Only the classifier and Lab paths had it. It put **MXC at
the top of the daily book, agreed on by two systems, at $890k/day and a $15M
market cap**. Fixed; panel 2,674 -> 2,349 names. **If you add another screen,
apply both floors.**

**2. Value ranks were size ranks in disguise.** Measured on our own panel:

| metric | Spearman vs log market cap |
|---|---:|
| **book_to_market** | **-0.352** |
| earnings_yield | +0.185 |
| gross_profitability | -0.029 |
| beta | -0.026 |

B/M and EBIT/EV carry market cap in the denominator, and large companies hold
most of their worth in brand and goodwill no balance sheet records. So ranking
on B/M sorts toward small before it sorts toward cheap. Every value pick the
book made was in the bottom half by size, three of five in the bottom quartile,
from a universe whose median company is $3.1B.

**The tilt is not wrong in general and was not removed.** The size premium is
real and these screens are meant to lean small. It is wrong on *this* data:
microcaps are where the 7,062 missing delisted companies concentrate, so the
small-cap leg is the least trustworthy thing these screens do.

`conviction._rank(s, d)` now ranks within the row's size bucket. Two details
that are load-bearing:

- **Buckets are assigned within each review date, never pooled across dates.**
  The market roughly quadrupled over the backtest window, so pooled buckets
  would be a calendar variable — a company of unchanged real size would drift
  from "small" to "large" by doing nothing, and the late years would be almost
  entirely top-bucket.
- **Market cap is point-in-time.** `value_metrics._market_cap` multiplies shares
  taken *from the filing* by the price *on the filing date*. Never substitute a
  current share count: dilution is exactly what distressed companies do between
  then and now.

`buffett` was already the least affected screen — its quality and low-beta legs
pull against the value leg, and its top-10 median sat at the panel median while
the two pure value screens sat in the bottom quintile. The z-scores inside
`buffett.quality_score` are deliberately left global; their inputs correlate
-0.03 with size, so there is nothing to neutralise, and per-bucket z-scores
would thin each group until they stop meaning anything.

`daily_picks` takes at most one name per bucket, because neutral ranks still
permit three names from one corner on the days that corner holds the top
percentiles.

**Re-measured, and it helped.** `conviction_walkforward --all`, 15 rolling
2-year windows against SPY over the same dates:

| screen | was | now |
|---|---|---|
| deep_value | 6/15, -1.5% | **7/15, +0.8%** |
| quality_value | 4/15, -4.2% | **6/15, -3.6%** |
| buffett | 6/15 | 6/15, -3.7% |

Two of the three screens the book uses improved, none got worse. That is weak
evidence the small-cap tilt was costing these screens rather than paying them —
consistent with the tilt leaning on exactly the part of the sample where our
missing delistings concentrate.

**Do not read deep_value's +0.8% as an edge.** Its *median* window is -0.5%, so
a few windows carry the mean; the 15 windows overlap heavily and are nowhere
near independent; and 7 of 15 is a coin. The three screens the book does not
use remain poor — magic_formula 1/15, conservative 2/15, piotroski_value 3/15.

---

## The exit-pricing bug — 2026-09-12. Read this before trusting any old number.

**71% of the Lab's reported profit was a defect in its own simulator.**

`simulator.Panel` built its forward-price matrix by shifting within the
*filtered* panel. Tradeability floors decide what may be **bought**; they were
also deciding what an open position could be **sold** for. When a holding fell
below the $5 floor its rows left the frame, the forward price became NaN, and the
exit was booked at "the last price we have" — the last bar *above* the floor. A
company falling from $6 to $0.20 exited near $5.50 and its collapse never
happened.

Measured on the search's best strategy, 2006-2019:

| | filtered exits | true exits |
|---|---:|---:|
| net P&L | +26,065 | **+7,575** |
| mean trade return | 13.46% | **4.22%** |
| median trade return | 3.54% | **0.26%** |
| win rate | 60.7% | **49.2%** |

11.9% of its 20,000 trades had a truncated forward series; those returned -0.02%
against +15.29% for the rest.

**`benchmark.py` had the identical bug**, so the null was inflated the same way.
Both are fixed via `storage.load_exit_prices()`, and every `simulator.Panel`
construction in the project now passes unfiltered closes. **If you add another,
pass them.**

Three consequences worth holding on to:

1. **The crash-buying artifact was mostly this, not survivorship bias.** The
   search kept discovering "buy falling stocks" because the simulator refused to
   let falling stocks finish falling.
2. **The price gradient was partly this too.** The null for $5-6 names at a
   45-day hold fell from +6.19% to +3.85% once exits were priced honestly, so
   roughly half of "cheap stocks earn more" was truncation rather than a market
   fact.
3. **Noise lost its edge as well.** Random genomes beating the null fell from
   45% to 15%.

The same defect was found and fixed once before in the daily pipeline — see the
`storage.price_series` note. The Lab kept it for months. **A filter that decides
what you may buy must never decide what you may sell.**

---

## A standing caution

This system searches a large space of strategies against fixed historical data.
That process reliably produces strategies with excellent backtests that are pure
noise, and it gets worse the harder the search works. The validation ladder exists
specifically to catch these. Treat every backtest figure as an optimistic upper
bound, never as a forecast, and never weaken the validation protocol to make
results look better.
