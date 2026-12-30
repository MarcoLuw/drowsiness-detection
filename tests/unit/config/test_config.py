import pytest
from pydantic import ValidationError

from config import Settings


def test_environment_overrides_yaml_and_selects_the_matching_threshold(monkeypatch):
    monkeypatch.setenv("APP_MODEL__ACTIVE", "qwen")
    monkeypatch.setenv("APP_MODEL__PROMPT_METHOD", "zero_shot")
    monkeypatch.setenv("APP_MODEL__OPTIONS__QWEN__DROWSY_THRESHOLD__ZERO_SHOT", "0.65")

    assert Settings().model.drowsy_threshold == 0.65


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("APP_MODEL__OPTIONS__INTERNVL__DROWSY_THRESHOLD__FEW_SHOT", "80"),
        ("APP_MODEL__ACTIVE", "unknown"),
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
