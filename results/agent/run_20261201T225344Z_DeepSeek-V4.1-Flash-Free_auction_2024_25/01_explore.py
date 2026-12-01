import pandas as pd
import numpy as np

hist = pd.read_csv("data/history.csv")
auc = pd.read_csv("data/auction.csv")

# panel of prior-season outcomes keyed by player_key and season
season_order = ["2020_21", "2021_22", "2022_23", "2023_24", "2024_25"]
sidx = {s: i for i, s in enumerate(season_order)}

hist2 = hist.copy()
hist2["sidx"] = hist2["season"].map(sidx)
auc2 = auc.copy()
auc2["sidx"] = auc2["season"].map(sidx)

print("Auction players with history rows by prior season:")
for s in season_order[:4]:
    n = auc2["player_key"].isin(hist2.loc[hist2["season"] == s, "player_key"]).sum()
    print(f"  in {s}: {n}/349")

# how many prior seasons each auction player has
cnt = auc2["player_key"].map(hist2.groupby("player_key")["season"].nunique())
print("\nPrior-season count distribution for auction players:")
print(cnt.value_counts().sort_index())

# Persistence: build pairs of consecutive seasons for same player
rows = []
by_key = {k: g.set_index("sidx") for k, g in hist2.groupby("player_key")}
for k, g in by_key.items():
    for s in g.index:
        if (s + 1) in g.index:
            rows.append((g.loc[s, "fp_total"], g.loc[s + 1, "fp_total"],
                         g.loc[s, "pv"], g.loc[s + 1, "pv"],
                         g.loc[s, "fm"], g.loc[s + 1, "fm"],
                         g.loc[s, "role"]))
pairs = pd.DataFrame(rows, columns=["fp_t", "fp_t1", "pv_t", "pv_t1", "fm_t", "fm_t1", "role"])
print("\nConsecutive-season pairs:", len(pairs))
print("Corr fp_total t vs t+1:", round(pairs["fp_t"].corr(pairs["fp_t1"]), 3))
print("Corr pv t vs t+1:", round(pairs["pv_t"].corr(pairs["pv_t1"]), 3))
print("Corr fm t vs t+1:", round(pairs["fm_t"].corr(pairs["fm_t1"]), 3))
print("\nBy role corr fp_total persistence:")
print(pairs.groupby("role").apply(lambda d: d["fp_t"].corr(d["fp_t1"])).round(3))

# Correlation of target with pre-season features within history
feats = ["qt_i", "log_qt_i", "pv_prev", "fm_prev", "gf_prev", "ass_prev",
         "openplay_rate_prev", "pen_share_prev", "gs_rate_prev", "pen_saved_prev"]
print("\nCorrelation of fp_total with features (history, overall):")
for f in feats:
    print(f"  {f}: {hist[f].corr(hist['fp_total']): .3f}")

print("\nBy role, corr fp_total ~ log_qt_i / pv_prev / fm_prev:")
for role, g in hist.groupby("role"):
    print(f"  {role}: log_qt {g['log_qt_i'].corr(g['fp_total']): .3f}, "
          f"pv_prev {g['pv_prev'].corr(g['fp_total']): .3f}, "
          f"fm_prev {g['fm_prev'].corr(g['fp_total']): .3f}, "
          f"fp_prev {(g['fm_prev']*g['pv_prev']).corr(g['fp_total']): .3f}")

print("\nNaive fp_prev=fm_prev*pv_prev vs actual, by role (MAE/RMSE/corr):")
for role, g in hist.groupby("role"):
    pred = g["fm_prev"] * g["pv_prev"]
    err = pred - g["fp_total"]
    print(f"  {role}: MAE {err.abs().mean(): .1f}, RMSE {np.sqrt((err**2).mean()): .1f}, "
          f"corr {pred.corr(g['fp_total']): .3f}, mean_actual {g['fp_total'].mean(): .1f}, mean_pred {pred.mean(): .1f}")

# role changes across consecutive seasons
print("\nRole changes in consecutive pairs:")
print(pairs.groupby("role").size())
