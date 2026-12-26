#!/usr/bin/env bash
# Daily capture. The job that makes the database point-in-time from today forward.
#
# The survivorship problem is unfixable *backwards* — we hold 5 companies that
# stopped trading during 2006-2019 against 9,029 the Internet Archive says
# existed. It is entirely fixable *forwards*, and only by running this every day:
# step 1 records which tickers are still listed, so a company that disappears is
# stamped inactive on the day it disappears rather than silently vanishing from
# history. Miss a week and that week's delistings are lost permanently.
#
# Install (07:00 on weekdays, after the previous close is final):
#   crontab -e
#   0 7 * * 1-5 /home/stockpicker/stockbot2000/daily.sh >> /home/stockpicker/stockbot2000/logs/daily.log 2>&1
#
# Idempotent: every stage may be re-run on the same day without duplicating or
# corrupting anything, so a missed day is caught up by simply running it again.

set -uo pipefail
cd "$(dirname "$0")"
mkdir -p logs
PY="./venv/bin/python"

say() { echo "=== $(date '+%Y-%m-%d %H:%M:%S') : $*"; }
fail=0

# A failing stage must not abort the ones after it. Losing today's delisting
# record because Yahoo rate-limited the price pull would be the worst possible
# trade, and these stages are independent.
# Every stage is timed and recorded against its compute-priority tier, so the
# question "are we spending the majority of compute on search while the data
# problem is unresolved" has an answer rather than an opinion. Phase 6 s28.
run() {
    local label="$1"; shift
    say "$label"
    # Find the script being run rather than assuming its position. Taking
    # argument 2 blindly recorded an EMPTY stage name for anything invoked as
    # `python -c`, and a compute log full of blanks answers no question.
    local stage="unknown"
    local a
    for a in "$@"; do
        case "$a" in
            *.py|*.sh) stage="$(basename "$a")"; break ;;
        esac
    done
    local t0=$SECONDS
    local ok=1
    "$@"
    local rc=$?
    if [ $rc -eq 124 ] && [[ "$label" == *"min cap"* ]]; then
        # a time-capped research step (the options books) stopped at its cap: not a failure, no alert
        say "STOPPED at its time cap: $label (research only; continues tomorrow)"
    elif [ $rc -ne 0 ]; then
        say "FAILED: $label (continuing — later stages are independent)"
        fail=1
        ok=0
    fi
    local elapsed=$(( SECONDS - t0 ))
    # Best-effort: accounting must never be the reason a capture fails.
    $PY compute_priority.py --record "$stage" "$elapsed" >/dev/null 2>&1 || true
}

# Memory-capped launcher for heavy stages.
# The pipeline stage peaks ~4.3 GB and ran 20 min at budget 12 (2026-09-24).
# From a Claude session it must run in its own memory-capped scope, or an OOM
# takes the desktop with it. Under cron there is no user bus for systemd-run
# (Linger=no) — and a cron job is not in the desktop's scope — so it runs
# plain there rather than failing.
bounded() {
    if [ -z "${XDG_RUNTIME_DIR:-}" ] && [ -S "/run/user/$(id -u)/bus" ]; then
        export XDG_RUNTIME_DIR="/run/user/$(id -u)"
    fi
    if [ -S "${XDG_RUNTIME_DIR:-/nonexistent}/bus" ]; then
        ./run_bounded.sh "$@"
    else
        "$@"
    fi
}

say "Daily capture starting"

# 1. Point-in-time universe. THE survivorship-critical step: this is what stamps
#    a ticker inactive on the day it leaves the listing directory.
run "[1/10] Symbol directory — records listings and delistings" $PY universe.py --record

# 2. Prices. Incremental: tops up from the last stored bar per ticker.
run "[2/10] Price top-up" $PY backfill.py --top-up

# 3. Indicators for whatever bars arrived.
run "[3/10] Features" $PY build_features.py

# 4. Freshness is a gate, not a log line. The old pipeline reported SUCCESS
#    while a full session behind because its check compared the table to
#    itself. A stale run must fail here rather than produce scores nobody
#    knows are stale.
# Fundamentals are derived from filings, not from bars, so they were never
# part of the price top-up — and nothing else rebuilt them. They stopped on
# 2026-09-11 and sat eleven days stale while the pipeline reported success
# every morning, stalling both conviction paper funds and feeding every
# conviction screen in the daily book stale data. A 90-day window is enough
# to pick up newly filed reports and to repair a gap of a week or two;
# INSERT OR REPLACE makes re-running it a no-op on days with nothing new.
# New filings (owner 2026-09-29: nothing filed after 2026-06-30 had been loaded — the
# quarterly Financial Statement Data Sets lag up to three months and nothing fetched them).
# edgar_financials: yesterday's and today's 10-Q/10-K straight from EDGAR; sec_fundamentals
# --update: any newly published quarterly data set. Then the ticker repair, the first
# tradeable session per filing, and the derived metrics for recent filings.
run "[3a2/10] SEC quarterly data sets" $PY sec_fundamentals.py --update
run "[3a3/10] EDGAR 10-Q/10-K feed" bounded $PY edgar_financials.py --daily --days 7
run "[3a4/10] Filing ticker repair" $PY fix_ticker_map.py --run
run "[3a5/10] First tradeable session" $PY pit_facts.py --annotate
run "[3a6/10] Value metrics (recent filings)" bounded $PY value_metrics.py --build \
    --since "$(date -u -d '120 days ago' +%Y%m%d)"
# Year-over-year growth, trailing-year figures and yields per filing (filing_ratios.py), for the strategies that read fil_ columns.
run "[3a7/10] Filing ratios (recent filings)" bounded $PY filing_ratios.py --build \
    --since "$(date -u -d '120 days ago' +%F)"
run "[3b/10] Fundamental projection" $PY fundamental_features.py --build \
    --start "$(date -u -d '90 days ago' +%F)"
# Earnings surprise (sue_features.py): new 10-Q/10-K EPS -> daily_sue, point-in-time.
run "[3b2/10] Earnings surprise" $PY sue_features.py --build

# Market cap for liquid names the filings miss (GEN, NWSA were refused as
# "unknown" on the first LIVE session). Sourced and dated, never assumed; a
# name still unknown after this is still rejected by the risk engine.
run "[3c/10] Market-cap fallback" $PY market_caps.py --backfill

# Robinhood OAuth token, refreshed once a day BEFORE the trading window opens.
# The 09-24 token was never refreshed and died on 10-01, halting LIVE: refresh
# only ever happened inside an active trading session, so a token that expired
# between sessions stayed expired. --quiet keeps a no-op day (token still fresh,
# or sign-in never done) silent; a real failure is still printed and, because
# this must never block the capture, does not abort the pipeline.
run "[3c2/10] Robinhood token refresh" $PY robinhood_mcp.py --refresh --quiet || true

# Rates series for the Phase 6 §21 rate regimes (FRED, ^IRX fallback).
run "[3d/10] Rates series" $PY regimes.py --load-rates
# Beta, idiosyncratic vol and CAPM alpha (risk_metrics), sampled every 21 sessions:
# refreshed weekly on Mondays (capm_alpha family, quality screens).
if [ "$(date -u +%u)" = "1" ]; then run "[3d2/10] Risk metrics (weekly)" bounded $PY buffett.py --build-risk; fi
# FINRA daily short-sale volume (published each evening) for the short_interest family.
run "[3d3/10] Short volume" $PY short_volume.py --daily
# O-ins: SEC Form 4 insider transactions (the newest two quarterly files re-fetched).
run "[3d4/10] Insider transactions" $PY insider.py --daily
# ...and the days since the last quarterly file, straight from EDGAR (edgar_form4.py);
# the official quarterly rows replace these when their quarter is published.
run "[3d4b/10] Insider transactions (daily EDGAR)" $PY edgar_form4.py --daily --days 7
# O-pol: House members' periodic transaction reports (new filings this year and last).
run "[3d4c/10] Congressional trades" $PY congress_trades.py --daily
# Stage Q3: 1-minute bars for the same-day universe (free history is ~7 days deep).
run "[3d5/10] Minute bars" $PY minute_bars.py --collect

# Crypto tops up into its own table and refreshes listing status, so a pair
# that delists leaves a dated final observation rather than just stopping.
# Best-effort: a crypto outage must not fail the equity capture.
$PY crypto_data.py --load --interval 1h --max-bars 600 >/dev/null 2>&1 || true
$PY crypto_data.py --status >/dev/null 2>&1 || true
# Daily bars feed the Stage K trend funds and backtests (crypto_trend.py).
$PY crypto_data.py --load --interval 1d --max-bars 30 >/dev/null 2>&1 || true
# The crypto paper fund steps and marks after its data tops up, then the slate
# is built from the fund's fresh state (Phase 12 items 40 and 42). Stepping
# first matters: the slate's kill switch treats a fund not stepped today as an
# unreconciled book and halts.
$PY crypto_fund.py --step --mark >/dev/null 2>&1 || true
$PY crypto_orders.py --build >/dev/null 2>&1 || true
# Stage K4 trend funds: deterministic replay over 1d bars (weekend bars are
# replayed on Monday, so a weekday-only schedule loses nothing).
$PY crypto_trend_fund.py --step --mark >/dev/null 2>&1 || true

run "[4/10] Freshness gate" $PY freshness.py

# 4. Advance every open paper-trading run one day. This is the only measurement
#    in the project with no survivorship bias, and it accrues only in real time.
# Stage P: the analog forecaster. Mondays: rebuild the library (new outcomes are
# known) and re-score the last 60 days; every day: score today's stocks.
if [ "$(date -u +%u)" = "1" ]; then
    run "[3g/10] Analog library (weekly)" bounded $PY analog.py --build
    run "[3h/10] Analog scores (weekly)" bounded $PY analog.py --scores --start "$(date -u -d '60 days ago' +%F)"
fi
run "[3i/10] Analog scores (today)" bounded $PY analog.py --daily
# Stage S: the IC-weighted multi-signal composite (composite.py), after every input
# (fundamentals, SUE, short volume, analog) is current and before paper trading reads it.
run "[3j/10] Multi-signal composite" bounded $PY composite.py --update
# N9: the capital books must add up before anything sizes a trade.
# Stage AF (owner 2026-12-23): the market regime — FRED series (VIX, Baa spread, yield curve, claims, financial
# conditions), the reading for the last 90 days (look-backs read further), and the shadow sizes per live slot.
run "[4a/10] Market regime" $PY market_regime.py --load --build --start "$(date -u -d '90 days ago' +%F)" --shadow
# Stage AQ11: how many of our stocks rose, fell and made new highs or lows; the breadth fund rules read it.
run "[4a2/10] Market breadth" $PY market_breadth.py --build
# Stage AQ11: industry returns and the value gap; the newest 13D filings, spin-offs and splits; this year's futures positions (CFTC).
run "[4a3/10] Industry columns" $PY industry_cols.py --build
run "[4a4/10] Filing events (13D, spin-offs)" $PY event_cols.py --daily --days 7
# Stage AQ15: results, officer changes, late reports, share sales, tender offers and takeovers that our companies filed.
run "[4a4b/10] What companies told the SEC" $PY filing_events.py --daily --days 7
run "[4a5/10] Futures positions" $PY cot.py --load
# Stage AQ14: what closed-end funds own per share; the three discount rules read it.
run "[4a5b/10] Closed-end fund values" $PY fund_navs.py --daily
# Stage AQ16: who joins and who leaves the S&P 500, 400 and 600 and the Nasdaq-100 (Wikipedia); six rules of etf_rules.py read it.
run "[4a5c/10] Index members" $PY index_members.py --daily
# Stage AQ12: each stock's odds of a 20% rise and of a 20% fall in 20 sessions. The first run of a year trains that year's model.
run "[4a6/10] Big-run scores" bounded $PY run_model.py --score
# Stage AQ11: the neural networks on past returns score the same days. The first run of a year trains that year's networks.
run "[4a6b/10] Neural network scores" bounded $PY deep_model.py --score
# Stage AQ11: what the famous investors on the list hold, from their newest 13F filings.
run "[4a7/10] Famous investors (13F)" $PY guru_cols.py --daily --days 7
# The same for every large investor, from the SEC's quarterly data set; it downloads one only when the next is due (4 times a year).
run "[4a7b/10] Large investors (13F data sets)" bounded $PY inst_cols.py --daily
# How much the newest annual reports changed their wording.
run "[4a8/10] Annual report wording" $PY wording_cols.py --daily --days 7
run "[4b/10] Capital books" $PY books.py
run "[5/10] Paper trading step" $PY paper_trading.py --step
# Stage R (owner, 2026-09-27): public option prices for the newest sessions, then
# the option paper funds walk them (bought at the ask, sold at the bid).
# The options data and option paper books moved to the END of the run, time-capped (market review 2026-12-23 #1): the
# books are research only and their step had grown to 6-20 hours, holding the money stages behind it.
run "[5d/10] Kalman pair step" $PY kalman_pair.py --step

# 5. The daily book: best candidate from every system, sell signals on open
#    picks, and both recorded so the forward record builds itself.
run "[6/10] Daily book" $PY daily_picks.py --report --record

# 6. Where every fund stands. Runs from the database, because cron holds no
#    broker credentials — share counts come from the recorded fills, so the
#    Claude fund's cost basis is exact rather than assumed. Pass --live with a
#    broker snapshot to add the accounts this system does not manage.
# 6. Mark the bull/bear switching funds. Replays each curve from its start
#    date, so a missed day self-heals rather than leaving a hole.
run "[7/10] Pair funds" $PY pair_funds.py --step

# Money stages first (market review 2026-12-23 #1): the next-open restatement and the profit rotation run here, before
# the research, so the real-money slots are settled hours before the 13:00 UTC trader start whatever research costs.
# Addendum F G1: restate closed paper trades at next-open fills beside the originals (paper_trades_restated).
run "[9k0/10] Restate paper trades (next-open fills)" bounded $PY restate_paper.py
# Owner 2026-12-08: the nightly profit rotation (from 2026-12-24 by the honest record). Telegram on a change.
run "[9k8/10] Profit rotation" $PY profit_rotation.py --apply

run "[8/10] Fund report" $PY fund_report.py --live data/live.json

# 8. Back up what cannot be regenerated. Prices and features are re-fetchable;
#    the forward record is not — a paper fund that has run 14 days cannot be
#    made to have run 14 days by running anything. Last, so a backup failure
#    cannot suppress the morning slate.
# 9. Regenerate the integrity report from the live database. Its job is to be
#    harder on the project than the project would be on itself, and a report
#    that is regenerated daily cannot quietly drift from what the system
#    actually contains.
# The league. Migration is idempotent and re-registers nothing, so running it
# daily is how a newly opened fund joins without anyone remembering to add it.
# All three are best-effort: a scoreboard that did not update tonight costs
# nothing, and blocking the price capture over it would lose that day's
# delistings permanently.
$PY migrate_league.py --run >/dev/null 2>&1 || true
$PY scoreboard.py --snapshot >/dev/null 2>&1 || true
$PY degradation.py --record >/dev/null 2>&1 || true

run "[9/10] Research integrity" $PY research_integrity.py
$PY multiple_testing.py --snapshot --note "daily" >/dev/null 2>&1 || true

# A small nightly increment to the random-strategy control. Deliberately not a
# big one-off run: the table is append-only and a distribution built from 25 a
# night over months is a better calibration than one built from 300 once. Never
# fatal — a calibration that failed to grow tonight costs nothing, and blocking
# the price capture over it would cost a day of delistings permanently.
$PY random_control.py --run 25 >/dev/null 2>&1 || true

# --- the research loop (Phase 11 item 35) -------------------------------
# Each of these reports; none of them acts. stop_conditions can say DO NOT
# SEARCH, which is a legitimate output and is why it runs before anything
# that would search.
$PY stop_conditions.py > data/stop_conditions.txt 2>/dev/null || true
$PY compute_priority.py > data/compute_spend.txt 2>/dev/null || true
# The Value Fund (Phase 9 item 30). Marked every morning so its forward record
# accrues; reviewed only when a quarterly review is due — --if-due is what
# stops a long-horizon fund from rebalancing daily.
$PY value_fund.py --review --if-due --apply --mark >/dev/null 2>&1 || true

# Authoritative P&L (Phase 13 H2). Runs after every fund has stepped. Exit 1
# means an ACCOUNTING_PROBLEM: a difference with no identified cause.
run "[9b/10] Accounting" $PY accounting.py --restate --snapshot data/accounting.json

# --- the Strategy Factory (Phase 13 H3-H14) ------------------------------
# Backtests admit a strategy to PAPER and to the list of possible real-money strategies (contenders.py).
run "[9c/10] Research library sync" $PY library_bridge.py --sync
# O10: import JKP published factors as knowledge entries (seed library).
run "[9c1/10] Knowledge Library: JKP factors" $PY knowledge_library.py --import published_factors
# Stage O rev 2: assign lineage to already-translated strategies, register
# reproductions and (after a passed reproduction) its declared variants, record
# provenance and the multiple-testing ledger. The stages below test what it registers.
run "[9c2/10] Knowledge Factory cycle" bounded $PY knowledge_factory.py --cycle --extract 0
# New strategies (DeepSeek translation, templates, the test queue, the pipeline, combinations, the evolutionary search) are
# research_loop.py's work, outside this job (Stage AQ7). The stages below keep every strategy's evidence current.
# Every Lab validation survivor gets a paper fund too (lab_survivors.py, owner
# 2026-09-27); idempotent, so a new survivor is enrolled the morning after.
run "[9d3/10] Paper-track Lab survivors" $PY lab_survivors.py
# Owner, 2026-09-24: backtests include the synthetic dead companies. Every
# ranked strategy is re-run with them (as_is) and with every death a total loss
# (zero); ranking.py scores on as_is. Resumable: only new strategies or a new
# synthetic build are computed.
run "[9f2/10] Survivorship backtests" bounded $PY survivorship_backtest.py --run
# The unseen window (2023 -> today): one look per strategy version that has passed
# validation; the ranking gates and scores on it (holdout.py).
run "[9f3/10] Unseen-window test" bounded $PY holdout.py --run
# Bull-market checks (recorded, never a gate): unseen window vs random entry; trades
# entered in the 2008 / 2011 / 2018 / 2020 / 2022 falls vs random entry (market_checks.py).
run "[9f4/10] Bull-market checks" bounded $PY market_checks.py --run
# Correlations between the top candidates and the holders (2023 -> today, weekly), read by
# the slot reassessment below so the five slots are different bets (strategy_diversity.py).
run "[9f5/10] Strategy correlations" bounded $PY strategy_diversity.py --run --top 40
run "[9g/10] League standings" $PY leagues.py --standings --record
run "[9h/10] Factory report" $PY factory_report.py
# Addendum A §26 / I10: the formal five-slot reassessment, once per trading
# day, after every strategy's evidence is updated. SIMULATION: it records
# assignments and releases; the intraday trader (services.sh) acts on them.
run "[9i/10] Slot reassessment" $PY slots.py --apply --mode SIMULATION --leaderboard
# N3/N4: record the day's ranking so leaderboard movement and rank history exist.
run "[9i2/10] Ranking snapshot" bounded $PY journal.py --snapshot
# Addendum D §12 (N5): HEALTHY / WATCH / DEGRADING / FAILED per strategy from its
# paper record; appended only when a state changes. Observability — nothing trades on it.
run "[9j/10] Strategy health" $PY strategy_health.py --run
# [9k0] restatement: moved up, after the pair funds.

# Stage T: the strategy funnel, failure reasons and near misses (data/funnel.txt).
run "[9k/10] Strategy funnel" bounded $PY funnel.py
# Addendum F C1: the SHADOW capital-eligibility gate (capital_gate.py). Reads the slots and the paper record,
# writes capital_gate_shadow and reports/capital_gate_<date>.md. Nothing trades on it.
run "[9k1/10] Capital gate (shadow)" bounded $PY capital_gate.py
# Stage AD6: the evidence-gated allocator in SHADOW (allocator.py): what a skeptical, evidence-weighted choice would
# hold against what does, appended to allocator_shadow. After [9k0] so it reads today's restated record. Places nothing.
run "[9k2/10] Allocator (shadow)" bounded $PY allocator.py --record
# Stage AD9: the live account trade by trade, money by exit and by strategy (reports/live_attribution_<date>.md).
run "[9k3/10] Live attribution" $PY live_attribution.py --write
# Stage AD7.4: the live Runners' logged signals against the pre-registered decision rule (INTERIM until the sample).
run "[9k4/10] Runner signals (prospective)" bounded $PY intraday_replay.py --prospective --write
# Stage AD4 follow-up: the live classifier as a market-timing dial, SHADOW (pre-registered market_timing_dial_shadow_v1).
run "[9k5/10] Timing dial (shadow)" bounded $PY timing_shadow.py --log
# Stage AD5: dated shadow forecasts from the frozen per-horizon models (prediction_log). Nothing trades on them.
run "[9k6/10] Forecasts (shadow)" bounded $PY predict_service.py --score
# Stage AD1.3: the slot ledger against Robinhood's own realised P&L by day and its account value (read-only broker calls).
run "[9k7/10] Ledger check" $PY ledger_check.py --write
# [9k8] profit rotation: moved up, after the restatement.
# Stage AG3/AG4: test the strategies the stress battery has not seen (the rotation needs a PASS to let one in, so a new
# one waits a night) and record its verdict beside tonight's slot decisions. About six minutes with something to test.
run "[9k9/10] Stress gate" bounded timeout 45m $PY stress_gate.py
# Owner 2026-12-24: the published shortlist, frozen 2026-12-25. Tonight's paper record of each. Shadow: it changes no slot.
run "[9k10/10] Shortlist (shadow)" bounded $PY shortlist.py
# Stage AL (owner 2026-12-25): holders and battery passes not measured yet, at most 6 a night. Shadow: it changes no slot.
run "[9k11/10] Second market (shadow)" bounded timeout 60m $PY second_market.py
# The pre-LIVE acceptance checklist, daily. Informational: it exits 1 until
# every item passes (including a SHADOW track record), which is not a failure
# of the capture, so it is not run through run().
$PY acceptance.py --no-suite > data/acceptance.txt 2>&1 || true

$PY build_dashboard.py >/dev/null 2>&1 || true

# --push (team review 2026-12-16, P1.9): commit the backup files only and push them, so they leave this machine every
# night; a push that fails alerts and fails the stage. The last push by hand had been 12-07.
run "[10/10] Backup" $PY backup.py --push

# Research last, time-capped (market review 2026-12-23 #1): option chains (20 minutes) and the option paper books (one
# hour). Stage R: public option prices for the newest sessions, then the paper books walk them (ask in, bid out).
run "[11/11] Options data (research, 20 min cap)" timeout 20m $PY options_data.py --daily
run "[11b/11] Options paper (research, 60 min cap)" bounded timeout 60m $PY options_lab.py --step

# 6. Tell someone. A report nobody reads is worth the same as no report, and
#    a FAILURE nobody hears about is how this project lost eight days of price
#    data and three hours of a stalled search without noticing.
#    Retired 2026-12-07 (owner approved the audit's list): the manual-order slate (orders.py --build +
#    notify.py --slate) and the fund-standings message. Orders have been placed by the slot trader since 2026-09-24,
#    so the slate told the owner to place September's trades by hand every night. A good night sends nothing
#    (the P&L reports are pnl_report.py, from cron); a failure sends one line.
if [ "$fail" -eq 0 ]; then
    say "Daily capture complete"
else
    say "Daily capture finished WITH FAILURES — see above"
    $PY notify.py --problem nightly "The nightly data run failed. Details are in logs/daily.log on the server." >/dev/null 2>&1 || true
fi
exit $fail

