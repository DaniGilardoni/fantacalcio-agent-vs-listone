# Plan

> Written before looking at any churn numbers. Changes after that point are dated and explained at the bottom.

## Product X for customer Y with features Z

- **X — product:** a churn diagnosis report.
- **Y — customer:** the telco's retention manager, who has budget for **one** campaign.
- **Z — features:** which service combinations are associated with unusually high churn among customers who look low-risk.

## Research question

Among customers who look low-risk, which combinations of services are associated with a churn rate clearly above that group's baseline, even though each service on its own is not?

Observational data: associations only, no causal claims.

## Low-risk definition

- Low-risk = tenure ≥ **24** months (value in `common/config.toml`, `[low_risk] tenure_cutoff_months`).
- Fixed on 2026-11-29, before seeing any churn figure from this dataset. Reasons:
  1. **Contract structure.** The longest contract in the data is two years, and EU telecom law caps consumer commitment periods at 24 months (European Electronic Communications Code, Directive (EU) 2018/1972, Art. 105). A customer with tenure ≥ 24 months has outlasted even the longest commitment and has chosen to stay at least once; "low-risk" therefore means "has already passed a renewal decision", a definition that does not depend on this dataset's churn rates.
  2. **Literature on tenure and retention.** Cohort retention rates typically rise with tenure, because customers with a high propensity to churn leave early (Fader & Hardie, 2007, *How to Project Customer Retention*, J. Interactive Marketing 21(1); Fader, Hardie, Liu, Davin & Steenburgh, 2018, J. Interactive Marketing 43). Survival analyses of telecom churn describe the same shape: high hazard in the first months, then a decline and a stable phase. Customers past 24 months are past that early high-risk phase.
  3. **Group size.** A higher cutoff (e.g. 36 months) shrinks the low-risk group, so more service combinations fall into very small cells and my own analysis loses power to check the agent. 24 months keeps the group as large as the contract argument allows.
- Deliberately **not** used: published tenure/churn curves computed on this same IBM Telco dataset (common in online notebooks), since that would choose the cutoff from the data's own results.
- Robustness check (decided now, run later): repeat the main analysis with a 36-month cutoff and report whether the flagged combinations hold.

## Theory

Written on 2026-11-30, after the results; it states the reasoning behind the question and is checked against the results, not used to choose them.

- **Why long-tenure customers still leave.** Past the 24-month commitment, a customer stays because switching is costly or the offer is still good. Churn among them should therefore come from two forces: **price exposure** (a large monthly bill that a competitor can undercut) and **low switching costs** (few add-ons that tie the customer to the provider).
- **Why a combination could matter beyond its parts.** Some bundles could combine both forces: fibre with several phone lines raises the bill (price exposure), while missing protective add-ons (online security, backup, tech support) leaves nothing that is hard to move elsewhere (low switching cost). If the forces reinforce each other, the bundle should churn more than its parts predict: a positive interaction.
- **What the results say about it.** The single-service signals fit the theory well: the elevated services are fibre (price) and the missing add-ons (switching cost). The bundle part of the theory is only weakly supported: the two pairs with a positive interaction add about one percentage point over what their parts predict, and the effect depends on the scale and on the comparison group (agent E3 runs). Among long-tenure customers, price exposure and missing add-ons act mostly **additively**, not as hidden bundles.

## Test

Fixed 2026-11-29, before running my own analysis (see the change log for what I had seen by then). Scripts: `analysis/10_…`, `20_…`, `30_…`.

1. **Low-risk group and baseline.** Tenure ≥ 24 months; baseline = churn rate of that group, with a 95% Wilson interval.
2. **Single services.** For each of the nine service columns (PhoneService, MultipleLines, InternetService, OnlineSecurity, OnlineBackup, DeviceProtection, TechSupport, StreamingTV, StreamingMovies) and each value: n, churn rate, ratio to baseline, Wilson CI. Reported for context; **not** used as a filter.
3. **Pairs.** Every pair of values from two different service columns. Pairs that are not real combinations are dropped before testing: a pair whose customers are exactly those of one of its two singles (e.g. `InternetService=No` & `OnlineSecurity=No internet service`), and pairs that select exactly the same customers as an earlier pair.
4. **Minimum cell size.** Only pairs with n ≥ `min_cell_size` (30) are tested; smaller cells are kept in the tables with a `small_cell` flag and never reported as findings.
5. **Two tests per eligible pair.**
   - *Above baseline:* exact one-sided binomial test of the pair's churn count against the baseline rate.
   - *Combination beyond its parts* (my definition of "even though each service on its own is not"): logistic regression of churn on the two service indicators and their product, within the low-risk group; one-sided Wald test that the interaction coefficient is > 0. A positive interaction means the pair churns more than the two services' separate associations predict together. If a 2×2 cell has no churners or only churners, the interaction is not estimable and the pair is not tested.
6. **Multiple comparisons.** Benjamini–Hochberg false-discovery-rate control at α = 0.05, applied separately to each family of tests (all eligible pairs). Chosen over Bonferroni because there are hundreds of correlated tests and the goal is a short, reliable list for one campaign, not zero false positives at any cost.
7. **Confidence intervals.** 95% Wilson score intervals: well behaved for small n and rates near 0 or 1, unlike the normal approximation.
8. **"Clearly above baseline, as a combination"** = n ≥ 30, **and** BH-adjusted p < 0.05 for being above baseline, **and** a positive interaction with BH-adjusted p < 0.05.
9. **Robustness.** Repeat with a 36-month cutoff (`20_combinations.py --cutoff 36`).

## What would prove me wrong

- No pair passes step 8: the high-churn pairs are explained by their single services (additive), so there is no "hidden" combination for the campaign.
- Qualifying pairs exist but vanish at the 36-month cutoff: the pattern is fragile.
- Qualifying pairs rest on cells just above n = 30 with wide intervals: the evidence is too thin for a campaign decision.

## Agent comparison

- Agent side: **OpenCode only**, opened in `agent/`. Models: GLM-5.3-Flash Free, and DeepSeek V4.1 Flash Free for the cross-model check; fallback GPT-OSS 20B via Ollama inside OpenCode. One fresh session per run; the exact model is recorded at collection.
- Design (brief idea 8, "many agents, one question"): the same task in several fresh sessions and with both free models; differences between runs are measured in `results/comparison/run_variation.csv`.
- Dropped: one-shot API runs (Gemini via AI Studio). See change log.
- Expected failure: after slicing a small low-risk group by service combinations, some cells hold only a handful of customers; an agent may report extreme churn rates from tiny cells as real patterns (small samples, multiple comparisons).
- How I will check: my own analysis in `analysis/` (written without the agent), compared in `results/comparison/`.

## Follow-up experiments (declared 2026-11-29, before running them)

Declared after the first agent run and my own analysis were complete. They test the agent, not my analysis: my analysis stays fixed as the reference and is not changed in response to any result below. Every run is collected and reported, including runs where the agent agrees with me. The main comparison (run 1) stays the main result; these experiments are reported in a separate section.

### E1 — Run-to-run and cross-model variation

- **Question:** given the identical task, do fresh agent sessions reach the same answer?
- **Design:** `agent/task.md` and `agent/AGENTS.md` unchanged from run 1. Two more fresh DeepSeek V4.1 Flash Free sessions, and one or two GLM-5.3-Flash Free sessions if that model is available. One session per run, prompt "Do the task in task.md.", Plan mode first, then Build once the plan is read. Collected with `common/scripts/sync_agent.py collect`.
- **Known difference from run 1:** run 1 went straight to Build mode; these runs start in Plan mode, as the brief prescribes. The two effects (Plan mode and a fresh draw) cannot be separated; this is stated, not hidden.
- **Measured:** low-risk n and baseline; how each run reads "even though each service on its own is not"; combination sizes searched; minimum cell size; number of combinations claimed and which ones; any claim from a cell under 30 customers. `results/comparison/run_variation.csv` and the pairwise overlap of claimed sets.
- **Prediction:** all runs agree on n = 3,927 and the 14.29% baseline; at least one run reads the clause differently from run 1, or searches a different scope.
- **What would contradict it:** every run reproduces run 1's reading, scope and result (then the agent is consistent on this task, which is itself a finding).

### E3 — Clarified task

- **Question:** is the gap between the agent and me caused only by the ambiguous clause (mistake M01)?
- **Design:** the same task with one sentence added that defines the clause, and nothing else changed: *"A combination qualifies when its churn rate is clearly above the low-risk baseline and also higher than its services' churn rates would predict together (the combination adds risk beyond its parts); a service may be elevated on its own."* The sentence states the definition only: no method, no expected result, nothing about cell sizes. Two fresh DeepSeek V4.1 Flash Free sessions (the same model as run 1, so the task is the only change), Plan mode first. Stored as separate runs marked `variant: clarified`.
- **Prediction (if M01 is right):** the agent claims `MultipleLines=Yes & InternetService=Fiber optic` and `PhoneService=Yes & OnlineBackup=No`, possibly with others it finds in its wider search.
- **What would contradict it:** with the clarified task the agent still claims none of my two pairs. Then the gap is not only the definition, and I compare methods step by step (test, correction, minimum cell size, scope) to find the rest.
- **Partial outcomes:** one of the two pairs, or different pairs: each is inspected against my tables and explained in `why_different.md`.

### Results of E1 and E3 (2026-11-29)

**Update 2026-11-30:** after the daily cap reset, the second E3 run was completed (`run_20261130T170601Z_DeepSeek-V4.1-Flash-Free_clarified`, again Build mode only); see the E3 bullet below. The GLM run of E1 was not possible: GLM-5.3-Flash Free was unavailable on 2026-11-30 as well, so E1 measures variation within one model only.

**Runs completed on 2026-11-29: one per experiment, not the two planned.** E1: one extra DeepSeek run (`run_20261129T144742Z_DeepSeek-V4.1-Flash-Free`). E3: one clarified run (`run_20261129T150129Z_DeepSeek-V4.1-Flash-Free_clarified`). The second E3 run and the GLM run were stopped by OpenCode's free-tier daily cap ("Free limit reached") on 2026-11-29 around 16:20; GPT-OSS was not an option (it needs 16 GB of memory, this laptop has 8 GB). Both sessions also ran entirely in Build mode, so the planned Plan-first condition was not met. The findings below therefore rest on one run each and are reported as such.

- **E1, prediction held in part.** As predicted, the numbers matched exactly (3,927 customers, 14.29% baseline). Against the prediction, the agent read the key clause the same way as run 1 (a filter on single services) and again claimed nothing. What changed was the scope: combinations of 2 to 6 services instead of 2 to 3, a minimum cell of 30 instead of 50, 9,935 cells tested instead of 1,052. On this task the agent is consistent in its reading and its answer, and inconsistent in its search choices.
- **E3, prediction held in part (the "partial outcome" foreseen above).** Given the definition, the agent used the same method as mine (a logistic interaction against the additive prediction) and found exactly my two pairs with identical figures: n 1,336 and 1,091, churn 26.9% and 22.4%, predicted-without-interaction 26.0% and 21.5%, interaction significant after BH over the pairs (q 0.036 and 0.026; mine 0.039 and 0.023). It did **not** claim them, because it added two stricter checks of its own: BH over all 790 pairs **and** triples (q 0.17 and 0.13), and alternative definitions of "predicted together", under which one pair's excess turns negative (multiplicative relative risk, additive risk). This confirms M01: the gap in runs 1 and 2 came from the clause, not from the arithmetic. The remaining gap is a difference in how strict the evidence must be.
- **E3, second run (2026-11-30): the two E3 runs disagree with each other.** The second run found the same two cells (same n and churn) but built the "predicted together" model differently, on restricted populations (internet users for add-ons, phone customers for MultipleLines), dropped the structural "No internet service" values, set a minimum cell of 40 and corrected over 5,274 combinations of 2 to 5 services. Under those choices the expected rates are 26.5% and 21.8%, and the interaction is not significant for the fibre pair even before correction (LRT p 0.21; 0.043 for the backup pair). It also kept the strict single-service filter as its primary rule although the clarified task allows elevated services. So with the clause defined, the agent's result still depends on modelling choices it makes alone, and my two pairs depend on the choice of comparison group as well as on the scale.
- **What this does not change:** my analysis keeps its pre-declared method (pairs, logistic scale, BH over pairs). The agent's scale point is recorded as an interpretation: my two pairs are real on the logistic scale and small in practice (about +0.9 percentage points over the prediction), and they are not robust to the choice of scale.

## Change log

| Date | Change | Why |
|---|---|---|
| 2026-11-30 | Three rules added to `agent/AGENTS.md` (from M01, M02, M03) | As the brief asks after each mistake. Added after all agent runs, so no run used them |
| 2026-11-30 | E1 closed without the GLM run | GLM-5.3-Flash Free unavailable again; E1 therefore covers variation within DeepSeek only |
| 2026-11-30 | Theory section written | After the results, stated as such; checked against them, not used to choose them |
| 2026-11-30 | `min_cell_size = 30` confirmed | Never binding in practice: no service pair in the low-risk group has between 1 and 29 customers |
| 2026-11-30 | Second E3 run completed after the daily cap reset | Planned run; result recorded under E3 |
| 2026-11-29 | E1 and E3 closed with one run each (planned: two DeepSeek runs for E3, one or two GLM runs for E1) | OpenCode's free daily cap stopped further sessions ("Free limit reached", about 16:20); GPT-OSS needs 16 GB and this laptop has 8 GB; OpenCode Go is paid and not on the approved list. Results recorded above with the shortfall stated |
| 2026-11-29 | Follow-up experiments E1 (variation across fresh runs and models) and E3 (clarified task) declared, with predictions | Run 1 showed a gap explained by one ambiguous clause; E3 tests that explanation, E1 measures how stable the agent's answer is. Declared before running either; my analysis is not changed |
| 2026-11-29 | First agent run done with DeepSeek V4.1 Flash Free instead of GLM-5.3-Flash Free | GLM returned "Model is unavailable" twice in the session; switched to the other approved free model, as the brief prescribes |
| 2026-11-29 | Test fixed (steps 1–9 above): interaction-based definition of "combination", BH correction, Wilson CIs, logistic regression with interaction terms | Chosen before running my own analysis. Disclosure: by then I had seen the first agent run's summary (low-risk n = 3,927, baseline ≈ 14.3%, no combination meeting its own stricter criterion). That run showed the result hinges on how "not elevated on its own" is defined; I chose the interaction definition because it is the statistical meaning of "the combination matters beyond its parts", not to obtain a different answer. My code was written with help from Claude (Anthropic) in this repository, never shown to the agent |
| 2026-11-29 | API runs dropped; agent side is OpenCode only | A one-shot API call cannot run code, so the model would have to estimate rates by reading ~7,000 rows as text: not a fair test of an analysis agent. In practice the free tier also failed: `gemini-3.6-flash` returned 503/429 on every attempt (2 runs × 6 attempts), so no API run ever completed and no API result was seen |
| 2026-11-29 | API model switched from `gemini-3.8-flash` to `gemini-3.6-flash` | 3.8 overloaded on the free tier (503 UNAVAILABLE, then 504 even on a one-line test); no 3.8 run completed, so no result was seen before switching. Also observed: requesting `gemini-3.5-flash` was answered by `gemini-3.6-flash` (silent re-routing), so 3.6 is requested by its own name |
| 2026-11-29 | Blank TotalCharges set to 0 in cleaning | Expected only for tenure-0 customers (not yet billed, so 0 is the true value); 01_clean.py counts and logs them and stops if any non-blank value is non-numeric; these customers are outside the ≥24-month group |
| 2026-11-29 | Low-risk cutoff set to tenure ≥ 24 months (robustness: 36) | Contract length + EECC Art. 105 + retention literature; fixed before any churn numbers |
| 2026-11-29 | API model set to `gemini-3.8-flash` | Newest Flash text model on the AI Studio key; fixed before any run |
