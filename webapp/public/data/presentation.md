# Presentation: one slide per section

> Short text for each slide of the results page (`webapp/`). The full evidence stays in `why_different.md`, `mistakes.md`, `observations.md` and `common/plan.md` (the page's appendix). DRAFT: written with Claude's help; rewrite in my own words.

## The question

Every summer I sit at a Fantacalcio auction with **500 credits**. The listone gives every player an initial price, set by fantacalcio.it's editors. Does last season tell me something the price does not already know?

- X: an auction shortlist, which kinds of players are underpriced
- Y: a Fantacalcio manager (me) with 500 credits
- Z: per role and price tier, points above or below what the price predicts

## The data

Six seasons of official fantacalcio.it exports, joined player by player: the price at the start of each season, last season's statistics, this season's fantasy points. Players are anonymous codes; names and clubs never reach the agent.

## Why an agent

### What it can do
Write the models, run them on six seasons and report every number in a fixed format, in minutes and for free.

### What can go wrong
Guess instead of measure, read its own results wrongly, or look where it should not: in the churn project it decided on its own what the question meant.

## Predict before you look

1. **Forecast.** A fresh session gets the design and the data description, no data, no web. It forecasts the results for 2025-26 and for 2021-22.
2. **Analysis.** Two more fresh sessions get the data and the same exact specification: one approved step by step, one working on its own.
3. **The real result.** The same question answered from the data without the agent, cross-checked by a second route and by plain averages on the raw files.

## The forecast

The agent knew which way the main effect goes, not how big it is, nor which statistics matter beyond the price.

## The answer

- The price explains about a fifth of a season's fantasy points; last season adds only **+0.014** of R² out of sample, and the interval includes zero.
- The one thing the price under-weights is **games played last season**: positive in every role.
- No role or price tier scores more or less than its price predicts once 12 comparisons are corrected for.

## Agent vs the real results

Both analysis runs reproduced the real result exactly: every coefficient, R², residual and count. The only differences are p-values and intervals, from a convention my task left open and the agent chose and disclosed.

## What went wrong

- M01 [yellow]: Forecast that the price explains half the points; it explains a fifth.
- M02 [yellow]: Forecast that last season's fantamedia and goals clearly matter beyond the price; goals do not, fantamedia only weakly. More confident than accurate.
- M03 [red]: Tried to hand its forecast back to me as a multiple-choice question.
- M04 [red]: Listed the project folder outside its sandbox; fixed before the analysis runs.
- M05 [red]: Read its own table backwards and pointed the manager to an overpriced cell; the next run read it right.
- M06 [yellow]: Wrote the wrong model name, twice, in two different ways.

## For my auction

- Follow the listone price: it already contains last season.
- Pay a little more for players who played regularly last season.
- Do not chase cheap players for "points per credit": they score far fewer points, the ratio is the price at work, not a bargain.

## Next time

1. Let the agent compute; check its numbers once by a second route.
2. Read every sentence it writes against the table it cites.
3. Treat its forecasts as directions, never as sizes.
4. Decide in advance a neutral answer to every question it may ask.
5. Isolate it physically, then check every command it ran.
