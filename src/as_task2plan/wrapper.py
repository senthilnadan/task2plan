from task2plan.api.models import TaskRequest
from task2plan.planning.service import planner_service

from as_task2plan.models import (
    ActionPlanItem,
    AsMeta,
    AsSplitRequest,
    AsSplitResponse,
)
from as_task2plan.splitter import BaseSplitter


class AsPlannerWrapper:
    def __init__(self, splitter: BaseSplitter) -> None:
        self.splitter = splitter

    def run(self, request: AsSplitRequest) -> AsSplitResponse:
        actions = self.splitter.split(request.user_task)

        action_plans: list[ActionPlanItem] = []
        composed_segments = []
        # Milestone state: last-write-wins — only milestone output names are tracked
        milestone_state: dict[str, str] = {}

        for action in actions:
            context = self._build_context(milestone_state, request.context)
            task_request = TaskRequest(
                task=action.description,
                context=context,
                constraints=request.constraints,
            )

            response = planner_service.build_plan(task_request)

            action_plans.append(
                ActionPlanItem(
                    id=action.id,
                    description=action.description,
                    abstract_dstt=response.abstract_dstt.model_dump(),
                    meta=response.meta,
                )
            )

            if response.meta.status == "error":
                return AsSplitResponse(
                    actions=action_plans,
                    composed_segments=composed_segments,
                    meta=AsMeta(
                        action_count=len(actions),
                        status="partial",
                        failed_at=action.id,
                        detail=f"Planning failed at {action.id}: {response.meta.detail}",
                    ),
                )

            # Propagate milestone outputs — last-write-wins
            for segment in response.abstract_dstt.segments:
                for name in segment.milestone:
                    milestone_state[name] = name

            composed_segments.extend(response.abstract_dstt.segments)

        overall: str = "ok"
        if any(p.meta.status == "ambiguous" for p in action_plans):
            overall = "partial"

        return AsSplitResponse(
            actions=action_plans,
            composed_segments=composed_segments,
            meta=AsMeta(action_count=len(actions), status=overall),
        )

    def _build_context(
        self, milestone_state: dict[str, str], base_context: str | None
    ) -> str | None:
        parts: list[str] = []
        if base_context:
            parts.append(base_context)
        if milestone_state:
            names = ", ".join(milestone_state.keys())
            parts.append(f"Available from prior steps: {names}.")
        return " ".join(parts) if parts else None
