import numpy as np
import pandas as pd
from fanta_lib import (load_data, make_outcome, build_features, FEATURE_SETS, ROLES,
                       SIDX, SEASONS, per_role_fit_predict, ridge_fn, rf_fn, evaluate)
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline

SEED = 42
hist, auc = load_data()
outcome = make_outcome(hist)
Xh = build_features(hist, outcome)

PV_FEATS = {r: ["log_qt_i", "pv_prev", "tier_low", "tier_high", "wpv", "lag2_pv", "n_prior"] for r in ROLES}
FM_OUT = ["fm_prev", "fp_prev", "gf_pg", "ass_pg", "openplay_rate_prev", "pen_share_prev",
          "log_qt_i", "wfm", "lag2_fm"]
FM_GOAL = ["fm_prev", "fp_prev", "gs_rate_prev", "gs_pg", "pen_saved_rate", "log_qt_i", "wfm", "lag2_fm"]
FM_FEATS = {"P": FM_GOAL, "D": FM_OUT, "C": FM_OUT, "A": FM_OUT}


def twostage(tr, Xtr, ytr, va, Xva, a=30.0):
    pvp = np.zeros(len(va)); fmp = np.zeros(len(va))
    for r in ROLES:
        trm = (tr["role"] == r).to_numpy(); vam = (va["role"] == r).to_numpy()
        if vam.sum() == 0:
            continue
        m = make_pipeline(StandardScaler(), Ridge(alpha=a))
        m.fit(Xtr.loc[trm, PV_FEATS[r]], tr.loc[trm, "pv"].to_numpy())
        pvp[vam] = m.predict(Xva.loc[vam, PV_FEATS[r]])
        ok = trm & (tr["pv"].to_numpy() > 0) & tr["fm"].notna().to_numpy()
        m2 = make_pipeline(StandardScaler(), Ridge(alpha=a))
        m2.fit(Xtr.loc[ok, FM_FEATS[r]], tr.loc[ok, "fm"].to_numpy())
        fmp[vam] = m2.predict(Xva.loc[vam, FM_FEATS[r]])
    return np.clip(pvp, 0, 38) * np.clip(fmp, 2, 10)


def direct(tr, Xtr, ytr, va, Xva):
    return per_role_fit_predict(tr, Xtr, ytr, va, Xva, FEATURE_SETS["core"], ridge_fn(1.0))


def rf(tr, Xtr, ytr, va, Xva):
    return per_role_fit_predict(tr, Xtr, ytr, va, Xva, FEATURE_SETS["full"], rf_fn())


# expanding folds
results = []
for vname in ["2021_22", "2022_23", "2023_24"]:
    vs = SIDX[vname]
    tr = hist["sidx"] < vs; va = hist["sidx"] == vs
    tr_df = hist[tr].reset_index(drop=True); va_df = hist[va].reset_index(drop=True)
    Xtr = Xh[tr].reset_index(drop=True); Xva = Xh[va].reset_index(drop=True)
    ytr = hist["fp_total"].to_numpy()[tr.to_numpy()]; actual = hist["fp_total"].to_numpy()[va.to_numpy()]
    pd_ = direct(tr_df, Xtr, ytr, va_df, Xva)
    pt = twostage(tr_df, Xtr, ytr, va_df, Xva)
    pr = rf(tr_df, Xtr, ytr, va_df, Xva)
    cands = {
        "direct": pd_,
        "twostage": pt,
        "blend50": 0.5 * pd_ + 0.5 * pt,
        "blend60d": 0.6 * pd_ + 0.4 * pt,
        "blend40d": 0.4 * pd_ + 0.6 * pt,
        "rf": pr,
    }
    for name, p in cands.items():
        r = evaluate(p, va_df, actual)
        r.update(model=name, season=vname)
        results.append(r)
        if vname == "2023_24":
            print(f"\n=== {vname} per-role diagnostics: {name} ===")
            rows = []
            for role in ROLES:
                m = (va_df["role"] == role).to_numpy()
                from scipy.stats import spearmanr
                rows.append(dict(role=role, n=int(m.sum()),
                                 mean_pred=round(p[m].mean(), 1),
                                 mean_actual=round(actual[m].mean(), 1),
                                 bias=round((p[m] - actual[m]).mean(), 1),
                                 rmse=round(float(np.sqrt(np.mean((p[m]-actual[m])**2))), 1),
                                 spearman=round(float(spearmanr(p[m], actual[m]).statistic), 3)))
            print(pd.DataFrame(rows).to_string(index=False))

df = pd.DataFrame(results)
print("\n=== Expanding-window summary per model ===")
print(df.groupby("model").agg(mean_gap=("gap", "mean"), mean_rmse=("rmse", "mean"),
                              mean_spearman=("spearman", "mean")).round(2).to_string())
df.to_csv("workspace/cv_diagnostics_rows.csv", index=False)

print("\n=== 2023_24 fold detail (all models) ===")
print(df[df["season"] == "2023_24"][["model", "rmse", "mae", "spearman", "squad_fp", "oracle_fp", "gap"]].round(2).to_string(index=False))
