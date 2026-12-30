import logging

import httpx

from common.constants import API_KEY_HEADER
from config import Settings
from schema import CaseCreate
from services.screening.domain.ports import SupervisorUnavailableError

logger = logging.getLogger(__name__)

ATTEMPTS = 2


class SupervisorClient:
    def __init__(self, settings: Settings, http: httpx.Client) -> None:
        self._url = str(settings.services.supervisor_url).rstrip("/") + "/cases"
        self._timeout = settings.services.timeout_seconds
        self._headers = {API_KEY_HEADER: settings.secrets.internal_api_key.get_secret_value()}
        self._http = http

    def create_case(self, case: CaseCreate, jpeg: bytes) -> None:
        """Safe to repeat: the supervisor service keeps one case per check ID."""
        for attempt in range(1, ATTEMPTS + 1):
            try:
                self._http.post(
                    self._url,
                    data={"data": case.model_dump_json()},
                    files={"photo": ("photo.jpg", jpeg, "image/jpeg")},
                    headers=self._headers,
                    timeout=self._timeout,
                ).raise_for_status()
                return
            except httpx.HTTPError as error:
                level = logging.WARNING if attempt < ATTEMPTS else logging.ERROR
                logger.log(
                    level,
                    "supervisor failed (%s), attempt %d/%d",
                    type(error).__name__,
                    attempt,
                    ATTEMPTS,
                )
        raise SupervisorUnavailableError
