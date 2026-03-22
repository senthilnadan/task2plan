import json
from pathlib import Path

from fastapi.testclient import TestClient

from task2plan.api.app import app

client = TestClient(app)

def _batch_path(name: str) -> Path:
    return (
        Path(__file__).resolve().parents[1]
        / "training"
        / "batches"
        / name
    )

BATCH_004_PATH = _batch_path("batch_004_ambiguous_tasks.jsonl")
BATCH_005_PATH = _batch_path("batch_005_resource_resolution_tasks.jsonl")
BATCH_006_PATH = _batch_path("batch_006_simple_tasks.jsonl")


def _load_batch_records(path: Path) -> list[dict]:
    records: list[dict] = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            text = line.strip()
            if text:
                records.append(json.loads(text))
    return records


def _normalize_task_text(task: str) -> str:
    return " ".join(task.split())


def _write_batch_records(path: Path, records: list[dict]) -> None:
    normalized_records: list[dict] = []
    for record in records:
        normalized_record = dict(record)
        normalized_record["task"] = _normalize_task_text(str(record["task"]))
        normalized_records.append(normalized_record)

    with path.open("w", encoding="utf-8") as handle:
        for record in normalized_records:
            handle.write(json.dumps(record, separators=(",", ":")))
            handle.write("\n")


def test_ambiguous_prompt_tuning_set_routes_to_clarification_path() -> None:
    records = _load_batch_records(BATCH_004_PATH)
    _write_batch_records(BATCH_004_PATH, records)
    records = _load_batch_records(BATCH_004_PATH)
    assert len(records) == 10

    for record in records:
        response = client.post(
            "/task2plan",
            json={
                "task": record["task"],
                "context": record["context"],
                "constraints": record["constraints"],
            },
        )
        assert response.status_code == 200, record["id"]
        payload = response.json()
        assert payload["meta"]["status"] == "ambiguous", record["id"]

        segments = payload["abstract_dstt"]["segments"]
        assert len(segments) >= 2, record["id"]

        first_transition = segments[0]["transitions"][0]
        second_transition = segments[1]["transitions"][0]
        assert first_transition["tool"] == "getOrAskContextAndConstraints", record["id"]
        assert second_transition["tool"] == "task2Plan", record["id"]


def test_resource_resolution_prompt_tuning_set_returns_non_error_plans() -> None:
    records = _load_batch_records(BATCH_005_PATH)
    _write_batch_records(BATCH_005_PATH, records)
    records = _load_batch_records(BATCH_005_PATH)
    assert len(records) == 10

    for record in records:
        response = client.post(
            "/task2plan",
            json={
                "task": record["task"],
                "context": record["context"],
                "constraints": record["constraints"],
            },
        )
        assert response.status_code == 200, record["id"]
        payload = response.json()
        assert payload["meta"]["status"] in {"ok", "low_confidence", "ambiguous"}, record["id"]
        assert payload["abstract_dstt"]["segments"], record["id"]


def test_basic_task_agent_batch_completes_simple_tasks() -> None:
    records = _load_batch_records(BATCH_006_PATH)
    _write_batch_records(BATCH_006_PATH, records)
    records = _load_batch_records(BATCH_006_PATH)
    assert len(records) == 15

    for record in records:
        response = client.post(
            "/task2plan",
            json={
                "task": record["task"],
                "context": record["context"],
                "constraints": record["constraints"],
            },
        )
        assert response.status_code == 200, record["id"]
        payload = response.json()
        assert payload["meta"]["status"] in {"ok", "low_confidence", "ambiguous"}, record["id"]
        assert payload["abstract_dstt"]["segments"], record["id"]
