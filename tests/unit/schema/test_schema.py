from uuid import uuid4

import pytest
from pydantic import ValidationError

from schema import CheckResponse, DecisionRequest, ModelAnswer

ANSWER = {
    "prediction": "drowsy",
    "eyes": "partly closed",
    "mouth": "closed",
    "head": "upright",
    "justification": "The eyelids are low.",
    "uncertainty": "none",
}


def test_model_writes_its_prediction_first():
    assert next(iter(ModelAnswer.model_json_schema()["properties"])) == "prediction"


@pytest.mark.parametrize("change", [{"prediction": "sleepy"}, {"extra": "field"}, {"eyes": ""}])
def test_invalid_model_answer_is_rejected(change):
    with pytest.raises(ValidationError):
        ModelAnswer.model_validate(ANSWER | change)


@pytest.mark.parametrize("fields", [{"result": "retake"}, {"result": "borderline"}])
def test_check_response_needs_the_fields_of_its_result(fields):
    with pytest.raises(ValidationError):
        CheckResponse.model_validate({"check_id": uuid4(), **fields})


def test_unknown_decision_is_rejected():
    with pytest.raises(ValidationError):
        DecisionRequest.model_validate({"decision": "maybe"})
