from fastapi.testclient import TestClient

from task2plan.api.app import app
from task2plan.api.models import AbstractDSTT, AbstractSegment, AbstractTransition
from task2plan.planning import service
from tests.helpers import assert_valid_abstract_dstt

client = TestClient(app)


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
    assert payload["meta"]["model"]


def test_task2plan_marks_ambiguous_when_task_is_too_short() -> None:
    response = client.post("/task2plan", json={"task": "Help"})

    assert response.status_code == 200
    payload = response.json()
    assert payload["meta"]["status"] == "ambiguous"
    assert_valid_abstract_dstt(payload)
    transitions = [
        transition
        for segment in payload["abstract_dstt"]["segments"]
        for transition in segment["transitions"]
    ]
    assert [transition["tool"] for transition in transitions] == [
        "getOrAskContextAndConstraints",
        "task2Plan",
    ]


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


def test_task2plan_stub_backend_derives_task_specific_preplanning_transitions() -> None:
    first_response = client.post(
        "/task2plan",
        json={"task": "Create a hello world python program in a file."},
    )
    second_response = client.post(
        "/task2plan",
        json={"task": "Design a weekly engineering status report format."},
    )

    assert first_response.status_code == 200
    assert second_response.status_code == 200

    first_payload = first_response.json()
    second_payload = second_response.json()

    first_transitions = first_payload["abstract_dstt"]["segments"][0]["transitions"]
    second_transitions = second_payload["abstract_dstt"]["segments"][0]["transitions"]

    first_tools = [transition["tool"] for transition in first_transitions]
    second_tools = [transition["tool"] for transition in second_transitions]

    assert first_tools != second_tools
    assert first_tools[0].startswith("derive_")
    assert first_tools[1].startswith("extract_")

    first_outputs = set(first_transitions[0]["outputs"] + first_transitions[1]["outputs"])
    first_milestones = set(first_payload["abstract_dstt"]["segments"][0]["milestone"])
    assert first_milestones.issubset(first_outputs)


def test_task2plan_returns_error_meta_when_backend_fails(monkeypatch) -> None:
    class BrokenBackend:
        model_name = "broken-backend"

        def generate_abstract_dstt(self, request):  # noqa: ANN001
            raise RuntimeError("backend unavailable")

    monkeypatch.setattr(service.planner_service, "backend", BrokenBackend())

    response = client.post(
        "/task2plan",
        json={"task": "Plan a customer onboarding handoff."},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["meta"]["status"] == "error"
    assert payload["abstract_dstt"]["segments"] == []


def test_task2plan_uses_backend_model_name(monkeypatch) -> None:
    class FakeBackend:
        model_name = "fake-local-model"

        def generate_abstract_dstt(self, request):  # noqa: ANN001
            return AbstractDSTT(
                segments=[
                    AbstractSegment(
                        transitions=[
                            AbstractTransition(
                                id="t1",
                                tool="derive_task_intent",
                                inputs=["task_description"],
                                outputs=["task_intent"],
                                output_type={"task_intent": "abstract_goal_statement"},
                                complexityTime="O(n)",
                                complexitySpace="O(n)",
                                skill_required=["programmer"],
                                resource_required=[],
                            )
                        ],
                        milestone=["task_intent"],
                    )
                ]
            )

    monkeypatch.setattr(service.planner_service, "backend", FakeBackend())

    response = client.post(
        "/task2plan",
        json={"task": "Prepare a weekly engineering status report for leadership."},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["meta"]["model"] == "fake-local-model"
