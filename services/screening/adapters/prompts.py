"""Builds the messages sent to the model from the files in config/prompts/<method>/."""

import base64
import json
import re
from pathlib import Path
from typing import Any

from PIL import Image, ImageOps
from pydantic import TypeAdapter

from common.photos import shrink, to_jpeg
from config.config import PromptMethod, QualitySettings
from schema import ModelAnswer
from schema.base import StrictModel

PHOTO = "{{photo}}"
EXAMPLES = "{{examples}}"


class Example(StrictModel):
    photo: str  # file name in few_shot/images/
    answer: ModelAnswer


class PromptBuilder:
    """Reads and checks the prompt files once, so a mistake stops the service at startup."""

    def __init__(self, folder: Path, method: PromptMethod, quality: QualitySettings) -> None:
        self._folder = folder / method.value
        self._system = self._read("system.md")
        user = self._read("user.md")
        expected = {PHOTO: 1, EXAMPLES: 1 if method is PromptMethod.FEW_SHOT else 0}
        for placeholder, count in expected.items():
            if user.count(placeholder) != count:
                raise ValueError(
                    f"{self._folder / 'user.md'} must contain {placeholder} {count} time(s)"
                )
        examples = self._examples(quality) if method is PromptMethod.FEW_SHOT else []
        self._before, self._after = self._split_at_photo(user, examples)

    def messages(self, jpeg: bytes) -> list[dict[str, Any]]:
        content = _merge_text([*self._before, _image(jpeg), *self._after])
        return [{"role": "system", "content": self._system}, {"role": "user", "content": content}]

    def _read(self, name: str) -> str:
        path = self._folder / name
        text = path.read_text(encoding="utf-8").strip() if path.exists() else ""
        if not text:
            raise ValueError(f"{path} is missing or empty")
        return text

    def _examples(self, quality: QualitySettings) -> list[dict[str, Any]]:
        examples = TypeAdapter(list[Example]).validate_json(self._read("examples.json"))
        if not examples:
            raise ValueError(f"{self._folder / 'examples.json'} has no examples")
        parts = []
        for number, example in enumerate(examples, 1):
            path = self._folder / "images" / example.photo
            if not path.exists():
                raise ValueError(f"few_shot image missing: {path}")
            with Image.open(path) as image:
                photo = shrink(
                    ImageOps.exif_transpose(image).convert("RGB"), quality.image_max_side
                )
            answer = json.dumps(example.answer.model_dump(), ensure_ascii=False)
            parts += [
                _text(f"Case {number}: "),
                _image(to_jpeg(photo, quality.jpeg_quality)),
                _text(f" Answer: {answer}\n"),
            ]
        return parts

    @staticmethod
    def _split_at_photo(user: str, examples: list[dict[str, Any]]) -> tuple[list, list]:
        """The message parts before and after the photo to classify."""
        sides: tuple[list, list] = ([], [])
        side = 0
        for piece in re.split(f"({re.escape(PHOTO)}|{re.escape(EXAMPLES)})", user):
            if piece == PHOTO:
                side = 1
            elif piece == EXAMPLES:
                sides[side].extend(examples)
            elif piece:
                sides[side].append(_text(piece))
        return sides


def _text(text: str) -> dict[str, Any]:
    return {"type": "text", "text": text}


def _image(jpeg: bytes) -> dict[str, Any]:
    url = "data:image/jpeg;base64," + base64.b64encode(jpeg).decode()
    return {"type": "image_url", "image_url": {"url": url}}


def _merge_text(parts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Join neighbouring texts into one part."""
    merged: list[dict[str, Any]] = []
    for part in parts:
        if merged and part["type"] == merged[-1]["type"] == "text":
            merged[-1] = _text(merged[-1]["text"] + part["text"])
        else:
            merged.append(part)
    return merged
