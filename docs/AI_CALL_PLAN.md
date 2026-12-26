# Five-part score, and Claude's one-word call — plan (Stage AR)

Owner, 2026-12-26: "Add this to the project plan", then the full text of the post: "This is related add it to the same project item"
(X, @LintonWorm, `docs/IDEAS_LOG.md` #30). **Rules fixed 2026-12-26, before any run.**

## What the post describes, and what we do with it

| the post | here |
|---|---|
| every candle as exact numbers: size, wicks, trend, volume, key levels | same, from our own daily prices |
| LONG and SHORT scored 0 to 100 on trend, momentum, strength, volume and the shorter time frame | AR1, long only (the account cannot short) |
| a setup only when a score passes 70 on a closed candle | same: judged on the finished day, bought at the next open |
| Claude reads the last 30 candles and the bigger trend, answers LONG, SHORT or WAIT | AR2: BUY or WAIT |
| entry, stop, targets, size, and why the trade could fail | AR2 keeps the reason and the failure case; stop and size stay with our own rules |
| paper trade first, then small | same: paper only until the record says otherwise |
| the indicator code, a paid TradingView plan, a public webhook into the machine running Claude | not used. The code is not published yet, TradingView bars AI agents from its scripts, and this machine holds the broker sign-in |

The post gives no results, no formulas and no weights.

## AR1: the score as a rule

Twenty points a part, so 70 or more means at least four of the five.

| part | true when (daily bar) |
|---|---|
| trend | close above its 50-day average, and that average above the 200-day |
| momentum | MACD histogram above 0 |
| strength | ADX above 25 |
| volume | volume above 1.5 times its average |
| shorter time frame | fast stochastic above slow (daily stand-in: we hold no intraday history for the whole market) |

Two versions, each held up to 10 or 20 days: four of five, and all five. Stop 2.5x ATR, sold when the close falls below the 50-day average.
They enter through `strategy_factory.py`, so they take the same tests as every other strategy: 2016-2019, 2020-2022, dead companies, one look
at 2023 on, paper.

## AR2: Claude's call

- **When:** once each trading day, after the nightly run, inside the AQ10 Claude job (the owner's unused tokens).
- **Sees:** for each buy the ten slots propose: 30 daily bars as numbers (open, high, low, close, volume, body, both wicks), the five parts above,
  distance to the 52-week high and low, the 50- and 200-day trend.
- **Answers:** BUY or WAIT, one line why, one line how it could fail. Stored with the date before the open, never edited.
- **Judged:** the average result of the BUY calls less that of the WAIT calls, on trades already closed. First look at 100 closed trades.
  Forward only: Claude has read about the past, so a backtest would flatter it.
- **Changes no order.** Whether it may block a buy is the owner's decision, with that number in hand. A WAIT would pass the money to the next
  contender, never to cash.

Built 2026-12-26: `ai_calls.py` (`--cases`, `--record FILE`, `--report`), tables `ai_cases` and `ai_calls`, up to 4 names a slot and 25 a day
(`config.yaml: ai_calls`). The case does not say which strategy asks. The result of a call is the paper trade the same strategy decided that day.
