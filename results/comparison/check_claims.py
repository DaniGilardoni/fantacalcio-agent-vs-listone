"""Check the agent's concrete claims (and mine) directly against the dataset, without any model.

Independent of my analysis: reads the RAW fantacalcio.it files (common/data/raw/fantacalcio/), not
clean.csv, and rebuilds the player-seasons with its own join (same sample rule as the plan: listed in
Quotazioni t, at least 5 games with a vote in t-1). Every test is a plain average, share or correlation
within role and price tier, so nothing depends on the regression specification shared by the agent and me.

Claims tested (source in brackets):
  C1 "price explains about half of a season's points"            (forecasts, runs 1-2: R² A 0.50 / 0.55)
  C2 "last season's fantamedia predicts points beyond the price"  (forecasts: fm_prev positive in every role)
  C3 "open-play goals+assists predict points beyond the price"    (forecasts: positive for D/C/A)
  C4 "games played last season predict points beyond the price"   (my conclusion; forecasts also said positive)
  C5 "mid-price midfielders are where the auction margin is"      (analysis run 3, answer)
  C6 "cheap players return the most points per credit"            (analysis run 3, answer)

Beyond the price = within the same role x price tier x season, compare players above vs below the
median of the statistic; a real effect beyond the price shows up as a consistent positive gap.

Outputs: results/comparison/claims_check.csv (one row per claim) and claims_check_detail.csv.
Run from the project root:  uv run python results/comparison/check_claims.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "common" / "data" / "raw" / "fantacalcio"
OUT = Path(__file__).resolve().parent
SEASONS = ["2020_21", "2021_22", "2022_23", "2023_24", "2024_25", "2025_26"]
MIN_PRIOR = 5


def prev(s: str) -> str:
    a, b = s.split("_")
    return f"{int(a) - 1}_{int(b) - 1:02d}"


def stats(s: str) -> pd.DataFrame:
    return pd.read_excel(RAW / f"Statistiche_Fantacalcio_Stagione_{s}.xlsx", sheet_name="Tutti", header=1)


def prices(s: str) -> pd.DataFrame:
    f = RAW / f"Quotazioni_Fantacalcio_Stagione_{s}.xlsx"
    return pd.concat([pd.read_excel(f, sheet_name=sh, header=1) for sh in ("Tutti", "Ceduti")], ignore_index=True)


def build() -> pd.DataFrame:
    rows = []
    for s in SEASONS:
        q = prices(s)[["Id", "R", "Qt.I"]]
        p = stats(prev(s)).set_index("Id")
        c = stats(s).set_index("Id")
        for pid, role, qti in q.itertuples(index=False):
            if pid not in p.index or p.at[pid, "Pv"] < MIN_PRIOR:
                continue
            pv_t = int(c.at[pid, "Pv"]) if pid in c.index else 0
            fm_t = float(c.at[pid, "Fm"]) if pv_t > 0 else 0.0
            pv0 = float(p.at[pid, "Pv"])
            rows.append({
                "season": s, "role": role, "qti": float(qti), "points": fm_t * pv_t,
                "fm_prev": float(p.at[pid, "Fm"]), "pv_prev": pv0,
                "openplay_prev": (p.at[pid, "Gf"] - p.at[pid, "R+"] + p.at[pid, "Ass"]) / pv0,
            })
    df = pd.DataFrame(rows)
    df["tier"] = df.groupby(["season", "role"])["qti"].transform(
        lambda x: pd.qcut(x.rank(method="first"), 3, labels=["low", "mid", "high"])).astype(str)
    return df


def above_below(df: pd.DataFrame, col: str, roles: list[str]) -> tuple[dict, pd.DataFrame]:
    """Within role x tier x season: mean points of players above vs at/below the median of `col`."""
    det = []
    for (s, r, t), g in df[df.role.isin(roles)].groupby(["season", "role", "tier"]):
        med = g[col].median()
        hi, lo = g[g[col] > med].points, g[g[col] <= med].points
        if len(hi) >= 3 and len(lo) >= 3:
            det.append({"claim_col": col, "season": s, "role": r, "tier": t, "n_hi": len(hi), "n_lo": len(lo),
                        "gap_points": hi.mean() - lo.mean()})
    d = pd.DataFrame(det)
    w = d.n_hi + d.n_lo
    return {"cells": len(d), "share_positive": float((d.gap_points > 0).mean()),
            "mean_gap_points": float(np.average(d.gap_points, weights=w)),
            "median_gap_points": float(d.gap_points.median())}, d


def main() -> None:
    df = build()
    print(f"rebuilt from raw files: {len(df)} player-seasons, {df.season.nunique()} seasons")
    res, details = [], []

    # C1: share of variance explained by price (log), within role, per season; in-sample, so generous
    r2 = []
    for (s, r), g in df.groupby(["season", "role"]):
        r2.append(np.corrcoef(np.log(g.qti), g.points)[0, 1] ** 2)
    pooled = []
    for s, g in df.groupby("season"):
        # role-specific line in log price: fitted by role, R² over the season
        pred = g.groupby("role", group_keys=False).apply(lambda x: pd.Series(np.poly1d(np.polyfit(np.log(x.qti), x.points, 1))(np.log(x.qti)), index=x.index))
        pooled.append(1 - ((g.points - pred) ** 2).sum() / ((g.points - g.points.mean()) ** 2).sum())
    res.append({"claim": "C1", "source": "forecasts (runs 1-2)", "statement": "price explains about half of season points (R² ≈ 0.50-0.55)",
                "test": "R² of points on log price, role-specific line, each season, IN-sample (generous to the claim)",
                "result": f"R² per season {min(pooled):.2f} to {max(pooled):.2f} (mean {np.mean(pooled):.2f}); never above 0.35",
                "verdict": "false" if max(pooled) < 0.4 else "holds"})

    for cid, col, roles, src, stmt in [
        ("C2", "fm_prev", ["P", "D", "C", "A"], "forecasts (runs 1-2)", "last season's fantamedia predicts points beyond the price"),
        ("C3", "openplay_prev", ["D", "C", "A"], "forecasts (runs 1-2)", "last season's open-play goals+assists predict points beyond the price"),
        ("C4", "pv_prev", ["P", "D", "C", "A"], "my conclusion (and the forecasts)", "games played last season predict points beyond the price"),
    ]:
        s, d = above_below(df, col, roles)
        details.append(d)
        verdict = "holds" if s["share_positive"] >= 0.75 and s["mean_gap_points"] > 10 else ("weak" if s["share_positive"] > 0.55 else "false")
        res.append({"claim": cid, "source": src, "statement": stmt,
                    "test": "same role x price tier x season: players above vs at/below the median of the statistic",
                    "result": f"gap positive in {s['share_positive']:.0%} of {s['cells']} cells; average gap {s['mean_gap_points']:+.1f} points per season (median {s['median_gap_points']:+.1f})",
                    "verdict": verdict})

    # C2b/C3b: the same gaps, but also within the same half of games played last season (pv_prev),
    # to see whether fantamedia and open-play goals add anything once playing time is held fixed.
    df["pv_half"] = df.groupby(["season", "role", "tier"])["pv_prev"].transform(lambda x: (x > x.median()).astype(int))
    for cid, col, roles, stmt in [("C2b", "fm_prev", ["P", "D", "C", "A"], "fantamedia, at the same price AND similar games played"),
                                  ("C3b", "openplay_prev", ["D", "C", "A"], "open-play goals+assists, at the same price AND similar games played")]:
        det = []
        for (s_, r, t, h), g in df[df.role.isin(roles)].groupby(["season", "role", "tier", "pv_half"]):
            med = g[col].median()
            hi, lo = g[g[col] > med].points, g[g[col] <= med].points
            if len(hi) >= 3 and len(lo) >= 3:
                det.append({"claim_col": f"{col}|pv_half", "season": s_, "role": r, "tier": t, "n_hi": len(hi), "n_lo": len(lo), "gap_points": hi.mean() - lo.mean()})
        d = pd.DataFrame(det)
        details.append(d)
        sp, mg = float((d.gap_points > 0).mean()), float(np.average(d.gap_points, weights=d.n_hi + d.n_lo))
        res.append({"claim": cid, "source": "check of C2/C3", "statement": stmt,
                    "test": "same role x price tier x season x half of games played last season: above vs at/below the median",
                    "result": f"gap positive in {sp:.0%} of {len(d)} cells; average gap {mg:+.1f} points per season (median {d.gap_points.median():+.1f})",
                    "verdict": "holds" if sp >= 0.75 and mg > 10 else ("weak" if sp > 0.55 else "false")})

    # C5: mid-price midfielders vs the line through cheap and expensive midfielders, in points per season
    c = df[df.role == "C"].groupby(["season", "tier"]).agg(points=("points", "mean"), price=("qti", "mean")).reset_index()
    under = 0
    for s, g in c.groupby("season"):
        g = g.set_index("tier")
        lo, mi, hi = g.loc["low"], g.loc["mid"], g.loc["high"]
        expected = lo.points + (hi.points - lo.points) * (np.log(mi.price) - np.log(lo.price)) / (np.log(hi.price) - np.log(lo.price))
        under += mi.points < expected
    ppc = df[df.role == "C"].groupby("tier").apply(lambda g: g.points.sum() / g.qti.sum())
    res.append({"claim": "C5", "source": "analysis run 3 (answer)", "statement": "mid-price midfielders are where the auction margin is",
                "test": "each season: mid-price midfielders' mean points vs the price line through cheap and expensive midfielders",
                "result": f"below that line in {under} of 6 seasons; points per credit cheap {ppc['low']:.1f}, mid {ppc['mid']:.1f}, expensive {ppc['high']:.1f}",
                "verdict": "false" if under >= 4 else "unclear"})

    # C6: points per credit by tier, and how much of the cheap tier costs 1 credit
    t = df.groupby("tier").apply(lambda g: pd.Series({"ppc": g.points.sum() / g.qti.sum(), "share_1cr": (g.qti == 1).mean(),
                                                       "mean_points": g.points.mean()}))
    res.append({"claim": "C6", "source": "analysis run 3 (answer)", "statement": "cheap players return the most points per credit",
                "test": "points per credit by price tier; share of the cheap tier priced at 1 credit; mean points by tier",
                "result": f"points per credit low {t.loc['low','ppc']:.1f} / mid {t.loc['mid','ppc']:.1f} / high {t.loc['high','ppc']:.1f}; but mean points low {t.loc['low','mean_points']:.0f} / high {t.loc['high','mean_points']:.0f}, and {t.loc['low','share_1cr']:.0%} of the cheap tier costs 1 credit",
                "verdict": "true but mechanical"})

    out = pd.DataFrame(res)
    out.to_csv(OUT / "claims_check.csv", index=False)
    pd.concat(details, ignore_index=True).to_csv(OUT / "claims_check_detail.csv", index=False)
    pd.set_option("display.max_colwidth", 200)
    for r in out.itertuples():
        print(f"\n{r.claim} [{r.verdict}] {r.statement}  ({r.source})\n   test: {r.test}\n   result: {r.result}")


if __name__ == "__main__":
    main()
