from unittest.mock import Mock

import numpy as np
import pytest

from config import Settings
from config.config import CheckMode
from services.screening.quality.checks import build_checks
from services.screening.quality.face import Face, PhotoAnalysis
from services.screening.quality.gate import QualityGate

SIZE = 448


def analysis(*, grey: int = 128, noise: int = 40, scale: float = 0.5, yaw: float = 0, faces=1):
    """A photo of random texture with a square "face" in the middle."""
    random = np.random.default_rng(0)
    pixels = np.clip(grey + random.integers(-noise, noise + 1, (SIZE, SIZE, 1)), 0, 255).astype(
        np.uint8
    )
    points = SIZE / 2 + random.uniform(-0.5, 0.5, (478, 2)) * SIZE * scale
    return PhotoAnalysis(
        pixels=np.repeat(pixels, 3, axis=2),
        grey=pixels[:, :, 0],
        face_count=faces,
        face=Face(points, yaw) if faces else None,
    )


@pytest.fixture
def find_problem():
    quality = Settings().quality

    def run(photo, limits=quality.checks):
        gate = QualityGate(Mock(analyse=Mock(return_value=photo)), build_checks(quality), limits)
        return gate.find_problem(None)

    return run


@pytest.mark.parametrize(
    ("photo", "reason"),
    [
        ({}, None),
        ({"faces": 0}, "no_face"),
        ({"faces": 0, "grey": 10, "noise": 5}, "too_dark"),
        ({"faces": 2}, "multiple_faces"),
        ({"scale": 0.1}, "too_far"),
        ({"scale": 2}, "face_cut_off"),
        ({"yaw": -45}, "head_turned"),
        ({"grey": 20, "noise": 10}, "too_dark"),
        ({"noise": 1}, "blur"),
    ],
)
def test_reason(find_problem, photo, reason):
    assert find_problem(analysis(**photo)) == reason


def test_log_only_check_does_not_reject(find_problem):
    limits = Settings().quality.checks
    blur = limits.blur.model_copy(update={"mode": CheckMode.LOG_ONLY})

    assert find_problem(analysis(noise=1), limits.model_copy(update={"blur": blur})) is None
