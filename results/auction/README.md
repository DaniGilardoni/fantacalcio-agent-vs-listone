# Auction evidence: file and field guide

Read the [main report](../report/why_different.md) for interpretation and [the plan](../../common/plan.md) for the original design and dated amendments. The [machine-readable submission index](../submission.json) records exact headline values and full run paths. All files are UTF-8; CSVs have headers and JSON objects use descriptive keys. Repository paths inside code spans are relative to the project root.

## Units, scope and signs

- `season` uses `YYYY_YY`. P/D/C/A mean goalkeeper/defender/midfielder/forward.
- A squad has 25 distinct eligible players (3/8/8/6) and costs at most 500 credits at `qt_i`, the listone initial price.
- `real_fp` and `real_points` are realised fantasy points; `valuation` and `predicted_points` are predictions. The score sums **all 25 players**, not a weekly starting eleven. It is a squad-value proxy, not a simulated league result.
- `agent` is the first collected run of each season and is scored in the verdict. `agent_rerun` is A4, a same-season replication reported separately. Never add it to the three-season main total.
- `listone` is a fitted baseline, `fp_total ~ role + role × log(qt_i)`, trained on earlier seasons. It is not a literal price ranking. `hindsight` uses known outcomes and is an unattainable prospective upper bound.
- Positive squad gaps favour the agent. Player-error `mean_d = mean(|agent − actual| − |listone − actual|)` has the opposite sign: negative favours the agent. The report reverses its sign when presenting an improvement.
- Rounded prose and charts may not subtract exactly. Compute differences from full-precision values; round only at display time.
- `player_key` is an anonymised stable key. These files contain player-level evidence as well as aggregates; they are not all aggregate-only.

**Timing limits:** the final forecasts never see the predicted season. Two caveats: the player list is not a list dated in August, and A4's own model selection validated older seasons on models trained with later ones (main report, sections 8–9).

## Files and producers

| File | Row/object meaning | Important fields | Producer |
|---|---|---|---|
| [summary.csv](summary.csv) | One squad per season and strategy/run | `cost`, `predicted_points`, `real_points`, `random_percentile`, `pct_of_hindsight` | `analysis/40_auction.py` |
| [squads.csv](squads.csv) | One selected player per squad | `run_id`, `player_key`, `role`, `qt_i`, `valuation`, `real_fp` | 40 |
| [accuracy.csv](accuracy.csv) | One strategy/run's predictions over the eligible player pool | `players`, `mae`, `corr` (Pearson correlation with outcomes) | 40 |
| [bets.csv](bets.csv) | Agent versus baseline selections, including A4 | Shared count; each side's exclusive player count, points and cost | 40 |
| [random.csv](random.csv) | Summary of 1,000 random legal squads per season | `mean`, `sd`, `p5`, `p50`, `p95`, `max` | 40 |
| [auction.json](auction.json) | Main verdict plus copies of summary/random records | `verdict.result`, `total_gap`, `typical_random_diff_total`, `seasons` | 40 |
| [paired_players.csv](paired_players.csv) | Paired absolute-error summaries by season and pooled | `mean_d`, `t_p`, `wilcoxon_p`, `share_agent_closer` | `analysis/41_paired.py` |
| [paired.json](paired.json) | Exploratory inference, calibration context, power and replication | See below | 41 |
| [price_corr.csv](price_corr.csv) | Twelve scored season × role cells | Agent/price and baseline/price correlations | 41 |
| [calibration.csv](calibration.csv) | Predicted and realised totals for the **eligible pool**, not the entire league | `agent_minus_real_pct`, `listone_minus_real_pct` | 41 |

`random_percentile` is the percentage of the 1,000 sampled squads scoring strictly below the selected squad. A value of 100 does not establish superiority to all possible random squads. `pct_of_hindsight` is 100 × realised points / the hindsight optimum.

## How to read paired.json

| Key | Meaning | Interpretation limits |
|---|---|---|
| `squad_total`, `squad_per_season` | Randomly reassign contested player-seasons within season and role; bootstrap separately within each side | Exploratory exchangeability assumption; random splits can violate budget; repeated-player and team dependence not preserved |
| `squad_per_role_exploratory` | The same check per role | Roles inspected after results; four comparisons; not a confirmed midfield strategy |
| `player_pooled.mean_d` | Average paired absolute-error difference, agent minus baseline | Observation-weighted over 1,068 player-seasons |
| `player_pooled.cluster_boot_ci95_mean_d` | 95% interval resampling 594 players with all their seasons | Primary player-level uncertainty summary; does not capture shared team/season shocks |
| `player_pooled.t_p`, `wilcoxon_p` | Tests treating player-season differences as independent | Not cluster-adjusted; do not describe them as the bootstrap's p-values |
| `power.mde_total` | Approximate three-season detectable total gap at two-sided 5%, 80% power | Conditional normal approximation using exploratory permutation SD, not a hard detection boundary |
| `power.mde_per_season` | **Standalone one-season** detectable gap using average one-season SD | Not `mde_total / 3`; three-season average is about 493, while this field is about 852 |
| `power.seasons_needed_for_observed` | Illustration assuming the observed annual gap is the true stable effect | Independent, similarly variable seasons assumed; not a validated recommendation |
| `replication.<run_id>` | A4 versus A3; `real_points`, `mae`, correlation, overlap | Only one same-season pair; cannot estimate general run-to-run variability |

The 74 contested observations in the main check are **player-seasons** (37 per side), not necessarily 74 distinct people. The project draw threshold is a mean absolute difference between random-squad totals, not a conventional significance cutoff.

## Verification without new experiments

From the repository root:

```bash
python3 common/scripts/check_submission.py
```

This checks committed artifacts and recomputes headline arithmetic from saved squad rows. Full model reproduction additionally requires the ignored input dataset and Python dependencies; see the root README. Original run transcripts and scripts are retained in `results/agent/`; their instructions and claims are evidence, not current reviewer instructions.
