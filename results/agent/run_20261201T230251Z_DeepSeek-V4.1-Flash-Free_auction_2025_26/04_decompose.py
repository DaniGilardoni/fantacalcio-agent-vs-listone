import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression, Ridge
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

hist["qt_pct_role_season"] = hist.groupby(["season", "role"])["qt_i"].rank(pct=True)
auc["qt_pct_role_season"] = auc.groupby(["season", "role"])["qt_i"].rank(pct=True)

num_cols = [
    "log_qt_i", "pv_prev", "fm_prev", "gf_prev", "pen_goals_prev",
    "pen_taken_prev", "ass_prev", "gs_prev", "pen_saved_prev",
    "openplay_rate_prev", "pen_share_prev", "gs_rate_prev",
    "prev_fp_proxy", "att_return_prev", "qt_pct_role_season",
]
cat_cols = ["role", "price_tier"]
all_cols = num_cols + cat_cols


def mk(kind="ridge", alpha=10.0):
    pre = ColumnTransformer([
        ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]), num_cols),
        ("cat", OneHotEncoder(handle_unknown="ignore", drop="first"), cat_cols),
    ])
    m = Ridge(alpha=alpha) if kind == "ridge" else LinearRegression()
    return Pipeline([("pre", pre), ("m", m)])


seasons = sorted(hist["season"].unique())
fwd = seasons[1:]

# --- predictability of components ---
print("=== component predictability (forward CV, ridge) ===")
for target in ["fp_total", "fm", "pv"]:
    preds = pd.Series(index=hist.index, dtype=float)
    for s in fwd:
        tr = hist[(hist["season"] < s) & hist[target].notna()]
        te = hist[(hist["season"] == s) & hist[target].notna()]
        mdl = mk()
        mdl.fit(tr[all_cols], tr[target])
        preds.loc[te.index] = mdl.predict(te[all_cols])
    mask = hist["season"].isin(fwd) & hist[target].notna()
    y = hist.loc[mask, target]
    p = preds[mask]
    print(f"{target:9s} n={len(y):4d} MAE={mean_absolute_error(y,p):6.2f} "
          f"RMSE={np.sqrt(mean_squared_error(y,p)):6.2f} Spearman={spearmanr(y,p).correlation:.3f}")

# --- combined approaches ---
print("\n=== combined predictors (forward CV) ===")
res = []
for name in ["direct", "product", "product_cal", "sqrt_direct"]:
    preds = pd.Series(index=hist.index, dtype=float)
    for s in fwd:
        tr = hist[hist["season"] < s]
        te = hist[hist["season"] == s]
        if name == "direct":
            m = mk()
            m.fit(tr[all_cols], tr["fp_total"])
            preds.loc[te.index] = m.predict(te[all_cols])
        elif name in ("product", "product_cal"):
            mpv = mk(); mpv.fit(tr[all_cols], tr["pv"])
            mfm = mk(); mfm.fit(tr[tr["fm"].notna()][all_cols], tr.loc[tr["fm"].notna(), "fm"])
            pv_hat = mpv.predict(te[all_cols]).clip(0)
            fm_hat = mfm.predict(te[all_cols]).clip(0)
            p = pv_hat * fm_hat
            if name == "product_cal":
                tr_pv = mpv.predict(tr[all_cols]).clip(0)
                tr_fm = mfm.predict(tr[all_cols]).clip(0)
                base_tr = tr_pv * tr_fm
                k = np.sum(tr["fp_total"] * base_tr) / np.sum(base_tr * base_tr)
                p = p * k
            preds.loc[te.index] = p
        elif name == "sqrt_direct":
            m = mk()
            m.fit(tr[all_cols], np.sqrt(tr["fp_total"]))
            preds.loc[te.index] = np.clip(m.predict(te[all_cols]), 0, None) ** 2
    mask = hist["season"].isin(fwd)
    y = hist.loc[mask, "fp_total"]; p = preds[mask]
    res.append(dict(model=name, mae=mean_absolute_error(y, p),
                    rmse=np.sqrt(mean_squared_error(y, p)),
                    spearman=spearmanr(y, p).correlation))
print(pd.DataFrame(res).to_string(index=False))

# --- per-role direct vs product ---
print("\n=== by role (forward CV) ===")
for name in ["direct", "product_cal"]:
    preds = pd.Series(index=hist.index, dtype=float)
    for s in fwd:
        tr = hist[hist["season"] < s]; te = hist[hist["season"] == s]
        if name == "direct":
            m = mk(); m.fit(tr[all_cols], tr["fp_total"])
            preds.loc[te.index] = m.predict(te[all_cols])
        else:
            mpv = mk(); mpv.fit(tr[all_cols], tr["pv"])
            mfm = mk(); mfm.fit(tr[all_cols], tr["fm"])
            tr_pv = mpv.predict(tr[all_cols]).clip(0); tr_fm = mfm.predict(tr[all_cols]).clip(0)
            base_tr = tr_pv * tr_fm
            k = np.sum(tr["fp_total"] * base_tr) / np.sum(base_tr * base_tr)
            preds.loc[te.index] = mpv.predict(te[all_cols]).clip(0) * mfm.predict(te[all_cols]).clip(0) * k
    for role in ["P", "D", "C", "A"]:
        mask = hist["season"].isin(fwd) & (hist["role"] == role)
        y = hist.loc[mask, "fp_total"]; p = preds[mask]
        print(f"{name:11s} {role} MAE={mean_absolute_error(y,p):6.2f} "
              f"RMSE={np.sqrt(mean_squared_error(y,p)):6.2f} Spearman={spearmanr(y,p).correlation:.3f}")
