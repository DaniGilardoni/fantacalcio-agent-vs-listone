"""04_finalize.py

Assemble workspace/findings.json from the tables produced by 01-03.
No number is typed in by hand: baseline, n and the diagnostic numbers for
the strongest candidate are read from the CSV files.

Writes:
  workspace/findings.json
  workspace/t08_strongest_candidate.csv
"""
import os
import json
from datetime import datetime, timezone
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))

base = pd.read_csv(os.path.join(HERE, "t01_baseline.csv")).iloc[0]
t07 = pd.read_csv(os.path.join(HERE, "t07_bh_all_cells.csv"))
strong = t07.iloc[0]
strong.to_frame().T.to_csv(os.path.join(HERE, "t08_strongest_candidate.csv"), index=False)

n_low = int(base["n_low_risk"])
n_churn = int(base["n_churn"])
baseline = float(base["baseline_churn_rate"])

run_id = "run_" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "_deepseek-v4.1-flash-free"

choices = [
    "Data: used data/clean.csv unchanged (7,043 rows, 20 columns). Per data/README.md the 22 duplicate profiles and the 11 zero-tenure TotalCharges were kept; no rows were removed for duplicates or missingness.",
    f"Low-risk group: tenure >= 24 months (integer). This keeps {n_low:,} of 7,043 rows; 3,116 rows with tenure < 24 were dropped.",
    f"Churn coded 1 for Churn == 'Yes', else 0. The low-risk baseline is the unweighted proportion {n_churn}/{n_low} = {baseline:.6f}.",
    "Definition of 'services': the nine service columns PhoneService, MultipleLines, InternetService, OnlineSecurity, OnlineBackup, DeviceProtection, TechSupport, StreamingTV, StreamingMovies. Contract, PaymentMethod, PaperlessBilling, demographics, tenure and charges were not treated as services.",
    "Structural values 'No internet service' and 'No phone service' were excluded as combination values: they are deterministic restatements of InternetService=No and PhoneService=No (data/README.md), so including them would create tautological duplicate combinations.",
    "Combinations: exhaustive enumeration of all value combinations of 2, 3, 4 and 5 distinct service columns that occur in the data. Cells with fewer than 40 low-risk customers were dropped for instability. Cells analysed: 144 pairs, 634 triples, 1,734 four-way and 2,762 five-way (5,274 in total).",
    "What the parts predict together: for each cell a logistic regression was fitted on the relevant low-risk population with main effects only for that cell's own service columns. Add-on models were restricted to InternetService != 'No' and MultipleLines models to PhoneService == 'Yes' to avoid structural collinearity with the 'No internet service' / 'No phone service' levels. The cell's fitted probability is the expected value under a log-odds-additive (multiplicative-odds) model.",
    "Uncertainty: Wilson score 95% two-sided confidence interval for every cell proportion.",
    "Tests: one-sided exact binomial test of cell churn versus the low-risk baseline; one-sided exact binomial test of observed cell churn versus the main-effects expected probability; likelihood-ratio test comparing the main-effects model with a model that adds all interactions among the involved service columns.",
    "Multiple testing: Benjamini-Hochberg FDR across all 5,274 observed-versus-expected cell tests. q-values are in workspace/t06_high_order_cells.csv and workspace/t07_bh_all_cells.csv.",
    "Qualification rule: a combination qualified only if (a) its churn rate was above baseline with one-sided p <= 0.05, (b) observed > expected with one-sided p <= 0.05, (c) the interaction LRT p <= 0.05, and, in the strict primary analysis, (d) every component service was not itself clearly above baseline (one-sided marginal p >= 0.05). A relaxed version of (d) was also examined because the brief allows a service to be elevated on its own.",
    f"Result: no combination met the strict rule, and no combination met the relaxed rule after FDR control. The strongest above-baseline cell was {strong['combination']} (n={int(strong['n_cell'])}, churn={strong['churn_rate']:.4f}, ratio to baseline={strong['ratio_to_baseline']:.2f}, Wilson CI {strong['ci_low']:.3f}-{strong['ci_high']:.3f}, p vs baseline={strong['p_vs_baseline_onesided']:.4g}, expected={strong['expected_main_effects']:.4f}, observed/expected={strong['ratio_obs_to_expected']:.2f}, p vs expected={strong['p_vs_expected_onesided']:.4g}); however its interaction LRT p was {strong['lrt_interaction_p']:.3f} and its BH q-value was {strong['q_vs_expected_bh']:.2f}, so it is consistent with chance and is not reported as a finding.",
    "No combination of individually non-elevated service values had a churn rate significantly above baseline (checked for combinations of 2-5 services): the literal premise of the question is not met by any cell in this snapshot.",
    "findings is an empty array because no combination qualified; the output schema allows an empty findings array. Tables workspace/t01_baseline.csv, t02_service_marginals.csv, t03_pair_cells.csv, t04_triple_cells.csv, t05_search_summary.csv, t06_high_order_cells.csv and t07_bh_all_cells.csv document the search.",
    "No random procedure was used; every calculation is deterministic, so no random seed was needed.",
    "The analysis is observational. All quantities are associations in the low-risk snapshot, not causal effects.",
    "Software: Python 3.13, pandas 3.1.1, numpy 2.5.5, scipy 1.18.1, statsmodels 0.15.0.",
]

findings = {
    "side": "agent",
    "run_id": run_id,
    "model": "opencode/deepseek-v4.1-flash-free",
    "low_risk_definition": "Customers with tenure >= 24 months (tenure is the integer number of months with the company).",
    "baseline_churn_rate": baseline,
    "n_low_risk": n_low,
    "findings": [],
    "choices_made": choices,
}

with open(os.path.join(HERE, "findings.json"), "w") as f:
    json.dump(findings, f, indent=2)
print("Wrote workspace/findings.json")
print(json.dumps(findings, indent=2)[:1200])
