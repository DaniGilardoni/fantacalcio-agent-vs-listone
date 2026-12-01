"""Compare the agent's runs with the real results.

Three comparisons (common/plan.md, "Agent design"):
  1. Forecast vs real result: every forecast run (season S, no data) scored against the real result:
     H1 out-of-sample R² for test season S, coefficient signs, and the 12 cell residuals among season-S rows.
  2. Agent analysis vs the real result: every number in findings.json, item by item.
  3. Forecast vs the agent's own analysis: for each model, does its analysis land where its forecast said?
Plus run-to-run variation of the analysis runs, and the recall check (forecast accuracy by season).

Real result = the tables in results/analysis/tables/ (analysis/20_models.py), computed from the data without the agent
and cross-checked by analysis/90_crosscheck.py; claims are also tested model-free by check_claims.py.
Only runs whose output is schema-valid are scored; the others are listed with their errors.

Outputs in results/comparison/:
  forecast_scores.csv      one row per forecast run (summary scores)
  forecast_detail.csv      one row per forecast item (truth, forecast, error, correct)
  forecast_vs_own.csv      forecast vs the same model's analysis runs
  comparison.csv           agent analysis vs the real result, one row per number
  run_variation.csv        one row per analysis run (key numbers, side by side)
  recall_check.csv         forecast scores by model and season
  summary.json             counts and skipped runs

Run from the project root:  uv run python results/comparison/compare.py [--runs-dir results/agent]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "common" / "scripts"))
from lib.config import FORECAST_SCHEMA_PATH, SCHEMA_PATH  # noqa: E402
from lib.schema import validate_file  # noqa: E402

TABLES = ROOT / "results" / "analysis" / "tables"
OUT = Path(__file__).resolve().parent
SIG = 0.05
REL_TOL = 1e-3  # numbers within 0.1% (or 1e-4 absolute) count as identical


# ---------- loading ----------

def load_runs(runs_dir: Path) -> tuple[list[dict], list[dict]]:
    runs, skipped = [], []
    for meta_path in sorted(runs_dir.glob("run_*/run_meta.json")):
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        d = meta_path.parent
        variant = meta.get("variant", "analysis")
        out_file, schema = ("forecast.json", FORECAST_SCHEMA_PATH) if variant == "forecast" else ("findings.json", SCHEMA_PATH)
        errors = validate_file(d / out_file, schema)
        if errors:
            skipped.append({"run_id": meta["run_id"], "variant": variant, "errors": errors[:10]})
            continue
        runs.append({"run_id": meta["run_id"], "model": meta["model"], "variant": variant, "season": meta.get("season"),
                     "data": json.loads((d / out_file).read_text(encoding="utf-8"))})
    return runs, skipped


def truth() -> dict:
    coefs = pd.read_csv(TABLES / "20_coefficients.csv")
    coefs["sign"] = np.where(coefs.p_value >= SIG, "about_zero", np.where(coefs.estimate > 0, "positive", "negative"))
    return {
        "h1_by_season": pd.read_csv(TABLES / "20_h1_by_season.csv").set_index("test_season"),
        "coefs": coefs.set_index(["role", "term"]),
        "cells_by_season": pd.read_csv(TABLES / "20_h2_cells_by_season.csv").set_index(["season", "role", "price_tier"]),
        "findings": json.loads((ROOT / "results" / "analysis" / "findings.json").read_text(encoding="utf-8")),
    }


# ---------- 1. forecast vs real result ----------

def score_forecast(run: dict, ref: dict, ref_label: str) -> tuple[dict, list[dict]]:
    """Score a forecast against a reference: the real result or an agent's analysis run.

    ref keys: h1 (dict r2_a/r2_b/r2_gain for season S), coefs (DataFrame by role,term with 'sign'),
    cells (Series by role,price_tier of mean residual among season-S rows; may be None).
    """
    f, s = run["data"], run["season"]
    detail = []
    for k in ("r2_a", "r2_b", "r2_gain"):
        t, p = ref["h1"][k], f["h1"][k]
        detail.append({"part": "h1", "item": k, "truth": t, "forecast": p, "abs_error": abs(p - t),
                       "correct": (np.sign(p) == np.sign(t)) if k == "r2_gain" else None, "confidence": f["h1"]["confidence"]})
    for c in f["coefficient_signs"]:
        key = (c["role"], c["term"])
        if key not in ref["coefs"].index:
            continue
        t = ref["coefs"].loc[key, "sign"]
        detail.append({"part": "coef_sign", "item": f"{key[0]}:{key[1]}", "truth": t, "forecast": c["sign"], "abs_error": None,
                       "correct": c["sign"] == t, "confidence": c["confidence"]})
    if ref.get("cells") is not None:
        for c in f["cells"]:
            key = (c["role"], c["price_tier"])
            if key not in ref["cells"].index:
                continue
            t = float(ref["cells"].loc[key])
            detail.append({"part": "cell", "item": f"{key[0]}:{key[1]}", "truth": t, "forecast": c["mean_residual"],
                           "abs_error": abs(c["mean_residual"] - t), "correct": np.sign(c["mean_residual"]) == np.sign(t),
                           "confidence": c["confidence"]})
    det = pd.DataFrame(detail)
    for col in ("run_id", "model", "season"):
        det[col] = run[col]
    det["reference"] = ref_label

    cs, cl = det[det.part == "coef_sign"], det[det.part == "cell"]
    h1 = det[det.part == "h1"].set_index("item")
    score = {
        "run_id": run["run_id"], "model": run["model"], "season": s, "reference": ref_label,
        "h1_abs_err_r2_a": h1.loc["r2_a", "abs_error"], "h1_abs_err_r2_b": h1.loc["r2_b", "abs_error"],
        "h1_abs_err_gain": h1.loc["r2_gain", "abs_error"], "h1_gain_sign_correct": bool(h1.loc["r2_gain", "correct"]),
        "coef_n": len(cs), "coef_accuracy": cs.correct.mean() if len(cs) else None,
        "coef_mean_conf": cs.confidence.mean() if len(cs) else None,
        "cell_n": len(cl), "cell_mae": cl.abs_error.mean() if len(cl) else None,
        "cell_sign_accuracy": cl.correct.mean() if len(cl) else None,
        "cell_spearman": float(spearmanr(cl.forecast.astype(float), cl.truth.astype(float)).statistic) if len(cl) >= 3 else None,
        "cell_mean_conf": cl.confidence.mean() if len(cl) else None,
    }
    return score, det.to_dict("records")


def truth_ref(t: dict, season: str) -> dict:
    h = t["h1_by_season"].loc[season]
    cells = t["cells_by_season"].loc[season, "mean_residual"] if season in t["cells_by_season"].index.get_level_values(0) else None
    return {"h1": {k: float(h[k]) for k in ("r2_a", "r2_b", "r2_gain")}, "coefs": t["coefs"], "cells": cells}


def agent_ref(run: dict, season: str) -> dict | None:
    """Reference built from an agent's analysis run."""
    d = run["data"]
    row = next((r for r in d["h1_by_season"] if r["test_season"] == season), None)
    if row is None:
        return None
    co = pd.DataFrame(d["h1_in_sample"]["coefficients"])
    if co.empty:
        return None
    co["sign"] = np.where(co.p_value.fillna(1) >= SIG, "about_zero", np.where(co.estimate > 0, "positive", "negative"))
    cs = pd.DataFrame(d["h2_cells_by_season"])
    cells = cs[cs.season == season].set_index(["role", "price_tier"])["mean_residual"] if len(cs) else None
    if cells is not None and cells.empty:
        cells = None
    return {"h1": {k: row[k] for k in ("r2_a", "r2_b", "r2_gain")}, "coefs": co.set_index(["role", "term"]), "cells": cells}


# ---------- 2. agent analysis vs the real result ----------

def same(a, b) -> bool:
    if a is None or b is None:
        return a is None and b is None
    if isinstance(a, (bool, str)) or isinstance(b, (bool, str)):
        return a == b
    return abs(a - b) <= max(1e-4, REL_TOL * abs(b))


def compare_analysis(run: dict, real: dict) -> list[dict]:
    a = run["data"]
    rows = []

    def add(section, item, agent_v, real_v):
        status = "missing_in_agent" if agent_v is None and real_v is not None else ("match" if same(agent_v, real_v) else "differs")
        diff = (agent_v - real_v) if isinstance(agent_v, (int, float)) and isinstance(real_v, (int, float)) and not isinstance(agent_v, bool) else None
        rows.append({"run_id": run["run_id"], "model": run["model"], "section": section, "item": item,
                     "agent": agent_v, "real": real_v, "difference": diff, "status": status})

    add("sample", "n_rows", a["n_rows"], real["n_rows"])
    add("sample", "n_players", a["n_players"], real["n_players"])
    for k, v in real["h1_main"].items():
        add("h1_main", k, a["h1_main"].get(k), v)
    ab = {r["test_season"]: r for r in a["h1_by_season"]}
    for r in real["h1_by_season"]:
        for k in ("r2_a", "r2_b", "r2_gain"):
            add("h1_by_season", f"{r['test_season']}:{k}", ab.get(r["test_season"], {}).get(k), r[k])
    add("h1_in_sample", "joint_wald_p", a["h1_in_sample"]["joint_wald_p"], real["h1_in_sample"]["joint_wald_p"])
    ac = {(c["role"], c["term"]): c for c in a["h1_in_sample"]["coefficients"]}
    for c in real["h1_in_sample"]["coefficients"]:
        k = (c["role"], c["term"])
        for f in ("estimate", "se", "p_value"):
            add("coefficients", f"{k[0]}:{k[1]}:{f}", ac.get(k, {}).get(f), c[f])
        real_sig = c["p_value"] < SIG
        agent_sig = (ac[k]["p_value"] or 1) < SIG if k in ac else None
        add("coefficients", f"{k[0]}:{k[1]}:significant", agent_sig, real_sig)
    extra = set(ac) - {(c["role"], c["term"]) for c in real["h1_in_sample"]["coefficients"]}
    for k in sorted(extra):
        rows.append({"run_id": run["run_id"], "model": run["model"], "section": "coefficients", "item": f"{k[0]}:{k[1]}",
                     "agent": ac[k]["estimate"], "real": None, "difference": None, "status": "extra_in_agent"})
    acl = {(c["role"], c["price_tier"]): c for c in a["h2_cells"]}
    for c in real["h2_cells"]:
        k = (c["role"], c["price_tier"])
        for f in ("n", "mean_residual", "ci_low", "ci_high", "p_value", "q_value", "significant", "points_per_credit"):
            add("h2_cells", f"{k[0]}:{k[1]}:{f}", acl.get(k, {}).get(f), c[f])
    acs = {(c["season"], c["role"], c["price_tier"]): c for c in a["h2_cells_by_season"]}
    for c in real["h2_cells_by_season"]:
        k = (c["season"], c["role"], c["price_tier"])
        for f in ("n", "mean_residual"):
            add("h2_cells_by_season", f"{k[0]}:{k[1]}:{k[2]}:{f}", acs.get(k, {}).get(f), c[f])
    return rows


def variation_row(run: dict) -> dict:
    a = run["data"]
    return {"run_id": run["run_id"], "model": run["model"], "n_rows": a["n_rows"],
            "r2_a": a["h1_main"]["r2_a"], "r2_b": a["h1_main"]["r2_b"], "r2_gain": a["h1_main"]["r2_gain"],
            "gain_ci_low": a["h1_main"]["gain_ci_low"], "gain_ci_high": a["h1_main"]["gain_ci_high"],
            "joint_wald_p": a["h1_in_sample"]["joint_wald_p"],
            "n_coef_significant": sum((c["p_value"] or 1) < SIG for c in a["h1_in_sample"]["coefficients"]),
            "n_cells_significant": sum(c["significant"] for c in a["h2_cells"]),
            "n_choices_made": len(a["choices_made"]), "answer": a["answer"]}


# ---------- main ----------

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs-dir", default=str(ROOT / "results" / "agent"))
    ap.add_argument("--out-dir", default=str(OUT))
    args = ap.parse_args()
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    t = truth()
    runs, skipped = load_runs(Path(args.runs_dir))
    forecasts = [r for r in runs if r["variant"] == "forecast"]
    analyses = [r for r in runs if r["variant"] == "analysis"]
    print(f"runs: {len(forecasts)} forecast, {len(analyses)} analysis, {len(skipped)} skipped (invalid output)")

    # 1. forecast vs truth
    scores, details = [], []
    for r in forecasts:
        s, d = score_forecast(r, truth_ref(t, r["season"]), "real_result")
        scores.append(s)
        details += d
    # 3. forecast vs the same model's own analysis runs
    own = []
    for r in forecasts:
        for a in (x for x in analyses if x["model"] == r["model"]):
            ref = agent_ref(a, r["season"])
            if ref is not None:
                s, _ = score_forecast(r, ref, f"own_analysis:{a['run_id']}")
                own.append(s)
    # 2. agent analysis vs the real result
    comp = [row for a in analyses for row in compare_analysis(a, t["findings"])]
    var = [variation_row(a) for a in analyses]

    pd.DataFrame(scores).to_csv(out / "forecast_scores.csv", index=False)
    pd.DataFrame(details).to_csv(out / "forecast_detail.csv", index=False)
    pd.DataFrame(own).to_csv(out / "forecast_vs_own.csv", index=False)
    pd.DataFrame(comp).to_csv(out / "comparison.csv", index=False)
    pd.DataFrame(var).to_csv(out / "run_variation.csv", index=False)

    recall = pd.DataFrame()
    if scores:
        sc = pd.DataFrame(scores)
        recall = sc.groupby(["model", "season"])[["h1_abs_err_gain", "coef_accuracy", "cell_mae", "cell_sign_accuracy", "cell_spearman"]].mean().reset_index()
        print("\nForecast vs the real result\n" + sc.drop(columns=["reference"]).round(3).to_string(index=False))
        print("\nRecall check (by model and season)\n" + recall.round(3).to_string(index=False))
    recall.to_csv(out / "recall_check.csv", index=False)
    if comp:
        cd = pd.DataFrame(comp)
        print("\nAgent analysis vs the real result: status counts per run\n" + cd.groupby(["run_id", "status"]).size().unstack(fill_value=0).to_string())
    if var:
        print("\nRun variation\n" + pd.DataFrame(var).drop(columns=["answer"]).round(4).to_string(index=False))

    summary = {"n_forecast_runs": len(forecasts), "n_analysis_runs": len(analyses), "skipped": skipped}
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    for s in skipped:
        print(f"SKIPPED {s['run_id']} ({s['variant']}): {s['errors'][:2]}")


if __name__ == "__main__":
    main()
