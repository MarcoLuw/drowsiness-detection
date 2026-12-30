from dataclasses import asdict
from datetime import UTC, datetime

from common.database import Database
from config.config import ModelSettings
from services.screening.domain.ports import CheckRecord


class CheckRepository:
    """The only place with SQL for checks."""

    def __init__(self, database: Database, model: ModelSettings) -> None:
        self._database = database
        self._model = {"model": model.active, "prompt_method": model.prompt_method.value}

    def add(self, record: CheckRecord) -> None:
        row = {
            **asdict(record),
            **self._model,
            "check_id": str(record.check_id),
            "created_at": datetime.now(UTC).isoformat(),
        }
        with self._database.connect() as connection:
            connection.execute(
                """
                INSERT INTO checks (
                    check_id, created_at, result, reason, prediction,
                    p_drowsy, threshold, model, prompt_method
                ) VALUES (
                    :check_id, :created_at, :result, :reason, :prediction,
                    :p_drowsy, :threshold, :model, :prompt_method
                )
                """,
                row,
            )
