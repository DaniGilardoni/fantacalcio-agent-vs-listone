import json
import math
import numpy as np
import pandas as pd
import jsonschema

auc = pd.read_csv("data/auction.csv")
pred_df = pd.read_csv("workspace/predictions.csv")
with open("workspace/valuation.json") as f:
    doc = json.load(f)

schema = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "$id": "fanta-project/valuation.schema.json",
    "title": "Fantacalcio auction valuation",
    "type": "object",
    "additionalProperties": False,
    "required": ["run_id", "model", "season", "predictions", "method", "choices_made"],
    "properties": {
        "run_id": {"type": "string", "minLength": 1},
        "model": {"type": ["string", "null"]},
        "season": {"type": "string", "pattern": "^20[0-9]{2}_[0-9]{2}$"},
        "predictions": {
            "type": "array", "minItems": 1,
            "items": {
                "type": "object", "additionalProperties": False,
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
jsonschema.validate(doc, schema)

preds = doc["predictions"]
keys = [p["player_key"] for p in preds]
vals = np.array([p["predicted_fp"] for p in preds], dtype=float)

checks = {
    "season is 2025_26": doc["season"] == "2025_26",
    "one row per auction player": len(preds) == len(auc) == 362,
    "player keys unique": len(set(keys)) == len(keys),
    "player keys match auction exactly": set(keys) == set(auc["player_key"]),
    "no NaN/inf predictions": bool(np.all(np.isfinite(vals))),
    "no negative predictions": bool(np.all(vals >= 0)),
    "predictions.csv same keys": set(pred_df["player_key"]) == set(keys),
    "predictions.csv values match json": bool(
        np.allclose(pred_df.sort_values("player_key")["predicted_fp"].to_numpy(),
                    np.array([p["predicted_fp"] for p in sorted(preds, key=lambda x: x["player_key"])]))),
    "method non-empty": len(doc["method"]) > 50,
    "choices list non-empty": len(doc["choices_made"]) > 0,
}
for k, v in checks.items():
    print(("PASS " if v else "FAIL ") + k)

print("\nprediction count:", len(preds))
print("predicted_fp: min %.2f  median %.2f  mean %.2f  max %.2f" % (
    vals.min(), np.median(vals), vals.mean(), vals.max()))
print("model:", doc["model"])
print("run_id:", doc["run_id"])
