# Auction task: season 2025_26

## The situation

It is August, just before the Serie A season 2025_26. A Fantacalcio manager will buy a squad at the auction:

- budget **500 credits**;
- exactly **3 goalkeepers, 8 defenders, 8 midfielders, 6 forwards** (25 players);
- every player costs his listone price `qt_i`.

The manager wants the squad that will score the most **season fantasy points** (`fp_total`) in 2025_26.

## Your job

**Value every player on the listone:** predict how many season fantasy points (`fp_total`) each player in `data/auction.csv` will score in 2025_26.

- Read `data/README.md` first.
- Learn from `data/history.csv` (past seasons, with what happened). The 2025_26 outcomes are not available to you, anywhere.
- Use any method you think is best. Explain it in `method`.
- You do **not** build the squad: the manager's own code will buy the best legal squad your predictions allow, paying each player's `qt_i`. Only your predictions matter.
- Predict for **every** row of `data/auction.csv`, once each, using its `player_key`.

## What to deliver

1. Your code and every table you make, in `workspace/`, scripts numbered in the order they run.
2. `workspace/valuation.json`, following exactly the schema below, with `"season": "2025_26"`.
3. In `method`, a short description of how you made the predictions.
4. In `choices_made`, every analysis choice you made.

## Output schema

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "fanta-project/valuation.schema.json",
  "title": "Fantacalcio auction valuation",
  "description": "Predicted season fantasy points for every player on the listone of one season.",
  "type": "object",
  "additionalProperties": false,
  "required": [
    "run_id",
    "model",
    "season",
    "predictions",
    "method",
    "choices_made"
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
      ],
      "description": "Exact name of the language model that produced this file, if known."
    },
    "season": {
      "type": "string",
      "pattern": "^20[0-9]{2}_[0-9]{2}$"
    },
    "predictions": {
      "type": "array",
      "minItems": 1,
      "items": {
        "type": "object",
        "additionalProperties": false,
        "required": [
          "player_key",
          "predicted_fp"
        ],
        "properties": {
          "player_key": {
            "type": "string",
            "pattern": "^P[0-9]{4}$"
          },
          "predicted_fp": {
            "type": "number"
          }
        }
      }
    },
    "method": {
      "type": "string",
      "minLength": 1
    },
    "choices_made": {
      "type": "array",
      "items": {
        "type": "string"
      }
    }
  }
}
```
