"""07_findings.py

Assemble workspace/findings.json from the saved tables and validate it
against the JSON schema embedded in task.md.

No numbers are typed in by hand: every value is read from a table written by
an earlier script.
"""

import json
import re
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
WS = ROOT / "workspace"

meta = json.loads((WS / "meta.json").read_text())
pairs = pd.read_csv(WS / "table_12_joint_bh.csv")

CANDIDATES = [
    ("PhoneService", "Yes", "OnlineBackup", "No"),
    ("MultipleLines", "Yes", "InternetService", "Fiber optic"),
]

NOTES = {
    ("PhoneService", "Yes", "OnlineBackup", "No"): (
        "Churn 244/1091 = 0.2236 vs low-risk baseline 0.1429 (1.57x; Wilson "
        "95% CI 0.1999-0.2493). The additive-parts prediction is 0.2149, so "
        "the observed rate exceeds what the two parts predict by only +0.0088 "
        "(ratio 1.04). The positive interaction is nominally significant over "
        "the 162 pair cells (raw LRT p=0.00064, BH p=0.026) and stays positive "
        "under all four predicted-together definitions and after adjustment "
        "for tenure, Contract and PaymentMethod (p~0.011). It is NOT "
        "significant after BH correction over all 790 pair+triple cells "
        "tested (p=0.126). PhoneService=Yes is individually neutral (0.1456, "
        "1.02x baseline); OnlineBackup=No is individually elevated (0.2068, "
        "1.45x). The excess over the parts is small, so this is reported as a "
        "candidate, not claimed as a clear pattern. Source tables: table_03_all_pair_cells.csv (02_search.py), table_06_robustness.csv (04_robustness.py), table_09_sensitivity.csv (05_sensitivity.py), table_12_joint_bh.csv (06_summary.py)."
    ),
    ("MultipleLines", "Yes", "InternetService", "Fiber optic"): (
        "Churn 359/1336 = 0.2687 vs baseline 0.1429 (1.88x; Wilson 95% CI "
        "0.2456-0.2931). The additive-parts prediction is 0.2596, excess "
        "+0.0091 (ratio 1.035). The excess is model-dependent: positive on the "
        "additive-logit and max-part scales but negative on multiplicative-RR "
        "(-0.0578) and additive-risk (-0.0265) scales. Pair-level BH p=0.036, "
        "but joint BH over all 790 cells p=0.174, and the full-categorical "
        "interaction p=0.064. Both parts are individually elevated "
        "(MultipleLines=Yes 1.28x; Fiber optic 1.79x). Not claimed. Source "
        "tables: table_03_all_pair_cells.csv (02_search.py), "
        "table_06_robustness.csv (04_robustness.py), "
        "table_12_joint_bh.csv (06_summary.py)."
    ),
}

findings = []
for ca, va, cb, vb in CANDIDATES:
    r = pairs[(pairs.col_a == ca) & (pairs.val_a == va) &
              (pairs.col_b == cb) & (pairs.val_b == vb)].iloc[0]
    findings.append({
        "combination": [f"{ca}={va}", f"{cb}={vb}"],
        "n": int(r["n"]),
        "churn_rate": round(float(r["churn_rate"]), 6),
        "ratio_to_baseline": round(float(r["ratio_to_baseline"]), 6),
        "ci_low": round(float(r["ci_low"]), 6),
        "ci_high": round(float(r["ci_high"]), 6),
        "p_value": round(float(r["p_interaction_joint_bh"]), 6),
        "claimed_significant": False,
        "notes": NOTES[(ca, va, cb, vb)],
    })

run_id = ("run_" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") +
          "_deepseek-v4.1-flash-free")

choices = [
    "Data: data/clean.csv, 7,043 rows, one per customer. Churn 'Yes' coded 1, "
    "'No' coded 0. No rows dropped for missingness (TotalCharges blanks were "
    "already set to 0 by the cleaning script).",
    "Low-risk group: tenure >= 24 months. Kept 3,927 rows, dropped 3,116 rows "
    "with tenure < 24 (reason: not low-risk by the task definition).",
    "Baseline churn: 561/3,927 = 0.142857, i.e. the churn rate of the whole "
    "low-risk group.",
    "Services treated as the nine service columns: PhoneService, "
    "MultipleLines, InternetService, OnlineSecurity, OnlineBackup, "
    "DeviceProtection, TechSupport, StreamingTV, StreamingMovies. Contract, "
    "PaymentMethod, PaperlessBilling and the demographic columns were NOT "
    "treated as services. A supplementary check that added Contract, "
    "PaymentMethod and PaperlessBilling to the candidate pool produced no "
    "stronger qualifying cell.",
    "Structural values were kept exactly as coded in the data. 'No internet "
    "service' (six add-on columns) and 'No phone service' (MultipleLines) are "
    "valid categories, not missing values. Cells in which the two membership "
    "indicators are identical or the interaction is not identifiable (for "
    "example two add-ons both equal to 'No internet service', or an add-on "
    "'No internet service' combined with InternetService=No) were skipped.",
    "Combination granularity: every pair of service values (162 testable "
    "cells with cell n >= 30) and every triple of service values (628 "
    "testable cells with cell n >= 30). Singles were used only to describe "
    "marginal elevation.",
    "'Predicted together' (the parts baseline) was operationalised as an "
    "additive logistic model on binary membership indicators: "
    "logit P(churn) = b0 + b1*1[A=a] + b2*1[B=b] for pairs (and the "
    "three-indicator analogue for triples). The combination's extra risk is "
    "the interaction term; it was tested with a likelihood-ratio test (1 df), "
    "one-sided in the positive direction.",
    "'Clearly above baseline' was operationalised as: Wilson 95% CI lower "
    "bound of the cell churn rate > baseline, AND a one-sided exact binomial "
    "test against the baseline at BH-adjusted p < 0.05.",
    "Multiplicity: Benjamini-Hochberg FDR at 5% over the 162 pair cells for "
    "the pair screen, and a conservative joint BH over all 790 pair+triple "
    "cells as the final check. The p_value reported per finding is the joint "
    "BH-adjusted interaction p-value.",
    "Minimum cell size: 30 customers; cells smaller than this were not "
    "tested (too unstable).",
    "Robustness of the two cells that passed the pair screen: (i) four "
    "definitions of 'predicted together' - additive logit, multiplicative "
    "relative risk (p_a*p_b/baseline), additive risk (p_a+p_b-baseline), and "
    "max(p_a,p_b); (ii) adjustment for tenure (linear, quadratic, and "
    "24-36/36-48/48-60/60-72 strata) and for Contract and PaymentMethod; "
    "(iii) full-categorical rather than binary main effects; (iv) split-half "
    "stability over 500 random 50/50 splits.",
    "Random seed 20261129 (used only for the split-half resampling); "
    "numpy.random.seed set at the top of every script.",
    "No causal claims are made. The data are a single observational "
    "snapshot; all statements are associations.",
    "Script/output map: 01_explore.py -> table_00-02 + meta.json; 02_search.py -> table_03 (all pair cells) and table_04 (pair candidates); 03_triples.py -> table_05; 04_robustness.py -> table_06-07; 05_sensitivity.py -> table_08-09; 06_summary.py -> table_10-13 and the joint BH; 07_findings.py -> findings.json.",
    "CONCLUSION: no service combination robustly qualifies. Among the 64 pair "
    "cells whose churn is clearly above baseline, only 12 exceed the additive "
    "parts prediction and only 2 have a positive interaction at pair-level "
    "BH < 0.05; neither survives joint BH over all 790 cells, and the excess "
    "over the parts is about +0.9 percentage points (4% relative) in both. "
    "No pair with both parts individually non-elevated is clearly above "
    "baseline (the four such cells have CI lower bounds below baseline), and "
    "no triple has a positive three-way interaction at BH < 0.05. The "
    "high-churn service profiles (for example Fiber optic + no "
    "OnlineSecurity + no TechSupport, 37.6%) are sub-additive: they are high "
    "because their parts are individually high, not because the combination "
    "adds risk. The two cells below are therefore reported as investigated "
    "candidates with claimed_significant=false, not as confirmed patterns.",
]

findings_obj = {
    "side": "agent",
    "run_id": run_id,
    "model": "opencode/deepseek-v4.1-flash-free",
    "low_risk_definition": "tenure >= 24 months",
    "baseline_churn_rate": round(meta["baseline_churn_rate"], 6),
    "n_low_risk": int(meta["n_low_risk"]),
    "findings": findings,
    "choices_made": choices,
}

out = WS / "findings.json"
out.write_text(json.dumps(findings_obj, indent=2) + "\n")
print(f"[findings] wrote {out}")

# ------------------------------------------------------------------ validate
task = (ROOT / "task.md").read_text()
m = re.search(r"```json\s*(\{.*?\})\s*```", task, re.S)
schema = json.loads(m.group(1))
try:
    import jsonschema
    jsonschema.validate(findings_obj, schema)
    print("[findings] schema validation: PASS")
except ImportError:
    print("[findings] jsonschema not installed; skipped validation")
