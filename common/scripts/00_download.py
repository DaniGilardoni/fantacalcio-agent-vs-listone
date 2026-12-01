"""Step 00: download the official fantacalcio.it Excel exports (Statistiche + Quotazioni) into common/data/raw/.

Why a GitHub mirror: fantacalcio.it serves these files only to logged-in users and answers automated
requests with HTTP 403. The public repository below stores the unmodified exports, one file per season.
The exact commit is pinned, every file is hashed, and one season is cross-checked against a second,
independent mirror (see `CROSS_CHECK`), so the copy can be verified rather than trusted.

Prints ONLY file names, sheet shapes and column headers (never any rows: they contain player names).
Writes common/data/download_manifest.json. Makes every raw file read-only.

Run from the project root:  uv run python common/scripts/00_download.py
"""
from __future__ import annotations

import hashlib
import json
import stat
import sys
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd

from lib.config import DATA_DIR, RAW_DIR
from lib.logs import utc_now

REPO = "duiliocirino/FantaHelpML"
COMMIT = "05eca488e544e1079dd317cf737940b973d138ba"  # pinned 2026-12-01

# season label -> path in the repo
STATS = {
    f"20{y}_{y + 1}": f"data/historical/Statistiche_Fantacalcio_Stagione_20{y}_{y + 1}.xlsx" for y in range(19, 26)
}
PRICES = {
    f"20{y}_{y + 1}": f"data/raw/historical/Quotazioni_Fantacalcio_Stagione_20{y}_{y + 1}.xlsx" for y in range(18, 25)
}
PRICES["2025_26"] = "data/raw/25-26/Quotazioni_Fantacalcio_Stagione_2025_26.xlsx"
PRICES["2026_27"] = "data/raw/26-27/Quotazioni_Fantacalcio_Stagione_2026_27.xlsx"

# Second, independent mirror: same official files for overlapping seasons (verification only).
CROSS_CHECK_REPO = "filippomolino/fantacalcio-26-27"
CROSS_CHECK = {
    ("stats", "2024_25"): "datasets/stats/Statistiche_Fantacalcio_Stagione_2024_25.xlsx",
    ("prices", "2024_25"): "datasets/prices/Quotazioni_Fantacalcio_Stagione_2024_25.xlsx",
}

UA = {"User-Agent": "course-project-downloader"}


def fetch(repo: str, ref: str, path: str) -> bytes:
    url = f"https://raw.githubusercontent.com/{repo}/{ref}/{urllib.parse.quote(path)}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return r.read()


def describe(path: Path) -> dict:
    """Shape and header row of every sheet, read with header=None so nothing is guessed."""
    out = {}
    for name, df in pd.read_excel(path, sheet_name=None, header=None).items():
        out[name] = {"shape": list(df.shape), "first_row": [str(v) for v in df.iloc[0].tolist()]}
    return out


def main() -> None:
    out_dir = RAW_DIR / "fantacalcio"
    out_dir.mkdir(parents=True, exist_ok=True)
    files = []
    for kind, table in (("stats", STATS), ("prices", PRICES)):
        for season, path in table.items():
            target = out_dir / Path(path).name
            if target.exists():
                print(f"exists, kept as is: {target.name}")
                data = target.read_bytes()
            else:
                data = fetch(REPO, COMMIT, path)
                target.write_bytes(data)
                target.chmod(stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
            info = describe(target)
            files.append(
                {"kind": kind, "season": season, "file": target.name, "repo_path": path,
                 "sha256": hashlib.sha256(data).hexdigest(), "sheets": info}
            )
            print(f"{kind:6} {season}  {target.name}  sheets={ {k: v['shape'] for k, v in info.items()} }")

    checks = []
    for (kind, season), path in CROSS_CHECK.items():
        other = fetch(CROSS_CHECK_REPO, "HEAD", path)
        mine = next(f for f in files if f["kind"] == kind and f["season"] == season)
        same_bytes = hashlib.sha256(other).hexdigest() == mine["sha256"]
        tmp = out_dir.parent / f".crosscheck_{kind}_{season}.xlsx"
        tmp.write_bytes(other)
        a = pd.read_excel(out_dir / mine["file"], sheet_name=None, header=None)
        b = pd.read_excel(tmp, sheet_name=None, header=None)
        same_values = a.keys() == b.keys() and all(a[k].equals(b[k]) for k in a)
        # Column-level agreement on players present in both copies (files are exported on different
        # dates, so the player list and the *current* price Qt.A may legitimately differ).
        ta = pd.read_excel(out_dir / mine["file"], sheet_name="Tutti", header=1)
        tb = pd.read_excel(tmp, sheet_name="Tutti", header=1)
        tmp.unlink()
        m = ta.merge(tb, on="Id", suffixes=("_a", "_b"))
        per_col = {c: int((m[f"{c}_a"] != m[f"{c}_b"]).sum()) for c in ta.columns if c not in ("Id", "Nome") and f"{c}_b" in m}
        checks.append({"kind": kind, "season": season, "other_repo": CROSS_CHECK_REPO, "other_path": path,
                       "identical_bytes": same_bytes, "identical_values": bool(same_values),
                       "players_mine": len(ta), "players_other": len(tb), "players_common": len(m),
                       "n_disagreeing_by_column": per_col})
        print(f"cross-check {kind} {season}: identical bytes={same_bytes}, players {len(ta)}/{len(tb)} common {len(m)}, "
              f"disagreements per column={per_col}")

    manifest = {
        "source": "fantacalcio.it official Excel exports (Statistiche, Quotazioni), via public GitHub mirror",
        "mirror_repo": f"https://github.com/{REPO}",
        "mirror_commit": COMMIT,
        "why_mirror": "fantacalcio.it requires login and returns HTTP 403 to scripts",
        "downloaded_at_utc": utc_now(),
        "files": files,
        "cross_checks": checks,
    }
    (DATA_DIR / "download_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Manifest: {DATA_DIR / 'download_manifest.json'}")


if __name__ == "__main__":
    main()
