import json
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, mean_squared_error
from scipy.stats import spearmanr
import jsonschema

SEED = 42
MODEL_NAME = "deepseek-v4.1-flash-free"
ALPHA = 10.0
SEASONS_WINDOW = ["2022_23", "2023_24", "2024_25"]

hist = pd.read_csv("data/history.csv")
auc = pd.read_csv("data/auction.csv")
print("loaded history rows:", len(hist), "auction rows:", len(auc), "| no rows dropped from auction")


def add_features(df):
    d = df.copy()
    for c in ["gs_prev", "pen_saved_prev", "gs_rate_prev", "openplay_rate_prev", "pen_share_prev"]:
        d[c] = d[c].fillna(0.0)
    d["prev_fp_proxy"] = d["fm_prev"] * d["pv_prev"]
    d["att_return_prev"] = d["gf_prev"] - d["pen_goals_prev"] + d["ass_prev"]
    d["qt_pct_role_season"] = d.groupby(["season", "role"])["qt_i"].rank(pct=True)
    d["qt_z_role_season"] = d.groupby(["season", "role"])["log_qt_i"].transform(
        lambda s: (s - s.mean()) / s.std(ddof=0))
    return d


hist = add_features(hist)
auc = add_features(auc)

num_cols = [
    "log_qt_i", "pv_prev", "fm_prev", "gf_prev", "pen_goals_prev", "pen_taken_prev",
    "ass_prev", "gs_prev", "pen_saved_prev", "openplay_rate_prev", "pen_share_prev",
    "gs_rate_prev", "prev_fp_proxy", "att_return_prev", "qt_pct_role_season",
    "qt_z_role_season",
]
cat_cols = ["role", "price_tier"]
xcols = num_cols + cat_cols

train = hist[hist["season"].isin(SEASONS_WINDOW)].copy()
print("training rows (window", SEASONS_WINDOW, "):", len(train))
print("auction feature NaNs before imputation:", int(auc[num_cols].isna().sum().sum()),
      "(structural role-specific blanks)")

pre = ColumnTransformer([
    ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]), num_cols),
    ("cat", OneHotEncoder(handle_unknown="ignore", drop="first"), cat_cols),
])
model = Pipeline([("pre", pre), ("m", Ridge(alpha=ALPHA))])
model.fit(train[xcols], train["fp_total"])

raw_pred = model.predict(auc[xcols])
neg = int((raw_pred < 0).sum())
pred = np.clip(raw_pred, 0, None)
print("negative ridge predictions clipped to 0:", neg)

# time CV reference (window=3, alpha=10) for reporting
all_seasons = sorted(hist["season"].unique())
cv_pred = pd.Series(index=hist.index, dtype=float)
cv_seasons = ["2023_24", "2024_25"]
for s in cv_seasons:
    k = all_seasons.index(s)
    win_seasons = all_seasons[max(0, k - 3):k]
    tr = hist[hist["season"].isin(win_seasons)]
    idx = hist["season"] == s
    m = Pipeline([("pre", ColumnTransformer([
        ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]), num_cols),
        ("cat", OneHotEncoder(handle_unknown="ignore", drop="first"), cat_cols)])),
        ("m", Ridge(alpha=ALPHA))])
    m.fit(tr[xcols], tr["fp_total"])
    cv_pred.loc[idx] = m.predict(hist.loc[idx, xcols])
mask = hist["season"].isin(cv_seasons) & hist["fp_total"].notna()
cv_mae = mean_absolute_error(hist.loc[mask, "fp_total"], cv_pred[mask])
cv_rmse = np.sqrt(mean_squared_error(hist.loc[mask, "fp_total"], cv_pred[mask]))
cv_sp = spearmanr(hist.loc[mask, "fp_total"], cv_pred[mask]).correlation
print("time-CV (2023_24,2024_25) MAE %.2f RMSE %.2f Spearman %.3f" % (cv_mae, cv_rmse, cv_sp))

out = auc[["player_key", "role", "qt_i", "pv_prev", "fm_prev"]].copy()
out["predicted_fp"] = pred
out = out.sort_values(["role", "predicted_fp"], ascending=[True, False]).reset_index(drop=True)
out.to_csv("workspace/predictions.csv", index=False)

summary = out.groupby("role")["predicted_fp"].agg(["count", "mean", "std", "min", "max"]).reset_index()
summary.to_csv("workspace/prediction_summary.csv", index=False)
print("\nprediction summary by role:")
print(summary.round(2).to_string(index=False))

# coefficients (on standardized numeric + one-hot cat)
ohe = model.named_steps["pre"].named_transformers_["cat"]
cat_names = list(ohe.get_feature_names_out(cat_cols))
coef = model.named_steps["m"].coef_
coef_df = pd.DataFrame({"term": num_cols + cat_names, "coef": coef})
coef_df.to_csv("workspace/model_coefficients.csv", index=False)
print("\ntop |coef| terms:")
print(coef_df.reindex(coef_df["coef"].abs().sort_values(ascending=False).index).head(10).round(2).to_string(index=False))

predictions = [{"player_key": r.player_key, "predicted_fp": round(float(r.predicted_fp), 4)}
               for r in out.itertuples(index=False)]

method = (
    "Ridge regression (alpha=10) predicting season fantasy points fp_total directly, as the "
    "conditional mean to be maximised by the auction optimizer. Features are pre-season only: "
    "initial price (log_qt_i, price_tier, within-role-season price percentile and z-score), "
    "previous-season playing time and production (pv_prev, fm_prev, goals, penalty goals and "
    "taken, assists, goals conceded, penalties saved, open-play rate, penalty share, goals-"
    "conceded rate), plus derived prev_fp_proxy = fm_prev*pv_prev and att_return_prev = "
    "gf_prev - pen_goals_prev + ass_prev, and role. Numeric features are median-imputed and "
    "standardised, role and price_tier one-hot encoded. The model is fitted on the three most "
    "recent completed seasons (2022_23, 2023_24, 2024_25), chosen by forward-chaining "
    "validation (train on prior seasons, test the next). Negative fitted values are clipped to "
    "0. No 2025_26 outcomes are used."
)

choices_made = [
    "Target is season fantasy points fp_total = fm * pv; directly regressing fp_total (the conditional mean) is the right quantity for a linear budget/roster optimizer.",
    "Used only information known before each season: the auction file columns plus within-cohort price ranks; history-only outcomes (left_serie_a, pv, fm, fp_total) are never used as inputs.",
    "Compared direct fp_total regression with a two-stage product of predicted pv and predicted fm, sqrt-target and log1p-target models; direct regression on the raw scale gave the best or equal validation RMSE, so it was kept.",
    "Compared linear/ridge, random forest, extra trees and gradient boosting; the regularised linear models generalised best on ~1,800 historical rows and were kept.",
    "Tested added multi-season career features (prior-season mean/last/best fp, mean pv, pv-weighted mean fm) and spline/interaction expansions; these did not improve forward-chaining validation, so they were left out.",
    "Role-specific models and role interactions were tested and did not beat the pooled model with role dummies.",
    "Numeric features are median-imputed and standardised; structural missing values for role-specific stats (gk columns for outfielders, outfield columns for goalkeepers) are set to 0 because their absence is determined by role.",
    "Feature set includes within-role-season price percentile and z-score of log price in addition to raw log price, price tier and previous-season statistics.",
    "Model selection used forward-chaining validation across 2021_22-2024_25 (train only on earlier seasons), with RMSE as primary criterion and MAE/Spearman as secondary; final configuration was the 3-season window with alpha=10.",
    "Final model trained on the three most recent completed seasons (2022_23, 2023_24, 2024_25) without recency decay inside the window; grids over 3-, 4- and 5-season windows and exponential decay were within validation noise, and 3 recent seasons had the lowest CV RMSE.",
    "Ridge penalty alpha=10 selected from a small grid (3, 10, 30, 100) on forward-chaining RMSE.",
    "Post-hoc linear recalibration of predictions was tested with cross-season splits (fit on earlier seasons, apply to later and vice versa); it lowered RMSE by at most 0.2 points but raised MAE, so it was not applied.",
    "Predictions are produced for all 362 auction rows, one per player_key; final negative values are clipped to 0.",
    "Random seed is fixed at 42; Ridge is deterministic, so results are reproducible.",
    "No causal claims are made; predictions are associational and exploit the strong within-role relation between listone price, previous-season production and next-season fantasy points.",
]

instance = {
    "run_id": "2025_26_ridge_w3_a10_seed42",
    "model": MODEL_NAME,
    "season": "2025_26",
    "predictions": predictions,
    "method": method,
    "choices_made": choices_made,
}

schema = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "$id": "fanta-project/valuation.schema.json",
    "title": "Fantacalcio auction valuation",
    "type": "object",
    "additionalProperties": False,
    "required": ["run_id", "model", "season", "predictions", "method", "choices_made"],
    "properties": {
        "run_id": {"type": "string", "minLength": 1},
        "model": {"type": ["string", "null"]},
        "season": {"type": "string", "pattern": "^20[0-9]{2}_[0-9]{2}$"},
        "predictions": {
            "type": "array", "minItems": 1,
            "items": {
                "type": "object", "additionalProperties": False,
                "required": ["player_key", "predicted_fp"],
                "properties": {
                    "player_key": {"type": "string", "pattern": "^P[0-9]{4}$"},
                    "predicted_fp": {"type": "number"},
                },
            },
        },
        "method": {"type": "string", "minLength": 1},
        "choices_made": {"type": "array", "items": {"type": "string"}},
    },
}

jsonschema.validate(instance, schema)
assert len(predictions) == len(auc)
assert len(set(p["player_key"] for p in predictions)) == len(auc)
assert set(p["player_key"] for p in predictions) == set(auc["player_key"])

with open("workspace/valuation.json", "w") as f:
    json.dump(instance, f, indent=2)

print("\nwrote workspace/valuation.json with", len(predictions), "predictions; schema validation passed")
