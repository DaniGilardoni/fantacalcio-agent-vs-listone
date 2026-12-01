"""Step 30: write results/analysis/findings.json (same schema as the agent) and two figures.

Reads only the tables made by 20_models.py. Validates findings.json against common/schema.json.
Figures (results/analysis/figures/):
  30_h1_by_season.png  out-of-sample R² of price only (A) vs price + last season (B), each test season
  30_h2_cells.png      mean residual (points vs price prediction) per role x price tier, 95% CI

Run from the project root:  uv run python analysis/30_export.py
"""
from __future__ import annotations

import json
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from stats_helpers import FIGURES, RESULTS_ANALYSIS, ROLES, TABLES, TIERS, config  # noqa: E402
from lib.schema import validate_obj  # noqa: E402

INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
BLUE, ORANGE = "#257de0", "#f47230"  # categorical slots 1-2 (validated, light surface)
ROLE_NAME = {"P": "Goalkeepers", "D": "Defenders", "C": "Midfielders", "A": "Forwards"}


def nz(x):
    return None if pd.isna(x) else float(x)


def style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(INK2)
    ax.tick_params(colors=INK2, labelsize=9)
    ax.grid(axis="x" if ax.get_ylabel() == "" else "y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def fig_h1(seasons: pd.DataFrame, test_season: str) -> None:
    fig, ax = plt.subplots(figsize=(7.2, 3.6), dpi=200)
    x = range(len(seasons))
    for i, r in enumerate(seasons.itertuples()):
        ax.plot([i, i], [r.r2_a, r.r2_b], color=GRID, linewidth=2, zorder=1)
    ax.scatter(x, seasons.r2_a, s=46, color=BLUE, edgecolor="white", linewidth=1.5, zorder=3, label="A: price only")
    ax.scatter(x, seasons.r2_b, s=46, color=ORANGE, edgecolor="white", linewidth=1.5, zorder=3, label="B: price + last season")
    labels = [s.replace("_", "–") + (" (main)" if s == test_season else "") for s in seasons.test_season]
    ax.set_xticks(list(x), labels)
    ax.set_ylabel("Out-of-sample R²", color=INK2, fontsize=9)
    ax.set_ylim(0, max(seasons.r2_b.max(), seasons.r2_a.max()) * 1.25)
    style(ax)
    ax.grid(axis="x", visible=False)
    last = seasons.iloc[-1]
    ax.annotate(f"gain {last.r2_gain:+.3f}", (len(seasons) - 1, last.r2_b), xytext=(8, 6), textcoords="offset points",
                fontsize=8, color=INK)
    ax.legend(frameon=False, fontsize=8, labelcolor=INK, loc="upper right", ncol=2)
    ax.set_title("H1 · Last season adds little beyond the price (test season on the x-axis)", fontsize=10, color=INK, loc="left")
    fig.tight_layout()
    fig.savefig(FIGURES / "30_h1_by_season.png")
    plt.close(fig)


def fig_h2(cells: pd.DataFrame) -> None:
    order = [(r, t) for r in ROLES for t in TIERS]
    c = cells.set_index(["role", "price_tier"]).loc[order].reset_index()
    fig, ax = plt.subplots(figsize=(7.2, 4.6), dpi=200)
    y = list(range(len(c)))[::-1]
    ax.axvline(0, color=INK2, linewidth=1)
    ax.hlines(y, c.ci_low, c.ci_high, color=BLUE, linewidth=2)
    ax.scatter(c.mean_residual, y, s=40, color=BLUE, edgecolor="white", linewidth=1.5, zorder=3)
    ax.set_yticks(y, [f"{ROLE_NAME[r]} · {t}" for r, t in zip(c.role, c.price_tier)])
    ax.set_xlabel("Mean residual, fantasy points per season (positive = more than the price predicts)", color=INK2, fontsize=9)
    style(ax)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.set_title("H2 · No role × price tier survives correction (95% CI, by player)",
                 fontsize=10, color=INK, loc="left")
    fig.tight_layout()
    fig.savefig(FIGURES / "30_h2_cells.png")
    plt.close(fig)


def main() -> None:
    cfg = config()
    FIGURES.mkdir(parents=True, exist_ok=True)
    main_ = pd.read_csv(TABLES / "20_h1_main.csv").iloc[0]
    seasons = pd.read_csv(TABLES / "20_h1_by_season.csv")
    coefs = pd.read_csv(TABLES / "20_coefficients.csv")
    cells = pd.read_csv(TABLES / "20_h2_cells.csv")
    wald = json.loads((TABLES / "20_wald.json").read_text())["main"]["wald_p"]
    panel = pd.read_csv(TABLES.parents[2] / "common" / "data" / "derived" / "clean.csv", usecols=["player_key"])

    sig = cells[cells.significant]
    n_pos = int((seasons.r2_gain > 0).sum())
    clear = coefs[coefs.p_value < 0.05]
    clear_txt = ", ".join(f"{r.term} ({r.role}, {'+' if r.estimate > 0 else '−'})" for r in clear.itertuples()) or "none"
    answer = (
        f"H1: last season adds little beyond the initial price. Out of sample on {cfg['test_season']}, R² rises from "
        f"{main_.r2_a:.3f} (price only) to {main_.r2_b:.3f} (price + last season), a gain of {main_.r2_gain:+.3f} "
        f"(95% CI {main_.gain_ci_low:+.3f} to {main_.gain_ci_high:+.3f}); the gain is positive in {n_pos} of {len(seasons)} test seasons. "
        f"Prior terms with p < 0.05 in the in-sample model: {clear_txt}. "
        f"H2: {len(sig)} of {len(cells)} role x price-tier cells score significantly more or less than the price predicts "
        f"after Benjamini-Hochberg correction."
    )
    findings = {
        "side": "analysis",
        "run_id": "analysis_main",
        "model": None,
        "n_rows": int(len(panel)),
        "n_players": int(panel.player_key.nunique()),
        "h1_main": {k: nz(main_[k]) if k != "test_season" else str(main_[k])
                    for k in ("test_season", "r2_a", "r2_b", "r2_gain", "rmse_a", "rmse_b", "gain_ci_low", "gain_ci_high")},
        "h1_by_season": [{"test_season": r.test_season, "r2_a": r.r2_a, "r2_b": r.r2_b, "r2_gain": r.r2_gain,
                          "rmse_a": r.rmse_a, "rmse_b": r.rmse_b} for r in seasons.itertuples()],
        "h1_in_sample": {"joint_wald_p": wald,
                         "coefficients": [{"role": r.role, "term": r.term, "estimate": r.estimate, "se": nz(r.se),
                                           "p_value": nz(r.p_value)} for r in coefs.itertuples()]},
        "h2_cells": [{"role": r.role, "price_tier": r.price_tier, "n": int(r.n), "mean_residual": r.mean_residual,
                      "ci_low": nz(r.ci_low), "ci_high": nz(r.ci_high), "p_value": nz(r.p_value), "q_value": nz(r.q_value),
                      "significant": bool(r.significant), "points_per_credit": nz(r.points_per_credit)}
                     for r in cells.itertuples()],
        "h2_cells_by_season": [{"season": r.season, "role": r.role, "price_tier": r.price_tier, "n": int(r.n),
                                "mean_residual": float(r.mean_residual)}
                               for r in pd.read_csv(TABLES / "20_h2_cells_by_season.csv").itertuples()],
        "answer": answer,
        "choices_made": [
            "All specification choices are fixed in common/plan.md (Test) and are the same as in the agent's task.",
            "Clustered standard errors use statsmodels' cluster-robust covariance with the normal approximation.",
            "Robustness (pv_prev >= 10) and the secondary outcome (fm, pv >= 10) are in tables/*_robust10.csv and *_fm.csv, not in this file.",
        ],
    }
    errors = validate_obj(findings)
    if errors:
        sys.exit("findings.json does not match the schema:\n" + "\n".join(errors))
    (RESULTS_ANALYSIS / "findings.json").write_text(json.dumps(findings, indent=2) + "\n", encoding="utf-8")
    fig_h1(seasons, cfg["test_season"])
    fig_h2(cells)
    print(answer)
    print(f"Saved {RESULTS_ANALYSIS / 'findings.json'} (schema valid) and 2 figures in {FIGURES}")


if __name__ == "__main__":
    main()
