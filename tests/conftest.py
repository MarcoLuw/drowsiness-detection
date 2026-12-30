import io

import pytest
from PIL import Image

from config import Settings
from schema import ModelAnswer

API_KEY = "k" * 32


@pytest.fixture(autouse=True)
def environment(monkeypatch, tmp_path):
    """Use settings.yaml with a test key, and never the developer's own .env, data or logs."""
    monkeypatch.setitem(Settings.model_config, "env_file", None)
    monkeypatch.setenv("APP_SECRETS__INTERNAL_API_KEY", API_KEY)
    monkeypatch.setenv("APP_STORAGE__DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("APP_LOGGING__DIR", str(tmp_path / "logs"))


@pytest.fixture
def jpeg() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (64, 64), "grey").save(buffer, "JPEG")
    return buffer.getvalue()


@pytest.fixture
def drowsy_answer() -> ModelAnswer:
    return ModelAnswer(
        prediction="drowsy",
        eyes="partly closed",
        mouth="closed",
        head="upright",
        justification="The eyelids are low.",
        uncertainty="none",
    )
