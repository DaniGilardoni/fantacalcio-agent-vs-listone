# Task

## Data

- `data/clean.csv`: one row per customer of a fictional telecom company. The customer ID has been removed.
- `data/README.md`: what every column means. Read it before touching the data.

## Question

Among customers who look low-risk, which combinations of services are associated with a churn rate clearly above that group's baseline churn rate, even though each service on its own is not?

**Low-risk customers:** customers with `tenure` ≥ 24 months.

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

*The full output schema follows in the file; omitted here.*
