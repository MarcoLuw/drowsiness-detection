import pytest
from pydantic import ValidationError

from config import Settings


def test_environment_overrides_yaml(monkeypatch):
    monkeypatch.setenv("APP_MODEL__HOST", "gpu-server")
    monkeypatch.setenv("APP_MODEL__PORT", "9000")

    assert Settings().model.url == "http://gpu-server:9000"


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("APP_MODEL__DROWSY_THRESHOLD", "80"),
        ("APP_MODEL__PORT", "99999"),
        ("APP_PHOTOS__STOER", "true"),
        ("APP_SECRETS__INTERNAL_API_KEY", ""),
    ],
)
def test_invalid_settings_are_rejected(monkeypatch, name, value):
    monkeypatch.setenv(name, value)

    with pytest.raises(ValidationError):
        Settings()


def test_invalid_key_is_not_shown_in_the_error(monkeypatch):
    monkeypatch.setenv("APP_SECRETS__INTERNAL_API_KEY", "short-key")

    with pytest.raises(ValidationError) as error:
        Settings()

    assert "short-key" not in str(error.value)
