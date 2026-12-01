"""Assemble workspace/findings.json from workspace/results.json.

Run after 01_run_analysis.py: python3 workspace/02_make_findings.py
All numbers are read from results.json (itself written by 01_run_analysis.py).
"""

import json
import os

BASE = "/private/tmp/opencode_sandbox/agent"
OUT = os.path.join(BASE, "workspace")

with open(os.path.join(OUT, "results.json")) as f:
    R = json.load(f)

main = R["h1_main"]
r2a, r2b = main["r2_a"], main["r2_b"]
gain, lo, hi = main["r2_gain"], main["gain_ci_low"], main["gain_ci_high"]
wald = R["h1_in_sample"]["joint_wald_p"]

coefs = R["h1_in_sample"]["coefficients"]
pv_rows = [c for c in coefs if c["term"] == "pv_prev"]
pv_all_sig = all(c["p_value"] < 0.05 for c in pv_rows)
pv_min = min(c["p_value"] for c in pv_rows)
pv_max = max(c["p_value"] for c in pv_rows)

cells = R["h2_cells"]
sig = [c for c in cells if c["significant"]]
min_q = min(c["q_value"] for c in cells)
# cell with the largest absolute mean residual
big = max(cells, key=lambda c: abs(c["mean_residual"]))
# points per credit range and a couple of examples
ppc = {f"{c['role']}_{c['price_tier']}": c["points_per_credit"] for c in cells}
lo_ppc = min(cells, key=lambda c: c["points_per_credit"])
hi_ppc = max(cells, key=lambda c: c["points_per_credit"])

answer = (
    f"Beyond the initial price, last season's record adds very little out of sample: "
    f"predicting 2025_26 it raises R² from {r2a:.3f} to {r2b:.3f}, a gain of {gain:.3f} "
    f"(95% CI {lo:.3f} to {hi:.3f}, i.e. compatible with no gain). "
    f"In sample the only prior term with a consistent positive slope for every role is games played "
    f"(pv_prev, p={pv_max:.3g} to {pv_min:.3g}), while the joint Wald test is p={wald:.2g}, so the "
    f"signal is concentrated in availability rather than in last season's fantamedia or scoring rates. "
    f"For the auction, no role-by-price-tier cell scores significantly above or below what the price "
    f"predicts after Benjamini-Hochberg correction (smallest q={min_q:.2f}; the largest raw deviation is "
    f"{big['role']} {big['price_tier']} at {big['mean_residual']:+.1f} points, q={big['q_value']:.2f}), "
    f"and cheap players return far more points per credit ({hi_ppc['role']} {hi_ppc['price_tier']} "
    f"{hi_ppc['points_per_credit']:.1f}) than expensive ones ({lo_ppc['role']} {lo_ppc['price_tier']} "
    f"{lo_ppc['points_per_credit']:.1f}), which is the price gradient the model already absorbs."
)

choices = [
    "Bootstrap interval for the R2 gain: in each of the 2,000 resamples (seed 42, models fixed) both R2 values use SST computed around that resample's own mean of fp_total; gain = R2_B - R2_A within the resample. Percentile interval at the 2.5 and 97.5 percentiles.",
    "Joint Wald test of the prior-term coefficients uses a chi-square reference: q = b' V^-1 b with df equal to the number of prior-term coefficients (16), clustered covariance V.",
    "Role-specific slopes are implemented as full role interactions with no common main effect, matching R's C(role):x; each prior term is interacted only with the roles in which it is defined (fm_prev and pv_prev in P,D,C,A; openplay_rate_prev and pen_share_prev in D,C,A; gs_rate_prev and pen_saved_prev in P).",
    "Empty cells of the four role-specific prior columns were set to 0 before building the design, as instructed; no rows were dropped.",
    "Out-of-sample R2 = 1 - SSE/SST with SST around the test season's mean of fp_total; RMSE = sqrt(SSE / n_test).",
    "Season fixed effects (A_season, B_season) enter additively with 2020_21 as the reference season.",
    "In-sample and H2 standard errors are cluster-robust by player_key using statsmodels' default finite-sample correction; H1 coefficient p-values use the t distribution with df = (number of distinct player_key clusters) - 1, and H2 cell confidence intervals and p-values use t with df = (distinct player_key clusters in the cell) - 1 (regression of the residual on a constant).",
    "Benjamini-Hochberg q-values computed over the 12 role x price_tier cells; significant = q < 0.05.",
    "price_tier is used as supplied in the data (tertile of qt_i within role and season).",
    "All 2,164 rows are used, including pv = 0 rows (fp_total = 0) and left_serie_a players.",
]

findings = {
    "side": "agent",
    "run_id": "agent-ols-2026-12-01",
    "model": "OLS",
    "n_rows": int(R["n_rows"]),
    "n_players": int(R["n_players"]),
    "h1_main": {
        "test_season": main["test_season"],
        "r2_a": float(main["r2_a"]),
        "r2_b": float(main["r2_b"]),
        "r2_gain": float(main["r2_gain"]),
        "rmse_a": float(main["rmse_a"]),
        "rmse_b": float(main["rmse_b"]),
        "gain_ci_low": float(main["gain_ci_low"]),
        "gain_ci_high": float(main["gain_ci_high"]),
    },
    "h1_by_season": [
        {
            "test_season": m["test_season"],
            "r2_a": float(m["r2_a"]),
            "r2_b": float(m["r2_b"]),
            "r2_gain": float(m["r2_gain"]),
            "rmse_a": float(m["rmse_a"]),
            "rmse_b": float(m["rmse_b"]),
        }
        for m in R["h1_by_season"]
    ],
    "h1_in_sample": {
        "joint_wald_p": float(R["h1_in_sample"]["joint_wald_p"]),
        "coefficients": [
            {
                "role": c["role"],
                "term": c["term"],
                "estimate": float(c["estimate"]),
                "se": float(c["se"]),
                "p_value": float(c["p_value"]),
            }
            for c in coefs
        ],
    },
    "h2_cells": [
        {
            "role": c["role"],
            "price_tier": c["price_tier"],
            "n": int(c["n"]),
            "mean_residual": float(c["mean_residual"]),
            "ci_low": float(c["ci_low"]),
            "ci_high": float(c["ci_high"]),
            "p_value": float(c["p_value"]),
            "q_value": float(c["q_value"]),
            "significant": bool(c["significant"]),
            "points_per_credit": float(c["points_per_credit"]),
        }
        for c in cells
    ],
    "h2_cells_by_season": [
        {
            "season": c["season"],
            "role": c["role"],
            "price_tier": c["price_tier"],
            "n": int(c["n"]),
            "mean_residual": float(c["mean_residual"]),
        }
        for c in R["h2_cells_by_season"]
    ],
    "answer": answer,
    "choices_made": choices,
}

with open(os.path.join(OUT, "findings.json"), "w") as f:
    json.dump(findings, f, indent=2)

print("[done] wrote findings.json")
print(answer)
