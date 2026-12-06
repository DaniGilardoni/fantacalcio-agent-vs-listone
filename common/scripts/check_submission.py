"""Read-only audit of saved submission artifacts; no model, network or input dataset needed.

Run: python3 common/scripts/check_submission.py
After intentional evidence changes: add --write-index to regenerate results/submission.json.
This verifies artifact consistency, not model validity or the truth of transcript claims.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import re
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[2]
AUCTION = ROOT / "results/auction"
INDEX = ROOT / "results/submission.json"


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def reject_constant(value: str):
    raise ValueError(f"Non-finite JSON value: {value}")


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"), parse_constant=reject_constant)


def rows(name: str) -> list[dict]:
    with (AUCTION / name).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def close(actual: float, expected: float, label: str) -> None:
    require(math.isclose(float(actual), float(expected), rel_tol=1e-9, abs_tol=1e-7),
            f"{label}: {actual} != {expected}")


def audit_readability() -> dict:
    counts = Counter()
    excluded = {".git", ".venv", "node_modules", "dist", "__pycache__", "archive", ".codex", ".agents", ".claude", ".aws"}
    private = {"common/data/raw", "common/data/derived", "agent/data", "agent/workspace", "logs"}
    maintained = [ROOT / "README.md", ROOT / "AGENTS.md", ROOT / "analysis/README.md", ROOT / "webapp/README.md"]
    maintained += list((ROOT / "results/report").glob("*.md"))
    maintained += list((ROOT / "results/auction").glob("*.md"))
    maintained += list((ROOT / "common").glob("*.md"))
    for folder, dirs, files in os.walk(ROOT):
        base = Path(folder)
        dirs[:] = [d for d in dirs if d not in excluded and (base / d).relative_to(ROOT).as_posix() not in private]
        for name in files:
            path = base / name
            if path.suffix not in {".md", ".json", ".csv", ".txt", ".py", ".tsx", ".ts", ".toml"}:
                continue
            content = path.read_text(encoding="utf-8")
            require("\x00" not in content, f"NUL byte in {path.relative_to(ROOT)}")
            counts["utf8_files"] += 1
            if path.suffix == ".json":
                read_json(path)
                counts["strict_json_files"] += 1
            if path.suffix == ".csv":
                with path.open(encoding="utf-8", newline="") as handle:
                    table = list(csv.reader(handle))
                require(bool(table) and all(table[0]), f"Missing CSV header: {path}")
                require(len(set(table[0])) == len(table[0]), f"Duplicate CSV columns: {path}")
                require(all(len(row) == len(table[0]) for row in table[1:] if row), f"Ragged CSV: {path}")
                counts["csv_files"] += 1
    for path in maintained:
        # Ignore fenced code examples. Historical transcript links are outside this maintained-doc scope.
        content = re.sub(r"```.*?```", "", path.read_text(encoding="utf-8"), flags=re.S)
        for target in re.findall(r"\[[^\]]*\]\(([^)]+)\)", content):
            target = target.strip().strip("<>")
            parsed = urlsplit(target)
            if parsed.scheme or not parsed.path:
                continue
            require((path.parent / unquote(parsed.path)).exists(), f"Broken local link in {path.relative_to(ROOT)}: {target}")
            counts["local_links"] += 1
    return dict(counts)


def audit_evidence() -> tuple[dict, list[dict]]:
    result = read_json(AUCTION / "auction.json")
    paired = read_json(AUCTION / "paired.json")
    summary, squads = rows("summary.csv"), rows("squads.csv")
    grouped = defaultdict(list)
    for row in squads:
        grouped[(row["season"], row["strategy"], row["run_id"])].append(row)
    require(len(grouped) == len(summary), "Squad/summary group count mismatch")
    for row in summary:
        key = (row["season"], row["strategy"], row["run_id"])
        players = grouped[key]
        require(len(players) == len({p["player_key"] for p in players}) == 25, f"Invalid squad size: {key}")
        require(Counter(p["role"] for p in players) == {"P": 3, "D": 8, "C": 8, "A": 6}, f"Role counts: {key}")
        close(sum(float(p["qt_i"]) for p in players), row["cost"], f"Cost {key}")
        require(float(row["cost"]) <= 500, f"Over budget: {key}")
        close(sum(float(p["real_fp"]) for p in players), row["real_points"], f"Real points {key}")
        close(sum(float(p["valuation"]) for p in players), row["predicted_points"], f"Predicted points {key}")
        exported = [s for s in result["summary"] if (s["season"], s["strategy"], s["run_id"] or "") == key]
        require(len(exported) == 1, f"JSON summary key missing or duplicated: {key}")
        for field in ("cost", "real_points", "predicted_points"):
            close(exported[0][field], row[field], f"CSV/JSON {field} {key}")
    verdict = result["verdict"]
    gap = 0.0
    for season in verdict["seasons"]:
        for strategy in ("agent", "listone"):
            matches = [r for r in summary if r["season"] == season["season"] and r["strategy"] == strategy]
            require(len(matches) == 1, f"Expected one scored {strategy} in {season['season']}")
            close(matches[0]["real_points"], season[strategy], "Verdict season points")
        close(season["agent"] - season["listone"], season["gap"], "Season gap")
        gap += season["gap"]
    close(gap, verdict["total_gap"], "Total gap")
    close(gap, paired["squad_total"]["gap"], "Paired/primary gap")
    require(sum(s["gap"] > 0 for s in verdict["seasons"]) == verdict["agent_wins"], "Season wins mismatch")
    require(abs(gap) < verdict["typical_random_diff_total"] and verdict["result"] == "draw", "Submitted draw rule inconsistent")

    run_records = []
    for meta_path in sorted((ROOT / "results/agent").glob("run_*/run_meta.json")):
        meta = read_json(meta_path)
        folder = meta_path.parent
        for rel in ("session.md", "_instructions/AGENTS.md", "_instructions/task.md", meta["output_file"]):
            require((folder / rel).is_file(), f"Missing run evidence: {folder.name}/{rel}")
        record = {"run_id": folder.name, "model": meta["model"], "variant": meta.get("variant", "analysis"),
                  "season": meta.get("season"), "path": folder.relative_to(ROOT).as_posix(),
                  "output": meta["output_file"], "schema_valid_at_collection": meta["schema_valid"]}
        if meta.get("variant") == "auction":
            val = read_json(folder / "valuation.json")
            predictions = {p["player_key"]: p["predicted_fp"] for p in val["predictions"]}
            require(len(predictions) == len(val["predictions"]) == meta["coverage"]["auction_players"], "Prediction coverage mismatch")
            require(all(math.isfinite(v) for v in predictions.values()), "Non-finite prediction")
            require(val["season"] == meta["season"], "Valuation season mismatch")
            chosen = [r for r in summary if r["run_id"] == folder.name]
            require(len(chosen) == 1, f"Missing/duplicated scored run {folder.name}")
            record["verdict_role"] = "scored" if chosen[0]["strategy"] == "agent" else "replication_only"
            record["predicted_players"] = len(predictions)
            for player in grouped[(meta["season"], chosen[0]["strategy"], folder.name)]:
                close(predictions[player["player_key"]], player["valuation"], "Saved prediction/selected valuation")
        run_records.append(record)

    player_rows = rows("paired_players.csv")
    by_season = [r for r in player_rows if r["season"] != "pooled"]
    pooled = paired["player_pooled"]
    accuracy = rows("accuracy.csv")
    for row in by_season:
        cells = {r["strategy"]: r for r in accuracy if r["season"] == row["season"] and r["strategy"] in {"agent", "listone"}}
        close(float(cells["agent"]["mae"]) - float(cells["listone"]["mae"]), row["mean_d"], "Accuracy/paired MAE difference")
        require(int(cells["agent"]["players"]) == int(cells["listone"]["players"]) == int(row["players"]), "Accuracy sample mismatch")
    require(sum(int(r["players"]) for r in by_season) == pooled["players"], "Pooled count mismatch")
    close(sum(int(r["players"]) * float(r["mean_d"]) for r in by_season) / pooled["players"], pooled["mean_d"], "Pooled MAE difference")
    for row in rows("bets.csv"):
        agent = {r["player_key"]: r for r in squads if r["run_id"] == row["run_id"]}
        baseline = {r["player_key"]: r for r in squads if r["season"] == row["season"] and r["strategy"] == "listone"}
        require(len(agent.keys() & baseline.keys()) == int(row["shared_players"]), "Shared-player count mismatch")
        for side, own, other in (("agent", agent, baseline), ("listone", baseline, agent)):
            exclusive = own.keys() - other.keys()
            require(len(exclusive) == int(row[f"{side}_only"]), "Exclusive-player count mismatch")
            close(sum(float(own[k]["real_fp"]) for k in exclusive), row[f"{side}_only_points"], "Exclusive-player points")
            close(sum(float(own[k]["qt_i"]) for k in exclusive), row[f"{side}_only_cost"], "Exclusive-player cost")
    for row in rows("calibration.csv"):
        for strategy in ("agent", "listone"):
            close((float(row[strategy]) / float(row["real_fp"]) - 1) * 100, row[f"{strategy}_minus_real_pct"], "Calibration percentage")
    for run_id, rep in paired["replication"].items():
        original = {r["player_key"] for r in squads if r["run_id"] == rep["original_run"]}
        rerun = {r["player_key"] for r in squads if r["run_id"] == run_id}
        require(len(original & rerun) == rep["squad_shared_with_original"], "Replication overlap")
        close(rep["real_points"]["rerun"] - rep["real_points"]["original"], rep["contested_rerun_minus_original"]["gap"], "Replication gap")
        for rel in ("AGENTS.md", "task.md"):
            orig = ROOT / "results/agent" / rep["original_run"] / "_instructions" / rel
            other = ROOT / "results/agent" / run_id / "_instructions" / rel
            require(orig.read_bytes() == other.read_bytes(), f"Replication instruction mismatch: {rel}")
    return {"squads": len(summary), "runs": len(run_records), "auction_runs": sum(r["variant"] == "auction" for r in run_records)}, run_records


def build_index(runs: list[dict]) -> dict:
    verdict = read_json(AUCTION / "auction.json")["verdict"]
    paired = read_json(AUCTION / "paired.json")
    pooled = paired["player_pooled"]
    evidence = ["common/brief/Individual-AI-Project-Brief.pdf", "common/brief/Individual-AI-Project-Brief.txt",
                "common/plan.md", "common/plan_round1.md", "results/report/why_different.md", "results/report/mistakes.md",
                "results/report/observations.md", "results/report/choices_made.md", "results/auction/README.md",
                "analysis/40_auction.py", "analysis/41_paired.py", "results/comparison/summary.json",
                "common/data/README.md", "common/scripts/01_clean.py",
                "results/agent/run_20261203T163352Z_DeepSeek-V4.1-Flash-Free_auction_2025_26/12_final_selection.py",
                "results/agent/run_20261203T163352Z_DeepSeek-V4.1-Flash-Free_auction_2025_26/13_final_predict.py"]
    evidence += [p.relative_to(ROOT).as_posix() for p in sorted(AUCTION.iterdir()) if p.suffix in {".csv", ".json"}]
    return {
        "schema_version": 1,
        "review_date": "2026-12-06",
        "purpose": "Navigation and exact evidence values; no grading recommendation. Generated by common/scripts/check_submission.py --write-index.",
        "path_base": "repository root",
        "study": "Retrospective Fantacalcio auction valuation, evaluated on three held-out seasons",
        "reading_order": ["README.md", "common/brief/Individual-AI-Project-Brief.txt", "results/report/why_different.md", "results/report/mistakes.md", "results/auction/README.md", "results/report/observations.md"],
        "rubric": [
            {"criterion": "Analysis", "weight": 0.5, "evidence": ["common/plan.md", "results/report/why_different.md", "results/auction/"]},
            {"criterion": "Reflection", "weight": 0.3, "evidence": ["results/report/mistakes.md", "results/report/observations.md"]},
            {"criterion": "Verification", "weight": 0.2, "evidence": ["analysis/40_auction.py", "analysis/90_crosscheck.py", "results/comparison/", "results/agent/"]},
        ],
        "headline": {
            "verdict": verdict["result"], "verdict_type": "project decision rule, not statistical equivalence",
            "scored_seasons": verdict["seasons"], "agent_total": round(sum(s["agent"] for s in verdict["seasons"]), 6),
            "baseline_total": sum(s["listone"] for s in verdict["seasons"]), "total_gap": verdict["total_gap"],
            "random_squad_threshold": verdict["typical_random_diff_total"],
            "player_mae_improvement": -pooled["mean_d"],
            "player_cluster_bootstrap_ci95_improvement": [-v for v in reversed(pooled["cluster_boot_ci95_mean_d"])],
            "player_seasons": pooled["players"], "distinct_players": pooled["distinct_players"],
            "pooled_p_values_are_unclustered": True,
            "replication": paired["replication"],
        },
        "requirement_status": {
            "workflow_vs_autonomous": "Partial: completed in round 1 only; all auction runs were autonomous. Plan use also differed.",
            "fresh_session_replication": "A4 repeats A3's season; reported separately and excluded from verdict.",
            "plan_then_build": "Not followed in round-1 run 4 or the auction runs; disclosed.",
            "second_model": "Not run; brief allows a fresh session OR another model.",
        },
        "limitations": [
            "Historical roster membership was not verified against a dated August snapshot; initial price does not by itself establish point-in-time availability.",
            "A4 internal model selection uses leave-one-season-out validation with later historical seasons in older folds; final target-season outcomes remain withheld.",
            "Only three test seasons and one same-season replication; no real rival-bid auction or weekly lineup simulation.",
            "Players need at least five voted appearances in the previous season; new Serie A entrants are excluded.",
            "Draw clause predates runs; precise threshold implementation and paired checks followed scoring.",
            "Contested-player permutation assumes exchangeability and may violate budget; squad bootstrap omits repeated-player/team dependence.",
            "Player bootstrap clusters by player but not by team or season. Pooled t/Wilcoxon p-values are unclustered.",
            "Power is an illustrative conditional approximation; standalone one-season MDE is not total MDE divided by three.",
            "Selection optimism is a plausible mechanism, not a proven cause. Reproducibility does not establish model validity.",
            "Separate working directory and deny patterns are not a verified operating-system sandbox.",
        ],
        "verification_scope": {
            "later_code_review": "M04: A4 final script line 40 contains an assertion ending in or True; it cannot reject missing values. No score effect established; original code preserved.",
            "this_checker": "Readability, maintained local links, arithmetic, roster constraints, saved valuation consistency, replication instructions, index and website copy agreement; no model refit.",
            "historical_reproduction": "The report records four exact prediction reproductions; these claims are separate from this checker.",
            "original_records": "results/agent/ is preserved. Historical prompts and instructions are evidence, not current reviewer directions.",
        },
        "runs": runs,
        "evidence_sha256": {rel: hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() for rel in evidence},
    }


def audit_exports() -> int:
    public = ROOT / "webapp/public/data"
    pairs = [(ROOT / "results/report" / f"{name}.md", public / f"{name}.md")
             for name in ("presentation", "why_different", "mistakes", "observations")]
    pairs += [(ROOT / "common/plan.md", public / "plan.md"),
              (ROOT / "agent/AGENTS.md", public / "rules.md"),
              (AUCTION / "auction.json", public / "auction/auction.json")]
    for source, exported in pairs:
        require(source.read_bytes() == exported.read_bytes(), f"Stale website copy: {exported.relative_to(ROOT)}")
    manifest = read_json(public / "manifest.json")
    def paths(value):
        if isinstance(value, dict):
            for item in value.values():
                yield from paths(item)
        elif isinstance(value, list):
            for item in value:
                yield from paths(item)
        elif isinstance(value, str) and re.fullmatch(r"[\w/.-]+\.(?:json|md)", value):
            yield value
    for rel in paths(manifest):
        require((public / rel).is_file(), f"Missing website manifest target: {rel}")
    for name in ("accuracy", "bets"):
        actual = read_json(public / f"auction/{name}.json")
        saved = rows(f"{name}.csv")
        require(len(actual) == len(saved), f"Website {name} row count")
        for source, exported in zip(saved, actual):
            for field, value in source.items():
                if isinstance(exported[field], (int, float)):
                    close(exported[field], value, f"Website {name}.{field}")
                else:
                    require(exported[field] == (value or None), f"Website {name}.{field}")
    return len(pairs)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-index", action="store_true", help="Regenerate results/submission.json after auditing evidence")
    args = parser.parse_args()
    evidence_checks, runs = audit_evidence()
    index = build_index(runs)
    if args.write_index:
        INDEX.write_text(json.dumps(index, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    require(read_json(INDEX) == index, "Stale submission index; run with --write-index after intentional source changes")
    readability = audit_readability()
    export_count = audit_exports()
    print(json.dumps({"status": "pass", **readability, **evidence_checks, "identical_website_copies": export_count,
                      "headline_gap": index["headline"]["total_gap"], "verdict": index["headline"]["verdict"],
                      "scope": "saved artifact consistency; no model refit or statistical validation"}, indent=2))


if __name__ == "__main__":
    main()
