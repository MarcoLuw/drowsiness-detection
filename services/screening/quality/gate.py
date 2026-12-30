import logging

from PIL import Image

from config.config import CheckMode, QualityChecks
from schema import RetakeReason
from services.screening.quality.checks import CheckOutcome, QualityCheck
from services.screening.quality.face import FaceAnalyzer, PhotoAnalysis

logger = logging.getLogger(__name__)


class QualityGate:
    def __init__(
        self, analyzer: FaceAnalyzer, checks: list[QualityCheck], limits: QualityChecks
    ) -> None:
        self._analyzer = analyzer
        self._checks = [(check, getattr(limits, check.name).mode) for check in checks]

    def find_problem(self, photo: Image.Image) -> RetakeReason | None:
        """The first reason to ask for a new photo, or None when the photo is good enough."""
        analysis = self._analyzer.analyse(photo)
        for check, mode in self._checks:
            if mode is CheckMode.OFF or (check.needs_face and analysis.face is None):
                continue
            outcome = check.run(analysis)
            _log(check, mode, outcome)
            if outcome.reason and mode is CheckMode.REJECT:
                return outcome.reason
        return None

    def measure(self, photo: Image.Image) -> dict[str, CheckOutcome]:
        """The outcome of every check whatever its mode, to tune the limits."""
        analysis: PhotoAnalysis = self._analyzer.analyse(photo)
        return {
            check.name: check.run(analysis)
            for check, _ in self._checks
            if analysis.face is not None or not check.needs_face
        }


def _log(check: QualityCheck, mode: CheckMode, outcome: CheckOutcome) -> None:
    values = " ".join(f"{name}={value:.2f}" for name, value in outcome.values.items())
    if outcome.reason:
        logger.info(
            "quality check=%s mode=%s failed=%s %s", check.name, mode.value, outcome.reason, values
        )
    else:
        logger.debug("quality check=%s passed %s", check.name, values)
