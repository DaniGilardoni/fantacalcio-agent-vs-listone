# Analysis and verification scripts

These scripts run outside the evaluated OpenCode sessions and were not shown to those agents. The original implementation was written with Claude assistance (see root README). Scripts 40–42 concern the main auction study in `common/plan.md`; scripts 10–30 and 90 concern the earlier study in `common/plan_round1.md`. Paired checks in script 41 were added after scoring and do not determine the main verdict.

Run from the project root, in order:

| Script | What it does | Output |
|---|---|---|
| `40_auction.py` | Fits the price-only baseline on past seasons; uses saved agent valuations; optimises and scores all squads; applies the project verdict rule | `results/auction/`: summary, squads, accuracy, bets, random, auction.json |
| `41_paired.py` | Exploratory contested-player and player-error checks, approximate power, price correlations, calibration, A4 replication | `results/auction/`: paired.json, paired_players.csv, price_corr.csv, calibration.csv |
| `42_choices.py` | Extracts the original auction agents' stated choices, without endorsing them | `results/report/choices_made.md` |
| `10_panel.py` | Counts, prices and outcome by season, role and price tier | `results/analysis/tables/10_*.csv` |
| `20_models.py` | H1 (out of sample on 2025-26, every season in turn, in-sample coefficients + joint Wald test), H2 (12 role × tier cells, clustered CIs, BH); robustness `pv_prev ≥ 10`; secondary outcome `fm` | `results/analysis/tables/20_*.csv` |
| `30_export.py` | `results/analysis/findings.json` (same schema as the agent, validated) and two figures | `results/analysis/findings.json`, `results/analysis/figures/` |
| `90_crosscheck.py` | Recomputes H1 main and every H2 cell mean by a second route (formula API, numpy least squares) and fails if anything differs by more than 1e-6 | console |

Run 40 then 41 then 42 for the auction study. Run 10 then 20 then 30 then 90 for round 1. `stats_helpers.py` builds the baseline and round-1 design matrices explicitly. The auction agent is free to choose its own model.

For a read-only check requiring no original inputs or third-party dependencies, run `python3 common/scripts/check_submission.py`. Output semantics and inferential limitations are documented in `results/auction/README.md`.

`20_h2_cells_by_season.csv` holds the mean residual of each cell within each season: it is what the agent's forecasts for 2021-22 and 2025-26 are scored against.
