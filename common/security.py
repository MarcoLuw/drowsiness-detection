import secrets
from typing import Annotated

from fastapi import Request, Security
from fastapi.security import APIKeyHeader

from common.constants import API_KEY_HEADER
from common.errors import ApiError
from config import Settings

_header = APIKeyHeader(name=API_KEY_HEADER, auto_error=False)


def require_api_key(request: Request, key: Annotated[str | None, Security(_header)]) -> None:
    settings: Settings = request.app.state.settings
    expected = settings.secrets.internal_api_key.get_secret_value()
    # compare_digest takes the same time for any wrong key, so timing gives nothing away.
    if key is None or not secrets.compare_digest(key.encode(), expected.encode()):
        raise ApiError(401, "unauthorized", "Missing or wrong API key.")
