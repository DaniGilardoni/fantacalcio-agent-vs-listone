"""Helpers shared by the analysis scripts: data loading, low-risk filter, intervals and tests.

Every function prints only counts or summary statistics, never data rows.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "common" / "scripts"))

import pandas as pd  # noqa: E402
from scipy.stats import binomtest  # noqa: E402
from statsmodels.stats.proportion import proportion_confint  # noqa: E402

from lib.config import CLEAN_CSV, RESULTS_ANALYSIS  # noqa: E402

TABLES = RESULTS_ANALYSIS / "tables"
FIGURES = RESULTS_ANALYSIS / "figures"

SERVICE_COLUMNS = [
    "PhoneService",
    "MultipleLines",
    "InternetService",
    "OnlineSecurity",
    "OnlineBackup",
    "DeviceProtection",
    "TechSupport",
    "StreamingTV",
    "StreamingMovies",
]


def load_low_risk(cutoff: int) -> pd.DataFrame:
    """Load clean.csv, keep tenure >= cutoff, add a 0/1 `churn` column. Prints row counts and reasons."""
    df = pd.read_csv(CLEAN_CSV)
    print(f"load clean.csv: {len(df)} rows")
    unexpected = set(df["Churn"].unique()) - {"Yes", "No"}
    if unexpected:
        sys.exit(f"Churn has unexpected values {unexpected}; stop and inspect.")
    missing = [c for c in SERVICE_COLUMNS + ["tenure"] if c not in df.columns]
    if missing:
        sys.exit(f"columns missing from clean.csv: {missing}")
    low = df.loc[df["tenure"] >= cutoff].copy()
    print(f"filter tenure >= {cutoff}: rows {len(df)} -> {len(low)} (reason: low-risk definition)")
    low["churn"] = (low["Churn"] == "Yes").astype(int)
    return low.reset_index(drop=True)


def wilson(k: int, n: int, alpha: float = 0.05) -> tuple[float, float]:
    lo, hi = proportion_confint(k, n, alpha=alpha, method="wilson")
    return float(lo), float(hi)


def binom_p(k: int, n: int, p0: float, alternative: str) -> float:
    return float(binomtest(int(k), int(n), p0, alternative=alternative).pvalue)


def rate_row(k: int, n: int, baseline: float, alpha: float) -> dict:
    """n, churned, rate, ratio to baseline and Wilson CI for one cell."""
    rate = k / n if n else float("nan")
    lo, hi = wilson(k, n, alpha) if n else (float("nan"), float("nan"))
    return {
        "n": int(n),
        "churned": int(k),
        "churn_rate": rate,
        "ratio_to_baseline": rate / baseline if baseline else float("nan"),
        "ci_low": lo,
        "ci_high": hi,
    }
