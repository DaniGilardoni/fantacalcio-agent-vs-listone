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
