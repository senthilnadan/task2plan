from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from task2plan.api.models import AbstractSegment, Meta


class ActionItem(BaseModel):
    id: str
    description: str


class AsSplitRequest(BaseModel):
    user_task: str = Field(..., min_length=1)
    context: str | None = None
    constraints: dict[str, Any] | None = None

    @field_validator("user_task")
    @classmethod
    def task_must_have_content(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("user_task must not be empty")
        return value.strip()

    @field_validator("context")
    @classmethod
    def normalize_context(cls, value: str | None) -> str | None:
        return value.strip() if value else value


class ActionPlanItem(BaseModel):
    id: str
    description: str
    abstract_dstt: dict[str, Any]
    meta: Meta


class AsMeta(BaseModel):
    action_count: int
    status: Literal["ok", "partial", "error"]
    failed_at: str | None = None
    detail: str | None = None


class AsSplitResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    actions: list[ActionPlanItem]
    composed_segments: list[AbstractSegment]
    meta: AsMeta
