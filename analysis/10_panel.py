"""Step 10: describe the panel (counts, prices, outcome) by season, role and price tier.

Outputs: results/analysis/tables/10_counts.csv, 10_by_role_tier.csv.
Run from the project root:  uv run python analysis/10_panel.py
"""
from __future__ import annotations

from stats_helpers import TABLES, load_panel

def main() -> None:
    df = load_panel()
    TABLES.mkdir(parents=True, exist_ok=True)
    print(f"rows {len(df)}, players {df['player_key'].nunique()}, seasons {sorted(df['season'].unique())}")

    counts = df.groupby(["season", "role"]).size().unstack(fill_value=0)
    counts.to_csv(TABLES / "10_counts.csv")
    print("\nRows per season x role\n" + counts.to_string())

    g = df.groupby(["role", "price_tier"])
    desc = g.agg(
        n=("fp_total", "size"),
        players=("player_key", "nunique"),
        qt_i_min=("qt_i", "min"),
        qt_i_median=("qt_i", "median"),
        qt_i_max=("qt_i", "max"),
        fp_mean=("fp_total", "mean"),
        fp_sd=("fp_total", "std"),
        share_zero_apps=("pv", lambda s: float((s == 0).mean())),
        pv_mean=("pv", "mean"),
    ).reset_index()
    desc["points_per_credit"] = (g["fp_total"].sum() / g["qt_i"].sum()).to_numpy()
    desc.to_csv(TABLES / "10_by_role_tier.csv", index=False)
    print("\nBy role x price tier (all seasons)\n" + desc.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
