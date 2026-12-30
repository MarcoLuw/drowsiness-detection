from unittest.mock import Mock
from uuid import uuid4

import pytest
from PIL import Image

from config import Settings
from schema import RetakeReason
from services.screening.domain.ports import Classification, ModelUnavailableError
from services.screening.domain.service import ScreeningService

PHOTO = Image.new("RGB", (64, 64))


@pytest.fixture
def parts():
    gate = Mock(find_problem=Mock(return_value=None))
    return {"gate": gate, "model": Mock(), "supervisor": Mock(), "history": Mock()}


@pytest.fixture
def service(parts):
    return ScreeningService(**parts, quality=Settings().quality, threshold=0.8)


@pytest.mark.parametrize(
    ("prediction", "p_drowsy", "result", "cases_created"),
    [
        ("alert", 0.49, "allow", 0),
        ("drowsy", 0.79, "borderline", 1),
        ("drowsy", 0.80, "deny", 0),
    ],
)
def test_decision(service, parts, drowsy_answer, prediction, p_drowsy, result, cases_created):
    answer = drowsy_answer.model_copy(update={"prediction": prediction})
    parts["model"].classify.return_value = Classification(answer, p_drowsy)

    assert service.check(uuid4(), PHOTO).result == result
    assert parts["supervisor"].create_case.call_count == cases_created


def test_bad_photo_never_reaches_the_model(service, parts):
    parts["gate"].find_problem.return_value = RetakeReason.BLUR

    response = service.check(uuid4(), PHOTO)

    assert (response.result, response.reason) == ("retake", "blur")
    parts["model"].classify.assert_not_called()


def test_model_failure_is_recorded_and_never_allowed(service, parts):
    parts["model"].classify.side_effect = ModelUnavailableError

    with pytest.raises(ModelUnavailableError):
        service.check(uuid4(), PHOTO)

    assert parts["history"].add.call_args.args[0].result == "error"
