"""Step 01: build the player-season panel from the raw fantacalcio.it exports.

One row = one player in season t: role and initial price (Qt.I) at the start of t,
performance in t-1, fantasy output in t. Definitions: common/plan.md ("Definitions").

What it does, in order (every step that changes rows is printed and logged):
  1. Load Statistiche (sheet "Tutti") and Quotazioni (sheets "Tutti" + "Ceduti") for every season needed.
     Checks: expected columns, numeric types, unique Id per file, R+ <= Gf, Rc == R+ + R-.
  2. For each season t in config [seasons] analysis:
       a. start from Quotazioni t (Tutti, plus Ceduti if config says so);
       b. keep players present in Statistiche t-1 (returning Serie A players);
       c. keep players with Pv_{t-1} >= min_prior_apps;
       d. attach Statistiche t; a listed player missing from it, or with Pv_t = 0, gets FP_t = 0.
  3. Compute the variables named in the plan (log price, prior rates, outcome, price tier).
  4. Pseudonymise: the fantacalcio.it Id becomes a random player_key (fixed seed); names and clubs are dropped.
     The key -> Id/name map is written to common/data/derived/id_map.csv, which never goes to agent/.
  5. Write common/data/derived/clean.csv (no names, no clubs) and common/data/cleaning_log.json (counts only).

Prints only counts and column names, never rows and never outcome or price values.
Run from the project root:  uv run python common/scripts/01_clean.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import pandas as pd

from lib.config import CLEAN_CSV, DATA_DIR, DERIVED_DIR, RAW_DIR, load_config, require, set_seeds
from lib.logs import StepLog

SRC = RAW_DIR / "fantacalcio"
ID_MAP = DERIVED_DIR / "id_map.csv"
STATS_COLS = ["Id", "R", "Rm", "Nome", "Squadra", "Pv", "Mv", "Fm", "Gf", "Gs", "Rp", "Rc", "R+", "R-", "Ass", "Amm", "Esp", "Au"]
PRICE_COLS = ["Id", "R", "RM", "Nome", "Squadra", "Qt.A", "Qt.I", "Diff.", "Qt.A M", "Qt.I M", "Diff.M", "FVM", "FVM M"]
ROLES = {"P", "D", "C", "A"}


def prev_season(label: str) -> str:
    a, b = (int(x) for x in label.split("_"))
    return f"{a - 1}_{b - 1:02d}"


def read_stats(season: str) -> pd.DataFrame:
    path = SRC / f"Statistiche_Fantacalcio_Stagione_{season}.xlsx"
    df = pd.read_excel(path, sheet_name="Tutti", header=1)
    if list(df.columns) != STATS_COLS:
        sys.exit(f"{path.name}: unexpected columns {list(df.columns)}")
    num = [c for c in STATS_COLS if c not in ("Nome", "Squadra", "R", "Rm")]
    bad = [c for c in num if not pd.api.types.is_numeric_dtype(df[c])]
    if bad:
        sys.exit(f"{path.name}: non-numeric columns {bad}")
    if df["Id"].duplicated().any():
        sys.exit(f"{path.name}: duplicated Id")
    if (df["R+"] > df["Gf"]).any() or (df["Rc"] != df["R+"] + df["R-"]).any():
        sys.exit(f"{path.name}: penalty columns inconsistent (expected R+ <= Gf and Rc == R+ + R-)")
    if not set(df["R"]) <= ROLES:
        sys.exit(f"{path.name}: unexpected roles {set(df['R']) - ROLES}")
    return df


def read_prices(season: str, include_ceduti: bool) -> pd.DataFrame:
    path = SRC / f"Quotazioni_Fantacalcio_Stagione_{season}.xlsx"
    sheets = {"Tutti": False, "Ceduti": True} if include_ceduti else {"Tutti": False}
    parts = []
    for sheet, flag in sheets.items():
        df = pd.read_excel(path, sheet_name=sheet, header=1)
        if list(df.columns) != PRICE_COLS:
            sys.exit(f"{path.name}/{sheet}: unexpected columns {list(df.columns)}")
        parts.append(df.assign(left_serie_a=flag))
    df = pd.concat(parts, ignore_index=True)
    if df["Id"].duplicated().any():
        sys.exit(f"{path.name}: Id appears in both Tutti and Ceduti, or twice")
    if df["Qt.I"].isna().any() or (df["Qt.I"] < 1).any():
        sys.exit(f"{path.name}: missing or < 1 Qt.I")
    if not set(df["R"]) <= ROLES:
        sys.exit(f"{path.name}: unexpected roles {set(df['R']) - ROLES}")
    return df


def build_season(t: str, cfg: dict, log: StepLog) -> tuple[pd.DataFrame, dict]:
    min_prior = int(require(cfg, "sample.min_prior_apps"))
    prices = read_prices(t, bool(require(cfg, "sample.include_ceduti")))
    prev = read_stats(prev_season(t))
    cur = read_stats(t)

    df = prices[["Id", "Nome", "R", "Qt.I", "left_serie_a"]].rename(columns={"R": "role", "Qt.I": "qt_i"})
    log.record(f"{t}: listed", 0, len(df), f"Quotazioni {t}: Tutti + Ceduti", n_ceduti=int(df["left_serie_a"].sum()))

    p = prev[["Id", "Nome", "Pv", "Fm", "Gf", "R+", "Rc", "Ass", "Gs", "Rp"]].rename(
        columns={"Nome": "nome_prev", "Pv": "pv_prev", "Fm": "fm_prev", "Gf": "gf_prev", "R+": "pen_goals_prev",
                 "Rc": "pen_taken_prev", "Ass": "ass_prev", "Gs": "gs_prev", "Rp": "pen_saved_prev"})
    n = len(df)
    df = df.merge(p, on="Id", how="inner")
    log.record(f"{t}: in Serie A t-1", n, len(df), f"kept players present in Statistiche {prev_season(t)} (returning players)")
    name_changed = int((df["Nome"] != df["nome_prev"]).sum())

    n = len(df)
    df = df[df["pv_prev"] >= min_prior].copy()
    log.record(f"{t}: prior apps", n, len(df), f"kept Pv_(t-1) >= {min_prior}")

    c = cur[["Id", "Pv", "Fm"]].rename(columns={"Pv": "pv", "Fm": "fm"})
    n = len(df)
    df = df.merge(c, on="Id", how="left")
    missing_cur = int(df["pv"].isna().sum())
    df["pv"] = df["pv"].fillna(0).astype(int)
    df.loc[df["pv"] == 0, "fm"] = np.nan
    zero_apps = int((df["pv"] == 0).sum())
    log.record(f"{t}: outcome attached", n, len(df), f"Statistiche {t} joined; listed but absent or no vote -> FP = 0",
               n_absent_from_stats_t=missing_cur, n_zero_apps_t=zero_apps)

    df["season"] = t
    checks = {"season": t, "name_changed_same_id": name_changed}
    return df.drop(columns=["nome_prev"]), checks


def add_variables(df: pd.DataFrame, n_tiers: int) -> pd.DataFrame:
    df["fp_total"] = (df["fm"].fillna(0) * df["pv"]).round(2)
    df["log_qt_i"] = np.log(df["qt_i"])
    df["openplay_rate_prev"] = (df["gf_prev"] - df["pen_goals_prev"] + df["ass_prev"]) / df["pv_prev"]
    df["pen_share_prev"] = df["pen_taken_prev"] / df["pv_prev"]
    df["gs_rate_prev"] = df["gs_prev"] / df["pv_prev"]
    # Price tier: tertile of Qt.I within role and season. Ties broken by rank order (method="first"),
    # so every tier has the same size up to one player; documented in data/README.md.
    df["price_tier"] = (
        df.groupby(["season", "role"])["qt_i"]
        .transform(lambda s: pd.qcut(s.rank(method="first"), n_tiers, labels=["low", "mid", "high"][:n_tiers]))
        .astype(str)
    )
    # Goalkeeper-only and outfield-only terms are set to missing where they do not apply.
    gk = df["role"] == "P"
    df.loc[gk, ["openplay_rate_prev", "pen_share_prev"]] = np.nan
    df.loc[~gk, ["gs_rate_prev", "pen_saved_prev"]] = np.nan
    return df


def pseudonymise(df: pd.DataFrame, seed: int) -> pd.DataFrame:
    ids = np.sort(df["Id"].unique())
    rng = np.random.default_rng(seed)
    keys = rng.permutation(len(ids)) + 1
    mapping = pd.DataFrame({"Id": ids, "player_key": [f"P{k:04d}" for k in keys]})
    names = df.sort_values("season").groupby("Id")["Nome"].last().rename("Nome_latest")
    mapping.merge(names, on="Id").to_csv(ID_MAP, index=False)
    return df.merge(mapping, on="Id").drop(columns=["Id", "Nome"])


COLUMNS_OUT = [
    "player_key", "season", "role", "left_serie_a", "qt_i", "log_qt_i", "price_tier",
    "pv_prev", "fm_prev", "gf_prev", "pen_goals_prev", "pen_taken_prev", "ass_prev", "gs_prev", "pen_saved_prev",
    "openplay_rate_prev", "pen_share_prev", "gs_rate_prev",
    "pv", "fm", "fp_total",
]


def main() -> None:
    cfg = load_config()
    seed = int(require(cfg, "project.seed"))
    set_seeds(seed)
    seasons = list(require(cfg, "seasons.analysis"))
    n_tiers = int(require(cfg, "analysis.price_tiers"))

    log = StepLog("01_clean")
    frames, checks = [], []
    for t in seasons:
        df, chk = build_season(t, cfg, log)
        frames.append(df)
        checks.append(chk)
    panel = pd.concat(frames, ignore_index=True)
    log.record("all seasons", 0, len(panel), "concatenated", n_players=int(panel["Id"].nunique()))

    panel = add_variables(panel, n_tiers)
    DERIVED_DIR.mkdir(parents=True, exist_ok=True)
    panel = pseudonymise(panel, seed)
    log.record("pseudonymise", len(panel), len(panel), "Id -> random player_key; Nome dropped; map in derived/id_map.csv")

    panel = panel[COLUMNS_OUT].sort_values(["season", "role", "player_key"])
    if panel.duplicated(["player_key", "season"]).any():
        sys.exit("duplicate player-season rows after cleaning")
    panel.to_csv(CLEAN_CSV, index=False)

    counts = panel.groupby(["season", "role"]).size().unstack(fill_value=0)
    print("\nRows per season x role:\n" + counts.to_string())
    print(f"\nColumns: {list(panel.columns)}")
    log.save(
        DATA_DIR / "cleaning_log.json",
        output=str(CLEAN_CSV.relative_to(DATA_DIR.parent.parent)),
        n_rows=int(len(panel)),
        n_players=int(panel["player_key"].nunique()),
        rows_per_season_role=counts.to_dict(orient="index"),
        id_checks=checks,
        columns=list(panel.columns),
    )
    print(f"Saved {CLEAN_CSV} and {DATA_DIR / 'cleaning_log.json'}")


if __name__ == "__main__":
    main()
