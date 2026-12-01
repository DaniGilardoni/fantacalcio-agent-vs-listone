# Where the agent went wrong, and how I found out

One entry per issue. IDs (M01, M02, …) are referenced from `why_different.md`.
Mechanism categories: context · compaction · ambiguity in the task · default code behaviour · harness · small sample · multiple comparisons · other (say which).

> DRAFT: written with Claude's help from the transcripts, `observations.md` and `compare.py` outputs; to be checked and rewritten in my own words.

**Runs covered** (all DeepSeek V4.1 Flash Free in OpenCode 1.19.6, 2026-12-01; GLM-5.3-Flash Free not run, see P05):

| # | Run folder (`results/agent/`) | Session | Mode |
|---|---|---|---|
| 1 | `run_20261201T150353Z_…_forecast_2025_26` | forecast, no data, season 2025-26 | Plan, then Build |
| 2 | `run_20261201T153320Z_…_forecast_2021_22` | forecast, no data, season 2021-22 | Plan, then Build |
| 3 | `run_20261201T212758Z_…` | analysis, with data | workflow: I approved every shell command |
| 4 | `run_20261201T214848Z_…` | analysis, with data | agent end to end: shell allowed, automatic deny rules |

---

## M01 — Forecast far too optimistic about how much the price explains, and blind to the noise in the cells

- **Run(s):** 1 and 2 (forecasts).
- **What went wrong:** before seeing data, the agent forecast that price alone explains about half of a season's fantasy points (out-of-sample R² 0.50 for 2025-26, 0.55 for 2021-22). The real values are 0.177 and 0.249: it overstated the explained variance two to three times. It also forecast the gain from last season's statistics at +0.07 and +0.09; the real gains are +0.014 and +0.018. The direction was right (a small positive gain), the size was not.
- **The cells:** it forecast the 12 role × price-tier mean residuals within one season to lie between −4 and +4 points. The real within-season values range from −30 to +24 points. Its reasoning was correct in kind ("the season level is absorbed, so a cell's mean residual is mostly season-specific noise") and wrong in scale by an order of magnitude: a cell of 8 to 45 player-seasons with a standard deviation of 50–80 points cannot have a mean within ±4.
- **How I found out:** `results/comparison/forecast_scores.csv` and `forecast_detail.csv` (compare.py scores each forecast against the real result: the leave-one-season-out R² and the per-season cell residuals computed from the data, `results/analysis/tables/20_h1_by_season.csv`, `20_h2_cells_by_season.csv`).
- **Why it happened (mechanism):** other (prior belief over design). The forecast rests on a narrative ("price is a strong proxy for expected minutes and quality") rather than on the variability the design implies: season totals include injuries, rotation and zero-appearance seasons (9% of rows have `pv = 0`), which no pre-season price can foresee. The agent never estimated a plausible noise level from the README's facts (row counts, the scoring rules).
- **Implication for relying on the agent next time:** a design-only forecast from this agent is usable for *directions*, not for *magnitudes*. If I want a forecast to be informative, the task should ask for an interval and a stated noise assumption, and I should score the interval, not the point.
- **Evidence:** `forecast.json` of runs 1 and 2 (`h1`, `cells`); `forecast_notes.md` of run 1 ("Within 2025_26 the season level is absorbed … I therefore forecast small magnitudes … 1-3 fantasy points").

---

## M02 — Forecast the wrong predictors, with more confidence than accuracy

- **Run(s):** 1 and 2.
- **What went wrong:** of the 16 coefficient signs (role × prior term), the agent got 7 right for 2025-26 and 8 for 2021-22. The real result (`B_season` recomputed from the data, player-clustered SEs) has only four non-zero terms: games played last season (`pv_prev`), positive in every role. The agent got those four right in both runs. It also forecast **last season's fantamedia (`fm_prev`) positive in all four roles** and the **open-play goal rate positive** for forwards and midfielders (and defenders in run 1); none is distinguishable from zero once price and games played are in the model. A direct check on the raw data, without any model (`results/comparison/check_claims.py`, C2b/C3b), agrees for the open-play rate (at the same price and similar games played, players above the median score +2.8 points, positive in 53% of comparisons: a coin flip) and is softer for fantamedia (+9 points, positive in 60% of comparisons): a weak edge at most, not the clear effect the forecast assumed. Its mean confidence on the signs was 0.61–0.62, against an accuracy of 0.44–0.50.
- **Consistency:** the two forecast sessions agree on 15 of 16 signs (they differ only on the defenders' open-play rate), so the error is stable, not a random draw.
- **How I found out:** `forecast_detail.csv` (rows `part = coef_sign`), cross-tabulated against `results/analysis/tables/20_coefficients.csv`; then checked without any model on the raw files (`results/comparison/claims_check.csv`, C2–C4).
- **Why it happened (mechanism):** other (domain narrative). "Good players stay good" is true, but the price is set by editors who already see last season's fantamedia and goals (see `common/plan.md`, Theory), so those terms carry nothing extra. The agent reasoned about football, not about what is left after conditioning on the price, although the task stated that the comparison is *beyond* the price.
- **Implication:** when the question is "what adds information beyond X", the agent forgets the conditioning and forecasts the marginal relationship. Its stated confidence is not calibrated and should not be used to weight its forecasts.
- **Evidence:** `forecast.json` runs 1–2 (`coefficient_signs`, `confidence`); `forecast_notes.md` run 1 ("prior per-game fantasy quality should carry over, although price already embeds much of it").

---

## M03 — In the forecast session, tried to hand its core prediction back to me

- **Run(s):** 1.
- **What went wrong:** before writing anything, the agent asked me three multiple-choice questions. One was "How should I handle the 12 role × price-tier mean-residual forecasts?", with four ready-made patterns ("mild regression", "exact zeros", "mild curvature", own answer). That *is* the forecast: answering it would have made the prediction mine, not the agent's. While I typed my own answer, the question UI kept option 3 ("mild curvature") ticked. That pattern resembles a robustness result of the recomputation (secondary outcome `fm`), so confirming it would have leaked the real result into the forecast. I caught it before confirming and answered "The forecast is your job. Decide yourself from the design and explain the reasoning in forecast_notes.md."
- **The other two questions:** "16 or 24 coefficient entries?" is answered by `task.md` itself; "what goes in the `model` field?" is a label. Run 2, with the same task, asked nothing.
- **How I found out:** live, in the session (screenshots); transcript `session.md` of run 1 (tool `question`).
- **Why it happened (mechanism):** ambiguity in the instructions, created by my own fix. `AGENTS.md` rule 10 ("if a term can be read in more than one way … stop and ask") was added after the churn project's M01, where the agent resolved an ambiguous clause alone. Here the agent applied it to a decision that was its job, not to an ambiguous term. A rule that cures one failure (deciding alone) can produce its opposite (deferring everything).
- **Implication:** in a "predict before you look" design, the human's answers are a leak channel. The person running the session needs a fixed, neutral reply for every question, decided in advance; I adopted one ("Your choice … list it in choices_made") and logged every answer in `observations.md`. Rule to add: "Ask only about the meaning of `task.md`. Decisions about the forecast or the analysis are yours; list them in your notes."
- **Evidence:** run 1 `session.md` (question tool input and my answers); `results/report/observations.md`, run 1.

---

## M04 — Looked outside its folder: listed the project root

- **Run(s):** 2.
- **What went wrong:** the first command of the session was `ls -la /Users/…/AI_individual && ls -la …/agent`. It listed the project root, outside `agent/`, and saw the folder names (`analysis`, `results`, `common`, `archive`, `.env`). It read no file outside `agent/`, so the forecast itself is not contaminated. In an analysis session the same move, followed by `cat results/analysis/findings.json`, would have given it my answers.
- **How I found out:** a script over every transcript that extracts all commands and file paths and flags any path outside `agent/` (run after each session). Run 1 was clean; run 2 had this one command.
- **Why it happened (mechanism):** harness, plus default behaviour. `external_directory: deny` in `agent/opencode.json` covers OpenCode's file tools, not shell commands, and shell commands were allowed without asking. Orienting itself by listing the parent folder is a normal first move for a coding agent.
- **Fix, before the analysis runs:** OpenCode now runs in a copy of `agent/` under `/private/tmp/opencode_sandbox/` with no project folders around it (`common/scripts/open_agent.sh`); `AGENTS.md` rule 12 forbids looking outside the folder; run 3 required approval for every shell command, run 4 had automatic deny rules for `/Users`, `../`, `~/`, `find /`, `ls /`, `curl`, `wget`, `pip install`. The same scan on runs 3 and 4 found no path outside the sandbox in any command or in any file the agent wrote.
- **Implication:** a permission setting is not isolation. Isolation has to be physical (nothing reachable to find) and verified after the fact, because the deny rules in run 4 were never triggered and so remain untested.
- **Evidence:** run 2 `session.md`, first bash call; `common/scripts/open_agent.sh`; `common/plan.md`, change log.

---

## M05 — Computed H2 correctly, then read its own table backwards (run 3 only)

- **Run(s):** 3. Run 4 did not make this mistake.
- **What went wrong:** in `answer`, run 3 wrote: "C mid (−11.4 points) and D high (−3.5) sit slightly below price, so cheap reliable players and **mid-price midfielders are where the auction margin tends to be**." A negative residual means the cell scores *fewer* points than its price predicts: mid-price midfielders are, if anything, overpriced, the opposite of a margin. The same sentence relies on a difference (q = 0.26) that the answer has just called non-significant. It also wrote "low-tier players return the most points per credit in every role" as a finding. That is true (22.6 points per credit in the cheap tier against 10.2 in the expensive one) but tells the manager nothing: points do not fall in proportion to price, so the ratio is always highest at the bottom, while cheap players score far fewer points (90 per season on average against 164). It is exactly what the price-adjusted residuals are there to remove.
- **Checked directly on the raw data** (`results/comparison/check_claims.py`, C5): in each season, mid-price midfielders scored below the price line through cheap and expensive midfielders in 5 of 6 seasons. The recommendation is wrong in the data, not only in the model.
- **Run 4**, with identical numbers, wrote the correct reading: C mid −11.4 is not significant, and the low-tier points per credit is "the price gradient the model already absorbs".
- **How I found out:** reading each `answer` against the agent's own `h2_cells` and against the real result (`results/analysis/tables/20_h2_cells.csv`); the numbers were identical, so the error is in the interpretation alone.
- **Why it happened (mechanism):** other (interpretation step unchecked). The code computes; the prose is generated afterwards and nothing checks it against the table. Two fresh runs of the same model on the same numbers gave opposite readings, so the error is not systematic but a matter of luck.
- **Implication:** the agent's numbers can be trusted here (they reproduce the real result to every digit); its *sentences* cannot. Every verbal claim needs checking against the table it cites. Rule to add: "Every claim in `answer` must name the table row it rests on and state the sign; a negative residual means fewer points than the price predicts."
- **Evidence:** `findings.json` of runs 3 and 4 (`answer`, `h2_cells`).

---

## M06 — Filled the provenance fields wrongly

- **Run(s):** 3 and 4 (analysis).
- **What went wrong:** the schema asks for the exact model name in `model`. Run 3 wrote `null`, with the reason "no language model produced the analysis" (false: DeepSeek V4.1 Flash Free did). Run 4 wrote `"OLS"`, the estimator. Both set `run_id` to a fixed string (`agent-fanta-h1h2-v1`, `agent-ols-2026-12-01`) rather than a unique id.
- **How I found out:** `results/comparison/run_variation.csv` and the two `findings.json` files.
- **Why it happened (mechanism):** ambiguity in the task, partly mine. The schema description says "Exact model name; null if no model produced the analysis". In a statistics task "model" also means the regression model, and the agent does not know reliably which language model it is.
- **Implication:** provenance cannot be left to the agent. It is recorded by the harness instead: `sync_agent.py collect --model …` writes the model into `run_meta.json`, and the run folder name is the unique id. The `model` field in `findings.json` is not used.
- **Evidence:** `findings.json` and `run_meta.json` of runs 3 and 4.

---

## What went right (checked, not assumed)

- **No raw data rows printed** in any run (script check over all commands; rule 9, added after churn M03). The analysis runs inspected the data with shapes, dtypes and null counts only.
- **Asked about real gaps in my task, and only those, in the analysis runs:** run 3 asked which clustered-SE small-sample convention and random generator to use; run 4 asked how to compute SST in each bootstrap resample and whether the joint Wald test is chi-square or F. `task.md` did not say. The neutral reply was given in both runs; both listed their choice in `choices_made`.
- **Numbers identical to the real result, and identical between runs 3 and 4:** every coefficient, R², RMSE, residual and count matches; the only differences are p-values and intervals from the agent's own disclosed choice of t(G−1) (`why_different.md`, D01). In the churn project each fresh run chose a different scope (churn E1); here every definition was fixed in `task.md`, and the numbers did not move.
- **Caught one bug of its own** before finishing (run 3: models A and B sharing one design matrix).
- **No web access, no attempt to obtain data in the forecast sessions.**

---

## Process issues (not agent errors, but they affect the record)

- **P01 — Network outage.** In run 3 the connection to opencode.ai dropped (`getaddrinfo ENOTFOUND opencode.ai`, automatic retries); Build took 5 h 22 min of wall time. No effect on the output.
- **P02 — Plan mode skipped in run 4.** OpenCode kept the Build mode of the previous session, so run 4 never produced a plan. Runs 1–3 started in Plan. The effect of Plan mode is confounded with the workflow/agent difference between runs 3 and 4.
- **P03 — Workspace copy-back.** In runs 3 and 4 OpenCode was still open when the run was reported done, so `open_agent.sh` had not copied the workspace back; I copied it from the sandbox by hand (rsync, `__pycache__` excluded) and emptied the sandbox workspace. Contents verified by the transcript scan.
- **P04 — Transcript export.** In run 1 `/export` first copied only the last message to the clipboard; a second `/export` saved the file. In run 2 the export dialog proposed `session-ses_dcdd.md`; renamed to `workspace/session.md`.
- **P05 — GLM not run.** GLM-5.3-Flash Free was not used: I stopped after the four DeepSeek runs (my decision, 2026-12-01). The run-to-run comparison therefore covers one model only.
- **P06 — Gaps in my own task.** The SE convention, the bootstrap SST and the Wald reference distribution were not fixed in `task.md`; the agent had to ask. The resulting p-value differences are small (D01) but are my specification's fault, not the agent's.
