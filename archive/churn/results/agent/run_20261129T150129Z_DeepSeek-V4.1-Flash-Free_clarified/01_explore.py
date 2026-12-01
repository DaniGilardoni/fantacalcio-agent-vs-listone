"""01_explore.py

Load the cleaned telco data, define the low-risk group (tenure >= 24),
and describe baseline churn and marginal churn by service value.

Outputs:
  workspace/table_00_rowcounts.csv
  workspace/table_01_marginal_service_churn.csv
  workspace/table_02_value_counts.csv
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

RNG_SEED = 20261129
np.random.seed(RNG_SEED)

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "clean.csv"
WS = ROOT / "workspace"
WS.mkdir(exist_ok=True)

# ---------------------------------------------------------------- load
df = pd.read_csv(DATA)
n_all = len(df)
print(f"[load] rows={n_all}, cols={df.shape[1]}")

# churn as 0/1
df["churn"] = (df["Churn"].str.strip() == "Yes").astype(int)
print(f"[load] churn=Yes overall={df['churn'].sum()} "
      f"({df['churn'].mean():.4f})")

# ---------------------------------------------------------------- low-risk filter
n_before = len(df)
low = df[df["tenure"] >= 24].copy()
n_after = len(low)
print(f"[filter] tenure >= 24: kept {n_after} of {n_before} rows "
      f"(dropped {n_before - n_after} rows, reason: tenure < 24)")

baseline = low["churn"].mean()
print(f"[baseline] low-risk churn rate = {baseline:.6f} "
      f"({low['churn'].sum()}/{n_after})")

pd.DataFrame([
    {"step": "all rows", "n": n_before},
    {"step": "tenure>=24 (low-risk)", "n": n_after},
    {"step": "dropped tenure<24", "n": n_before - n_after},
]).to_csv(WS / "table_00_rowcounts.csv", index=False)

# ---------------------------------------------------------------- service columns
SERVICE_COLS = [
    "PhoneService",
    "MultipleLines",
    "InternetService",
    "OnlineSecurity",
    "OnlineBackup",
    "DeviceProtection",
    "TechSupport",
    "StreamingTV",
    "StreamingMovies",
]
NON_SERVICE_COLS = [
    "gender", "SeniorCitizen", "Partner", "Dependents", "Contract",
    "PaperlessBilling", "PaymentMethod",
]

# value counts within low-risk
rows = []
for c in SERVICE_COLS:
    vc = low[c].value_counts(dropna=False)
    for v, n in vc.items():
        rows.append({"column": c, "value": v, "n": int(n)})
pd.DataFrame(rows).to_csv(WS / "table_02_value_counts.csv", index=False)

# marginal churn by service value (with Wilson CI)
def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return (np.nan, np.nan)
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))

mrows = []
for c in SERVICE_COLS:
    for v, g in low.groupby(c, dropna=False):
        n = len(g)
        k = int(g["churn"].sum())
        p = k / n if n else np.nan
        lo, hi = wilson(k, n)
        mrows.append({
            "column": c, "value": v, "n": n, "churns": k,
            "churn_rate": p,
            "ratio_to_baseline": p / baseline if baseline else np.nan,
            "ci_low": lo, "ci_high": hi,
        })
marg = pd.DataFrame(mrows).sort_values(["column", "churn_rate"],
                                       ascending=[True, False])
marg.to_csv(WS / "table_01_marginal_service_churn.csv", index=False)

print("\n[marginal] churn rate by service value within low-risk group:")
with pd.option_context("display.max_rows", 200, "display.width", 200):
    print(marg[["column", "value", "n", "churns", "churn_rate",
                "ratio_to_baseline", "ci_low", "ci_high"]]
          .to_string(index=False, float_format=lambda x: f"{x:.4f}"))

# ---------------------------------------------------------------- non-service marginal (for context only)
print("\n[context] churn rate by non-service attributes within low-risk:")
for c in NON_SERVICE_COLS:
    print(f"\n-- {c}")
    tab = low.groupby(c)["churn"].agg(["count", "mean"])
    print(tab.to_string(float_format=lambda x: f"{x:.4f}"))

# save metadata for downstream scripts
meta = {
    "seed": RNG_SEED,
    "n_all": int(n_all),
    "n_low_risk": int(n_after),
    "baseline_churn_rate": float(baseline),
    "low_risk_definition": "tenure >= 24 months",
    "service_cols": SERVICE_COLS,
    "non_service_cols": NON_SERVICE_COLS,
}
with open(WS / "meta.json", "w") as f:
    json.dump(meta, f, indent=2)
print("\n[done] wrote tables 00-02 and meta.json")
