from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from starlette.concurrency import run_in_threadpool

from app.api.deps import Services
from app.api.error_handlers import register_error_handlers
from app.api.routes import answers, auth, documents, search, writers
from app.api.schemas.errors import ErrorResponse
from app.telemetry import CallerMiddleware


def new_api(services: Services, on_shutdown: Callable[[], None] = lambda: None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield
        await run_in_threadpool(on_shutdown)

    app = FastAPI(
        title="Best Practices RAG",
        responses={"4XX": {"model": ErrorResponse}, "5XX": {"model": ErrorResponse}},
        lifespan=lifespan,
        # Only the server span, which is then the current one in dependencies. Its operation
        # spans would show every 401 as an error, and error_handlers.py already logs failures.
        telemetry={"operation_spans": False, "logs": False, "auto_configure": False},
    )
    app.add_middleware(CallerMiddleware)
    app.state.services = services
    register_error_handlers(app)

    v1 = APIRouter(prefix="/v1")
    v1.include_router(auth.router)
    v1.include_router(documents.router)
    v1.include_router(writers.router)
    v1.include_router(search.router)
    v1.include_router(answers.router)
    app.include_router(v1)
    return app
