import pandas as pd
import numpy as np

pd.set_option("display.width", 160)
pd.set_option("display.max_columns", 50)

hist = pd.read_csv("data/history.csv")
auc = pd.read_csv("data/auction.csv")

print("=== shapes ===")
print("history", hist.shape, "auction", auc.shape)

print("\n=== history dtypes ===")
print(hist.dtypes)
print("\n=== auction dtypes ===")
print(auc.dtypes)

print("\n=== history columns ===")
print(list(hist.columns))
print("\n=== auction columns ===")
print(list(auc.columns))

print("\n=== history season x role counts ===")
print(pd.crosstab(hist["season"], hist["role"]))
print("\n=== auction role counts ===")
print(auc["role"].value_counts().sort_index())

print("\n=== missingness history (%) ===")
print((hist.isna().mean() * 100).round(1))
print("\n=== missingness auction (%) ===")
print((auc.isna().mean() * 100).round(1))

print("\n=== history numeric summary (features + target) ===")
print(hist.describe().T.round(2))

print("\n=== auction numeric summary (features) ===")
print(auc.describe().T.round(2))

print("\n=== target fp_total by role ===")
print(hist.groupby("role")["fp_total"].describe().round(1))

print("\n=== target fp_total by season ===")
print(hist.groupby("season")["fp_total"].agg(["count", "mean", "median", "std", "min", "max"]).round(1))

print("\n=== pv distribution by role ===")
print(hist.groupby("role")["pv"].describe().round(1))

print("\n=== duplicate player_key in auction ===")
print("auction rows", len(auc), "unique keys", auc["player_key"].nunique())
print("history rows", len(hist), "unique keys", hist["player_key"].nunique())

print("\n=== auction keys also in history (overlap with prior seasons) ===")
print(auc["player_key"].isin(hist["player_key"]).sum(), "of", len(auc))

print("\n=== history player season counts ===")
print(hist.groupby("player_key")["season"].nunique().value_counts().sort_index())

print("\n=== price tier counts history ===")
print(pd.crosstab(hist["price_tier"], hist["role"]))
print("\n=== price tier counts auction ===")
print(pd.crosstab(auc["price_tier"], auc["role"]))
