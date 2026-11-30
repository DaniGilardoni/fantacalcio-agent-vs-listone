"""01_explore.py

Load the cleaned telco data, define the low-risk group (tenure >= 24),
and print the baseline churn rate plus marginal churn rates for every
service column. Also prints row counts after each filter.

Writes:
  workspace/t01_baseline.csv
  workspace/t02_service_marginals.csv
"""
import os
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data", "clean.csv")

SERVICE_COLS = [
    "PhoneService", "MultipleLines", "InternetService",
    "OnlineSecurity", "OnlineBackup", "DeviceProtection",
    "TechSupport", "StreamingTV", "StreamingMovies",
]

df = pd.read_csv(DATA)
print(f"Rows loaded: {len(df)} (reason: full file)")
print("Churn values:", df["Churn"].value_counts().to_dict())

low = df[df["tenure"] >= 24].copy()
print(f"Rows after low-risk filter tenure >= 24: {len(low)} "
      f"(dropped {len(df) - len(low)} rows with tenure < 24)")

low["churn"] = (low["Churn"] == "Yes").astype(int)
baseline = low["churn"].mean()
print(f"Low-risk baseline churn rate: {baseline:.6f}")
print(f"Low-risk churners: {int(low['churn'].sum())} / {len(low)}")

pd.DataFrame([{
    "n_low_risk": len(low),
    "n_churn": int(low["churn"].sum()),
    "baseline_churn_rate": baseline,
}]).to_csv(os.path.join(HERE, "t01_baseline.csv"), index=False)

rows = []
for col in SERVICE_COLS:
    for val, g in low.groupby(col, observed=True):
        rows.append({
            "column": col,
            "value": val,
            "n": len(g),
            "churn_rate": g["churn"].mean(),
            "ratio_to_baseline": g["churn"].mean() / baseline,
        })
marg = pd.DataFrame(rows)
marg.to_csv(os.path.join(HERE, "t02_service_marginals.csv"), index=False)
print("\nService marginals (low-risk group):")
print(marg.to_string(index=False))
