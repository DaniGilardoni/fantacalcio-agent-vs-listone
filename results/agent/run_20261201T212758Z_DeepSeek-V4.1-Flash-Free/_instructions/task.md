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

## Output schema

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "fanta-project/findings.schema.json",
  "title": "Fantacalcio auction findings",
  "description": "Results of the H1/H2 analysis of initial prices.",
  "type": "object",
  "additionalProperties": false,
  "required": [
    "side",
    "run_id",
    "model",
    "n_rows",
    "n_players",
    "h1_main",
    "h1_by_season",
    "h1_in_sample",
    "h2_cells",
    "h2_cells_by_season",
    "answer",
    "choices_made"
  ],
  "properties": {
    "side": {
      "enum": [
        "agent",
        "analysis"
      ]
    },
    "run_id": {
      "type": "string",
      "minLength": 1
    },
    "model": {
      "type": [
        "string",
        "null"
      ],
      "description": "Exact model name; null if no model produced the analysis."
    },
    "n_rows": {
      "type": "integer",
      "minimum": 0
    },
    "n_players": {
      "type": "integer",
      "minimum": 0
    },
    "h1_main": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "test_season",
        "r2_a",
        "r2_b",
        "r2_gain",
        "rmse_a",
        "rmse_b",
        "gain_ci_low",
        "gain_ci_high"
      ],
      "properties": {
        "test_season": {
          "type": "string",
          "pattern": "^20[0-9]{2}_[0-9]{2}$"
        },
        "r2_a": {
          "type": "number"
        },
        "r2_b": {
          "type": "number"
        },
        "r2_gain": {
          "type": "number"
        },
        "rmse_a": {
          "type": [
            "number",
            "null"
          ]
        },
        "rmse_b": {
          "type": [
            "number",
            "null"
          ]
        },
        "gain_ci_low": {
          "type": [
            "number",
            "null"
          ]
        },
        "gain_ci_high": {
          "type": [
            "number",
            "null"
          ]
        }
      }
    },
    "h1_by_season": {
      "type": "array",
      "items": {
        "type": "object",
        "additionalProperties": false,
        "required": [
          "test_season",
          "r2_a",
          "r2_b",
          "r2_gain",
          "rmse_a",
          "rmse_b"
        ],
        "properties": {
          "test_season": {
            "type": "string",
            "pattern": "^20[0-9]{2}_[0-9]{2}$"
          },
          "r2_a": {
            "type": "number"
          },
          "r2_b": {
            "type": "number"
          },
          "r2_gain": {
            "type": "number"
          },
          "rmse_a": {
            "type": [
              "number",
              "null"
            ]
          },
          "rmse_b": {
            "type": [
              "number",
              "null"
            ]
          }
        }
      }
    },
    "h1_in_sample": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "joint_wald_p",
        "coefficients"
      ],
      "properties": {
        "joint_wald_p": {
          "type": [
            "number",
            "null"
          ]
        },
        "coefficients": {
          "type": "array",
          "items": {
            "type": "object",
            "additionalProperties": false,
            "required": [
              "role",
              "term",
              "estimate",
              "se",
              "p_value"
            ],
            "properties": {
              "role": {
                "enum": [
                  "P",
                  "D",
                  "C",
                  "A"
                ]
              },
              "term": {
                "enum": [
                  "fm_prev",
                  "pv_prev",
                  "openplay_rate_prev",
                  "pen_share_prev",
                  "gs_rate_prev",
                  "pen_saved_prev"
                ]
              },
              "estimate": {
                "type": "number"
              },
              "se": {
                "type": [
                  "number",
                  "null"
                ]
              },
              "p_value": {
                "type": [
                  "number",
                  "null"
                ]
              }
            }
          }
        }
      }
    },
    "h2_cells": {
      "type": "array",
      "items": {
        "type": "object",
        "additionalProperties": false,
        "required": [
          "role",
          "price_tier",
          "n",
          "mean_residual",
          "ci_low",
          "ci_high",
          "p_value",
          "q_value",
          "significant",
          "points_per_credit"
        ],
        "properties": {
          "role": {
            "enum": [
              "P",
              "D",
              "C",
              "A"
            ]
          },
          "price_tier": {
            "enum": [
              "low",
              "mid",
              "high"
            ]
          },
          "n": {
            "type": "integer",
            "minimum": 0
          },
          "mean_residual": {
            "type": "number"
          },
          "ci_low": {
            "type": [
              "number",
              "null"
            ]
          },
          "ci_high": {
            "type": [
              "number",
              "null"
            ]
          },
          "p_value": {
            "type": [
              "number",
              "null"
            ]
          },
          "q_value": {
            "type": [
              "number",
              "null"
            ]
          },
          "significant": {
            "type": "boolean"
          },
          "points_per_credit": {
            "type": [
              "number",
              "null"
            ]
          }
        }
      }
    },
    "answer": {
      "type": "string"
    },
    "choices_made": {
      "type": "array",
      "items": {
        "type": "string"
      }
    },
    "h2_cells_by_season": {
      "type": "array",
      "description": "Mean A_season residual of each role x price_tier cell within each season.",
      "items": {
        "type": "object",
        "additionalProperties": false,
        "required": [
          "season",
          "role",
          "price_tier",
          "n",
          "mean_residual"
        ],
        "properties": {
          "season": {
            "type": "string",
            "pattern": "^20[0-9]{2}_[0-9]{2}$"
          },
          "role": {
            "enum": [
              "P",
              "D",
              "C",
              "A"
            ]
          },
          "price_tier": {
            "enum": [
              "low",
              "mid",
              "high"
            ]
          },
          "n": {
            "type": "integer",
            "minimum": 0
          },
          "mean_residual": {
            "type": "number"
          }
        }
      }
    }
  }
}
```
