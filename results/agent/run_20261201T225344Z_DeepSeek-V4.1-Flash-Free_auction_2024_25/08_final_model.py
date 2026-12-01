"""Final model: per-role ridge blend (direct fp_total + two-stage pv*fm),
recency-weighted, trained on 2020_21..2023_24, predicting 2024_25 auction.
"""
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from scipy.stats import spearmanr
from fanta_lib import (load_data, make_outcome, build_features, FEATURE_SETS, ROLES,
                       SIDX, SEASONS, evaluate, solve_squad)

SEED = 42
np.random.seed(SEED)
HALFLIFE = 1.5
ALPHA_DIRECT = 1.0
ALPHA_TWO = 30.0
BLEND_DIRECT = 0.5

PV_FEATS = {r: ["log_qt_i", "pv_prev", "tier_low", "tier_high", "wpv", "lag2_pv", "n_prior"]
            for r in ROLES}
FM_OUT = ["fm_prev", "fp_prev", "gf_pg", "ass_pg", "openplay_rate_prev", "pen_share_prev",
          "log_qt_i", "wfm", "lag2_fm"]
FM_GOAL = ["fm_prev", "fp_prev", "gs_rate_prev", "gs_pg", "pen_saved_rate", "log_qt_i",
           "wfm", "lag2_fm"]
FM_FEATS = {"P": FM_GOAL, "D": FM_OUT, "C": FM_OUT, "A": FM_OUT}

hist, auc = load_data()
outcome = make_outcome(hist)
Xh = build_features(hist, outcome)
Xa = build_features(auc, outcome)
Y = hist["fp_total"].to_numpy()


def recency_weights(sids, target_s, halflife=HALFLIFE):
    return 0.5 ** ((target_s - sids) / halflife)


def direct_predict(tr, Xtr, ytr, va, Xva, target_s):
    w = recency_weights(tr["sidx"].to_numpy(), target_s)
    preds = np.zeros(len(va))
    for r in ROLES:
        trm = (tr["role"] == r).to_numpy()
        vam = (va["role"] == r).to_numpy()
        if vam.sum() == 0:
            continue
        feats = FEATURE_SETS["core"][r]
        m = make_pipeline(StandardScaler(), Ridge(alpha=ALPHA_DIRECT))
        m.fit(Xtr.loc[trm, feats], ytr[trm], ridge__sample_weight=w[trm])
        preds[vam] = m.predict(Xva.loc[vam, feats])
    return np.clip(preds, 0, None)


def twostage_predict(tr, Xtr, ytr, va, Xva, target_s):
    w = recency_weights(tr["sidx"].to_numpy(), target_s)
    pvp = np.zeros(len(va))
    fmp = np.zeros(len(va))
    for r in ROLES:
        trm = (tr["role"] == r).to_numpy()
        vam = (va["role"] == r).to_numpy()
        if vam.sum() == 0:
            continue
        m = make_pipeline(StandardScaler(), Ridge(alpha=ALPHA_TWO))
        m.fit(Xtr.loc[trm, PV_FEATS[r]], tr.loc[trm, "pv"].to_numpy(),
              ridge__sample_weight=w[trm])
        pvp[vam] = m.predict(Xva.loc[vam, PV_FEATS[r]])
        ok = trm & (tr["pv"].to_numpy() > 0) & tr["fm"].notna().to_numpy()
        m2 = make_pipeline(StandardScaler(), Ridge(alpha=ALPHA_TWO))
        m2.fit(Xtr.loc[ok, FM_FEATS[r]], tr.loc[ok, "fm"].to_numpy(),
               ridge__sample_weight=w[ok])
        fmp[vam] = m2.predict(Xva.loc[vam, FM_FEATS[r]])
    return np.clip(pvp, 0, 38) * np.clip(fmp, 2.0, 10.0)


def blend_predict(tr, Xtr, ytr, va, Xva, target_s):
    pd_ = direct_predict(tr, Xtr, ytr, va, Xva, target_s)
    pt = twostage_predict(tr, Xtr, ytr, va, Xva, target_s)
    return np.clip(BLEND_DIRECT * pd_ + (1 - BLEND_DIRECT) * pt, 0, None)


# ---- 1. expanding-window CV of the exact final recipe ----
cv_rows = []
for vname in ["2021_22", "2022_23", "2023_24"]:
    vs = SIDX[vname]
    tr = hist["sidx"] < vs
    va = hist["sidx"] == vs
    tr_df = hist[tr].reset_index(drop=True)
    va_df = hist[va].reset_index(drop=True)
    Xtr = Xh[tr].reset_index(drop=True)
    Xva = Xh[va].reset_index(drop=True)
    ytr = Y[tr.to_numpy()]
    actual = Y[va.to_numpy()]
    pred = blend_predict(tr_df, Xtr, ytr, va_df, Xva, vs)
    r = evaluate(pred, va_df, actual)
    r["season"] = vname
    cv_rows.append(r)
cv = pd.DataFrame(cv_rows)
cv.to_csv("workspace/final_cv.csv", index=False)
print("=== FINAL RECIPE expanding-window CV ===")
print(cv.round(2).to_string(index=False))
print("\nMean:", {k: round(float(cv[k].mean()), 2) for k in ["rmse", "mae", "spearman", "gap"]})

# ---- 2. fit on all history, predict auction ----
target_s = SIDX["2024_25"]
pred_auc = blend_predict(hist, Xh, Y, auc, Xa, target_s)

out = auc[["player_key", "role", "qt_i", "price_tier"]].copy()
out["pred_direct"] = direct_predict(hist, Xh, Y, auc, Xa, target_s)
out["pred_twostage"] = twostage_predict(hist, Xh, Y, auc, Xa, target_s)
out["predicted_fp"] = np.clip(pred_auc, 0, None)
out = out.sort_values(["role", "predicted_fp"], ascending=[True, False]).reset_index(drop=True)
out.to_csv("workspace/predictions.csv", index=False)

print("\n=== AUCTION PREDICTION SANITY ===")
print("rows:", len(out), "unique player_key:", out["player_key"].nunique(),
      "NaN:", int(out["predicted_fp"].isna().sum()))
print("predicted_fp range:", round(out["predicted_fp"].min(), 1),
      "-", round(out["predicted_fp"].max(), 1))
summary = out.groupby("role").agg(
    n=("player_key", "size"),
    pred_mean=("predicted_fp", "mean"),
    pred_median=("predicted_fp", "median"),
    pred_min=("predicted_fp", "min"),
    pred_max=("predicted_fp", "max"),
    direct_mean=("pred_direct", "mean"),
    twostage_mean=("pred_twostage", "mean")).round(2)
print(summary.to_string())
summary.to_csv("workspace/auction_prediction_summary.csv")

# historical role means for calibration reference
hist_role = hist.groupby("role")["fp_total"].agg(["mean", "median"]).round(2)
hist_role.to_csv("workspace/history_role_means.csv")
print("\nHistorical actual fp_total by role (for calibration reference):")
print(hist_role.to_string())

# how many players the final squad would pick, for reference only
sel, obj = solve_squad(out, out["predicted_fp"].to_numpy())
if sel is not None:
    picked = out[sel == 1]
    print("\nReference squad selected from our predictions: n =", len(picked),
          "| total predicted fp =", round(obj, 1),
          "| total cost =", int(picked["qt_i"].sum()))
    print(picked.groupby("role").size().to_string())
