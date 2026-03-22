import json
import re
from abc import ABC, abstractmethod

import dspy

from as_task2plan.models import ActionItem

MAX_ACTIONS = 5

SPLITTER_PROMPT = """You are a task decomposition engine.

Split the given user task into a sequence of independent, ordered actions.

INPUT:
- user_task: {task}

GOAL:
Convert the task into a minimal list of atomic actions that must be executed in order.

RULES:
1. Each action must represent ONE operation.
2. Preserve execution order.
3. DO NOT merge multiple actions into one.
4. DO NOT invent actions not implied by the task.
5. Each action must be executable independently.
6. Use simple, clear language.
7. Max 5 actions.
8. If the task is already atomic -> return one action.

IMPORTANT:
- Split on words like: "then", "and then", "after", "before", "finally"
- Also split when multiple verbs imply sequential work

OUTPUT FORMAT (JSON ONLY):
{{
  "actions": [
    {{ "id": "a1", "description": "<single action>" }}
  ]
}}"""

# Matches explicit sequencing signal words used as connectors between clauses
_SIGNAL_RE = re.compile(
    r"(?:,\s*|\s+)(?:and\s+then|then|after\s+that|after|before|finally|next)(?:\s+|,\s*)",
    re.IGNORECASE,
)


class BaseSplitter(ABC):
    @abstractmethod
    def split(self, user_task: str) -> list[ActionItem]:
        ...


class StubSplitter(BaseSplitter):
    """Rule-based splitter for stub/test use. Handles explicit signal words and colon-introduced lists."""

    def split(self, user_task: str) -> list[ActionItem]:
        parts = self._on_signals(user_task)
        if len(parts) == 1:
            parts = self._on_colon_list(user_task)
        parts = [p for p in parts if p][:MAX_ACTIONS]
        return [ActionItem(id=f"a{i + 1}", description=p) for i, p in enumerate(parts)]

    def _on_signals(self, text: str) -> list[str]:
        parts = _SIGNAL_RE.split(text)
        return [p.strip() for p in parts if p.strip()]

    def _on_colon_list(self, text: str) -> list[str]:
        # "Set up the project: create src/, create README.md" → split on comma-list after colon
        m = re.match(r"^.+?:\s*(.+)$", text, re.DOTALL)
        if m:
            sub = [p.strip() for p in m.group(1).split(",") if p.strip()]
            if len(sub) > 1:
                return sub
        return [text.strip()]


class LLMSplitter(BaseSplitter):
    """LLM-backed splitter using the architect's reference prompt."""

    def __init__(self, lm: dspy.LM) -> None:
        self.lm = lm

    def split(self, user_task: str) -> list[ActionItem]:
        prompt = SPLITTER_PROMPT.replace("{task}", user_task)
        with dspy.context(lm=self.lm):
            completion = self.lm(messages=[{"role": "user", "content": prompt}])
        raw = completion[0] if isinstance(completion, list) and completion else str(completion)
        return self._parse(raw, fallback=user_task)

    def _parse(self, raw: str, fallback: str) -> list[ActionItem]:
        text = raw.strip()
        # Strip markdown fences
        if text.startswith("```"):
            text = text.strip("`")
            if text.lower().startswith("json"):
                text = text[4:].strip()
        # Extract JSON object
        first, last = text.find("{"), text.rfind("}")
        if first != -1 and last != -1 and first < last:
            text = text[first : last + 1]
        try:
            data = json.loads(text)
            items = data.get("actions", [])
            result = [
                ActionItem(id=a.get("id", f"a{i + 1}"), description=str(a["description"]).strip())
                for i, a in enumerate(items)
                if str(a.get("description", "")).strip()
            ]
            if result:
                return result[:MAX_ACTIONS]
        except (json.JSONDecodeError, KeyError, TypeError):
            pass
        # Fallback: treat whole task as atomic
        return [ActionItem(id="a1", description=fallback.strip())]
