import sqlite3
from datetime import UTC, datetime
from uuid import UUID

from common.database import Database
from schema import CaseCreate, CaseResponse, CaseStatus, Observations


class CaseRepository:
    """The only place with SQL for cases."""

    def __init__(self, database: Database) -> None:
        self._database = database

    def add(self, case: CaseCreate) -> None:
        """Add a pending case. Adding the same check twice changes nothing."""
        row = {
            "check_id": str(case.check_id),
            "created_at": datetime.now(UTC).isoformat(),
            "p_drowsy": case.p_drowsy,
            "threshold": case.threshold,
            **case.observations.model_dump(),
        }
        with self._database.connect() as connection:
            connection.execute(
                """
                INSERT OR IGNORE INTO cases (
                    check_id, created_at, status, p_drowsy, threshold,
                    eyes, mouth, head, justification, uncertainty
                ) VALUES (
                    :check_id, :created_at, 'pending', :p_drowsy, :threshold,
                    :eyes, :mouth, :head, :justification, :uncertainty
                )
                """,
                row,
            )

    def get(self, check_id: UUID) -> CaseResponse | None:
        with self._database.connect() as connection:
            row = connection.execute(
                "SELECT * FROM cases WHERE check_id = ?", (str(check_id),)
            ).fetchone()
        return _to_case(row) if row else None

    def find(self, status: CaseStatus | None) -> list[CaseResponse]:
        """Cases with this status, or all of them, oldest first."""
        value = status.value if status else None
        with self._database.connect() as connection:
            rows = connection.execute(
                "SELECT * FROM cases WHERE ? IS NULL OR status = ? ORDER BY created_at",
                (value, value),
            ).fetchall()
        return [_to_case(row) for row in rows]

    def close(self, check_id: UUID, status: CaseStatus) -> bool:
        """Record the decision. False when the case is not pending, so only one decision wins."""
        with self._database.connect() as connection:
            cursor = connection.execute(
                "UPDATE cases SET status = ?, decided_at = ? "
                "WHERE check_id = ? AND status = 'pending'",
                (status.value, datetime.now(UTC).isoformat(), str(check_id)),
            )
        return cursor.rowcount == 1


def _to_case(row: sqlite3.Row) -> CaseResponse:
    values = dict(row)
    observations = Observations(**{name: values.pop(name) for name in Observations.model_fields})
    return CaseResponse(**values, observations=observations)
