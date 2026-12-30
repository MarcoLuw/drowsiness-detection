"""Left side: take or choose a photo, and see the result."""

from collections.abc import MutableMapping
from typing import Any

import streamlit as st

from schema import CaseStatus, CheckResponse, CheckResult
from ui import messages
from ui.api_client import ApiClient, ApiClientError

CAMERA, DEMO_PICTURE = "Camera", "Demo picture"


def record_result(state: MutableMapping[str, Any], result: CheckResponse) -> None:
    """Remember the result and count the bad photos in a row."""
    state["check"] = result
    is_retake = result.result is CheckResult.RETAKE
    state["failed_attempts"] = state.get("failed_attempts", 0) + 1 if is_retake else 0


def show_gate(client: ApiClient, max_failed_attempts: int) -> None:
    st.header("Gate")
    if st.session_state.get("failed_attempts", 0) >= max_failed_attempts:
        st.error(messages.TOO_MANY_ATTEMPTS)
        st.button("Start again", on_click=_start_again)
        return

    st.caption(messages.TIPS)
    source = st.radio("Photo source", [CAMERA, DEMO_PICTURE], horizontal=True)
    if source == CAMERA:
        photo = st.camera_input("Take a photo")
    else:
        photo = st.file_uploader("Choose a picture", type=["jpg", "jpeg", "png"])
        if photo:
            st.image(photo)

    waiting = _is_waiting(client)
    if st.button("Check", type="primary", disabled=photo is None or waiting):
        _run_check(client, photo.getvalue())
        st.rerun()
    _show_outcome(max_failed_attempts)


def _start_again() -> None:
    for key in ("failed_attempts", "check", "case_status", "error"):
        st.session_state.pop(key, None)


def _run_check(client: ApiClient, photo: bytes) -> None:
    st.session_state.pop("check", None)
    st.session_state.pop("case_status", None)
    st.session_state.pop("error", None)
    try:
        with st.spinner("Checking..."):
            record_result(st.session_state, client.check(photo))
    except ApiClientError as error:
        st.session_state["error"] = str(error)


def _is_waiting(client: ApiClient) -> bool:
    """Whether the current check waits for the supervisor. Asks the service on every rerun."""
    check: CheckResponse | None = st.session_state.get("check")
    if check is None or check.result is not CheckResult.BORDERLINE:
        return False
    if st.session_state.get("case_status", CaseStatus.PENDING) is CaseStatus.PENDING:
        try:
            st.session_state["case_status"] = client.case(check.check_id).status
        except ApiClientError as error:
            st.warning(str(error))
            return False
    return st.session_state["case_status"] is CaseStatus.PENDING


def _show_outcome(max_failed_attempts: int) -> None:
    if error := st.session_state.get("error"):
        st.error(error)
    check: CheckResponse | None = st.session_state.get("check")
    if check is None:
        return
    if check.result is CheckResult.RETAKE:
        left = max_failed_attempts - st.session_state["failed_attempts"]
        st.warning(f"{messages.RETAKE[check.reason]} Attempts left: {left}")
    elif check.result is CheckResult.ALLOW:
        st.success(messages.RESULT[check.result])
    elif check.result is CheckResult.DENY:
        st.error(messages.RESULT[check.result])
    elif st.session_state.get("case_status") is CaseStatus.ALLOWED:
        st.success("Allowed by supervisor")
    elif st.session_state.get("case_status") is CaseStatus.DENIED:
        st.error("Denied by supervisor")
    else:
        st.info(messages.RESULT[check.result])
