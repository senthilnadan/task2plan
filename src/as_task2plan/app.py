from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

import dspy
from task2plan.api.models import ErrorResponse, TaskResponse

from as_task2plan import __version__
from as_task2plan.config import settings
from as_task2plan.models import AsSplitRequest
from as_task2plan.planner import SingleStepPlanner
from as_task2plan.splitter import LLMSplitter
from as_task2plan.wrapper import AsPlannerWrapper

app = FastAPI(title="as_task2plan", version=__version__)


def _bootstrap() -> AsPlannerWrapper:
    """Wire the LLM splitter and single-step planner from as_task2plan settings.

    All model choices are driven by AS_TASK2PLAN_* env vars — no hardcoded strings.
    """
    if settings.backend == "openai_compatible":
        api_base = settings.openai_base_url
        api_key = settings.openai_api_key or "openai-compatible"
    else:
        api_base = f"{settings.ollama_base_url}/v1"
        api_key = "ollama"

    splitter_lm = dspy.LM(
        f"openai/{settings.splitter_model}",
        api_base=api_base,
        api_key=api_key,
        temperature=settings.model_temperature,
        max_tokens=settings.splitter_max_tokens,
    )
    planner_lm = dspy.LM(
        f"openai/{settings.planner_model}",
        api_base=api_base,
        api_key=api_key,
        temperature=settings.model_temperature,
        max_tokens=settings.planner_max_tokens,
        cache=False,
    )

    return AsPlannerWrapper(LLMSplitter(splitter_lm), planner=SingleStepPlanner(planner_lm))


_wrapper = _bootstrap()


@app.exception_handler(Exception)
async def internal_error_handler(_: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(error="internal_error", detail=str(exc)).model_dump(),
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(status_code=422, content={"detail": jsonable_encoder(exc.errors())})


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/as_task2plan", response_model=TaskResponse)
async def as_task2plan(request: AsSplitRequest) -> TaskResponse:
    return _wrapper.run(request)
