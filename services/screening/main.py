"""Run: uv run python -m services.screening.main"""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
import uvicorn
from fastapi import FastAPI

from common.app import create_base_app
from common.database import Database
from common.photos import PhotoStore
from config import Settings, get_settings
from config.config import ROOT
from loggers import setup_logging
from services.screening.adapters.check_repository import CheckRepository
from services.screening.adapters.model_client import ModelClient
from services.screening.adapters.prompts import PromptBuilder
from services.screening.adapters.supervisor_client import SupervisorClient
from services.screening.domain.service import ScreeningService
from services.screening.quality.checks import build_checks
from services.screening.quality.face import FaceAnalyzer
from services.screening.quality.gate import QualityGate
from services.screening.rate_limit import RateLimiter
from services.screening.routers import checks

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    setup_logging("screening", settings.logging)
    http = httpx.Client()

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield
        http.close()

    app = create_base_app("Screening service", settings, lifespan=lifespan)
    app.state.rate_limiter = RateLimiter(settings.upload.max_requests_per_minute)
    app.state.screening_service = build_service(settings, http)
    app.include_router(checks.router)
    logger.info(
        "screening service ready model_server=%s prompt_method=%s threshold=%s",
        settings.model.url,
        settings.model.prompt_method.value,
        settings.model.drowsy_threshold,
    )
    return app


def build_service(settings: Settings, http: httpx.Client) -> ScreeningService:
    """Connect the screening logic to its real adapters."""
    data_dir = ROOT / settings.storage.data_dir / "screening"
    quality = settings.quality
    database = Database(data_dir / "screening.db", Path(__file__).with_name("tables.sql"))
    prompts = PromptBuilder(ROOT / "config" / "prompts", settings.model.prompt_method, quality)
    # Created even when photos are not stored, so photos of an earlier setting still expire.
    photos = PhotoStore(data_dir / "photos", settings.photos.retention_days)
    return ScreeningService(
        gate=QualityGate(
            FaceAnalyzer(ROOT / quality.face_model_path),
            build_checks(quality),
            quality.checks,
        ),
        model=ModelClient(settings, prompts, http),
        supervisor=SupervisorClient(settings, http),
        history=CheckRepository(database, settings.model.prompt_method),
        quality=quality,
        threshold=settings.model.drowsy_threshold,
        photos=photos if settings.photos.store else None,
    )


def main() -> None:
    settings = get_settings()
    # log_config=None keeps the logging that create_app sets up.
    uvicorn.run(
        create_app(settings),
        host=settings.services.listen_host,
        port=settings.services.screening.port,
        log_config=None,
    )


if __name__ == "__main__":
    main()
