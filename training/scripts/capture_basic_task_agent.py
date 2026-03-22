#!/usr/bin/env python3
import json
import os
from pathlib import Path
from typing import Sequence
from urllib import request

BASE_URL = os.environ.get("TASK2PLAN_BASE_URL", "http://127.0.0.1:8000")
BATCH_PATH = Path(__file__).resolve().parents[1] / "batches" / "batch_006_simple_tasks.jsonl"


def _load_batch_records(path: Path) -> Sequence[dict]:
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line.strip()) for line in handle if line.strip()]


def _write_batch_records(path: Path, records: Sequence[dict]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        for record in records:
            handle.write(json.dumps(record, separators=(",", ":")))
            handle.write("\n")


def run_batch_capture() -> None:
    records = _load_batch_records(BATCH_PATH)
    updated_records: list[dict] = []
    for record in records:
        payload = {
            "task": record["task"],
            "context": record.get("context"),
            "constraints": record.get("constraints", {}),
        }
        data = json.dumps(payload).encode("utf-8")
        req = request.Request(
            f"{BASE_URL}/task2plan",
            method="POST",
            headers={"Content-Type": "application/json"},
            data=data,
        )
        with request.urlopen(req, timeout=60) as resp:
            out = json.loads(resp.read().decode("utf-8"))
        record_copy = dict(record)
        record_copy["expected_abstract_dstt"] = out["abstract_dstt"]
        updated_records.append(record_copy)
        print(f"{record['id']} -> {out['meta']['status']} ({out['meta']['model']})")

    _write_batch_records(BATCH_PATH, updated_records)
    print(f"Updated {len(records)} records in {BATCH_PATH}")


if __name__ == "__main__":
    run_batch_capture()
