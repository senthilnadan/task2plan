from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

import dspy
from task2plan.api.models import ErrorResponse
from task2plan.config import settings

from as_task2plan import __version__
from task2plan.api.models import TaskResponse

from as_task2plan.models import AsSplitRequest
from as_task2plan.splitter import LLMSplitter, StubSplitter
from as_task2plan.wrapper import AsPlannerWrapper

app = FastAPI(title="as_task2plan", version=__version__)


def _build_wrapper() -> AsPlannerWrapper:
    if settings.backend == "ollama":
        lm = dspy.LM(
            f"openai/{settings.ollama_formatting_model}",
            api_base=f"{settings.ollama_base_url}/v1",
            api_key="ollama",
            temperature=settings.model_temperature,
            max_tokens=500,
        )
        return AsPlannerWrapper(LLMSplitter(lm))
    if settings.backend == "openai_compatible":
        lm = dspy.LM(
            f"openai/{settings.openai_formatting_model}",
            api_base=settings.openai_base_url,
            api_key=settings.openai_api_key or "openai-compatible",
            temperature=settings.model_temperature,
            max_tokens=500,
        )
        return AsPlannerWrapper(LLMSplitter(lm))
    return AsPlannerWrapper(StubSplitter())


_wrapper = _build_wrapper()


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
