from dataclasses import asdict
from datetime import UTC, datetime

from common.database import Database
from config.config import PromptMethod
from services.screening.domain.ports import CheckRecord


class CheckRepository:
    """The only place with SQL for checks."""

    def __init__(self, database: Database, prompt_method: PromptMethod) -> None:
        self._database = database
        self._prompt_method = prompt_method.value

    def add(self, record: CheckRecord) -> None:
        row = {
            **asdict(record),
            "prompt_method": self._prompt_method,
            "check_id": str(record.check_id),
            "created_at": datetime.now(UTC).isoformat(),
        }
        with self._database.connect() as connection:
            connection.execute(
                """
                INSERT INTO checks (
                    check_id, created_at, result, reason, prediction,
                    p_drowsy, threshold, prompt_method
                ) VALUES (
                    :check_id, :created_at, :result, :reason, :prediction,
                    :p_drowsy, :threshold, :prompt_method
                )
                """,
                row,
            )
