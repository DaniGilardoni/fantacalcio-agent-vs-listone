"""Step 41: paired checks of the auction test (added after scoring; plan change log 2026-12-03).

Extra checks next to the plan's verdict (analysis/40_auction.py). They never change the verdict.

Why: the plan's draw rule compares the agent-vs-listone gap with the typical difference between two RANDOM
squads (713 points over three seasons). The agent and listone squads share 11 to 15 of their 25 players, so
their gap is decided only by the players one squad bought and the other did not. These checks measure the
noise of THAT gap, and compare the two valuations player by player on the same players.

A. Squad level, on the contested players only (the players in one squad but not the other):
   - permutation test: within each season x role, the agent-only and listone-only players (same number per
     role, because both squads are 3/8/8/6 and share the rest) are pooled and randomly re-split; the
     null distribution of the total gap is "which side got which contested player is luck".
     Limits: assumes exchangeable labels despite non-random selection; a re-split can break the budget.
     Similar observed costs do not fix that. This is exploratory, not a strategy-level randomised test.
   - bootstrap 95% interval of the total gap: resample players with replacement within each season x role x side.
   - per role (exploratory: chosen after seeing the midfield gap, why_different.md section 5; 4 roles, so compare p with 0.05 / 4 = 0.0125).
B. Player level, every auction-list player: d = |agent error| - |listone error| (negative = agent closer).
   Per season: mean d, paired t-test, Wilcoxon signed-rank, share of players where the agent is closer.
   Pooled over three seasons: unclustered t/Wilcoxon p-values (descriptive sensitivity checks) and a
   bootstrap interval clustered by player_key (primary interval; still not team/season clustered).
C. Power: the smallest true gap this design could detect (two-sided 5%, 80% power), the number of seasons
   needed to detect a gap the size of the one observed, and the chance the plan's rule calls a win for a given
   true gap. Normal approximation with the permutation-null sd from A.
D. Correlation of the agent's predictions (and of the price-only model) with the listone price, by season and
   role: recomputes the figures the agent reported in its own output. Output: price_corr.csv.
E. Calibration: predicted vs real total over every auction-list player, per season, for the agent and the
   price-only model (is a squad's excess over its real points a general bias, or selection?). Output: calibration.csv.
F. Replication (plan change log 2026-12-03): for a season with more than one collected run, the scored run against
   each rerun: squad overlap, real and predicted points, agreement between the two runs' predictions, per-player
   accuracy (paired), and the part-A contested-player test between the two agent squads. Output: paired.json.

Inputs: results/auction/squads.csv (from 40), the agent's valuation.json files, clean.csv.
Outputs (results/auction/): paired.json, paired_players.csv.
Run from the project root:  uv run python analysis/41_paired.py
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

from stats_helpers import ROOT, design, fit
from lib.config import CLEAN_CSV, load_config, require

OUT = ROOT / "results" / "auction"
REPS = 10_000

_spec = importlib.util.spec_from_file_location("auction40", Path(__file__).with_name("40_auction.py"))
auction40 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(auction40)


def contested(squads: pd.DataFrame) -> pd.DataFrame:
    """Players in exactly one of the agent and listone squads, with season, role, side and real points."""
    sq = squads[squads.strategy.isin(["agent", "listone"])]
    rows = []
    for s, g in sq.groupby("season"):
        a = g[g.strategy == "agent"].set_index("player_key")
        l = g[g.strategy == "listone"].set_index("player_key")
        for k in a.index.difference(l.index):
            rows.append({"season": s, "role": a.at[k, "role"], "side": "agent", "player_key": k, "real_fp": a.at[k, "real_fp"]})
        for k in l.index.difference(a.index):
            rows.append({"season": s, "role": l.at[k, "role"], "side": "listone", "player_key": k, "real_fp": l.at[k, "real_fp"]})
    return pd.DataFrame(rows)


def gap(c: pd.DataFrame) -> float:
    return float(c.loc[c.side == "agent", "real_fp"].sum() - c.loc[c.side == "listone", "real_fp"].sum())


def permutation(c: pd.DataFrame, rng: np.random.Generator) -> np.ndarray:
    groups = [(g.real_fp.to_numpy(float), int((g.side == "agent").sum())) for _, g in c.groupby(["season", "role"])]
    null = np.zeros(REPS)
    for i in range(REPS):
        t = 0.0
        for pts, n_a in groups:
            p = rng.permutation(pts)
            t += p[:n_a].sum() - p[n_a:].sum()
        null[i] = t
    return null


def bootstrap(c: pd.DataFrame, rng: np.random.Generator) -> np.ndarray:
    groups = [(g.real_fp.to_numpy(float), 1 if side == "agent" else -1) for (_, _, side), g in c.groupby(["season", "role", "side"])]
    out = np.zeros(REPS)
    for i in range(REPS):
        out[i] = sum(sign * rng.choice(pts, len(pts)).sum() for pts, sign in groups)
    return out


def squad_level(c: pd.DataFrame, rng: np.random.Generator) -> dict:
    obs = gap(c)
    null = permutation(c, rng)
    boot = bootstrap(c, rng)
    return {"contested_players": int(len(c)), "gap": obs,
            "perm_p_one_sided": float((null >= obs).mean()), "perm_p_two_sided": float((np.abs(null) >= abs(obs)).mean()),
            "perm_null_sd": float(null.std()), "perm_null_mean_abs": float(np.abs(null).mean()),
            "boot_ci95": [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))]}


def player_errors(df: pd.DataFrame, seasons: list[str], runs_dir: Path) -> pd.DataFrame:
    rows = []
    for s in seasons:
        hist, auc = df[df.season < s], df[df.season == s].reset_index(drop=True)
        lis = fit(hist["fp_total"], design(hist, prior=False, season_fe=False)).predict(design(auc, prior=False, season_fe=False))
        runs = auction40.agent_valuations(runs_dir, s)
        if not runs:
            continue
        ag = auc["player_key"].map(runs[0][2])  # the scored run, as in 40_auction.py
        rows.append(pd.DataFrame({"season": s, "player_key": auc.player_key, "role": auc.role, "real_fp": auc.fp_total,
                                  "agent": ag.to_numpy(), "listone": np.asarray(lis)}))
    p = pd.concat(rows, ignore_index=True).dropna(subset=["agent"])
    p["d"] = (p.agent - p.real_fp).abs() - (p.listone - p.real_fp).abs()
    return p


def paired_stats(d: np.ndarray) -> dict:
    t = stats.ttest_1samp(d, 0.0)
    w = stats.wilcoxon(d)
    return {"players": int(len(d)), "mean_d": float(d.mean()), "t_p": float(t.pvalue), "wilcoxon_p": float(w.pvalue),
            "share_agent_closer": float((d < 0).mean())}


def cluster_boot(p: pd.DataFrame, rng: np.random.Generator) -> list[float]:
    by = p.groupby("player_key")["d"]
    sums, counts = by.sum().to_numpy(), by.size().to_numpy()
    n = len(sums)
    means = np.empty(REPS)
    for i in range(REPS):
        k = rng.integers(0, n, n)
        means[i] = sums[k].sum() / counts[k].sum()
    return [float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))]


def replication(df: pd.DataFrame, squads: pd.DataFrame, seasons: list[str], runs_dir: Path, rng: np.random.Generator) -> dict:
    """F. For every season with more than one collected run: the scored run against each rerun (same season, fresh session).
    Squad overlap, real and predicted points, how far apart the two runs' predictions are, per-player accuracy, and the
    contested-player test (part A) between the two agent squads."""
    out = {}
    for s in seasons:
        runs = auction40.agent_valuations(runs_dir, s)
        if len(runs) < 2:
            continue
        hist, auc = df[df.season < s], df[df.season == s].reset_index(drop=True)
        lis = np.asarray(fit(hist["fp_total"], design(hist, prior=False, season_fe=False)).predict(design(auc, prior=False, season_fe=False)))
        y = auc.fp_total.to_numpy(float)
        sq = squads[squads.season == s]
        orig_id, orig = runs[0][0], auc.player_key.map(runs[0][2]).to_numpy(float)
        set_l = set(sq[sq.strategy == "listone"].player_key)
        set_o = set(sq[sq.run_id == orig_id].player_key)
        for run_id, _, sv in runs[1:]:
            rr = auc.player_key.map(sv).to_numpy(float)
            set_r = set(sq[sq.run_id == run_id].player_key)
            c = pd.concat([sq[(sq.run_id == run_id) & sq.player_key.isin(set_r - set_o)].assign(side="agent"),
                           sq[(sq.run_id == orig_id) & sq.player_key.isin(set_o - set_r)].assign(side="listone")])
            d = np.abs(rr - y) - np.abs(orig - y)
            by_role = {r: float(np.corrcoef(orig[auc.role == r], rr[auc.role == r])[0, 1]) for r in auction40.ROLES}
            rows = {k: sq[sq.run_id == k] for k in (orig_id, run_id)}
            out[run_id] = {
                "season": s, "original_run": orig_id,
                "squad_shared_with_original": len(set_r & set_o),
                "squad_shared_with_listone": {"original": len(set_o & set_l), "rerun": len(set_r & set_l)},
                "real_points": {"original": float(rows[orig_id].real_fp.sum()), "rerun": float(rows[run_id].real_fp.sum()),
                                "listone": float(sq[sq.strategy == "listone"].real_fp.sum())},
                "predicted_points": {"original": float(rows[orig_id].valuation.sum()), "rerun": float(rows[run_id].valuation.sum())},
                "mae": {"original": float(np.abs(orig - y).mean()), "rerun": float(np.abs(rr - y).mean()), "listone": float(np.abs(lis - y).mean())},
                "corr_with_real": {"original": float(np.corrcoef(orig, y)[0, 1]), "rerun": float(np.corrcoef(rr, y)[0, 1])},
                "corr_original_rerun": float(np.corrcoef(orig, rr)[0, 1]), "corr_original_rerun_by_role": by_role,
                "mean_abs_diff_predictions": float(np.abs(orig - rr).mean()),
                "rerun_vs_original_abs_error": paired_stats(d),
                "rerun_vs_listone_abs_error": paired_stats(np.abs(rr - y) - np.abs(lis - y)),
                "contested_rerun_minus_original": squad_level(c, rng),
            }
    return out


def typical_random_total() -> float:
    """The plan's draw threshold, as computed and saved by 40_auction.py."""
    return float(json.loads((OUT / "auction.json").read_text(encoding="utf-8"))["verdict"]["typical_random_diff_total"])


def power(total: dict, per_season: dict, threshold: float) -> dict:
    """What this test could detect. Normal approximation; the luck sd is the permutation-null sd of the gap
    (contested players re-split at random). Ignores the plan's '2 of 3 seasons' clause (it only makes a win harder).
    mde_per_season is for a standalone ONE-season test, not mde_total / n_seasons. The season-count
    extrapolation assumes independent, similarly variable seasons and a true effect equal to the observed gap."""
    z = stats.norm.ppf(0.975) + stats.norm.ppf(0.80)
    sd_t = total["perm_null_sd"]
    sd_s = float(np.mean([v["perm_null_sd"] for v in per_season.values()]))
    n_s = len(per_season)
    obs_s = total["gap"] / n_s
    listone_total = float(pd.read_csv(OUT / "summary.csv").query("strategy == 'listone'").real_points.sum())
    gaps = {"observed": total["gap"], "plan threshold": threshold, "smallest detectable": z * sd_t}
    return {"z_alpha_power": z, "luck_sd_total": sd_t, "luck_sd_per_season_mean": sd_s,
            "mde_total": z * sd_t, "mde_total_pct_of_listone": z * sd_t / listone_total * 100, "mde_per_season": z * sd_s,
            "observed_gap_per_season": obs_s,
            "seasons_needed_for_observed": (z * sd_s / obs_s) ** 2 if obs_s > 0 else None,
            "plan_threshold": threshold,
            "plan_rule_win_prob": {f"{k} ({g:+.0f})": float(1 - stats.norm.cdf(threshold, loc=g, scale=sd_t)) for k, g in gaps.items()}}


def main() -> None:
    cfg = load_config()
    seasons = list(require(cfg, "auction.seasons"))
    rng = np.random.default_rng(int(require(cfg, "project.seed")))
    df = pd.read_csv(CLEAN_CSV).fillna({"openplay_rate_prev": 0, "pen_share_prev": 0, "gs_rate_prev": 0, "pen_saved_prev": 0})

    # A. squad level
    c = contested(pd.read_csv(OUT / "squads.csv"))
    print(f"Contested players: {len(c)} (agent-only {int((c.side == 'agent').sum())}, listone-only {int((c.side == 'listone').sum())})")
    total = squad_level(c, rng)
    per_season = {s: squad_level(c[c.season == s], rng) for s in seasons}
    per_role = {r: squad_level(c[c.role == r], rng) for r in auction40.ROLES}
    print(f"A. Total gap {total['gap']:+.0f}: permutation p one-sided {total['perm_p_one_sided']:.3f}, two-sided "
          f"{total['perm_p_two_sided']:.3f}; null sd {total['perm_null_sd']:.0f}; bootstrap 95% "
          f"{total['boot_ci95'][0]:+.0f} to {total['boot_ci95'][1]:+.0f}")
    for s, v in per_season.items():
        print(f"   {s}: gap {v['gap']:+.0f}, two-sided p {v['perm_p_two_sided']:.3f}, null sd {v['perm_null_sd']:.0f}")
    for r, v in per_role.items():
        print(f"   role {r} (exploratory): gap {v['gap']:+.0f}, two-sided p {v['perm_p_two_sided']:.3f}")

    # B. player level
    p = player_errors(df, seasons, ROOT / "results" / "agent")
    rows = [{"season": s, **paired_stats(g.d.to_numpy())} for s, g in p.groupby("season")]
    pooled = {**paired_stats(p.d.to_numpy()), "cluster_boot_ci95_mean_d": cluster_boot(p, rng),
              "distinct_players": int(p.player_key.nunique())}
    rows.append({"season": "pooled", **{k: v for k, v in pooled.items() if k in rows[0]}})
    pd.DataFrame(rows).to_csv(OUT / "paired_players.csv", index=False)
    print("B. Player level, d = |agent error| - |listone error| (negative = agent closer):")
    print(pd.DataFrame(rows).round(4).to_string(index=False))
    print(f"   pooled, bootstrap clustered by player: 95% {pooled['cluster_boot_ci95_mean_d'][0]:+.2f} to "
          f"{pooled['cluster_boot_ci95_mean_d'][1]:+.2f} points per player ({pooled['distinct_players']} distinct players)")

    # D. how closely the agent's predictions follow the price (recomputes the agent's own reported figures)
    pc = (p.merge(df[["season", "player_key", "qt_i"]], on=["season", "player_key"])
          .groupby(["season", "role"]).apply(lambda g: pd.Series({"players": len(g), "corr_agent_price": g.agent.corr(g.qt_i),
                                                                   "corr_listone_price": g.listone.corr(g.qt_i)}), include_groups=False)
          .reset_index())
    pc.to_csv(OUT / "price_corr.csv", index=False)
    print("D. Correlation of predictions with the listone price, by season and role:")
    print(pc.round(3).to_string(index=False))

    # E. calibration: predicted vs real total over every auction-list player (is the squad's excess a general bias?)
    cal = p.groupby("season")[["agent", "listone", "real_fp"]].sum().reset_index()
    cal["agent_minus_real_pct"] = (cal.agent - cal.real_fp) / cal.real_fp * 100
    cal["listone_minus_real_pct"] = (cal.listone - cal.real_fp) / cal.real_fp * 100
    cal.to_csv(OUT / "calibration.csv", index=False)
    print("E. Predicted vs real total, every auction-list player:")
    print(cal.round(1).to_string(index=False))

    # F. replication: scored run vs reruns of the same season
    rep = replication(df, pd.read_csv(OUT / "squads.csv"), seasons, ROOT / "results" / "agent", rng)
    for run_id, r in rep.items():
        print(f"F. Replication {r['season']} ({run_id}):\n   {json.dumps(r, indent=1)}")

    # C. power
    pw = power(total, per_season, typical_random_total())
    print(f"C. Power (normal approximation, luck sd from the permutation null):\n"
          f"   smallest true total gap detectable (two-sided 5%, 80% power): {pw['mde_total']:.0f} points over three seasons "
          f"({pw['mde_total_pct_of_listone']:.1f}% of the listone squads' total; {pw['mde_total'] / len(seasons):.0f} per season on average); "
          f"standalone one-season MDE {pw['mde_per_season']:.0f}\n"
          f"   seasons needed to detect the observed gap per season ({pw['observed_gap_per_season']:+.0f}): about {pw['seasons_needed_for_observed']:.0f}\n"
          f"   chance the plan's rule (total gap > {pw['plan_threshold']:.0f}) calls a win if the true gap were: "
          + ", ".join(f"{k} -> {v:.0%}" for k, v in pw["plan_rule_win_prob"].items()))

    (OUT / "paired.json").write_text(json.dumps({"reps": REPS, "squad_total": total, "squad_per_season": per_season,
                                                  "squad_per_role_exploratory": per_role, "player_pooled": pooled,
                                                  "power": pw, "replication": rep},
                                                 indent=1) + "\n", encoding="utf-8")
    print(f"Saved to {OUT}")


if __name__ == "__main__":
    main()
