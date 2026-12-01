# Churn diagnosis: low-risk service combinations

## Question

Among customers with `tenure >= 24` months, which service combinations churn
clearly above the low-risk baseline *and* above what their component services
predict together?

## Group and baseline

From `t01_baseline.csv` (`01_explore.py`): the low-risk group has 3,927
customers, 561 churners, baseline churn **0.142857** (561 / 3,927). 3,116
customers with `tenure < 24` were dropped.

## Method (details in `findings.json` -> `choices_made`)

- Services: the nine service columns (`PhoneService`, `MultipleLines`,
  `InternetService`, six add-ons). Structural values `No internet service`
  and `No phone service` were excluded as tautological.
- Exhaustive search over 2- to 5-service value combinations with at least 40
  low-risk customers: 5,274 cells (`t03`, `t04`, `t06`).
- "Predicted together": logistic regression with main effects for the cell's
  own service columns, fitted on the relevant population (internet
  subscribers for add-ons; phone subscribers for `MultipleLines`).
- Tests: one-sided exact binomial tests against the baseline and against the
  main-effects expectation, a likelihood-ratio interaction test, Wilson 95%
  CIs, and Benjamini-Hochberg FDR across all cells (`t06`, `t07`).

## Result

**No combination qualifies. `findings` is empty.**

- No combination of individually non-elevated service values has a churn rate
  significantly above baseline, for any combination of 2 to 5 services.
  (Even extending the candidate columns to `Contract` and `PaymentMethod` gives
  at most a 1.10x ratio with a non-significant one-sided p.)
- The largest raw cell, `InternetService=Fiber optic; OnlineSecurity=No;
  TechSupport=No`, has 37.6% churn (n=723), but its components are all
  individually elevated and its main-effects expectation is 37.0%
  (observed/expected 1.02, p=0.38; interaction p=0.83): it does **not** add
  risk beyond its parts (`t04_triple_cells.csv`).
- The strongest above-baseline cell with a positive residual,
  `PhoneService=No; InternetService=DSL; OnlineBackup=Yes; TechSupport=No`
  (n=94, churn 23.4%, ratio 1.64, CI 0.160-0.329, p vs baseline 0.012,
  expected 14.5%, observed/expected 1.61, p vs expected 0.015), has
  interaction p=0.112 and BH q=0.97 across the 5,274 tests
  (`t08_strongest_candidate.csv`). It is consistent with chance and is not
  reported as a finding.
- All results are associations in one observational snapshot, not causal
  effects.

## Files

| File | Content |
|---|---|
| `01_explore.py`, `t01`, `t02` | group filter, baseline, service marginals |
| `02_combinations.py`, `t03`, `t04`, `t05` | 2- and 3-way cell search |
| `03_high_order.py`, `t06`, `t07` | 4- and 5-way cells, FDR summary |
| `04_finalize.py`, `findings.json` | final JSON |
| `05_validate.py` | schema validation (`findings.json` passes) |
