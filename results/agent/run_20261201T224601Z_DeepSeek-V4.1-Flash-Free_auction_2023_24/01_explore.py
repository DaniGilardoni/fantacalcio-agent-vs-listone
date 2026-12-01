"""01_explore.py - inspect history/auction structure (no raw rows printed)."""
import pandas as pd
import numpy as np

H = pd.read_csv("../data/history.csv")
A = pd.read_csv("../data/auction.csv")

print("history rows:", len(H), "cols:", len(H.columns))
print("auction rows:", len(A), "cols:", len(A.columns))
print("history seasons:", sorted(H.season.unique()))
print("auction season(s):", sorted(A.season.unique()))
print("history unique players:", H.player_key.nunique())
print("auction unique players:", A.player_key.nunique())
print("auction players also in history:", A.player_key.isin(H.player_key).sum())

print("\nrows by role/season (history):")
print(H.groupby(["season", "role"]).size().unstack(fill_value=0))

print("\nrows by role (auction):")
print(A.groupby("role").size())

# fp_total overview by role
print("\nfp_total by role/season (mean, median, sd, n):")
print(H.groupby(["role", "season"]).fp_total.agg(["mean", "median", "std", "count"]).round(1))

# target anatomy: pv==0 and left_serie_a
print("\nshare pv==0 by role:")
print((H.assign(z=H.pv == 0).groupby("role").z.mean()).round(3))
print("\nshare left_serie_a by role:")
print(H.groupby("role").left_serie_a.mean().round(3))

# missingness by role
print("\nmissing count for keeper-only / outfield-only features, by role:")
for c in ["pen_saved_prev", "gs_prev", "gs_rate_prev", "openplay_rate_prev", "pen_share_prev"]:
    print(c, H.groupby("role")[c].apply(lambda s: int(s.isna().sum())).to_dict())

# correlation with target, overall and per role
cand = ["qt_i", "log_qt_i", "pv_prev", "fm_prev", "gf_prev", "pen_goals_prev",
        "ass_prev", "openplay_rate_prev", "pen_share_prev", "gs_prev",
        "gs_rate_prev", "pen_saved_prev"]
H = H.assign(fp_prev=H.fm_prev * H.pv_prev)
print("\ncorr with fp_total (overall):")
print(H[cand + ["fp_prev", "fp_total"]].corr()["fp_total"].sort_values(ascending=False).round(3))

print("\ncorr with fp_total by role:")
for r, d in H.groupby("role"):
    s = d[cand + ["fp_prev", "fp_total"]].corr()["fp_total"].drop("fp_total").sort_values(ascending=False)
    print(r, s.round(2).to_dict())

# how strong is qt within role/season vs outcome
print("\nqt_i quantiles by role (history):")
print(H.groupby("role").qt_i.describe()[["min", "25%", "50%", "75%", "max"]])

print("\nauction feature ranges by role:")
print(A.groupby("role")[["qt_i", "pv_prev", "fm_prev"]].agg(["min", "median", "max"]).round(2))
