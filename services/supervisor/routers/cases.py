from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Form, Response, UploadFile
from pydantic import ValidationError

from common.errors import ApiError
from common.photos import read_upload, to_jpeg
from common.security import require_api_key
from loggers import check_id_var
from schema import CaseCreate, CaseResponse, CaseStatus, DecisionRequest
from services.supervisor.dependencies import CaseServiceDep, SettingsDep
from services.supervisor.service import CaseAlreadyDecidedError, CaseNotFoundError

router = APIRouter(prefix="/cases", tags=["cases"], dependencies=[Depends(require_api_key)])


def not_found(check_id: UUID) -> ApiError:
    return ApiError(404, "case_not_found", "No such case, or its photo was deleted.", check_id)


@router.post("", status_code=201)
def create_case(
    photo: UploadFile,
    data: Annotated[str, Form(description="A CaseCreate object as JSON")],
    service: CaseServiceDep,
    settings: SettingsDep,
    response: Response,
) -> CaseResponse:
    try:
        case = CaseCreate.model_validate_json(data)
    except ValidationError as error:
        first = error.errors()[0]
        field = ".".join(str(part) for part in first["loc"])
        raise ApiError(422, "invalid_request", f"data.{field}: {first['msg']}") from error
    check_id_var.set(str(case.check_id))
    jpeg = to_jpeg(read_upload(photo, settings), settings.quality.jpeg_quality)
    created, is_new = service.create(case, jpeg)
    if not is_new:
        response.status_code = 200
    return created


@router.get("")
def list_cases(service: CaseServiceDep, status: CaseStatus | None = None) -> list[CaseResponse]:
    return service.find(status)


@router.get("/{check_id}")
def get_case(check_id: UUID, service: CaseServiceDep) -> CaseResponse:
    try:
        return service.get(check_id)
    except CaseNotFoundError as error:
        raise not_found(check_id) from error


@router.get("/{check_id}/photo", response_class=Response)
def get_case_photo(check_id: UUID, service: CaseServiceDep) -> Response:
    try:
        jpeg = service.photo(check_id)
    except CaseNotFoundError as error:
        raise not_found(check_id) from error
    return Response(jpeg, media_type="image/jpeg", headers={"Cache-Control": "no-store"})


@router.post("/{check_id}/decision")
def decide_case(check_id: UUID, body: DecisionRequest, service: CaseServiceDep) -> CaseResponse:
    check_id_var.set(str(check_id))
    try:
        return service.decide(check_id, body.decision)
    except CaseNotFoundError as error:
        raise not_found(check_id) from error
    except CaseAlreadyDecidedError as error:
        raise ApiError(409, "already_decided", "This case is already decided.", check_id) from error
