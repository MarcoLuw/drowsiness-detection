from uuid import uuid4

from fastapi import APIRouter, Depends, UploadFile

from common.errors import ApiError
from common.photos import read_upload
from common.security import require_api_key
from loggers import check_id_var
from schema import CheckResponse
from services.screening.dependencies import ScreeningServiceDep, SettingsDep, limit_rate
from services.screening.domain.ports import ModelUnavailableError, SupervisorUnavailableError

router = APIRouter(
    prefix="/checks", tags=["checks"], dependencies=[Depends(require_api_key), Depends(limit_rate)]
)


@router.post("")
def create_check(
    photo: UploadFile, service: ScreeningServiceDep, settings: SettingsDep
) -> CheckResponse:
    image = read_upload(photo, settings)
    check_id = uuid4()
    check_id_var.set(str(check_id))
    try:
        return service.check(check_id, image)
    except ModelUnavailableError as error:
        raise ApiError(503, "model_unavailable", "The model is not available.", check_id) from error
    except SupervisorUnavailableError as error:
        raise ApiError(
            503, "supervisor_unavailable", "The supervisor service is not available.", check_id
        ) from error
