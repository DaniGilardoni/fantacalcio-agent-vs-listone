# Auction task: season {{SEASON}}

## The situation

It is August, just before the Serie A season {{SEASON}}. A Fantacalcio manager will buy a squad at the auction:

- budget **500 credits**;
- exactly **3 goalkeepers, 8 defenders, 8 midfielders, 6 forwards** (25 players);
- every player costs his listone price `qt_i`.

The manager wants the squad that will score the most **season fantasy points** (`fp_total`) in {{SEASON}}.

## Your job

**Value every player on the listone:** predict how many season fantasy points (`fp_total`) each player in `data/auction.csv` will score in {{SEASON}}.

- Read `data/README.md` first.
- Learn from `data/history.csv` (past seasons, with what happened). The {{SEASON}} outcomes are not available to you, anywhere.
- Use any method you think is best. Explain it in `method`.
- You do **not** build the squad: the manager's own code will buy the best legal squad your predictions allow, paying each player's `qt_i`. Only your predictions matter.
- Predict for **every** row of `data/auction.csv`, once each, using its `player_key`.

## What to deliver

1. Your code and every table you make, in `workspace/`, scripts numbered in the order they run.
2. `workspace/valuation.json`, following exactly the schema below, with `"season": "{{SEASON}}"`.
3. In `method`, a short description of how you made the predictions.
4. In `choices_made`, every analysis choice you made.

## Output schema

```json
{{SCHEMA}}
```
