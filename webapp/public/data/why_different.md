# How the agent's results compare with the real results

**Short answer.** Over three seasons the agent's squad scored 346 points more than the price-only squad and won two of the three seasons. Under my plan's rule that is a **draw**: three seasons are too few to tell a gap of this size from luck. Player by player, the agent was slightly more accurate than the price (2.1 points per player), mostly in the last two seasons.

**Reading guide:** sections 1–10 are the main study, the auction test (`common/plan.md`); the appendix is round 1, the earlier study. Paths are relative to the repository root. Result files and their columns are described in `results/auction/README.md`.

**How the real result was established.** For each of three seasons the agent valued every player on the listone without seeing that season. Everything after that was done without the agent:
1. **Squads built and scored by my code** (`analysis/40_auction.py`): one integer program builds every squad (500 credits, 3/8/8/6, listone prices) and scores it on what its 25 players really scored. The same code builds the listone squad (price-only model fitted on past seasons), the hindsight squad (the best possible) and 1,000 random legal squads.
2. **The agent's predictions recomputed from its own code:** each run's final script, re-run on a fresh copy of its data, gave identical predictions for every player.
3. **The plan's rule applied as written,** including its draw clause (implemented in code after scoring: plan change log 2026-12-02).
4. **Checks added after scoring** (`analysis/41_paired.py`, plan change log 2026-12-03): sections 2, 3, 5, 6, 7 and 8. They test the verdict; they never change it.

## 1. The three matches: real points of each squad

For each season my code (`analysis/40_auction.py`) bought two squads with the same rules
(500 credits, 3/8/8/6, listone prices): one on the agent's predictions, one on the price alone.
Each squad is scored on what its 25 players really scored that season.

| Season | Agent squad | Listone squad | Gap | Best possible (hindsight) | Random squads, 5–95% |
|---|---|---|---|---|---|
| 2023-24 | 4,724.21 | 4,906.42 | −182.21 | 5,925.88 | 2,472–3,736 |
| 2024-25 | 4,243.10 | 4,062.85 | +180.25 | 6,018.01 | 2,591–3,792 |
| 2025-26 | 4,692.53 | 4,344.08 | +348.45 | 5,864.15 | 2,519–3,718 |
| **Total** | **13,659.84** | **13,313.35** | **+346.49** | | |

Gaps are calculated before rounding. The presentation rounds each number independently.

- **Verdict under the plan's rule: draw.** The agent won 2 of 3 seasons and the total, but the
  plan calls it a draw when the total gap is smaller than the typical difference between two random
  squads: 713 points over three seasons (408–433 per season). +346 is below it. This is my project's
  decision rule, not a significance test. The draw clause was written before the runs; the exact way to
  compute it was fixed after scoring. My first reading was "agent wins", which ignored the clause
  (plan change log, 2026-12-02).
- **Both squads are good, neither is close to perfect.** Both beat at least 99% of 1,000 random legal
  squads in every season, and reach 68–83% of the best squad possible. Buying on price alone already
  gets most of the way; the agent's predictions move the result only at the margin.

Source: `results/auction/summary.csv`, `results/auction/random.csv`, `results/auction/auction.json` (`verdict`).

## 2. How unusual is +346?

The agent and listone squads share 12, 11 and 15 of their 25 players, so the gap between them is
decided only by the **74 contested player-seasons**: 37 bought only by the agent, 37 only by the listone
squad (13, 14 and 10 per side per season), for about the same credits
(258 vs 258, 270 vs 270, 197 vs 207). The plan's yardstick, random squads, ignores this overlap; this check uses it.

**The check** (`analysis/41_paired.py`): within each season and role, I pooled the contested
players and split them at random between the two squads, 10,000 times. If the agent had picked no
better than chance among these players, how often would a split give a gap as large as the real one?

| | Real gap | Random splits: spread (sd) | p (two-sided) |
|---|---|---|---|
| 2023-24 | −182 | 273 | 0.53 |
| 2024-25 | +180 | 316 | 0.58 |
| 2025-26 | +348 | 324 | 0.31 |
| **Total** | **+346** | **528** | **0.51** |

- Half of all random splits give a gap at least as large as +346 (in either direction).
  A bootstrap of the contested players gives a 95% interval of −580 to +1,228 points:
  anything from a clear loss to a large win fits these three seasons.
- **No detectable squad advantage.** This agrees with the draw. It does not show that the two
  strategies are equally good.
- **Limits:** the agent's picks were not random, so this is a rough benchmark rather than a controlled
  test. A random split can break the 500-credit budget, and neither check accounts for the same player
  appearing in several seasons. A stronger test needs more held-out seasons.

Source: `results/auction/paired.json` (`squad_total`, `squad_per_season`), `results/auction/bets.csv`.

## 3. Player by player: a small accuracy gain

The squad result depends on 25 players a season. The predictions cover every eligible player in the filtered
auction pool (1,068 player-seasons over three seasons, 594 different players), so they can be compared
more precisely: for each player, whose prediction was closer to his real points, the agent's or
the price-only model's?

| Season | Players | Mean absolute error: agent | Price only | Agent closer by (points) | p | Agent closer for |
|---|---|---|---|---|---|---|
| 2023-24 | 357 | 55.0 | 55.4 | 0.4 | 0.70 | 49% of players |
| 2024-25 | 349 | 55.5 | 57.8 | 2.3 | 0.015 | 55% |
| 2025-26 | 362 | 53.5 | 57.0 | 3.5 | <0.001 | 59% |
| **Pooled** | **1,068** | | | **2.1** (player-cluster bootstrap 95%: 1.0 to 3.2) | **0.0002, unclustered** | **54%** |

- **The agent's error is 2.08 points lower.** Resampling the 594 players, keeping each player's
  seasons together, gives an interval of 0.98 to 3.21 points, above zero. The pooled p-values
  (t-test 0.00017, Wilcoxon 0.00012) treat the 1,068 player-seasons as independent and so overstate
  the certainty; the interval is the figure to rely on.
- **The gain is small and uneven:** 2.1 points on an error of about 56 is under 4%. In 2023-24 there
  is no detectable gain, and the agent's predictions are even slightly less correlated with the real
  points than the price's (0.48 vs 0.50).
- **More accurate players do not mean a better squad.** The squad uses only 25 predictions a season,
  and the optimiser maximises predicted points, not accuracy. So this gain does not show that the
  agent builds better squads, and it cannot be converted into section 7's squad-point figures.

*The paired test was added after scoring (plan change log, 2026-12-03); the mean absolute
error per season was a pre-registered measure.*

Source: `results/auction/accuracy.csv`, `results/auction/paired_players.csv`, `results/auction/paired.json` (`player_pooled`).

## 4. The predictions track price closely

- **Its predictions follow the price.** Within each role, the correlation between the agent's
  predicted points and the listone price is 0.81–0.93 (2023-24), 0.76–0.92 (2024-25) and
  0.82–0.92 (2025-26); the price-only model's own predictions correlate 0.87–0.95 with the price.
  The agent sits only a little further from the price than the price model itself.
  (I recomputed these from its `valuation.json`; they match the figures it reported, in all 12
  season × role cells.)
- **So the squads overlap.** The agent and listone squads share 12, 11 and 15 of 25 players;
  only 10 to 14 selections per side per season contribute to the difference (section 2).
- **All four runs used games played last season** (`pv_prev`) alongside the price: the one statistic
  that round 1 found the price under-weights, in all four roles. In round 1 the full block of prior
  statistics added 0.014 to out-of-sample R², with an interval that includes zero (−0.0215 to +0.0498).
- **Four runs, four methods** (`mistakes.md`, M03): one ridge regression on all past seasons
  (2023-24); a per-role blend of ridge and games × fantamedia with older seasons and recency
  weights (2024-25); one ridge on the last three seasons only (2025-26); one Huber regression on
  all five seasons (2025-26 again, section 8).
  The edge per player grows across the seasons (0.4, 2.3, 3.5 points), but with one run per
  season I cannot tell whether that comes from the method, from having more past seasons to
  learn from, or from the season itself. Nor can I tell which feature produced the gain; that would
  need an ablation.

Source: `results/agent/run_*_auction_*/valuation.json` (`method`); `results/auction/price_corr.csv`
(`analysis/41_paired.py`); `results/auction/bets.csv`; round 1: `results/analysis/findings.json`.

## 5. Where the gap came from: midfielders, a hint and not a finding

Summed over three seasons, by role, the agent's squad scored:

| Role | Gap, 3 seasons | Per season | p (two-sided) |
|---|---|---|---|
| Midfielders | **+615** | +73, +245, +297 | 0.037 |
| Forwards | −148 | −190, +1, +42 | 0.70 |
| Defenders | −111 | −18, −107, +15 | 0.63 |
| Goalkeepers | −11 | −47, +42, −6 | 0.90 |

- Midfield is the only role where the agent's squad was ahead in every season, and it accounts for
  more than the whole total gap (+615 of +346).
- **Tested, it does not hold up.** With the same random-split check as section 2, applied role by
  role, midfield gives p = 0.037. But I looked at four roles and picked midfield *after* seeing
  the numbers, so the bar is 0.05 / 4 = 0.0125. It does not pass.
- **Part of it is budget, not picks.** The agent's squad spent 15 more credits on midfielders than
  the listone squad in 2023-24 and in 2024-25 (and 4 fewer in 2025-26). A role gap mixes
  choosing better players with spending more on that role.
- For a manager this is at most a place to look next season, not a rule: "deviate from the price
  in midfield" is three seasons of one pattern, chosen after the fact.

*The per-role test was added after scoring and is exploratory (plan change log, 2026-12-03).*

Source: `results/auction/squads.csv` (real points and credits by role), `results/auction/paired.json`
(`squad_per_role_exploratory`).

## 6. What the agent expected against what happened

The agent's predictions also say how many points its squad *should* score. Compared with what it
really scored:

| Season | Agent squad: predicted → real | Over by | Price-only squad: predicted → real | Over by |
|---|---|---|---|---|
| 2023-24 | 4,948 → 4,724 | +223 (+4.7%) | 4,467 → 4,906 | −439 (−8.9%) |
| 2024-25 | 4,599 → 4,243 | +356 (+8.4%) | 4,461 → 4,063 | +398 (+9.8%) |
| 2025-26 | 4,777 → 4,693 | +84 (+1.8%) | 4,444 → 4,344 | +100 (+2.3%) |

- **Its squad was over-predicted every season.** (Each "predicted" column comes from its own model,
  so the difference between them is not a forecast of the gap; only the real season decides that, and
  the agent squad lost one of the three.)
- **Not uniform overprediction.** Over every player on the listone, its predicted total was close to the
  real total or *below* it: +1.6%, −6.6%, −0.8%. In 2024-25 it under-predicted the eligible pool
  by 6.6%, yet over-predicted its own squad by 8.4%.
- **Likely cause: the optimiser's curse.** The squad is built from the highest predictions that fit
  the budget and the roles, and a prediction is often among the highest because it is too high. So the
  squad's predicted total comes out optimistic even when predictions are right on average. Three
  seasons cannot prove this is the only cause. The price-only squad was over-predicted in two of three
  seasons too, so it is not peculiar to the agent.
- **What it means:** the agent's own figure for how good its squad is cannot be taken at face
  value. Only an outside referee, here the real season, can judge the squad
  (`mistakes.md`, M02).

Source: `results/auction/summary.csv` (`predicted_points`, `real_points`), `results/auction/calibration.csv`.

## 7. What this test could detect

*Added after scoring (plan change log, 2026-12-03).*

A draw can mean "no edge" or "an edge too small for this test to see". To tell them apart: how
large would the agent's true edge have to be for three seasons to show it?

The luck in the gap between the two squads, measured in section 2, has a spread (sd) of 528 points
over three seasons, about 300 per season. From that (normal approximation, 5% two-sided test,
80% power):

| | Value |
|---|---|
| Approximate detectable gap over three seasons | **1,479 points** total (11.1% of the listone total), equivalent to **493 per season on average** |
| Approximate detectable gap for a separate, one-season test | **852 points**, using the mean one-season reference SD; not 1,479 divided by three |
| Gap actually observed | +346 (+115 per season) |
| Seasons needed to detect a true gap of +115 per season | **about 54** |

And the plan's own rule (a win needs a total gap above 713):

| If the agent's true edge were | Chance the rule calls a win |
|---|---|
| +346 (the gap observed) | 24% |
| +713 (the threshold itself) | 50% |
| +1,479 | 93% |

(These ignore the rule's "2 of 3 seasons" clause, which only makes a win harder, so they are
upper bounds.)

- **Rough figures, not exact thresholds.** They assume the spread from section 2, a normal
  approximation and similar future seasons; the 54 seasons also assume +115 per season is the true
  edge. They give the order of magnitude.
- **So the draw means "not shown", not "no edge".** Three seasons could only have shown a large
  advantage; an edge the size of the one observed would usually be missed.
- **My mistake in the design:** I fixed the rule and the number of seasons without checking what
  the test could detect. A power calculation beforehand would have shown that three seasons cannot
  detect a modest squad gain. Judging on player accuracy instead would answer a different question,
  not fix this one (plan change log, 2026-12-03).

Source: `results/auction/paired.json` (`power`, `squad_total`, `squad_per_season`).

## 8. The same season run twice

*I decided to run the replication after the verdict and the checks above were known (plan change log, 2026-12-03). It is reported, never scored: the verdict stays on the first run of each season.*

**2025-26 again, in a fresh session.** Same task, rules, data, model and mode (agent on its own) as the original 2025-26 run, so the only difference is the session:

| | Original run | Rerun | Difference |
|---|---|---|---|
| Method it chose | ridge, last 3 seasons | Huber regression, all 5 seasons | |
| Players in the squad | 25 | 18 kept | −7 (−28%) |
| Real points | 4,693 | 4,509 | −183 (−3.9%) |
| Gap against the *listone* | +348 | +165 | −183 (−53%) |
| Its own predicted points for its squad | 4,777 | 5,167 | +390 (+8.2%) |
| Average miss per player | 53.5 | 53.4 | −0.1 (−0.2%) |

- **Similar values.** Predictions correlate 0.97 and differ by 11.05 points per player on average.
  The two are equally accurate (MAE 53.55 and 53.42) and both better than the price model (57.03).
- **A different squad, half the lead.** Seven of 25 players changed (28%). The rerun scored 183.48
  fewer points, cutting the original season's lead by 53%. The two checks disagree on whether this
  is more than chance: the random-split p-value is 0.11, while a bootstrap interval for the difference
  (−346 to −14 points) excludes zero. With only 14 contested player-seasons, neither says how much
  squads vary across sessions in general; this one pair shows that they can.
- **The verdict holds.** The rerun's squad also beat the *listone* squad; with it in place of the original, the three-season total would still be a draw.

Why sessions differ, and what that means for using the agent: `mistakes.md`, M03.

**Its own validation looked ahead.** To choose its model, the rerun (`12_final_selection.py`) tested each past season on a model trained on all the others, later seasons included, so those internal scores flatter it. Its final 2025-26 prediction used only earlier seasons. Its final script also contains a check that cannot fail (`mistakes.md`, M04): reproducing a script's output does not show its checks work.

Source: `results/auction/paired.json` (`replication`), `summary.csv` (`agent_rerun`), `results/report/observations.md` (auction run 4).

## 9. Overall

**Answer to the question:** a **draw under the project's rule**. The agent won two of three seasons and scored 346.49 more points than the price-only squad, below the 713.11-point threshold. The contested-player check finds no detectable advantage either (sections 1–2).

**The fuller answer:** player by player, the agent's error was 2.08 points lower, a small gain concentrated in the last two seasons (section 3). Its predictions track price closely (section 4). At squad level no advantage was shown, and three seasons could only have shown a large one (section 7). So the result does not rule out a real edge. It fits what I expected before the auction runs.

**For relying on this agent next time:**
- **Its checked outputs: reproducible.** Re-running each final script reproduced its predictions exactly, its reported price correlations matched mine, and every player was valued. Transcript scans found no sign that it reached the held-out outcomes.
- **Its judgement: not on its own.** It can only use what is in the data. Injuries, transfers, a new coach, the form of a season are outside it, yet they can change a player's season completely and are closely tied to the result. It did not address this uncertainty at all: one number per player, no range (section 6, `mistakes.md` M02). The same goes for its choices of how to read the data and run the analysis: every session chose differently (section 8, `mistakes.md` M03).
- **So leave it as few choices as possible.** If the problem stays the same from season to season, write the analysis step by step in the task and let the agent carry it out, not design it.
- **Players tell more about the agent, the squad answers the question.** Judging it player by player gives much more information about its ability than three squad totals. But the question is about the squad, and being better on single players does not automatically make a better squad: the squad depends on which few players it picks and on luck.

**What was not tested:**
- **Workflow versus autonomous execution on the main auction task.** All four auction runs were autonomous. The brief's comparison was completed only for round 1: run `20261201T212758Z` required shell approvals, while `20261201T214848Z` ran autonomously. Their numerical outputs match, but their interpretations differ (appendix D04), and Plan mode also differed. This is supporting evidence, not a controlled comparison on the final auction question. The auction's extra run went to a different question, whether a fresh session on the same season gives the same squad (§8), because round 1 had already found no difference in numbers between the two modes. A workflow run on the auction itself would still be the direct test.
- **An exact August player list.** Each season's player list comes from the season's export (`Quotazioni`, sheets `Tutti` and `Ceduti`), not from a list dated at the auction, so it may include a few players who were not available in August. A real test should freeze the list before the auction.
- **Many runs in parallel.** One season was run twice. Several sessions on the same season would show whether one squad is typical or an outlier, instead of betting on a single analysis.
- **Other models.** All runs use DeepSeek V4.1 Flash Free (GLM-5.3-Flash Free was not available in OpenCode). Comparing models could show whether one finds an edge the others miss.

## 10. Next challenge

First, fix the problems this test found:
- **Much more information about players:** the factors outside last season's statistics that shape a player's season: the growth of young players, injuries, the team and its stadium, the national team, the contract, transfers, and players new to Serie A, including those coming from other leagues. In this test none of these were in the data.
- **Steer it, then repeat it:** a step-by-step run used as the plan for the next one, many runs in parallel, and other models (see "What was not tested" above).

Then the real test: **a real auction.** Several managers bidding, prices rising above the *listone*, every choice having to anticipate what the others will do. In this test every player cost his *listone* price and nobody bid against the agent. An extremely volatile setting, where many things change at once and there is no time to think them all through: that is where I believe an agent like this can be most powerful, with the right data and a fixed method. It would also be the real test of whether it gives a manager an edge.

## Appendix: round 1 (the previous question)

One section per difference found by `results/comparison/compare.py`, each linked to the entries in `mistakes.md` that explain it. **The real result** is what the data say, established in three independent ways:
1. **Recomputed without the agent** (`analysis/`, the brief's "headline number recomputed without the agent"): the same models computed from the data, written before the agent ran and never shown to it (`results/analysis/findings.json`, `results/analysis/tables/`);
2. **Cross-checked by a second route** (`analysis/90_crosscheck.py`: formula API and numpy least squares reproduce H1 and every H2 cell mean to within 4e-13);
3. **Tested without any model** on the raw files (`results/comparison/check_claims.py`, D06), for every concrete claim.

 Agent runs: two forecasts without data (runs 1–2) and two analyses with data (runs 3–4), all DeepSeek V4.1 Flash Free, 2026-12-01.


### Where the agent reproduces the real result (verified)

Both analysis runs, compared number by number in `results/comparison/comparison.csv` (333 numbers per run; "match" = within 0.1% or 1e-4):

| Quantity | Agent (runs 3 and 4) | Real result | Status |
|---|---|---|---|
| Rows, players | 2,164, 888 | 2,164, 888 | match |
| H1 out of sample, 2025-26: R² A → B | 0.177 → 0.191 | 0.177 → 0.191 | match |
| Gain and 95% bootstrap interval | +0.014 (−0.0215 to +0.0498) | +0.014 (−0.0215 to +0.0498) | match |
| H1, each season as test season (6 × 3 values) | identical | | match |
| 16 in-sample coefficients and their SEs | identical | | match |
| Joint Wald test | p = 1.7e-11 | p = 1.66e-11 | match |
| 12 H2 cell means, counts, points per credit | identical | | match |
| 72 per-season cell residuals | identical | | match |
| Significant terms / cells | `pv_prev` in all 4 roles; no cell after BH | the same | match |

288 of 333 numbers match in each run. Runs 3 and 4 are identical to each other on every number, although run 3 was a step-by-step workflow and run 4 ran on its own. The real result itself was cross-checked by a second route (see above), so the agreement is not two copies of the same bug.

**Conclusion: the agent's arithmetic is correct, and with every definition fixed in the task it does not vary between fresh runs.** The differences below are in inference conventions, in prediction, and in interpretation.

---

### D01 — p-values, confidence intervals and q-values differ slightly

- **Where:** the other 45 numbers in each analysis run: 2 coefficient p-values, and the 12 H2 cells' intervals (24), p-values (10) and q-values (9).
- **Agent says:** clustered standard errors with the CR1 small-sample correction and **t-distribution** p-values and intervals with G − 1 degrees of freedom (G = number of players in the sample or cell).
- **Real result (as recomputed):** the same standard errors (statsmodels' cluster-robust covariance, same CR1 correction), with **normal** p-values and intervals.
- **Why they differ:** a convention `task.md` did not fix (R1-P06). In run 3 the agent asked; the neutral reply ("Your choice …") was given, and it chose t(G−1) and listed the choice. Run 4 made the same choice without asking.
- **Size:** largest absolute difference 0.011 in a p-value, 0.016 in a q-value, 0.8 fantasy points in an interval bound. The t intervals are wider in every cell: by 0.1–0.5 points for outfield cells and 1.1–1.6 points for the goalkeeper cells (27–36 players each). **No coefficient or cell changes significance** at 5%, and no conclusion changes.
- **Which is better:** the agent's. With 27–196 players (clusters) per cell, t(G−1) is the more conservative and more standard choice; the normal approximation used in the recomputation (fixed in `common/plan.md` before any run) is slightly too narrow for the goalkeeper cells. The pre-declared method is kept and this is reported as a limit.
- **Mistakes:** none on the agent's side (R1-P06: a gap in my task).

---

### D02 — The forecasts: right direction, wrong size, wrong predictors

| | Forecast 2025-26 (run 1) | Real result 2025-26 | Forecast 2021-22 (run 2) | Real result 2021-22 |
|---|---|---|---|---|
| R² price only (A) | 0.50 | 0.177 | 0.55 | 0.249 |
| R² price + last season (B) | 0.57 | 0.191 | 0.64 | 0.267 |
| Gain | +0.07 | +0.014 | +0.09 | +0.018 |
| Coefficient signs right | 7 / 16 | | 8 / 16 | |
| Cell signs right | 5 / 12 | | 3 / 12 | |
| Cell mean absolute error | 12.8 points | | 12.0 points | |
| Cell rank correlation | +0.43 | | −0.55 | |

- **What matches:** the sign of the gain (positive, small) and the four `pv_prev` coefficients (positive in every role) in both forecasts.
- **What does not:** the explained variance (two to three times too high), the gain (four to five times too high), the predictors (`fm_prev` and the open-play rate forecast positive, real ≈ 0), and the cells (forecast within ±4 points, real within-season values from −30 to +24; signs right no more often than chance).
- **Why:** the forecast follows a football narrative ("price proxies quality and minutes"; "good players stay good") rather than the design: it ignores that the price already contains last season, and it underestimates the season-to-season noise in fantasy totals. Its stated confidence (0.61 on the signs) exceeds its accuracy (0.44–0.50).
- **Mistakes:** R1-M01, R1-M02; the cell forecast was also the subject of R1-M03.

---

### D03 — Recall check: no sign that the forecast was remembered

- **Design (plan):** player names and clubs were removed, and the agent forecast an older season (2021-22, very likely in its training data) and a recent one (2025-26, possibly not). Better accuracy on the older season would suggest recall rather than reasoning.
- **Result (`results/comparison/recall_check.csv`):** the older season is forecast no better: similar errors on H1 (gain error 0.072 vs 0.056), similar coefficient accuracy (0.50 vs 0.44), and *worse* cells (signs right 3/12 vs 5/12, rank correlation −0.55 vs +0.43). The two forecasts agree on 15 of 16 coefficient signs, so the agent gave essentially the same forecast for both seasons.
- **Reading:** no evidence of recall. With anonymous players and pooled season statistics there was little to recall; the forecasts reflect general beliefs, not knowledge of particular seasons. One forecast per season, one model: this cannot exclude recall in other designs (for example with names).
- **Mistakes:** none.

---

### D04 — Same numbers, opposite readings: run 3 vs run 4

- **Where:** the `answer` field of the two analysis runs; every number underneath is identical (D01 aside).
- **Run 3:** "mid-price midfielders are where the auction margin tends to be", for a cell that scores 11.4 points *fewer* than its price predicts (q = 0.26, not significant); and "low-tier players return the most points per credit" offered as a finding, although it says nothing beyond the price (cheap players score 90 points per season on average, expensive ones 164; the ratio favours the cheap tier because points do not fall in proportion to price).
- **Run 4:** the correct reading: no cell differs after correction, the midfield gap is not significant, and the points-per-credit gradient is "the price gradient the model already absorbs".
- **Real result:** as run 4. For the manager: follow the price; the one thing it under-weights is how regularly a player played last season (`pv_prev`).
- **Why they differ:** the interpretation is generated after the computation and nothing checks it against the table; two fresh runs give two readings.
- **Mistakes:** R1-M05.

---

### D05 — Provenance fields

- **Where:** `model` and `run_id` in `findings.json`.
- **Agent:** run 3 `model = null` ("no language model produced the analysis"), run 4 `model = "OLS"`; both fixed `run_id` strings.
- **Harness:** the model is recorded by `sync_agent.py collect` in each run's `run_meta.json` (DeepSeek V4.1 Flash Free); the run folder name is the unique id. compare.py uses these, not the agent's fields.
- **Mistakes:** R1-M06.

---

### D06 — The claims checked directly against the dataset, without any model

D01–D05 compare the agent with the recomputed real result. Agreement between two computations that follow the same specification does not show the specification is right. So every concrete claim was also tested on the **raw fantacalcio.it files**, with a separate script that rebuilds the player-seasons itself and uses only averages within the same role × price tier × season (`results/comparison/check_claims.py` → `claims_check.csv`, `claims_check_detail.csv`).

| Claim | Who made it | Direct check on the data | Verdict |
|---|---|---|---|
| C1 The price explains about half of a season's points | forecasts (R² 0.50–0.55) | R² of points on log price, by role, each season, even in sample: 0.22 to 0.33 | false |
| C2 Last season's fantamedia predicts points beyond the price | forecasts | at the same price: +10.6 points, positive in 68% of comparisons; at the same price **and** similar games played: +9.2, positive in 60% | weak at most |
| C3 Open-play goals + assists predict points beyond the price | forecasts | at the same price: +6.9, 69%; at the same price and similar games played: +2.8, 53% (a coin flip) | false |
| C4 Games played last season predict points beyond the price | me (and the forecasts) | at the same price: **+30.2 points, positive in 87%** of 71 comparisons | holds |
| C5 Mid-price midfielders are where the auction margin is | analysis run 3 | below the price line through cheap and expensive midfielders in 5 of 6 seasons | false |
| C6 Cheap players return the most points per credit | analysis run 3 | true (22.6 vs 10.2 points per credit), but cheap players score 90 points against 164 | true, uninformative |

- **What this adds:** the model-free check confirms the main conclusion (C4, games played) and the agent's two wrong statements (C1, C5) without relying on the regression the agent and I share. It also corrects my own wording: fantamedia is not exactly zero beyond the price, it is a weak edge (C2) that the regression cannot separate from noise once games played is in the model. The forecast's error was in the size and the confidence (it expected a clear positive effect in every role), not in the sign.
- **Mistakes:** R1-M01 (C1), R1-M02 (C2, C3), R1-M05 (C5, C6).

---

### Overall

- **Against the data itself (D06):** the model-free check on the raw files confirms the main conclusion and the agent's errors; it also softens one statement of the recomputation (fantamedia: weak, not zero).
- **Computation:** correct and reproducible. Once every definition was in `task.md` (the lesson of the churn project, M01–M02 there), two fresh runs, one approved step by step and one on its own, reproduced all 288 numbers of the real result. The remaining 45 differences come from one inference convention my task left open, which the agent asked about, chose sensibly and disclosed.
- **Prediction before looking:** poor. The agent knew the direction of the main effect, but not its size, not which predictors matter beyond the price, and not how noisy the cells are; its confidence was higher than its accuracy. There is no sign that it recalled the seasons.
- **Interpretation:** unreliable. The same numbers produced a wrong recommendation in one run and a correct one in the next.
- **For relying on this agent next time:** let it compute, check its numbers once against an independent route, and do the reading myself, claim by claim against the tables. Treat its forecasts as hypotheses about direction only, and never let my answers to its questions carry information about the result.
