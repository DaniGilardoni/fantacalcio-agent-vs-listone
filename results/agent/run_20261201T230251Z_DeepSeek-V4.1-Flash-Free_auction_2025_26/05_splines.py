import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge, PoissonRegressor
from sklearn.preprocessing import StandardScaler, OneHotEncoder, SplineTransformer
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, mean_squared_error
from scipy.stats import spearmanr

RS = 42
pd.set_option("display.width", 220)
pd.set_option("display.max_columns", 60)

hist = pd.read_csv("data/history.csv")
auc = pd.read_csv("data/auction.csv")
for d in (hist, auc):
    for c in ["gs_prev", "pen_saved_prev", "gs_rate_prev", "openplay_rate_prev", "pen_share_prev"]:
        d[c] = d[c].fillna(0.0)
    d["prev_fp_proxy"] = d["fm_prev"] * d["pv_prev"]
    d["att_return_prev"] = d["gf_prev"] - d["pen_goals_prev"] + d["ass_prev"]
    d["qt_pct_role_season"] = d.groupby(["season", "role"])["qt_i"].rank(pct=True)

num_cols = [
    "log_qt_i", "pv_prev", "fm_prev", "gf_prev", "pen_goals_prev",
    "pen_taken_prev", "ass_prev", "gs_prev", "pen_saved_prev",
    "openplay_rate_prev", "pen_share_prev", "gs_rate_prev",
    "prev_fp_proxy", "att_return_prev", "qt_pct_role_season",
]
cat_cols = ["role", "price_tier"]
all_cols = num_cols + cat_cols
seasons = sorted(hist["season"].unique())
fwd = seasons[1:]


def add_interactions(df):
    d = df.copy()
    for role in ["P", "D", "C", "A"]:
        r = (d["role"] == role).astype(float)
        for c in ["pv_prev", "fm_prev", "log_qt_i", "prev_fp_proxy"]:
            d[f"{c}_x_{role}"] = d[c] * r
    return d


hist_i = add_interactions(hist)
auc_i = add_interactions(auc)
inter_cols = [c for c in hist_i.columns if "_x_" in c]


def pipeline(num_cols_use, kind="plain", alpha=10.0, spline_cols=None):
    transformers = []
    if spline_cols:
        transformers.append(("spl", SplineTransformer(n_knots=4, degree=3, include_bias=False), spline_cols))
        base_num = [c for c in num_cols_use if c not in spline_cols]
        if base_num:
            transformers.append(("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]), base_num))
    else:
        transformers.append(("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]), num_cols_use))
    transformers.append(("cat", OneHotEncoder(handle_unknown="ignore", drop="first"), cat_cols))
    pre = ColumnTransformer(transformers)
    m = Ridge(alpha=alpha)
    return Pipeline([("pre", pre), ("m", m)])


configs = {
    "plain": dict(num=num_cols, spline_cols=None, alpha=10.0, alpha2=None),
    "inter": dict(num=num_cols + inter_cols, spline_cols=None, alpha=20.0),
    "spline3": dict(num=num_cols, spline_cols=["pv_prev", "fm_prev", "log_qt_i"], alpha=20.0),
    "spline_inter": dict(num=num_cols + inter_cols, spline_cols=["pv_prev", "fm_prev", "log_qt_i"], alpha=30.0),
}


def run_config(cfg, decay=1.0):
    preds = pd.Series(index=hist.index, dtype=float)
    for s in fwd:
        tr = hist_i[hist_i["season"] < s]
        te = hist_i[hist_i["season"] == s]
        if cfg["spline_cols"]:
            sl = cfg["spline_cols"]
            pre = ColumnTransformer([
                ("spl", SplineTransformer(n_knots=4, degree=3, include_bias=False), sl),
                ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]),
                 [c for c in cfg["num"] if c not in sl]),
                ("cat", OneHotEncoder(handle_unknown="ignore", drop="first"), cat_cols),
            ])
        else:
            pre = ColumnTransformer([
                ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]), cfg["num"]),
                ("cat", OneHotEncoder(handle_unknown="ignore", drop="first"), cat_cols),
            ])
        mdl = Pipeline([("pre", pre), ("m", Ridge(alpha=cfg["alpha"]))])
        xcols = cfg["num"] + cat_cols
        if decay != 1.0:
            smax = tr["season"].max()
            gap = tr["season"].map({ss: i for i, ss in enumerate(seasons)}) - tr["season"].map(
                {ss: i for i, ss in enumerate(seasons)}).max()
            w = decay ** np.abs(gap.to_numpy())
            mdl.fit(tr[xcols], tr["fp_total"], m__sample_weight=w)
        else:
            mdl.fit(tr[xcols], tr["fp_total"])
        preds.loc[te.index] = mdl.predict(te[xcols])
    mask = hist_i["season"].isin(fwd)
    y = hist_i.loc[mask, "fp_total"]; p = preds[mask]
    return dict(mae=mean_absolute_error(y, p), rmse=np.sqrt(mean_squared_error(y, p)),
                spearman=spearmanr(y, p).correlation)


print("=== spline / interaction configs ===")
rows = []
for name, cfg in configs.items():
    for decay in [1.0, 0.85, 0.7]:
        r = run_config(cfg, decay)
        rows.append(dict(config=name, decay=decay, **r))
print(pd.DataFrame(rows).sort_values("rmse").to_string(index=False))

# --- per-role separate models vs pooled ---
print("\n=== per-role separate linear/ridge ===")
rows2 = []
for kind in ["pooled", "per_role"]:
    preds = pd.Series(index=hist.index, dtype=float)
    for s in fwd:
        tr = hist[hist["season"] < s]; te = hist[hist["season"] == s]
        if kind == "pooled":
            pre = ColumnTransformer([
                ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]), num_cols),
                ("cat", OneHotEncoder(handle_unknown="ignore", drop="first"), cat_cols)])
            mdl = Pipeline([("pre", pre), ("m", Ridge(alpha=10.0))])
            mdl.fit(tr[all_cols], tr["fp_total"])
            preds.loc[te.index] = mdl.predict(te[all_cols])
        else:
            for role in ["P", "D", "C", "A"]:
                trr = tr[tr["role"] == role]; ter = te[te["role"] == role]
                pre = ColumnTransformer([
                    ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]), num_cols),
                    ("cat", OneHotEncoder(handle_unknown="ignore", drop="first"), ["price_tier"])])
                mdl = Pipeline([("pre", pre), ("m", Ridge(alpha=10.0))])
                mdl.fit(trr[num_cols + ["price_tier"]], trr["fp_total"])
                preds.loc[ter.index] = mdl.predict(ter[num_cols + ["price_tier"]])
    mask = hist["season"].isin(fwd)
    y = hist.loc[mask, "fp_total"]; p = preds[mask]
    rows2.append(dict(model=kind, mae=mean_absolute_error(y, p),
                      rmse=np.sqrt(mean_squared_error(y, p)), spearman=spearmanr(y, p).correlation))
print(pd.DataFrame(rows2).to_string(index=False))
