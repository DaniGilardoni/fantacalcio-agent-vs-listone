"""Project paths and config loading.

Every script gets its settings from common/config.toml through `load_config()` and
`require()`. `require()` stops the script with a clear message while a value is still "TODO".
"""
from __future__ import annotations

import random
import re
import sys
from pathlib import Path

try:
    import tomllib  # Python >= 3.11
except ModuleNotFoundError:  # pragma: no cover
    import tomli as tomllib  # type: ignore[no-redef]

ROOT = Path(__file__).resolve().parents[3]
COMMON = ROOT / "common"
CONFIG_PATH = COMMON / "config.toml"
SCHEMA_PATH = COMMON / "schema.json"
FORECAST_SCHEMA_PATH = COMMON / "forecast_schema.json"
VALUATION_SCHEMA_PATH = COMMON / "valuation_schema.json"
PLAN_PATH = COMMON / "plan.md"
TASK_TEMPLATE = COMMON / "task_template.md"
FORECAST_TEMPLATE = COMMON / "task_forecast_template.md"
AUCTION_TEMPLATE = COMMON / "task_auction_template.md"
DATA_DIR = COMMON / "data"
AUCTION_README = DATA_DIR / "README_auction.md"
RAW_DIR = DATA_DIR / "raw"
DERIVED_DIR = DATA_DIR / "derived"
CLEAN_CSV = DERIVED_DIR / "clean.csv"
DATA_README = DATA_DIR / "README.md"

AGENT_DIR = ROOT / "agent"
AGENT_DATA = AGENT_DIR / "data"
AGENT_WORKSPACE = AGENT_DIR / "workspace"

RESULTS = ROOT / "results"
RESULTS_AGENT = RESULTS / "agent"
RESULTS_ANALYSIS = RESULTS / "analysis"
RESULTS_COMPARISON = RESULTS / "comparison"
RESULTS_REPORT = RESULTS / "report"
LOGS = ROOT / "logs"


def load_config() -> dict:
    with open(CONFIG_PATH, "rb") as f:
        return tomllib.load(f)


def is_todo(value: object) -> bool:
    return isinstance(value, str) and value.strip().upper().startswith("TODO")


def require(cfg: dict, dotted_key: str, needed_by: str | None = None):
    """Return cfg[dotted_key]; exit with a clear message if missing or still TODO."""
    node: object = cfg
    for part in dotted_key.split("."):
        if not isinstance(node, dict) or part not in node:
            sys.exit(f"[config] `{dotted_key}` is missing from common/config.toml.")
        node = node[part]
    if is_todo(node):
        who = needed_by or Path(sys.argv[0]).name
        sys.exit(
            f"[config] `{dotted_key}` is still \"{node}\" in common/config.toml.\n"
            f"         {who} needs a real value. Set it, then run again."
        )
    return node


def set_seeds(seed: int) -> None:
    random.seed(seed)
    try:
        import numpy as np

        np.random.seed(seed)
    except ImportError:  # pragma: no cover
        pass


def slug(text: str) -> str:
    """Filesystem-safe version of a model name."""
    return re.sub(r"[^A-Za-z0-9._-]+", "-", text).strip("-") or "unknown"
