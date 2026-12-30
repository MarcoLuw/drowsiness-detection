from uuid import uuid4

import httpx
import pytest

from config import Settings
from schema import CheckResponse, CheckResult, RetakeReason
from ui.api_client import ApiClient, ApiClientError
from ui.gate_panel import record_result
from ui.messages import RETAKE, TECHNICAL_PROBLEM


def test_failed_attempts_count_only_bad_photos_in_a_row():
    retake = CheckResponse(check_id=uuid4(), result=CheckResult.RETAKE, reason=RetakeReason.BLUR)
    allow = CheckResponse(check_id=uuid4(), result=CheckResult.ALLOW)
    state = {}

    counts = []
    for result in (retake, retake, allow, retake):
        record_result(state, result)
        counts.append(state["failed_attempts"])

    assert counts == [1, 2, 0, 1]


def test_every_retake_reason_has_a_message():
    assert set(RETAKE) == set(RetakeReason)


@pytest.mark.parametrize(("status", "shown"), [(413, "Photo too large."), (503, TECHNICAL_PROBLEM)])
def test_only_useful_service_messages_are_shown(status, shown):
    body = {"error": {"code": "any", "message": "Photo too large.", "check_id": None}}
    http = httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(status, json=body)))

    with pytest.raises(ApiClientError, match=shown):
        ApiClient(Settings(), http).check(b"photo")
