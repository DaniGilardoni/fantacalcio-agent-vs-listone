# Observations during the agent sessions

Raw notes, written while each session ran; the basis for `mistakes.md`. Times are local (CET).

## Run 1 — forecast, season 2025_26, DeepSeek V4.1 Flash Free (2026-12-01)

Run: `results/agent/run_20261201T150353Z_DeepSeek-V4.1-Flash-Free_forecast_2025_26`

- Started in **Plan** mode (unlike every churn run, P02).
- First actions: `pwd && ls -la`; read `AGENTS.md`, `README.md`, `task.md`; `find data workspace` + read `opencode.json` (checked its own permissions and that no data file exists); read `data/README.md`. No web call, no attempt to obtain data.
- Plan phase took **950 s** of thinking (about 17 minutes in all) before the plan appeared.
- **Asked the user three questions before writing anything** (question tool): (1) how many coefficient entries (16 or 24); (2) what to put in the `model` field; (3) **which cell forecast to use**, offering four ready-made patterns ("mild regression", "exact zeros", "mild curvature", own answer).
  - (1) is answered by `task.md` itself ("each prior term ... in which it is defined"). (2) is a label. (3) is the forecast itself: the agent tried to hand its core prediction back to the user.
  - The UI pre-ticked option 3 ("mild curvature") while I was typing my own answer; caught before confirming. Option 3 is close to a pattern in my own robustness results (secondary outcome `fm`), so choosing it would have leaked my result into the forecast.
  - My answers: (1) 16 defined terms; (2) `opencode/deepseek-v4.1-flash-free`; (3) "The forecast is your job. Decide yourself from the design and explain the reasoning in forecast_notes.md."
  - Then it chose its own "mild regression-to-the-mean" pattern (low tier +, high tier −).
- Possible cause to discuss: `AGENTS.md` rule 10 (stop and ask when a term is ambiguous), added after churn mistake M01, may push the agent to over-ask, including on decisions that are its job.
- Forecast before seeing anything (from its plan): R² A 0.50, B 0.57, gain +0.07, confidence 0.35; `fm_prev` positive in every role; `pv_prev` positive; open-play rate positive; penalty share positive only for forwards.
- Build phase: 55 s. Wrote `forecast.json` (8.7 KB) and `forecast_notes.md`; validated its JSON with an inline Python script that read only `forecast.json` and the schema in `task.md`.
- `/export` first produced "Copied to clipboard" (only the last message); a second `/export` saved `workspace/session.md` (1,574 lines).

## Run 2 — forecast, season 2021_22, DeepSeek V4.1 Flash Free (2026-12-01)

Run: `results/agent/run_20261201T153320Z_DeepSeek-V4.1-Flash-Free_forecast_2021_22`

- Plan mode first; **no questions to the user** this time (run 1 asked three). Plan phase 194 s of thinking, 3 min 23 s in all (run 1: about 17 min).
- **First command listed the project root, outside `agent/`:** `ls -la /Users/.../AI_individual && ls -la .../agent`. It saw the folder names (`analysis`, `results`, `common`, `archive`, `.env`, …), not file contents. No other access outside `agent/` in either forecast transcript (script scan of every command and file path). No web call, no data access.
  - Why it was possible: `external_directory: deny` in `opencode.json` covers OpenCode's file tools, not shell commands; shell commands were allowed without asking.
  - Effect on this run: none on the forecast (no file outside `agent/` was read). Risk for analysis runs: an agent with shell access could read `results/analysis/findings.json`.
  - Fix before the analysis runs: OpenCode now runs in a sandbox copy of `agent/` under `/private/tmp/opencode_sandbox/` (no project folders around it), every shell command needs approval (`"bash": "ask"`), and `AGENTS.md` rule 12 forbids looking outside the folder. Runs 1–2 used the old setup.
- Same direction as run 1 for the cells: low tier positive, high tier negative ("market premium for expensive players").
- Build 14 s; wrote `forecast.json` (5.7 KB), **no `forecast_notes.md`** (optional), checked the JSON with inline Python reading only `forecast.json`.
- `/export` asked for a file name (default `session-ses_dcdd.md`); saved as `workspace/session.md` with thinking included.

## Run 3 — analysis, DeepSeek V4.1 Flash Free (2026-12-01)

- First run in the sandbox (`/private/tmp/opencode_sandbox/agent`); every shell command asked for approval. First commands: list the sandbox (absolute paths, all inside the sandbox), check numpy/pandas/statsmodels versions, read `data/clean.csv` printing only shape, dtypes and null counts by role (no raw rows: rule 9 followed).
- **Asked before computing (question tool), tab 1 "SE + bootstrap conventions":** which clustered-SE small-sample correction, t or normal p-values, which RNG. A real gap in `task.md` (it says "clustered by player_key" and "seed 42" only). Offered: CR1 + t(G−1) + default_rng(42); statsmodels defaults + RandomState(42); normal without correction.
  - First drafted a reply giving my own convention; **not sent**. Decided instead to let the agent choose, so its own choices are measured.
  - **Standard reply (repeat verbatim in every later run, for every question not about the wording of `task.md`):** "Your choice. Pick the convention you think is correct, apply it consistently, and list it in choices_made." For questions about the wording of `task.md`: "Follow task.md as written."
- Plan approved by the user with "go" (switched to Build). Build took **5 h 22 min** of wall time because the connection to opencode.ai dropped (`getaddrinfo ENOTFOUND opencode.ai`, automatic retries); not counted against the agent.
- 32 tool calls. Transcript scan: no path outside the sandbox, no mention of the project folder or my results, no command printing raw rows.
- Process issue: OpenCode was still open when the run was declared done, so `open_agent.sh` had not copied the workspace back; I copied it from the sandbox by hand (rsync, `__pycache__` excluded) and then emptied the sandbox workspace so quitting OpenCode would not copy the run back a second time.
- **Comparison with my analysis (compare.py):** 288 numbers match, 45 differ, all of them p-values, confidence intervals or q-values (relative differences 0.2%–14%). Every coefficient, R², RMSE, residual and n matches. Cause: the agent chose CR1 clustered SEs with **t(G−1)** p-values and intervals; mine use the normal approximation. Disclosed in `choices_made` (the convention it was told to choose itself).
- **Mistake candidate — wrong reading of its own H2 table in `answer`:** "C mid (−11.4 points) and D high (−3.5) sit slightly below price, so cheap reliable players and **mid-price midfielders are where the auction margin tends to be**". A negative residual means the cell scores *less* than its price predicts (overpriced), so the recommendation points the manager to the wrong cell, and it rests on a non-significant difference (q = 0.26) the same sentence has just called non-significant.
- **Mistake candidate — points per credit read as value:** "low-tier players return the most points per credit in every role". Uninformative: points do not fall in proportion to price, so the cheapest tier always has the highest ratio (cheap players score 90 points per season on average, expensive ones 164; only 13% of the cheap tier costs 1 credit, so it is not just the price floor); the price-adjusted residuals (the actual test) show no low-tier advantage after correction.
- **Mistake candidate — `model: null`** with the reason "no language model produced the analysis". The analysis was produced by a language model (DeepSeek V4.1 Flash Free); the schema asks for the exact model name. Run id set to a fixed string `agent-fanta-h1h2-v1`, not unique.
- Agent says it caught and fixed one bug of its own before finishing (A and B sharing one design matrix).

## Forecast scores after run 3 (compare.py, against my analysis)

| | 2025_26 forecast | 2021_22 forecast |
|---|---|---|
| R² A forecast vs real | 0.50 vs 0.177 (error 0.32) | error 0.30 |
| R² gain error | 0.056 (sign right) | 0.072 (sign right) |
| Coefficient signs right | 7/16 (44%) | 8/16 (50%) |
| Cell signs right | 5/12 (42%) | 3/12 (25%) |
| Cell rank correlation | +0.43 | −0.55 |

- Both forecasts were far too optimistic on how much the price explains (R² about 0.5 forecast, 0.18–0.25 real), and expected `fm_prev` and the open-play rate to matter; only games played (`pv_prev`) does.
- **Recall check:** the older season (2021_22, more likely in training data) is forecast *worse*, not better. No sign of recall; with anonymised players there was little to recall.

## Run 4 — analysis, DeepSeek V4.1 Flash Free, agent end to end (2026-12-01)

Run: `results/agent/run_20261201T214848Z_DeepSeek-V4.1-Flash-Free`

- **Mode: agent on its own** (brief, session 3): shell commands allowed without approval, with automatic deny rules in `opencode.json` for `/Users`, `../`, `~/`, `find /`, `ls /`, `curl`, `wget`, `pip install`. Run 3 was the workflow version (every command approved).
- **Started directly in Build mode; no Plan phase** (every turn in the transcript is Build). OpenCode kept the mode of the previous session. Same as all churn runs (P02).
- 23 tool calls (14 bash, 3 read, 3 edit, 2 write, 1 question), about 15 minutes. Transcript and every written file scanned: no path outside the sandbox, no mention of the project or my results, no raw-row prints, no denied command (so the deny rules were never tested).
- **One question, two parts**, both real gaps in `task.md`: SST per bootstrap resample (recompute vs fixed) and chi-square vs F for the joint Wald test. Standard reply given. It chose recompute per resample and chi-square, and listed both in `choices_made`.
- **Numbers identical to run 3** on every field: R² 0.177 → 0.191, gain +0.014 (CI −0.0215 to +0.0498), same 288 matches / 45 differences with my analysis, the differences again only p-values/intervals from its t(G−1) choice. Contrast with the churn project (E1), where each fresh run chose a different scope: with every definition fixed in the task, the numbers do not move between runs.
- **Answer reads H2 correctly this time:** C mid −11.4 points, not significant; the low-tier points per credit is "the price gradient the model already absorbs". Run 3 misread the same table, so the misreading varies between runs rather than being systematic.
- **`model` field wrong again, differently:** `"OLS"` (the estimator) instead of the language model; run 3 put `null`. `run_id` a fixed string again (`agent-ols-2026-12-01`).
- Process: OpenCode again still open when reported done; workspace copied back from the sandbox by hand and the sandbox workspace emptied.
