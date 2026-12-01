"""Copy ONLY aggregate results into webapp/public/data/ for the static results viewer.

Run from the project root:  uv run python webapp/scripts/export_data.py

Copies:   results/analysis/findings.json, results/agent/run_*/findings.json + run_meta.json,
          results/comparison/comparison.json, results/comparison/run_variation.csv (as JSON),
          results/report/why_different.md, results/report/mistakes.md, results/report/method.md, results/report/presentation.md,
          agent/task.md (without its schema) and agent/AGENTS.md (the memo), common/plan.md
Computes: data_summary.json from common/data/derived/clean.csv, aggregates only
          (rows, overall churn, churn by tenure group, churn by service value, low-risk group size).
Writes:   manifest.json listing what exists, so the app can show empty states for the rest.
Never copies data rows, raw model output or prompts.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "common" / "scripts"))

from lib.config import (  # noqa: E402
    CLEAN_CSV,
    PLAN_PATH,
    RESULTS_AGENT,
    RESULTS_ANALYSIS,
    RESULTS_COMPARISON,
    RESULTS_REPORT,
    is_todo,
    load_config,
)
from lib.logs import utc_now  # noqa: E402

OUT = ROOT / "webapp" / "public" / "data"
SERVICE_COLUMNS = [
    "PhoneService", "MultipleLines", "InternetService", "OnlineSecurity", "OnlineBackup",
    "DeviceProtection", "TechSupport", "StreamingTV", "StreamingMovies",
]
TENURE_BINS = [0, 7, 13, 25, 37, 49, 61, 73]
TENURE_LABELS = ["0-6", "7-12", "13-24", "25-36", "37-48", "49-60", "61-72"]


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


def data_summary(cutoff) -> dict | None:
    if not CLEAN_CSV.exists():
        return None
    import pandas as pd

    df = pd.read_csv(CLEAN_CSV)
    churn = (df["Churn"] == "Yes").astype(int)

    def agg(mask=None):
        c = churn if mask is None else churn[mask]
        return {"n": int(c.size), "churn_rate": float(c.mean()) if c.size else None}

    band = pd.cut(df["tenure"], bins=TENURE_BINS, labels=TENURE_LABELS, right=False)
    by_tenure = [{"group": str(g), **agg(band == g)} for g in TENURE_LABELS]
    by_service = {}
    for col in [c for c in SERVICE_COLUMNS if c in df.columns]:
        by_service[col] = [{"value": str(v), **agg(df[col] == v)} for v in sorted(df[col].dropna().unique())]
    low_risk = None
    if cutoff is not None:
        low_risk = {"definition": f"tenure >= {cutoff} months", **agg(df["tenure"] >= cutoff)}
    return {
        "n_rows": int(len(df)),
        "n_columns": int(df.shape[1]),
        "overall_churn_rate": float(churn.mean()),
        "tenure_cutoff_months": cutoff,
        "low_risk": low_risk,
        "by_tenure_group": by_tenure,
        "by_service": by_service,
    }


def main() -> None:
    cfg = load_config()
    cutoff = cfg.get("low_risk", {}).get("tenure_cutoff_months")
    cutoff = None if is_todo(cutoff) else int(cutoff)
    min_cell = cfg.get("analysis", {}).get("min_cell_size")
    reset_out()

    manifest: dict = {
        "generated_at": utc_now(),
        "config": {"tenure_cutoff_months": cutoff, "min_cell_size": None if is_todo(min_cell) else min_cell},
        "analysis": copy(RESULTS_ANALYSIS / "findings.json", "analysis/findings.json"),
        "agent_runs": [],
        "comparison": copy(RESULTS_COMPARISON / "comparison.json", "comparison.json"),
        "run_variation": None,
        "data_summary": None,
        "reports": {
            "why_different": copy(RESULTS_REPORT / "why_different.md", "why_different.md"),
            "mistakes": copy(RESULTS_REPORT / "mistakes.md", "mistakes.md"),
            "method": copy(RESULTS_REPORT / "method.md", "method.md"),
            "presentation": copy(RESULTS_REPORT / "presentation.md", "presentation.md"),
        },
        "plan": copy(PLAN_PATH, "plan.md"),
    }

    for d in sorted(p for p in RESULTS_AGENT.glob("run_*") if p.is_dir()):
        meta_rel = copy(d / "run_meta.json", f"agent/{d.name}/run_meta.json")
        find_rel = copy(d / "findings.json", f"agent/{d.name}/findings.json")
        meta = json.loads((d / "run_meta.json").read_text(encoding="utf-8")) if meta_rel else {}
        manifest["agent_runs"].append(
            {
                "run_id": d.name,
                "source": meta.get("source"),
                "model": meta.get("model"),
                "data_mode": meta.get("data_mode"),
                "variant": meta.get("variant") or "main",
                "schema_valid": meta.get("schema_valid"),
                "findings": find_rel,
                "meta": meta_rel,
            }
        )

    manifest["comparison_variants"] = {
        f.stem.removeprefix("comparison_"): copy(f, f.name) for f in sorted(RESULTS_COMPARISON.glob("comparison_*.json"))
    }

    var_csv = RESULTS_COMPARISON / "run_variation.csv"
    if var_csv.exists() and var_csv.stat().st_size > 1:
        import pandas as pd

        try:
            rows = json.loads(pd.read_csv(var_csv).to_json(orient="records"))
        except pd.errors.EmptyDataError:
            rows = []
        (OUT / "run_variation.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
        manifest["run_variation"] = "run_variation.json"

    summary = data_summary(cutoff)
    if summary is not None:
        (OUT / "data_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        manifest["data_summary"] = "data_summary.json"

    task = ROOT / "agent" / "task.md"
    if task.exists():
        text = task.read_text(encoding="utf-8").split("## Output schema")[0].rstrip()
        (OUT / "memo_task.md").write_text(text + "\n\n*The full output schema follows in the file; omitted here.*\n", encoding="utf-8")
        manifest["reports"]["memo_task"] = "memo_task.md"
    manifest["reports"]["memo_rules"] = copy(ROOT / "agent" / "AGENTS.md", "memo_rules.md")

    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    present = [k for k, v in manifest.items() if v and k not in ("generated_at", "config")]
    print(f"Exported to webapp/public/data/: {present} | agent runs: {len(manifest['agent_runs'])}")


if __name__ == "__main__":
    main()
