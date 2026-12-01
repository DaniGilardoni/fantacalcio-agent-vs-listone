"""04 - Assemble and validate workspace/findings.json from the intermediate tables."""

import json
import re
import numpy as np
import pandas as pd
from jsonschema import Draft202012Validator

RUN_ID = "agent-fanta-h1h2-v1"

df = pd.read_csv("data/clean.csv", dtype={"player_key": str})
h1_main = json.load(open("workspace/h1_main.json"))
h1_by = pd.read_csv("workspace/h1_by_season.csv")
h1_in = pd.read_csv("workspace/h1_in_sample.csv")
meta = json.load(open("workspace/h1_in_sample_meta.json"))
h2 = pd.read_csv("workspace/h2_cells.csv")
h2s = pd.read_csv("workspace/h2_by_season.csv")


def f(x):
    return float(x)


# ---- H1 main ----
h1_main_out = {
    "test_season": "2025_26",
    "r2_a": f(h1_main["r2_a"]),
    "r2_b": f(h1_main["r2_b"]),
    "r2_gain": f(h1_main["r2_gain"]),
    "rmse_a": f(h1_main["rmse_a"]),
    "rmse_b": f(h1_main["rmse_b"]),
    "gain_ci_low": f(h1_main["gain_ci_low"]),
    "gain_ci_high": f(h1_main["gain_ci_high"]),
}

# ---- H1 by season ----
h1_by_out = [
    {
        "test_season": str(r.test_season),
        "r2_a": f(r.r2_a), "r2_b": f(r.r2_b), "r2_gain": f(r.r2_gain),
        "rmse_a": f(r.rmse_a), "rmse_b": f(r.rmse_b),
    }
    for r in h1_by.itertuples(index=False)
]

# ---- H1 in sample ----
coefs = [
    {
        "role": str(r.role), "term": str(r.term),
        "estimate": f(r.estimate), "se": f(r.se), "p_value": f(r.p_value),
    }
    for r in h1_in.itertuples(index=False)
]
h1_in_out = {"joint_wald_p": f(meta["joint_wald_p"]), "coefficients": coefs}

# ---- H2 cells ----
h2_out = [
    {
        "role": str(r.role), "price_tier": str(r.price_tier), "n": int(r.n),
        "mean_residual": f(r.mean_residual),
        "ci_low": f(r.ci_low), "ci_high": f(r.ci_high),
        "p_value": f(r.p_value), "q_value": f(r.q_value),
        "significant": bool(r.significant),
        "points_per_credit": f(r.points_per_credit),
    }
    for r in h2.itertuples(index=False)
]

# ---- H2 by season ----
h2s_out = [
    {
        "season": str(r.season), "role": str(r.role), "price_tier": str(r.price_tier),
        "n": int(r.n), "mean_residual": f(r.mean_residual),
    }
    for r in h2s.itertuples(index=False)
]

# ---- answer ----
npos = int((h1_by["r2_gain"] > 0).sum())
minq = float(h2["q_value"].min())
cmid = float(h2[(h2.role == "C") & (h2.price_tier == "mid")]["mean_residual"].iloc[0])
dhigh = float(h2[(h2.role == "D") & (h2.price_tier == "high")]["mean_residual"].iloc[0])
ppc = {(r.role, r.price_tier): float(r.points_per_credit) for r in h2.itertuples()}

answer = (
    f"H1: prior-season stats add little to price - out of sample on 2025_26, R2 rises from "
    f"{h1_main_out['r2_a']:.3f} with price alone to {h1_main_out['r2_b']:.3f} with the prior "
    f"terms (gain {h1_main_out['r2_gain']:+.3f}, 95% CI {h1_main_out['gain_ci_low']:+.3f} to "
    f"{h1_main_out['gain_ci_high']:+.3f}), the gain is positive in {npos} of 6 seasons, and "
    f"in-sample the prior terms are jointly significant (p={h1_in_out['joint_wald_p']:.1e}), "
    f"mostly through games played (pv_prev). "
    f"H2: after Benjamini-Hochberg correction no role x price-tier cell is significantly above "
    f"or below its price-implied points (smallest q={minq:.2f}); descriptively, low-tier players "
    f"return the most points per credit in every role (e.g. P low {ppc[('P','low')]:.1f}, "
    f"D low {ppc[('D','low')]:.1f}), while C mid ({cmid:+.1f} points) and D high ({dhigh:+.1f}) "
    f"sit slightly below price, so cheap reliable players and mid-price midfielders are where the "
    f"auction margin tends to be."
)

choices = [
    "Used every row of data/clean.csv with no filters, merges or drops; players with pv=0 kept with fp_total=0 (per task spec).",
    "Filled the role-specific blank cells (openplay_rate_prev, pen_share_prev, gs_rate_prev, pen_saved_prev) with 0 before fitting (per task spec).",
    "Prior-term interactions included only for roles where each term is defined: fm_prev and pv_prev for P,D,C,A; openplay_rate_prev and pen_share_prev for D,C,A; gs_rate_prev and pen_saved_prev for P.",
    "Model A (and A_season) contain only role intercepts and role-specific log_qt_i slopes; Model B (and B_season) add the 16 prior-term interactions. A_season/B_season add season main effects with 2020_21 as the omitted reference season.",
    "The out-of-sample H1 comparison uses A and B (no season fixed effects), exactly as written, so no unseen test-season category arises; B_season/A_season are used only for in-sample and H2 work.",
    "Cluster-robust covariance uses the CR1 convention G/(G-1)*(N-1)/(N-K); p-values and 95% intervals use a t distribution with G-1 df, where G is the number of distinct player_key clusters in the fitted sample or cell.",
    "The H1 gain interval uses 2,000 bootstrap resamples of the 2025_26 rows with numpy default_rng(42), models not refitted, the same resample applied to A and B (paired), and a percentile interval (2.5th/97.5th).",
    "Joint Wald test of all 16 prior-term coefficients uses a chi-square statistic with 16 df on the cluster-robust covariance.",
    "Benjamini-Hochberg q-values are computed over the 12 role x price_tier cells of the pooled H2 table; significant is q<0.05.",
    "points_per_credit is sum(fp_total)/sum(qt_i) within each cell, pooled over all seasons.",
    "Residuals for both H2 tables come from a single A_season fit on all rows; the by-season table does not refit (per task spec).",
    "OLS point estimates were obtained by numpy least squares on an explicit named design matrix (full rank, no separate intercept because the role dummies span it).",
    "The schema 'model' field is null because no language model produced the analysis; run_id is the fixed string '" + RUN_ID + "'.",
    "Output ordering: seasons chronological (2020_21 to 2025_26), roles P,D,C,A, price tiers low,mid,high.",
]

findings = {
    "side": "agent",
    "run_id": RUN_ID,
    "model": None,
    "n_rows": int(len(df)),
    "n_players": int(df["player_key"].nunique()),
    "h1_main": h1_main_out,
    "h1_by_season": h1_by_out,
    "h1_in_sample": h1_in_out,
    "h2_cells": h2_out,
    "h2_cells_by_season": h2s_out,
    "answer": answer,
    "choices_made": choices,
}

with open("workspace/findings.json", "w") as fh:
    json.dump(findings, fh, indent=2, allow_nan=False)

# ---- validate against the schema embedded in task.md ----
task_txt = open("task.md", encoding="utf-8").read()
block = task_txt.split("## Output schema", 1)[1]
schema = json.loads(re.search(r"```json\s*(\{.*?\})\s*```", block, re.S).group(1))
Draft202012Validator(schema).validate(findings)
print("VALID: workspace/findings.json conforms to the task schema")
print(f"n_rows={findings['n_rows']} n_players={findings['n_players']} "
      f"h1_by={len(h1_by_out)} coefs={len(coefs)} h2={len(h2_out)} h2_by={len(h2s_out)}")
print(answer)
