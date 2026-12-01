"""Step 00: download the IBM Telco Customer Churn CSV from Hugging Face into common/data/raw/.

Source: https://huggingface.co/datasets/scikit-learn/churn-prediction (CC-BY-4.0).
Prints ONLY the saved path, the row count and the column names (never any rows).
Writes common/data/download_manifest.json (repo, file, revision, sha256, time) so the exact
file used can be traced. Makes the raw file read-only so nothing edits it by accident.

Run from the project root:  uv run python common/scripts/00_download.py
"""
from __future__ import annotations

import hashlib
import json
import stat
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd
from huggingface_hub import HfApi, hf_hub_download

from lib.config import DATA_DIR, RAW_DIR
from lib.logs import utc_now

REPO_ID = "scikit-learn/churn-prediction"
REPO_TYPE = "dataset"


def main() -> None:
    api = HfApi()
    info = api.dataset_info(REPO_ID)
    files = api.list_repo_files(REPO_ID, repo_type=REPO_TYPE)
    csvs = [f for f in files if f.lower().endswith(".csv")]
    print(f"Files in {REPO_ID}: {files}")
    if len(csvs) != 1:
        sys.exit(f"Expected exactly one CSV in the repo, found {csvs}. Pick one and edit this script.")
    filename = csvs[0]

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    target = RAW_DIR / Path(filename).name
    if target.exists():
        sys.exit(f"{target} already exists. Raw data is never overwritten; delete it by hand if you really mean to.")

    downloaded = Path(
        hf_hub_download(repo_id=REPO_ID, repo_type=REPO_TYPE, filename=filename, revision=info.sha, local_dir=RAW_DIR)
    )
    if downloaded.resolve() != target.resolve():
        downloaded.rename(target)

    sha256 = hashlib.sha256(target.read_bytes()).hexdigest()
    target.chmod(stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)  # read-only

    df = pd.read_csv(target)
    manifest = {
        "source": f"https://huggingface.co/datasets/{REPO_ID}",
        "license": "CC-BY-4.0",
        "repo_id": REPO_ID,
        "file": filename,
        "revision": info.sha,
        "sha256": sha256,
        "downloaded_at_utc": utc_now(),
        "n_rows": int(df.shape[0]),
        "n_columns": int(df.shape[1]),
        "columns": list(df.columns),
    }
    (DATA_DIR / "download_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    print(f"Saved:   {target}")
    print(f"Rows:    {df.shape[0]}")
    print(f"Columns: {list(df.columns)}")


if __name__ == "__main__":
    main()
