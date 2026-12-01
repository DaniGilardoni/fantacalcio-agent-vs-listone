import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge, TweedieRegressor
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, mean_squared_error
from scipy.stats import spearmanr

RS = 42
pd.set_option("display.width", 240)
pd.set_option("display.max_columns", 60)

hist = pd.read_csv("data/history.csv")
auc = pd.read_csv("data/auction.csv")
for d in (hist, auc):
    for c in ["gs_prev", "pen_saved_prev", "gs_rate_prev", "openplay_rate_prev", "pen_share_prev"]:
        d[c] = d[c].fillna(0.0)
    d["prev_fp_proxy"] = d["fm_prev"] * d["pv_prev"]
    d["att_return_prev"] = d["gf_prev"] - d["pen_goals_prev"] + d["ass_prev"]
    d["qt_pct_role_season"] = d.groupby(["season", "role"])["qt_i"].rank(pct=True)
    d["qt_z_role_season"] = d.groupby(["season", "role"])["log_qt_i"].transform(lambda s: (s - s.mean()) / s.std())

cat_cols = ["role", "price_tier"]
seasons = sorted(hist["season"].unique())
fwd = seasons[1:]
sidx = {s: i for i, s in enumerate(seasons)}


def evaluate(num_cols, alpha=10.0, decay=1.0, kind="ridge", target="fp"):
    preds = pd.Series(index=hist.index, dtype=float)
    xcols = num_cols + cat_cols
    for s in fwd:
        tr = hist[hist["season"] < s]; te = hist[hist["season"] == s]
        pre = ColumnTransformer([
            ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]), num_cols),
            ("cat", OneHotEncoder(handle_unknown="ignore", drop="first"), cat_cols)])
        if kind == "ridge":
            m = Ridge(alpha=alpha)
        elif kind == "tweedie":
            m = TweedieRegressor(power=1.5, alpha=alpha, link="log", max_iter=5000)
        mdl = Pipeline([("pre", pre), ("m", m)])
        if target == "fp":
            y = tr["fp_total"].to_numpy()
        elif target == "log":
            y = np.log1p(tr["fp_total"].to_numpy())
        w = None
        if decay != 1.0:
            w = decay ** np.abs(tr["season"].map(sidx).to_numpy() - sidx[s])
        mdl.fit(tr[xcols], y, m__sample_weight=w)
        p = mdl.predict(te[xcols])
        if target == "log":
            p = np.expm1(p)
        preds.loc[te.index] = np.clip(p, 0, None)
    mask = hist["season"].isin(fwd)
    yt = hist.loc[mask, "fp_total"]; p = preds[mask]
    return dict(mae=mean_absolute_error(yt, p), rmse=np.sqrt(mean_squared_error(yt, p)),
                spearman=spearmanr(yt, p).correlation)


compact = ["log_qt_i", "pv_prev", "fm_prev", "prev_fp_proxy"]
mid = ["log_qt_i", "pv_prev", "fm_prev", "prev_fp_proxy", "gf_prev", "ass_prev",
       "att_return_prev", "openplay_rate_prev"]
full = ["log_qt_i", "pv_prev", "fm_prev", "gf_prev", "pen_goals_prev", "pen_taken_prev",
        "ass_prev", "gs_prev", "pen_saved_prev", "openplay_rate_prev", "pen_share_prev",
        "gs_rate_prev", "prev_fp_proxy", "att_return_prev"]
full_pct = full + ["qt_pct_role_season", "qt_z_role_season"]

print("=== feature ablation, ridge ===")
rows = []
for nm, cols in [("compact", compact), ("mid", mid), ("full", full), ("full_pct", full_pct)]:
    for alpha in [3.0, 10.0, 30.0, 100.0]:
        for decay in [1.0, 0.7]:
            rows.append(dict(fs=nm, alpha=alpha, decay=decay, **evaluate(cols, alpha, decay)))
print(pd.DataFrame(rows).sort_values("rmse").head(20).to_string(index=False))

print("\n=== target transforms (ridge) ===")
rows2 = []
for target in ["fp", "log"]:
    for alpha in [3.0, 10.0, 30.0]:
        rows2.append(dict(target=target, alpha=alpha, **evaluate(full, alpha, 0.7, target=target)))
print(pd.DataFrame(rows2).sort_values("rmse").to_string(index=False))

print("\n=== tweedie log-link (ridge-like, no scaling issue) ===")
rows3 = []
for alpha in [0.001, 0.01, 0.1, 1.0]:
    try:
        rows3.append(dict(alpha=alpha, **evaluate(full, alpha, 0.7, kind="tweedie")))
    except Exception as e:
        rows3.append(dict(alpha=alpha, error=str(e)[:60]))
print(pd.DataFrame(rows3).to_string(index=False))
