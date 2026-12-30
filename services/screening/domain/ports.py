"""What the screening logic needs from the outside. Tests replace these with fakes."""

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from PIL import Image

from schema import CaseCreate, ModelAnswer, RetakeReason


@dataclass(frozen=True)
class Classification:
    answer: ModelAnswer
    p_drowsy: float | None  # always set when the answer is drowsy


@dataclass(frozen=True)
class CheckRecord:
    """One row of the history. result is a CheckResult value or "error"."""

    check_id: UUID
    result: str
    reason: str | None = None
    prediction: str | None = None
    p_drowsy: float | None = None
    threshold: float | None = None


class ModelUnavailableError(Exception):
    """The model gave no usable answer."""


class SupervisorUnavailableError(Exception):
    """The case could not be created."""


class PhotoGate(Protocol):
    def find_problem(self, photo: Image.Image) -> RetakeReason | None: ...


class DrowsinessModel(Protocol):
    def classify(self, jpeg: bytes) -> Classification: ...


class Supervisor(Protocol):
    def create_case(self, case: CaseCreate, jpeg: bytes) -> None: ...


class CheckHistory(Protocol):
    def add(self, record: CheckRecord) -> None: ...
