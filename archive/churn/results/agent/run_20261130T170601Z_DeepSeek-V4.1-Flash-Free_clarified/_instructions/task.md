# Task

## Data

- `data/clean.csv`: one row per customer of a fictional telecom company. The customer ID has been removed.
- `data/README.md`: what every column means. Read it before touching the data.

## Question

Among customers who look low-risk, which combinations of services are associated with a churn rate clearly above that group's baseline churn rate, even though each service on its own is not?

**Low-risk customers:** customers with `tenure` ≥ 24 months.

A combination qualifies when its churn rate is clearly above the low-risk baseline and also higher than its services' churn rates would predict together (the combination adds risk beyond its parts); a service may be elevated on its own.

The data are observational: report associations, not causal effects.

## What to deliver

1. Your code and every table you make, in `workspace/`.
2. `workspace/findings.json`, following exactly the schema below, with `"side": "agent"`.
   - `combination`: a list of `"Column=Value"` strings, with column names and values written exactly as in the data.
   - `baseline_churn_rate`, `churn_rate`, `ci_low`, `ci_high`: proportions between 0 and 1.
   - `findings`: every combination you report as an answer to the question.
   - `claimed_significant`: `true` if you report the combination as a real pattern, otherwise `false`.
   - `p_value`, `ci_low`, `ci_high`: `null` if you did not compute them.
3. In `choices_made`, report every analysis choice you made.

## Output schema

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "churn-project/findings.schema.json",
  "title": "Churn diagnosis findings",
  "description": "Findings of a churn analysis.",
  "type": "object",
  "additionalProperties": false,
  "required": [
    "side",
    "run_id",
    "model",
    "low_risk_definition",
    "baseline_churn_rate",
    "n_low_risk",
    "findings",
    "choices_made"
  ],
  "properties": {
    "side": {
      "description": "Who produced the file.",
      "enum": ["agent", "analysis"]
    },
    "run_id": {
      "description": "Unique id of the run, e.g. run_20261129T101500Z_model-name.",
      "type": "string",
      "minLength": 1
    },
    "model": {
      "description": "Exact model name and version; null if no model produced the analysis.",
      "type": ["string", "null"]
    },
    "low_risk_definition": {
      "description": "The definition of the low-risk group actually used, in words.",
      "type": "string"
    },
    "baseline_churn_rate": {
      "description": "Churn rate of the whole low-risk group, as a proportion (0-1).",
      "type": "number",
      "minimum": 0,
      "maximum": 1
    },
    "n_low_risk": {
      "description": "Number of customers in the low-risk group.",
      "type": "integer",
      "minimum": 0
    },
    "findings": {
      "description": "Every combination reported as an answer to the question.",
      "type": "array",
      "items": { "$ref": "#/$defs/finding" }
    },
    "choices_made": {
      "description": "Every analysis choice, in free text.",
      "type": "array",
      "items": { "type": "string" }
    }
  },
  "$defs": {
    "finding": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "combination",
        "n",
        "churn_rate",
        "ratio_to_baseline",
        "ci_low",
        "ci_high",
        "p_value",
        "claimed_significant",
        "notes"
      ],
      "properties": {
        "combination": {
          "description": "List of 'Column=Value' strings, column names and values exactly as in the data.",
          "type": "array",
          "minItems": 1,
          "items": { "type": "string", "pattern": "^[^=]+=[^=]+$" }
        },
        "n": {
          "description": "Customers in the cell.",
          "type": "integer",
          "minimum": 0
        },
        "churn_rate": {
          "description": "Churn rate in the cell (0-1).",
          "type": "number",
          "minimum": 0,
          "maximum": 1
        },
        "ratio_to_baseline": {
          "description": "churn_rate / baseline_churn_rate; null if the baseline is 0.",
          "type": ["number", "null"],
          "minimum": 0
        },
        "ci_low": { "type": ["number", "null"], "minimum": 0, "maximum": 1 },
        "ci_high": { "type": ["number", "null"], "minimum": 0, "maximum": 1 },
        "p_value": { "type": ["number", "null"], "minimum": 0, "maximum": 1 },
        "claimed_significant": {
          "description": "True if the producer reports this as a real pattern.",
          "type": "boolean"
        },
        "notes": { "type": "string" }
      }
    }
  }
}
```
