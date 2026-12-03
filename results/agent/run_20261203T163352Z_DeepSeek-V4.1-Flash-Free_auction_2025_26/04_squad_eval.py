import numpy as np
import pandas as pd
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.stats import spearmanr
from sklearn.linear_model import RidgeCV, HuberRegressor
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error

RNG = 42
pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 80)

hist = pd.read_csv("data/history.csv")

BASE_NUM = ["qt_i", "log_qt_i", "pv_prev", "fm_prev", "gf_prev",
            "pen_goals_prev", "pen_taken_prev", "ass_prev", "gs_prev",
            "pen_saved_prev", "openplay_rate_prev", "pen_share_prev", "gs_rate_prev"]


def add_features(df):
    d = df.copy()
    pv = d["pv_prev"].replace(0, np.nan)
    d["gf_pg"] = d["gf_prev"] / pv
    d["ass_pg"] = d["ass_prev"] / pv
    d["pen_goals_pg"] = d["pen_goals_prev"] / pv
    d["gs_pg"] = d["gs_prev"] / pv
    d["pen_conv"] = np.where(d["pen_taken_prev"] > 0,
                             d["pen_goals_prev"] / d["pen_taken_prev"], 0.0)
    d["openplay_rate_prev"] = d["openplay_rate_prev"].fillna(0.0)
    d["pen_share_prev"] = d["pen_share_prev"].fillna(0.0)
    d["pen_saved_prev"] = d["pen_saved_prev"].fillna(0.0)
    d["gs_rate_prev"] = d["gs_rate_prev"].fillna(0.0)
    d["prev_fp"] = d["fm_prev"] * d["pv_prev"]
    d["prev_fp_sqrt"] = np.sqrt(d["prev_fp"])
    return d


hist_f = add_features(hist)
CAT = ["role", "price_tier"]
SEASONS = sorted(hist_f["season"].unique())


def design(tr, te, feats_num, feats_cat, scale=True):
    ohe = OneHotEncoder(handle_unknown="ignore", sparse_output=False).fit(tr[feats_cat])
    Xtr = np.hstack([tr[feats_num].to_numpy(float), ohe.transform(tr[feats_cat])])
    Xte = np.hstack([te[feats_num].to_numpy(float), ohe.transform(te[feats_cat])])
    imp = SimpleImputer(strategy="median").fit(Xtr)
    Xtr, Xte = imp.transform(Xtr), imp.transform(Xte)
    if scale:
        sc = StandardScaler().fit(Xtr)
        Xtr, Xte = sc.transform(Xtr), sc.transform(Xte)
    return Xtr, Xte


FEATS_BASE = BASE_NUM + ["gf_pg", "ass_pg", "pen_goals_pg", "gs_pg", "pen_conv"]
FEATS_FP = FEATS_BASE + ["prev_fp", "prev_fp_sqrt"]

ALPHAS = [0.1, 1, 3, 10, 30, 100, 300, 1000]


def fit_predict(name, tr, te):
    if name == "carry_forward":
        return (te["fm_prev"] * te["pv_prev"]).to_numpy(float)
    if name == "ridge_base":
        Xtr, Xte = design(tr, te, FEATS_BASE, CAT)
        m = RidgeCV(alphas=ALPHAS).fit(Xtr, tr["fp_total"])
        return m.predict(Xte)
    if name == "huber_fp":
        Xtr, Xte = design(tr, te, FEATS_FP, CAT)
        m = HuberRegressor(alpha=1e-3, epsilon=1.35, max_iter=2000).fit(Xtr, tr["fp_total"])
        return m.predict(Xte)
    if name == "twopart_fp":
        Xtr, Xte = design(tr, te, FEATS_FP, CAT)
        m_pv = RidgeCV(alphas=ALPHAS).fit(Xtr, tr["pv"])
        mask = tr["fm"].notna()
        m_fm = RidgeCV(alphas=ALPHAS).fit(Xtr[mask], tr.loc[mask, "fm"])
        return np.clip(m_pv.predict(Xte), 0, 38) * np.clip(m_fm.predict(Xte), 3, 10)
    if name == "rf_base":
        Xtr, Xte = design(tr, te, FEATS_BASE, CAT, scale=False)
        m = RandomForestRegressor(n_estimators=600, min_samples_leaf=5, max_features=0.6,
                                  random_state=RNG, n_jobs=-1).fit(Xtr, tr["fp_total"])
        return m.predict(Xte)
    if name == "gbr_fp":
        Xtr, Xte = design(tr, te, FEATS_FP, CAT, scale=False)
        m = GradientBoostingRegressor(n_estimators=400, learning_rate=0.03, max_depth=2,
                                      subsample=0.8, random_state=RNG).fit(Xtr, tr["fp_total"])
        return m.predict(Xte)
    if name == "blend_hr":
        Xtr, Xte = design(tr, te, FEATS_FP, CAT)
        mr = RidgeCV(alphas=ALPHAS).fit(Xtr, tr["fp_total"])
        mh = HuberRegressor(alpha=1e-3, epsilon=1.35, max_iter=2000).fit(Xtr, tr["fp_total"])
        return 0.5 * mr.predict(Xte) + 0.5 * mh.predict(Xte)
    raise ValueError(name)


PLAYERS = {"P": 3, "D": 8, "C": 8, "A": 6}
BUDGET = 500


def optimise_squad(df, values):
    n = len(df)
    c = -np.asarray(values, float)
    rows, lb, ub = [], [], []
    role_arr = df["role"].to_numpy()
    for role, quota in PLAYERS.items():
        row = (role_arr == role).astype(float)
        rows.append(row); lb.append(quota); ub.append(quota)
    rows.append(df["qt_i"].to_numpy(float)); lb.append(0); ub.append(BUDGET)
    A = np.vstack(rows)
    res = milp(c=c, constraints=LinearConstraint(A, lb, ub),
               integrality=np.ones(n), bounds=Bounds(0, 1))
    if not res.success:
        raise RuntimeError(res.message)
    x = np.rint(res.x).astype(int)
    return x


MODELS = ["carry_forward", "ridge_base", "huber_fp", "twopart_fp", "rf_base", "gbr_fp", "blend_hr"]
rows = []
chosen_dump = []
for model in MODELS:
    for held in SEASONS:
        tr = hist_f[hist_f["season"] != held]
        te = hist_f[hist_f["season"] == held].reset_index(drop=True)
        pred = np.clip(fit_predict(model, tr, te), 0, 330)
        x = optimise_squad(te, pred)
        actual = te["fp_total"].to_numpy(float)
        oracle_x = optimise_squad(te, actual)
        rows.append(dict(
            model=model, season=held,
            mae=mean_absolute_error(actual, pred),
            spearman=spearmanr(actual, pred).statistic,
            spend=float(te.loc[x == 1, "qt_i"].sum()),
            pred_total=float(pred[x == 1].sum()),
            actual_total=float(actual[x == 1].sum()),
            oracle_total=float(actual[oracle_x == 1].sum()),
            regret=float(actual[oracle_x == 1].sum() - actual[x == 1].sum()),
        ))
        chosen_dump.append(pd.DataFrame({
            "model": model, "season": held, "player_key": te["player_key"],
            "role": te["role"], "qt_i": te["qt_i"], "pred": pred, "actual": actual,
            "chosen": x,
        }))

res = pd.DataFrame(rows)
print("=== Squad simulation, LOSO out-of-sample predictions ===")
agg = res.groupby("model").agg(
    mae=("mae", "mean"), spearman=("spearman", "mean"),
    actual_total=("actual_total", "mean"), regret=("regret", "mean"),
    pred_total=("pred_total", "mean"), spend=("spend", "mean")).round(2)
print(agg.sort_values("actual_total", ascending=False).to_string())
print("\n=== per-season actual squad total ===")
print(res.pivot(index="season", columns="model", values="actual_total").round(1).to_string())
print("\n=== per-season oracle (best possible actual) ===")
print(res[res["model"] == MODELS[0]][["season", "oracle_total"]].round(1).to_string(index=False))

res.to_csv("workspace/squad_simulation.csv", index=False)
pd.concat(chosen_dump, ignore_index=True).to_csv("workspace/squad_chosen_loso.csv", index=False)
print("\nwrote workspace/squad_simulation.csv, workspace/squad_chosen_loso.csv")
