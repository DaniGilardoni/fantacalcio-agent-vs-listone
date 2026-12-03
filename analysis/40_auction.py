"""Step 40: the auction test (common/plan.md).

For each season S in config [auction] seasons:
  1. Valuations
     - listone: points implied by the price alone, `fp_total ~ role + role × log(qt_i)` fitted on seasons before S;
     - agent:   the agent's predicted_fp from results/agent/run_*_auction_S/valuation.json (every collected run);
     - hindsight: the real fp_total of S (upper bound, not a strategy).
  2. Squads: one integer program for every valuation: maximise the sum of valuations of 25 players,
     exactly 3 P / 8 D / 8 C / 6 A, total listone price <= budget, each player at most once.
     A player the agent did not value cannot be bought (counted and reported).
  3. Referee: the squad's real fantasy points in S (sum of fp_total of its 25 players).
  4. Luck baseline: random legal squads (config random_squads, seed from config).
     The first collected run of a season is scored ("agent"); later runs are replications ("agent_rerun").
  5. Verdict (common/plan.md, "What would answer the question"): agent wins if it beats the listone squad in
     >= 2 of 3 seasons AND in total; listone wins in the reverse case; draw if the two criteria disagree, or if
     the total gap is smaller than the typical difference between two random squads. "Typical difference" is
     read as the mean absolute difference between the three-season totals of two random squads (all pairs of
     the random draws, draw i of every season summed into one total); the per-season version is reported too.

Outputs (results/auction/): squads.csv, summary.csv, accuracy.csv, bets.csv, random.csv, auction.json.
Run from the project root:  uv run python analysis/40_auction.py [--runs-dir results/agent]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import Bounds, LinearConstraint, milp

from stats_helpers import ROOT, design, fit
from lib.config import CLEAN_CSV, load_config, require

OUT = ROOT / "results" / "auction"
ROLES = ["P", "D", "C", "A"]


def build_squad(auc: pd.DataFrame, value: pd.Series, budget: float, squad: dict[str, int]) -> pd.Index:
    """Best legal squad for the given valuations (index aligned with auc). Players with NaN value are excluded."""
    ok = value.notna()
    a, v = auc[ok], value[ok].astype(float)
    n = len(a)
    A = [a["qt_i"].to_numpy(float)]
    lo, hi = [-np.inf], [budget]
    for r in ROLES:
        A.append((a["role"] == r).to_numpy(float))
        lo.append(squad[r])
        hi.append(squad[r])
    res = milp(c=-v.to_numpy(), constraints=LinearConstraint(np.vstack(A), lo, hi), integrality=np.ones(n), bounds=Bounds(0, 1))
    if not res.success:
        raise RuntimeError(f"no legal squad: {res.message}")
    return a.index[res.x > 0.5]


def random_squads(auc: pd.DataFrame, budget: float, squad: dict[str, int], n: int, rng: np.random.Generator) -> np.ndarray:
    pts, by_role = [], {r: auc[auc.role == r] for r in ROLES}
    while len(pts) < n:
        pick = pd.concat([by_role[r].sample(squad[r], random_state=int(rng.integers(1 << 31))) for r in ROLES])
        if pick["qt_i"].sum() <= budget:
            pts.append(pick["fp_total"].sum())
    return np.array(pts)


def mean_abs_pair_diff(x: np.ndarray) -> float:
    """Mean |x_i - x_j| over all pairs i < j (exact, via the sorted-values formula)."""
    x = np.sort(np.asarray(x, float))
    n = len(x)
    return float(2 * np.sum((2 * np.arange(1, n + 1) - n - 1) * x) / (n * (n - 1)))


def agent_valuations(runs_dir: Path, season: str) -> list[tuple[str, str, pd.Series]]:
    out = []
    for meta_path in sorted(runs_dir.glob(f"run_*_auction_{season}/run_meta.json")):
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if not meta.get("schema_valid"):
            print(f"  skipped {meta['run_id']}: valuation.json not schema-valid")
            continue
        val = json.loads((meta_path.parent / "valuation.json").read_text(encoding="utf-8"))
        s = pd.Series({p["player_key"]: p["predicted_fp"] for p in val["predictions"]}, dtype=float)
        out.append((meta["run_id"], meta["model"], s))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs-dir", default=str(ROOT / "results" / "agent"))
    ap.add_argument("--out-dir", default=str(OUT))
    args = ap.parse_args()
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    cfg = load_config()
    seasons = list(require(cfg, "auction.seasons"))
    budget = float(require(cfg, "auction.budget"))
    squad = dict(require(cfg, "auction.squad"))
    n_random = int(require(cfg, "auction.random_squads"))
    rng = np.random.default_rng(int(require(cfg, "project.seed")))

    df = pd.read_csv(CLEAN_CSV).fillna({"openplay_rate_prev": 0, "pen_share_prev": 0, "gs_rate_prev": 0, "pen_saved_prev": 0})
    squads, summary, accuracy, bets, rand = [], [], [], [], []
    rand_pts: dict[str, np.ndarray] = {}
    for s in seasons:
        hist, auc = df[df.season < s], df[df.season == s].reset_index(drop=True)
        print(f"\n=== {s}: history {len(hist)} rows ({hist.season.min()}–{hist.season.max()}), auction list {len(auc)} players")

        lis = fit(hist["fp_total"], design(hist, prior=False, season_fe=False)).predict(design(auc, prior=False, season_fe=False))
        vals = [("listone", "price only", None, pd.Series(lis.to_numpy(), index=auc.index))]
        # The first collected run of a season is the scored one; later runs are replications
        # (plan change log 2026-12-02), reported but never part of the verdict.
        for k, (run_id, model, sv) in enumerate(agent_valuations(Path(args.runs_dir), s)):
            v = auc["player_key"].map(sv)
            vals.append(("agent" if k == 0 else "agent_rerun", model, run_id, v))
        vals.append(("hindsight", "real points", None, auc["fp_total"].astype(float)))

        r_pts = random_squads(auc, budget, squad, n_random, rng)
        rand_pts[s] = r_pts
        rand.append({"season": s, "n": n_random, "mean": r_pts.mean(), "sd": r_pts.std(), "p5": np.percentile(r_pts, 5),
                     "p50": np.percentile(r_pts, 50), "p95": np.percentile(r_pts, 95), "max": r_pts.max()})
        hind_pts = None
        picked = {}
        for strategy, model, run_id, v in vals:
            idx = build_squad(auc, v, budget, squad)
            sq = auc.loc[idx]
            real = float(sq["fp_total"].sum())
            if strategy == "hindsight":
                hind_pts = real
            key = run_id or strategy
            picked[key] = set(sq["player_key"])
            summary.append({"season": s, "strategy": strategy, "run_id": run_id, "model": model,
                            "not_valued": int(v.isna().sum()), "cost": float(sq["qt_i"].sum()),
                            "predicted_points": float(v.loc[idx].sum()), "real_points": real,
                            "random_percentile": float((r_pts < real).mean() * 100)})
            for _, p in sq.iterrows():
                squads.append({"season": s, "strategy": strategy, "run_id": run_id, "player_key": p.player_key, "role": p.role,
                               "qt_i": p.qt_i, "valuation": float(v.loc[_]), "real_fp": p.fp_total})
            if strategy != "hindsight":
                m = v.notna()
                accuracy.append({"season": s, "strategy": strategy, "run_id": run_id, "players": int(m.sum()),
                                 "mae": float((v[m] - auc.loc[m, "fp_total"]).abs().mean()),
                                 "corr": float(np.corrcoef(v[m], auc.loc[m, "fp_total"])[0, 1])})
        for row in summary:
            if row["season"] == s:
                row["pct_of_hindsight"] = row["real_points"] / hind_pts * 100
        for strategy, _, run_id, _ in vals:
            if strategy not in ("agent", "agent_rerun"):
                continue
            only_a, only_l = picked[run_id] - picked["listone"], picked["listone"] - picked[run_id]
            pts = auc.set_index("player_key")["fp_total"]
            cost = auc.set_index("player_key")["qt_i"]
            bets.append({"season": s, "run_id": run_id, "shared_players": len(picked[run_id] & picked["listone"]),
                         "agent_only": len(only_a), "agent_only_points": float(pts[list(only_a)].sum()), "agent_only_cost": float(cost[list(only_a)].sum()),
                         "listone_only": len(only_l), "listone_only_points": float(pts[list(only_l)].sum()), "listone_only_cost": float(cost[list(only_l)].sum())})
        sm = pd.DataFrame([r for r in summary if r["season"] == s])
        print(sm[["strategy", "run_id", "cost", "predicted_points", "real_points", "pct_of_hindsight", "random_percentile", "not_valued"]].round(1).to_string(index=False))
        print(f"random squads: mean {r_pts.mean():.0f}, 5–95% {np.percentile(r_pts, 5):.0f}–{np.percentile(r_pts, 95):.0f}")

    S = pd.DataFrame(summary)
    for name, rows in [("squads", squads), ("summary", summary), ("accuracy", accuracy), ("bets", bets), ("random", rand)]:
        pd.DataFrame(rows).to_csv(out / f"{name}.csv", index=False)

    verdict = None
    ag = S[S.strategy == "agent"]
    if not ag.empty:
        per = []
        for s in seasons:
            a = S[(S.season == s) & (S.strategy == "agent")]
            l = S[(S.season == s) & (S.strategy == "listone")]
            if len(a) and len(l):
                per.append({"season": s, "agent": float(a.real_points.mean()), "listone": float(l.real_points.iloc[0]),
                            "gap": float(a.real_points.mean() - l.real_points.iloc[0])})
        wins = sum(p["gap"] > 0 for p in per)
        total_gap = sum(p["gap"] for p in per)
        typical_season = {s: mean_abs_pair_diff(rand_pts[s]) for s in seasons}
        typical_total = mean_abs_pair_diff(sum(rand_pts[s] for s in seasons))
        n = len(per)
        if wins * 2 > n and total_gap > 0 and abs(total_gap) >= typical_total:
            result = "agent wins"
        elif wins * 2 < n and total_gap < 0 and abs(total_gap) >= typical_total:
            result = "listone wins"
        else:
            result = "draw"
        verdict = {"seasons": per, "agent_wins": wins, "seasons_compared": n, "total_gap": total_gap,
                   "typical_random_diff_total": typical_total, "typical_random_diff_season": typical_season,
                   "result": result}
        print(f"\nAgent vs listone: wins {wins}/{n} seasons, total gap {total_gap:+.0f} points")
        print(f"Typical difference between two random squads: {typical_total:.0f} points over three seasons; "
              + ", ".join(f"{s} {v:.0f}" for s, v in typical_season.items()) + " per season")
        print(f"Result under the plan's rule: {result.upper()}")
    (out / "auction.json").write_text(json.dumps({"verdict": verdict, "summary": summary, "random": rand}, indent=1, default=float) + "\n", encoding="utf-8")
    print(f"Saved to {out}")


if __name__ == "__main__":
    main()
