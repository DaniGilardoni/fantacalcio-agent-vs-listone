# Presentation: one slide per section

> Short text for each slide of the results page (`webapp/`), told as a match: the agent's squad against the *listone*'s, with the real season as referee. The full evidence stays in `observations.md`, `common/plan.md` and the other reports (the page's appendix).

## The game

Fantacalcio is fantasy football on Serie A, played in leagues of friends. Each manager owns a squad of real players and scores the points they earn on the pitch.

- **The points:** every match a player who plays enough gets a vote plus bonuses and maluses: +3 a goal, +1 an assist, −0.5 a yellow card; goalkeepers −1 per goal conceded. Season points = fantamedia × games with a vote.
- **The auction:** in August each manager buys 25 players (3 P, 8 D, 8 C, 6 A) with 500 credits.
- **The *listone*:** fantacalcio.it's price list. Every player has an initial price, set before the season: the market's view of what he is worth.
- **The edge:** a player who scores more than his price implies is a bargain. Finding the mispriced players is what the auction is about.

## The frame

AI agents now do analysis work on their own. I put one to work on my Fantacalcio auction, to find weak spots in the prices.

- **I write the plan:** the question, the rules, how it will be judged
- **The agent works:** studies past seasons and values every player; my code buys its squad
- **The real season judges:** its squad against one bought on price alone

## The harness

An AI model on its own can only write text. OpenCode is the program around it (the harness): it shows the model my files, runs the commands the model asks for, and gives it back the output. That loop turns a model into an agent.

- context: OpenCode's own instructions, my rules (AGENTS.md), the task (task.md), the data description, and the output of every step so far
- model: DeepSeek V4.1 Flash Free reads all of it and decides the next step: which file to open, which code to write
- tools: OpenCode carries the step out: lists files, writes Python scripts in its workspace, runs them
- sandbox: The agent works in a separate folder holding its task, rules and data, with file permissions and shell deny rules. This reduces exposure; it is not an operating-system sandbox. Transcript scans found no observed access to the held-out results.

## The question

Does the agent's squad score more real points than one bought on the *listone* price alone? In other words: can it find the players the price gets wrong?

- X: **The product:** an auction squad of 25 players (3 P, 8 D, 8 C, 6 A), bought with 500 credits, each player at his *listone* price.
- Y: **The customer:** me, a Fantacalcio manager before the August auction, who wants the squad that scores the most fantasy points over the season.
- Z: **The features:** the agent's predicted season points for every player on the *listone*, built only from what is known in August (past seasons and the price). My code then buys the squad with the most predicted points.

## The data

The full analysis panel contains six seasons of official fantacalcio.it data: price, prior-season statistics and fantasy points. Each auction run receives only earlier-season outcomes and the target season's predictors. Players are anonymous codes; those with fewer than five voted games in the preceding season are excluded.

## Line-ups

### The agent
- Learns from past seasons, **never sees the one it predicts**
- Values every player on the *listone*
- One fresh session per season

### The *listone*
- The price alone
- "Expensive means better"
- Fitted on the same past seasons

## The rules

- **Same budget.** 500 credits; 3 P, 8 D, 8 C, 6 A at *listone* prices.
- **Same buyer.** One program buys the squad with the most predicted points.
- **A simplified auction.** Every player costs his *listone* price; no rival managers bid prices up. Both squads face the same prices, so the comparison is fair, but a real auction is not tested.
- **A squad-value proxy.** The score sums all 25 players' season points. It does not simulate weekly starting elevens, bench substitutions or league wins.

## The expectation

The *listone* price usually contains a lot of information, like prices in a market, and it should already reflect the past season, so **I expected the agent's results not to differ much from it**. However, the agent is free to interpret the data and choose the strategy it thinks best to find patterns and mismatches and take advantage of them, so over the seasons its score could differ by finding new tactics.

Before running, I hoped anonymisation and withholding target outcomes would reduce reliance on remembered players. **The model's training coverage is unknown**, and anonymisation does not remove its prior beliefs or guarantee unbiased reasoning.

I thought it could **struggle with things that are real in football**: performances that are not deterministic, the expected growth of young players, a transfer to a new team, the effect of playing for a big club, the risk of injuries. A normal fanta manager weighs all of these when choosing a player. Here the data held none of them (no age, club, transfer or injury), so the agent could not use them.

## Three matches

## The decision

Two randomly selected legal squads differ by 713 points on average over three seasons. The project's rule calls a smaller total gap a draw: the agent's +346 falls below that threshold. This is a decision rule, not a significance test or proof of equal ability. The exploratory paired check also does not establish a squad-level advantage. Scores and gaps are rounded independently from the saved decimal totals.

## Where the points came from

About half the players are in both squads, so they score the same for both and cancel out. **The whole gap comes from the players only one squad bought.**

## By role

By role, the agent's lead is all in **midfield**: +615 points over three seasons, ahead in every season, while it is slightly behind in the other roles. But I noticed midfield only after seeing the numbers, and part of the lead is extra credits the agent spent there. Checked against luck with four roles compared, it does not pass (p = 0.037, bar 0.0125). A place to look next season, not a finding.

## Player by player

Across 1,068 player-seasons, **the agent reduced mean absolute error by 2.08 points**, under 4% of the baseline error. A bootstrap keeping each player's seasons together gives a 95% interval of **0.98 to 3.21 points of improvement**. This supports a small accuracy improvement in these seasons, subject to shared team and season effects. Better average predictions do not automatically buy a better squad.

## How the agent played

Same task, same kind of data, a fresh session each season: three different models, and no question asked. In every season its values stayed close to the price.

### 2023/24
- One ridge regression, all past seasons
- Used: price, last season's stats, games × fantamedia
- Tested by building past squads
- Values follow the price: correlation 0.81 to 0.93 by role
- 26 calls, 4 minutes

### 2024/25
- A model per role, recent seasons weighted more
- Used: price, last season, and 2 to 4 seasons back
- Tested by building past squads
- Values follow the price: correlation 0.76 to 0.91 by role
- 30 calls, 4 minutes

### 2025/26
- One ridge regression, last three seasons
- Used: price and last season's stats; price terms weigh most
- Tested on prediction error only
- Values follow the price: correlation 0.82 to 0.92 by role
- 36 calls, 6 minutes

## VAR check

Nothing the agent produced was taken on trust. Each line says what I checked, how, and what I found.

- ok: **The squads are not its own.** My code built and scored every squad from its values, with the same rules for every squad; the referee is the real season.
- ok: **Complete output.** Schema checked: every player valued exactly once (357 / 349 / 362), right season, right model name.
- ok: **Reproducible.** Each run's script re-run on a fresh copy of its data: identical predictions in 4 of 4 runs.
- ok: **Its reported price correlations hold.** Recomputed from its values: match in all 12 season × role cells. This checks those diagnostics, not every claim or safeguard in its code.
- ok: **No observed outcome access.** Target-season outcomes were withheld, and transcript scans found no access to them or web calls. This checks observed behaviour, not complete isolation.
- ok: **Same season, fresh session.** 2025/26 run again: a different model, predictions correlated 0.97 and similar MAE, but 7 of 25 selections changed and the realised lead fell by 183 points.
- no: **A rule broken.** The transcript scan found raw data rows printed in 2 of 4 runs (rule 9).
- mid: **Protocol.** Plan mode never used: OpenCode started every run in Build.
- mid: **Workflow comparison.** Done only in round 1: the two runs had identical numbers but different interpretations. All auction runs were autonomous, so the main question has no workflow run.

## What went wrong

- M01 [yellow]: It printed raw data rows in 2 of 4 runs, though rule 9 forbids it. **Next time:** a written rule is not a barrier; block it in the harness.
- M02 [yellow]: Selected squads scored below their forecasts by 84 to 356 points in the scored runs, and 658 in the replication. This is consistent with selection optimism, but its cause is not established. My schema asked only for point predictions. **Next time:** request uncertainty and evaluate selected squads on held-out seasons.
- M03 [yellow]: Each session built a different model, as the open task allowed. In the same-season pair, 7 of 25 players changed and the realised lead fell by 53%, despite similar MAE. **Next time:** use repeated sessions to measure decision stability; one pair cannot establish its frequency.

- M04 [yellow]: A4 included a missing-value assertion ending in `or True`, so it could never reject missing values. Saved predictions are finite; no effect on the score was established. **Next time:** test validation checks with deliberately invalid inputs.

## Full time

What this project says about relying on an agent like this next time.

- trust: **The computations checked here.** Final scripts reproduced predictions in 4 of 4 runs, and price correlations matched in 12 of 12 cells. Reproducing the output does not show its code is right: one run contained a check that could never fail (M04).
- check: **Its judgement.** It only sees the data: injuries, transfers and form are outside it, though they can change a player's season completely, and it gave no uncertainty (M02).
- check: **Its picks, only against the real season.** It overrated its own squad every season (M02).
- check: **The rules, in the harness.** It broke a written rule in 2 of 4 runs (M01): block it, then scan the transcript.
- check: **Its own safety checks.** One ended in `or True` and could never fail, yet the script printed "schema checks passed" (M04): test each check with bad input before trusting it.
- distrust: **Assuming an open task will give a stable method.** Different methods were allowed (M03). If reproducibility is the priority, specify the method; whether that improves auction performance still needs testing.
- distrust: **One session as the answer.** A fresh session changed 28% of the squad: run several and see whether one is an outlier.
- distrust: **Player accuracy as the squad answer.** Better on single players tells a lot about the agent, but does not automatically make a better squad.

## For my auction

What I take to my own auction next August.

- **Start from the *listone* price.** A squad bought on price alone beat at least 99% of 1,000 random squads, every season.
- **Consider games played last season.** Round 1 found a conditional association beyond price, and all four auction runs used it. That does not prove a general market inefficiency or identify what caused the auction models' improvement.
- **Use the agent as a second opinion.** Its player MAE was slightly lower, but a squad-level advantage was not established and selected-squad forecasts were optimistic.
- **Midfield is a place to look, not a rule.** The agent's lead came from midfield every season, but I found that pattern after the fact.

## Next challenge

First, fix the problems this test found.

- **More about the players:** the factors outside last season's statistics that shape a player's season: growth of young players, injuries, the team and its stadium, the national team, the contract, transfers, and new arrivals, also from other leagues.
- **Steer it, then repeat it:** a step-by-step run used as the plan for the next, many runs in parallel, and other models to see whether one finds an edge the others miss.

## The real test

Then the real test: **a real auction.** Several managers bidding, prices rising above the *listone*, every choice having to anticipate what the others will do. An extremely volatile setting, where many things change at once and there is no time to think them all through. That is where I believe an agent like this can be most powerful: with the right data and a fixed method, it can keep track of far more than a manager can at the table.
