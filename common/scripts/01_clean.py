"""Step 01: clean the raw CSV into common/data/derived/clean.csv.

What it does, in order (every step that changes rows or values is printed and logged):
  1. Load the raw CSV (never modified).
  2. Drop `customerID` before anything else, so no model ever sees it.
  3. Convert TotalCharges from text to numbers; count blanks and any other non-numeric values.
  4. Handle blank TotalCharges as set in config `[cleaning] blank_total_charges`
     ("drop", "zero" or "keep_nan"); nothing is dropped silently.
  5. Report (but do not drop) exact duplicate rows.
  6. Write clean.csv and common/data/cleaning_log.json (counts only, no rows).

Prints only counts, never rows.
Run from the project root:  uv run python common/scripts/01_clean.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd

from lib.config import CLEAN_CSV, DATA_DIR, RAW_DIR, load_config, require, set_seeds
from lib.logs import StepLog

ID_COLUMN = "customerID"
BLANK_OPTIONS = {"drop", "zero", "keep_nan"}


def find_raw_csv() -> Path:
    csvs = sorted(RAW_DIR.glob("*.csv"))
    if len(csvs) != 1:
        sys.exit(f"Expected exactly one CSV in {RAW_DIR}, found {[p.name for p in csvs]}. Run 00_download.py first.")
    return csvs[0]


def main() -> None:
    cfg = load_config()
    set_seeds(int(require(cfg, "project.seed")))
    blank_rule = require(cfg, "cleaning.blank_total_charges")
    if blank_rule not in BLANK_OPTIONS:
        sys.exit(f"[config] cleaning.blank_total_charges must be one of {sorted(BLANK_OPTIONS)}, got {blank_rule!r}.")

    log = StepLog("01_clean")
    raw_path = find_raw_csv()
    df = pd.read_csv(raw_path, dtype={"TotalCharges": "string"})
    log.record("load", 0, len(df), f"read {raw_path.name}", n_columns=df.shape[1])

    # 2. drop the identifier
    if ID_COLUMN not in df.columns:
        sys.exit(f"Column {ID_COLUMN!r} not found. Columns are: {list(df.columns)}")
    n = len(df)
    df = df.drop(columns=[ID_COLUMN])
    log.record("drop_id_column", n, len(df), f"dropped column {ID_COLUMN} (privacy rule: no IDs reach any model)")

    # 3. TotalCharges to numeric
    text = df["TotalCharges"].astype("string").str.strip()
    is_blank = text.isna() | (text == "")
    numeric = pd.to_numeric(text.where(~is_blank), errors="coerce")
    other_bad = numeric.isna() & ~is_blank
    n_blank, n_other_bad = int(is_blank.sum()), int(other_bad.sum())
    df["TotalCharges"] = numeric
    log.record(
        "total_charges_to_numeric",
        len(df),
        len(df),
        "TotalCharges converted from text to float",
        n_blank=n_blank,
        n_other_non_numeric=n_other_bad,
    )
    if n_other_bad:
        sys.exit(f"{n_other_bad} TotalCharges values are non-numeric but not blank. Inspect the counts and decide a rule.")

    # 4. blank TotalCharges: explicit, configured choice
    if n_blank:
        tenure_of_blanks = df.loc[is_blank, "tenure"].value_counts().to_dict() if "tenure" in df.columns else {}
        tenure_of_blanks = {int(k): int(v) for k, v in tenure_of_blanks.items()}
        n = len(df)
        if blank_rule == "drop":
            df = df.loc[~is_blank].copy()
            reason = "dropped rows with blank TotalCharges (config: drop)"
        elif blank_rule == "zero":
            df.loc[is_blank, "TotalCharges"] = 0.0
            reason = "set blank TotalCharges to 0 (config: zero)"
        else:
            reason = "kept rows with blank TotalCharges as missing (config: keep_nan)"
        log.record("blank_total_charges", n, len(df), reason, n_affected=n_blank, tenure_counts_of_affected=tenure_of_blanks)

    # 5. duplicates: report only
    n_dup = int(df.duplicated().sum())
    log.record("duplicate_check", len(df), len(df), "exact duplicate rows counted, NOT dropped (no ID left to tell customers apart)", n_duplicates=n_dup)

    # 6. write
    CLEAN_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(CLEAN_CSV, index=False)
    log.record("write", len(df), len(df), f"wrote {CLEAN_CSV.relative_to(DATA_DIR.parent.parent)}")
    log.save(
        DATA_DIR / "cleaning_log.json",
        raw_file=raw_path.name,
        output_file="common/data/derived/clean.csv",
        blank_total_charges_rule=blank_rule,
        columns_out=list(df.columns),
        dtypes_out={c: str(t) for c, t in df.dtypes.items()},
    )
    print(f"Done. Output: {CLEAN_CSV}  shape={df.shape}")


if __name__ == "__main__":
    main()
