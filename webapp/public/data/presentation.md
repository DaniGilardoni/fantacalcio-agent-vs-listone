# Presentation: one slide per section

> Short text for each slide of the results page (`webapp/`), told as a match: the agent's squad against the listone's, with the real season as referee. The full evidence stays in `observations.md`, `common/plan.md` and the round-1 reports (the page's appendix). Sections whose heading starts with "Round 1" feed the appendix.

## The frame

AI agents now do analysis work on their own. I put one to work on my Fantacalcio auction, to find weak spots in the prices.

- **I write the plan:** the question, the rules, how it will be judged
- **The agent works:** studies past seasons and values every player; my code buys its squad
- **The real season judges:** its squad against one bought on price alone

## The harness

The model alone only writes text. OpenCode, the harness around it, lets it act.

- context: OpenCode's system prompt, my rules (AGENTS.md), the task, earlier results
- model: DeepSeek decides the next step
- tools: Lists files, runs Python, writes files
- plan: Plan proposes, Build acts
- sandbox: A copy of its folder only, no web

## The question

Does the agent's squad score more real points than one bought on the listone price alone?

- X: a 25-player auction squad
- Y: me, a Fantacalcio manager
- Z: the agent's value for every player

## The data

Six seasons of official fantacalcio.it data: price, last season's statistics, fantasy points. Players are anonymous codes.

## Line-ups

### The agent
- Learns from past seasons, **never sees the one it predicts**
- Values every player on the listone
- One fresh session per season

### The listone
- The price alone
- "Expensive means better"
- Fitted on the same past seasons

## The rules

- **Same budget.** 500 credits; 3 P, 8 D, 8 C, 6 A at listone prices.
- **Same buyer.** One program buys the squad with the most predicted points.
- **Score: real points.** Win 2 of 3 seasons and the total, by more than luck.

## Three matches

## The decision

Two random squads usually differ by 713 points over three seasons: a smaller lead is luck. A tighter check, reshuffling only the 74 players the two squads do not share, agrees: +346 is within luck (p = 0.51).

## Where the points came from

Half of each squad is the same players. The agent's lead is in **midfield**, every season, but tested it is not more than luck once four roles are compared (p = 0.037, bar 0.0125), and part of it is extra credits spent there. A hint, not a finding.

## Player by player

Per player, the agent is slightly but really closer to the real points than the price alone: 2.1 points on an error of about 56 (p = 0.0002). Real, but under 4%: too small to show in three seasons of squads, which could only detect an edge of about 11%.

## How the agent played

### 2023/24
- One ridge regression, all past seasons
- Tested by building past squads
- 26 calls, 4 minutes

### 2024/25
- A model per role, recent seasons weighted more
- Tested by building past squads
- 30 calls, 4 minutes

### 2025/26
- One ridge regression, last three seasons
- Tested on prediction error only
- 36 calls, 6 minutes

## VAR check

- ok: Every player valued once: 357 / 349 / 362
- ok: Its code, run again, gives identical predictions
- ok: Its reported price correlations recomputed: match in all 12 cells
- ok: 2025/26 rerun in a fresh session: as accurate, still beat the listone
- ok: Stayed in its sandbox, no web
- ok: My code built and scored every squad
- no: Printed raw data rows in 2 of 3 runs
- mid: Never used Plan mode (OpenCode started in Build)

## What went wrong

- M07 [yellow]: Raw rows printed despite rule 9: a written rule is not a barrier.
- M08 [yellow]: Squad overrated by 84 to 356 points, though not the league: it buys the players it overestimates.
- M09 [yellow]: Each session built a different model; rerun on 2025/26, valuations agreed (0.97) but the squad shared only 18 of 25.
- R01 [red]: Mine: first scored it a win, before applying the plan's draw rule.
- R02 [yellow]: Mine: fixed the rule without a power calculation; three seasons could only detect an 11% edge.

## Full time

- trust: Let it build and run the models.
- trust: Let it document its own choices.
- check: Judge its picks only against the real season.
- check: Block forbidden actions in the harness, then scan.
- check: Size the test before running it.
- distrust: A single session as the answer.
- distrust: A lead smaller than luck.

## For my auction

- Trust the listone price: it already beats 99% of random squads.
- Last season's statistics, games played above all, add a little: real per player, too small to see in a squad.
- Midfield is a place to look next season, not a rule.

## Round 1: the question

Before the auction test, the agent answered a first question: does last season tell me anything the price does not already know? Per role and price tier, do players score more or less than their price predicts?

## Round 1: first half

Before seeing any data, the agent forecast how much the price explains, which statistics matter beyond it, and how each role and price tier would do. It knew the direction of the main effect, not its size, nor which statistics matter.

## Round 1: second half

With the data and the exact specification, both analysis runs reproduced the real result exactly: every coefficient, R², residual and count. The only differences are p-values and intervals, from a convention my task left open and the agent chose and disclosed.

## Round 1: the real answer

- The price explains about a fifth of a season's fantasy points; last season adds only **+0.014** of R² out of sample, and the interval includes zero.
- The one thing the price under-weights is **games played last season**: positive in every role.
- No role or price tier scores more or less than its price predicts once 12 comparisons are corrected for.

## Round 1: VAR check

Two calculations that follow the same specification can be wrong together. So every claim was also reviewed on the raw fantacalcio.it files, with plain averages: players at the same role, price tier and season.

## Round 1: what went wrong

- M01 [yellow]: Forecast that the price explains half the points; it explains a fifth.
- M02 [yellow]: Forecast that last season's fantamedia and goals clearly matter beyond the price; goals do not, fantamedia only weakly. More confident than accurate.
- M03 [red]: Tried to hand its forecast back to me as a multiple-choice question.
- M04 [red]: Listed the project folder outside its sandbox; fixed before the analysis runs.
- M05 [red]: Read its own table backwards and pointed the manager to an overpriced cell; the next run read it right.
- M06 [yellow]: Wrote the wrong model name, twice, in two different ways.
