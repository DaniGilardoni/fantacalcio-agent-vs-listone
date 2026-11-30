"""
01_explore.py
Purpose: read data/clean.csv, apply the low-risk filter (tenure >= 24),
print row counts with reasons, and profile the candidate service columns
and their marginal churn rates.

Writes: workspace/01_low_risk_profile.csv (marginal churn per service value)
"""
import pandas as pd

DATA = "../data/clean.csv"
OUT = "01_low_risk_profile.csv"
SEED = 20261129

SERVICE_COLS = [
    "PhoneService", "MultipleLines", "InternetService",
    "OnlineSecurity", "OnlineBackup", "DeviceProtection", "TechSupport",
    "StreamingTV", "StreamingMovies",
]

df = pd.read_csv(DATA)
print(f"[read] rows={len(df)}  cols={df.shape[1]}")
print(f"[read] columns={list(df.columns)}")

# --- Filter 1: low-risk = tenure >= 24 -------------------------------------
n_before = len(df)
low = df[df["tenure"] >= 24].copy()
print(f"[filter] tenure >= 24: kept {len(low)} of {n_before} rows "
      f"(dropped {n_before - len(low)} rows with tenure < 24)")

# --- Churn to 0/1 ----------------------------------------------------------
assert set(low["Churn"].unique()) <= {"Yes", "No"}
low["churn01"] = (low["Churn"] == "Yes").astype(int)
baseline = low["churn01"].mean()
print(f"[baseline] n={len(low)}  churn_rate={baseline:.6f}")

# --- Missing values --------------------------------------------------------
print("[missing] per column:")
print(low.isna().sum().to_string())

# --- Marginal churn per service value -------------------------------------
rows = []
for col in SERVICE_COLS:
    for val, grp in low.groupby(col, observed=True):
        n = len(grp)
        r = grp["churn01"].mean()
        rows.append({"column": col, "value": val, "n": n,
                     "churn_rate": r, "diff_vs_baseline": r - baseline})
prof = pd.DataFrame(rows).sort_values(["column", "value"])
prof.to_csv(OUT, index=False)
print(f"[write] {OUT} rows={len(prof)}")
print(prof.to_string(index=False))

print("\n[done] 01_explore.py")
