"""One class per quality check. Limits come from config/settings.yaml."""

from dataclasses import dataclass, field
from typing import Protocol

import cv2
import numpy as np

from config import config
from schema import RetakeReason
from services.screening.quality.face import (
    CHEEKS,
    FOREHEAD,
    LEFT_EYE,
    MOUTH,
    RIGHT_EYE,
    PhotoAnalysis,
)


@dataclass(frozen=True)
class CheckOutcome:
    reason: RetakeReason | None = None  # None = passed
    values: dict[str, float] = field(default_factory=dict)


class QualityCheck(Protocol):
    name: str
    needs_face: bool

    def run(self, photo: PhotoAnalysis) -> CheckOutcome: ...


def sharpness(grey: np.ndarray) -> float:
    """Variance of the Laplacian: high when there are many edges, low when blurry or flat."""
    return float(cv2.Laplacian(grey, cv2.CV_64F).var())


def light_problem(brightness: float, limits: config.BrightnessCheck) -> RetakeReason | None:
    if brightness < limits.min:
        return RetakeReason.TOO_DARK
    if brightness > limits.max:
        return RetakeReason.TOO_BRIGHT
    return None


class NoFaceCheck:
    name = "no_face"
    needs_face = False

    def __init__(self, brightness: config.BrightnessCheck) -> None:
        self._brightness = brightness

    def run(self, photo: PhotoAnalysis) -> CheckOutcome:
        if photo.face_count:
            return CheckOutcome()
        # Bad light is often why no face is found, and it is the more useful message.
        brightness = float(photo.grey.mean())
        reason = light_problem(brightness, self._brightness) or RetakeReason.NO_FACE
        return CheckOutcome(reason, {"photo_brightness": brightness})


class MultipleFacesCheck:
    name = "multiple_faces"
    needs_face = False

    def run(self, photo: PhotoAnalysis) -> CheckOutcome:
        reason = RetakeReason.MULTIPLE_FACES if photo.face_count > 1 else None
        return CheckOutcome(reason, {"faces": photo.face_count})


class TooFarCheck:
    name = "too_far"
    needs_face = True

    def __init__(self, limits: config.TooFarCheck) -> None:
        self._limits = limits

    def run(self, photo: PhotoAnalysis) -> CheckOutcome:
        height, width = photo.grey.shape
        # The larger side: in a wide webcam photo, a face at normal distance is narrow.
        ratio = float((np.ptp(photo.face.points, axis=0) / (width, height)).max())
        reason = RetakeReason.TOO_FAR if ratio < self._limits.min_face_side_ratio else None
        return CheckOutcome(reason, {"face_side_ratio": ratio})


class FaceCutOffCheck:
    name = "face_cut_off"
    needs_face = True

    def __init__(self, limits: config.FaceCutOffCheck) -> None:
        self._limits = limits

    def run(self, photo: PhotoAnalysis) -> CheckOutcome:
        height, width = photo.grey.shape
        points = photo.face.points
        inside = ((points >= 0) & (points < (width, height))).all(axis=1)
        ratio = float(inside.mean())
        eyes_and_mouth = bool(inside[LEFT_EYE + RIGHT_EYE + MOUTH].all())
        cut_off = not eyes_and_mouth or ratio < self._limits.min_face_inside_ratio
        reason = RetakeReason.FACE_CUT_OFF if cut_off else None
        return CheckOutcome(reason, {"face_inside_ratio": ratio})


class HeadTurnedCheck:
    """Left and right only. A lowered head is a sign of drowsiness, so it must pass."""

    name = "head_turned"
    needs_face = True

    def __init__(self, limits: config.HeadTurnedCheck) -> None:
        self._limits = limits

    def run(self, photo: PhotoAnalysis) -> CheckOutcome:
        yaw = photo.face.yaw_degrees
        reason = RetakeReason.HEAD_TURNED if abs(yaw) > self._limits.max_yaw_degrees else None
        return CheckOutcome(reason, {"yaw_degrees": yaw})


class BrightnessCheck:
    name = "brightness"
    needs_face = True

    def __init__(self, limits: config.BrightnessCheck) -> None:
        self._limits = limits

    def run(self, photo: PhotoAnalysis) -> CheckOutcome:
        brightness = float(photo.grey[photo.face_box()].mean())
        return CheckOutcome(
            light_problem(brightness, self._limits), {"face_brightness": brightness}
        )


class BlurCheck:
    name = "blur"
    needs_face = True

    def __init__(self, limits: config.BlurCheck) -> None:
        self._limits = limits

    def run(self, photo: PhotoAnalysis) -> CheckOutcome:
        value = sharpness(photo.grey[photo.face_box()])
        reason = RetakeReason.BLUR if value < self._limits.min else None
        return CheckOutcome(reason, {"face_sharpness": value})


class EyesCoveredCheck:
    """Eyes much darker than the person's own cheeks, with little detail (e.g. sunglasses)."""

    name = "eyes_covered"
    needs_face = True

    def __init__(self, limits: config.EyesCoveredCheck, areas: config.AreaSettings) -> None:
        self._limits = limits
        self._areas = areas

    def run(self, photo: PhotoAnalysis) -> CheckOutcome:
        eyes = [photo.grey[photo.box(eye, self._areas.eye_margin)] for eye in (LEFT_EYE, RIGHT_EYE)]
        cheeks = float(
            np.mean([photo.grey[photo.patch(i, self._areas.skin_patch)].mean() for i in CHEEKS])
        )
        ratio = float(np.mean([eye.mean() for eye in eyes])) / max(cheeks, 1.0)
        detail = max(sharpness(eye) for eye in eyes)
        covered = ratio < self._limits.max_eye_cheek_ratio and detail < self._limits.max_detail
        reason = RetakeReason.EYES_COVERED if covered else None
        return CheckOutcome(reason, {"eye_cheek_ratio": ratio, "eye_detail": detail})


class GlareCheck:
    name = "glare"
    needs_face = True

    def __init__(self, limits: config.GlareCheck, areas: config.AreaSettings) -> None:
        self._limits = limits
        self._areas = areas

    def run(self, photo: PhotoAnalysis) -> CheckOutcome:
        eyes = [photo.grey[photo.box(eye, self._areas.eye_margin)] for eye in (LEFT_EYE, RIGHT_EYE)]
        ratio = max(float((eye >= self._limits.white_level).mean()) for eye in eyes)
        reason = RetakeReason.GLARE if ratio > self._limits.max_white_ratio else None
        return CheckOutcome(reason, {"eye_white_ratio": ratio})


class MouthCoveredCheck:
    """Flat mouth area whose colour differs from the forehead (e.g. a face mask)."""

    name = "mouth_covered"
    needs_face = True

    def __init__(self, limits: config.MouthCoveredCheck, areas: config.AreaSettings) -> None:
        self._limits = limits
        self._areas = areas

    def run(self, photo: PhotoAnalysis) -> CheckOutcome:
        mouth = photo.box(MOUTH, self._areas.mouth_margin)
        detail = sharpness(photo.grey[mouth])
        # The forehead, not the cheeks: a mask covers part of the cheeks too.
        forehead = photo.patch(FOREHEAD, self._areas.skin_patch)
        difference = float(
            np.linalg.norm(_mean_lab(photo.pixels[mouth]) - _mean_lab(photo.pixels[forehead]))
        )
        covered = (
            detail < self._limits.max_detail and difference > self._limits.min_colour_difference
        )
        reason = RetakeReason.MOUTH_COVERED if covered else None
        return CheckOutcome(reason, {"mouth_detail": detail, "mouth_colour_difference": difference})


def _mean_lab(pixels: np.ndarray) -> np.ndarray:
    """Mean colour in CIELAB, where distances are close to what people perceive."""
    return cv2.cvtColor(pixels.astype(np.float32) / 255, cv2.COLOR_RGB2LAB).mean(axis=(0, 1))


def build_checks(quality: config.QualitySettings) -> list[QualityCheck]:
    """Every check, in the order they run."""
    limits, areas = quality.checks, quality.areas
    return [
        NoFaceCheck(limits.brightness),
        MultipleFacesCheck(),
        TooFarCheck(limits.too_far),
        FaceCutOffCheck(limits.face_cut_off),
        HeadTurnedCheck(limits.head_turned),
        BrightnessCheck(limits.brightness),
        BlurCheck(limits.blur),
        EyesCoveredCheck(limits.eyes_covered, areas),
        GlareCheck(limits.glare, areas),
        MouthCoveredCheck(limits.mouth_covered, areas),
    ]
