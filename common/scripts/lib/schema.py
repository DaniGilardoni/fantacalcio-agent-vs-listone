"""Validation of findings.json / forecast.json files against common/schema.json / common/forecast_schema.json."""
from __future__ import annotations

import json
from pathlib import Path

from jsonschema import Draft202012Validator

from .config import FORECAST_SCHEMA_PATH, SCHEMA_PATH


def load_schema(path: Path = SCHEMA_PATH) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def validate_obj(obj: object, schema_path: Path = SCHEMA_PATH) -> list[str]:
    """Return a list of readable errors; empty list means valid."""
    validator = Draft202012Validator(load_schema(schema_path))
    errors = sorted(validator.iter_errors(obj), key=lambda e: list(e.absolute_path))
    out = []
    for e in errors:
        where = "/".join(str(p) for p in e.absolute_path) or "(root)"
        out.append(f"{where}: {e.message}")
    return out


def validate_findings(obj: object) -> list[str]:
    return validate_obj(obj, SCHEMA_PATH)


def validate_file(path: Path, schema_path: Path = SCHEMA_PATH) -> list[str]:
    try:
        obj = json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return [f"{path} does not exist"]
    except json.JSONDecodeError as e:
        return [f"{path} is not valid JSON: {e}"]
    return validate_obj(obj, schema_path)
