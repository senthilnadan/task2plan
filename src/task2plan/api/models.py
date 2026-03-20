from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class TaskRequest(BaseModel):
    task: str = Field(..., min_length=1)
    context: str | None = None
    constraints: dict[str, Any] | None = None

    @field_validator("task")
    @classmethod
    def task_must_have_content(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("task must not be empty")
        return value.strip()

    @field_validator("context")
    @classmethod
    def normalize_context(cls, value: str | None) -> str | None:
        return value.strip() if value else value


class AbstractTransition(BaseModel):
    id: str
    tool: str
    inputs: list[str]
    input_type: dict[str, str]
    outputs: list[str]
    output_type: dict[str, str]
    complexityTime: str
    complexitySpace: str
    skill_required: list[str]
    resource_required: list[str]


class AbstractSegment(BaseModel):
    transitions: list[AbstractTransition]
    milestone: list[str]


class AbstractDSTT(BaseModel):
    segments: list[AbstractSegment]


class Meta(BaseModel):
    status: Literal["ok", "ambiguous", "low_confidence", "error"]
    model: str
    version: str
    detail: str | None = None


class TaskResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    abstract_dstt: AbstractDSTT
    meta: Meta


class ErrorResponse(BaseModel):
    error: str
    detail: str
