# Notifications rebuild (Stage AH)

Owner, 2026-12-24: remove every current notification and replace them with new ones: a daily P&L report and a weekly
P&L report. "I want to simplify, focus on p&l." Existing code may be reused, but the messages are new.
**Status: built 2026-12-24**, after the owner took the recommended answer to all three questions below.

## The two new messages

Real numbers from 2026-12-24. All of it is the real account.

**Daily**, the morning after each trading day:

```
DAILY P&L

🟢 Thu Dec 24: +$0.41

🔴 Since Sep 24: -$10.93

Positions (since bought)
🟢 COIN +$0.22
🟢 MCHP +$0.19
🟢 HPE +$0.16
🟢 AAPL +$0.07
🟢 FAF +$0.02
🔴 DDOG -$0.12
```

**Weekly**, Saturday morning:

```
WEEKLY P&L

🟢 Dec 21 - Dec 24: +$0.61

🔴 Since Sep 24: -$10.93

Positions (this week)
🟢 COIN +$0.22
🟢 MCHP +$0.19
🟢 HPE +$0.16
🟢 AAPL +$0.03
🟢 FAF +$0.02
🔴 DDOG -$0.12
```

How each number is made:

| line | source |
|---|---|
| day / week | last account value of the period minus last account value of the period before (`live_equity`) |
| since Sep 24 | latest account value minus $87.71, the value when live trading started |
| each position | `live_pnl.compute` since bought; `slot_marks` for the change over a day or a week |

- Position lines do not add up to the day's number: stocks sold that day are in the total but not in the list.
- A deposit or withdrawal must not count as profit. There has been none so far (the +$2.51 overnight on 09-24/25 matches
  +$2.46 of closed trades). Cash that moves without a matching trade is taken out of the P&L and shown on its own line.
- No message on a market holiday. If a trading day has no account reading, the message says so instead of staying silent.

## What happens to every current message

| today | new system |
|---|---|
| Daily image report (`daily_snapshot.py`) | removed; replaced by the daily P&L |
| End-of-day text report (`eod_report.py`, written to a file only) | removed; phone `/report` shows the daily P&L |
| Friday real-money report (`lab_live_report.py`) | removed; replaced by the weekly P&L |
| Sunday research digest (`digest.py`) | removed |
| Every live buy and sell, about 7 a day | log only |
| Drawdown notices, 22 in December | log only |
| "No new buys today", "shares no slot bought", split handled | log only |
| Nightly slot changes (`profit_rotation.py`) | log only |
| Intraday Runner events, crypto fills, options halted | log only |
| Backup not pushed, search down, library entries waiting | log only |
| **Trading halted, kill switch** | PROBLEM message; live runs halted by a fault are reported from the second in a row |
| **Robinhood sign-in failed** | PROBLEM message, at once |
| **Nightly run failed, server was offline** | PROBLEM message |
| Phone commands (`/status`, `/positions`, `/kill` ...) | kept: they answer the owner, they never message first |

"Log only" means `logs/events.log`, which the Control Center can show. Nothing is lost, it stops reaching the phone.

## Questions for the owner — answered 2026-12-24

Problem messages: yes, one line. Position lines in the daily: since bought. Send time: 6 AM Pacific the next day.

1. **Problem messages.** Recommended: keep one kind, one line, at most once a day per problem, only when trading has stopped
   or the owner has to act. Example: `PROBLEM: Robinhood sign-in expired. Trading is stopped until you sign in.` On 10-01 the
   sign-in expired and trading stayed halted until 10-05 with five positions unwatched; a P&L report alone would not say why.
2. **Position lines in the daily.** Since bought (recommended), or that day only, or both.
3. **Send time.** 6:00 AM Pacific the next morning (recommended, "yesterday's P&L"), or right after the close.

## Build

| step | what | touches live trading? |
|---:|---|---|
| 1 | `pnl_report.py`: `build` / `render` / `--daily` / `--weekly` / `--send`; one entry per report in `data/notify_sent.json` so nothing goes out twice, and a failed send is retried | no |
| 2 | `notify.py` rewritten: `send` (the two reports), `problem` (question 1), and the old `notify()` call becomes log only, so most senders go quiet with no edit | shared by the live trader |
| 3 | Halt, kill switch, sign-in, nightly failure and outage call `problem` | yes: a few lines in `slot_trader.py`, `execution.py` |
| 4 | Remove `daily_snapshot.py`, `eod_report.py`, `digest.py`, `lab_live_report.py` and their tests; move what `profit_report.py` and `telegram_bot.py` still use | no |
| 5 | `services.sh`: drop the four old cron lines, add one new one (`pnl_report.py --due`; it reads the Pacific clock, so 6 AM holds across the clock change) | no |
| 6 | Tests: P&L maths, deposits, holidays, no double send, every old message stays off the phone, each problem sent once | no |
| 7 | Docs, then one test message of each kind to the owner's phone | no |

Steps 2-3 are built in a separate worktree and merged while the market is closed. The next open is Monday 2026-12-28,
6:30 AM Pacific. Undo: revert the merge and run `./services.sh --install`.
