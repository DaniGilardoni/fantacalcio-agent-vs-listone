"""Move files between the common base, the agent's sandbox and results/agent/.

Run from the project root.

  uv run python common/scripts/sync_agent.py prepare
      Copies common/data/derived/clean.csv and common/data/README.md into agent/data/, and
      writes agent/task.md from common/task_template.md (tenure cutoff from config, schema
      from common/schema.json). Needs the cutoff to be set in config.

  uv run python common/scripts/sync_agent.py prepare --variant clarified
      Same, but task.md gets one extra sentence (common/task_clarification.md) defining the
      clause "even though each service on its own is not". Experiment E3 in common/plan.md.

  uv run python common/scripts/sync_agent.py collect --model "GLM-5.3-Flash Free" [--variant clarified]
      Copies everything in agent/workspace/ into results/agent/run_<timestamp>_<model>/,
      validates findings.json, writes run_meta.json, then clears agent/workspace/ for the
      next fresh session (use --keep-workspace to skip the clearing). The variant is recorded in
      run_meta.json and checked against the task.md the agent actually had.

Only the clean data, the data README and the task are ever copied INTO agent/.
This script lives outside agent/ so the agent cannot read how its task variants are built.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from lib.config import (  # noqa: E402
    AGENT_DATA,
    AGENT_DIR,
    AGENT_WORKSPACE,
    CLEAN_CSV,
    DATA_README,
    LOGS,
    RESULTS_AGENT,
    SCHEMA_PATH,
    COMMON,
    TASK_TEMPLATE,
    load_config,
    require,
    slug,
)
from lib.logs import log_event, utc_now, utc_stamp  # noqa: E402
from lib.schema import validate_file  # noqa: E402

KEEP = {".gitkeep"}
VARIANTS = ("main", "clarified")
CLARIFICATION = COMMON / "task_clarification.md"
LOW_RISK_LINE = "**Low-risk customers:**"


def clarification() -> str:
    return CLARIFICATION.read_text(encoding="utf-8").strip()


def task_variant(task: str) -> str:
    """Which variant a task.md is: the clarified one contains the clarification sentence verbatim."""
    return "clarified" if clarification() in task else "main"


def prepare(variant: str) -> None:
    cfg = load_config()
    cutoff = require(cfg, "low_risk.tenure_cutoff_months", "sync_agent.py prepare")
    if not CLEAN_CSV.exists():
        sys.exit(f"{CLEAN_CSV} not found. Run common/scripts/01_clean.py first.")

    AGENT_DATA.mkdir(parents=True, exist_ok=True)
    shutil.copy2(CLEAN_CSV, AGENT_DATA / "clean.csv")
    shutil.copy2(DATA_README, AGENT_DATA / "README.md")

    schema_text = SCHEMA_PATH.read_text(encoding="utf-8").strip()
    task = TASK_TEMPLATE.read_text(encoding="utf-8")
    task = task.replace("{{TENURE_CUTOFF}}", str(cutoff)).replace("{{SCHEMA}}", schema_text)
    if variant == "clarified":
        lines = task.split("\n")
        at = next((i for i, line in enumerate(lines) if line.startswith(LOW_RISK_LINE)), None)
        if at is None:
            sys.exit(f"Could not find the line starting with {LOW_RISK_LINE!r} in the task template.")
        lines[at + 1 : at + 1] = ["", clarification()]
        task = "\n".join(lines)
    (AGENT_DIR / "task.md").write_text(task, encoding="utf-8")

    print("Prepared agent/:")
    print("  agent/data/clean.csv     (copy of common/data/derived/clean.csv)")
    print("  agent/data/README.md     (copy of common/data/README.md)")
    print(f"  agent/task.md            (cutoff = {cutoff} months, schema inserted, variant = {variant})")


def clear_workspace() -> None:
    for p in AGENT_WORKSPACE.iterdir():
        if p.name in KEEP:
            continue
        shutil.rmtree(p) if p.is_dir() else p.unlink()


def collect(model: str, keep: bool, variant: str) -> None:
    files = [p for p in AGENT_WORKSPACE.rglob("*") if p.is_file() and p.name not in KEEP]
    if not files:
        sys.exit("agent/workspace/ is empty: nothing to collect.")
    had = task_variant((AGENT_DIR / "task.md").read_text(encoding="utf-8"))
    if had != variant:
        sys.exit(f"agent/task.md is the '{had}' variant but you asked to collect as '{variant}'. "
                 f"Pass --variant {had}, or re-run prepare before the next session.")
    run_id = f"run_{utc_stamp()}_{slug(model)}" + ("" if variant == "main" else f"_{variant}")
    dest = RESULTS_AGENT / run_id
    dest.mkdir(parents=True, exist_ok=False)
    for p in AGENT_WORKSPACE.iterdir():
        if p.name in KEEP:
            continue
        (shutil.copytree if p.is_dir() else shutil.copy2)(p, dest / p.name)

    # keep the exact instructions the agent had, next to its output
    inst = dest / "_instructions"
    inst.mkdir()
    for name in ("AGENTS.md", "task.md"):
        shutil.copy2(AGENT_DIR / name, inst / name)

    errors = validate_file(dest / "findings.json")
    meta = {
        "run_id": run_id,
        "source": "opencode",
        "model": model,
        "variant": variant,
        "collected_at_utc": utc_now(),
        "schema_valid": not errors,
        "schema_errors": errors,
        "files": sorted(str(p.relative_to(dest)) for p in dest.rglob("*") if p.is_file()),
        "note": "OpenCode logs its own calls; the session transcript is exported into the workspace before collecting.",
    }
    (dest / "run_meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    log_event(LOGS / f"{run_id}.jsonl", "collect", run_id=run_id, model=model, schema_valid=not errors)

    print(f"Collected -> {dest.relative_to(ROOT)}")
    print("findings.json: " + ("valid" if not errors else f"INVALID ({len(errors)} errors, see run_meta.json)"))
    if not any(p.suffix == ".md" and "session" in p.name.lower() for p in files):
        print("Warning: no session transcript (e.g. workspace/session.md) found. Export it from OpenCode next time.")
    if not keep:
        clear_workspace()
        print("agent/workspace/ cleared for the next fresh session.")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    pr = sub.add_parser("prepare", help="copy clean data + README into agent/data/, fill agent/task.md")
    pr.add_argument("--variant", choices=VARIANTS, default="main", help="clarified = experiment E3")
    c = sub.add_parser("collect", help="move a finished OpenCode session into results/agent/")
    c.add_argument("--model", required=True, help="exact model picked in OpenCode's /models, e.g. 'GLM-5.3-Flash Free'")
    c.add_argument("--keep-workspace", action="store_true", help="do not clear agent/workspace/ after collecting")
    c.add_argument("--variant", choices=VARIANTS, default="main", help="must match the task.md the session used")
    args = ap.parse_args()

    if args.cmd == "prepare":
        prepare(args.variant)
    else:
        collect(args.model, args.keep_workspace, args.variant)


if __name__ == "__main__":
    main()
