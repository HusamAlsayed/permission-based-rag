from fastapi import APIRouter, FastAPI

from app.api.deps import Services
from app.api.error_handlers import register_error_handlers
from app.api.routes import answers, auth, documents, profile_photos, search
from app.api.schemas.errors import ErrorResponse


def new_api(services: Services) -> FastAPI:
    app = FastAPI(
        title="Best Practices RAG",
        responses={"4XX": {"model": ErrorResponse}, "5XX": {"model": ErrorResponse}},
    )
    app.state.services = services
    register_error_handlers(app)

    v1 = APIRouter(prefix="/v1")
    v1.include_router(auth.router)
    v1.include_router(profile_photos.router)
    v1.include_router(documents.router)
    v1.include_router(search.router)
    v1.include_router(answers.router)
    app.include_router(v1)
    return app
