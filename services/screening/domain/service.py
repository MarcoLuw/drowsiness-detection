import logging
from dataclasses import replace
from uuid import UUID

from PIL import Image

from common.photos import PhotoStore, shrink, to_jpeg
from config.config import QualitySettings
from schema import CaseCreate, CheckResponse, CheckResult
from services.screening.domain.decision import decide
from services.screening.domain.ports import (
    CheckHistory,
    CheckRecord,
    DrowsinessModel,
    ModelUnavailableError,
    PhotoGate,
    Supervisor,
    SupervisorUnavailableError,
)

logger = logging.getLogger(__name__)


class ScreeningService:
    """One check: photo quality, then the model, then the decision."""

    def __init__(
        self,
        *,
        gate: PhotoGate,
        model: DrowsinessModel,
        supervisor: Supervisor,
        history: CheckHistory,
        quality: QualitySettings,
        threshold: float,
        photos: PhotoStore | None = None,  # None = photos are not stored
    ) -> None:
        self._gate = gate
        self._model = model
        self._supervisor = supervisor
        self._history = history
        self._quality = quality
        self._threshold = threshold
        self._photos = photos

    def check(self, check_id: UUID, original: Image.Image) -> CheckResponse:
        photo = shrink(original, self._quality.image_max_side)
        jpeg = to_jpeg(photo, self._quality.jpeg_quality)
        if self._photos:
            self._photos.save(check_id, jpeg)

        record = CheckRecord(check_id, result="error")
        problem = self._gate.find_problem(photo)
        if problem:
            self._save(replace(record, result=CheckResult.RETAKE.value, reason=problem.value))
            return CheckResponse(check_id=check_id, result=CheckResult.RETAKE, reason=problem)

        try:
            classification = self._model.classify(jpeg)
        except ModelUnavailableError:
            self._save(replace(record, reason="model_unavailable"))
            raise

        answer, p_drowsy = classification.answer, classification.p_drowsy
        result = decide(answer, p_drowsy, self._threshold)
        record = replace(
            record, prediction=answer.prediction, p_drowsy=p_drowsy, threshold=self._threshold
        )
        if result is CheckResult.BORDERLINE:
            case = CaseCreate(
                check_id=check_id,
                p_drowsy=p_drowsy,
                threshold=self._threshold,
                observations=answer.observations(),
            )
            try:
                self._supervisor.create_case(case, jpeg)
            except SupervisorUnavailableError:
                self._save(replace(record, reason="supervisor_unavailable"))
                raise

        self._save(replace(record, result=result.value))
        return CheckResponse(
            check_id=check_id,
            result=result,
            p_drowsy=p_drowsy,
            threshold=self._threshold,
            observations=answer.observations(),
        )

    def _save(self, record: CheckRecord) -> None:
        self._history.add(record)
        logger.info(
            "result=%s reason=%s prediction=%s p_drowsy=%s threshold=%s",
            record.result,
            record.reason,
            record.prediction,
            "none" if record.p_drowsy is None else f"{record.p_drowsy:.3f}",
            record.threshold,
        )
