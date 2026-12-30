from enum import StrEnum
from typing import Self
from uuid import UUID

from pydantic import model_validator

from schema.base import Probability, StrictModel
from schema.model_answer import Observations


class CheckResult(StrEnum):
    ALLOW = "allow"
    DENY = "deny"
    BORDERLINE = "borderline"
    RETAKE = "retake"


class RetakeReason(StrEnum):
    NO_FACE = "no_face"
    MULTIPLE_FACES = "multiple_faces"
    TOO_FAR = "too_far"
    FACE_CUT_OFF = "face_cut_off"
    HEAD_TURNED = "head_turned"
    TOO_DARK = "too_dark"
    TOO_BRIGHT = "too_bright"
    BLUR = "blur"
    EYES_COVERED = "eyes_covered"
    GLARE = "glare"
    MOUTH_COVERED = "mouth_covered"


class CheckResponse(StrictModel):
    check_id: UUID
    result: CheckResult
    reason: RetakeReason | None = None
    p_drowsy: Probability | None = None
    threshold: Probability | None = None
    observations: Observations | None = None

    @model_validator(mode="after")
    def fields_match_result(self) -> Self:
        if (self.result is CheckResult.RETAKE) != (self.reason is not None):
            raise ValueError("reason is required for a retake, and only for a retake")
        if self.result in (CheckResult.DENY, CheckResult.BORDERLINE) and (
            self.p_drowsy is None or self.threshold is None
        ):
            raise ValueError(f"{self.result} needs p_drowsy and threshold")
        return self
