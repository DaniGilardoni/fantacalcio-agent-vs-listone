import itertools
import numpy as np
import pandas as pd
from fanta_lib import (load_data, make_outcome, build_features, FEATURE_SETS, ROLES,
                       SIDX, SEASONS, per_role_fit_predict, ridge_fn, huber_fn,
                       hgb_fn, rf_fn, evaluate, solve_squad)

SEED = 42
hist, auc = load_data()
outcome = make_outcome(hist)
Xh = build_features(hist, outcome)
Xa = build_features(auc, outcome)

Y = hist["fp_total"].to_numpy()


def run_cv(scheme, feats_by_role, model_fn, tag):
    rows = []
    if scheme == "expanding":
        folds = [("2021_22", 1), ("2022_23", 2), ("2023_24", 3)]
        for vname, vs in folds:
            tr = hist["sidx"] < vs
            va = hist["sidx"] == vs
            pred = per_role_fit_predict(
                hist[tr].reset_index(drop=True), Xh[tr].reset_index(drop=True), Y[tr.to_numpy()],
                hist[va].reset_index(drop=True), Xh[va].reset_index(drop=True),
                feats_by_role, model_fn)
            res = evaluate(pred, hist[va].reset_index(drop=True), Y[va.to_numpy()])
            res.update(scheme=scheme, season=vname, tag=tag)
            rows.append(res)
    else:  # loo
        for vname in SEASONS[:4]:
            vs = SIDX[vname]
            tr = hist["sidx"] != vs
            va = hist["sidx"] == vs
            pred = per_role_fit_predict(
                hist[tr].reset_index(drop=True), Xh[tr].reset_index(drop=True), Y[tr.to_numpy()],
                hist[va].reset_index(drop=True), Xh[va].reset_index(drop=True),
                feats_by_role, model_fn)
            res = evaluate(pred, hist[va].reset_index(drop=True), Y[va.to_numpy()])
            res.update(scheme=scheme, season=vname, tag=tag)
            rows.append(res)
    return pd.DataFrame(rows)


all_res = []
configs = []
for fs_name in ["full", "core", "nolag"]:
    for alpha in [1.0, 3.0, 10.0, 30.0, 100.0, 300.0]:
        configs.append((f"ridge_{fs_name}_a{alpha:g}", FEATURE_SETS[fs_name], ridge_fn(alpha)))
configs.append(("huber_full_a1", FEATURE_SETS["full"], huber_fn(1.0)))
configs.append(("hgb_full", FEATURE_SETS["full"], hgb_fn()))
configs.append(("rf_full", FEATURE_SETS["full"], rf_fn()))

for tag, fs, fn in configs:
    for scheme in ["expanding", "loo"]:
        all_res.append(run_cv(scheme, fs, fn, tag))

df = pd.concat(all_res, ignore_index=True)
df.to_csv("workspace/cv_tuning_rows.csv", index=False)

summary = df.groupby(["tag", "scheme"]).agg(
    mean_rmse=("rmse", "mean"), mean_mae=("mae", "mean"),
    mean_spearman=("spearman", "mean"), mean_gap=("gap", "mean"),
    mean_squad=("squad_fp", "mean")).round(3)
piv = summary.reset_index().pivot(index="tag", columns="scheme",
                                  values=["mean_gap", "mean_rmse", "mean_spearman"])
piv.columns = [f"{a}_{b}" for a, b in piv.columns]
piv["avg_gap"] = piv[["mean_gap_expanding", "mean_gap_loo"]].mean(axis=1)
piv["avg_rmse"] = piv[["mean_rmse_expanding", "mean_rmse_loo"]].mean(axis=1)
piv["avg_spearman"] = piv[["mean_spearman_expanding", "mean_spearman_loo"]].mean(axis=1)
piv = piv.sort_values("avg_gap")
print("=== TUNING SUMMARY (sorted by average gap across both CV schemes) ===")
print(piv.round(3).to_string())
piv.to_csv("workspace/cv_tuning_summary.csv")

print("\n=== Expanding-window detail for top 8 by avg_gap ===")
top = piv.head(8).index.tolist()
det = df[(df["scheme"] == "expanding") & (df["tag"].isin(top))]
print(det.pivot_table(index="tag", columns="season",
                      values=["gap", "rmse", "spearman"]).round(2).to_string())
