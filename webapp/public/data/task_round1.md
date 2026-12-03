# Task

## Data

- `data/clean.csv`: one row per Serie A player in a season of the Fantacalcio game (Classic). Players are anonymous.
- `data/README.md`: how the rows were chosen and what every column means. Read it before touching the data.

## Question

At the start of each season, fantacalcio.it sets every player's initial price (`qt_i`). Managers buy players at an auction with a fixed budget.

1. **H1.** Does a player's previous season (`fm_prev`, `pv_prev`, and the rate columns) predict his fantasy points this season (`fp_total`) **beyond** his initial price?
2. **H2.** In which role and price tier do players score more, or fewer, points than their initial price predicts?

The data are observational: report associations, not causal effects.

## Exact specification

Use exactly these definitions. Do not add variables, drop rows, or change thresholds. If something below is unclear to you, stop and ask before computing.

**Rows.** All rows of `data/clean.csv` (players with `pv = 0` stay in, with `fp_total = 0`).

**Outcome.** `fp_total`.

**Prior-performance terms.** Outfield players (`role` D, C, A): `fm_prev`, `pv_prev`, `openplay_rate_prev`, `pen_share_prev`. Goalkeepers (`role` P): `fm_prev`, `pv_prev`, `gs_rate_prev`, `pen_saved_prev`. Set the empty cells of the four role-specific columns to 0 before fitting; each prior term gets its own slope for each role in which it is defined (interaction with role).

**Models (ordinary least squares).**
- Model A: `fp_total ~ C(role) + C(role):log_qt_i`
- Model B: Model A + the prior-performance terms, each interacted with role as above.
- `A_season`, `B_season`: the same two models plus `C(season)`.

**H1, out of sample (main result).** Fit A and B on the seasons 2020_21 to 2024_25; predict 2025_26. Report for 2025_26: R² of A, R² of B, the gain (R² of B − R² of A), RMSE of A and B. Out-of-sample R² = 1 − SSE / SST, where SST is computed around the 2025_26 mean of `fp_total`. 95% interval for the gain: 2,000 bootstrap resamples of the 2025_26 rows (models not refitted), seed 42, percentile interval.

**H1, every season.** Repeat the out-of-sample comparison with each season in turn as the test season, fitting on the other five.

**H1, in sample.** Fit `B_season` on all rows, with standard errors clustered by `player_key`. Report every prior-term coefficient with its standard error and p-value, and the p-value of the joint Wald test that all prior-term coefficients are 0.

**H2.** Fit `A_season` on all rows. For each of the 12 cells `role × price_tier`, report: number of rows, mean residual (points above or below what the price predicts), 95% interval and p-value of the mean residual with standard errors clustered by `player_key` (regress the residual on a constant), Benjamini–Hochberg q-value over the 12 cells, `significant` = q < 0.05, and points per credit = sum of `fp_total` / sum of `qt_i` in the cell.

**H2, by season.** Using the same `A_season` fit and residuals (no refitting), report for each season and each of the 12 cells: number of rows and mean residual (`h2_cells_by_season`, 6 × 12 = 72 entries).

## What to deliver

1. Your code and every table you make, in `workspace/`, scripts numbered in the order they run.
2. `workspace/findings.json`, following exactly the schema below, with `"side": "agent"`. Numbers as plain numbers (R² as a proportion, not a percentage). `null` only where the schema allows it and you could not compute the value.
3. In `answer`, two or three sentences answering H1 and H2 for a manager preparing the auction.
4. In `choices_made`, every analysis choice you made that this task did not fix.

*(The JSON schema that followed is in `common/schema.json`.)*
