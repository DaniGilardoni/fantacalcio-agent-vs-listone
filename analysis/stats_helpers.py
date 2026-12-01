"""Shared helpers for my analysis: design matrices, OLS, out-of-sample R², bootstrap, clustered means, BH.

Every model in common/plan.md ("Test") is built here by hand, column by column, so the specification
is explicit and identical to the one written into the agent's task.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.stats.multitest import multipletests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "common" / "scripts"))
from lib.config import CLEAN_CSV, RESULTS_ANALYSIS, load_config, require  # noqa: E402

TABLES = RESULTS_ANALYSIS / "tables"
FIGURES = RESULTS_ANALYSIS / "figures"
ROLES = ["P", "D", "C", "A"]
TIERS = ["low", "mid", "high"]
OUTFIELD_TERMS = ["fm_prev", "pv_prev", "openplay_rate_prev", "pen_share_prev"]
GK_TERMS = ["fm_prev", "pv_prev", "gs_rate_prev", "pen_saved_prev"]


def terms_for(role: str) -> list[str]:
    return GK_TERMS if role == "P" else OUTFIELD_TERMS


def load_panel(min_prior_apps: int | None = None) -> pd.DataFrame:
    df = pd.read_csv(CLEAN_CSV)
    if min_prior_apps is not None:
        n = len(df)
        df = df[df["pv_prev"] >= min_prior_apps].copy()
        print(f"[filter] pv_prev >= {min_prior_apps}: rows {n} -> {len(df)} (robustness)")
    for c in ("openplay_rate_prev", "pen_share_prev", "gs_rate_prev", "pen_saved_prev"):
        df[c] = df[c].fillna(0.0)  # role-specific columns: 0 where they do not apply (plan, Test step 2)
    return df.reset_index(drop=True)


def design(df: pd.DataFrame, prior: bool, season_fe: bool, seasons: list[str] | None = None) -> pd.DataFrame:
    """Model A (prior=False) or B (prior=True); with or without season fixed effects.

    Columns: one intercept per role, one log-price slope per role, [one slope per role x prior term],
    [season dummies, first season as reference]. No global intercept (the role intercepts span it).
    """
    X = pd.DataFrame(index=df.index)
    for r in ROLES:
        is_r = (df["role"] == r).astype(float)
        X[f"role_{r}"] = is_r
        X[f"{r}:log_qt_i"] = is_r * df["log_qt_i"]
    if prior:
        for r in ROLES:
            is_r = (df["role"] == r).astype(float)
            for t in terms_for(r):
                X[f"{r}:{t}"] = is_r * df[t]
    if season_fe:
        seasons = seasons or sorted(df["season"].unique())
        for s in seasons[1:]:
            X[f"season_{s}"] = (df["season"] == s).astype(float)
    return X


def prior_columns(X: pd.DataFrame) -> list[str]:
    return [c for c in X.columns if ":" in c and not c.endswith("log_qt_i")]


def fit(y: pd.Series, X: pd.DataFrame, groups: pd.Series | None = None):
    model = sm.OLS(y.astype(float), X.astype(float))
    if groups is None:
        return model.fit()
    return model.fit(cov_type="cluster", cov_kwds={"groups": pd.factorize(groups)[0]})


def oos_r2(y: np.ndarray, pred: np.ndarray) -> float:
    return float(1 - np.sum((y - pred) ** 2) / np.sum((y - y.mean()) ** 2))


def rmse(y: np.ndarray, pred: np.ndarray) -> float:
    return float(np.sqrt(np.mean((y - pred) ** 2)))


def out_of_sample(df: pd.DataFrame, test_season: str, y: str = "fp_total") -> dict:
    """Fit A and B (no season term) on the other seasons; predict the test season."""
    train, test = df[df["season"] != test_season], df[df["season"] == test_season]
    out = {"test_season": test_season, "n_train": len(train), "n_test": len(test)}
    preds = {}
    for name, prior in (("a", False), ("b", True)):
        res = fit(train[y], design(train, prior, False))
        preds[name] = res.predict(design(test, prior, False)).to_numpy()
        out[f"r2_{name}"] = oos_r2(test[y].to_numpy(), preds[name])
        out[f"rmse_{name}"] = rmse(test[y].to_numpy(), preds[name])
    out["r2_gain"] = out["r2_b"] - out["r2_a"]
    out["_y"], out["_pa"], out["_pb"] = test[y].to_numpy(), preds["a"], preds["b"]
    return out


def bootstrap_gain(yv: np.ndarray, pa: np.ndarray, pb: np.ndarray, reps: int, seed: int) -> tuple[float, float]:
    """Percentile 95% interval of R²(B) − R²(A) over resamples of the test rows (models not refitted)."""
    rng = np.random.default_rng(seed)
    n = len(yv)
    gains = np.empty(reps)
    for i in range(reps):
        idx = rng.integers(0, n, n)
        gains[i] = oos_r2(yv[idx], pb[idx]) - oos_r2(yv[idx], pa[idx])
    return float(np.percentile(gains, 2.5)), float(np.percentile(gains, 97.5))


def clustered_mean(values: pd.Series, groups: pd.Series) -> dict:
    """Mean with player-clustered SE: values regressed on a constant (normal approximation)."""
    res = fit(values, pd.DataFrame({"const": np.ones(len(values))}, index=values.index), groups)
    lo, hi = res.conf_int().iloc[0]
    return {"mean": float(res.params.iloc[0]), "se": float(res.bse.iloc[0]), "ci_low": float(lo), "ci_high": float(hi),
            "p_value": float(res.pvalues.iloc[0])}


def bh(pvalues: list[float], alpha: float) -> tuple[np.ndarray, np.ndarray]:
    reject, q, _, _ = multipletests(pvalues, alpha=alpha, method="fdr_bh")
    return q, reject


def config() -> dict:
    cfg = load_config()
    return {
        "seed": int(require(cfg, "project.seed")),
        "test_season": require(cfg, "seasons.test_season"),
        "seasons": list(require(cfg, "seasons.analysis")),
        "forecast_seasons": list(require(cfg, "seasons.forecast_seasons")),
        "alpha": float(require(cfg, "analysis.alpha")),
        "reps": int(require(cfg, "analysis.bootstrap_reps")),
        "min_prior_robust": int(require(cfg, "sample.min_prior_apps_robustness")),
        "min_outcome_apps": int(require(cfg, "outcome.min_outcome_apps")),
    }
