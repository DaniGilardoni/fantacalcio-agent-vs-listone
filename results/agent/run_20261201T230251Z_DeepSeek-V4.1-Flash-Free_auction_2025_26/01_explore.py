import pandas as pd
import numpy as np

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 50)

hist = pd.read_csv("data/history.csv")
auc = pd.read_csv("data/auction.csv")

print("=== shapes ===")
print("history", hist.shape, "auction", auc.shape)

print("\n=== dtypes history ===")
print(hist.dtypes)
print("\n=== dtypes auction ===")
print(auc.dtypes)

print("\n=== missing counts history ===")
print(hist.isna().sum())
print("\n=== missing counts auction ===")
print(auc.isna().sum())

print("\n=== season counts history ===")
print(hist.groupby("season").size())
print("\n=== role counts history ===")
print(hist.groupby(["season", "role"]).size().unstack(fill_value=0))
print("\n=== role counts auction ===")
print(auc["role"].value_counts())

print("\n=== fp_total describe by role (history) ===")
print(hist.groupby("role")["fp_total"].describe())

print("\n=== pv==0 counts by season/role ===")
print(hist.assign(dead=hist["pv"] == 0).groupby(["season", "role"])["dead"].sum().unstack(fill_value=0))

print("\n=== left_serie_a ===")
print(hist["left_serie_a"].value_counts(dropna=False))

print("\n=== duplicates player_key+season history ===")
print(hist.duplicated(["player_key", "season"]).sum())
print("=== duplicate player_key auction ===")
print(auc.duplicated(["player_key"]).sum())

print("\n=== number of seasons each player appears (history) ===")
print(hist.groupby("player_key")["season"].nunique().value_counts().sort_index())

print("\n=== overlap of auction players with history players ===")
print("auction players:", auc["player_key"].nunique())
print("in history too:", auc["player_key"].isin(hist["player_key"]).sum())

print("\n=== qt_i describe by role (auction) ===")
print(auc.groupby("role")["qt_i"].describe())
print("\n=== qt_i describe by role (history) ===")
print(hist.groupby("role")["qt_i"].describe())
