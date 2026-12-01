"""Move files between the common base, the agent's sandbox and results/agent/.

Run from the project root.

  uv run python common/scripts/sync_agent.py prepare
      Analysis session: copies common/data/derived/clean.csv and common/data/README.md into
      agent/data/, and writes agent/task.md from common/task_template.md (schema inserted).

  uv run python common/scripts/sync_agent.py prepare --variant forecast --season 2025_26
      Forecast session ("predict before you look"): agent/data/ gets ONLY the data README
      (clean.csv is removed if present), and agent/task.md is written from
      common/task_forecast_template.md for that season. The season must be in config
      [seasons] forecast_seasons.

  uv run python common/scripts/sync_agent.py prepare --variant auction --season 2025_26
      Auction test (common/plan.md): agent/data/ gets history.csv (every season before 2025_26, with
      outcomes), auction.csv (the 2025_26 listone, with NO 2025_26 outcome) and the auction README;
      agent/task.md is written from common/task_auction_template.md. The season must be in config
      [auction] seasons.

  uv run python common/scripts/sync_agent.py collect --model "DeepSeek V4.1 Flash Free" [--variant forecast --season 2025_26]
      Copies agent/workspace/ into results/agent/run_<timestamp>_<model>[_forecast_<season>]/,
      validates findings.json or forecast.json, writes run_meta.json, then clears
      agent/workspace/ for the next fresh session (--keep-workspace to skip the clearing).
      The variant and season are checked against the task.md the agent actually had.

Only the clean data, the data README and the task are ever copied INTO agent/.
This script lives outside agent/ so the agent cannot read how its tasks are built.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from lib.config import (  # noqa: E402
    AUCTION_README,
    AUCTION_TEMPLATE,
    VALUATION_SCHEMA_PATH,
    AGENT_DATA,
    AGENT_DIR,
    AGENT_WORKSPACE,
    CLEAN_CSV,
    DATA_README,
    FORECAST_SCHEMA_PATH,
    FORECAST_TEMPLATE,
    LOGS,
    RESULTS_AGENT,
    SCHEMA_PATH,
    TASK_TEMPLATE,
    load_config,
    require,
    slug,
)
from lib.logs import log_event, utc_now, utc_stamp  # noqa: E402
from lib.schema import validate_file  # noqa: E402

KEEP = {".gitkeep"}
VARIANTS = ("analysis", "forecast", "auction")
AUCTION_HEADER = re.compile(r"^# Auction task: season (\S+)", re.M)
OUTCOME_COLS = ["pv", "fm", "fp_total", "left_serie_a"]
FORECAST_HEADER = re.compile(r"^# Forecast task: season (\S+)", re.M)


def task_variant(task: str) -> tuple[str, str | None]:
    """(variant, season) of a task.md, read from its first heading."""
    m = FORECAST_HEADER.search(task)
    if m:
        return ("forecast", m.group(1))
    m = AUCTION_HEADER.search(task)
    return ("auction", m.group(1)) if m else ("analysis", None)


def check_season(season: str | None, key: str = "seasons.forecast_seasons") -> str:
    allowed = list(require(load_config(), key))
    if season not in allowed:
        sys.exit(f"--season must be one of {allowed} (config {key}), got {season!r}.")
    return season


def prepare_auction(season: str) -> str:
    """Write history.csv (seasons before `season`), auction.csv (the listone of `season`, no outcomes)
    and the auction README into agent/data/; return the task text."""
    import pandas as pd

    if not CLEAN_CSV.exists():
        sys.exit(f"{CLEAN_CSV} not found. Run common/scripts/01_clean.py first.")
    df = pd.read_csv(CLEAN_CSV)
    hist = df[df["season"] < season].copy()
    auc = df[df["season"] == season].drop(columns=OUTCOME_COLS)
    if hist.empty or auc.empty:
        sys.exit(f"No history or no auction rows for season {season}.")
    if hist["season"].max() >= season or set(OUTCOME_COLS) & set(auc.columns):
        sys.exit("Leak check failed: history reaches the auction season, or auction.csv has outcome columns.")
    for p in AGENT_DATA.iterdir():
        if p.name not in KEEP:
            p.unlink()
    hist.to_csv(AGENT_DATA / "history.csv", index=False)
    auc.to_csv(AGENT_DATA / "auction.csv", index=False)
    seasons = sorted(hist["season"].unique())
    sizes = (f"`history.csv`: {len(hist):,} rows, seasons {seasons[0]} to {seasons[-1]}. "
             f"`auction.csv`: {len(auc):,} players (" + ", ".join(f"{r} {n}" for r, n in auc["role"].value_counts().reindex(["P", "D", "C", "A"]).items()) + ").")
    readme = AUCTION_README.read_text(encoding="utf-8")
    readme = readme.replace("{{SEASON}}", season).replace("{{HISTORY}}", f"{seasons[0]} to {seasons[-1]}").replace("{{SIZES}}", sizes)
    (AGENT_DATA / "README.md").write_text(readme, encoding="utf-8")
    task = AUCTION_TEMPLATE.read_text(encoding="utf-8")
    return task.replace("{{SEASON}}", season).replace("{{SCHEMA}}", VALUATION_SCHEMA_PATH.read_text(encoding="utf-8").strip())


def prepare(variant: str, season: str | None) -> None:
    AGENT_DATA.mkdir(parents=True, exist_ok=True)
    if variant != "auction":
        for name in ("history.csv", "auction.csv"):
            (AGENT_DATA / name).unlink(missing_ok=True)
        shutil.copy2(DATA_README, AGENT_DATA / "README.md")

    if variant == "auction":
        season = check_season(season, "auction.seasons")
        (AGENT_DATA / "clean.csv").unlink(missing_ok=True)
        task = prepare_auction(season)
    elif variant == "analysis":
        if not CLEAN_CSV.exists():
            sys.exit(f"{CLEAN_CSV} not found. Run common/scripts/01_clean.py first.")
        shutil.copy2(CLEAN_CSV, AGENT_DATA / "clean.csv")
        task = TASK_TEMPLATE.read_text(encoding="utf-8")
        task = task.replace("{{SCHEMA}}", SCHEMA_PATH.read_text(encoding="utf-8").strip())
    else:
        season = check_season(season)
        (AGENT_DATA / "clean.csv").unlink(missing_ok=True)
        task = FORECAST_TEMPLATE.read_text(encoding="utf-8")
        task = task.replace("{{SEASON}}", season).replace("{{SCHEMA}}", FORECAST_SCHEMA_PATH.read_text(encoding="utf-8").strip())

    if "{{" in task:
        sys.exit("A placeholder was left unfilled in the task text.")
    (AGENT_DIR / "task.md").write_text(task, encoding="utf-8")

    present = sorted(p.name for p in AGENT_DATA.iterdir() if p.name not in KEEP)
    print(f"Prepared agent/ for a {variant} session" + (f" (season {season})" if season else "") + ":")
    print(f"  agent/data/ contains: {present}")
    print("  agent/task.md written")
    if variant != "analysis" and "clean.csv" in present:
        sys.exit("clean.csv is still in agent/data/: the forecast session must not have data.")


def clear_workspace() -> None:
    for p in AGENT_WORKSPACE.iterdir():
        if p.name in KEEP:
            continue
        shutil.rmtree(p) if p.is_dir() else p.unlink()


def collect(model: str, keep: bool, variant: str, season: str | None) -> None:
    files = [p for p in AGENT_WORKSPACE.rglob("*") if p.is_file() and p.name not in KEEP]
    if not files:
        sys.exit("agent/workspace/ is empty: nothing to collect.")
    had_variant, had_season = task_variant((AGENT_DIR / "task.md").read_text(encoding="utf-8"))
    if (had_variant, had_season) != (variant, season):
        sys.exit(f"agent/task.md is variant={had_variant!r} season={had_season!r}, but you asked to collect "
                 f"variant={variant!r} season={season!r}. Pass the matching flags.")

    suffix = f"_{variant}_{season}" if variant in ("forecast", "auction") else ""
    run_id = f"run_{utc_stamp()}_{slug(model)}{suffix}"
    dest = RESULTS_AGENT / run_id
    dest.mkdir(parents=True, exist_ok=False)
    for p in AGENT_WORKSPACE.iterdir():
        if p.name in KEEP:
            continue
        (shutil.copytree if p.is_dir() else shutil.copy2)(p, dest / p.name)

    inst = dest / "_instructions"
    inst.mkdir()
    for name in ("AGENTS.md", "task.md"):
        shutil.copy2(AGENT_DIR / name, inst / name)

    out_name, schema = {
        "forecast": ("forecast.json", FORECAST_SCHEMA_PATH),
        "auction": ("valuation.json", VALUATION_SCHEMA_PATH),
    }.get(variant, ("findings.json", SCHEMA_PATH))
    errors = validate_file(dest / out_name, schema)
    coverage = None
    if variant == "auction" and not errors:
        import pandas as pd

        keys = set(pd.read_csv(AGENT_DATA / "auction.csv")["player_key"])
        got = [p["player_key"] for p in json.loads((dest / out_name).read_text(encoding="utf-8"))["predictions"]]
        coverage = {"auction_players": len(keys), "predicted": len(got), "missing": len(keys - set(got)),
                    "unknown": len(set(got) - keys), "duplicates": len(got) - len(set(got))}
    meta = {
        "run_id": run_id,
        "source": "opencode",
        "model": model,
        "variant": variant,
        "season": season,
        "had_data_file": variant != "forecast",
        "coverage": coverage,
        "collected_at_utc": utc_now(),
        "output_file": out_name,
        "schema_valid": not errors,
        "schema_errors": errors,
        "files": sorted(str(p.relative_to(dest)) for p in dest.rglob("*") if p.is_file()),
        "note": "OpenCode logs its own calls; the session transcript is exported into the workspace before collecting.",
    }
    (dest / "run_meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    log_event(LOGS / f"{run_id}.jsonl", "collect", run_id=run_id, model=model, variant=variant, season=season,
              schema_valid=not errors)

    print(f"Collected -> {dest.relative_to(ROOT)}")
    print(f"{out_name}: " + ("valid" if not errors else f"INVALID ({len(errors)} errors, see run_meta.json)"))
    if coverage:
        print(f"coverage: {coverage}")
    if not any(p.suffix == ".md" and "session" in p.name.lower() for p in files):
        print("Warning: no session transcript (e.g. workspace/session.md) found. Export it from OpenCode next time.")
    if not keep:
        clear_workspace()
        print("agent/workspace/ cleared for the next fresh session.")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, helptext in (("prepare", "fill agent/ for the next session"), ("collect", "move a finished session into results/agent/")):
        p = sub.add_parser(name, help=helptext)
        p.add_argument("--variant", choices=VARIANTS, default="analysis")
        p.add_argument("--season", default=None, help="forecast season, e.g. 2025_26 (forecast variant only)")
        if name == "collect":
            p.add_argument("--model", required=True, help="exact model picked in OpenCode's /models")
            p.add_argument("--keep-workspace", action="store_true", help="do not clear agent/workspace/ after collecting")
    args = ap.parse_args()
    if args.variant == "analysis" and args.season:
        sys.exit("--season is only for --variant forecast or auction.")
    if args.variant in ("forecast", "auction") and not args.season:
        sys.exit(f"--variant {args.variant} needs --season.")

    if args.cmd == "prepare":
        prepare(args.variant, args.season)
    else:
        collect(args.model, args.keep_workspace, args.variant, args.season)


if __name__ == "__main__":
    main()
