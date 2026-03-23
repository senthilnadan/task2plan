import json
import re
from abc import ABC, abstractmethod

import dspy

from as_task2plan.models import ActionItem

MAX_ACTIONS = 5

SPLITTER_PROMPT = """You are a task decomposition engine. Output JSON only. No explanation.

Split the task into ordered atomic actions.

TASK: {task}

SPLITTING RULES:
- Split on: "then", "and then", "after", "before", "finally", "next"
- Split when one action produces output that the next action uses (e.g. "run X and write its output to Y" → two actions)
- Split comma-separated steps (e.g. "create A, create B, create C" → three actions)
- Do NOT split if the task is a single operation (e.g. "delete file.txt" → one action)
- Do NOT invent steps not stated in the task
- Maximum 5 actions

OUTPUT (JSON ONLY, no markdown, no explanation):
{"actions": [{"id": "a1", "description": "..."}, {"id": "a2", "description": "..."}]}"""

# Matches explicit sequencing signal words used as connectors between clauses
_SIGNAL_RE = re.compile(
    r"(?:,\s*|\s+)(?:and\s+then|then|after\s+that|after|before|finally|next)(?:\s+|,\s*)",
    re.IGNORECASE,
)


class BaseSplitter(ABC):
    @property
    def model_name(self) -> str:
        return "stub"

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

    @property
    def model_name(self) -> str:
        return getattr(self.lm, "model", "unknown").removeprefix("openai/")

    def split(self, user_task: str) -> list[ActionItem]:
        prompt = SPLITTER_PROMPT.replace("{task}", user_task)
        with dspy.context(lm=self.lm):
            completion = self.lm(messages=[{"role": "user", "content": prompt}])
        first = completion[0] if isinstance(completion, list) and completion else completion
        raw = first.get("text", str(first)) if isinstance(first, dict) else str(first)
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
