# Why the agent's results differ from mine

One section per difference in `results/comparison/comparison.csv`, each linked to the entries in `mistakes.md` that explain it. Status as of 2026-11-29: **two agent runs on the main task** (run 1 `run_20261129T124603Z_…`, run 2 `run_20261129T144742Z_…`, both DeepSeek V4.1 Flash Free) and **two runs on the clarified task** (E3, `run_20261129T150129Z_…_clarified` and `run_20261130T170601Z_…_clarified`), against my analysis (`results/analysis/findings.json`, tenure ≥ 24 months). The D-entries compare run 1 with me; E1 and E3 below test them.

> DRAFT: written with Claude's help from the comparison outputs; to be checked and rewritten in my own words.

## Where the two sides agree (verified)

| Quantity | Agent | Me | Check |
|---|---|---|---|
| Low-risk group size | 3,927 | 3,927 | recomputed in `analysis/10_low_risk_group.py` |
| Churners / baseline | 561 / 14.29% | 561 / 14.29% | same in all three agent runs |
| `OnlineSecurity=No & TechSupport=No` | n = 958, 32.15%, not claimed | n = 958, 32.15%, above baseline but no interaction, not claimed | `comparison.csv` row |
| Under the agent's own definition, a pair above baseline whose two services are both non-elevated | none (all 234 elevated cells contain an elevated single) | none: 0 of my 63 BH-significant pairs | re-check on my tables `10_single_services.csv` + `20_pairs_tested.csv` |

The agent's arithmetic and its conclusion **under its own definition** are correct. The differences below come from definitions and scope, not from calculation errors.

---

## D01 — Fibre customers with multiple lines: qualifies for me, not reported by the agent

- **Combination:** `MultipleLines=Yes & InternetService=Fiber optic`
- **Status in comparison.csv:** analysis_only
- **Agent says:** not reported. Its rule excludes any combination containing a service that is elevated on its own (Wilson CI above baseline); both `InternetService=Fiber optic` (1.79×) and `MultipleLines=Yes` (1.28×) are elevated by that rule.
- **I find:** n = 1,336, churn 26.9% (95% CI 24.6–29.3%), 1.88× baseline; positive interaction (OR 2.08, BH q = 0.039). Holds at the 36-month cutoff (1.88×, q = 0.007).
- **Why they differ:** the task's clause "even though each service on its own is not" is ambiguous. The agent read it as a **filter on the single services** (statistical: CI above baseline ⇒ "elevated on its own"); I read it as a **property of the combination** (it churns more than its two services predict together: a positive interaction). Neither reading is wrong, and the task did not say which.
- **Practical size:** small. The pair churns only ~1 percentage point more than the no-interaction prediction (26.9% vs 26.0%); most of its excess churn is already explained by fibre alone. For the retention manager this is "fibre customers, especially with several lines", not a hidden combination.
- **Mistakes:** M01

---

## D02 — Phone customers without online backup: qualifies for me, not reported by the agent

- **Combination:** `PhoneService=Yes & OnlineBackup=No`
- **Status in comparison.csv:** analysis_only
- **Agent says:** not reported, for the same reason as D01: `OnlineBackup=No` (1.45×) is elevated on its own. Interestingly, its "closest" non-elevated cell was the mirror pair `PhoneService=Yes & OnlineBackup=Yes` (1.10×, not significant).
- **I find:** n = 1,091, churn 22.4% (95% CI 20.0–24.9%), 1.57× baseline; positive interaction (OR 2.93, BH q = 0.023). Holds at 36 months (1.54×, q = 0.028).
- **Why they differ:** same definitional split as D01. In addition, `PhoneService=Yes` covers about 90% of the group, so this pair is close to `OnlineBackup=No` alone; the interaction is driven by the small no-phone group, where lacking online backup does not raise churn.
- **Practical size:** small (22.4% vs 21.5% expected without interaction).
- **Mistakes:** M01

---

## D03 — Triples and wider searches: reported by the agent, outside my scope

- **Combination:** `InternetService=Fiber optic & OnlineSecurity=No & TechSupport=No`
- **Status in comparison.csv:** agent_only (reported, not claimed)
- **Agent says:** n = 723, churn 37.6%, 2.63×, very strong, but not an answer because all three services are elevated on their own.
- **I find:** not analysed: my plan restricts combinations to pairs.
- **Why they differ:** scope. The agent searched combinations of up to 3 services (up to 5 in an exploratory scan, and all 16 categorical columns in a robustness check), with its own minimum cell sizes (50, and 30 in the exploration). None of these choices was in the task, and none was asked about.
- **Mistakes:** M02

---

## E1 — A second fresh run on the same task: same reading, same answer, wider search

- **Run:** `results/agent/run_20261129T144742Z_DeepSeek-V4.1-Flash-Free` (DeepSeek V4.1 Flash Free, main task, Build mode throughout)
- **Prediction (plan):** same numbers; at least one difference in reading or scope.
- **Result:** same numbers (3,927 customers, 14.29%); **same reading** of the clause (a filter on single services); **same answer** (no combination qualifies; this time it reported none at all). The **scope changed**: combinations of 2 to 6 services instead of 2 to 3, a minimum cell of 30 instead of 50, 9,935 cells tested instead of 1,052. Its own check without any multiple-testing correction still found zero.
- **What it means:** on this task the agent's reading and answer are stable across fresh runs, so the gap with me is not a one-off draw. Its search choices are not stable: each run decides its own scope and thresholds (M02).
- **Limit:** one extra run, same model. The planned GLM run was blocked by the free-tier cap on 2026-11-29 and the model was unavailable on 2026-11-30, so E1 says nothing about other models.
- **Mistakes:** M02

---

## E3 — The clarified task: the agent finds my two pairs, then demands stricter evidence

- **Combination:** `MultipleLines=Yes & InternetService=Fiber optic`, `PhoneService=Yes & OnlineBackup=No`
- **Run:** `results/agent/run_20261129T150129Z_DeepSeek-V4.1-Flash-Free_clarified` (same model as run 1; the task differs by one sentence defining the clause)
- **Prediction (plan):** if M01 is right, the agent claims my two pairs.
- **Result:** it found **exactly** my two pairs with identical figures (n 1,336 and 1,091; churn 26.9% and 22.4%; 26.0% and 21.5% expected without interaction; interaction significant after BH over the pairs, q 0.036 and 0.026 against my 0.039 and 0.023), using the same method (a logistic interaction against the additive prediction). It then **did not claim them**, because it added two stricter checks of its own: BH over all 790 pairs and triples together (q 0.17 and 0.13), and three other definitions of "predicted together", under which the fibre pair's excess turns negative (relative risk −5.8 points, additive risk −2.7 points).
- **What it means:** M01 is confirmed. With the clause defined, the agent's method and numbers converge on mine; the gap in runs 1 and 2 was the reading of the question, not the arithmetic. What remains is a difference in **how strict** the evidence must be, and the agent's scale point is fair: my two pairs exist on the logistic scale I fixed in advance, are about +0.9 percentage points over the prediction, and are not robust to the choice of scale. I keep my pre-declared method and report this as a limit of the finding.
- **Second E3 run (2026-11-30):** same two cells, same n and churn, but different choices made without asking: the "predicted together" model fitted on restricted populations (internet users for the add-ons, phone customers for MultipleLines), structural values dropped, minimum cell 40, combinations of 2 to 5 services, BH over 5,274 tests. Expected rates 26.5% and 21.8% instead of 26.0% and 21.5%; interaction p 0.21 for the fibre pair and 0.043 for the backup pair **before** any correction; nothing claimed. It also kept the strict single-service filter as its primary rule, although the clarified sentence says a service may be elevated on its own.
- **What the two runs together mean:** the definition explains why runs 1 and 2 said "none" (run A converged on my numbers), but even with the definition given, the agent's answer depends on modelling choices it makes alone, and the two E3 runs make different ones. My two pairs are fragile in the same way: they depend on the scale and on the comparison group, not only on the correction.
- **Mistakes:** M01, M02

---

## Overall

- **Same data, same arithmetic, different answers to the question.** Under the agent's reading (filter on singles) there is no answer; under mine (interaction) there are two, both statistically reliable and stable across cutoffs but small in practice. Both sides agree that the high-churn groups among long-tenure customers are driven by single services that are visible on their own: fibre internet, no online security, no tech support, no online backup.
- **For the retention manager:** there is no hidden service combination worth a campaign of its own; the campaign should target the visible single-service signals (above all fibre customers without security/support add-ons).
- **The expected agent failure (reporting tiny cells) did not occur in any of the three runs.** With pairs, no cell in this group is below 30 customers; in deeper slices every run set its own minimum (50, 30, 30) and none claimed a pattern from a small cell. My hypothesis about this failure is not supported on this dataset: the agent's real weak point was the reading of an ambiguous question (M01) and self-chosen scope and thresholds (M02), not small samples.
- **Robustness of my own result:** the agent's two E3 runs showed that my two pairs depend on the scale of the interaction and on the comparison group, and do not survive a correction that also counts larger combinations. They are best read as weak, scale-dependent signals, consistent with the practical conclusion above.
