"""05_validate.py

Validate workspace/findings.json against the schema embedded in task.md.
Exits non-zero if validation fails.
"""
import os
import json
import jsonschema

HERE = os.path.dirname(os.path.abspath(__file__))

schema = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "$id": "churn-project/findings.schema.json",
    "title": "Churn diagnosis findings",
    "description": "Findings of a churn analysis.",
    "type": "object",
    "additionalProperties": False,
    "required": [
        "side", "run_id", "model", "low_risk_definition",
        "baseline_churn_rate", "n_low_risk", "findings", "choices_made",
    ],
    "properties": {
        "side": {"enum": ["agent", "analysis"]},
        "run_id": {"type": "string", "minLength": 1},
        "model": {"type": ["string", "null"]},
        "low_risk_definition": {"type": "string"},
        "baseline_churn_rate": {"type": "number", "minimum": 0, "maximum": 1},
        "n_low_risk": {"type": "integer", "minimum": 0},
        "findings": {"type": "array", "items": {"$ref": "#/$defs/finding"}},
        "choices_made": {"type": "array", "items": {"type": "string"}},
    },
    "$defs": {
        "finding": {
            "type": "object",
            "additionalProperties": False,
            "required": [
                "combination", "n", "churn_rate", "ratio_to_baseline",
                "ci_low", "ci_high", "p_value", "claimed_significant", "notes",
            ],
            "properties": {
                "combination": {
                    "type": "array", "minItems": 1,
                    "items": {"type": "string", "pattern": "^[^=]+=[^=]+$"},
                },
                "n": {"type": "integer", "minimum": 0},
                "churn_rate": {"type": "number", "minimum": 0, "maximum": 1},
                "ratio_to_baseline": {"type": ["number", "null"], "minimum": 0},
                "ci_low": {"type": ["number", "null"], "minimum": 0, "maximum": 1},
                "ci_high": {"type": ["number", "null"], "minimum": 0, "maximum": 1},
                "p_value": {"type": ["number", "null"], "minimum": 0, "maximum": 1},
                "claimed_significant": {"type": "boolean"},
                "notes": {"type": "string"},
            },
        }
    },
}

with open(os.path.join(HERE, "findings.json")) as f:
    doc = json.load(f)

jsonschema.validate(doc, schema)
print("findings.json validates against the task.md schema.")
