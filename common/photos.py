"""Reading, preparing and storing photos."""

import io
import logging
import time
from pathlib import Path
from uuid import UUID

from fastapi import UploadFile
from PIL import Image, ImageOps, UnidentifiedImageError

from common.errors import ApiError
from config import Settings
from config.config import BYTES_PER_MB

logger = logging.getLogger(__name__)

SECONDS_PER_DAY = 24 * 60 * 60


def read_upload(upload: UploadFile, settings: Settings) -> Image.Image:
    """Decode an uploaded photo. Pillow checks the content, so a wrong file name does not matter."""
    max_mb = settings.upload.max_size_mb
    if upload.size is not None and upload.size > max_mb * BYTES_PER_MB:
        raise ApiError(413, "photo_too_large", f"The photo must be under {max_mb:g} MB.")
    try:
        with Image.open(upload.file, formats=("JPEG", "PNG")) as image:
            return ImageOps.exif_transpose(image).convert("RGB")
    except UnidentifiedImageError as error:
        raise ApiError(415, "unsupported_type", "The photo must be a JPEG or a PNG.") from error
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as error:
        raise ApiError(422, "invalid_request", "The photo cannot be opened.") from error


def shrink(image: Image.Image, max_side: int) -> Image.Image:
    """A copy whose longest side is at most max_side."""
    small = image.copy()
    small.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
    return small


def to_jpeg(image: Image.Image, quality: int) -> bytes:
    """Encode again, which also drops the metadata (such as the location) of the original."""
    buffer = io.BytesIO()
    image.save(buffer, "JPEG", quality=quality)
    return buffer.getvalue()


class PhotoStore:
    """Photos of one service, each named after its check ID."""

    def __init__(self, folder: Path, retention_days: int) -> None:
        self._folder = folder
        self._max_age_seconds = retention_days * SECONDS_PER_DAY
        folder.mkdir(parents=True, exist_ok=True)
        self.delete_expired()

    def _path(self, check_id: UUID) -> Path:
        return self._folder / f"{check_id}.jpg"

    def save(self, check_id: UUID, jpeg: bytes) -> None:
        self.delete_expired()
        self._path(check_id).write_bytes(jpeg)

    def read(self, check_id: UUID) -> bytes | None:
        try:
            return self._path(check_id).read_bytes()
        except FileNotFoundError:
            return None

    def delete(self, check_id: UUID) -> None:
        self._path(check_id).unlink(missing_ok=True)

    def delete_expired(self) -> None:
        oldest = time.time() - self._max_age_seconds
        for path in self._folder.glob("*.jpg"):
            if path.stat().st_mtime < oldest:
                path.unlink(missing_ok=True)
                logger.info("expired photo deleted: %s", path.stem)
