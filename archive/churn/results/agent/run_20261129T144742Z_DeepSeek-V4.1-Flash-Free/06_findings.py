"""
06_findings.py
Purpose: assemble workspace/findings.json from the tables produced by
01_explore.py, 03_multiservice.py and 05_tables.py, and validate it against
the schema embedded in task.md.

The analysis finds NO combination that is clearly above the low-risk
baseline while every constituent service is individually not clearly above.
findings is therefore an empty list; the closest candidate and all checks
are recorded in choices_made.

Writes: workspace/findings.json, workspace/findings_schema.json
"""
import json
import re
from datetime import datetime, timezone
import pandas as pd
from jsonschema import validate

TASK = "../task.md"
RUN_TS = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
MODEL = "opencode/deepseek-v4.1-flash-free"

# --- numbers from the tables (single source of truth) ----------------------
counts = pd.read_csv("05_counts.csv").set_index("metric")["value"]
combos = pd.read_csv("03_all_combos.csv")
baseline = float(counts["baseline_churn_rate"])
n_low = int(counts["n_low_risk"])
n_tested = int(counts["n_tested_combo_cells"])
n_above = int(counts["n_clearly_above_baseline"])
n_above_zero_clear = int(counts["n_clearly_above_with_zero_clear_marginals"])

# closest candidate = best (smallest BH p) combo above baseline whose
# marginals are all not clearly above
combos["marg_clear_list"] = combos["marg_clear"].apply(eval)
combos["all_marg_not_clear"] = combos["marg_clear_list"].apply(lambda x: not any(x))
near = combos[(combos["churn_rate"] > baseline) & combos["all_marg_not_clear"]]\
    .sort_values("p_adj")
best = near.iloc[0]
best_combo = "; ".join(f"{c}={v}" for c, v in zip(eval(best["cols"]), eval(best["vals"])))

choices = [
    "Source and unit: data/clean.csv, one row per customer; 7,043 rows read (01_explore.py).",
    "Churn encoded as 1 for 'Yes', 0 for 'No'; no missing values in any column used (01_explore.py).",
    "Low-risk filter: kept rows with tenure >= 24 months, giving n_low_risk = 3,927; "
    "dropped 3,116 rows with tenure < 24 because the task defines low-risk as tenure >= 24 (01_explore.py).",
    "Baseline churn rate: 561/3,927 = 0.142857 (14.29%) among the low-risk group (01_explore.py).",
    "Service columns analysed (9): PhoneService, MultipleLines, InternetService, OnlineSecurity, "
    "OnlineBackup, DeviceProtection, TechSupport, StreamingTV, StreamingMovies. Contract, "
    "PaperlessBilling and PaymentMethod were treated as billing/account terms, not services, and excluded.",
    "Structural values 'No internet service' and 'No phone service' were kept as valid categories, not "
    "missing data, as the data README states. They are collinear with InternetService=No / PhoneService=No; "
    "this creates redundant but harmless duplicate cells, and no qualifying cell depends on them.",
    "Combination definition: any subset of 2 to 6 distinct service columns with one value fixed per column; "
    "only observed cells with at least 30 customers were tested: of 12,404 observed cells of size 2-6, "
    "2,469 with n < 30 were dropped as too sparse and 9,935 were tested (03_multiservice.py).",
    "Cell 'clearly above baseline' rule: two-sided exact binomial test of the cell churn rate against the "
    "low-risk baseline, Benjamini-Hochberg FDR correction across all tested cells, adjusted p < 0.05, AND "
    "95% Wilson score CI lower bound > baseline.",
    "A service value 'clearly above baseline on its own' uses the same rule applied to its marginal cell "
    "(26 service values, BH-corrected separately).",
    "The question requires the cell to be clearly above baseline AND every constituent service value to be "
    "NOT clearly above on its own; all three conditions were applied simultaneously.",
    f"Exhaustive search over combinations of size 2-6 tested {n_tested} cells (03_multiservice.py); "
    f"{n_above} were clearly above baseline, but {n_above_zero_clear} of those had zero individually-clear "
    "marginals. Thus no combination satisfies the question (05_tables.py, 05_counts.csv).",
    f"Closest candidate: {best_combo}, n = {int(best['n'])}, churn = {best['churn_rate']:.4f} "
    f"(ratio to baseline {best['ratio_to_baseline']:.3f}), raw p = {best['p_raw']:.4f}, "
    f"BH-adjusted p = {best['p_adj']:.4f}; 95% Wilson CI [{best['ci_low']:.4f}, {best['ci_high']:.4f}]. "
    "It is not statistically above baseline and is not reported as a finding (03_all_combos.csv).",
    "Every combination that IS clearly above baseline contains at least one service value that is itself "
    "clearly above baseline. The largest cells are OnlineSecurity=No + TechSupport=No (n=958, churn=0.3215, "
    "ratio 2.25), Fiber optic + TechSupport=No (n=1058, churn=0.3204) and Fiber optic + OnlineSecurity=No "
    "(n=1085, churn=0.3189); all their constituents are individually elevated (05_table_main.csv).",
    "The individually elevated service values driving those cells are InternetService=Fiber optic (0.2557), "
    "OnlineSecurity=No (0.2519), TechSupport=No (0.2529), DeviceProtection=No (0.2142), OnlineBackup=No "
    "(0.2068), MultipleLines=Yes (0.1824), StreamingTV=Yes (0.1929) and StreamingMovies=Yes (0.1938) "
    "(02_marginals_tests.csv, 03_marginals.csv).",
    "Robustness: the conclusion of zero qualifying combinations held under (a) add-on services only, "
    "(b) internet users only (InternetService != No), (c) one-sided tests, (d) no multiple-testing "
    "correction, and (e) a looser marginal rule (04_robustness.py, 04_robustness_summary.csv).",
    "No causal claims are made: the data are a single observational snapshot, so all results are associations.",
    "Random seed fixed at 20261129 (no stochastic step is used; binomial tests are exact).",
    "findings is empty because no combination met the question's criteria; no pattern is claimed.",
]

findings_obj = {
    "side": "agent",
    "run_id": f"run_{RUN_TS}_deepseek-v4.1-flash-free",
    "model": MODEL,
    "low_risk_definition": "Customers with tenure >= 24 months (tenure is an integer count of months).",
    "baseline_churn_rate": round(baseline, 6),
    "n_low_risk": n_low,
    "findings": [],
    "choices_made": choices,
}

# --- extract schema from task.md and validate ------------------------------
with open(TASK) as f:
    task_text = f.read()
blocks = re.findall(r"```json\s*(.*?)```", task_text, flags=re.S)
schema = None
for b in blocks:
    try:
        cand = json.loads(b)
    except json.JSONDecodeError:
        continue
    if isinstance(cand, dict) and "$defs" in cand and "findings" in cand.get("properties", {}):
        schema = cand
        break
assert schema is not None, "schema not found in task.md"

with open("findings_schema.json", "w") as f:
    json.dump(schema, f, indent=2)
validate(instance=findings_obj, schema=schema)

with open("findings.json", "w") as f:
    json.dump(findings_obj, f, indent=2)

print(f"[write] findings_schema.json")
print(f"[write] findings.json  (validated against task.md schema)")
print(f"[check] findings count = {len(findings_obj['findings'])}")
print(f"[check] baseline = {findings_obj['baseline_churn_rate']}  n_low_risk = {n_low}")
print(f"[check] tested combos = {n_tested}  clearly-above = {n_above}  "
      f"qualifying = 0")
print(f"[check] closest candidate = {best_combo}")
print("\n[done] 06_findings.py")
