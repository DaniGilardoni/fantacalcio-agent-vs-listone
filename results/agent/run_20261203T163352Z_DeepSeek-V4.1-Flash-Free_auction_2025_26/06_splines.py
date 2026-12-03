import numpy as np
import pandas as pd
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.stats import spearmanr
from sklearn.linear_model import RidgeCV, HuberRegressor, LinearRegression
from sklearn.preprocessing import StandardScaler, OneHotEncoder, SplineTransformer
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

RNG = 42
pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 80)

hist = pd.read_csv("data/history.csv")
SEASONS = sorted(hist["season"].unique())

print("=== price and target by role ===")
print(hist.groupby("role").agg(n=("fp_total", "size"), qt_mean=("qt_i", "mean"),
                               qt_min=("qt_i", "min"), qt_max=("qt_i", "max"),
                               fp_mean=("fp_total", "mean"), fp_sd=("fp_total", "std")).round(1))

print("\n=== fp_total by price_tier and role ===")
print(hist.groupby(["role", "price_tier"])["fp_total"].agg(["count", "mean", "median", "std"]).round(1))

print("\n=== fp_total by qt_i quintile (all roles) ===")
hist["qt_bin"] = pd.qcut(hist["qt_i"], 5, duplicates="drop")
print(hist.groupby("qt_bin", observed=True).agg(n=("fp_total", "size"), qt_mean=("qt_i", "mean"),
      fp_mean=("fp_total", "mean"), fp_median=("fp_total", "median")).round(1))


def prep(df):
    d = df.copy()
    pv = d["pv_prev"].replace(0, np.nan)
    d["gf_pg"] = d["gf_prev"] / pv
    d["openplay_rate_prev"] = d["openplay_rate_prev"].fillna(0)
    d["pen_share_prev"] = d["pen_share_prev"].fillna(0)
    d["pen_saved_prev"] = d["pen_saved_prev"].fillna(0)
    d["gs_rate_prev"] = d["gs_rate_prev"].fillna(0)
    d["prev_fp"] = d["fm_prev"] * d["pv_prev"]
    return d


H = prep(hist)


def spline_basis(tr_vals, te_vals, n_knots=5, degree=3):
    st = SplineTransformer(n_knots=n_knots, degree=degree, include_bias=False,
                           extrapolation="linear").fit(tr_vals.reshape(-1, 1))
    return st.transform(tr_vals.reshape(-1, 1)), st.transform(te_vals.reshape(-1, 1))


def build(tr, te, use_prev, role_spline, n_knots=5):
    role_ohe = OneHotEncoder(handle_unknown="ignore", sparse_output=False).fit(tr[["role"]])
    Rtr, Rte = role_ohe.transform(tr[["role"]]), role_ohe.transform(te[["role"]])
    parts_tr, parts_te = [Rtr], [Rte]

    def add_col(col, interact_role):
        b_tr, b_te = spline_basis(tr[col].to_numpy(float), te[col].to_numpy(float), n_knots)
        parts_tr.append(b_tr); parts_te.append(b_te)
        if interact_role:
            for j in range(Rtr.shape[1]):
                parts_tr.append(b_tr * Rtr[:, [j]])
                parts_te.append(b_te * Rte[:, [j]])

    add_col("log_qt_i", role_spline)
    if use_prev:
        add_col("pv_prev", role_spline)
        add_col("fm_prev", role_spline)
        add_col("prev_fp", role_spline)
        parts_tr.append(tr[["gf_pg", "openplay_rate_prev", "pen_share_prev",
                            "pen_saved_prev", "gs_rate_prev"]].to_numpy(float))
        parts_te.append(te[["gf_pg", "openplay_rate_prev", "pen_share_prev",
                            "pen_saved_prev", "gs_rate_prev"]].to_numpy(float))
    Xtr = np.hstack(parts_tr); Xte = np.hstack(parts_te)
    imp = SimpleImputer(strategy="median").fit(Xtr)
    Xtr, Xte = imp.transform(Xtr), imp.transform(Xte)
    sc = StandardScaler().fit(Xtr)
    return sc.transform(Xtr), sc.transform(Xte)


PLAYERS = {"P": 3, "D": 8, "C": 8, "A": 6}
BUDGET = 500


def optimise_squad(df, values):
    n = len(df)
    rows, lb, ub = [], [], []
    for role, quota in PLAYERS.items():
        rows.append((df["role"] == role).to_numpy(float)); lb.append(quota); ub.append(quota)
    rows.append(df["qt_i"].to_numpy(float)); lb.append(0); ub.append(BUDGET)
    res = milp(c=-np.asarray(values, float), constraints=LinearConstraint(np.vstack(rows), lb, ub),
               integrality=np.ones(n), bounds=Bounds(0, 1))
    if not res.success:
        raise RuntimeError(res.message)
    return np.rint(res.x).astype(int)


configs = [
    ("spline_q", False, False, "ridge"),
    ("spline_q_role", False, True, "ridge"),
    ("spline_q_role_prev", True, True, "ridge"),
    ("spline_q_role_prev_huber", True, True, "huber"),
    ("spline_q_role_huber", False, True, "huber"),
    ("spline_q_prev", True, False, "ridge"),
]

metrics_rows, squad_rows = [], []
for name, use_prev, role_spline, mdl in configs:
    for held in SEASONS:
        tr = H[H["season"] != held].reset_index(drop=True)
        te = H[H["season"] == held].reset_index(drop=True)
        Xtr, Xte = build(tr, te, use_prev, role_spline)
        if mdl == "ridge":
            m = RidgeCV(alphas=[0.1, 1, 3, 10, 30, 100, 300, 1000]).fit(Xtr, tr["fp_total"])
        else:
            m = HuberRegressor(alpha=1e-3, epsilon=1.35, max_iter=3000).fit(Xtr, tr["fp_total"])
        p = np.clip(m.predict(Xte), 0, 330)
        y = te["fp_total"].to_numpy(float)
        x = optimise_squad(te, p)
        xo = optimise_squad(te, y)
        metrics_rows.append(dict(config=name, season=held,
                                 mae=mean_absolute_error(y, p),
                                 rmse=mean_squared_error(y, p) ** 0.5,
                                 r2=r2_score(y, p), spearman=spearmanr(y, p).statistic))
        squad_rows.append(dict(config=name, season=held,
                               actual_total=float(y[x == 1].sum()),
                               oracle_total=float(y[xo == 1].sum()),
                               regret=float(y[xo == 1].sum() - y[x == 1].sum()),
                               pred_total=float(p[x == 1].sum()),
                               spend=float(te.loc[x == 1, "qt_i"].sum())))
        print(f"{name:28s} {held} MAE {mean_absolute_error(y, p):5.1f} "
              f"R2 {r2_score(y, p):.3f} rho {spearmanr(y, p).statistic:.3f} "
              f"squad {y[x == 1].sum():.0f}")

met = pd.DataFrame(metrics_rows)
sq = pd.DataFrame(squad_rows)
print("\n=== aggregate CV ===")
print(met.groupby("config")[["mae", "rmse", "r2", "spearman"]].mean().round(3).sort_values("mae"))
print("\n=== aggregate squad sim ===")
print(sq.groupby("config")[["actual_total", "regret", "pred_total", "spend"]].mean().round(1).sort_values("actual_total", ascending=False))

met.to_csv("workspace/spline_cv_metrics.csv", index=False)
sq.to_csv("workspace/spline_cv_squad.csv", index=False)
print("\nwrote workspace/spline_cv_metrics.csv, workspace/spline_cv_squad.csv")
