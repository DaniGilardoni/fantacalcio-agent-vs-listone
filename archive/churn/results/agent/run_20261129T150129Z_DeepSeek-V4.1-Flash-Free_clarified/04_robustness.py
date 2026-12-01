"""04_robustness.py

Stress-test the only two pair cells that passed the pre-set screen
(PhoneService=Yes + OnlineBackup=No ; MultipleLines=Yes + Fiber optic).

Checks
  1. "Predicted together" under four definitions:
       - additive on the logit scale (the screening model)
       - multiplicative relative risk: p_a * p_b / baseline
       - additive risk: p_a + p_b - baseline
       - max of the two parts
  2. Interaction after adjustment for tenure, Contract and PaymentMethod.
  3. Interaction with full categorical main effects (not just 0/1 indicators).
  4. Split-half stability of the interaction sign and p-value.
  5. Scan of all pair cells under the multiplicative-RR definition.

Outputs:
  workspace/table_06_robustness.csv
  workspace/table_07_mult_definitions_scan.csv
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import chi2

RNG_SEED = 20261129
rng = np.random.default_rng(RNG_SEED)

ROOT = Path(__file__).resolve().parents[1]
WS = ROOT / "workspace"
df = pd.read_csv(ROOT / "data" / "clean.csv")
df["churn"] = (df["Churn"].str.strip() == "Yes").astype(int)
low = df[df["tenure"] >= 24].copy().reset_index(drop=True)
y = low["churn"].to_numpy()
baseline = float(y.mean())
n = len(low)

CANDIDATES = [
    ("PhoneService", "Yes", "OnlineBackup", "No"),
    ("MultipleLines", "Yes", "InternetService", "Fiber optic"),
]


def lrt_cell(X0, X1):
    m0 = sm.GLM(y, X0, family=sm.families.Binomial()).fit()
    m1 = sm.GLM(y, X1, family=sm.families.Binomial()).fit()
    lr = max(0.0, 2 * (m1.llf - m0.llf))
    p2 = float(chi2.sf(lr, 1))
    coef = float(m1.params[-1])
    p1 = p2 / 2 if coef > 0 else 1 - p2 / 2
    return coef, lr, p2, p1


def dummies(series, drop_first=True):
    d = pd.get_dummies(series.astype(str), drop_first=drop_first,
                       dtype=float)
    return d.to_numpy()


def lrt_cell_local(yh, X0, X1):
    m0 = sm.GLM(yh, X0, family=sm.families.Binomial()).fit()
    m1 = sm.GLM(yh, X1, family=sm.families.Binomial()).fit()
    lr = max(0.0, 2 * (m1.llf - m0.llf))
    p2 = float(chi2.sf(lr, 1))
    c = float(m1.params[-1])
    return c, lr, p2, (p2 / 2 if c > 0 else 1 - p2 / 2)


# re-run split-half with local function defined (the loop above referenced it
# before definition in module order, so redo cleanly)
rows = []
for ca, va, cb, vb in CANDIDATES:
    x1 = (low[ca] == va).to_numpy().astype(float)
    x2 = (low[cb] == vb).to_numpy().astype(float)
    cell = (x1 * x2).astype(bool)
    x12 = x1 * x2
    k = int(y[cell].sum())
    nc = int(cell.sum())
    p_obs = k / nc
    p_a = float(y[x1 == 1].mean())
    p_b = float(y[x2 == 1].mean())
    one = np.ones(n)
    m0 = sm.GLM(y, np.column_stack([one, x1, x2]),
                family=sm.families.Binomial()).fit()
    pred_logit = float(m0.predict(np.array([[1, 1, 1]]))[0])
    Ctr = dummies(low["Contract"])
    Pay = dummies(low["PaymentMethod"])
    ten = low["tenure"].to_numpy().astype(float)
    base_adj = np.column_stack([one, x1, x2, ten, Ctr, Pay])
    coef_adj, lr_adj, p2_adj, p1_adj = lrt_cell(
        base_adj, np.column_stack([base_adj, x12]))
    Da = dummies(low[ca])
    Db = dummies(low[cb])
    base_cat = np.column_stack([one, Da, Db])
    Xc = np.column_stack([base_cat, x12])
    if np.linalg.matrix_rank(Xc) == Xc.shape[1]:
        coef_cat, lr_cat, p2_cat, p1_cat = lrt_cell(base_cat, Xc)
    else:
        coef_cat = lr_cat = p2_cat = p1_cat = np.nan

    coefs, sig = [], []
    for _ in range(500):
        idx = rng.permutation(n)
        h1, h2 = idx[: n // 2], idx[n // 2:]
        ok, cs, ss = True, [], []
        for h in (h1, h2):
            yh, a, b = y[h], x1[h], x2[h]
            ab = a * b
            X0 = np.column_stack([np.ones(len(h)), a, b])
            X1 = np.column_stack([X0, ab])
            if np.linalg.matrix_rank(X1) < X1.shape[1] or ab.sum() < 10:
                ok = False
                break
            try:
                c, _, _, pp = lrt_cell_local(yh, X0, X1)
            except Exception:
                ok = False
                break
            cs.append(c)
            ss.append(pp < 0.05 and c > 0)
        if ok:
            coefs.append(np.mean(cs))
            sig.append(all(ss))
    coefs = np.array(coefs)
    rows.append({
        "combination": f"{ca}={va} & {cb}={vb}",
        "n": nc, "churns": k, "churn_rate": p_obs,
        "baseline": baseline, "p_a": p_a, "p_b": p_b,
        "pred_logit_additive": pred_logit,
        "excess_vs_logit": p_obs - pred_logit,
        "pred_multiplicative_RR": p_a * p_b / baseline,
        "excess_vs_mult": p_obs - p_a * p_b / baseline,
        "pred_additive_risk": p_a + p_b - baseline,
        "excess_vs_addrisk": p_obs - (p_a + p_b - baseline),
        "pred_max_part": max(p_a, p_b),
        "excess_vs_max": p_obs - max(p_a, p_b),
        "interaction_coef_adj": coef_adj,
        "p_interaction_adj": p1_adj,
        "interaction_coef_cat": coef_cat,
        "p_interaction_cat": p1_cat,
        "splithalf_frac_coef_positive": float(np.mean(coefs > 0)),
        "splithalf_frac_both_sig": float(np.mean(sig)),
        "splithalf_n": len(coefs),
    })

rob = pd.DataFrame(rows)
rob.to_csv(WS / "table_06_robustness.csv", index=False)
pd.set_option("display.width", 320)
print("[robustness]")
print(rob.T.to_string(float_format=lambda x: f"{x:.4f}"))

# ------------------------------------------------------------------ scan
res = pd.read_csv(WS / "table_03_all_pair_cells.csv")
res["pred_mult_RR"] = res["rate_a"] * res["rate_b"] / baseline
res["excess_vs_mult"] = res["churn_rate"] - res["pred_mult_RR"]
res["ratio_to_mult"] = res["churn_rate"] / res["pred_mult_RR"]
res["pred_addrisk"] = res["rate_a"] + res["rate_b"] - baseline
res["excess_vs_addrisk"] = res["churn_rate"] - res["pred_addrisk"]
res["pred_max_part"] = res[["rate_a", "rate_b"]].max(axis=1)
res["excess_vs_max"] = res["churn_rate"] - res["pred_max_part"]
res.to_csv(WS / "table_07_mult_definitions_scan.csv", index=False)

above = res[res["ci_low"] > baseline]
print(f"\n[scan] {len(above)} cells with Wilson CI low > baseline")
print("  of those, observed > multiplicative-RR prediction:",
      int((above["excess_vs_mult"] > 0).sum()))
print("  of those, observed > additive-risk prediction:",
      int((above["excess_vs_addrisk"] > 0).sum()))
print("  of those, observed > max(part) prediction:",
      int((above["excess_vs_max"] > 0).sum()))
print("\n[scan] above-baseline cells sorted by excess vs multiplicative RR:")
print(above.sort_values("excess_vs_mult", ascending=False).head(12)[
    ["col_a", "val_a", "col_b", "val_b", "n", "churn_rate",
     "pred_mult_RR", "excess_vs_mult", "pred_addrisk", "excess_vs_addrisk",
     "excess_vs_max", "ci_low"]]
    .to_string(index=False, float_format=lambda x: f"{x:.4f}"))
