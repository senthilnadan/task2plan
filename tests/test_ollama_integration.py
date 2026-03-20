import os

import httpx
import pytest
from fastapi.testclient import TestClient

from task2plan.api.app import app
from task2plan.config import settings
from task2plan.planning import service
from tests.helpers import assert_valid_abstract_dstt

client = TestClient(app)

OLLAMA_TEST_TASK = "Count the number of PDF files and image files in a directory."


def _integration_models() -> list[str]:
    configured = os.getenv("TASK2PLAN_OLLAMA_TEST_MODELS", "qwen2.5:7b")
    return [model.strip() for model in configured.split(",") if model.strip()]


def _ollama_available() -> bool:
    base_url = os.getenv("TASK2PLAN_OLLAMA_BASE_URL", "http://127.0.0.1:11434")
    try:
        response = httpx.get(f"{base_url}/api/tags", timeout=2.0)
        response.raise_for_status()
    except httpx.HTTPError:
        return False
    return True


@pytest.mark.integration
@pytest.mark.skipif(
    os.getenv("TASK2PLAN_RUN_OLLAMA_TEST") != "1",
    reason="Set TASK2PLAN_RUN_OLLAMA_TEST=1 to run local Ollama integration tests.",
)
@pytest.mark.skipif(not _ollama_available(), reason="Local Ollama server is not available.")
@pytest.mark.parametrize("ollama_model", _integration_models())
def test_task2plan_ollama_models_return_contract(monkeypatch, ollama_model: str) -> None:
    from task2plan.planning.providers import OllamaPlannerBackend

    monkeypatch.setattr(settings, "ollama_model", ollama_model)
    monkeypatch.setattr(
        settings,
        "ollama_base_url",
        os.getenv("TASK2PLAN_OLLAMA_BASE_URL", "http://127.0.0.1:11434"),
    )
    backend = OllamaPlannerBackend()
    monkeypatch.setattr(service.planner_service, "backend", backend)

    response = client.post("/task2plan", json={"task": OLLAMA_TEST_TASK})

    assert response.status_code == 200
    payload = response.json()
    assert payload["meta"]["model"] == ollama_model
    assert payload["meta"]["status"] in {"ok", "low_confidence"}
    assert_valid_abstract_dstt(payload)


@pytest.mark.integration
@pytest.mark.skipif(
    os.getenv("TASK2PLAN_RUN_OLLAMA_TEST") != "1",
    reason="Set TASK2PLAN_RUN_OLLAMA_TEST=1 to run local Ollama integration tests.",
)
@pytest.mark.skipif(not _ollama_available(), reason="Local Ollama server is not available.")
@pytest.mark.parametrize("ollama_model", _integration_models())
def test_task2plan_ollama_models_keep_milestones_consistent(monkeypatch, ollama_model: str) -> None:
    from task2plan.planning.providers import OllamaPlannerBackend

    monkeypatch.setattr(settings, "ollama_model", ollama_model)
    backend = OllamaPlannerBackend()
    monkeypatch.setattr(service.planner_service, "backend", backend)

    response = client.post("/task2plan", json={"task": OLLAMA_TEST_TASK})

    assert response.status_code == 200
    payload = response.json()

    for segment in payload["abstract_dstt"]["segments"]:
        outputs = {
            output_name
            for transition in segment["transitions"]
            for output_name in transition["outputs"]
        }
        assert set(segment["milestone"]).issubset(outputs)
