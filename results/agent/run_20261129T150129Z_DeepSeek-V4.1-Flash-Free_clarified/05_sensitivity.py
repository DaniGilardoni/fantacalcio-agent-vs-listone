"""05_sensitivity.py

Sensitivity of the two nominal pair candidates to tenure and to the
definition of "predicted together", plus the 2x2 structure that drives them.

Outputs:
  workspace/table_08_candidate_2x2.csv
  workspace/table_09_sensitivity.csv
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import chi2

RNG_SEED = 20261129
np.random.seed(RNG_SEED)

ROOT = Path(__file__).resolve().parents[1]
WS = ROOT / "workspace"
df = pd.read_csv(ROOT / "data" / "clean.csv")
df["churn"] = (df["Churn"].str.strip() == "Yes").astype(int)
low = df[df["tenure"] >= 24].copy().reset_index(drop=True)
y = low["churn"].to_numpy()
n = len(low)
baseline = float(y.mean())

CAND = [
    ("PhoneService", "Yes", "OnlineBackup", "No"),
    ("MultipleLines", "Yes", "InternetService", "Fiber optic"),
]


def dummies(s):
    return pd.get_dummies(s.astype(str), drop_first=True, dtype=float).to_numpy()


def cell_interaction(idx, ca, va, cb, vb, tenure_mode, adj_contract_pay):
    yy = y[idx]
    x1 = (low[ca] == va).to_numpy().astype(float)[idx]
    x2 = (low[cb] == vb).to_numpy().astype(float)[idx]
    x12 = x1 * x2
    one = np.ones(len(idx))
    parts = [one, x1, x2]
    if tenure_mode == "linear":
        parts.append(low["tenure"].to_numpy().astype(float)[idx])
    elif tenure_mode == "quadratic":
        t = low["tenure"].to_numpy().astype(float)[idx]
        parts += [t, t ** 2]
    elif tenure_mode == "bins":
        tb = pd.cut(low["tenure"].to_numpy()[idx],
                    bins=[23, 36, 48, 60, 72], labels=False)
        parts.append(pd.get_dummies(tb, drop_first=True, dtype=float).to_numpy())
    if adj_contract_pay:
        parts.append(dummies(low["Contract"])[idx])
        parts.append(dummies(low["PaymentMethod"])[idx])
    X0 = np.column_stack(parts)
    X1 = np.column_stack([X0, x12])
    if np.linalg.matrix_rank(X1) < X1.shape[1]:
        return np.nan, np.nan
    m0 = sm.GLM(yy, X0, family=sm.families.Binomial()).fit()
    m1 = sm.GLM(yy, X1, family=sm.families.Binomial()).fit()
    lr = max(0.0, 2 * (m1.llf - m0.llf))
    p2 = float(chi2.sf(lr, 1))
    c = float(m1.params[-1])
    return c, (p2 / 2 if c > 0 else 1 - p2 / 2)


rows = []
for ca, va, cb, vb in CAND:
    x1 = (low[ca] == va).to_numpy().astype(float)
    x2 = (low[cb] == vb).to_numpy().astype(float)
    cell = (x1 * x2).astype(bool)
    k = int(y[cell].sum()); nc = int(cell.sum())
    p_obs = k / nc
    # 2x2 table
    tab = []
    for a in [1, 0]:
        for b in [1, 0]:
            m = (x1 == a) & (x2 == b)
            tab.append({"col_a": ca, "val_a": va if a else f"not {va}",
                        "col_b": cb, "val_b": vb if b else f"not {vb}",
                        "n": int(m.sum()), "churns": int(y[m].sum()),
                        "churn_rate": float(y[m].mean()),
                        "mean_tenure": float(low.loc[m, "tenure"].mean())})
    pd.DataFrame(tab).to_csv(
        WS / f"table_08_candidate_2x2_{ca}_{cb}.csv", index=False)

    idx_all = np.arange(n)
    for tm in ["none", "linear", "quadratic", "bins"]:
        for adj in [False, True]:
            c, pv = cell_interaction(idx_all, ca, va, cb, vb, tm, adj)
            rows.append({"combination": f"{ca}={va} & {cb}={vb}",
                         "tenure_adjust": tm, "contract_pay_adjust": adj,
                         "coef": c, "p_interaction": pv,
                         "scope": "all low-risk"})
    # within tenure strata
    for lo, hi in [(24, 36), (36, 48), (48, 60), (60, 72)]:
        idx = np.where((low["tenure"].to_numpy() >= lo) &
                       (low["tenure"].to_numpy() < (hi + 1)))[0]
        c, pv = cell_interaction(idx, ca, va, cb, vb, "none", False)
        rows.append({"combination": f"{ca}={va} & {cb}={vb}",
                     "tenure_adjust": "stratum", "contract_pay_adjust": False,
                     "coef": c, "p_interaction": pv,
                     "scope": f"tenure {lo}-{hi}"})

sens = pd.DataFrame(rows)
sens.to_csv(WS / "table_09_sensitivity.csv", index=False)
pd.set_option("display.width", 200)
pd.set_option("display.max_rows", 100)
print("[sensitivity] interaction p-values")
print(sens.to_string(index=False, float_format=lambda x: f"{x:.4f}"))
