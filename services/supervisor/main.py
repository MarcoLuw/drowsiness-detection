"""Run: uv run uvicorn --factory services.supervisor.main:create_app --port 8002"""

import logging
from pathlib import Path

from fastapi import FastAPI

from common.app import create_base_app
from common.database import Database
from common.photos import PhotoStore
from config import Settings, get_settings
from config.config import ROOT
from loggers import setup_logging
from services.supervisor.repository import CaseRepository
from services.supervisor.routers import cases
from services.supervisor.service import CaseService

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    setup_logging("supervisor", settings.logging)

    data_dir = ROOT / settings.storage.data_dir / "supervisor"
    database = Database(data_dir / "supervisor.db", Path(__file__).with_name("tables.sql"))
    photos = PhotoStore(data_dir / "photos", settings.photos.retention_days)

    app = create_base_app("Supervisor service", settings)
    app.state.case_service = CaseService(
        CaseRepository(database), photos, keep_photos=settings.photos.store
    )
    app.include_router(cases.router)
    logger.info("supervisor service ready store_photos=%s", settings.photos.store)
    return app
