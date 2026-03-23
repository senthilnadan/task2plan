"""Single-step planner for as_task2plan.

Bypasses task2plan's two-step feasibility-check + formatting chain.
Each incoming action is already atomic (guaranteed by the splitter),
so a single prompt is sufficient to produce the abstract DSTT.
"""

from __future__ import annotations

import json
from ast import literal_eval

import dspy

from task2plan.api.models import AbstractDSTT, Meta, TaskRequest, TaskResponse
from task2plan.config import settings

SINGLE_STEP_PROMPT = """You are a systems planner. Convert the atomic task into an abstract DSTT plan.

Task: {task}
Context: {context}
Constraints: {constraints}

Rules:
- One segment, one or more transitions.
- Each transition: one tool, concrete task-specific name, inputs → outputs.
- Tool names, input names, output names must be semantically derived from the task.
- Transition inputs must come from the task context or outputs of prior transitions.
- Final milestone must be the result the task produces.
- Estimate Big-O time and space complexity.
- Provide realistic human skill roles.
- Declare resource_required: [] or subset of [filesystem, network, cpu_execution, database, external_api, human_input, shell].
- Do NOT use placeholder names (abstract_operation, x, y, input, output, role1).

Output JSON only:
{"segments": [{"transitions": [{"id": "t1", "tool": "...", "inputs": [...], "outputs": [...], "output_type": {...}, "complexityTime": "O(...)", "complexitySpace": "O(...)", "skill_required": [...], "resource_required": [...]}], "milestone": [...]}]}"""


class SingleStepPlanner:
    """Direct single-prompt DSTT planner — no feasibility pre-check."""

    def __init__(self, lm: dspy.LM) -> None:
        self.lm = lm

    @property
    def model_name(self) -> str:
        return getattr(self.lm, "model", "unknown").removeprefix("openai/")

    def build_plan(self, request: TaskRequest) -> TaskResponse:
        context = request.context or "none"
        constraints = json.dumps(request.constraints or {}, sort_keys=True)
        prompt = (
            SINGLE_STEP_PROMPT
            .replace("{task}", request.task)
            .replace("{context}", context)
            .replace("{constraints}", constraints)
        )

        try:
            with dspy.context(lm=self.lm):
                completion = self.lm(messages=[{"role": "user", "content": prompt}])
            first = completion[0] if isinstance(completion, list) and completion else completion
            raw = first.get("text", str(first)) if isinstance(first, dict) else str(first)
            abstract_dstt = self._parse(raw)
        except Exception as exc:
            return TaskResponse(
                abstract_dstt=AbstractDSTT(segments=[]),
                meta=Meta(
                    status="error",
                    model=self.model_name,
                    version=settings.prompt_version,
                    detail=f"Single-step planner failure: {exc}",
                ),
            )

        return TaskResponse(
            abstract_dstt=abstract_dstt,
            meta=Meta(
                status="ok",
                model=self.model_name,
                version=settings.prompt_version,
            ),
        )

    def _parse(self, raw: str) -> AbstractDSTT:
        text = raw.strip()
        if text.startswith("```"):
            text = text.strip("`")
            if text.lower().startswith("json"):
                text = text[4:].strip()
        first, last = text.find("{"), text.rfind("}")
        if first != -1 and last != -1 and first < last:
            text = text[first: last + 1]
        for parser in (json.loads, literal_eval):
            try:
                data = parser(text)
                if isinstance(data, dict):
                    data = self._normalise(data)
                    return AbstractDSTT.model_validate(data)
            except Exception:
                pass
        raise ValueError(f"Could not parse DSTT from model output: {raw[:200]!r}")

    def _normalise(self, data: dict) -> dict:
        if "abstract_dstt" in data and isinstance(data["abstract_dstt"], dict):
            data = data["abstract_dstt"]
        if "segments" not in data:
            raise ValueError("No 'segments' key in model output.")
        for seg in data.get("segments", []):
            # milestone: string → list
            if isinstance(seg.get("milestone"), str):
                seg["milestone"] = [seg["milestone"]] if seg["milestone"] else []
            for t in seg.get("transitions", []):
                # output_type keys must match output names; remap generic keys
                outputs = t.get("outputs", [])
                ot = t.get("output_type", {})
                if ot and outputs:
                    remapped = {}
                    ot_values = list(ot.values())
                    for i, out in enumerate(outputs):
                        remapped[out] = ot_values[i] if i < len(ot_values) else "unknown"
                    t["output_type"] = remapped
        return data
