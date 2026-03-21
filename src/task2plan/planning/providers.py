from abc import ABC, abstractmethod

import dspy

from task2plan.api.models import AbstractDSTT, AbstractSegment, AbstractTransition, TaskRequest
from task2plan.config import settings
from task2plan.planning.dspy_module import (
    FEASIBILITY_INSTRUCTIONS,
    Task2PlanChainOfThought,
)


class PlannerBackend(ABC):
    @property
    @abstractmethod
    def model_name(self) -> str:
        raise NotImplementedError

    @abstractmethod
    def generate_abstract_dstt(self, request: TaskRequest) -> AbstractDSTT:
        raise NotImplementedError


class StubPlannerBackend(PlannerBackend):
    @property
    def model_name(self) -> str:
        return settings.model_name

    def generate_abstract_dstt(self, request: TaskRequest) -> AbstractDSTT:
        task = request.task.strip()
        normalized_task = _slug(task)
        task_focus = _focus_slug(task)
        base_skills = ["programmer", "software_engineer"]
        task_resources = _infer_resources(task, request.context)
        task_intent_output = f"{task_focus}_intent"
        expected_outcome_output = f"{task_focus}_expected_outcome"
        constraint_profile_output = f"{task_focus}_constraint_profile"
        ambiguity_notes_output = f"{task_focus}_ambiguity_notes"

        return AbstractDSTT(
            segments=[
                AbstractSegment(
                    transitions=[
                        AbstractTransition(
                            id="t1",
                            tool=f"derive_{task_focus}_intent",
                            inputs=["task_description", "context_notes"],
                            outputs=[task_intent_output, expected_outcome_output],
                            output_type={
                                task_intent_output: "abstract_goal_statement",
                                expected_outcome_output: "abstract_artifact_description",
                            },
                            complexityTime="O(n)",
                            complexitySpace="O(n)",
                            skill_required=base_skills,
                            resource_required=[],
                        ),
                        AbstractTransition(
                            id="t2",
                            tool=f"extract_{task_focus}_constraints",
                            inputs=[
                                task_intent_output,
                                expected_outcome_output,
                                "constraint_spec",
                            ],
                            outputs=[constraint_profile_output, ambiguity_notes_output],
                            output_type={
                                constraint_profile_output: "abstract_constraint_set",
                                ambiguity_notes_output: "list<string>",
                            },
                            complexityTime="O(n)",
                            complexitySpace="O(n)",
                            skill_required=base_skills,
                            resource_required=[],
                        ),
                    ],
                    milestone=[
                        task_intent_output,
                        expected_outcome_output,
                        constraint_profile_output,
                        ambiguity_notes_output,
                    ],
                ),
                AbstractSegment(
                    transitions=[
                        AbstractTransition(
                            id="t3",
                            tool=f"compose_{normalized_task}_dstt",
                            inputs=[
                                task_intent_output,
                                expected_outcome_output,
                                constraint_profile_output,
                                ambiguity_notes_output,
                            ],
                            outputs=["abstract_task_plan"],
                            output_type={
                                "abstract_task_plan": "abstract_dstt_segment_sequence"
                            },
                            complexityTime="O(n)",
                            complexitySpace="O(n)",
                            skill_required=base_skills + ["system_administrator"],
                            resource_required=task_resources,
                        )
                    ],
                    milestone=["abstract_task_plan"],
                ),
            ]
        )


class OllamaPlannerBackend(PlannerBackend):
    def __init__(self) -> None:
        self.program = Task2PlanChainOfThought(
            self._build_reasoning_lm(),
            self._build_formatting_lm(),
        )

    @property
    def model_name(self) -> str:
        return (
            f"reasoning={settings.ollama_reasoning_model};"
            f"formatting={settings.ollama_formatting_model}"
        )

    def generate_abstract_dstt(self, request: TaskRequest) -> AbstractDSTT:
        return self.program.generate_abstract_dstt(request)

    def _build_reasoning_lm(self) -> dspy.LM:
        return dspy.LM(
            f"openai/{settings.ollama_reasoning_model}",
            api_base=f"{settings.ollama_base_url}/v1",
            api_key="ollama",
            temperature=settings.model_temperature,
            max_tokens=2000,
            system=FEASIBILITY_INSTRUCTIONS,
        )

    def _build_formatting_lm(self) -> dspy.LM:
        return dspy.LM(
            f"openai/{settings.ollama_formatting_model}",
            api_base=f"{settings.ollama_base_url}/v1",
            api_key="ollama",
            temperature=settings.model_temperature,
            max_tokens=2000,
        )


class OpenAICompatiblePlannerBackend(PlannerBackend):
    def __init__(self) -> None:
        self.program = Task2PlanChainOfThought(
            self._build_reasoning_lm(),
            self._build_formatting_lm(),
        )

    @property
    def model_name(self) -> str:
        return (
            f"reasoning={settings.openai_reasoning_model};"
            f"formatting={settings.openai_formatting_model}"
        )

    def generate_abstract_dstt(self, request: TaskRequest) -> AbstractDSTT:
        return self.program.generate_abstract_dstt(request)

    def _build_reasoning_lm(self) -> dspy.LM:
        return dspy.LM(
            f"openai/{settings.openai_reasoning_model}",
            api_base=settings.openai_base_url,
            api_key=settings.openai_api_key or "openai-compatible",
            temperature=settings.model_temperature,
            max_tokens=2000,
            system=FEASIBILITY_INSTRUCTIONS,
        )

    def _build_formatting_lm(self) -> dspy.LM:
        return dspy.LM(
            f"openai/{settings.openai_formatting_model}",
            api_base=settings.openai_base_url,
            api_key=settings.openai_api_key or "openai-compatible",
            temperature=settings.model_temperature,
            max_tokens=2000,
        )


def build_backend() -> PlannerBackend:
    if settings.backend == "ollama":
        return OllamaPlannerBackend()
    if settings.backend == "openai_compatible":
        return OpenAICompatiblePlannerBackend()
    return StubPlannerBackend()


def _infer_resources(task: str, context: str | None) -> list[str]:
    text = f"{task} {context or ''}".lower()
    resources: list[str] = []
    if any(token in text for token in ["directory", "file", "pdf", "image"]):
        resources.append("filesystem")
    if any(token in text for token in ["customer", "report", "wiki"]):
        resources.append("business_context")
    return resources


def _slug(task: str) -> str:
    tokens = ["".join(ch for ch in part.lower() if ch.isalnum()) for part in task.split()]
    filtered = [token for token in tokens if token]
    return "_".join(filtered[:4]) or "task"


def _focus_slug(task: str) -> str:
    stopwords = {
        "a",
        "an",
        "and",
        "for",
        "in",
        "into",
        "of",
        "on",
        "or",
        "the",
        "to",
        "with",
    }
    tokens = ["".join(ch for ch in part.lower() if ch.isalnum()) for part in task.split()]
    filtered = [token for token in tokens if token and token not in stopwords]
    return "_".join(filtered[:3]) or _slug(task)
