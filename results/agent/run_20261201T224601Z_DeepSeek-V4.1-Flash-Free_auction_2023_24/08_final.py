"""08_final.py - fit the final model, validate it, and write workspace/valuation.json."""
import json
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from scipy.optimize import milp, LinearConstraint, Bounds
from sklearn.linear_model import Ridge
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler

SEED = 42
np.random.seed(SEED)
ALPHA = 5.0
RUN_ID = "2023_24-ridge-rolefp-v1"
MODEL_NAME = "deepseek-v4.1-flash-free"

H = pd.read_csv("../data/history.csv")
A = pd.read_csv("../data/auction.csv")

def featurize(df):
    d = df.copy()
    d["fp_prev"] = d.fm_prev * d.pv_prev
    d["gf_rate"] = d.gf_prev / d.pv_prev.clip(lower=1)
    d["ass_rate"] = d.ass_prev / d.pv_prev.clip(lower=1)
    d["pen_goals_rate"] = d.pen_goals_prev / d.pv_prev.clip(lower=1)
    for r in "PDCA":
        d["r_" + r] = (d.role == r).astype(int)
    # relative price within role and season (consistent across datasets)
    d["qt_pct"] = d.groupby(["season", "role"]).qt_i.rank(pct=True)
    d["tier_low"] = (d.price_tier == "low").astype(int)
    d["tier_mid"] = (d.price_tier == "mid").astype(int)
    d["tier_high"] = (d.price_tier == "high").astype(int)
    return d

BASE = ["log_qt_i", "pv_prev", "fm_prev", "fp_prev", "gf_rate", "ass_rate",
        "pen_goals_rate", "openplay_rate_prev", "pen_share_prev",
        "gs_prev", "gs_rate_prev", "pen_saved_prev"]
ROLES = ["r_P", "r_D", "r_C", "r_A"]
EXTRA = ["qt_pct", "tier_low", "tier_mid", "tier_high"]
INTER = ["fp_prev"]  # interacted with role

def build(train, test):
    dtr, dte = featurize(train), featurize(test)
    cols = BASE + ROLES + EXTRA
    Xtr = dtr[cols].astype(float).values; Xte = dte[cols].astype(float).values
    A1 = dtr[INTER].astype(float).values; B1 = dte[INTER].astype(float).values
    Rtr = dtr[ROLES].astype(float).values; Rte = dte[ROLES].astype(float).values
    Xtr = np.hstack([Xtr] + [A1 * Rtr[:, [i]] for i in range(4)])
    Xte = np.hstack([Xte] + [B1 * Rte[:, [i]] for i in range(4)])
    imp = SimpleImputer(strategy="median").fit(Xtr)
    sc = StandardScaler().fit(imp.transform(Xtr))
    return sc.transform(imp.transform(Xtr)), sc.transform(imp.transform(Xte)), dtr, dte

def fit_predict(train, test, alpha=ALPHA):
    Xtr, Xte, dtr, dte = build(train, test)
    mdl = Ridge(alpha=alpha).fit(Xtr, dtr.fp_total.values)
    return mdl, np.clip(mdl.predict(Xte), 0, None)

def squad_fp(pred, d, budget=500, quotas={"P": 3, "D": 8, "C": 8, "A": 6}):
    n = len(d); cost = d.qt_i.values.astype(float)
    cons = [LinearConstraint(cost.reshape(1, -1), -np.inf, budget)]
    for r, q in quotas.items():
        cons.append(LinearConstraint((d.role.values == r).astype(float).reshape(1, -1), q, q))
    res = milp(c=-np.asarray(pred, float), constraints=cons, integrality=np.ones(n), bounds=Bounds(0, 1))
    return d.fp_total.values[res.x > 0.5].sum() if res.success else None

# ---- 1. leave-one-season-out validation of the EXACT final pipeline ----
rows = []
for te_s in ["2020_21", "2021_22", "2022_23"]:
    tr = H[H.season != te_s]; te = H[H.season == te_s].reset_index(drop=True)
    _, p = fit_predict(tr, te)
    rows.append(dict(season_held_out=te_s, n_test=len(te),
                     MAE=round(np.mean(np.abs(te.fp_total.values - p)), 2),
                     RMSE=round(np.sqrt(np.mean((te.fp_total.values - p) ** 2)), 2),
                     spearman=round(spearmanr(te.fp_total.values, p).correlation, 3),
                     squad_fp_predicted=round(squad_fp(p, te), 1),
                     squad_fp_oracle=round(squad_fp(te.fp_total.values, te), 1)))
val = pd.DataFrame(rows)
val["squad_ratio"] = (val.squad_fp_predicted / val.squad_fp_oracle).round(3)
val.to_csv("08_validation.csv", index=False)
print("Leave-one-season-out validation of final pipeline:")
print(val.to_string(index=False))

# ---- 2. fit on all history, predict auction ----
mdl, pred = fit_predict(H, A)
pred = np.round(pred, 2)

# sanity checks (aggregates only)
assert len(pred) == len(A) == 357
assert A.player_key.is_unique
assert (pred >= 0).all()
print("\npredictions: n =", len(pred))
print("summary by role (n, mean, min, max):")
summ = pd.DataFrame({"role": A.role.values, "pred": pred}).groupby("role").pred.agg(["count", "mean", "min", "max"]).round(2)
print(summ)
print("\ncorr(pred, qt_i) by role:")
for r in "PDCA":
    m = A.role.values == r
    print(" ", r, round(np.corrcoef(pred[m], A.qt_i.values[m])[0, 1], 3))
print("\ntotal predicted fp:", round(pred.sum(), 1), " vs mean history season total:",
      round(H.groupby("season").fp_total.sum().mean(), 1))

# ---- 3. write deliverables ----
out = pd.DataFrame({"player_key": A.player_key, "role": A.role,
                    "qt_i": A.qt_i, "predicted_fp": pred})
out.to_csv("08_predictions.csv", index=False)

method = (
    "Ridge regression (alpha=5) predicting season fp_total directly. "
    "Features: log price, previous-season games, fantamedia, fantasy points "
    "(fm_prev*pv_prev), open-play and penalty involvement rates, goals/assists per game, "
    "goalkeeper goals-conceded and penalty-saved features, role dummies, price percentile "
    "within role-season and price-tier dummies; fm_prev*pv_prev is also interacted with role "
    "so the persistence of past fantasy points can differ by position. Missing role-specific "
    "features imputed with the training median and all features standardised. "
    "Model selected by leave-one-season-out and forward-chaining validation against "
    "role-mean, random-forest, gradient-boosting, log-target and two-part (games x fantamedia) "
    "alternatives, using MAE, Spearman and a squad-selection proxy (maximising actual fp of the "
    "best 3P/8D/8C/6A squad under 500 credits). Final model retrained on all three history "
    "seasons (2020_21 to 2022_23) and applied to every auction.csv row."
)

choices = [
    "Predicted the target fp_total directly (season fantasy points), not a per-game or a value-per-credit measure.",
    "Used only pre-season information available in auction.csv; no 2023_24 outcomes exist in the data.",
    "No rows dropped: all 357 auction rows predicted; all 1096 history rows used for training.",
    "Season fantasy points are treated as the quantity the squad optimiser maximises (matching task statement).",
    "Built previous-season fantasy points as fm_prev * pv_prev, used both as a feature and in a role interaction.",
    "Derived per-game goal, assist and penalty-goal rates; used the provided openplay_rate_prev, pen_share_prev, gs_rate_prev.",
    "Kept goalkeeper-specific (gs_prev, gs_rate_prev, pen_saved_prev) and outfield-specific features; imputed role-inapplicable missing values with the training median via SimpleImputer.",
    "Added price percentile within role and season plus price-tier dummies as relative-price features.",
    "Represented role with four dummies (P, D, C, A); did not fit separate models per role because of small samples, especially goalkeepers.",
    "Interacted fp_prev with role only (not other features), chosen by validation.",
    "Selected ridge alpha=5 after sweeping 1-20 on forward and leave-one-season-out folds.",
    "Compared ridge, robust Huber, random forest, gradient boosting, log-target and two-part hurdle models; rejected tree/log/two-part variants because they had higher MAE or worse rank/squad-proxy performance out of sample.",
    "Model selection metric: MAE primarily, with Spearman rank and a squad-selection proxy (MILP picking 3P/8D/8C/6A under 500 credits) as tie-breakers.",
    "Validation used leave-one-season-out over 2020_21/2021_22/2022_23 plus forward chaining (2020_21 -> 2021_22 and 2020_21+2021_22 -> 2022_23).",
    "Final model retrained on all three past seasons; predictions clipped at zero, rounded to 2 decimals.",
    "Random seed fixed at 42 (affects only the tree baselines, not the final deterministic ridge).",
]

doc = {
    "run_id": RUN_ID,
    "model": MODEL_NAME,
    "season": "2023_24",
    "predictions": [{"player_key": k, "predicted_fp": float(v)}
                    for k, v in zip(A.player_key, pred)],
    "method": method,
    "choices_made": choices,
}
with open("valuation.json", "w") as f:
    json.dump(doc, f, indent=2)
print("\nwrote valuation.json with", len(doc["predictions"]), "predictions")
