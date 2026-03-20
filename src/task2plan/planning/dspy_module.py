import json
from ast import literal_eval
from pathlib import Path

import dspy

from task2plan.api.models import AbstractDSTT, AbstractSegment, AbstractTransition, TaskRequest

FEASIBILITY_PROMPT_PATH = Path(__file__).resolve().parents[3] / "prompts" / "feasibility_check.md"
DIRECT_PROMPT_SPEC_PATH = Path(__file__).resolve().parents[3] / "task2Plan_prompt_spec.md"
FEASIBILITY_INSTRUCTIONS = FEASIBILITY_PROMPT_PATH.read_text(encoding="utf-8")

class TaskFeasibilitySignature(dspy.Signature):
    task = dspy.InputField(desc="User task text.")
    context = dspy.InputField(desc="Optional task context as text.")
    constraints = dspy.InputField(desc="Optional task constraints as JSON text.")
    feasibility = dspy.OutputField(desc="Either `feasible` or `needs_clarification`.")
    ambiguities_to_resolve = dspy.OutputField(
        desc="List ambiguities to resolve, or `none` when the task is feasible."
    )
    clarification_questions = dspy.OutputField(
        desc="List clarification questions, or `none` when the task is feasible."
    )
    rationale = dspy.OutputField(desc="Short planner rationale.")


class Task2PlanChainOfThought(dspy.Module):
    def __init__(self, reasoning_lm: dspy.LM, formatting_lm: dspy.LM):
        super().__init__()
        self.reasoning_lm = reasoning_lm
        self.formatting_lm = formatting_lm
        self.feasibility_checker = dspy.ChainOfThought(TaskFeasibilitySignature)
        self.optimizer = None

    def generate_abstract_dstt(self, request: TaskRequest) -> AbstractDSTT:
        context = request.context or "none"
        constraints = json.dumps(request.constraints or {}, sort_keys=True)

        with dspy.context(lm=self.reasoning_lm):
            feasibility_result = self.feasibility_checker(
                task=request.task,
                context=context,
                constraints=constraints,
                instructions=FEASIBILITY_INSTRUCTIONS,
            )
            if self._needs_clarification(feasibility_result.feasibility):
                return self._build_ambiguity_dstt(
                    self._normalize_list_field(feasibility_result.ambiguities_to_resolve),
                    self._normalize_list_field(feasibility_result.clarification_questions),
                )

        summary = {
            "feasibility": str(feasibility_result.feasibility),
            "ambiguities_to_resolve": feasibility_result.ambiguities_to_resolve,
            "clarification_questions": feasibility_result.clarification_questions,
            "rationale": str(feasibility_result.rationale),
        }
        return self.bootstrap_direct_abstract_dstt(request, feasibility_summary=summary)

    def bootstrap_direct_abstract_dstt(
        self,
        request: TaskRequest,
        feasibility_summary: dict | None = None,
    ) -> AbstractDSTT:
        context = request.context or "none"
        constraints = json.dumps(request.constraints or {}, sort_keys=True)
        prompt_text = self._materialize_direct_prompt(
            task=request.task,
            context=context,
            constraints=constraints,
            feasibility_summary=feasibility_summary,
        )

        with dspy.context(lm=self.formatting_lm):
            completion = self.formatting_lm(
                messages=[{"role": "user", "content": prompt_text}]
            )
        raw = completion[0] if isinstance(completion, list) and completion else str(completion)

        parsed = self._parse_output_payload(raw)
        parsed = self._normalize_output(parsed)
        return AbstractDSTT.model_validate(parsed)

    def _materialize_direct_prompt(
        self,
        task: str,
        context: str,
        constraints: str,
        feasibility_summary: dict | None,
    ) -> str:
        prompt_spec = DIRECT_PROMPT_SPEC_PATH.read_text(encoding="utf-8")
        sections: list[str] = []
        if feasibility_summary is not None:
            sections.append("Feasibility summary for this task:")
            sections.append(json.dumps(feasibility_summary, indent=2, default=str))
        sections.append(f"Task: {task}")
        sections.append(f"Context: {context}")
        sections.append(f"Constraints: {constraints}")
        sections.append(prompt_spec)
        sections.append("Return JSON only with top-level key `segments`.")
        sections.append(
            "Do not return wrapper keys such as `version`, `tasks`, `path`, `method`, or"
            " OpenAPI route specs."
        )
        return "\n\n".join(sections)

    def _needs_clarification(self, feasibility: str) -> bool:
        normalized = feasibility.strip().lower()
        return "needs_clarification" in normalized or "clarification" in normalized

    def _normalize_list_field(self, value: object) -> list[str]:
        if isinstance(value, list):
            return [str(item) for item in value]
        if isinstance(value, str):
            text = value.strip()
            if not text or text.lower() == "none":
                return []
            try:
                parsed = literal_eval(text)
            except (ValueError, SyntaxError):
                return [text]
            if isinstance(parsed, list):
                return [str(item) for item in parsed]
            return [str(parsed)]
        return [str(value)]

    def _parse_output_payload(self, value: object) -> dict:
        if isinstance(value, dict):
            return value
        if isinstance(value, str):
            text = value.strip()
            if text.startswith("```"):
                text = text.strip("`")
                if text.lower().startswith("json"):
                    text = text[4:].strip()
            candidates = [text]
            first = text.find("{")
            last = text.rfind("}")
            if first != -1 and last != -1 and first < last:
                candidates.append(text[first : last + 1])
            for candidate in candidates:
                try:
                    parsed_json = json.loads(candidate)
                    if isinstance(parsed_json, dict):
                        return parsed_json
                except json.JSONDecodeError:
                    pass
                try:
                    parsed_py = literal_eval(candidate)
                    if isinstance(parsed_py, dict):
                        return parsed_py
                except (ValueError, SyntaxError):
                    pass
        raise ValueError("Model output was not a parseable abstract DSTT object.")

    def _build_ambiguity_dstt(
        self,
        ambiguities_to_resolve: list[str],
        clarification_questions: list[str],
    ) -> AbstractDSTT:
        normalized_ambiguities = ambiguities_to_resolve or ["missing_context_and_constraints"]
        normalized_questions = clarification_questions or [
            "What additional context and constraints are required to continue?"
        ]
        question_artifacts = [
            self._slug_artifact(f"question_{question}") for question in normalized_questions
        ]
        answer_artifacts = [
            self._slug_artifact(f"answer_{question}") for question in normalized_questions
        ]
        return AbstractDSTT(
            segments=[
                AbstractSegment(
                    transitions=[
                        AbstractTransition(
                            id="t1",
                            tool="getOrAskContextAndConstraints",
                            inputs=["task", *normalized_ambiguities, *question_artifacts],
                            outputs=[
                                *answer_artifacts,
                                "resolved_context",
                                "resolved_constraints",
                            ],
                            output_type={
                                **{
                                    artifact: "clarification_answer"
                                    for artifact in answer_artifacts
                                },
                                "resolved_context": "task_execution_context",
                                "resolved_constraints": "task_execution_constraints",
                            },
                            complexityTime="O(1)",
                            complexitySpace="O(1)",
                            skill_required=["programmer", "software_engineer"],
                            resource_required=["human_input"],
                        )
                    ],
                    milestone=["resolved_context", "resolved_constraints"],
                ),
                AbstractSegment(
                    transitions=[
                        AbstractTransition(
                            id="t2",
                            tool="task2Plan",
                            inputs=["task", "resolved_context", "resolved_constraints"],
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

    def _slug_artifact(self, value: str) -> str:
        token = "".join(ch.lower() if ch.isalnum() else "_" for ch in value)
        compact = "_".join(part for part in token.split("_") if part)
        return compact or "artifact"

    def _normalize_output(self, parsed: dict) -> dict:
        if "segments" in parsed:
            return parsed
        if "abstract_dstt" in parsed and isinstance(parsed["abstract_dstt"], dict):
            return parsed["abstract_dstt"]
        if "plan" in parsed and isinstance(parsed["plan"], dict):
            return parsed["plan"]
        raise ValueError(
            "Model output did not contain a top-level abstract DSTT `segments` object."
        )
