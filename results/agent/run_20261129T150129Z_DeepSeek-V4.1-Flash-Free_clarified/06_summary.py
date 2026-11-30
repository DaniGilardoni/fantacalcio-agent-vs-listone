"""06_summary.py

Build the summary tables used in the write-up.

Outputs:
  workspace/table_10_above_baseline_pairs.csv
  workspace/table_11_zero_elevated_part_pairs.csv
  workspace/table_12_joint_bh.csv
"""

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest

ROOT = Path(__file__).resolve().parents[1]
WS = ROOT / "workspace"

low = pd.read_csv(ROOT / "data" / "clean.csv")
low["churn"] = (low["Churn"].str.strip() == "Yes").astype(int)
low = low[low["tenure"] >= 24]
base = float(low["churn"].mean())

SERVICE_COLS = [
    "PhoneService", "MultipleLines", "InternetService", "OnlineSecurity",
    "OnlineBackup", "DeviceProtection", "TechSupport", "StreamingTV",
    "StreamingMovies",
]

# marginal elevated flags (BH over all service values)
mrows = []
for c in SERVICE_COLS:
    for v, g in low.groupby(c):
        k = int(g["churn"].sum()); n = len(g)
        mrows.append({"col": c, "val": v, "n": n, "rate": k / n,
                      "p": binomtest(k, n, base, alternative="greater").pvalue})
m = pd.DataFrame(mrows)
m["p_bh"] = np.minimum(1, m["p"] * len(m) / m["p"].rank())
m["elevated"] = (m["rate"] > base) & (m["p_bh"] < 0.05)
m.to_csv(WS / "table_13_marginal_flags.csv", index=False)
elev = {(r.col, r.val): bool(r.elevated) for r in m.itertuples()}

pairs = pd.read_csv(WS / "table_03_all_pair_cells.csv")
pairs["a_elevated"] = [elev[(c, v)] for c, v in zip(pairs.col_a, pairs.val_a)]
pairs["b_elevated"] = [elev[(c, v)] for c, v in zip(pairs.col_b, pairs.val_b)]
pairs["n_elevated_parts"] = pairs.a_elevated.astype(int) + pairs.b_elevated.astype(int)

# table 10: all above-baseline pair cells (Wilson CI low > baseline)
ab = pairs[pairs.ci_low > base].sort_values("churn_rate", ascending=False)
ab.to_csv(WS / "table_10_above_baseline_pairs.csv", index=False)
print(f"[summary] pair cells clearly above baseline (CI low > {base:.4f}): "
      f"{len(ab)}")
print(f"[summary]   of those, observed > additive parts prediction: "
      f"{int((ab.churn_rate > ab.pred_additive).sum())}")
print(f"[summary]   of those, positive interaction BH p<0.05: "
      f"{int((ab.p_interaction_bh < 0.05).sum())}")

# table 11: zero elevated parts
z = pairs[pairs.n_elevated_parts == 0].copy()
z.to_csv(WS / "table_11_zero_elevated_part_pairs.csv", index=False)
print(f"[summary] pair cells with neither part individually elevated: {len(z)}")
print(z[["col_a", "val_a", "col_b", "val_b", "n", "churn_rate",
         "ratio_to_baseline", "ci_low", "ci_high", "p_interaction_bh"]]
      .to_string(index=False, float_format=lambda x: f"{x:.4f}"))

# table 12: joint BH over every pair + triple cell tested
tri = pd.read_csv(WS / "table_05_all_triple_cells.csv")
allp = np.concatenate([pairs["p_interaction"].values,
                       tri["p_interaction_main"].values])
allp = np.clip(allp, 0, 1)
mN = len(allp)
order = np.argsort(allp)
adj = allp[order] * mN / np.arange(1, mN + 1)
adj = np.clip(np.minimum.accumulate(adj[::-1])[::-1], 0, 1)
joint = np.empty(mN); joint[order] = adj
pairs["p_interaction_joint_bh"] = joint[:len(pairs)]
pairs.to_csv(WS / "table_12_joint_bh.csv", index=False)
print(f"[summary] joint BH over {mN} pair+triple cells: "
      f"{int((pairs.p_interaction_joint_bh < 0.05).sum())} pair cells "
      f"survive at 5%")
print("[summary] surviving pair cells:")
print(pairs[pairs.p_interaction_joint_bh < 0.05][
    ["col_a", "val_a", "col_b", "val_b", "n", "churn_rate",
     "ratio_to_baseline", "ci_low", "p_interaction_joint_bh"]]
    .to_string(index=False, float_format=lambda x: f"{x:.4f}"))
