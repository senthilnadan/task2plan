from fastapi.testclient import TestClient

from task2plan.api.app import app


client = TestClient(app)


def assert_valid_abstract_dstt(payload: dict) -> None:
    assert sorted(payload.keys()) == ["abstract_dstt", "meta"]
    assert sorted(payload["meta"].keys()) == ["detail", "model", "status", "version"]
    assert sorted(payload["abstract_dstt"].keys()) == ["segments"]

    segments = payload["abstract_dstt"]["segments"]
    assert isinstance(segments, list)
    assert segments


def test_health_returns_ok() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_version_returns_service_metadata() -> None:
    response = client.get("/version")

    assert response.status_code == 200
    payload = response.json()
    assert payload["service"] == "task2plan"
    assert payload["version"] == "0.1.0"
    assert "model" in payload


def test_task2plan_returns_abstract_dstt_structure() -> None:
    response = client.post(
        "/task2plan",
        json={"task": "Prepare a weekly engineering status report for leadership."},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["meta"]["status"] in {"ok", "low_confidence"}
    assert payload["meta"]["version"] == "0.1.0"
    assert_valid_abstract_dstt(payload)


def test_task2plan_marks_ambiguous_when_task_is_too_short() -> None:
    response = client.post("/task2plan", json={"task": "Help"})

    assert response.status_code == 200
    payload = response.json()
    assert payload["meta"]["status"] == "ambiguous"
    assert payload["abstract_dstt"]["segments"] == []


def test_task2plan_rejects_empty_task() -> None:
    response = client.post("/task2plan", json={"task": "   "})

    assert response.status_code == 422


def test_task2plan_accepts_context_and_constraints() -> None:
    response = client.post(
        "/task2plan",
        json={
            "task": "Plan a customer onboarding handoff.",
            "context": "The handoff spans sales, support, and operations.",
            "constraints": {"deadline": "5 business days", "audience": "internal"},
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["meta"]["status"] == "ok"
    assert_valid_abstract_dstt(payload)


def test_milestones_only_reference_outputs_defined_in_same_segment() -> None:
    response = client.post(
        "/task2plan",
        json={"task": "Count the number of PDF files and image files in a directory."},
    )

    assert response.status_code == 200
    payload = response.json()

    for segment in payload["abstract_dstt"]["segments"]:
        outputs = {
            output_name
            for transition in segment["transitions"]
            for output_name in transition["outputs"]
        }
        assert set(segment["milestone"]).issubset(outputs)
