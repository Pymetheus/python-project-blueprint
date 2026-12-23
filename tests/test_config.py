from pathlib import Path

import pytest
from pydantic import ValidationError

from package_name.core.config import ConfigurationError, LoggingSettings, Settings, resolve_environment


def write_toml(directory: Path, env: str, content: str) -> Path:
    path = directory / f"config.{env}.toml"
    path.write_text(content, encoding="utf-8")
    return path


def test_load_uses_the_active_environment_configuration() -> None:
    settings = Settings.load()

    assert settings.app_name == "[[REPO_NAME]]"
    assert settings.database.host == "db.develop.com"


def test_load_uses_explicit_environment_and_config_dir(config_dir: Path) -> None:
    write_toml(config_dir, "staging", 'app_name = "staging-app"\n[database]\nhost = "db.staging"\n')

    settings = Settings.load(env="staging", config_dir=config_dir)

    assert settings.app_name == "staging-app"
    assert settings.database.host == "db.staging"


def test_load_resolves_app_env_and_config_dir_at_call_time(monkeypatch: pytest.MonkeyPatch, config_dir: Path) -> None:
    write_toml(config_dir, "qa", '[database]\nhost = "db.qa"\n')
    monkeypatch.setenv("APP_ENV", "QA")
    monkeypatch.setenv("APP_CONFIG_DIR", str(config_dir))

    settings = Settings.load()

    assert settings.database.host == "db.qa"


def test_missing_toml_file_raises_configuration_error(config_dir: Path) -> None:
    with pytest.raises(ConfigurationError) as error:
        Settings.load(env="prod", config_dir=config_dir)

    message = str(error.value)
    assert str(config_dir.resolve() / "config.prod.toml") in message
    assert "APP_CONFIG_DIR" in message


@pytest.mark.parametrize("name", ["../x", "prod/../dev", "..\\x", "a b", "", "prod.local"])
def test_invalid_environment_names_are_rejected(name: str) -> None:
    with pytest.raises(ConfigurationError):
        Settings.load(env=name)


def test_environment_name_is_normalized() -> None:
    assert resolve_environment("  PROD ") == "prod"


def test_empty_app_env_falls_back_to_dev(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_ENV", "")

    assert resolve_environment() == "dev"


def test_development_configuration_uses_console_logging() -> None:
    settings = Settings.load(env="dev")

    assert settings.logging.json_output is False


def test_environment_overrides_toml_configuration(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE__HOST", "override-host")

    settings = Settings.load()

    assert settings.database.host == "override-host"


def test_precedence_environment_over_dotenv_over_toml(monkeypatch: pytest.MonkeyPatch, config_dir: Path) -> None:
    write_toml(config_dir, "dev", '[database]\nhost = "toml-host"\nport = 1111\n')
    (config_dir / ".env.dev").write_text("DATABASE__HOST=dotenv-host\nDATABASE__PORT=2222\n", encoding="utf-8")
    monkeypatch.setenv("DATABASE__PORT", "3333")

    settings = Settings.load(env="dev", config_dir=config_dir)

    assert settings.database.host == "dotenv-host"
    assert settings.database.port == 3333


def test_dotenv_file_is_optional(config_dir: Path) -> None:
    write_toml(config_dir, "dev", '[database]\nhost = "toml-host"\n')

    settings = Settings.load(env="dev", config_dir=config_dir)

    assert settings.database.host == "toml-host"


def test_invalid_environment_configuration_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE__PORT", "0")

    with pytest.raises(ValidationError):
        Settings.load()


def test_logging_json_flag_can_be_overridden_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LOGGING__JSON_OUTPUT", "true")

    settings = Settings.load(env="dev")

    assert settings.logging.json_output is True


def test_logging_level_is_validated() -> None:
    assert LoggingSettings(level="debug").level == "DEBUG"

    with pytest.raises(ValidationError):
        LoggingSettings(level="verbose")


def test_direct_instantiation_reads_no_configuration_files() -> None:
    settings = Settings()

    assert settings.app_name == "[[REPO_NAME]]"
    assert settings.database.host == "localhost"


def test_load_stores_the_resolved_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_ENV", " DEV ")

    settings = Settings.load()

    assert settings.app_env == "dev"


def test_invalid_app_env_is_rejected_without_load(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_ENV", "../prod")

    with pytest.raises(ValidationError):
        Settings()


def test_log_rotation_is_read_from_toml() -> None:
    settings = Settings.load()

    assert settings.logging.max_file_size_mb == 10
    assert settings.logging.backup_count == 3


@pytest.mark.parametrize(("field", "value"), [("max_file_size_mb", 0), ("backup_count", -1)])
def test_invalid_log_rotation_values_are_rejected(field: str, value: int) -> None:
    with pytest.raises(ValidationError):
        LoggingSettings.model_validate({field: value})


def test_nested_settings_are_frozen() -> None:
    settings = Settings.load()

    with pytest.raises(ValidationError):
        settings.database.port = 1


def test_unknown_key_in_a_toml_section_is_rejected(config_dir: Path) -> None:
    write_toml(config_dir, "dev", '[logging]\nlevle = "DEBUG"\n')

    with pytest.raises(ValidationError, match="levle"):
        Settings.load(env="dev", config_dir=config_dir)


def test_mistyped_toml_section_is_rejected(config_dir: Path) -> None:
    write_toml(config_dir, "dev", '[databse]\nhost = "db.local"\n')

    with pytest.raises(ValidationError, match="databse"):
        Settings.load(env="dev", config_dir=config_dir)


def test_unrelated_dotenv_entry_is_ignored(config_dir: Path) -> None:
    write_toml(config_dir, "dev", "")
    (config_dir / ".env.dev").write_text("OTHER_TOOL=1\nDATABASE__HOST=dotenv-host\n", encoding="utf-8")

    settings = Settings.load(env="dev", config_dir=config_dir)

    assert settings.database.host == "dotenv-host"


def test_unknown_nested_environment_variable_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LOGGING__LEVLE", "DEBUG")

    with pytest.raises(ValidationError, match="levle"):
        Settings.load()


def test_rejected_values_are_not_shown_in_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LOGGING__PASSWORD", "hunter2")

    with pytest.raises(ValidationError) as error:
        Settings.load()

    assert "hunter2" not in str(error.value)


def test_invalid_values_still_name_the_field(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE__PORT", "0")

    with pytest.raises(ValidationError) as error:
        Settings.load()

    assert "database.port" in str(error.value)
    assert "input_value" not in str(error.value)
