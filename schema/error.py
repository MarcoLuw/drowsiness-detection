from uuid import UUID

from schema.base import StrictModel


class ErrorDetail(StrictModel):
    code: str
    message: str
    check_id: UUID | None = None


class ErrorResponse(StrictModel):
    """The one error format of every service."""

    error: ErrorDetail
