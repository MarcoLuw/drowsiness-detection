from typing import Annotated

from fastapi import Depends, Request

from config import Settings
from services.supervisor.service import CaseService


def get_app_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_case_service(request: Request) -> CaseService:
    return request.app.state.case_service


SettingsDep = Annotated[Settings, Depends(get_app_settings)]
CaseServiceDep = Annotated[CaseService, Depends(get_case_service)]
