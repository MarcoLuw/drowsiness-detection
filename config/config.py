"""Typed settings, read from settings.yaml, .env and environment variables."""

from enum import StrEnum
from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, SecretStr, model_validator
from pydantic_settings import (
    BaseSettings,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
    YamlConfigSettingsSource,
)

ROOT = Path(__file__).resolve().parent.parent

Ratio = Annotated[float, Field(ge=0, le=1)]
GreyLevel = Annotated[float, Field(ge=0, le=255)]
Positive = Annotated[float, Field(gt=0)]
PositiveInt = Annotated[int, Field(gt=0)]


class PromptMethod(StrEnum):
    ZERO_SHOT = "zero_shot"
    FEW_SHOT = "few_shot"


class CheckMode(StrEnum):
    REJECT = "reject"
    LOG_ONLY = "log_only"
    OFF = "off"


class Section(BaseModel):
    """Base of every settings section: read-only, and a misspelt option is an error."""

    model_config = ConfigDict(extra="forbid", frozen=True)


class ServicesSettings(Section):
    screening_url: HttpUrl
    supervisor_url: HttpUrl
    timeout_seconds: Positive


class DrowsyThreshold(Section):
    zero_shot: Ratio
    few_shot: Ratio


class ModelOption(Section):
    drowsy_threshold: DrowsyThreshold


class ModelSettings(Section):
    base_url: HttpUrl
    active: str
    prompt_method: PromptMethod
    timeout_seconds: Positive
    max_retries: Annotated[int, Field(ge=0)]
    temperature: Annotated[float, Field(ge=0)]
    seed: int
    max_tokens: PositiveInt
    top_logprobs: PositiveInt
    options: dict[str, ModelOption]

    @model_validator(mode="after")
    def active_model_has_options(self) -> Self:
        if self.active not in self.options:
            raise ValueError(f"active model {self.active!r} is not one of {sorted(self.options)}")
        return self

    @property
    def drowsy_threshold(self) -> float:
        """Threshold of the active model with the active prompt method."""
        return getattr(self.options[self.active].drowsy_threshold, self.prompt_method.value)


class UploadSettings(Section):
    max_size_mb: Positive
    max_requests_per_minute: PositiveInt


class PhotoSettings(Section):
    store: bool
    retention_days: PositiveInt


class QualityCheck(Section):
    mode: CheckMode


class TooFarCheck(QualityCheck):
    min_face_side_ratio: Ratio


class FaceCutOffCheck(QualityCheck):
    min_face_inside_ratio: Ratio


class HeadTurnedCheck(QualityCheck):
    max_yaw_degrees: Annotated[float, Field(gt=0, le=90)]


class BrightnessCheck(QualityCheck):
    min: GreyLevel
    max: GreyLevel


class BlurCheck(QualityCheck):
    min: Positive


class EyesCoveredCheck(QualityCheck):
    max_eye_cheek_ratio: Ratio
    max_detail: Positive


class GlareCheck(QualityCheck):
    white_level: GreyLevel
    max_white_ratio: Ratio


class MouthCoveredCheck(QualityCheck):
    max_detail: Positive
    min_colour_difference: Positive


class QualityChecks(Section):
    no_face: QualityCheck
    multiple_faces: QualityCheck
    too_far: TooFarCheck
    face_cut_off: FaceCutOffCheck
    head_turned: HeadTurnedCheck
    brightness: BrightnessCheck
    blur: BlurCheck
    eyes_covered: EyesCoveredCheck
    glare: GlareCheck
    mouth_covered: MouthCoveredCheck


class QualitySettings(Section):
    image_max_side: PositiveInt
    face_model_path: Path
    jpeg_quality: Annotated[int, Field(ge=1, le=100)]
    checks: QualityChecks


class UiSettings(Section):
    max_failed_attempts: PositiveInt


class StorageSettings(Section):
    data_dir: Path


class LoggingSettings(Section):
    level: Literal["DEBUG", "INFO", "WARNING", "ERROR"]
    dir: Path
    max_file_mb: Positive
    backup_count: PositiveInt


class SecretSettings(Section):
    internal_api_key: Annotated[SecretStr, Field(min_length=32)]
    model_api_key: SecretStr | None = None


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        yaml_file=ROOT / "config" / "settings.yaml",
        yaml_file_encoding="utf-8",
        env_file=ROOT / ".env",
        env_file_encoding="utf-8",
        env_prefix="APP_",
        env_nested_delimiter="__",
        extra="forbid",
        frozen=True,
        hide_input_in_errors=True,  # an invalid key must not appear in the logs
    )

    services: ServicesSettings
    model: ModelSettings
    upload: UploadSettings
    photos: PhotoSettings
    quality: QualitySettings
    ui: UiSettings
    storage: StorageSettings
    logging: LoggingSettings
    secrets: SecretSettings

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        """Highest priority first."""
        yaml_settings = YamlConfigSettingsSource(settings_cls)
        return init_settings, env_settings, dotenv_settings, yaml_settings


@lru_cache
def get_settings() -> Settings:
    """The settings of this process, read once."""
    return Settings()
