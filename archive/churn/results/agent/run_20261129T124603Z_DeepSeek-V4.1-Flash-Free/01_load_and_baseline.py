"""
01_load_and_baseline.py
Load the cleaned telco churn data, define the low-risk group (tenure >= 24),
and compute the baseline churn rate.

Outputs:
  workspace/tables/01_low_risk_summary.csv
  workspace/tables/01_churn_counts.csv
"""
import os
import pandas as pd

SEED = 20261129
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASE, "data", "clean.csv")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tables")
os.makedirs(OUT, exist_ok=True)

df = pd.read_csv(DATA)
print(f"[load] rows={len(df)}, cols={df.shape[1]}")

# Basic integrity checks
assert df["Churn"].isin(["Yes", "No"]).all(), "unexpected Churn values"
print(f"[check] Churn values: {sorted(df['Churn'].unique())}")
print(f"[check] tenure range: {df['tenure'].min()}..{df['tenure'].max()}")
print(f"[check] missing values total: {int(df.isna().sum().sum())}")

# Define low-risk group
low = df[df["tenure"] >= 24].copy()
print(f"[filter] tenure >= 24: kept {len(low)} of {len(df)} rows "
      f"(dropped {len(df) - len(low)} with tenure < 24)")

low["churned"] = (low["Churn"] == "Yes").astype(int)
n_low = len(low)
n_churn = int(low["churned"].sum())
baseline = n_churn / n_low
print(f"[baseline] n_low_risk={n_low}, n_churn={n_churn}, "
      f"baseline_churn_rate={baseline:.6f}")

summary = pd.DataFrame([{
    "n_total": len(df),
    "n_low_risk": n_low,
    "n_dropped_tenure_lt_24": len(df) - n_low,
    "n_churn_low_risk": n_churn,
    "baseline_churn_rate": baseline,
}])
summary.to_csv(os.path.join(OUT, "01_low_risk_summary.csv"), index=False)

counts = low["Churn"].value_counts().rename_axis("Churn").reset_index(name="n")
counts.to_csv(os.path.join(OUT, "01_churn_counts.csv"), index=False)
print(counts.to_string(index=False))
print("\n[done] wrote 01_low_risk_summary.csv, 01_churn_counts.csv")
