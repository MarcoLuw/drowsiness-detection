"""Run from the repository root: uv run python -m streamlit run ui/app.py"""

import logging

import streamlit as st

from config import get_settings
from loggers import setup_logging
from ui.api_client import ApiClient
from ui.gate_panel import show_gate
from ui.supervisor_panel import show_supervisor


@st.cache_resource
def start() -> ApiClient:
    """Once per process, not on every rerun."""
    settings = get_settings()
    setup_logging("ui", settings.logging, access_log=False)
    logging.getLogger("ui.app").info("ui ready")
    return ApiClient(settings)


st.set_page_config(page_title="Drowsiness check", layout="wide")
api_client = start()
gate, supervisor = st.columns(2, gap="large")
with gate:
    show_gate(api_client, get_settings().ui.max_failed_attempts)
with supervisor:
    show_supervisor(api_client)
