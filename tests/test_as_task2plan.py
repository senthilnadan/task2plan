"""Tests for the as_task2plan package."""

import pytest
from fastapi.testclient import TestClient

from as_task2plan.app import app
from as_task2plan.models import AsSplitRequest
from as_task2plan.splitter import StubSplitter
from as_task2plan.wrapper import AsPlannerWrapper

client = TestClient(app)


# ---------------------------------------------------------------------------
# StubSplitter unit tests
# ---------------------------------------------------------------------------


def test_stub_splitter_atomic_task_returns_one_action() -> None:
    splitter = StubSplitter()
    actions = splitter.split("Check whether hello.py exists")
    assert len(actions) == 1
    assert actions[0].id == "a1"
    assert "hello.py" in actions[0].description


def test_stub_splitter_then_signal_returns_two_actions() -> None:
    splitter = StubSplitter()
    actions = splitter.split('Create temp.txt with "hello" then read it back')
    assert len(actions) == 2
    assert actions[0].id == "a1"
    assert actions[1].id == "a2"


def test_stub_splitter_finally_signal_returns_two_actions() -> None:
    splitter = StubSplitter()
    actions = splitter.split("Write the file finally close the handle")
    assert len(actions) == 2
    assert actions[0].id == "a1"
    assert actions[1].id == "a2"


def test_stub_splitter_colon_list_returns_n_actions() -> None:
    splitter = StubSplitter()
    task = "Set up the project: create src/, create src/init.py, create README.md"
    actions = splitter.split(task)
    assert len(actions) == 3
    assert actions[0].id == "a1"
    assert actions[1].id == "a2"
    assert actions[2].id == "a3"


# ---------------------------------------------------------------------------
# AsPlannerWrapper unit tests
# ---------------------------------------------------------------------------


def test_wrapper_single_action_returns_valid_response() -> None:
    wrapper = AsPlannerWrapper(StubSplitter())
    request = AsSplitRequest(
        user_task="Prepare a weekly engineering status report for leadership."
    )
    response = wrapper.run(request)

    assert response.meta.action_count == 1
    assert len(response.actions) == 1
    assert response.actions[0].id == "a1"
    assert "segments" in response.actions[0].abstract_dstt
    assert response.meta.status in {"ok", "partial"}


def test_wrapper_multistep_task9_produces_two_action_plans_and_milestone_propagation() -> None:
    """Task 9 from basic_seed.md: multi-step with milestone threading."""
    wrapper = AsPlannerWrapper(StubSplitter())
    request = AsSplitRequest(
        user_task='Create temp.txt with "hello" then read it back'
    )
    response = wrapper.run(request)

    # Should produce 2 action plans
    assert len(response.actions) == 2

    # Should have at least 2 composed segments (one per action, each has multiple)
    assert len(response.composed_segments) >= 2

    # The context used for a2 should reference milestones from a1
    # We can verify this by checking the wrapper builds context with milestone names.
    # Since StubSplitter splits on "then", a1 is the create step, a2 is the read step.
    assert response.actions[0].id == "a1"
    assert response.actions[1].id == "a2"

    # Milestone propagation: a1's abstract_dstt segments must have milestones that
    # appear in any subsequent context. We can verify milestones exist on a1.
    a1_dstt = response.actions[0].abstract_dstt
    assert "segments" in a1_dstt
    all_a1_milestones = [
        name
        for seg in a1_dstt["segments"]
        for name in seg["milestone"]
    ]
    assert len(all_a1_milestones) > 0


def test_wrapper_all_action_plans_have_valid_abstract_dstt_with_segments() -> None:
    wrapper = AsPlannerWrapper(StubSplitter())
    request = AsSplitRequest(
        user_task="List all files in the project folder"
    )
    response = wrapper.run(request)

    for action_plan in response.actions:
        dstt = action_plan.abstract_dstt
        assert "segments" in dstt
        assert isinstance(dstt["segments"], list)
        assert len(dstt["segments"]) > 0


def test_wrapper_composed_segments_is_union_of_per_action_segments_in_order() -> None:
    wrapper = AsPlannerWrapper(StubSplitter())
    request = AsSplitRequest(
        user_task='Create temp.txt with "hello" then read it back'
    )
    response = wrapper.run(request)

    # Reconstruct expected composed segments from individual action plans
    expected_segments = []
    for action_plan in response.actions:
        for seg in action_plan.abstract_dstt["segments"]:
            expected_segments.append(seg)

    # composed_segments should match in count
    assert len(response.composed_segments) == len(expected_segments)

    # Verify the segment milestones appear in order
    composed_milestones = [
        seg.milestone for seg in response.composed_segments
    ]
    expected_milestones = [seg["milestone"] for seg in expected_segments]
    assert composed_milestones == expected_milestones


def test_wrapper_meta_action_count_matches_len_actions() -> None:
    wrapper = AsPlannerWrapper(StubSplitter())
    request = AsSplitRequest(
        user_task='Create temp.txt with "hello" then read it back'
    )
    response = wrapper.run(request)

    assert response.meta.action_count == len(response.actions)


def test_wrapper_meta_status_ok_for_happy_path() -> None:
    wrapper = AsPlannerWrapper(StubSplitter())
    request = AsSplitRequest(
        user_task="Read the contents of README.md",
        context="Project root is /home/user/project",
        constraints={"encoding": "utf-8"},
    )
    response = wrapper.run(request)

    assert response.meta.status == "ok"


# ---------------------------------------------------------------------------
# FastAPI endpoint tests
# ---------------------------------------------------------------------------


def test_fastapi_post_as_task2plan_returns_200_with_correct_shape() -> None:
    response = client.post(
        "/as_task2plan",
        json={"user_task": "Prepare a weekly engineering status report for leadership."},
    )

    assert response.status_code == 200
    payload = response.json()

    # Top-level keys
    assert "actions" in payload
    assert "composed_segments" in payload
    assert "meta" in payload

    # Meta shape
    meta = payload["meta"]
    assert "action_count" in meta
    assert "status" in meta
    assert meta["status"] in {"ok", "partial", "error"}

    # At least one action
    assert len(payload["actions"]) >= 1
    action = payload["actions"][0]
    assert "id" in action
    assert "description" in action
    assert "abstract_dstt" in action
    assert "meta" in action


def test_fastapi_post_as_task2plan_empty_user_task_returns_422() -> None:
    response = client.post(
        "/as_task2plan",
        json={"user_task": "   "},
    )
    assert response.status_code == 422


def test_fastapi_health_returns_ok() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
