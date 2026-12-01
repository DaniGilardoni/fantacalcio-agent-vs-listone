import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, mean_squared_error
from scipy.stats import spearmanr

hist = pd.read_csv("data/history.csv")
for c in ["gs_prev", "pen_saved_prev", "gs_rate_prev", "openplay_rate_prev", "pen_share_prev"]:
    hist[c] = hist[c].fillna(0.0)
hist["prev_fp_proxy"] = hist["fm_prev"] * hist["pv_prev"]
hist["att_return_prev"] = hist["gf_prev"] - hist["pen_goals_prev"] + hist["ass_prev"]
hist["qt_pct_role_season"] = hist.groupby(["season", "role"])["qt_i"].rank(pct=True)
hist["qt_z_role_season"] = hist.groupby(["season", "role"])["log_qt_i"].transform(lambda s: (s - s.mean()) / s.std(ddof=0))

num_cols = ["log_qt_i", "pv_prev", "fm_prev", "gf_prev", "pen_goals_prev", "pen_taken_prev",
            "ass_prev", "gs_prev", "pen_saved_prev", "openplay_rate_prev", "pen_share_prev",
            "gs_rate_prev", "prev_fp_proxy", "att_return_prev", "qt_pct_role_season", "qt_z_role_season"]
cat_cols = ["role", "price_tier"]
xcols = num_cols + cat_cols
seasons = sorted(hist["season"].unique())
alpha = 10.0


def fit_pred(tr, te):
    pre = ColumnTransformer([
        ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]), num_cols),
        ("cat", OneHotEncoder(handle_unknown="ignore", drop="first"), cat_cols)])
    m = Pipeline([("pre", pre), ("m", Ridge(alpha=alpha))])
    m.fit(tr[xcols], tr["fp_total"])
    return m.predict(te[xcols])


# OOF predictions with 3-season window for all forward seasons
oof = pd.Series(index=hist.index, dtype=float)
for s in seasons[1:]:
    k = seasons.index(s)
    tr = hist[hist["season"].isin(seasons[max(0, k - 3):k])]
    te = hist[hist["season"] == s]
    oof.loc[te.index] = fit_pred(tr, te)

print("=== calibration fitted on earlier seasons, applied to later ===")
early = hist["season"].isin(["2021_22", "2022_23"])
late = hist["season"].isin(["2023_24", "2024_25"])
for name, fit_mask, apply_mask in [("early->late", early, late), ("late->early", late, early)]:
    yf = hist.loc[fit_mask, "fp_total"].to_numpy()
    pf = oof[fit_mask].to_numpy()
    A = np.vstack([np.ones_like(pf), pf]).T
    coef, *_ = np.linalg.lstsq(A, yf, rcond=None)
    ya = hist.loc[apply_mask, "fp_total"].to_numpy()
    pa = oof[apply_mask].to_numpy()
    print(name, "calib a=%.2f b=%.3f" % (coef[0], coef[1]))
    print("  raw   RMSE %.3f  MAE %.3f" % (np.sqrt(mean_squared_error(ya, pa)), mean_absolute_error(ya, pa)))
    pc = coef[0] + coef[1] * pa
    print("  recal RMSE %.3f  MAE %.3f" % (np.sqrt(mean_squared_error(ya, pc)), mean_absolute_error(ya, pc)))

mask = hist["season"].isin(seasons[1:])
y = hist.loc[mask, "fp_total"]; p = oof[mask]
A = np.vstack([np.ones_like(p), p]).T
coef, *_ = np.linalg.lstsq(A, y, rcond=None)
print("\nfull-OOF calibration a=%.2f b=%.3f" % (coef[0], coef[1]))
print("raw RMSE %.3f vs recal in-sample RMSE %.3f" % (
    np.sqrt(mean_squared_error(y, p)),
    np.sqrt(mean_squared_error(y, coef[0] + coef[1] * p))))
