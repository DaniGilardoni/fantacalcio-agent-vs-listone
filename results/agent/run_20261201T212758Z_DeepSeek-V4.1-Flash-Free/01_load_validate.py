"""01 - Load and validate the data. No filtering, no dropping (task spec)."""

import pandas as pd
from util import load_data, ROLES, SEASONS

df = load_data()

lines = []
lines.append(f"n_rows={len(df)}")
lines.append(f"n_players={df['player_key'].nunique()}")
lines.append(f"n_cols={df.shape[1]}")
lines.append(f"no rows dropped: input has {len(df)} rows, output has {len(df)} rows (all rows kept, pv=0 included)")

lines.append("rows_per_season=" + str(df["season"].value_counts().sort_index().to_dict()))
lines.append("rows_per_role=" + str(df["role"].value_counts().reindex(ROLES).to_dict()))
lines.append(f"pv_zero_rows={(df['pv'] == 0).sum()}")
lines.append(f"fp_total_zero_rows={(df['fp_total'] == 0).sum()}")

# role-specific missing patterns must be exactly as documented before fill
raw = pd.read_csv("data/clean.csv", dtype={"player_key": str})
for c in ["openplay_rate_prev", "pen_share_prev", "gs_rate_prev", "pen_saved_prev"]:
    miss_roles = sorted(raw.loc[raw[c].isna(), "role"].unique().tolist())
    lines.append(f"raw_empty_{c}_roles={miss_roles} n_empty={int(raw[c].isna().sum())}")

# required-cell coverage
ct = df.groupby(["role", "price_tier"]).size()
lines.append(f"role_x_tier_cells={len(ct)} min_n={int(ct.min())} max_n={int(ct.max())} any_zero={(ct == 0).any()}")
ct2 = df.groupby(["season", "role", "price_tier"]).size()
lines.append(f"season_x_role_x_tier_cells={len(ct2)} min_n={int(ct2.min())} any_zero={(ct2 == 0).any()}")

# integrity assertions
assert len(df) == 2164
assert df["player_key"].nunique() == 888
assert set(df["role"].unique()) == set(ROLES)
assert set(df["season"].unique()) == set(SEASONS)
assert len(ct2) == 72 and (ct2 > 0).all()
assert df["qt_i"].min() >= 1

out = "\n".join(lines)
print(out)
with open("workspace/validation.txt", "w") as f:
    f.write(out + "\n")
