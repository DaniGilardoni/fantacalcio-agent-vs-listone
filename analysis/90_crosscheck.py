"""Step 90: recompute the headline numbers by a second route, to check my own code.

- H1 main: Model A and B refitted with numpy least squares on hand-built matrices written
  independently of stats_helpers.design (formula strings via statsmodels' patsy interface for A,
  explicit loops for B); out-of-sample R² recomputed.
- H2: cell means of A_season residuals refitted with the formula API.
Compares with results/analysis/tables/20_h1_main.csv and 20_h2_cells.csv; exits with an error if
any difference exceeds 1e-6.

Run from the project root:  uv run python analysis/90_crosscheck.py
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

from stats_helpers import CLEAN_CSV, TABLES

TOL = 1e-6


def main() -> None:
    df = pd.read_csv(CLEAN_CSV).fillna({"openplay_rate_prev": 0, "pen_share_prev": 0, "gs_rate_prev": 0, "pen_saved_prev": 0})
    train, test = df[df.season != "2025_26"], df[df.season == "2025_26"]

    # Model A via formula: role intercepts + role-specific log-price slopes
    fa = "fp_total ~ 0 + C(role) + C(role):log_qt_i"
    pa = smf.ols(fa, train).fit().predict(test)

    # Model B via numpy: extra columns built in a plain loop
    def mat(d: pd.DataFrame) -> np.ndarray:
        cols = []
        for r in "PDCA":
            ind = (d.role == r).to_numpy(float)
            cols += [ind, ind * d.log_qt_i.to_numpy()]
            terms = ["fm_prev", "pv_prev"] + (["gs_rate_prev", "pen_saved_prev"] if r == "P" else ["openplay_rate_prev", "pen_share_prev"])
            cols += [ind * d[t].to_numpy() for t in terms]
        return np.column_stack(cols)

    beta, *_ = np.linalg.lstsq(mat(train), train.fp_total.to_numpy(), rcond=None)
    pb = mat(test) @ beta
    y = test.fp_total.to_numpy()
    sst = ((y - y.mean()) ** 2).sum()
    r2a, r2b = 1 - ((y - pa) ** 2).sum() / sst, 1 - ((y - pb) ** 2).sum() / sst

    main = pd.read_csv(TABLES / "20_h1_main.csv").iloc[0]
    diffs = {"r2_a": abs(r2a - main.r2_a), "r2_b": abs(r2b - main.r2_b)}

    # H2 via formula with season fixed effects
    res = smf.ols("fp_total ~ 0 + C(role) + C(role):log_qt_i + C(season)", df).fit()
    df["resid"] = res.resid
    cells = df.groupby(["role", "price_tier"])["resid"].mean()
    mine = pd.read_csv(TABLES / "20_h2_cells.csv").set_index(["role", "price_tier"])["mean_residual"]
    diffs["h2_max_cell"] = float((cells - mine.loc[cells.index]).abs().max())

    for k, v in diffs.items():
        print(f"{k}: |difference| = {v:.2e}")
    if max(diffs.values()) > TOL:
        sys.exit("Cross-check FAILED")
    print("Cross-check passed: second route reproduces H1 main and every H2 cell mean.")


if __name__ == "__main__":
    main()
