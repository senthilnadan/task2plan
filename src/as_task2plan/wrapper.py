from task2plan.api.models import AbstractDSTT, Meta, TaskRequest, TaskResponse
from task2plan.config import settings
from task2plan.planning.service import planner_service

from as_task2plan.models import ActionItem, AsSplitRequest
from as_task2plan.splitter import BaseSplitter


class AsPlannerWrapper:
    def __init__(self, splitter: BaseSplitter) -> None:
        self.splitter = splitter

    def run(self, request: AsSplitRequest) -> TaskResponse:
        actions = self.splitter.split(request.user_task)

        composed_segments = []
        # Milestone state: last-write-wins — only milestone output names are tracked
        milestone_state: dict[str, str] = {}
        overall_status = "ok"

        for action in actions:
            context = self._build_context(milestone_state, request.context, request.user_task)
            task_request = TaskRequest(
                task=action.description,
                context=context,
                constraints=request.constraints,
            )

            response = planner_service.build_plan(task_request)

            if response.meta.status == "error":
                return TaskResponse(
                    abstract_dstt=AbstractDSTT(segments=composed_segments),
                    meta=Meta(
                        status="error",
                        model=settings.model_name,
                        version=settings.prompt_version,
                        detail=f"Planning failed at {action.id} ({action.description!r}): "
                               f"{response.meta.detail}",
                    ),
                )

            if response.meta.status == "ambiguous":
                overall_status = "ambiguous"

            # Propagate milestone outputs — last-write-wins
            for segment in response.abstract_dstt.segments:
                for name in segment.milestone:
                    milestone_state[name] = name

            composed_segments.extend(response.abstract_dstt.segments)

        return TaskResponse(
            abstract_dstt=AbstractDSTT(segments=composed_segments),
            meta=Meta(
                status=overall_status,
                model=settings.model_name,
                version=settings.prompt_version,
            ),
        )

    def _build_context(
        self,
        milestone_state: dict[str, str],
        base_context: str | None,
        user_task: str,
    ) -> str:
        parts: list[str] = [f"Parent task: {user_task}."]
        if base_context:
            parts.append(base_context)
        if milestone_state:
            names = ", ".join(milestone_state.keys())
            parts.append(f"Available from prior steps: {names}.")
        return " ".join(parts)
