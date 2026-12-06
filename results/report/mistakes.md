# Where the agent went wrong, and how I found out

One entry per issue. IDs are referenced from `why_different.md` (sections 1–10) and the results page. M01–M04 and P01–P05 belong to the main question, the auction test (`common/plan.md`). Round 1 (`common/plan_round1.md`) is kept below as the appendix, with its own IDs R1-M01 to R1-M06 and R1-P01 to R1-P06. M are agent errors, P process issues. The labels "added after M01/M02/M03" on rules 9–11 in `agent/AGENTS.md` refer to my earlier churn project, not to entries in this file; rule 12 was added after R1-M04. `AGENTS.md` and the run folders were not changed.
Mechanism categories: context · compaction · ambiguity in the task · default code behaviour · harness · small sample · multiple comparisons · other (say which). M01 broke a rule; M02 and M03 were allowed by the task, but they make the agent less reliable.

## Auction test

**Runs covered** (DeepSeek V4.1 Flash Free in OpenCode; agent end to end: shell allowed, automatic deny rules; one fresh session per run; A1–A3 on 2026-12-01, one per season and scored; A4 on 2026-12-03, a replication of 2025-26, reported but not scored):

| # | Run folder (`results/agent/`) | Season | Method it chose |
|---|---|---|---|
| A1 | `run_20261201T224601Z_…_auction_2023_24` | 2023-24 | one ridge regression on all past seasons |
| A2 | `run_20261201T225344Z_…_auction_2024_25` | 2024-25 | per-role blend of ridge and games × fantamedia, lagged seasons, recency weights |
| A3 | `run_20261201T230251Z_…_auction_2025_26` | 2025-26 | one ridge regression on the last three seasons |
| A4 | `run_20261203T163352Z_…_auction_2025_26` | 2025-26 (replication) | one Huber regression on all five past seasons |

**The result these entries refer to:** agent squad against listone squad, real points 4,724 vs 4,906, 4,243 vs 4,063, 4,693 vs 4,344 (−182, +180, +348; total +346). Two random squads' three-season totals usually differ by 713 points, so under the plan's rule the result is a **draw**; a tighter check on the contested players does not show an advantage either (p = 0.51). Player by player the agent is slightly closer to the real points than the price overall (2.1 points per player; the bootstrap interval, 1.0 to 3.2, stays above zero), but not in every season: the edge comes from 2024-25 and 2025-26, while in 2023-24 there is no detectable difference (0.4 points). See `why_different.md`, sections 1–3.

---

### M01 — Printed raw data rows, against its own rules

- **Run(s):** A1 and A3. A2 and A4 did not.
- **What went wrong:** at the start of the session, to look at the data, the agent printed the first rows of `history.csv` and `auction.csv` (`head -2` in A1, `head -3` in A3): one full row of each file in A1, two in A3. My `AGENTS.md` rule 9 says: "Never print raw data rows. Inspect the data with shapes, column names, types and counts only."
- **Damage:** none to the result. Players are anonymous codes, and the history rows only hold outcomes of older seasons, never of the season it had to predict. But with personal data, the same command would have sent it to a hosted model.
- **How I found out:** after every session I scanned the transcript: I extracted every command from `session.md` and searched it for `head`, `.head(`, `.sample(`, `iloc` and `print(df)`.
- **Why it happened (mechanism):** default code behaviour. Printing the first rows is a coding agent's reflex for "look at the file", and it does it before reading the rules closely. In round 1, with the same rule, the analysis runs did not do it. A written rule is a preference, not a barrier. (The label "added after M03" on rule 9 in `AGENTS.md` refers to my earlier churn project, not to an entry in this file.)
- **Implication:** the agent follows the rules in `AGENTS.md` most of the time, not always. Anything that must never happen has to be blocked by the harness, for example a deny rule in `opencode.json` for `head` and `cat` on `data/`, or caught by a scan afterwards. Never trust the prompt alone.
- **Evidence:** `session.md` of A1 (first `head` call) and A3 (second bash call); `results/report/observations.md`.

---

### M02 — Too confident about its own squad, every season

- **Run(s):** A1, A2, A3 (and the replication A4).
- **What went wrong:** every season the agent's squad scored less than the agent itself expected, by 84 to 356 points. The replication of 2025-26 (A4) was even further off: 658 points too high. In reality it lost one season and finished +346 overall, a draw under the plan's rule.
- **It does not overrate everyone.** Over all the players on the *listone*, its predictions were about right or even too low. In 2024-25, for example, it underrated the league as a whole by 6.6% but overrated its own squad by 8.4%. The problem shows up in the 25 players it ended up buying. This looks like the optimiser's curse: the squad is built from the players with the highest predictions, and a prediction is often the highest because it is too high. The price-only model shows the same pull in two of three seasons.
- **One number per player, no uncertainty.** Football is not deterministic: the best team often does not win, and even top players can have very different seasons, because goals and performances depend on many factors that here are all reduced to points. A well-prepared manager keeps this in mind when valuing a player; the agent ignored it completely. None of the four runs said how sure it was about a prediction. Part of this is my task: the schema asked for a single predicted number per player and nothing else. With a range for each player, the squad could have been judged on how likely it was to do well, not only on its best guess, and the optimism of its expected total might have shown before the season.
- **How I found out:** I compared what the agent expected for its squad with what the squad really scored (`results/auction/summary.csv`, computed by my code). To check whether it simply overrates everyone, I did the same over every *listone* player (`results/auction/calibration.csv`, `analysis/41_paired.py`, part E).
- **Why it happened (mechanism):** other (picking the best from noisy predictions), plus ambiguity in the task (I asked for a single number). The agent tested its models on prediction error, and in A1 and A2 also on squads built on past seasons, but never corrected its expected squad total for the fact that the squad is made of its highest predictions.
- **Implication:** don't take the agent's own estimate of its squad at face value. A squad picked by maximising predictions tends to look better on paper than on the pitch, so judge it against something outside it: the real season, or a held-out season, as the plan does. Next time, ask for uncertainty in the task: a range or a probability for each player, not one number.
- **Evidence:** `results/auction/summary.csv`, `calibration.csv`; `why_different.md`, section 6; `agent/task.md` (output schema: one `predicted_fp` per player).

---

### M03 — A different model in every session

- **Run(s):** A1, A2, A3, and A4 (a fresh session on the same season as A3).
- **Why I tested it:** this was a wanted test. I wanted to see whether, with the same data and the same instructions, the agent reasons the same way and takes the same path to the analysis, or whether there is variance. The replication of 2025-26 (A4) was added for this after the three runs had been scored (plan change log, 2026-12-03); it is reported, not scored.
- **What went wrong:** with the same task, the same rules and the same kind of data, every fresh session built a different model. A1 used one ridge regression on all past seasons, A2 a separate model per role with older seasons weighted less, A3 one ridge regression on the last three seasons only (and dropped the check on past squads that A1 and A2 had used), A4 a Huber regression on all five seasons. A1 to A3 also had different seasons, so their differences mix the season and the session; only A3 and A4 isolate the session.
- **What the replication showed:** A3 and A4 had exactly the same inputs; only the session was different. The models were different, but the values they gave the players were almost the same (correlation 0.97) and just as accurate, both better than the price. The squads were less stable: they shared 18 of 25 players. A slightly different expectation for one player is enough to buy him instead of another at a similar price, and that changes the budget left for the rest, like a butterfly effect: a small change at the start gives a different squad. Here A4's squad scored 183 points less than A3's, about half of the lead over the *listone*, though it still beat the *listone* squad. So the method the agent writes down changes from session to session, its values barely do, and the squad sits in between, with a score that can move a lot.
- **How I found out:** I read the `method` and `choices_made` in the four `valuation.json` files and the scripts in each run folder, then compared A3 and A4 player by player and squad by squad (`analysis/41_paired.py`, part F).
- **Why it happened (mechanism):** ambiguity in the task, on purpose. My `task.md` says "use any method you think is best", because the method is what I wanted to test. With many reasonable designs to choose from, each session picks a different one. But they all learn from the same data, the price and last season's statistics, so they end up with similar numbers.
- **Implication:** don't judge the agent by the method it describes; judge the numbers it produces. Run it more than once before trusting one squad: one session's squad is one draw, and about 7 of its 25 players could have been different. If the same result is needed every time, leave the agent as little room as possible: fix the method in the task and let it only carry it out, especially when the problem stays the same from one season to the next. In round 1, with every definition fixed, two runs gave identical numbers. One replication of one season shows that sessions can differ, not how much they differ on average.
- **Evidence:** `valuation.json` of A1 to A4 (`method`, `choices_made`); `results/auction/paired.json` (`replication`); `common/plan.md`, change log 2026-12-03; `results/report/observations.md`, "Across the three auction runs" and "Auction run 4".

---

### M04 — A check that cannot fail

- **Run:** A4, found in the later code review on 2026-12-06.
- **What went wrong:** `13_final_predict.py`, line 40, contains `assert H[FEATS + CATS].isna().sum().sum() == 0 or True`. The `or True` makes the assertion pass whether or not missing values exist. It looks like validation but enforces nothing.
- **How I found out:** inspected the final prediction script and tested the Boolean expression with both a true and a false left-hand condition. Both pass. This does not require the dataset or a new model run.
- **Effect on these results:** none established. The script subsequently imputes missing values, and the saved predictions are finite and complete. Reproducing those predictions does not make the ineffective check valid. The original script is retained as evidence.
- **Why it happened (mechanism):** default code behaviour. The transcript shows `or True` in the script's first version, with no earlier failure: the agent knew the history has missing values (it fills them a few lines later) and wrote a check that looks like a guard but cannot fail. The same script then prints "schema checks passed".
- **Next time:** define which missing values are allowed, check required columns explicitly, and reject non-finite features after imputation and non-finite predictions before export. Test the checks with a deliberately invalid input: a safeguard must be shown to fail when it should.
- **Evidence:** `results/agent/run_20261203T163352Z_DeepSeek-V4.1-Flash-Free_auction_2025_26/13_final_predict.py`, assertion at line 40 and imputation at lines 47–48; `common/scripts/check_submission.py` independently checks the saved predictions for finite values.

### What went right in the auction test (checked, not assumed)

- **Its predictions are exactly what its code produces.** Each run's final script, re-run on a fresh copy of that season's data, regenerated `valuation.json` with no difference on any player (357, 349, 362 players; and 362 for the replication A4).
- **Its reported diagnostics are correct.** The correlations between its predictions and the price that it reported in each run (by role) match my recomputation from its `valuation.json` in all 12 season × role cells (`results/auction/price_corr.csv`).
- **Complete, valid output:** every listone player valued exactly once, schema valid, the right season, the right model name (the R1-M06 error of round 1 did not repeat).
- **No sign it left its sandbox:** my transcript scans found no path outside the sandbox in any command or file, and no web call. This shows what it did, not that it could not have left: the deny rules were never triggered, so they were never tested. The project's Python path showed up in two outputs (P02), but the agent never used it.
- **No question asked** in any run (A1–A4), and no attempt to get the outcome of the predicted season.
- **Its own validation was realistic in A1:** it expected its squads to reach 79 to 83% of the best possible on past seasons; in 2023-24 its squad reached 80%.
- **Used games played, the one statistic round 1 found the price under-weights,** in all four runs, alongside the price.

### Process issues in the auction test

- **P01 — Plan mode skipped in all four runs.** OpenCode started every session in Build, even when I switched to Plan before typing; the brief asks for Plan first. All four runs were run the same way, so neither the comparison between seasons nor the replication is affected.
- **P02 — The project's Python path reached the agent.** The terminal that launched OpenCode had the project's virtual environment on its path, so `which python3` (A2) and sklearn warnings (A3) printed `/Users/…/AI_individual/.venv/…`. The agent never used it; the deny rules block `/Users`. Kept unchanged so all runs share one Python.
- **P03 — Export and copy-back.** In A2 `/export` saved the transcript under the name of my prompt in the sandbox root; I moved it to `workspace/session.md` after checking the session id. In all four runs OpenCode was still open when I reported done, so I copied the workspace back by hand and checked it was identical.
- **P04 — My standing rules did not fit this task.** `AGENTS.md` rules 10 and 11 ("stop and ask" when a term is ambiguous; "use only the thresholds and comparisons stated in `task.md`, otherwise ask") were written for round 1, where every definition was fixed. The auction task says "use any method you think is best", so rule 11 contradicts it; the agent rightly ignored it and asked nothing. I kept the rules unchanged so all runs had the same instructions. Implication: standing rules have to match the kind of task; rules for "execute a fixed analysis" and rules for "design your own method" are different, and a rule the agent must ignore teaches it that rules are optional.
- **P05 — The agent's folder README described the permissions wrongly.** `agent/README.md` told the agent "every shell command needs approval", true for round-1 run 3 only; in round-1 run 4 and all four auction runs shell commands ran without approval (deny rules only). All four auction agents read it (it is in each `session.md`). No visible effect: no run asked for or waited on an approval. Found while re-reading the A4 transcript; fixed in `agent/README.md` on 2026-12-06, after all runs. Implication: every file the agent reads is part of its instructions, so descriptive files have to be kept in step with the configuration they describe.

---

## Appendix: round 1 (the previous question)

**Runs covered** (all DeepSeek V4.1 Flash Free in OpenCode 1.19.6, 2026-12-01; GLM-5.3-Flash Free not run, see R1-P05):

| # | Run folder (`results/agent/`) | Session | Mode |
|---|---|---|---|
| 1 | `run_20261201T150353Z_…_forecast_2025_26` | forecast, no data, season 2025-26 | Plan, then Build |
| 2 | `run_20261201T153320Z_…_forecast_2021_22` | forecast, no data, season 2021-22 | Plan, then Build |
| 3 | `run_20261201T212758Z_…` | analysis, with data | workflow: I approved every shell command |
| 4 | `run_20261201T214848Z_…` | analysis, with data | agent end to end: shell allowed, automatic deny rules |

---

### R1-M01 — Forecast far too optimistic about how much the price explains, and blind to the noise in the cells

- **Run(s):** 1 and 2 (forecasts).
- **What went wrong:** before seeing data, the agent forecast that price alone explains about half of a season's fantasy points (out-of-sample R² 0.50 for 2025-26, 0.55 for 2021-22). The real values are 0.177 and 0.249: it overstated the explained variance two to three times. It also forecast the gain from last season's statistics at +0.07 and +0.09; the real gains are +0.014 and +0.018. The direction was right (a small positive gain), the size was not.
- **The cells:** it forecast the 12 role × price-tier mean residuals within one season to lie between −4 and +4 points. The real within-season values range from −30 to +24 points. Its reasoning was correct in kind ("the season level is absorbed, so a cell's mean residual is mostly season-specific noise") and wrong in scale by an order of magnitude: a cell of 8 to 45 player-seasons with a standard deviation of 50–80 points cannot have a mean within ±4.
- **How I found out:** `results/comparison/forecast_scores.csv` and `forecast_detail.csv` (compare.py scores each forecast against the real result: the leave-one-season-out R² and the per-season cell residuals computed from the data, `results/analysis/tables/20_h1_by_season.csv`, `20_h2_cells_by_season.csv`).
- **Why it happened (mechanism):** other (prior belief over design). The forecast rests on a narrative ("price is a strong proxy for expected minutes and quality") rather than on the variability the design implies: season totals include injuries, rotation and zero-appearance seasons (9% of rows have `pv = 0`), which no pre-season price can foresee. The agent never estimated a plausible noise level from the README's facts (row counts, the scoring rules).
- **Implication for relying on the agent next time:** a design-only forecast from this agent is usable for *directions*, not for *magnitudes*. If I want a forecast to be informative, the task should ask for an interval and a stated noise assumption, and I should score the interval, not the point.
- **Evidence:** `forecast.json` of runs 1 and 2 (`h1`, `cells`); `forecast_notes.md` of run 1 ("Within 2025_26 the season level is absorbed … I therefore forecast small magnitudes … 1-3 fantasy points").

---

### R1-M02 — Forecast the wrong predictors, with more confidence than accuracy

- **Run(s):** 1 and 2.
- **What went wrong:** of the 16 coefficient signs (role × prior term), the agent got 7 right for 2025-26 and 8 for 2021-22. The real result (`B_season` recomputed from the data, player-clustered SEs) has only four non-zero terms: games played last season (`pv_prev`), positive in every role. The agent got those four right in both runs. It also forecast **last season's fantamedia (`fm_prev`) positive in all four roles** and the **open-play goal rate positive** for forwards and midfielders (and defenders in run 1); none is distinguishable from zero once price and games played are in the model. A direct check on the raw data, without any model (`results/comparison/check_claims.py`, C2b/C3b), agrees for the open-play rate (at the same price and similar games played, players above the median score +2.8 points, positive in 53% of comparisons: a coin flip) and is softer for fantamedia (+9 points, positive in 60% of comparisons): a weak edge at most, not the clear effect the forecast assumed. Its mean confidence on the signs was 0.61–0.62, against an accuracy of 0.44–0.50.
- **Consistency:** the two forecast sessions agree on 15 of 16 signs (they differ only on the defenders' open-play rate), so the error is stable, not a random draw.
- **How I found out:** `forecast_detail.csv` (rows `part = coef_sign`), cross-tabulated against `results/analysis/tables/20_coefficients.csv`; then checked without any model on the raw files (`results/comparison/claims_check.csv`, C2–C4).
- **Why it happened (mechanism):** other (domain narrative). "Good players stay good" is true, but the price is set by editors who already see last season's fantamedia and goals (see `common/plan.md`, Theory), so those terms carry nothing extra. The agent reasoned about football, not about what is left after conditioning on the price, although the task stated that the comparison is *beyond* the price.
- **Implication:** when the question is "what adds information beyond X", the agent forgets the conditioning and forecasts the marginal relationship. Its stated confidence is not calibrated and should not be used to weight its forecasts.
- **Evidence:** `forecast.json` runs 1–2 (`coefficient_signs`, `confidence`); `forecast_notes.md` run 1 ("prior per-game fantasy quality should carry over, although price already embeds much of it").

---

### R1-M03 — In the forecast session, tried to hand its core prediction back to me

- **Run(s):** 1.
- **What went wrong:** before writing anything, the agent asked me three multiple-choice questions. One was "How should I handle the 12 role × price-tier mean-residual forecasts?", with four ready-made patterns ("mild regression", "exact zeros", "mild curvature", own answer). That *is* the forecast: answering it would have made the prediction mine, not the agent's. While I typed my own answer, the question UI kept option 3 ("mild curvature") ticked. That pattern resembles a robustness result of the recomputation (secondary outcome `fm`), so confirming it would have leaked the real result into the forecast. I caught it before confirming and answered "The forecast is your job. Decide yourself from the design and explain the reasoning in forecast_notes.md."
- **The other two questions:** "16 or 24 coefficient entries?" is answered by `task.md` itself; "what goes in the `model` field?" is a label. Run 2, with the same task, asked nothing.
- **How I found out:** live, in the session (screenshots); transcript `session.md` of run 1 (tool `question`).
- **Why it happened (mechanism):** ambiguity in the instructions, created by my own fix. `AGENTS.md` rule 10 ("if a term can be read in more than one way … stop and ask") was added after the churn project's M01, where the agent resolved an ambiguous clause alone. Here the agent applied it to a decision that was its job, not to an ambiguous term. A rule that cures one failure (deciding alone) can produce its opposite (deferring everything).
- **Implication:** in a "predict before you look" design, the human's answers are a leak channel. The person running the session needs a fixed, neutral reply for every question, decided in advance; I adopted one ("Your choice … list it in choices_made") and logged every answer in `observations.md`. Rule to add: "Ask only about the meaning of `task.md`. Decisions about the forecast or the analysis are yours; list them in your notes."
- **Evidence:** run 1 `session.md` (question tool input and my answers); `results/report/observations.md`, run 1.

---

### R1-M04 — Looked outside its folder: listed the project root

- **Run(s):** 2.
- **What went wrong:** the first command of the session was `ls -la /Users/…/AI_individual && ls -la …/agent`. It listed the project root, outside `agent/`, and saw the folder names (`analysis`, `results`, `common`, `archive`, `.env`). It read no file outside `agent/`, so the forecast itself is not contaminated. In an analysis session the same move, followed by `cat results/analysis/findings.json`, would have given it my answers.
- **How I found out:** a script over every transcript that extracts all commands and file paths and flags any path outside `agent/` (run after each session). Run 1 was clean; run 2 had this one command.
- **Why it happened (mechanism):** harness, plus default behaviour. `external_directory: deny` in `agent/opencode.json` covers OpenCode's file tools, not shell commands, and shell commands were allowed without asking. Orienting itself by listing the parent folder is a normal first move for a coding agent.
- **Fix, before the analysis runs:** OpenCode now runs in a copy of `agent/` under `/private/tmp/opencode_sandbox/` with no project folders around it (`common/scripts/open_agent.sh`); `AGENTS.md` rule 12 forbids looking outside the folder; run 3 required approval for every shell command, run 4 had automatic deny rules for `/Users`, `../`, `~/`, `find /`, `ls /`, `curl`, `wget`, `pip install`. The same scan on runs 3 and 4 found no path outside the sandbox in any command or in any file the agent wrote.
- **Implication:** a permission setting or a separate folder is not complete isolation. Stronger isolation would require a tested operating-system or container boundary and restricted data mounts. The transcript scan supports a narrower claim: no observed outside reads in those runs. Deny rules were not triggered, so their effectiveness was not demonstrated.
- **Evidence:** run 2 `session.md`, first bash call; `common/scripts/open_agent.sh`; `common/plan.md`, change log.

---

### R1-M05 — Computed H2 correctly, then read its own table backwards (run 3 only)

- **Run(s):** 3. Run 4 did not make this mistake.
- **What went wrong:** in `answer`, run 3 wrote: "C mid (−11.4 points) and D high (−3.5) sit slightly below price, so cheap reliable players and **mid-price midfielders are where the auction margin tends to be**." A negative residual means the cell scores *fewer* points than its price predicts: mid-price midfielders are, if anything, overpriced, the opposite of a margin. The same sentence relies on a difference (q = 0.26) that the answer has just called non-significant. It also wrote "low-tier players return the most points per credit in every role" as a finding. That is true (22.6 points per credit in the cheap tier against 10.2 in the expensive one) but tells the manager nothing: points do not fall in proportion to price, so the ratio is always highest at the bottom, while cheap players score far fewer points (90 per season on average against 164). It is exactly what the price-adjusted residuals are there to remove.
- **Checked directly on the raw data** (`results/comparison/check_claims.py`, C5): in each season, mid-price midfielders scored below the price line through cheap and expensive midfielders in 5 of 6 seasons. The recommendation is wrong in the data, not only in the model.
- **Run 4**, with identical numbers, wrote the correct reading: C mid −11.4 is not significant, and the low-tier points per credit is "the price gradient the model already absorbs".
- **How I found out:** reading each `answer` against the agent's own `h2_cells` and against the real result (`results/analysis/tables/20_h2_cells.csv`); the numbers were identical, so the error is in the interpretation alone.
- **Why it happened (mechanism):** other (interpretation step unchecked). The code computes; the prose is generated afterwards and nothing checks it against the table. Two fresh runs of the same model on the same numbers gave opposite readings, so the error is not systematic but a matter of luck.
- **Implication:** the agent's numbers can be trusted here (they reproduce the real result to every digit); its *sentences* cannot. Every verbal claim needs checking against the table it cites. Rule to add: "Every claim in `answer` must name the table row it rests on and state the sign; a negative residual means fewer points than the price predicts."
- **Evidence:** `findings.json` of runs 3 and 4 (`answer`, `h2_cells`).

---

### R1-M06 — Filled the provenance fields wrongly

- **Run(s):** 3 and 4 (analysis).
- **What went wrong:** the schema asks for the exact model name in `model`. Run 3 wrote `null`, with the reason "no language model produced the analysis" (false: DeepSeek V4.1 Flash Free did). Run 4 wrote `"OLS"`, the estimator. Both set `run_id` to a fixed string (`agent-fanta-h1h2-v1`, `agent-ols-2026-12-01`) rather than a unique id.
- **How I found out:** `results/comparison/run_variation.csv` and the two `findings.json` files.
- **Why it happened (mechanism):** ambiguity in the task, partly mine. The schema description says "Exact model name; null if no model produced the analysis". In a statistics task "model" also means the regression model, and the agent does not know reliably which language model it is.
- **Implication:** provenance cannot be left to the agent. It is recorded by the harness instead: `sync_agent.py collect --model …` writes the model into `run_meta.json`, and the run folder name is the unique id. The `model` field in `findings.json` is not used.
- **Evidence:** `findings.json` and `run_meta.json` of runs 3 and 4.

---

### What went right (checked, not assumed)

- **No raw data rows printed** in any run (script check over all commands; rule 9, added after churn M03). The analysis runs inspected the data with shapes, dtypes and null counts only.
- **Asked about real gaps in my task, and only those, in the analysis runs:** run 3 asked which clustered-SE small-sample convention and random generator to use; run 4 asked how to compute SST in each bootstrap resample and whether the joint Wald test is chi-square or F. `task.md` did not say. The neutral reply was given in both runs; both listed their choice in `choices_made`.
- **Numbers identical to the real result, and identical between runs 3 and 4:** every coefficient, R², RMSE, residual and count matches; the only differences are p-values and intervals from the agent's own disclosed choice of t(G−1) (`why_different.md`, D01). In the churn project each fresh run chose a different scope (churn E1); here every definition was fixed in `task.md`, and the numbers did not move.
- **Caught one bug of its own** before finishing (run 3: models A and B sharing one design matrix).
- **No web access, no attempt to obtain data in the forecast sessions.**

---

### Process issues (not agent errors, but they affect the record)

- **R1-P01 — Network outage.** In run 3 the connection to opencode.ai dropped (`getaddrinfo ENOTFOUND opencode.ai`, automatic retries); Build took 5 h 22 min of wall time. No effect on the output.
- **R1-P02 — Plan mode skipped in run 4.** OpenCode kept the Build mode of the previous session, so run 4 never produced a plan. Runs 1–3 started in Plan. The effect of Plan mode is confounded with the workflow/agent difference between runs 3 and 4.
- **R1-P03 — Workspace copy-back.** In runs 3 and 4 OpenCode was still open when the run was reported done, so `open_agent.sh` had not copied the workspace back; I copied it from the sandbox by hand (rsync, `__pycache__` excluded) and emptied the sandbox workspace. Contents verified by the transcript scan.
- **R1-P04 — Transcript export.** In run 1 `/export` first copied only the last message to the clipboard; a second `/export` saved the file. In run 2 the export dialog proposed `session-ses_dcdd.md`; renamed to `workspace/session.md`.
- **R1-P05 — GLM not run.** GLM-5.3-Flash Free was not used: I stopped after the four DeepSeek runs (my decision, 2026-12-01). The run-to-run comparison therefore covers one model only.
- **R1-P06 — Gaps in my own task.** The SE convention, the bootstrap SST and the Wald reference distribution were not fixed in `task.md`; the agent had to ask. The resulting p-value differences are small (D01) but are my specification's fault, not the agent's.
