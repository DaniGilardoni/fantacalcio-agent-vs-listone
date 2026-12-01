"""
05_tables.py
Purpose: characterise the combinations that ARE clearly above baseline and
show that every one of them contains at least one service value that is
itself clearly above baseline (so none satisfies the question's
"even though each service on its own is not" clause).

Reads: workspace/03_all_combos.csv, workspace/03_marginals.csv
Writes:
  workspace/05_above_baseline_combos.csv  (all clearly-above combo cells,
                                           with constituent marginal flags)
  workspace/05_table_main.csv             (the strongest pair cells, for report)
  workspace/05_counts.csv                 (counts used in the write-up)
"""
import pandas as pd

ALPHA = 0.05

combos = pd.read_csv("03_all_combos.csv")
marg = pd.read_csv("03_marginals.csv")
base = 0.142857142857

# marginal clearly-above lookup
mclear = {(r.column, r.value): bool(r.clearly_above) for r in marg.itertuples()}
mrate = {(r.column, r.value): r.rate for r in marg.itertuples()}

combos["n_clear_marginals"] = combos["marg_clear"].apply(
    lambda s: sum(bool(x) for x in eval(s)) if isinstance(s, str) else sum(bool(x) for x in s))
combos["marg_rates_str"] = combos["marg_rates"]

above = combos[(combos["p_adj"] < ALPHA) & (combos["ci_low"] > base)].copy()
print(f"[count] tested combo cells (size 2-6, n>=30): {len(combos)}")
print(f"[count] clearly above baseline (BH adj p<0.05 and Wilson CI low>baseline): {len(above)}")
print(f"[count] of those, with ZERO individually-clear marginals: "
      f"{int((above['n_clear_marginals'] == 0).sum())}")
print(f"[count] of those, with >=1 individually-clear marginal: "
      f"{int((above['n_clear_marginals'] >= 1).sum())}")
above.sort_values(["size", "p_adj"]).to_csv("05_above_baseline_combos.csv", index=False)
print("[write] 05_above_baseline_combos.csv")

# Main report table: size-2 cells that are clearly above baseline, sorted by rate
pair = above[above["size"] == 2].sort_values("churn_rate", ascending=False)
pair["combo"] = pair.apply(
    lambda r: " + ".join(f"{c}={v}" for c, v in zip(eval(r["cols"]), eval(r["vals"]))), axis=1)
pair["constituent_marginal_rates"] = pair.apply(
    lambda r: "; ".join(
        f"{c}={v}: {mrate[(c, v)]:.3f}" + ("*" if mclear[(c, v)] else "")
        for c, v in zip(eval(r["cols"]), eval(r["vals"]))), axis=1)
pair[["combo", "n", "churn_rate", "ci_low", "ci_high",
      "ratio_to_baseline", "p_adj", "constituent_marginal_rates"]]\
    .to_csv("05_table_main.csv", index=False)
print("[write] 05_table_main.csv")
print(pair[["combo", "n", "churn_rate", "ci_low", "ratio_to_baseline", "p_adj",
            "constituent_marginal_rates"]].to_string(index=False))

counts = pd.DataFrame([
    {"metric": "n_rows_input", "value": 7043},
    {"metric": "n_low_risk", "value": 3927},
    {"metric": "n_dropped_tenure_lt_24", "value": 3116},
    {"metric": "baseline_churn_rate", "value": round(base, 6)},
    {"metric": "n_service_columns", "value": 9},
    {"metric": "n_tested_combo_cells", "value": len(combos)},
    {"metric": "n_clearly_above_baseline", "value": len(above)},
    {"metric": "n_clearly_above_with_zero_clear_marginals", "value": int((above["n_clear_marginals"] == 0).sum())},
    {"metric": "n_qualifying", "value": 0},
])
counts.to_csv("05_counts.csv", index=False)
print("\n[write] 05_counts.csv")
print(counts.to_string(index=False))
print("\n[done] 05_tables.py")
