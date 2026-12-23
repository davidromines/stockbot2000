#!/usr/bin/env bash
# Always-on services (Addendum A §19, §27; build step I11).
#
# Research and trading are separate processes on separate schedules, so a slow
# backtest never delays a stop and trading never waits for research (B9):
#
#   07:00 UTC weekdays   daily.sh      data, features, paper funds, accounting,
#                                      the Strategy Factory, slot reassessment
#   every 5 min, 13:00-20:59 UTC weekdays
#                        slot_trader.py --auto  entry pass once per session,
#                                      then the stop monitor; intraday SHADOW scan
#   every 15 min         lab_watchdog.sh (existing)
#   every minute         the Control Center (monitor.py --serve, port 8787,
#                                      localhost only): started if not running,
#                                      so it survives reboots and crashes
#
# The trader runs in SIMULATION. Its hours cover the US session in both EDT
# and EST (the VM clock is UTC and does not observe DST); outside the regular
# session slot_trader exits at once, so the extra polls cost nothing.
#
#   ./services.sh --install   add the trader and Control Center lines to the crontab (idempotent)
#   ./services.sh --status    show the project's cron lines
#   ./services.sh --remove    remove the trader line
set -uo pipefail
cd "$(dirname "$0")"
DIR="$(pwd)"
# Team review 2026-12-16 (P1.3): each trader line holds its own lock, so a run that is still going (an entry pass can take
# ~90 s and stall longer on Robinhood) is never joined by a second one spending the same slot's budget. A skipped run is
# logged (flock exit 75).
trader_line() {  # minute spec, mode, log file
  echo "$1 13-20 * * 1-5 cd $DIR && flock -n -E 75 /tmp/stockbot2000_trader_$2.lock ./venv/bin/python slot_trader.py --auto --mode $2 >> $DIR/logs/$3 2>&1; [ \$? -ne 75 ] || echo \"\$(date -u) skipped: the previous $2 run still holds its lock\" >> $DIR/logs/$3"
}
LINE="$(trader_line '*/5' SIMULATION slot_trader.log)"
# SHADOW beside it: the same decisions and risk checks, nothing placed. Its
# record is acceptance.py item 26 — LIVE should not be armed without it.
LINE_SHADOW="$(trader_line '2-59/5' SHADOW slot_trader_shadow.log)"
# LIVE: the real Robinhood Agentic account. Harmless until armed — it refuses
# unless config/risk.yaml says execution_mode: LIVE and names the account, and
# it halts (and alerts) if the Robinhood sign-in has expired.
LINE_LIVE="$(trader_line '4-59/5' LIVE slot_trader_live.log)"
# Control Center (Addendum D, N1). flock makes the per-minute line a no-op while
# the server runs; if it dies, the next minute restarts it. Read-only page.
LINE_CC="* * * * * cd $DIR && flock -n /tmp/stockbot2000_control_center.lock ./venv/bin/python monitor.py --serve --port 8787 >> $DIR/logs/control_center.log 2>&1"
# Stage K1: Robinhood crypto bid/ask every hour, every day (read-only quotes),
# so backtests charge the measured spread rather than one snapshot.
LINE_SPREAD="17 * * * * cd $DIR && ./venv/bin/python crypto_costs.py --log >> $DIR/logs/crypto_spreads.log 2>&1"
# Stage K6: crypto slots, every hour, every day (crypto trades 24/7; the stop
# also rests at the broker). Exits at once unless allow_crypto is true or a
# crypto slot position is open.
LINE_CRYPTO="41 * * * * cd $DIR && ./venv/bin/python crypto_slot_trader.py --auto --mode LIVE >> $DIR/logs/crypto_slot_trader.log 2>&1"
# Addendum D §16 (N10): the end-of-day report to the owner's alert channels, after the close.
# 2026-10-21 (owner "ok go" on the image report): the text report still runs and writes its file and log; the phone
# gets the one-page image instead (daily_snapshot.py, evidence lines in its caption).
LINE_EOD="10 21 * * 1-5 cd $DIR && ./venv/bin/python eod_report.py --mode LIVE >> $DIR/logs/eod_report.log 2>&1"
LINE_SNAPSHOT="12 21 * * 1-5 cd $DIR && ./venv/bin/python daily_snapshot.py --mode LIVE --send >> $DIR/logs/daily_snapshot.log 2>&1"
# Owner-only Telegram commands (telegram_bot.py): a 55 s long-poll pass every minute,
# flock so only one runs. Read-only status plus a confirmed /kill and /resume.
LINE_TG="* * * * * cd $DIR && flock -n /tmp/stockbot2000_telegram.lock ./venv/bin/python telegram_bot.py --poll --seconds 55 >> $DIR/logs/telegram_bot.log 2>&1"
# The strategy backlog (Knowledge Factory reproductions, templates, recycles) tested overnight:
# the daily job's budget of 12 would take months to clear ~900 queued ideas. 22:30 UTC every
# night, hard-stopped after 7 hours (before the 07:00 daily job), one at a time (flock), and
# skipped when another pipeline run is already going (two would need ~9 GB).
# Weekly research digest to Telegram (digest.py): Sundays 17:00 UTC = 10 AM Pacific.
LINE_DIGEST="0 17 * * 0 cd $DIR && ./venv/bin/python digest.py --send >> $DIR/logs/digest.log 2>&1"
LINE_NIGHT="30 22 * * * cd $DIR && ! pgrep -f '[f]actory_pipeline.py --run' >/dev/null && flock -n /tmp/stockbot2000_night.lock timeout 7h ./venv/bin/python factory_pipeline.py --run --budget 70 >> $DIR/logs/factory_night.log 2>&1"
# Addendum G: the Intraday Momentum Runner service (intraday_runner.py). Started at 13:20 and 14:20 UTC on weekdays so it
# covers the New York session in both EDT and EST; flock keeps one instance, and the process ends itself at 16:05 New York
# time. It does nothing unless config.yaml intraday.stage is SHADOW or LIVE (LIVE also needs risk.yaml allow_intraday: true).
# Every 10 minutes in market hours (was 13:20 and 14:20 UTC only): the lock makes it a no-op while the service runs, and
# after a crash or a VM restart mid-session it is back within 10 minutes (it recovers open positions and exits by itself
# at 16:05 ET). On 12-04 the VM stopped at 15:46 UTC; a restart that day would have left the Runners off until Monday.
LINE_INTRADAY="*/10 13-20 * * 1-5 cd $DIR && flock -n /tmp/stockbot2000_intraday.lock ./venv/bin/python intraday_runner.py --serve >> $DIR/logs/intraday_runner.log 2>&1"
LINE_INTRADAY_OLD="20 13,14 * * 1-5 cd $DIR && flock -n /tmp/stockbot2000_intraday.lock ./venv/bin/python intraday_runner.py --serve >> $DIR/logs/intraday_runner.log 2>&1"
LINE_OUTAGE="* * * * * cd $DIR && ./venv/bin/python outage_check.py >> $DIR/logs/outage_check.log 2>&1"
# Owner 2026-12-08: the real-money report on the pinned strategies after Friday's close (16:20 ET in winter).
LINE_LABREPORT="20 21 * * 5 cd $DIR && ./venv/bin/python lab_live_report.py --send >> $DIR/logs/lab_live_report.log 2>&1"
# Code review 2026-12-10: rotate any log over 20 MB (3 compressed copies kept), before the 07:00 daily job.
LINE_LOGROTATE="30 6 * * * cd $DIR && /usr/sbin/logrotate -s $DIR/logs/.logrotate.state $DIR/ops/logrotate.conf >> $DIR/logs/logrotate.log 2>&1"
TAG="slot_trader.py --auto"
TAG_CC="monitor.py --serve"
case "${1:---status}" in
  --install)
    # replaced schedules are removed first, so an old line never runs beside its successor
    crontab -l 2>/dev/null | grep -qF "$LINE_INTRADAY_OLD" && \
      crontab -l 2>/dev/null | grep -vF "$LINE_INTRADAY_OLD" | crontab - && echo "removed old: ${LINE_INTRADAY_OLD:0:40}..."
    # a trader line without its lock (before 2026-12-17) is removed, then the loop below adds the locked one
    for M in SIMULATION SHADOW LIVE; do
      if crontab -l 2>/dev/null | grep -F "python slot_trader.py --auto --mode $M " | grep -qvF "flock"; then
        crontab -l 2>/dev/null | grep -vF "python slot_trader.py --auto --mode $M " | crontab - && echo "removed old $M trader line"
      fi
    done
    # the night factory pipeline is retired (market review 2026-12-23 #8: no new candidates); remove an installed line
    if crontab -l 2>/dev/null | grep -qF "factory_pipeline.py --run --budget 70"; then
      crontab -l 2>/dev/null | grep -vF "factory_pipeline.py --run --budget 70" | crontab - && echo "removed the night pipeline line"
    fi
    for L in "$LINE" "$LINE_SHADOW" "$LINE_LIVE" "$LINE_CC" "$LINE_SPREAD" "$LINE_CRYPTO" "$LINE_EOD" "$LINE_SNAPSHOT" "$LINE_TG" "$LINE_DIGEST" "$LINE_INTRADAY" "$LINE_OUTAGE" "$LINE_LABREPORT" "$LINE_LOGROTATE"; do
      if crontab -l 2>/dev/null | grep -qF "$L"; then echo "already installed: ${L:0:60}..."; else
        (crontab -l 2>/dev/null; echo "$L") | crontab - && echo "installed: $L"; fi
    done ;;
  --remove)
    crontab -l 2>/dev/null | grep -vF "$TAG" | grep -vF "$TAG_CC" | crontab - && echo "removed" ;;
  *)
    crontab -l 2>/dev/null | grep -E "stockbot2000" ;;
esac
