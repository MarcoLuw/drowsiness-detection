from typing import Annotated

from fastapi import Depends, Request

from common.errors import ApiError
from config import Settings
from services.screening.domain.service import ScreeningService


def get_app_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_screening_service(request: Request) -> ScreeningService:
    return request.app.state.screening_service


def limit_rate(request: Request) -> None:
    if not request.app.state.rate_limiter.allow():
        raise ApiError(
            429,
            "too_many_requests",
            "Too many photos. Please wait a minute.",
            headers={"Retry-After": "60"},
        )


SettingsDep = Annotated[Settings, Depends(get_app_settings)]
ScreeningServiceDep = Annotated[ScreeningService, Depends(get_screening_service)]
