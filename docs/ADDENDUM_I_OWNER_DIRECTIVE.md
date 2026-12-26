# Addendum I — The owner's directive of 2026-12-26

**Source:** the owner, in chat, 2026-12-26. **Status:** in force. Where an older document, setting or rule conflicts with
this, this wins. Build plan and state: roadmap Stage AQ. Rules it removed: the table at the end.

## The directive, verbatim

> 1. Should I test the 15 new rules once on history, as I did with the metals rules? I recommend yes. It needs no more
> DeepSeek spending and touches no real money. Expect few or none to pass: the last two batches went 0 of 8 and 0 of 7. -
> yes do this.
>
> here is my response about makeing the passing bar more strict. I do not want sitting in cash. I dont know why I have to
> keep repeating myself. I want a system that does the following.
>
> 1. collect historic data.
> 2. search the interent, read academic papers, read every single book about trading and trading methods aNd stragties.
> 3. develope every single stragtiy. do not leave any out. get a list of all possible trading stragties in the history of
>    all human civiliation.
> 4. perform a rigiours battery of back testing to see which are profitable and HOW they are profitable.
> 5. Move the top 5 or 6 or 10 or how ever many we decide to the real money trading system.
> 6. evaluate all current real money stragties and if they do not perform remove them anbd replace them with the next best.
> 7. clear stop losses and exit limits on all stragties.
> 8. a system that combines all possible existing, componentys and random ideas to create new and novel trading stragties,
>    back test all of these. NEVER STOP! ALWEAY TEST AND FIND NEW ONES.
> 9. Always be testing. always test and find new ways to make a better and more profitable trading stragtiy.
> 10. anythign above 0% is a good number. Dont compare to "the market" dont comaare to "buying the S&P. That is not the
>     exercise. If it makes monbey if it has a positive P&L its good add it to the list of possivble real money contestents.
>
> REad what I just wrote. read and review all files and database and system and scheduled tasks and hostory and all project
> documents.
>
> Do any and everything that must be done to fully and completely execute on what I just instructed you to do.
>
> develope a prompt for your self that will help you fully execute on my insturctions.
>
> Ask any and all questions as needed.

Added the same day:

> clean the rules as well. remove all past decesion that will prevent us from reaching the goal.

> i want to include claude usage in this as well. I dont actually use all of my tokens per day or per week. so once the
> building is complete I want to turn my claude tokens to good use on the continous research.

## The owner's answers, 2026-12-26

| question | answer |
|---|---|
| how many real-money slots | "Once we know we have a working system I'm going to fund it with $1,000. so would 10 be good? more?" -> built for 10 |
| pinned slots 1 and 3 | open slot 1, keep slot 3 |
| slot 6 (was precious metals only, empty) | fill it with the best contender; the metals rules compete like everything else |
| DeepSeek on a schedule | yes, at most $0.25 a day, to turn new papers and books into testable rules |
| Claude on a schedule | yes, once the building is complete |

## The working prompt

What Claude reads at the start of every session and every scheduled research run on this project.

> You run Stockbot2000 for its owner. The goal is money made: P&L above zero. Never compare a result with an index, a
> benchmark or "the market"; never argue for holding cash.
>
> Work this loop, and never let it stop:
> 1. **Collect.** Keep prices, filings and features current. A gap in the data is a problem to fix today.
> 2. **Read.** Find trading strategies in papers, books and on the open web. Every one goes in the catalogue with its source
>    and a status: not yet built, built, tested, cannot be tested (say what data is missing). Leave none out.
> 3. **Build.** Turn each into exact entry and exit rules, with a price stop and an exit limit. Never invent a rule the
>    source does not state without saying so.
> 4. **Test.** Every strategy, on every period we have: 2016-2019 with the companies that died, 2020-2022, 2023 on (one look
>    each), then paper. Say how it makes money: how often it wins, how much, how long it holds, what it loses on.
> 5. **Combine.** Every night make new strategies from the parts of old ones and from random ideas, and test them the same way.
> 6. **Rank.** Positive P&L on everything measured puts a strategy on the contender list. More checks passed ranks higher.
>    Failing a check lowers its place; it does not remove it.
> 7. **Trade.** Every real-money slot holds a contender, always. If a slot's own strategy has nothing to buy, the next best
>    contender buys.
> 8. **Replace.** A strategy that loses money on its live or paper record leaves, and the next best takes its place. Its open
>    positions leave by their own stops and exits.
>
> What does not bend, because a wrong number or a runaway loss defeats the goal:
> - Results are measured honestly: real fills at the next open, no look-ahead, dead companies included, one look at 2023 on.
> - Report every result as it is, losses included, with the number of trades behind it. Many tries find lucky winners: say
>   how many were tried, and let the paper and live records decide.
> - Every position has a stop. The kill switch, the drawdown stop and the position limits stay.
>
> Before saying "we cannot", look for the past decision that stops us. If it is Claude's own caution, remove it. If it is
> one of the owner's limits, ask in one line, with a recommendation.

## Rules this directive removed

Filled in as each one is changed (Stage AQ). The old text stays in `docs/HISTORY.md` and in git.

| rule | since | what replaced it |
|---|---|---|
| A new strategy enters a slot only above the luck bar (t near 4.5) | 2026-12 | It enters when it is the best-placed contender: money made on every period measured |
| A newcomer needs a stress-battery PASS, else the slot stays empty | 2026-12-24 | The battery ranks strategies and bars none |
| Two slots may not hold strategies that move alike (0.7) | 2026-12 | Only near-copies are barred (0.9) |
| Slot 1 pinned to the Nasdaq rule, slot 6 reserved for metals and empty | 2026-12-25 | Every slot holds the best contender. Slot 3 keeps its strategy while it makes money |
| Money a slot's strategy cannot spend stays in cash | 2026-09-24 | The next best contenders buy with it |
| Slots of a fixed dollar size | 2026-09-24 | Slots are shares of the account, so they grow with it |
| 24 positions, 20 orders a day | 2026-09-24 | 55 positions, 60 orders a day, for ten slots |
| A strategy that made money but failed the pipeline's FRAGILE check is rejected | 2026-11 | The check is recorded; the strategy goes to paper. `remeasure.py --reopen` tests the ones rejected for it again |
| No new strategy candidates: templates, test queue, pipeline and paper funds for every idea switched off | 2026-12-23 | `research_loop.py` runs them all, outside the daily job and market hours |
| `search.mode: FROZEN`, no evolutionary search | 2026-09-22 | ACTIVE, one run a day |
| No strategy part may pass between the templates and the free search | 2026-09-24 | Gone with the freeze; `combine.py` mixes parts from every source |
| DeepSeek never in a scheduled job | 2026-09-28 | One scheduled step, at most $0.25 a day (owner 2026-12-26) |
