import logging
from uuid import UUID

from common.photos import PhotoStore
from schema import CaseCreate, CaseResponse, CaseStatus, Decision
from services.supervisor.repository import CaseRepository

logger = logging.getLogger(__name__)

STATUS_AFTER = {Decision.ALLOW: CaseStatus.ALLOWED, Decision.DENY: CaseStatus.DENIED}


class CaseNotFoundError(Exception):
    pass


class CaseAlreadyDecidedError(Exception):
    pass


class CaseService:
    def __init__(self, cases: CaseRepository, photos: PhotoStore, *, keep_photos: bool) -> None:
        self._cases = cases
        self._photos = photos
        self._keep_photos = keep_photos

    def create(self, case: CaseCreate, jpeg: bytes) -> tuple[CaseResponse, bool]:
        """The case, and whether it is new. Screening may send a case twice after a timeout."""
        existing = self._cases.get(case.check_id)
        if existing:
            logger.info("case already exists")
            return existing, False
        self._photos.save(case.check_id, jpeg)
        self._cases.add(case)
        logger.info("case created p_drowsy=%.3f threshold=%.2f", case.p_drowsy, case.threshold)
        return self.get(case.check_id), True

    def get(self, check_id: UUID) -> CaseResponse:
        case = self._cases.get(check_id)
        if case is None:
            raise CaseNotFoundError
        return case

    def find(self, status: CaseStatus | None) -> list[CaseResponse]:
        return self._cases.find(status)

    def photo(self, check_id: UUID) -> bytes:
        jpeg = self._photos.read(check_id)
        if jpeg is None:
            raise CaseNotFoundError
        return jpeg

    def decide(self, check_id: UUID, decision: Decision) -> CaseResponse:
        self.get(check_id)
        if not self._cases.close(check_id, STATUS_AFTER[decision]):
            raise CaseAlreadyDecidedError
        if not self._keep_photos:
            self._photos.delete(check_id)
        logger.info("case decided decision=%s", decision.value)
        return self.get(check_id)
