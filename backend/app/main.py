"""FastAPI application entry point.

Run from the project root:
    uvicorn backend.app.main:app --reload --port 8000
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api import health, routes
from backend.app.core.config import Settings, get_settings

DESCRIPTION = (
    "Backend for the AI-Powered Cloud Cost Optimization & Forecasting Platform. "
    "All data is simulated. Recommendations are advisory; the platform never "
    "changes cloud resources."
)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    app = FastAPI(title=settings.app_name, version=settings.app_version, description=DESCRIPTION)
    app.state.settings = settings

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(health.router)
    app.include_router(routes.router)
    return app


app = create_app()