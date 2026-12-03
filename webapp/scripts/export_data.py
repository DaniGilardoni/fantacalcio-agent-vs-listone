"""Copy ONLY aggregate results into webapp/public/data/ for the static results viewer.

Run from the project root:  uv run python webapp/scripts/export_data.py

Auction:  results/auction/auction.json (verdict, squad totals, random baseline), accuracy.csv and bets.csv
          as JSON, squads_by_role.json (squad cost and real points summed by role: no player rows), and
          for every auction run its method and choices_made (no predictions, no player keys).
Copies:   results/analysis/findings.json (the real result, computed without the agent), every collected agent run's findings.json /
          forecast.json and run_meta.json, the comparison outputs of results/comparison/compare.py
          (CSV turned into JSON), the reports in results/report/, common/plan.md, the agent's task
          (without its schema) and its rules (agent/AGENTS.md).
Computes: summary.json: counts by season x role and by role x price tier, from the analysis tables
          (results/analysis/tables/10_*.csv). Aggregates only.
Writes:   manifest.json listing what exists, so the app can show empty states for the rest.
Never copies data rows, player keys, raw model output or prompts.
"""
from __future__ import annotations

import json
import re
import shutil
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "common" / "scripts"))

from lib.config import PLAN_PATH, RESULTS_AGENT, RESULTS_ANALYSIS, RESULTS_COMPARISON, RESULTS_REPORT, TASK_TEMPLATE  # noqa: E402
from lib.logs import utc_now  # noqa: E402

OUT = ROOT / "webapp" / "public" / "data"
TABLES = RESULTS_ANALYSIS / "tables"

# How each analysis run was driven (results/report/observations.md); not recorded in run_meta.json.
RUN_MODE = {
    "run_20261201T212758Z_DeepSeek-V4.1-Flash-Free": "workflow: every shell command approved by me",
    "run_20261201T214848Z_DeepSeek-V4.1-Flash-Free": "agent end to end: shell allowed, automatic deny rules",
}


def reset_out() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for p in OUT.iterdir():
        if p.name == ".gitkeep":
            continue
        shutil.rmtree(p) if p.is_dir() else p.unlink()


def copy(src: Path, rel: str) -> str | None:
    if not src.exists():
        return None
    dest = OUT / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)
    return rel


def write_json(obj, rel: str) -> str:
    (OUT / rel).write_text(json.dumps(obj, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return rel


def csv_json(src: Path, rel: str) -> str | None:
    if not src.exists():
        return None
    df = pd.read_csv(src)
    return write_json(json.loads(df.to_json(orient="records")), rel)


def task_without_schema(src: Path, rel: str, schema: str) -> str | None:
    if not src.exists():
        return None
    text = src.read_text(encoding="utf-8").replace("{{SEASON}}", "S")
    text = re.sub(r"\n## Output schema[\s\S]*$", "\n", text).rstrip() + f"\n\n*(The JSON schema that followed is in `{schema}`.)*\n"
    (OUT / rel).write_text(text, encoding="utf-8")
    return rel


def summary() -> str | None:
    counts, tiers = TABLES / "10_counts.csv", TABLES / "10_by_role_tier.csv"
    if not counts.exists() or not tiers.exists():
        return None
    c = pd.read_csv(counts).set_index("season")
    t = pd.read_csv(tiers)
    findings = json.loads((RESULTS_ANALYSIS / "findings.json").read_text(encoding="utf-8"))
    obj = {
        "n_rows": findings["n_rows"],
        "n_players": findings["n_players"],
        "seasons": list(c.index),
        "counts": [{"season": s, **{r: int(c.loc[s, r]) for r in ["P", "D", "C", "A"]}} for s in c.index],
        "by_role_tier": json.loads(t.round(4).to_json(orient="records")),
        "share_zero_apps": float((t.share_zero_apps * t.n).sum() / t.n.sum()),
    }
    return write_json(obj, "summary.json")


def comparison_summary() -> str | None:
    src = RESULTS_COMPARISON / "comparison.csv"
    if not src.exists():
        return None
    c = pd.read_csv(src)
    out = []
    for run, g in c.groupby("run_id"):
        d = g[g.status != "match"].copy()
        d["field"] = d.item.str.split(":").str[-1]
        num = pd.to_numeric(d.agent, errors="coerce") - pd.to_numeric(d.real, errors="coerce")
        d["absdiff"] = num.abs()
        out.append({
            "run_id": run,
            "n_total": int(len(g)),
            "status": {k: int(v) for k, v in g.status.value_counts().items()},
            "differs_by": [{"section": s, "field": f, "n": int(len(x)), "max_abs_diff": float(x.absdiff.max())}
                           for (s, f), x in d.groupby(["section", "field"])],
        })
    return write_json(out, "comparison_summary.json")


def auction() -> dict | None:
    src = ROOT / "results" / "auction"
    if not (src / "auction.json").exists():
        return None
    out = {
        "result": copy(src / "auction.json", "auction/auction.json"),
        "accuracy": csv_json(src / "accuracy.csv", "auction/accuracy.json"),
        "bets": csv_json(src / "bets.csv", "auction/bets.json"),
        "by_role": None,
        "runs": [],
    }
    if (src / "squads.csv").exists():
        sq = pd.read_csv(src / "squads.csv")
        g = (sq.groupby(["season", "strategy", "role"], as_index=False)
               .agg(players=("player_key", "size"), cost=("qt_i", "sum"), real_points=("real_fp", "sum")))
        out["by_role"] = write_json(json.loads(g.round(2).to_json(orient="records")), "auction/squads_by_role.json")
    for meta_path in sorted(RESULTS_AGENT.glob("run_*_auction_*/run_meta.json")):
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        val_path = meta_path.parent / "valuation.json"
        if not val_path.exists():
            continue
        val = json.loads(val_path.read_text(encoding="utf-8"))
        out["runs"].append({"run_id": meta["run_id"], "model": meta["model"], "season": meta.get("season"),
                            "schema_valid": meta.get("schema_valid"), "coverage": meta.get("coverage"),
                            "method": val.get("method"), "choices_made": val.get("choices_made", [])})
    return out


def main() -> None:
    reset_out()
    manifest: dict = {"generated_at": utc_now()}
    manifest["analysis"] = copy(RESULTS_ANALYSIS / "findings.json", "analysis.json")
    manifest["summary"] = summary()

    forecasts, analyses = [], []
    for meta_path in sorted(RESULTS_AGENT.glob("run_*/run_meta.json")):
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        rid, d = meta["run_id"], meta_path.parent
        if meta.get("variant") == "forecast":
            forecasts.append({"run_id": rid, "model": meta["model"], "season": meta.get("season"),
                              "schema_valid": meta.get("schema_valid"),
                              "file": copy(d / "forecast.json", f"agent/{rid}/forecast.json"),
                              "notes": copy(d / "forecast_notes.md", f"agent/{rid}/forecast_notes.md")})
        else:
            analyses.append({"run_id": rid, "model": meta["model"], "mode": RUN_MODE.get(rid),
                             "schema_valid": meta.get("schema_valid"),
                             "file": copy(d / "findings.json", f"agent/{rid}/findings.json")})
    manifest["forecasts"], manifest["analyses"] = forecasts, analyses

    manifest["auction"] = auction()
    manifest["comparison"] = {
        "forecast_scores": csv_json(RESULTS_COMPARISON / "forecast_scores.csv", "forecast_scores.json"),
        "forecast_detail": csv_json(RESULTS_COMPARISON / "forecast_detail.csv", "forecast_detail.json"),
        "recall_check": csv_json(RESULTS_COMPARISON / "recall_check.csv", "recall_check.json"),
        "run_variation": csv_json(RESULTS_COMPARISON / "run_variation.csv", "run_variation.json"),
        "summary": comparison_summary(),
        "claims": csv_json(RESULTS_COMPARISON / "claims_check.csv", "claims_check.json"),
    }
    manifest["reports"] = {
        "presentation": copy(RESULTS_REPORT / "presentation.md", "presentation.md"),
        "why_different": copy(RESULTS_REPORT / "why_different.md", "why_different.md"),
        "mistakes": copy(RESULTS_REPORT / "mistakes.md", "mistakes.md"),
        "observations": copy(RESULTS_REPORT / "observations.md", "observations.md"),
        "plan": copy(PLAN_PATH, "plan.md"),
        "task": task_without_schema(ROOT / "common" / "task_auction_template.md", "task.md", "common/valuation_schema.json"),
        "task_round1": task_without_schema(TASK_TEMPLATE, "task_round1.md", "common/schema.json"),
        "plan_round1": copy(ROOT / "common" / "plan_round1.md", "plan_round1.md"),
        "rules": copy(ROOT / "agent" / "AGENTS.md", "rules.md"),
    }
    write_json(manifest, "manifest.json")
    print(f"Exported to {OUT}:")
    for p in sorted(OUT.rglob("*")):
        if p.is_file():
            print("  ", p.relative_to(OUT))


if __name__ == "__main__":
    main()
