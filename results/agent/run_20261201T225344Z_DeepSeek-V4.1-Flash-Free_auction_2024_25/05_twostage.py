import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from fanta_lib import (load_data, make_outcome, build_features, FEATURE_SETS, ROLES,
                       SIDX, SEASONS, per_role_fit_predict, ridge_fn, rf_fn, evaluate)

SEED = 42
hist, auc = load_data()
outcome = make_outcome(hist)
Xh = build_features(hist, outcome)

PV_FEATS = {r: ["log_qt_i", "pv_prev", "tier_low", "tier_high", "wpv", "lag2_pv", "n_prior"]
            for r in ROLES}
FM_OUT = ["fm_prev", "fp_prev", "gf_pg", "ass_pg", "openplay_rate_prev", "pen_share_prev",
          "log_qt_i", "wfm", "lag2_fm"]
FM_GOAL = ["fm_prev", "fp_prev", "gs_rate_prev", "gs_pg", "pen_saved_rate", "log_qt_i",
           "wfm", "lag2_fm"]
FM_FEATS = {"P": FM_GOAL, "D": FM_OUT, "C": FM_OUT, "A": FM_OUT}


def twostage_fit_predict(train_df, Xtr, ytr, val_df, Xva, alpha_pv=10.0, alpha_fm=10.0):
    pv_pred = np.zeros(len(val_df))
    fm_pred = np.zeros(len(val_df))
    for r in ROLES:
        trm = (train_df["role"] == r).to_numpy()
        vam = (val_df["role"] == r).to_numpy()
        if vam.sum() == 0 or trm.sum() == 0:
            continue
        m = make_pipeline(StandardScaler(), Ridge(alpha=alpha_pv))
        m.fit(Xtr.loc[trm, PV_FEATS[r]], train_df.loc[trm, "pv"].to_numpy())
        pv_pred[vam] = m.predict(Xva.loc[vam, PV_FEATS[r]])
        # fm model on rows that actually played
        fm_ok = trm & (train_df["pv"].to_numpy() > 0) & train_df["fm"].notna().to_numpy()
        m2 = make_pipeline(StandardScaler(), Ridge(alpha=alpha_fm))
        m2.fit(Xtr.loc[fm_ok, FM_FEATS[r]], train_df.loc[fm_ok, "fm"].to_numpy())
        fm_pred[vam] = m2.predict(Xva.loc[vam, FM_FEATS[r]])
    pv_pred = np.clip(pv_pred, 0, 38)
    fm_pred = np.clip(fm_pred, 2.0, 10.0)
    return pv_pred * fm_pred


def direct_ridge(train_df, Xtr, ytr, val_df, Xva, fs, alpha):
    return per_role_fit_predict(train_df, Xtr, ytr, val_df, Xva, FEATURE_SETS[fs], ridge_fn(alpha))


def get_fold_predictions(predict_fn, scheme):
    out = []
    if scheme == "expanding":
        folds = [("2021_22", 1), ("2022_23", 2), ("2023_24", 3)]
    else:
        folds = [(s, SIDX[s]) for s in SEASONS[:4]]
    for vname, vs in folds:
        if scheme == "expanding":
            tr = hist["sidx"] < vs
            va = hist["sidx"] == vs
        else:
            tr = hist["sidx"] != vs
            va = hist["sidx"] == vs
        tr_df = hist[tr].reset_index(drop=True)
        va_df = hist[va].reset_index(drop=True)
        Xtr = Xh[tr].reset_index(drop=True)
        Xva = Xh[va].reset_index(drop=True)
        ytr = hist["fp_total"].to_numpy()[tr.to_numpy()]
        actual = hist["fp_total"].to_numpy()[va.to_numpy()]
        pred = predict_fn(tr_df, Xtr, ytr, va_df, Xva)
        out.append(dict(season=vname, pred=pred, df=va_df, actual=actual))
    return out


def summarize(name, folds):
    rows = []
    for f in folds:
        r = evaluate(f["pred"], f["df"], f["actual"])
        r.update(model=name, season=f["season"])
        rows.append(r)
    return pd.DataFrame(rows)


candidates = {
    "direct_core_a1": lambda tr, Xtr, ytr, va, Xva: direct_ridge(tr, Xtr, ytr, va, Xva, "core", 1.0),
    "direct_full_a10": lambda tr, Xtr, ytr, va, Xva: direct_ridge(tr, Xtr, ytr, va, Xva, "full", 10.0),
    "twostage_a10": lambda tr, Xtr, ytr, va, Xva: twostage_fit_predict(tr, Xtr, ytr, va, Xva, 10.0, 10.0),
    "twostage_a30": lambda tr, Xtr, ytr, va, Xva: twostage_fit_predict(tr, Xtr, ytr, va, Xva, 30.0, 30.0),
    "twostage_a100": lambda tr, Xtr, ytr, va, Xva: twostage_fit_predict(tr, Xtr, ytr, va, Xva, 100.0, 100.0),
    "rf_full": lambda tr, Xtr, ytr, va, Xva: per_role_fit_predict(tr, Xtr, ytr, va, Xva, FEATURE_SETS["full"], rf_fn()),
    "naive": lambda tr, Xtr, ytr, va, Xva: np.clip(Xva["fp_prev"].to_numpy(), 0, None),
}

all_rows = []
fold_store = {}
for scheme in ["expanding", "loo"]:
    for name, fn in candidates.items():
        folds = get_fold_predictions(fn, scheme)
        fold_store[(scheme, name)] = folds
        d = summarize(name, folds)
        d["scheme"] = scheme
        all_rows.append(d)

base = pd.concat(all_rows, ignore_index=True)
base.to_csv("workspace/cv_twostage_rows.csv", index=False)

# blends of direct + twostage + rf
blend_rows = []
for scheme in ["expanding", "loo"]:
    direct = fold_store[(scheme, "direct_core_a1")]
    two = fold_store[(scheme, "twostage_a30")]
    rf = fold_store[(scheme, "rf_full")]
    for w in [0.0, 0.2, 0.4, 0.5, 0.6, 0.8, 1.0]:
        folds = []
        for fd, ft, fr in zip(direct, two, rf):
            p = w * fd["pred"] + (1 - w) * ft["pred"]
            folds.append(dict(season=fd["season"], pred=p, df=fd["df"], actual=fd["actual"]))
        d = summarize(f"blend_direct{int(w*10)}_two{int((1-w)*10)}", folds)
        d["scheme"] = scheme
        blend_rows.append(d)
    for w in [0.0, 0.25, 0.5, 0.75, 1.0]:
        folds = []
        for fd, fr in zip(direct, rf):
            p = w * fd["pred"] + (1 - w) * fr["pred"]
            folds.append(dict(season=fd["season"], pred=p, df=fd["df"], actual=fd["actual"]))
        d = summarize(f"blend_direct{int(w*4)}_rf{int((1-w)*4)}", folds)
        d["scheme"] = scheme
        blend_rows.append(d)

blend = pd.concat(blend_rows, ignore_index=True)
blend.to_csv("workspace/cv_blend_rows.csv", index=False)

everything = pd.concat([base, blend], ignore_index=True)
summary = everything.groupby(["model", "scheme"]).agg(
    mean_rmse=("rmse", "mean"), mean_mae=("mae", "mean"),
    mean_spearman=("spearman", "mean"), mean_gap=("gap", "mean"),
    mean_squad=("squad_fp", "mean")).round(3).reset_index()
piv = summary.pivot(index="model", columns="scheme",
                    values=["mean_gap", "mean_rmse", "mean_spearman"])
piv.columns = [f"{a}_{b}" for a, b in piv.columns]
piv["avg_gap"] = piv[["mean_gap_expanding", "mean_gap_loo"]].mean(axis=1)
piv["avg_rmse"] = piv[["mean_rmse_expanding", "mean_rmse_loo"]].mean(axis=1)
piv["avg_spearman"] = piv[["mean_spearman_expanding", "mean_spearman_loo"]].mean(axis=1)
piv = piv.sort_values("avg_rmse")
print("=== TWO-STAGE / BLEND SUMMARY (sorted by avg RMSE) ===")
print(piv.round(3).to_string())
piv.to_csv("workspace/cv_twostage_summary.csv")
