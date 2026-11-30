"""Logging helpers.

- `StepLog`: records every step that changes rows or values (rows before, rows after, reason).
  Prints each step and saves the list as JSON. Never prints data rows.
- `log_model_call`: appends one JSON line per model call to logs/<run_id>.jsonl with the prompt,
  the output, the exact model name requested and reported, parameters and a UTC timestamp.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def utc_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


class StepLog:
    def __init__(self, name: str):
        self.name = name
        self.started_at = utc_now()
        self.steps: list[dict] = []

    def record(self, step: str, rows_before: int, rows_after: int, reason: str, **extra) -> None:
        entry = {
            "step": step,
            "rows_before": int(rows_before),
            "rows_after": int(rows_after),
            "reason": reason,
            **extra,
        }
        self.steps.append(entry)
        tail = "".join(f" | {k}={v}" for k, v in extra.items())
        print(f"[{self.name}] {step}: rows {rows_before} -> {rows_after} | {reason}{tail}")

    def save(self, path: Path, **meta) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"script": self.name, "started_at": self.started_at, "finished_at": utc_now(), **meta, "steps": self.steps}
        path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def log_model_call(
    log_file: Path,
    *,
    provider: str,
    model_requested: str,
    model_reported: str | None,
    system: str | None,
    prompt: str,
    output: str,
    params: dict,
    extra: dict | None = None,
) -> None:
    log_file.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "timestamp_utc": utc_now(),
        "provider": provider,
        "model_requested": model_requested,
        "model_reported": model_reported,
        "params": params,
        "system": system,
        "prompt": prompt,
        "output": output,
        **(extra or {}),
    }
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def log_event(log_file: Path, event: str, **fields) -> None:
    log_file.parent.mkdir(parents=True, exist_ok=True)
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(json.dumps({"timestamp_utc": utc_now(), "event": event, **fields}, ensure_ascii=False) + "\n")
