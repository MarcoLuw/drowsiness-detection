"""Finds the face once, so every check can use the same measurements."""

import math
from dataclasses import dataclass
from pathlib import Path
from threading import Lock

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks.python import BaseOptions
from mediapipe.tasks.python.vision import FaceLandmarker, FaceLandmarkerOptions
from PIL import Image

# Indices of MediaPipe's face points.
LEFT_EYE = [33, 133, 159, 145]
RIGHT_EYE = [362, 263, 386, 374]
MOUTH = [61, 291, 0, 17]
CHEEKS = [50, 280]
FOREHEAD = 151

MAX_FACES = 2  # enough to notice a second person


@dataclass(frozen=True)
class Face:
    points: np.ndarray  # one (x, y) row per face point, in pixels; can be outside the photo
    yaw_degrees: float  # 0 = facing the camera


@dataclass(frozen=True)
class PhotoAnalysis:
    pixels: np.ndarray  # RGB
    grey: np.ndarray
    face_count: int
    face: Face | None

    def face_box(self) -> tuple[slice, slice]:
        """Rows and columns of the visible part of the face."""
        return self.box(range(len(self.face.points)))

    def box(self, indices: list[int] | range, margin: float = 0.0) -> tuple[slice, slice]:
        """Rows and columns around these face points. The margin is a share of the box width."""
        points = self.face.points[list(indices)]
        left, top = points.min(axis=0)
        right, bottom = points.max(axis=0)
        extra = (right - left) * margin
        height, width = self.grey.shape
        return (
            _inside(top - extra, bottom + extra, height),
            _inside(left - extra, right + extra, width),
        )

    def patch(self, index: int, size: float) -> tuple[slice, slice]:
        """A square of skin around one face point. The size is a share of the face width."""
        x, y = self.face.points[index]
        half = np.ptp(self.face.points[:, 0]) * size
        height, width = self.grey.shape
        return _inside(y - half, y + half, height), _inside(x - half, x + half, width)


def _inside(start: float, end: float, size: int) -> slice:
    """A slice of at least one pixel that stays inside the photo."""
    first = min(max(int(start), 0), size - 1)
    return slice(first, max(min(math.ceil(end), size), first + 1))


class FaceAnalyzer:
    def __init__(self, model_path: Path) -> None:
        if not model_path.exists():
            raise FileNotFoundError(
                f"{model_path} is missing. Run: uv run python -m scripts.download_face_model"
            )
        options = FaceLandmarkerOptions(
            # From bytes: a path with special characters can fail on Windows.
            base_options=BaseOptions(model_asset_buffer=model_path.read_bytes()),
            num_faces=MAX_FACES,
            output_facial_transformation_matrixes=True,
        )
        self._landmarker = FaceLandmarker.create_from_options(options)
        self._lock = Lock()  # requests run in several threads and share this landmarker

    def analyse(self, photo: Image.Image) -> PhotoAnalysis:
        pixels = np.array(photo)
        with self._lock:
            result = self._landmarker.detect(
                mp.Image(image_format=mp.ImageFormat.SRGB, data=pixels)
            )
        face = None
        if result.face_landmarks:
            size = (photo.width, photo.height)
            points = np.array([(p.x, p.y) for p in result.face_landmarks[0]]) * size
            face = Face(points, _yaw_degrees(result.facial_transformation_matrixes[0]))
        return PhotoAnalysis(
            pixels=pixels,
            grey=cv2.cvtColor(pixels, cv2.COLOR_RGB2GRAY),
            face_count=len(result.face_landmarks),
            face=face,
        )


def _yaw_degrees(matrix: np.ndarray) -> float:
    """Left/right angle of the direction the face points to (the matrix's third column)."""
    return math.degrees(math.atan2(matrix[0][2], matrix[2][2]))
