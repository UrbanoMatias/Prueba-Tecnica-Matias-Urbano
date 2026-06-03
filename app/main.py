"""
FastAPI application factory.

Loads the search index once at startup (lifespan) and registers routes plus
uniform error handlers. Business logic lives in the domain layers, not here.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.api.dependencies import set_search_index
from app.api.routes import router
from app.api.schemas import ErrorResponse
from app.common.exceptions import AppError, EmbeddingError, IndexNotReadyError
from app.common.logging import configure_logging, get_logger
from app.config import get_settings
from app.indexing import SearchIndex

logger = get_logger(__name__)

_ERROR_STATUS: dict[type[AppError], int] = {
    IndexNotReadyError: 503,
    EmbeddingError: 502,
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load the search index at startup; degrade gracefully if unavailable."""
    settings = get_settings()
    configure_logging(settings.log_level)

    index = SearchIndex(settings)
    try:
        index.load()
        set_search_index(index)
        logger.info("Search index loaded at startup (%d chunks).", index.size)
    except IndexNotReadyError as error:
        set_search_index(None)
        logger.warning("Index not loaded at startup: %s", error)

    yield
    set_search_index(None)


def create_app() -> FastAPI:
    """Build and configure the FastAPI application."""
    app = FastAPI(
        title="Support RAG Search API",
        description=(
            "Hybrid retrieval API over internal support documentation. "
            "Consumed by the n8n workflow to ground OpenAI answers."
        ),
        version="0.1.0",
        lifespan=lifespan,
    )

    app.include_router(router)

    @app.exception_handler(AppError)
    async def handle_app_error(_: Request, exc: AppError) -> JSONResponse:
        status = _ERROR_STATUS.get(type(exc), 500)
        payload = ErrorResponse(error=exc.code, message=str(exc))
        logger.warning("AppError %s -> HTTP %d: %s", exc.code, status, exc)
        return JSONResponse(status_code=status, content=payload.model_dump())

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        payload = ErrorResponse(
            error="invalid_request",
            message="La solicitud no es válida. Verifique que 'query' no esté vacío.",
        )
        return JSONResponse(status_code=400, content=payload.model_dump())

    return app


app = create_app()
