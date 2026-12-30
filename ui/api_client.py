"""All HTTP calls from the UI to the services."""

import logging
from uuid import UUID

import httpx
from pydantic import TypeAdapter, ValidationError

from common.constants import API_KEY_HEADER
from config import Settings
from schema import (
    CaseResponse,
    CaseStatus,
    CheckResponse,
    Decision,
    DecisionRequest,
    ErrorResponse,
)
from ui.messages import TECHNICAL_PROBLEM

logger = logging.getLogger(__name__)

CASES = TypeAdapter(list[CaseResponse])


class ApiClientError(Exception):
    """Its message can be shown to the user."""


class ApiClient:
    def __init__(self, settings: Settings, http: httpx.Client | None = None) -> None:
        self._screening = str(settings.services.screening_url).rstrip("/")
        self._supervisor = str(settings.services.supervisor_url).rstrip("/")
        self._timeout = settings.services.timeout_seconds
        # Screening may try the model and the supervisor service several times before answering.
        model = settings.model
        self._check_timeout = model.timeout_seconds * (model.max_retries + 1) + self._timeout * 3
        key = settings.secrets.internal_api_key.get_secret_value()
        self._http = http or httpx.Client()
        self._headers = {API_KEY_HEADER: key}

    def check(self, photo: bytes) -> CheckResponse:
        response = self._send(
            "POST",
            f"{self._screening}/checks",
            files={"photo": ("photo", photo)},
            timeout=self._check_timeout,
        )
        return CheckResponse.model_validate_json(response.content)

    def pending_cases(self) -> list[CaseResponse]:
        response = self._send(
            "GET", f"{self._supervisor}/cases", params={"status": CaseStatus.PENDING.value}
        )
        return CASES.validate_json(response.content)

    def case(self, check_id: UUID) -> CaseResponse:
        response = self._send("GET", f"{self._supervisor}/cases/{check_id}")
        return CaseResponse.model_validate_json(response.content)

    def case_photo(self, check_id: UUID) -> bytes:
        return self._send("GET", f"{self._supervisor}/cases/{check_id}/photo").content

    def decide(self, check_id: UUID, decision: Decision) -> None:
        body = DecisionRequest(decision=decision).model_dump(mode="json")
        self._send("POST", f"{self._supervisor}/cases/{check_id}/decision", json=body)

    def _send(self, method: str, url: str, **options) -> httpx.Response:
        options.setdefault("timeout", self._timeout)
        try:
            response = self._http.request(method, url, headers=self._headers, **options)
        except httpx.HTTPError as error:
            logger.error("%s %s failed: %s", method, url, type(error).__name__)
            raise ApiClientError(TECHNICAL_PROBLEM) from error
        if response.is_success:
            return response
        logger.warning("%s %s answered %d", method, url, response.status_code)
        raise ApiClientError(_user_message(response))


def _user_message(response: httpx.Response) -> str:
    """The service's own message when the user can act on it, such as a too large photo."""
    if response.status_code in (401, 404) or response.status_code >= 500:
        return TECHNICAL_PROBLEM
    try:
        return ErrorResponse.model_validate_json(response.content).error.message
    except ValidationError:
        return TECHNICAL_PROBLEM
