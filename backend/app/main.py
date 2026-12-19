"""FastAPI application entry point.

Run from the project root:
    uvicorn backend.app.main:app --reload --port 8000
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pymongo.errors import PyMongoError

from backend.app.api import health, routes
from backend.app.core.config import Settings, get_settings

logger = logging.getLogger("cloudcost")

DESCRIPTION = (
    "Backend for the AI-Powered Cloud Cost Optimization & Forecasting Platform. "
    "All data is simulated. Recommendations are advisory; the platform never "
    "changes cloud resources."
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    client = getattr(app.state, "mongo_client", None)
    if client is not None:
        client.close()


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    app = FastAPI(
        title=settings.app_name, version=settings.app_version,
        description=DESCRIPTION, lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.db = None
    app.state.mongo_client = None

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(PyMongoError)
    async def database_error_handler(request: Request, exc: PyMongoError):
        logger.error("Database error on %s %s: %s", request.method, request.url.path, exc)
        return JSONResponse(
            status_code=503,
            content={"detail": "The database is unavailable or returned an error. Check the connection."},
        )

    app.include_router(health.router)
    app.include_router(routes.router)
    return app


app = create_app()