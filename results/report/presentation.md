# Presentation: one slide per section

> Short text for each slide of the results page (`webapp/`), told as a match: the agent against the real results. The full evidence stays in `why_different.md`, `mistakes.md`, `observations.md` and `common/plan.md` (the page's appendix). DRAFT: written with Claude's help; rewrite in my own words.

## The question

Every summer I sit at a Fantacalcio auction with **500 credits**. The listone gives every player an initial price, set by fantacalcio.it's editors. Does last season tell me something the price does not already know? I let an AI agent answer, and check every answer against the real results.

- X: an auction shortlist, which kinds of players are underpriced
- Y: a Fantacalcio manager (me) with 500 credits
- Z: per role and price tier, points above or below what the price predicts

## The data

Six seasons of official fantacalcio.it exports, joined player by player: the price at the start of each season, last season's statistics, this season's fantasy points. Players are anonymous codes; names and clubs never reach the agent.

## Line-ups

### The agent
- DeepSeek V4.1 Flash Free in OpenCode, in a sandbox outside the project
- **Forecast:** two fresh sessions, design only, no data, no web
- **Analysis:** two fresh sessions with the data and an exact specification, one approved step by step, one on its own
- Never sees the real result

### The real result
- The same question answered from the data without the agent
- Cross-checked by a second calculation route
- Every claim also tested with plain averages on the raw files
- Fixed in a plan before any agent run

## First half

Before seeing any data, the agent forecast how much the price explains, which statistics matter beyond it, and how each role and price tier would do. It knew the direction of the main effect, not its size, nor which statistics matter.

## Second half

With the data and the exact specification, both analysis runs reproduced the real result exactly: every coefficient, R², residual and count. The only differences are p-values and intervals, from a convention my task left open and the agent chose and disclosed.

## The real answer

- The price explains about a fifth of a season's fantasy points; last season adds only **+0.014** of R² out of sample, and the interval includes zero.
- The one thing the price under-weights is **games played last season**: positive in every role.
- No role or price tier scores more or less than its price predicts once 12 comparisons are corrected for.

## VAR check

Two calculations that follow the same specification can be wrong together. So every claim was also reviewed on the raw fantacalcio.it files, with plain averages: players at the same role, price tier and season.

## What went wrong

- M01 [yellow]: Forecast that the price explains half the points; it explains a fifth.
- M02 [yellow]: Forecast that last season's fantamedia and goals clearly matter beyond the price; goals do not, fantamedia only weakly. More confident than accurate.
- M03 [red]: Tried to hand its forecast back to me as a multiple-choice question.
- M04 [red]: Listed the project folder outside its sandbox; fixed before the analysis runs.
- M05 [red]: Read its own table backwards and pointed the manager to an overpriced cell; the next run read it right.
- M06 [yellow]: Wrote the wrong model name, twice, in two different ways.

## Full time

- trust: Its computation, once every definition is fixed in the task: every coefficient, R², residual and count right (288 of 333 numbers identical, the rest p-values from a disclosed convention), the same in both runs.
- trust: Its disclosure: it listed every choice it made and asked about real gaps in the task.
- check: Its sentences: one run read its own table backwards. Check every claim against the table it cites.
- check: Its isolation: a permission setting did not stop it looking outside its folder. Isolate physically and scan every command.
- distrust: Its forecasts of size: R² two to three times too high, wrong predictors, confidence above accuracy.
- distrust: Its questions to me: one asked me to choose its own forecast. Decide a neutral reply to every question in advance.

## For my auction

- Follow the listone price: it already contains last season.
- Pay a little more for players who played regularly last season.
- Do not chase cheap players for "points per credit": they score far fewer points, the ratio is the price at work, not a bargain.
