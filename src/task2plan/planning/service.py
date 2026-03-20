from task2plan.api.models import (
    AbstractDSTT,
    AbstractSegment,
    AbstractTransition,
    Meta,
    TaskRequest,
    TaskResponse,
)
from task2plan.config import settings


class PlannerService:
    def build_plan(self, request: TaskRequest) -> TaskResponse:
        task = request.task.strip()
        if len(task) < 8:
            return TaskResponse(
                abstract_dstt=AbstractDSTT(segments=[]),
                meta=Meta(
                    status="ambiguous",
                    model=settings.model_name,
                    version=settings.prompt_version,
                    detail="Task description is too short to derive a reliable abstract DSTT.",
                ),
            )

        segments = self._segments_for(task, request.context, request.constraints or {})
        detail = None
        status = "ok"
        if self._looks_underspecified(task, request.context, request.constraints or {}):
            status = "low_confidence"
            detail = "The task can be abstracted, but key operational details were not provided."

        return TaskResponse(
            abstract_dstt=AbstractDSTT(segments=segments),
            meta=Meta(
                status=status,
                model=settings.model_name,
                version=settings.prompt_version,
                detail=detail,
            ),
        )

    def _segments_for(
        self,
        task: str,
        context: str | None,
        constraints: dict[str, object],
    ) -> list[AbstractSegment]:
        normalized_task = self._slug(task)
        base_skills = ["programmer", "software_engineer"]
        task_resources = self._infer_resources(task, context)

        transition_1 = AbstractTransition(
            id="t1",
            tool="derive_task_intent",
            inputs=["task_description", "context_notes"],
            input_type={
                "task_description": "natural_language_task",
                "context_notes": "optional_natural_language_context",
            },
            outputs=["task_intent", "expected_outcome"],
            output_type={
                "task_intent": "abstract_goal_statement",
                "expected_outcome": "abstract_artifact_description",
            },
            complexityTime="O(n)",
            complexitySpace="O(n)",
            skill_required=base_skills,
            resource_required=[],
        )

        transition_2 = AbstractTransition(
            id="t2",
            tool="extract_task_constraints",
            inputs=["task_intent", "expected_outcome", "constraint_spec"],
            input_type={
                "task_intent": "abstract_goal_statement",
                "expected_outcome": "abstract_artifact_description",
                "constraint_spec": "constraint_map",
            },
            outputs=["constraint_profile", "ambiguity_notes"],
            output_type={
                "constraint_profile": "abstract_constraint_set",
                "ambiguity_notes": "list<string>",
            },
            complexityTime="O(n)",
            complexitySpace="O(n)",
            skill_required=base_skills,
            resource_required=[],
        )

        transition_3 = AbstractTransition(
            id="t3",
            tool=f"compose_{normalized_task}_dstt",
            inputs=["task_intent", "expected_outcome", "constraint_profile", "ambiguity_notes"],
            input_type={
                "task_intent": "abstract_goal_statement",
                "expected_outcome": "abstract_artifact_description",
                "constraint_profile": "abstract_constraint_set",
                "ambiguity_notes": "list<string>",
            },
            outputs=["abstract_task_plan"],
            output_type={"abstract_task_plan": "abstract_dstt_segment_sequence"},
            complexityTime="O(n)",
            complexitySpace="O(n)",
            skill_required=base_skills + ["system_administrator"],
            resource_required=task_resources,
        )

        return [
            AbstractSegment(
                transitions=[transition_1, transition_2],
                milestone=[
                    "task_intent",
                    "expected_outcome",
                    "constraint_profile",
                    "ambiguity_notes",
                ],
            ),
            AbstractSegment(
                transitions=[transition_3],
                milestone=["abstract_task_plan"],
            ),
        ]

    def _looks_underspecified(
        self,
        task: str,
        context: str | None,
        constraints: dict[str, object],
    ) -> bool:
        return len(task.split()) < 5 or (context is None and not constraints)

    def _infer_resources(self, task: str, context: str | None) -> list[str]:
        text = f"{task} {context or ''}".lower()
        resources: list[str] = []
        if "directory" in text or "file" in text or "pdf" in text or "image" in text:
            resources.append("filesystem")
        if "customer" in text or "report" in text or "wiki" in text:
            resources.append("business_context")
        return resources

    def _slug(self, task: str) -> str:
        tokens = ["".join(ch for ch in part.lower() if ch.isalnum()) for part in task.split()]
        filtered = [token for token in tokens if token]
        return "_".join(filtered[:4]) or "task"


planner_service = PlannerService()
