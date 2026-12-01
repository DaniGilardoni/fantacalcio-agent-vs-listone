# My analysis

Written without the agent and never shown to it. Implements `common/plan.md` ("Test") exactly; every threshold comes from `common/config.toml`.

Run from the project root, in order:

| Script | What it does | Output |
|---|---|---|
| `10_panel.py` | Counts, prices and outcome by season, role and price tier | `results/analysis/tables/10_*.csv` |
| `20_models.py` | H1 (out of sample on 2025-26, every season in turn, in-sample coefficients + joint Wald test), H2 (12 role × tier cells, clustered CIs, BH); robustness `pv_prev ≥ 10`; secondary outcome `fm` | `results/analysis/tables/20_*.csv` |
| `30_export.py` | `results/analysis/findings.json` (same schema as the agent, validated) and two figures | `results/analysis/findings.json`, `results/analysis/figures/` |
| `90_crosscheck.py` | Recomputes H1 main and every H2 cell mean by a second route (formula API, numpy least squares) and fails if anything differs by more than 1e-6 | console |

`stats_helpers.py` builds every design matrix column by column, so the models match the agent's task word for word.

`20_h2_cells_by_season.csv` holds the mean residual of each cell within each season: it is what the agent's forecasts for 2021-22 and 2025-26 are scored against.
