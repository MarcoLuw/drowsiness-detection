import logging

import pytest

from config.config import LoggingSettings
from loggers import check_id_var, setup_logging


@pytest.fixture
def log_dir(tmp_path):
    settings = LoggingSettings(level="INFO", dir=tmp_path, max_file_mb=1, backup_count=1)
    setup_logging("screening", settings)
    yield tmp_path / "screening"
    logging.config.dictConfig({"version": 1, "disable_existing_loggers": False})


def test_service_and_access_logs_go_to_their_own_file(log_dir):
    token = check_id_var.set("a1")
    logging.getLogger("services.screening").info("result=borderline")
    check_id_var.reset(token)
    logging.getLogger("uvicorn.access").info("POST /checks 200")

    service_log = (log_dir / "screening.log").read_text(encoding="utf-8")
    access_log = (log_dir / "access.log").read_text(encoding="utf-8")
    assert "check=a1 result=borderline" in service_log
    assert "POST /checks 200" in access_log
    assert "POST /checks 200" not in service_log
