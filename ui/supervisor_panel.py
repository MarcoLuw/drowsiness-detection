"""Right side: what the supervisor receives, and the decision."""

from uuid import UUID

import streamlit as st

from schema import CaseResponse, Decision
from ui.api_client import ApiClient, ApiClientError


def show_supervisor(client: ApiClient) -> None:
    st.header("Supervisor")
    if error := st.session_state.pop("decision_error", None):
        st.error(error)
    try:
        cases = client.pending_cases()
    except ApiClientError as error:
        st.error(str(error))
        return
    if not cases:
        st.info("No case waiting")
        return
    st.write(f"Cases waiting: {len(cases)}")
    for case in cases:
        _show_case(client, case)


def _show_case(client: ApiClient, case: CaseResponse) -> None:
    with st.container(border=True):
        try:
            st.image(client.case_photo(case.check_id))
        except ApiClientError:
            st.caption("The photo is not available.")
        st.write(f"**Drowsy, P = {case.p_drowsy:.2f}** (limit {case.threshold:.2f})")
        # st.text shows the model's words as they are, without reading them as formatting.
        for name, text in case.observations.model_dump().items():
            st.text(f"{name.capitalize()}: {text}")
        allow, deny = st.columns(2)
        for column, decision in ((allow, Decision.ALLOW), (deny, Decision.DENY)):
            column.button(
                decision.value.capitalize(),
                key=f"{decision.value}-{case.check_id}",
                on_click=_decide,
                args=(client, case.check_id, decision),
                width="stretch",
            )


def _decide(client: ApiClient, check_id: UUID, decision: Decision) -> None:
    """Runs before the page is drawn again, so both sides show the decision."""
    try:
        client.decide(check_id, decision)
    except ApiClientError as error:
        st.session_state["decision_error"] = str(error)
