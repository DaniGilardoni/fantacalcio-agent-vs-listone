"""Line up every agent run against my analysis, combination by combination.

Run from the project root:  uv run python results/comparison/compare.py

Reads:   results/analysis/findings.json (if present), results/agent/run_*/findings.json (+ run_meta.json)
Writes:  results/comparison/comparison.csv   one row per combination (both sides side by side)
         (and comparison_<variant>.csv/.json, run_variation_<variant>.csv for experiment runs, e.g. E3 "clarified")
         results/comparison/comparison.json  same rows + every individual claim + per-run summary
         results/comparison/run_variation.csv how much agent runs disagree with each other

Combinations are matched after normalising: each "Column=Value" item is lower-cased, spaces
around "=" removed, items sorted. A finding is "flagged" when claimed_significant is true.
small_cell = the smallest n reported for the combination (my n if I have it) < min_cell_size.
Only aggregate results are read; no data rows.
"""
from __future__ import annotations

import json
import math
import numbers
import re
import sys
from itertools import combinations as pairs
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "common" / "scripts"))

import pandas as pd  # noqa: E402

from lib.config import RESULTS_AGENT, RESULTS_ANALYSIS, RESULTS_COMPARISON, load_config, require  # noqa: E402
from lib.logs import utc_now  # noqa: E402
from lib.schema import validate_findings  # noqa: E402


def norm_item(item: str) -> str:
    item = re.sub(r"\s+", " ", str(item).strip().lower())
    return re.sub(r"\s*=\s*", "=", item)


def combo_key(combo: list[str]) -> str:
    return " & ".join(sorted(norm_item(i) for i in combo))


def load_json(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def load_sources() -> tuple[dict | None, list[dict]]:
    analysis = load_json(RESULTS_ANALYSIS / "findings.json")
    runs = []
    for d in sorted(p for p in RESULTS_AGENT.glob("run_*") if p.is_dir()):
        meta = load_json(d / "run_meta.json") or {}
        f = load_json(d / "findings.json")
        runs.append(
            {
                "run_id": d.name,
                "source": meta.get("source"),
                "model": meta.get("model") or (f or {}).get("model"),
                "data_mode": meta.get("data_mode"),
                "variant": meta.get("variant") or "main",
                "findings": f,
                "schema_valid": (not validate_findings(f)) if f is not None else False,
                "parseable": f is not None and isinstance(f.get("findings"), list),
            }
        )
    return analysis, runs


def claims_from(f: dict, source: str, run_id: str, model: str | None) -> list[dict]:
    out = []
    for item in f.get("findings", []) or []:
        combo = item.get("combination") or []
        if not isinstance(combo, list) or not combo:
            continue
        out.append(
            {
                "combination_key": combo_key(combo),
                "combination": " & ".join(str(c) for c in combo),
                "source": source,
                "run_id": run_id,
                "model": model,
                "n": item.get("n"),
                "churn_rate": item.get("churn_rate"),
                "ratio_to_baseline": item.get("ratio_to_baseline"),
                "ci_low": item.get("ci_low"),
                "ci_high": item.get("ci_high"),
                "p_value": item.get("p_value"),
                "claimed_significant": bool(item.get("claimed_significant")),
            }
        )
    return out


def isnum(v) -> bool:
    """True for real numbers incl. numpy scalars; False for None, NaN and bools."""
    return isinstance(v, numbers.Real) and not isinstance(v, bool) and not math.isnan(float(v))


def clean(v):
    if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
        return None
    if hasattr(v, "item"):
        return clean(v.item())
    return v


def build(analysis: dict | None, runs: list[dict], min_cell: int, variant: str) -> None:
    """Compare my analysis with the agent runs of one task variant; main writes the plain file names."""
    suffix = "" if variant == "main" else f"_{variant}"
    claims: list[dict] = []
    if analysis is not None:
        claims += claims_from(analysis, "analysis", analysis.get("run_id", "analysis"), None)
    for r in runs:
        if r["parseable"]:
            claims += claims_from(r["findings"], "agent", r["run_id"], r["model"])
    for c in claims:
        c["small_cell"] = isnum(c["n"]) and c["n"] < min_cell

    cl = pd.DataFrame(claims)
    n_runs = sum(r["parseable"] for r in runs)
    rows = []
    for key, g in (cl.groupby("combination_key", sort=True) if not cl.empty else []):
        a = g[g.source == "analysis"]
        ag = g[g.source == "agent"]
        a0 = a.iloc[0] if len(a) else None
        flagged_runs = sorted(ag.loc[ag.claimed_significant, "run_id"].unique())
        ns = [x for x in ([a0["n"]] if a0 is not None else list(ag["n"])) if isnum(x)]
        min_n = min(ns) if ns else None
        a_flag = bool(a0["claimed_significant"]) if a0 is not None else False
        status = {
            (True, True): "both",
            (False, True): "agent_only",
            (True, False): "analysis_only",
            (False, False): "neither",
        }[(a_flag, bool(flagged_runs))]
        agent_ns = ag["n"].dropna()
        rows.append(
            {
                "combination_key": key,
                "combination": (a0["combination"] if a0 is not None else g.iloc[0]["combination"]),
                "status": status,
                "small_cell": bool(min_n is not None and min_n < min_cell),
                "min_n": min_n,
                "analysis_reported": a0 is not None,
                "analysis_n": a0["n"] if a0 is not None else None,
                "analysis_churn_rate": a0["churn_rate"] if a0 is not None else None,
                "analysis_ratio": a0["ratio_to_baseline"] if a0 is not None else None,
                "analysis_ci_low": a0["ci_low"] if a0 is not None else None,
                "analysis_ci_high": a0["ci_high"] if a0 is not None else None,
                "analysis_p_value": a0["p_value"] if a0 is not None else None,
                "analysis_significant": a_flag,
                "agent_runs_total": n_runs,
                "agent_runs_reporting": int(ag["run_id"].nunique()),
                "agent_runs_flagged": len(flagged_runs),
                "agent_runs_flagged_ids": flagged_runs,
                "agent_n_min": agent_ns.min() if len(agent_ns) else None,
                "agent_n_max": agent_ns.max() if len(agent_ns) else None,
                "agent_churn_rate_mean": ag["churn_rate"].mean() if len(ag) else None,
                "agent_churn_rate_min": ag["churn_rate"].min() if len(ag) else None,
                "agent_churn_rate_max": ag["churn_rate"].max() if len(ag) else None,
                "n_differs": bool(a0 is not None and len(agent_ns) and (agent_ns != a0["n"]).any()),
            }
        )
    rows = [{k: clean(v) for k, v in r.items()} for r in rows]

    # run-to-run variation (agent runs only)
    variation = []
    if not cl.empty:
        for key, g in cl[cl.source == "agent"].groupby("combination_key"):
            rates = g["churn_rate"].dropna()
            variation.append(
                {
                    "combination_key": key,
                    "combination": g.iloc[0]["combination"],
                    "agent_runs_total": n_runs,
                    "runs_reporting": int(g["run_id"].nunique()),
                    "runs_flagged": int(g.loc[g.claimed_significant, "run_id"].nunique()),
                    "share_flagged": (g.loc[g.claimed_significant, "run_id"].nunique() / n_runs) if n_runs else None,
                    "churn_rate_mean": rates.mean() if len(rates) else None,
                    "churn_rate_sd": rates.std(ddof=1) if len(rates) > 1 else None,
                    "churn_rate_min": rates.min() if len(rates) else None,
                    "churn_rate_max": rates.max() if len(rates) else None,
                    "n_min": g["n"].min(),
                    "n_max": g["n"].max(),
                }
            )
    variation = [{k: clean(v) for k, v in r.items()} for r in variation]

    flagged_sets = {
        r["run_id"]: {c["combination_key"] for c in claims if c["run_id"] == r["run_id"] and c["claimed_significant"]}
        for r in runs
        if r["parseable"]
    }
    jaccard = []
    for a_id, b_id in pairs(sorted(flagged_sets), 2):
        A, B = flagged_sets[a_id], flagged_sets[b_id]
        jaccard.append({"run_a": a_id, "run_b": b_id, "jaccard_flagged": (len(A & B) / len(A | B)) if (A | B) else None})

    run_summary = []
    for r in runs:
        f = r["findings"] or {}
        run_summary.append(
            {
                "run_id": r["run_id"],
                "source": r["source"],
                "model": r["model"],
                "data_mode": r["data_mode"],
                "parseable": r["parseable"],
                "schema_valid": r["schema_valid"],
                "baseline_churn_rate": f.get("baseline_churn_rate"),
                "n_low_risk": f.get("n_low_risk"),
                "n_findings": len(f.get("findings") or []),
                "n_flagged": len(flagged_sets.get(r["run_id"], [])),
            }
        )

    RESULTS_COMPARISON.mkdir(parents=True, exist_ok=True)
    csv_rows = [{**r, "agent_runs_flagged_ids": ";".join(r["agent_runs_flagged_ids"])} for r in rows]
    pd.DataFrame(csv_rows).to_csv(RESULTS_COMPARISON / f"comparison{suffix}.csv", index=False)
    pd.DataFrame(variation).to_csv(RESULTS_COMPARISON / f"run_variation{suffix}.csv", index=False)
    payload = {
        "generated_at_utc": utc_now(),
        "variant": variant,
        "min_cell_size": min_cell,
        "analysis": (
            {
                "run_id": analysis.get("run_id"),
                "baseline_churn_rate": analysis.get("baseline_churn_rate"),
                "n_low_risk": analysis.get("n_low_risk"),
                "low_risk_definition": analysis.get("low_risk_definition"),
            }
            if analysis
            else None
        ),
        "runs": run_summary,
        "rows": rows,
        "claims": [{k: clean(v) for k, v in c.items()} for c in claims],
        "run_variation": variation,
        "pairwise_jaccard": jaccard,
    }
    (RESULTS_COMPARISON / f"comparison{suffix}.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"[{variant}] {len(rows)} combinations, {n_runs} agent runs, analysis={'yes' if analysis else 'no'}")
    print(f"[{variant}] wrote results/comparison/comparison{suffix}.csv, comparison{suffix}.json, run_variation{suffix}.csv")


def main() -> None:
    cfg = load_config()
    min_cell = int(require(cfg, "analysis.min_cell_size"))
    analysis, runs = load_sources()
    if analysis is None and not runs:
        sys.exit("Nothing to compare yet: no results/analysis/findings.json and no results/agent/run_*/.")
    # The main comparison uses only runs on the unchanged task; each experiment variant (e.g. E3,
    # the clarified task) is compared with my analysis in its own files, never mixed into the main one.
    for variant in ["main"] + sorted({r["variant"] for r in runs} - {"main"}):
        build(analysis, [r for r in runs if r["variant"] == variant], min_cell, variant)


if __name__ == "__main__":
    main()
