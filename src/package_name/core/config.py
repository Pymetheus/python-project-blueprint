"""Application settings, loaded from TOML, dotenv files and environment variables."""

import logging
import os
import re
from pathlib import Path
from typing import ClassVar, Self

import structlog
from pydantic import BaseModel, ConfigDict, Field, SecretStr, ValidationError, field_validator
from pydantic_settings import (
    BaseSettings,
    DotEnvSettingsSource,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
    TomlConfigSettingsSource,
)

logger = structlog.get_logger(__name__)

DEFAULT_ENV = "dev"
DEFAULT_CONFIG_DIR = Path(".config")
ENV_NAME_PATTERN = re.compile(r"[a-z0-9_-]+")


class ConfigurationError(Exception):
    """Raised when the configuration environment or files cannot be resolved."""


def resolve_environment(env: str | None = None) -> str:
    """Resolve and validate the configuration environment name.

    Args:
        env: Explicit environment name. Falls back to `APP_ENV`, then to `dev`.

    Returns:
        The normalized (lowercase) environment name.

    Raises:
        ConfigurationError: If the name contains anything other than `a-z`, `0-9`, `_` or `-`.
    """

    raw = env if env is not None else (os.getenv("APP_ENV") or DEFAULT_ENV)
    name = raw.strip().lower()

    if not ENV_NAME_PATTERN.fullmatch(name):
        raise ConfigurationError(
            f"Invalid environment name {raw!r}. Use only lowercase letters, digits, '_' and '-' (for example 'dev')."
        )
    return name


def resolve_config_dir(config_dir: Path | None = None) -> Path:
    """Resolve the configuration directory.

    Args:
        config_dir: Explicit directory. Falls back to `APP_CONFIG_DIR`, then to `.config`.
            Relative paths are resolved against the current working directory.

    Returns:
        The absolute configuration directory.
    """

    directory = config_dir if config_dir is not None else Path(os.getenv("APP_CONFIG_DIR") or DEFAULT_CONFIG_DIR)
    return directory.expanduser().resolve()


class DatabaseSettings(BaseModel):
    """Configuration schema for database connections."""

    model_config = ConfigDict(frozen=True, extra="forbid", hide_input_in_errors=True)

    host: str = Field(default="localhost")
    port: int = Field(default=5432, ge=1, le=65535)

    url: SecretStr = Field(default=SecretStr("sqlite:///./default.db"))


class APISettings(BaseModel):
    """Configuration schema for HTTP client settings."""

    model_config = ConfigDict(frozen=True, extra="forbid", hide_input_in_errors=True)

    base_url: str | None = Field(default=None)
    key: SecretStr | None = Field(default=None)


class LoggingSettings(BaseModel):
    """Configuration schema for application logging."""

    model_config = ConfigDict(frozen=True, extra="forbid", hide_input_in_errors=True)

    level: str = Field(default="INFO")
    json_output: bool = Field(default=True)
    write_to_disk: bool = Field(default=False)
    dir: Path = Field(default=Path(".log"))
    max_file_size_mb: int = Field(default=10, ge=1)
    backup_count: int = Field(default=3, ge=0)

    @field_validator("level")
    @classmethod
    def validate_level(cls, value: str) -> str:
        """Normalize the log level name and reject unknown levels.

        Args:
            value: Level name in any case; surrounding whitespace is removed.

        Returns:
            The uppercase level name.

        Raises:
            ValueError: If `logging` does not know the level name.
        """

        level = value.strip().upper()
        if level not in logging.getLevelNamesMapping():
            raise ValueError(f"Unknown log level {value!r}.")
        return level


class Settings(BaseSettings):
    """Main settings class that handles Pydantic validation and environment loading.

    Precedence (highest first): init arguments > process environment > dotenv file > TOML file > defaults.
    """

    _toml_file: ClassVar[Path | None] = None
    _dotenv_file: ClassVar[Path | None] = None

    model_config = SettingsConfigDict(
        env_file_encoding="utf-8",
        env_nested_delimiter="__",
        extra="ignore",
        frozen=True,
        hide_input_in_errors=True,
    )

    # APP Settings
    app_name: str = Field(default="[[REPO_NAME]]")
    app_env: str = Field(default=DEFAULT_ENV, pattern=rf"^{ENV_NAME_PATTERN.pattern}$")

    # Nested APP Settings
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    api: APISettings = Field(default_factory=APISettings)
    logging: LoggingSettings = Field(default_factory=LoggingSettings)

    @field_validator("app_env", mode="before")
    @classmethod
    def normalize_app_env(cls, value: object) -> object:
        """Strip and lowercase `app_env` before it is validated.

        Args:
            value: The raw value. Anything other than a string is passed on unchanged.

        Returns:
            The normalized string, or `value` unchanged.
        """

        return value.strip().lower() if isinstance(value, str) else value

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        """Use the dotenv and TOML files selected by `load()`.

        Instantiating `Settings()` directly (without `load()`) reads neither the TOML nor the dotenv file,
        only init arguments, environment variables and defaults.
        """

        return (
            init_settings,
            env_settings,
            DotEnvSettingsSource(settings_cls, env_file=cls._dotenv_file),
            TomlConfigSettingsSource(settings_cls, toml_file=cls._toml_file),
            file_secret_settings,
        )

    @classmethod
    def load(cls, env: str | None = None, config_dir: Path | None = None) -> Self:
        """Load configuration for one environment from TOML, dotenv and environment variables.

        `env` and `config_dir` default to `APP_ENV` (`dev`) and `APP_CONFIG_DIR` (`.config`),
        read at call time. `config.<env>.toml` must exist; `.env.<env>` is optional.

        Args:
            env: Environment name, for example `dev` or `prod`.
            config_dir: Directory containing the configuration files.

        Returns:
            Validated application settings.

        Raises:
            ConfigurationError: If the environment name is invalid or the TOML file does not exist.
            ValidationError: If configuration values are invalid.
        """

        environment = resolve_environment(env)
        directory = resolve_config_dir(config_dir)
        toml_file = directory / f"config.{environment}.toml"
        env_file = directory / f".env.{environment}"

        if not toml_file.is_file():
            raise ConfigurationError(
                f"Configuration file not found: {toml_file}. "
                f"Create config.{environment}.toml in {directory}, "
                "set APP_CONFIG_DIR to the directory that contains it, or choose another APP_ENV."
            )

        cls._toml_file, cls._dotenv_file = toml_file, env_file
        try:
            return cls(app_env=environment)
        except ValidationError:
            logger.exception("Invalid application configuration", path=str(toml_file))
            raise
        finally:
            cls._toml_file, cls._dotenv_file = None, None
