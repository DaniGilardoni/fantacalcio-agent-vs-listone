# My analysis side

My own analysis, written by hand (pandas / statsmodels / scikit-learn), without the agent. It answers the research question in `common/plan.md` and is also the "headline number recomputed without the agent" check required by the brief.

## Method (summary; full reasoning in `common/plan.md`)

1. **Low-risk group:** tenure ≥ 24 months (config). Baseline churn rate with a 95% Wilson interval.
2. **Single services:** each service value on its own against the baseline (context only, not a filter).
3. **Pairs of services:** every pair of values from two service columns; pairs identical to a single or to an earlier pair are dropped.
4. **Minimum cell size:** pairs with n < 30 are kept in the tables with a `small_cell` flag but never tested or reported.
5. **Two tests per pair:** exact binomial test "above baseline", and a logistic regression `churn ~ A + B + A:B` testing whether the pair churns more than its two services predict together (positive interaction).
6. **Multiple comparisons:** Benjamini–Hochberg FDR (α = 0.05) across all tested pairs, per test.
7. **Qualifies** = above baseline and positive interaction, both BH-significant.
8. **Export** to `results/analysis/findings.json` in `common/schema.json` format.

`stats_helpers.py` holds the shared loading, filter, interval and test functions. The pipeline was checked end-to-end on a synthetic dataset with one planted interaction, which it recovered alone.

## Scripts (run in order, from the project root)

```bash
uv run python analysis/10_low_risk_group.py   # low-risk group, baseline, single services
uv run python analysis/20_combinations.py     # pairs, min cell size, tests, correction, CIs
uv run python analysis/30_export.py           # findings.json (validated)

# robustness (plan step 9): same analysis at a 36-month cutoff, written to tables/cutoff_36/
uv run python analysis/10_low_risk_group.py --cutoff 36
uv run python analysis/20_combinations.py --cutoff 36
```

All three read their settings from `common/config.toml` and stop with a clear message while a value they need is still `TODO`. Outputs: `results/analysis/tables/`, `results/analysis/figures/`, `results/analysis/findings.json`.
