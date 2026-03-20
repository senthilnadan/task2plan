from task2plan.api.models import (
    AbstractDSTT,
    AbstractSegment,
    AbstractTransition,
    Meta,
    TaskRequest,
    TaskResponse,
)
from task2plan.config import settings
from task2plan.planning.providers import build_backend


class PlannerService:
    def __init__(self) -> None:
        self.backend = build_backend()

    def build_plan(self, request: TaskRequest) -> TaskResponse:
        task = request.task.strip()
        if self._requires_context_and_constraints(task, request.context, request.constraints or {}):
            return TaskResponse(
                abstract_dstt=self._clarification_dstt(),
                meta=Meta(
                    status="ambiguous",
                    model=self.backend.model_name,
                    version=settings.prompt_version,
                    detail=(
                        "Ask for missing context and constraints with "
                        "getOrAskContextAndConstraints, then call task2Plan again."
                    ),
                ),
            )

        try:
            abstract_dstt = self.backend.generate_abstract_dstt(request)
        except Exception as exc:
            return TaskResponse(
                abstract_dstt=AbstractDSTT(segments=[]),
                meta=Meta(
                    status="error",
                    model=self.backend.model_name,
                    version=settings.prompt_version,
                    detail=f"Planner backend failure: {exc}",
                ),
            )

        detail = None
        status = "ok"
        if self._is_ambiguity_dstt(abstract_dstt):
            status = "ambiguous"
            detail = (
                "Ask for missing context and constraints with "
                "getOrAskContextAndConstraints, then call task2Plan again."
            )
        elif self._looks_low_confidence(task, request.context, request.constraints or {}):
            status = "low_confidence"
            detail = "The task can be abstracted, but key operational details were not provided."

        return TaskResponse(
            abstract_dstt=abstract_dstt,
            meta=Meta(
                status=status,
                model=self.backend.model_name,
                version=settings.prompt_version,
                detail=detail,
            ),
        )

    def _requires_context_and_constraints(
        self,
        task: str,
        context: str | None,
        constraints: dict[str, object],
    ) -> bool:
        return len(task.split()) < 5 and context is None and not constraints

    def _looks_low_confidence(
        self,
        task: str,
        context: str | None,
        constraints: dict[str, object],
    ) -> bool:
        return len(task.split()) < 8 and context is None and not constraints

    def _clarification_dstt(self) -> AbstractDSTT:
        return AbstractDSTT(
            segments=[
                AbstractSegment(
                    transitions=[
                        AbstractTransition(
                            id="t1",
                            tool="getOrAskContextAndConstraints",
                            inputs=["task"],
                            outputs=["context", "constraints"],
                            output_type={
                                "context": "task_execution_context",
                                "constraints": "task_execution_constraints",
                            },
                            complexityTime="O(1)",
                            complexitySpace="O(1)",
                            skill_required=["programmer", "software_engineer"],
                            resource_required=[],
                        )
                    ],
                    milestone=["context", "constraints"],
                ),
                AbstractSegment(
                    transitions=[
                        AbstractTransition(
                            id="t2",
                            tool="task2Plan",
                            inputs=["task", "context", "constraints"],
                            outputs=["refined_abstract_dstt"],
                            output_type={"refined_abstract_dstt": "abstract_dstt"},
                            complexityTime="O(n)",
                            complexitySpace="O(n)",
                            skill_required=[
                                "programmer",
                                "software_engineer",
                                "system_administrator",
                            ],
                            resource_required=[],
                        )
                    ],
                    milestone=["refined_abstract_dstt"],
                ),
            ]
        )

    def _is_ambiguity_dstt(self, abstract_dstt: AbstractDSTT) -> bool:
        if len(abstract_dstt.segments) < 2:
            return False
        first = abstract_dstt.segments[0].transitions
        second = abstract_dstt.segments[1].transitions
        if not first or not second:
            return False
        return (
            first[0].tool == "getOrAskContextAndConstraints"
            and second[0].tool == "task2Plan"
        )


planner_service = PlannerService()
