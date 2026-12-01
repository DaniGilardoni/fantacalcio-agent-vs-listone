"""Build and validate workspace/valuation.json from workspace/predictions.csv."""
import json
import pandas as pd
import jsonschema

SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "$id": "fanta-project/valuation.schema.json",
    "title": "Fantacalcio auction valuation",
    "description": "Predicted season fantasy points for every player on the listone of one season.",
    "type": "object",
    "additionalProperties": False,
    "required": ["run_id", "model", "season", "predictions", "method", "choices_made"],
    "properties": {
        "run_id": {"type": "string", "minLength": 1},
        "model": {"type": ["string", "null"]},
        "season": {"type": "string", "pattern": "^20[0-9]{2}_[0-9]{2}$"},
        "predictions": {
            "type": "array",
            "minItems": 1,
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["player_key", "predicted_fp"],
                "properties": {
                    "player_key": {"type": "string", "pattern": "^P[0-9]{4}$"},
                    "predicted_fp": {"type": "number"},
                },
            },
        },
        "method": {"type": "string", "minLength": 1},
        "choices_made": {"type": "array", "items": {"type": "string"}},
    },
}

pred = pd.read_csv("workspace/predictions.csv")
assert len(pred) == 349, len(pred)
assert pred["player_key"].is_unique
assert pred["predicted_fp"].notna().all()
assert pred["player_key"].str.match(r"^P[0-9]{4}$").all()

predictions = [
    {"player_key": str(k), "predicted_fp": round(float(v), 2)}
    for k, v in zip(pred["player_key"], pred["predicted_fp"])
]

method = (
    "Per-role, recency-weighted ridge blend. For each Classic role (P, D, C, A) I fit "
    "(a) a Ridge regression directly on season fp_total and (b) a two-stage model that "
    "predicts games with a vote (pv) and fantamedia (fm) separately and multiplies them; "
    "the final prediction is the 50/50 average of the two. Predictors are pre-season only: "
    "auction price (qt_i/log_qt_i) and price tier, previous-season games and fantamedia and "
    "derived goal, assist, goals-conceded and penalty rates, plus the same player's outcomes "
    "in seasons s-2..s-4 (lags) and recency-weighted averages of pv/fm/fp. Training uses "
    "history.csv 2020_21..2023_24 with a 1.5-season half-life so recent seasons dominate; "
    "2024_25 outcomes are not available and were not used. Features, alphas and the "
    "half-life were chosen by expanding-window season validation (train on earlier seasons, "
    "predict the next), judged on fp_total RMSE/MAE/Spearman and on the realized fp_total of "
    "the optimal legal 500-credit squad. Final recipe: workspace/08_final_model.py; "
    "validation: workspace/final_cv.csv."
)

choices_made = [
    "Prediction target is season fp_total (= fm * pv), the quantity the squad objective sums.",
    "Fitted only on history.csv seasons 2020_21..2023_24; auction.csv has no outcomes and was never used as a target.",
    "Trained separate models per Classic role (P, D, C, A) because scoring and playing-time dynamics differ by role.",
    "Used pre-season features only: qt_i/log_qt_i, price_tier, pv_prev, fm_prev, derived fp_prev, goal/assist/goals-conceded/penalty rates, and multi-season lags.",
    "Multi-season lags come from the same player_key at target season minus 2, 3 and 4, plus recency-weighted pv/fm/fp averages; only strictly earlier seasons are used, so there is no leakage.",
    "Missing goalkeeper-only columns (gs_rate_prev, pen_saved_prev) were filled with 0 for outfielders and missing outfield rate columns with 0 for goalkeepers; missing lags were filled with 0 and has_lag flags added.",
    "Direct model: per-role Ridge (alpha=1) on the core feature set, predicting fp_total.",
    "Two-stage model: per-role Ridge (alpha=30) predicts pv, clipped to [0, 38]; a second per-role Ridge (alpha=30) predicts fm on rows with pv>0, clipped to [2, 10]; fp = pv * fm.",
    "Final prediction is the equal-weight 50/50 average of the direct and two-stage predictions, clipped at 0.",
    "Training rows are recency-weighted with a half-life of 1.5 seasons, weight = 0.5 ** ((target_season - row_season) / 1.5), so 2023_24 counts most for 2024_25.",
    "Model/feature/alpha/half-life choices were compared by expanding-window validation (train on earlier seasons, predict 2021_22, 2022_23, 2023_24) plus leave-one-season-out robustness, scoring candidates by fp_total RMSE/MAE/Spearman and by the realized fp_total of the optimal 500-credit squad (scripts 03-07).",
    "Validation squad simulation uses exactly budget 500 and quotas P=3, D=8, C=8, A=6, solved with scipy.optimize.milp; it is used only for model comparison, not for the deliverable.",
    "Random seed fixed at 42 for stochastic comparison models (RandomForest/HistGradientBoosting); the final ridge blend is deterministic.",
    "Predictions are produced once for every one of the 349 auction rows, keyed by player_key; no names or clubs were used because they are not in the data.",
    "No causal claims: these are associational forecasts learned from past seasons.",
]

doc = {
    "run_id": "fantacalcio-2024_25-ridge-blend-v1",
    "model": "opencode/deepseek-v4.1-flash-free",
    "season": "2024_25",
    "predictions": predictions,
    "method": method,
    "choices_made": choices_made,
}

with open("workspace/valuation.schema.json", "w") as f:
    json.dump(SCHEMA, f, indent=2)

jsonschema.validate(instance=doc, schema=SCHEMA)

with open("workspace/valuation.json", "w") as f:
    json.dump(doc, f, indent=2)

print("valuation.json written and validated against the task schema.")
print("predictions:", len(doc["predictions"]))
print("season:", doc["season"], "| run_id:", doc["run_id"], "| model:", doc["model"])
