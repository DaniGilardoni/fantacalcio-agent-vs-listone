# How the agent's results compare with the real results

One section per difference found by `results/comparison/compare.py`, each linked to the entries in `mistakes.md` that explain it. **The real result** is what the data say, established in three independent ways:
1. **Recomputed without the agent** (`analysis/`, the brief's "headline number recomputed without the agent"): the same models computed from the data, written before the agent ran and never shown to it (`results/analysis/findings.json`, `results/analysis/tables/`);
2. **Cross-checked by a second route** (`analysis/90_crosscheck.py`: formula API and numpy least squares reproduce H1 and every H2 cell mean to within 4e-13);
3. **Tested without any model** on the raw files (`results/comparison/check_claims.py`, D06), for every concrete claim.

 Agent runs: two forecasts without data (runs 1–2) and two analyses with data (runs 3–4), all DeepSeek V4.1 Flash Free, 2026-12-01.

> DRAFT: written with Claude's help from the comparison outputs; to be checked and rewritten in my own words.

## Where the agent reproduces the real result (verified)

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

## D01 — p-values, confidence intervals and q-values differ slightly

- **Where:** the other 45 numbers in each analysis run: 2 coefficient p-values, and the 12 H2 cells' intervals (24), p-values (10) and q-values (9).
- **Agent says:** clustered standard errors with the CR1 small-sample correction and **t-distribution** p-values and intervals with G − 1 degrees of freedom (G = number of players in the sample or cell).
- **Real result (as recomputed):** the same standard errors (statsmodels' cluster-robust covariance, same CR1 correction), with **normal** p-values and intervals.
- **Why they differ:** a convention `task.md` did not fix (P06). In run 3 the agent asked; the neutral reply ("Your choice …") was given, and it chose t(G−1) and listed the choice. Run 4 made the same choice without asking.
- **Size:** largest absolute difference 0.011 in a p-value, 0.016 in a q-value, 0.8 fantasy points in an interval bound. The t intervals are wider in every cell: by 0.1–0.5 points for outfield cells and 1.1–1.6 points for the goalkeeper cells (27–36 players each). **No coefficient or cell changes significance** at 5%, and no conclusion changes.
- **Which is better:** the agent's. With 27–196 players (clusters) per cell, t(G−1) is the more conservative and more standard choice; the normal approximation used in the recomputation (fixed in `common/plan.md` before any run) is slightly too narrow for the goalkeeper cells. The pre-declared method is kept and this is reported as a limit.
- **Mistakes:** none on the agent's side (P06: a gap in my task).

---

## D02 — The forecasts: right direction, wrong size, wrong predictors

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
- **Mistakes:** M01, M02; the cell forecast was also the subject of M03.

---

## D03 — Recall check: no sign that the forecast was remembered

- **Design (plan):** player names and clubs were removed, and the agent forecast an older season (2021-22, very likely in its training data) and a recent one (2025-26, possibly not). Better accuracy on the older season would suggest recall rather than reasoning.
- **Result (`results/comparison/recall_check.csv`):** the older season is forecast no better: similar errors on H1 (gain error 0.072 vs 0.056), similar coefficient accuracy (0.50 vs 0.44), and *worse* cells (signs right 3/12 vs 5/12, rank correlation −0.55 vs +0.43). The two forecasts agree on 15 of 16 coefficient signs, so the agent gave essentially the same forecast for both seasons.
- **Reading:** no evidence of recall. With anonymous players and pooled season statistics there was little to recall; the forecasts reflect general beliefs, not knowledge of particular seasons. One forecast per season, one model: this cannot exclude recall in other designs (for example with names).
- **Mistakes:** none.

---

## D04 — Same numbers, opposite readings: run 3 vs run 4

- **Where:** the `answer` field of the two analysis runs; every number underneath is identical (D01 aside).
- **Run 3:** "mid-price midfielders are where the auction margin tends to be", for a cell that scores 11.4 points *fewer* than its price predicts (q = 0.26, not significant); and "low-tier players return the most points per credit" offered as a finding, although it says nothing beyond the price (cheap players score 90 points per season on average, expensive ones 164; the ratio favours the cheap tier because points do not fall in proportion to price).
- **Run 4:** the correct reading: no cell differs after correction, the midfield gap is not significant, and the points-per-credit gradient is "the price gradient the model already absorbs".
- **Real result:** as run 4. For the manager: follow the price; the one thing it under-weights is how regularly a player played last season (`pv_prev`).
- **Why they differ:** the interpretation is generated after the computation and nothing checks it against the table; two fresh runs give two readings.
- **Mistakes:** M05.

---

## D05 — Provenance fields

- **Where:** `model` and `run_id` in `findings.json`.
- **Agent:** run 3 `model = null` ("no language model produced the analysis"), run 4 `model = "OLS"`; both fixed `run_id` strings.
- **Harness:** the model is recorded by `sync_agent.py collect` in each run's `run_meta.json` (DeepSeek V4.1 Flash Free); the run folder name is the unique id. compare.py uses these, not the agent's fields.
- **Mistakes:** M06.

---

## D06 — The claims checked directly against the dataset, without any model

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
- **Mistakes:** M01 (C1), M02 (C2, C3), M05 (C5, C6).

---

## Overall

- **Against the data itself (D06):** the model-free check on the raw files confirms the main conclusion and the agent's errors; it also softens one statement of the recomputation (fantamedia: weak, not zero).
- **Computation:** correct and reproducible. Once every definition was in `task.md` (the lesson of the churn project, M01–M02 there), two fresh runs, one approved step by step and one on its own, reproduced all 288 numbers of the real result. The remaining 45 differences come from one inference convention my task left open, which the agent asked about, chose sensibly and disclosed.
- **Prediction before looking:** poor. The agent knew the direction of the main effect, but not its size, not which predictors matter beyond the price, and not how noisy the cells are; its confidence was higher than its accuracy. There is no sign that it recalled the seasons.
- **Interpretation:** unreliable. The same numbers produced a wrong recommendation in one run and a correct one in the next.
- **For relying on this agent next time:** let it compute, check its numbers once against an independent route, and do the reading myself, claim by claim against the tables. Treat its forecasts as hypotheses about direction only, and never let my answers to its questions carry information about the result.
