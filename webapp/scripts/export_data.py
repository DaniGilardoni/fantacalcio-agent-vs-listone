"""Copy ONLY aggregate results into webapp/public/data/ for the static results viewer.

Run from the project root:  uv run python webapp/scripts/export_data.py

Auction:  results/auction/auction.json (verdict, squad totals, random baseline), accuracy.csv and bets.csv
          as JSON, squads_by_role.json (squad cost and real points summed by role: no player rows), and
          for every auction run its method and choices_made (no predictions, no player keys).
Copies:   the reports in results/report/, common/plan.md, the agent's auction task (without its schema)
          and its rules (agent/AGENTS.md).
Computes: summary.json: counts by season x role and by role x price tier, from the analysis tables
          (results/analysis/tables/10_*.csv). Aggregates only.
Writes:   manifest.json listing what exists, so the app can show empty states for the rest.
Never copies player-level input/prediction tables or full transcripts. It does export the task text,
rules, quoted method descriptions and report prose. The main site narrative is the auction test;
the copied reports retain their round-1 appendices.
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

from lib.config import PLAN_PATH, RESULTS_AGENT, RESULTS_ANALYSIS, RESULTS_REPORT  # noqa: E402
from lib.logs import utc_now  # noqa: E402

OUT = ROOT / "webapp" / "public" / "data"
TABLES = RESULTS_ANALYSIS / "tables"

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
    manifest["summary"] = summary()
    manifest["auction"] = auction()
    manifest["reports"] = {
        "presentation": copy(RESULTS_REPORT / "presentation.md", "presentation.md"),
        "why_different": copy(RESULTS_REPORT / "why_different.md", "why_different.md"),
        "mistakes": copy(RESULTS_REPORT / "mistakes.md", "mistakes.md"),
        "observations": copy(RESULTS_REPORT / "observations.md", "observations.md"),
        "plan": copy(PLAN_PATH, "plan.md"),
        "task": task_without_schema(ROOT / "common" / "task_auction_template.md", "task.md", "common/valuation_schema.json"),
        "rules": copy(ROOT / "agent" / "AGENTS.md", "rules.md"),
    }
    write_json(manifest, "manifest.json")
    print(f"Exported to {OUT}:")
    for p in sorted(OUT.rglob("*")):
        if p.is_file():
            print("  ", p.relative_to(OUT))


if __name__ == "__main__":
    main()
