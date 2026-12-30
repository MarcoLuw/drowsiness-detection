"""What every FastAPI service has in common."""

from typing import Any

from fastapi import FastAPI

from common.errors import add_error_handlers
from config import Settings


def create_base_app(title: str, settings: Settings, **options: Any) -> FastAPI:
    app = FastAPI(title=title, **options)
    app.state.settings = settings
    add_error_handlers(app)

    @app.get("/health", tags=["health"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app
