"""Step 20: H1 and H2 as fixed in common/plan.md ("Test"), plus the robustness checks.

Main run (fp_total, pv_prev >= 5), then the same for:
  - robustness: pv_prev >= 10;
  - secondary outcome: fm, among rows with pv >= 10.
Also writes the per-season cell residuals that score the agent's forecasts.

Outputs (results/analysis/tables/): 20_h1_main.csv, 20_h1_by_season.csv, 20_coefficients.csv,
20_h2_cells.csv, 20_h2_cells_by_season.csv, and the same with suffix _robust10 / _fm.
Run from the project root:  uv run python analysis/20_models.py
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from stats_helpers import (
    ROLES,
    TABLES,
    TIERS,
    bh,
    bootstrap_gain,
    clustered_mean,
    config,
    design,
    fit,
    load_panel,
    out_of_sample,
    prior_columns,
)


def h1(df: pd.DataFrame, cfg: dict, y: str) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, float]:
    by_season = []
    for s in cfg["seasons"]:
        o = out_of_sample(df, s, y)
        by_season.append(o)
    main = next(o for o in by_season if o["test_season"] == cfg["test_season"])
    lo, hi = bootstrap_gain(main["_y"], main["_pa"], main["_pb"], cfg["reps"], cfg["seed"])
    clean = lambda o: {k: v for k, v in o.items() if not k.startswith("_")}  # noqa: E731
    main_df = pd.DataFrame([{**clean(main), "gain_ci_low": lo, "gain_ci_high": hi}])
    season_df = pd.DataFrame([clean(o) for o in by_season])

    # in sample: B_season, clustered by player; joint Wald test on all prior terms
    X = design(df, prior=True, season_fe=True)
    res = fit(df[y], X, df["player_key"])
    cols = prior_columns(X)
    R = np.zeros((len(cols), X.shape[1]))
    for i, c in enumerate(cols):
        R[i, X.columns.get_loc(c)] = 1
    wald_p = float(res.wald_test(R, use_f=False, scalar=True).pvalue)
    coefs = pd.DataFrame(
        [{"role": c.split(":")[0], "term": c.split(":")[1], "estimate": res.params[c], "se": res.bse[c],
          "p_value": res.pvalues[c]} for c in cols]
    )
    return main_df, season_df, coefs, wald_p


def h2(df: pd.DataFrame, cfg: dict, y: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    X = design(df, prior=False, season_fe=True)
    res = fit(df[y], X)
    d = df.assign(resid=df[y] - res.predict(X))
    rows = []
    for r in ROLES:
        for t in TIERS:
            cell = d[(d["role"] == r) & (d["price_tier"] == t)]
            m = clustered_mean(cell["resid"], cell["player_key"])
            rows.append({"role": r, "price_tier": t, "n": len(cell), "mean_residual": m["mean"], "se": m["se"],
                         "ci_low": m["ci_low"], "ci_high": m["ci_high"], "p_value": m["p_value"],
                         "points_per_credit": float(cell[y].sum() / cell["qt_i"].sum()) if y == "fp_total" else None})
    cells = pd.DataFrame(rows)
    q, rej = bh(cells["p_value"].tolist(), cfg["alpha"])
    cells["q_value"], cells["significant"] = q, rej
    by_season = (d.groupby(["season", "role", "price_tier"])["resid"].agg(["size", "mean"])
                 .rename(columns={"size": "n", "mean": "mean_residual"}).reset_index())
    return cells, by_season


def run(df: pd.DataFrame, cfg: dict, y: str, suffix: str) -> dict:
    main, seasons, coefs, wald_p = h1(df, cfg, y)
    cells, cells_season = h2(df, cfg, y)
    main.to_csv(TABLES / f"20_h1_main{suffix}.csv", index=False)
    seasons.to_csv(TABLES / f"20_h1_by_season{suffix}.csv", index=False)
    coefs.to_csv(TABLES / f"20_coefficients{suffix}.csv", index=False)
    cells.to_csv(TABLES / f"20_h2_cells{suffix}.csv", index=False)
    cells_season.to_csv(TABLES / f"20_h2_cells_by_season{suffix}.csv", index=False)

    print(f"\n===== {y}{suffix or ' (main)'}: rows {len(df)} =====")
    print("H1 out of sample, test season " + cfg["test_season"] + "\n" + main.round(4).to_string(index=False))
    print("H1 every season\n" + seasons[["test_season", "n_test", "r2_a", "r2_b", "r2_gain"]].round(4).to_string(index=False))
    print(f"H1 in sample: joint Wald p = {wald_p:.3g}\n" + coefs.round(4).to_string(index=False))
    print("H2 cells\n" + cells.drop(columns=["se"]).round(3).to_string(index=False))
    return {"wald_p": wald_p}


def main() -> None:
    cfg = config()
    TABLES.mkdir(parents=True, exist_ok=True)
    extra = {}

    df = load_panel()
    extra["main"] = run(df, cfg, "fp_total", "")

    df10 = load_panel(cfg["min_prior_robust"])
    extra["robust10"] = run(df10, cfg, "fp_total", "_robust10")

    n = len(df)
    dfm = df[df["pv"] >= cfg["min_outcome_apps"]].copy()
    print(f"\n[filter] pv >= {cfg['min_outcome_apps']} for the fm outcome: rows {n} -> {len(dfm)}")
    extra["fm"] = run(dfm, cfg, "fm", "_fm")

    (TABLES / "20_wald.json").write_text(json.dumps(extra, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
