import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from fanta_lib import (load_data, make_outcome, build_features, FEATURE_SETS, ROLES,
                       SIDX, SEASONS, evaluate, solve_squad)

SEED = 42
hist, auc = load_data()
outcome = make_outcome(hist)
Xh = build_features(hist, outcome)

PV_FEATS = {r: ["log_qt_i", "pv_prev", "tier_low", "tier_high", "wpv", "lag2_pv", "n_prior"] for r in ROLES}
FM_OUT = ["fm_prev", "fp_prev", "gf_pg", "ass_pg", "openplay_rate_prev", "pen_share_prev",
          "log_qt_i", "wfm", "lag2_fm"]
FM_GOAL = ["fm_prev", "fp_prev", "gs_rate_prev", "gs_pg", "pen_saved_rate", "log_qt_i", "wfm", "lag2_fm"]
FM_FEATS = {"P": FM_GOAL, "D": FM_OUT, "C": FM_OUT, "A": FM_OUT}


def weights_for(sids, target_s, halflife):
    if halflife is None:
        return np.ones(len(sids))
    return 0.5 ** ((target_s - sids) / halflife)


def direct_w(tr, Xtr, ytr, va, Xva, target_s, halflife, alpha=1.0):
    w = weights_for(tr["sidx"].to_numpy(), target_s, halflife)
    preds = np.zeros(len(va))
    for r in ROLES:
        trm = (tr["role"] == r).to_numpy(); vam = (va["role"] == r).to_numpy()
        if vam.sum() == 0:
            continue
        feats = FEATURE_SETS["core"][r]
        m = make_pipeline(StandardScaler(), Ridge(alpha=alpha))
        m.fit(Xtr.loc[trm, feats], ytr[trm], ridge__sample_weight=w[trm])
        preds[vam] = m.predict(Xva.loc[vam, feats])
    return np.clip(preds, 0, None)


def twostage_w(tr, Xtr, ytr, va, Xva, target_s, halflife, a=30.0):
    w = weights_for(tr["sidx"].to_numpy(), target_s, halflife)
    pvp = np.zeros(len(va)); fmp = np.zeros(len(va))
    for r in ROLES:
        trm = (tr["role"] == r).to_numpy(); vam = (va["role"] == r).to_numpy()
        if vam.sum() == 0:
            continue
        m = make_pipeline(StandardScaler(), Ridge(alpha=a))
        m.fit(Xtr.loc[trm, PV_FEATS[r]], tr.loc[trm, "pv"].to_numpy(), ridge__sample_weight=w[trm])
        pvp[vam] = m.predict(Xva.loc[vam, PV_FEATS[r]])
        ok = trm & (tr["pv"].to_numpy() > 0) & tr["fm"].notna().to_numpy()
        m2 = make_pipeline(StandardScaler(), Ridge(alpha=a))
        m2.fit(Xtr.loc[ok, FM_FEATS[r]], tr.loc[ok, "fm"].to_numpy(), ridge__sample_weight=w[ok])
        fmp[vam] = m2.predict(Xva.loc[vam, FM_FEATS[r]])
    return np.clip(pvp, 0, 38) * np.clip(fmp, 2, 10)


rows = []
for hl in [None, 0.75, 1.5, 3.0, 100.0]:
    for vname in ["2021_22", "2022_23", "2023_24"]:
        vs = SIDX[vname]
        tr = hist["sidx"] < vs; va = hist["sidx"] == vs
        tr_df = hist[tr].reset_index(drop=True); va_df = hist[va].reset_index(drop=True)
        Xtr = Xh[tr].reset_index(drop=True); Xva = Xh[va].reset_index(drop=True)
        ytr = hist["fp_total"].to_numpy()[tr.to_numpy()]; actual = hist["fp_total"].to_numpy()[va.to_numpy()]
        pd_ = direct_w(tr_df, Xtr, ytr, va_df, Xva, vs, hl)
        pt = twostage_w(tr_df, Xtr, ytr, va_df, Xva, vs, hl)
        for name, p in [("direct", pd_), ("twostage", pt), ("blend50", 0.5 * pd_ + 0.5 * pt)]:
            r = evaluate(p, va_df, actual)
            r.update(model=name, halflife=str(hl), season=vname)
            rows.append(r)

df = pd.DataFrame(rows)
df.to_csv("workspace/cv_recency_rows.csv", index=False)
print("=== RECENCY WEIGHTING (expanding folds) ===")
print(df.pivot_table(index=["model", "halflife"], columns="season",
                     values=["gap", "rmse"]).round(1).to_string())
print("\n=== averages ===")
print(df.groupby(["model", "halflife"]).agg(
    mean_gap=("gap", "mean"), mean_rmse=("rmse", "mean"),
    mean_spearman=("spearman", "mean")).round(2).to_string())
