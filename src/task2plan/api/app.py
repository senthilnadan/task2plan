from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from task2plan import __version__
from task2plan.api.models import ErrorResponse, TaskRequest, TaskResponse
from task2plan.config import settings
from task2plan.planning.service import planner_service

app = FastAPI(title="task2plan", version=__version__)


@app.exception_handler(Exception)
async def internal_error_handler(_: Request, exc: Exception) -> JSONResponse:
    error = ErrorResponse(error="internal_error", detail=str(exc))
    return JSONResponse(status_code=500, content=error.model_dump())


@app.exception_handler(RequestValidationError)
async def validation_error_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(status_code=422, content={"detail": jsonable_encoder(exc.errors())})


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/version")
async def version() -> dict[str, str]:
    return {
        "service": settings.service_name,
        "version": __version__,
        "model": settings.model_name,
    }


@app.post("/task2plan", response_model=TaskResponse)
async def task2plan(request: TaskRequest) -> TaskResponse:
    return planner_service.build_plan(request)
