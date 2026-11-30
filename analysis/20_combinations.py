"""Step 20: pairs of services inside the low-risk group (plan steps 3-9).

Input:   common/data/derived/clean.csv, tables/10_single_services.csv
Config:  [low_risk] tenure_cutoff_months, [analysis] min_cell_size, alpha, [project] seed
Output:  results/analysis/tables/20_pairs_all.csv       every pair, with status (redundant / duplicate / small_cell / tested)
         results/analysis/tables/20_pairs_tested.csv    tested pairs with both tests, BH-adjusted p-values, `qualifies`
         results/analysis/figures/20_pairs_n_vs_rate.png

For each pair of values from two different service columns:
  - drop it if it selects exactly the customers of one of its singles (not a real combination)
    or exactly the same customers as an earlier pair (duplicate);
  - flag small_cell if n < min_cell_size (never tested, never reported);
  - otherwise run two one-sided tests:
      above baseline     exact binomial test, H1: rate > baseline
      beyond its parts   logistic regression churn ~ A + B + A*B in the low-risk group,
                         Wald test H1: interaction coefficient > 0
  - Benjamini-Hochberg across all tested pairs, separately for each test.
  - qualifies = n >= min_cell_size and q_above < alpha and interaction > 0 and q_interaction < alpha.

Prints counts only, never rows.
Run from the project root:  uv run python analysis/20_combinations.py [--cutoff 36]
"""
from __future__ import annotations

import argparse
import itertools
import sys
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "common" / "scripts"))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import statsmodels.api as sm  # noqa: E402
from statsmodels.stats.multitest import multipletests  # noqa: E402

from lib.config import load_config, require, set_seeds  # noqa: E402
from stats_helpers import FIGURES, SERVICE_COLUMNS, TABLES, binom_p, load_low_risk, rate_row  # noqa: E402


def interaction_test(y: np.ndarray, a: np.ndarray, b: np.ndarray) -> dict:
    """Logistic regression churn ~ a + b + a:b. Returns coefficient, one-sided p and the no-interaction expected rate.

    Not estimable (returns status) if any of the four a x b cells is empty or has only churners / only non-churners.
    """
    cells = {(i, j): y[(a == i) & (b == j)] for i in (0, 1) for j in (0, 1)}
    for key, ys in cells.items():
        if len(ys) == 0:
            return {"interaction_status": f"empty cell a={key[0]},b={key[1]}"}
        if ys.min() == ys.max():
            return {"interaction_status": f"no variation in cell a={key[0]},b={key[1]}"}

    X = np.column_stack([np.ones_like(a), a, b, a * b]).astype(float)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        full = sm.Logit(y, X).fit(disp=0, maxiter=200)
        additive = sm.Logit(y, X[:, :3]).fit(disp=0, maxiter=200)
    coef, p_two = float(full.params[3]), float(full.pvalues[3])
    p_one = p_two / 2 if coef > 0 else 1 - p_two / 2
    expected = float(additive.predict(np.array([[1.0, 1.0, 1.0]]))[0])
    return {
        "interaction_status": "tested",
        "interaction_coef": coef,
        "interaction_odds_ratio": float(np.exp(coef)),
        "p_interaction": p_one,
        "expected_rate_no_interaction": expected,
    }


def main() -> None:
    cfg = load_config()
    set_seeds(int(require(cfg, "project.seed")))
    default_cutoff = int(require(cfg, "low_risk.tenure_cutoff_months"))
    min_cell = int(require(cfg, "analysis.min_cell_size"))
    alpha = float(require(cfg, "analysis.alpha"))
    ap = argparse.ArgumentParser()
    ap.add_argument("--cutoff", type=int, default=default_cutoff, help="override the tenure cutoff (robustness check)")
    cutoff = ap.parse_args().cutoff
    tables = TABLES if cutoff == default_cutoff else TABLES / f"cutoff_{cutoff}"
    figures = FIGURES if cutoff == default_cutoff else FIGURES / f"cutoff_{cutoff}"
    tables.mkdir(parents=True, exist_ok=True)
    figures.mkdir(parents=True, exist_ok=True)

    singles_path = tables / "10_single_services.csv"
    if not singles_path.exists():
        sys.exit(f"{singles_path.relative_to(ROOT)} missing: run 10_low_risk_group.py{'' if cutoff == default_cutoff else f' --cutoff {cutoff}'} first.")
    singles = pd.read_csv(singles_path).set_index("item")

    low = load_low_risk(cutoff)
    y = low["churn"].to_numpy()
    baseline = float(y.mean())
    print(f"baseline churn rate (recomputed): {baseline:.4f}")

    rows, seen = [], {}
    for c1, c2 in itertools.combinations(SERVICE_COLUMNS, 2):
        for v1 in sorted(low[c1].unique()):
            for v2 in sorted(low[c2].unique()):
                a = (low[c1] == v1).to_numpy().astype(int)
                b = (low[c2] == v2).to_numpy().astype(int)
                mask = (a & b).astype(bool)
                item1, item2 = f"{c1}={v1}", f"{c2}={v2}"
                n = int(mask.sum())
                row = {"item_1": item1, "item_2": item2, "combination": f"{item1} & {item2}",
                       **(rate_row(int(y[mask].sum()), n, baseline, alpha) if n else {"n": 0})}
                row["single_1_ratio"] = singles.loc[item1, "ratio_to_baseline"]
                row["single_2_ratio"] = singles.loc[item2, "ratio_to_baseline"]

                if n == 0:
                    row["status"] = "empty"
                elif n == a.sum() or n == b.sum():
                    row["status"] = "redundant (same customers as one single)"
                else:
                    key = np.packbits(mask).tobytes()
                    if key in seen:
                        row["status"] = f"duplicate of {seen[key]}"
                    else:
                        seen[key] = row["combination"]
                        if n < min_cell:
                            row["status"] = "small_cell"
                        else:
                            row["status"] = "eligible"
                            row["p_above"] = binom_p(row["churned"], n, baseline, "greater")
                            row.update(interaction_test(y, a, b))
                row["small_cell"] = bool(0 < n < min_cell)
                rows.append(row)

    pairs = pd.DataFrame(rows)
    for col in ("interaction_status", "p_above"):
        if col not in pairs.columns:
            pairs[col] = np.nan
    counts = pairs["status"].str.split(" ").str[0].value_counts()
    print(f"pairs enumerated: {len(pairs)} | " + ", ".join(f"{k}: {v}" for k, v in counts.items()))

    tested = pairs[(pairs["status"] == "eligible") & (pairs["interaction_status"] == "tested")].copy()
    not_estimable = int(((pairs["status"] == "eligible") & (pairs["interaction_status"] != "tested")).sum())
    print(f"eligible pairs (n >= {min_cell}): {int((pairs['status'] == 'eligible').sum())}; "
          f"interaction not estimable: {not_estimable}; tested with both tests: {len(tested)}")

    if len(tested):
        tested["q_above"] = multipletests(tested["p_above"], alpha=alpha, method="fdr_bh")[1]
        tested["q_interaction"] = multipletests(tested["p_interaction"], alpha=alpha, method="fdr_bh")[1]
        tested["above_baseline"] = tested["q_above"] < alpha
        tested["beyond_parts"] = (tested["interaction_coef"] > 0) & (tested["q_interaction"] < alpha)
        tested["qualifies"] = tested["above_baseline"] & tested["beyond_parts"]
        print(f"BH families: {len(tested)} tests each | above baseline: {int(tested['above_baseline'].sum())} | "
              f"positive interaction: {int(tested['beyond_parts'].sum())} | QUALIFY (both): {int(tested['qualifies'].sum())}")
        pairs = pairs.merge(tested[["combination", "q_above", "q_interaction", "qualifies"]], on="combination", how="left")
    else:
        print("no pair could be tested.")
        tested = tested.assign(q_above=[], q_interaction=[], above_baseline=[], beyond_parts=[], qualifies=[])

    if "qualifies" not in pairs.columns:
        pairs["qualifies"] = False
    pairs["qualifies"] = pairs["qualifies"].fillna(False).astype(bool)
    pairs.to_csv(tables / "20_pairs_all.csv", index=False)
    tested.sort_values("q_interaction").to_csv(tables / "20_pairs_tested.csv", index=False)

    # figure: cell size vs churn rate, all non-redundant pairs
    plot = pairs[pairs["status"].isin(["eligible", "small_cell"])]
    fig, ax = plt.subplots(figsize=(8, 5))
    groups = [
        ("small cell (n < %d, not tested)" % min_cell, plot["status"] == "small_cell", "#dc6803"),
        ("tested", (plot["status"] == "eligible") & ~plot["qualifies"], "#2563eb"),
        ("qualifies", plot["qualifies"], "#15803d"),
    ]
    for label, sel, color in groups:
        ax.scatter(plot.loc[sel, "n"], plot.loc[sel, "churn_rate"], s=18, alpha=0.75, label=label, color=color)
    ax.axhline(baseline, ls="--", color="grey", lw=1, label=f"baseline {baseline:.3f}")
    ax.axvline(min_cell, ls=":", color="#dc6803", lw=1)
    ax.set_xscale("log")
    ax.set_xlabel("customers in pair (n, log scale)")
    ax.set_ylabel("churn rate")
    ax.set_title(f"Service pairs, low-risk group (tenure ≥ {cutoff} months)")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(figures / "20_pairs_n_vs_rate.png", dpi=150)
    print(f"wrote {tables.relative_to(ROOT)}/20_pairs_all.csv, 20_pairs_tested.csv and {figures.relative_to(ROOT)}/20_pairs_n_vs_rate.png")


if __name__ == "__main__":
    main()
