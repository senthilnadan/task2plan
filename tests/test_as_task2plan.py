"""Tests for the as_task2plan package."""

import pytest
from fastapi.testclient import TestClient

from as_task2plan.app import app
from as_task2plan.models import AsSplitRequest
from as_task2plan.splitter import StubSplitter
from as_task2plan.wrapper import AsPlannerWrapper
from task2plan.api.app import app as t2p_app
from task2plan.api.models import TaskRequest, TaskResponse
from task2plan.planning.service import planner_service

client = TestClient(app)
t2p_client = TestClient(t2p_app)


# ---------------------------------------------------------------------------
# StubSplitter unit tests
# ---------------------------------------------------------------------------


def test_stub_splitter_atomic_task_returns_one_action() -> None:
    actions = StubSplitter().split("Check whether hello.py exists")
    assert len(actions) == 1
    assert actions[0].id == "a1"
    assert "hello.py" in actions[0].description


def test_stub_splitter_then_signal_returns_two_actions() -> None:
    actions = StubSplitter().split('Create temp.txt with "hello" then read it back')
    assert len(actions) == 2
    assert actions[0].id == "a1"
    assert actions[1].id == "a2"


def test_stub_splitter_finally_signal_returns_two_actions() -> None:
    actions = StubSplitter().split("Write the file finally close the handle")
    assert len(actions) == 2


def test_stub_splitter_colon_list_returns_n_actions() -> None:
    actions = StubSplitter().split(
        "Set up the project: create src/, create src/init.py, create README.md"
    )
    assert len(actions) == 3
    assert [a.id for a in actions] == ["a1", "a2", "a3"]


def test_stub_splitter_max_five_actions() -> None:
    actions = StubSplitter().split(
        "Set up: create a/, create b/, create c/, create d/, create e/, create f/"
    )
    assert len(actions) <= 5


# ---------------------------------------------------------------------------
# AsPlannerWrapper — response shape matches TaskResponse
# ---------------------------------------------------------------------------


def test_wrapper_returns_task_response_shape() -> None:
    response = AsPlannerWrapper(StubSplitter()).run(
        AsSplitRequest(user_task="Read the contents of README.md")
    )
    assert isinstance(response, TaskResponse)
    assert hasattr(response, "abstract_dstt")
    assert hasattr(response, "meta")


def test_wrapper_abstract_dstt_has_segments() -> None:
    response = AsPlannerWrapper(StubSplitter()).run(
        AsSplitRequest(user_task="List all files in the project folder")
    )
    assert len(response.abstract_dstt.segments) > 0


def test_wrapper_meta_status_ok_for_single_atomic_task() -> None:
    response = AsPlannerWrapper(StubSplitter()).run(
        AsSplitRequest(user_task="Delete temp.txt")
    )
    assert response.meta.status == "ok"


def test_wrapper_meta_has_model_and_version() -> None:
    response = AsPlannerWrapper(StubSplitter()).run(
        AsSplitRequest(user_task="Read the contents of README.md")
    )
    assert response.meta.model
    assert response.meta.version


# ---------------------------------------------------------------------------
# AsPlannerWrapper — multi-step produces more segments than single-step
# ---------------------------------------------------------------------------


def test_wrapper_multistep_produces_more_segments_than_single_step() -> None:
    """Task 9 from basic_seed.md — two atomic actions → more composed segments."""
    single = AsPlannerWrapper(StubSplitter()).run(
        AsSplitRequest(user_task="Create temp.txt with hello")
    )
    multi = AsPlannerWrapper(StubSplitter()).run(
        AsSplitRequest(user_task='Create temp.txt with "hello" then read it back')
    )
    assert len(multi.abstract_dstt.segments) > len(single.abstract_dstt.segments)


def test_wrapper_task11_folder_then_file_produces_chained_segments() -> None:
    """Task 11: Create a folder, then create a file inside it."""
    response = AsPlannerWrapper(StubSplitter()).run(
        AsSplitRequest(user_task="Create a folder, then create a file inside it")
    )
    assert len(response.abstract_dstt.segments) >= 2
    assert response.meta.status == "ok"


def test_wrapper_task16_subtask_colon_list_produces_three_sets_of_segments() -> None:
    """Task 16: Set up the project — three atomic actions via colon-list split."""
    response = AsPlannerWrapper(StubSplitter()).run(
        AsSplitRequest(
            user_task="Set up the project: create src/, create src/init.py, create README.md"
        )
    )
    assert len(response.abstract_dstt.segments) >= 3
    assert response.meta.status == "ok"


# ---------------------------------------------------------------------------
# Benchmark: as_task2plan vs task2plan on multi-step tasks
# ---------------------------------------------------------------------------


MULTI_STEP_TASKS = [
    ('Create temp.txt with "hello" then read it back', "task_9"),
    ("Create a folder, then create a file inside it", "task_11"),
    (
        "Set up the project: create src/, create src/init.py, create README.md",
        "task_16",
    ),
]


@pytest.mark.parametrize("task,label", MULTI_STEP_TASKS)
def test_benchmark_as_task2plan_vs_task2plan_segment_count(task: str, label: str) -> None:
    """
    as_task2plan must produce more segments than task2plan for multi-step tasks.
    task2plan collapses multi-step tasks (known failures: tests 09, 11, 12).
    as_task2plan chains one task2plan call per atomic action → more segments.
    """
    t2p_response = planner_service.build_plan(TaskRequest(task=task))
    as_response = AsPlannerWrapper(StubSplitter()).run(AsSplitRequest(user_task=task))

    t2p_segments = len(t2p_response.abstract_dstt.segments)
    as_segments = len(as_response.abstract_dstt.segments)

    # as_task2plan must produce strictly more segments for multi-step tasks
    assert as_segments > t2p_segments, (
        f"[{label}] as_task2plan ({as_segments} segs) should exceed "
        f"task2plan ({t2p_segments} segs) for multi-step task: {task!r}"
    )


# ---------------------------------------------------------------------------
# FastAPI endpoint
# ---------------------------------------------------------------------------


def test_fastapi_post_as_task2plan_returns_200_with_task_response_shape() -> None:
    response = client.post(
        "/as_task2plan",
        json={"user_task": "Read the contents of README.md"},
    )
    assert response.status_code == 200
    payload = response.json()
    assert "abstract_dstt" in payload
    assert "segments" in payload["abstract_dstt"]
    assert "meta" in payload
    assert payload["meta"]["status"] in {"ok", "ambiguous", "low_confidence", "error"}
    assert "model" in payload["meta"]
    assert "version" in payload["meta"]


def test_fastapi_post_as_task2plan_multistep_returns_multiple_segments() -> None:
    response = client.post(
        "/as_task2plan",
        json={"user_task": 'Create temp.txt with "hello" then read it back'},
    )
    assert response.status_code == 200
    segments = response.json()["abstract_dstt"]["segments"]
    assert len(segments) >= 2


def test_fastapi_post_as_task2plan_empty_user_task_returns_422() -> None:
    response = client.post("/as_task2plan", json={"user_task": "   "})
    assert response.status_code == 422


def test_fastapi_health_returns_ok() -> None:
    assert client.get("/health").json() == {"status": "ok"}


# ---------------------------------------------------------------------------
# Verify task2plan is untouched — its own endpoint still works
# ---------------------------------------------------------------------------


def test_task2plan_endpoint_unaffected() -> None:
    response = t2p_client.post("/task2plan", json={"task": "Read the contents of README.md"})
    assert response.status_code == 200
    payload = response.json()
    assert "abstract_dstt" in payload
    assert "meta" in payload
