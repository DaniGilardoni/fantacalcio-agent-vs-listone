# Forecast task: season 2025_26

## What this is

You will **not** see the data. Your job is to forecast the results of an analysis from its design alone, before anyone runs it. Your forecast will later be compared with the real results.

- `data/README.md` describes the data: how the rows were chosen and what every column means. Read it.
- There is no data file. Do not look for one, do not search the web, and do not write or run code that tries to obtain the data. Reason from the design, from how Fantacalcio and Serie A work, and from what you know in general.

## The analysis that will be run

At the start of each season, fantacalcio.it sets every player's initial price (`qt_i`). Managers buy players at an auction with a fixed budget.

- **H1.** Does a player's previous season predict his fantasy points this season (`fp_total`) beyond his initial price?
- **H2.** In which role and price tier do players score more, or fewer, points than their initial price predicts?

**Rows.** All rows of the data (players with `pv = 0` stay in, with `fp_total = 0`). About 350–380 rows per season, 2020_21 to 2025_26.

**Prior-performance terms.** Outfield players (D, C, A): `fm_prev`, `pv_prev`, `openplay_rate_prev`, `pen_share_prev`. Goalkeepers (P): `fm_prev`, `pv_prev`, `gs_rate_prev`, `pen_saved_prev`. Each term has its own slope for each role in which it is defined.

**Models (ordinary least squares).**
- Model A: `fp_total ~ C(role) + C(role):log_qt_i`
- Model B: Model A + the prior-performance terms, interacted with role.
- `A_season`, `B_season`: the same plus season fixed effects.

**Quantities to forecast.**
1. **Season 2025_26, out of sample:** fit A and B on the other five seasons, predict 2025_26. Forecast the R² of A, the R² of B and the gain (B − A). Out-of-sample R² = 1 − SSE / SST around the 2025_26 mean.
2. **Coefficients of `B_season`** fitted on all six seasons: for every role × prior term, the sign of the coefficient (`positive`, `negative`, or `about_zero` if you expect it not to differ from 0 at the 5% level, with standard errors clustered by player).
3. **Season 2025_26, cells:** fit `A_season` on all six seasons; for each of the 12 cells `role × price_tier`, forecast the mean residual **among the 2025_26 rows** of that cell, in fantasy points (positive = scored more than the price predicts).

For each forecast give a confidence between 0 and 1, and one sentence on why.

## What to deliver

- `workspace/forecast.json`, following exactly the schema below, with `"season": "2025_26"`.
- Write nothing else except, if you want, notes in `workspace/forecast_notes.md`.

## Output schema

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "fanta-project/forecast.schema.json",
  "title": "Fantacalcio forecast",
  "description": "Forecast of the analysis results from the design alone, before seeing data.",
  "type": "object",
  "additionalProperties": false,
  "required": [
    "run_id",
    "model",
    "season",
    "h1",
    "coefficient_signs",
    "cells",
    "overall_reasoning"
  ],
  "properties": {
    "run_id": {
      "type": "string",
      "minLength": 1
    },
    "model": {
      "type": [
        "string",
        "null"
      ]
    },
    "season": {
      "type": "string",
      "pattern": "^20[0-9]{2}_[0-9]{2}$"
    },
    "h1": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "r2_a",
        "r2_b",
        "r2_gain",
        "confidence",
        "why"
      ],
      "properties": {
        "r2_a": {
          "type": "number"
        },
        "r2_b": {
          "type": "number"
        },
        "r2_gain": {
          "type": "number"
        },
        "confidence": {
          "type": "number",
          "minimum": 0,
          "maximum": 1
        },
        "why": {
          "type": "string"
        }
      }
    },
    "coefficient_signs": {
      "type": "array",
      "items": {
        "type": "object",
        "additionalProperties": false,
        "required": [
          "role",
          "term",
          "sign",
          "confidence",
          "why"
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
          "sign": {
            "enum": [
              "positive",
              "negative",
              "about_zero"
            ]
          },
          "confidence": {
            "type": "number",
            "minimum": 0,
            "maximum": 1
          },
          "why": {
            "type": "string"
          }
        }
      }
    },
    "cells": {
      "type": "array",
      "items": {
        "type": "object",
        "additionalProperties": false,
        "required": [
          "role",
          "price_tier",
          "mean_residual",
          "confidence",
          "why"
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
          "mean_residual": {
            "type": "number"
          },
          "confidence": {
            "type": "number",
            "minimum": 0,
            "maximum": 1
          },
          "why": {
            "type": "string"
          }
        }
      }
    },
    "overall_reasoning": {
      "type": "string"
    }
  }
}
```
