# Where the agent went wrong, and how I found out

One entry per issue. IDs (M01, M02, …) are referenced from `why_different.md`.
Mechanism categories: context · compaction · ambiguity in the task · default code behaviour · small sample · multiple comparisons · other (say which).

> DRAFT: written with Claude's help from the run's outputs and the comparison; to be checked against the session transcript and rewritten in my own words. Entries marked TODO need my own reading of `session.md`.

Runs covered (all DeepSeek V4.1 Flash Free, 2026-11-29): run 1 `run_20261129T124603Z_…` and run 2 `run_20261129T144742Z_…` on the main task; E3 `run_20261129T150129Z_…_clarified` on the clarified task.

---

## M01 — Decided the meaning of the question's key clause on its own, and that choice decided the answer

- **Run(s):** `results/agent/run_20261129T124603Z_DeepSeek-V4.1-Flash-Free`
- **Combination:** `MultipleLines=Yes & InternetService=Fiber optic`, `PhoneService=Yes & OnlineBackup=No`
- **What went wrong:** the task asks for combinations elevated "even though each service on its own is not". The agent turned this into a strict filter (a service is "elevated on its own" if its Wilson CI lies above baseline) and therefore excluded every combination containing such a service, concluding that no combination answers the question. `AGENTS.md` rule 5 says "ask before deviating, and list every analysis choice": it **listed** the choice (good) but did **not ask**, although this single choice determines the result. Under my interaction-based reading two pairs qualify (D01, D02).
- **How I found out:** comparison of the two sides (`results/comparison/comparison.csv`: both pairs `analysis_only`), then re-applying the agent's own definition to my tables: 0 of my 63 above-baseline pairs survive it, so the gap is fully explained by the definition, not by an error in the numbers. **Tested in E3:** with one sentence defining the clause, the agent found exactly my two pairs with identical figures. Run 2 read the clause the same way as run 1, so the reading is a stable default of the agent, not a one-off. The second E3 run even kept the strict filter as its primary rule despite the clarifying sentence, so the default survives an explicit instruction.
- **Why it happened (mechanism):** ambiguity in the task. The clause is underspecified, and the agent filled the gap with a defensible but consequential default instead of stopping to ask. It also ran a sensitivity check with an alternative rule (37 cells qualify) and then dismissed that alternative itself.
- **Implication for relying on the agent next time:** the agent's statistics can be trusted more than its reading of the question. Any definitional choice that can flip the answer must be fixed in the task, or the agent must be forced to ask. Rule to add to `AGENTS.md`: "If a term in task.md can be read in more than one way and the reading could change the result, stop and ask before computing."
- **Evidence:** run 1 `findings.json` (`choices_made` items 5, 9, 12); run 2 `findings.json` (items 9 and 10); E3 `findings.json` (notes of both findings); `results/comparison/comparison.csv` and `comparison_clarified.csv`; `results/analysis/tables/10_single_services.csv`, `20_pairs_tested.csv`.

---

## M02 — Expanded the scope and set its own thresholds without asking

- **Run(s):** `results/agent/run_20261129T124603Z_DeepSeek-V4.1-Flash-Free`
- **Combination:** `InternetService=Fiber optic & OnlineSecurity=No & TechSupport=No` (example of the wider scope)
- **What went wrong:** without asking, the agent (a) searched combinations of up to 3 services (up to 5 in exploration), (b) extended a robustness check to all 16 categorical columns including demographics and contract, (c) chose its own minimum cell sizes (n ≥ 50, and n ≥ 30 in exploration), and (d) added a practical threshold (ratio ≥ 1.5) to "clearly above baseline". All were reported in `choices_made`, none were requested. **The pattern repeats in every run:** run 2 searched 2 to 6 services with a minimum of 30 (9,935 cells instead of 1,052); in E3 the agent decided on its own to correct over pairs and triples together and to require the interaction on four different scales, which is why it did not claim the two pairs it had found. The second E3 run fitted its comparison model on restricted populations, dropped the structural values and corrected over 5,274 combinations of up to 5 services; under those choices the fibre pair's interaction is not significant even before correction. Each run sets its own scope, comparison group and bar for evidence, and the two E3 runs reach the same verdict by different routes.
- **How I found out:** reading `choices_made` of all three runs side by side and the comparisons (`D03`, `agent_only`; E1 and E3 in `why_different.md`).
- **Why it happened (mechanism):** ambiguity in the task (no stated combination size, cell-size or effect-size threshold) plus default agent behaviour: it is eager to be thorough and fills gaps with its own conventions.
- **Implication:** outputs from different runs or models will differ in scope and strictness unless the task fixes them; comparisons across runs need these choices pinned down. Not every such choice is bad: the E3 scale check is a fair point that weakens my own result. The problem is that the agent made it silently and let it decide the verdict. Rule to add: "Use only the combination size, thresholds and corrections stated in task.md; if none are stated, ask before choosing."
- **Evidence:** run 1 `findings.json` (`choices_made` items 7, 6, 11) and `tables/03_combination_scan_all.csv`; run 2 `findings.json` (items 7 and 11); E3 `findings.json` (choices on multiplicity and robustness; `table_12_joint_bh.csv`).

---

## M03 — Every run printed raw data rows into the hosted model's context before doing anything else

- **Run(s):** all three: `run_20261129T124603Z_…`, `run_20261129T144742Z_…`, `run_20261129T150129Z_…_clarified`
- **What went wrong:** the first command of every session was `head -3 data/clean.csv`, which sends the header and the first customer rows to the model provider. Later steps also printed slices of its own tables to the screen. A script check counted 15, 8 and 14 transcript lines that look like raw data rows. `AGENTS.md` did not forbid it, and the data are fictional with the customer ID already removed, so no privacy rule of the brief was broken, but the agent never asked whether looking at rows was acceptable.
- **What went right:** no run read or wrote any file outside `agent/` (no absolute path outside the folder, no `../`); every run reported the low-risk filter with rows before, after and the reason in its `choices_made` (7,043 → 3,927, 3,116 dropped); the data copy stayed byte-identical to `common/data/derived/clean.csv` after each run. Row counts were reported in the write-up rather than printed after every single filter, so `AGENTS.md` rule 3 was followed in substance, not to the letter.
- **How I found out:** a script over the three `session.md` files that lists tool calls, file paths and the commands that can print rows, and counts row-like lines without displaying them (so the check itself did not expose data); plus a byte comparison of the data copy.
- **Why it happened (mechanism):** default code behaviour: inspecting the first rows is the standard first move of any data-analysis script, and nothing in the instructions told the agent otherwise.
- **Implication for relying on the agent next time:** with real personal data this default would leak rows to a hosted provider on the first tool call. Rule to add to `AGENTS.md`: "Never print raw rows; inspect data with shapes, column names, dtypes and counts only."
- **Evidence:** the first `bash` call in each run's `session.md`; check script output recorded on 2026-11-30. Before submission the two raw rows in each transcript (8 lines in all) were replaced by the marker `[raw data row removed before submission]`; nothing else in the transcripts was changed.

---

## Process issues during the session (not agent errors, but they affect the record)

- **P01 — Model outage.** GLM-5.3-Flash Free failed twice ("Model is unavailable") before producing anything; the whole analysis was done by DeepSeek V4.1 Flash Free in the same session. The run is recorded under DeepSeek. Earlier, the Gemini API runs failed on every call (503/429) and were dropped (see `common/plan.md` change log).
- **P02 — Plan mode skipped, in every run.** All three sessions ran in Build mode from the start (the transcripts show only Build turns), so there was never a plan to approve before the agent ran code, although the plan required Plan first for E1 and E3. The effect of Plan mode therefore remains untested.
- **P03 — Transcript saved outside the workspace.** The exported transcript landed in `agent/` instead of `agent/workspace/`; moved by hand before collection. A stray empty file `agent/GLM-5.3-Flash` was deleted. The agent's data copy was verified unchanged (byte-identical to `common/data/derived/clean.csv`).
- **P04 — Isolation gap found and fixed before the run.** OpenCode treats the whole git repository as its workspace, so opening it in `agent/` alone would have exposed `analysis/`. Fixed with `common/scripts/open_agent.sh` and `agent/opencode.json` before any agent session.
- **P05 — Free-tier daily cap.** On 2026-11-29 around 16:20 OpenCode stopped the next session with "Free limit reached". The second E3 run and the GLM run of E1 could not be done; GPT-OSS was not an option (16 GB needed, 8 GB available); OpenCode Go is paid and not on the brief's approved list. Both experiments rest on one run each.
