import json
import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

import pytest
import structlog
from structlog.typing import EventDict

from package_name.core.config import LoggingSettings
from package_name.core.logger import (
    configure_logging,
    console_colors,
    environment_processor,
    mask_sensitive_data,
    setup_logging,
)


def console_renderer(handler: logging.Handler) -> object:
    formatter = handler.formatter
    assert isinstance(formatter, structlog.stdlib.ProcessorFormatter)
    return formatter.processors[-1]


def emitted_environment() -> str:
    handler = logging.getLogger().handlers[0]
    record = logging.LogRecord("test", logging.INFO, __file__, 1, "message", None, None)
    environment: str = json.loads(handler.format(record))["_env"]
    return environment


def test_environment_processor_adds_fixed_environment() -> None:
    event = environment_processor("staging")(None, "", {})

    assert event == {"_env": "staging"}


def test_setup_logging_uses_explicit_environment() -> None:
    setup_logging(environment="Prod")

    assert emitted_environment() == "prod"


def test_setup_logging_falls_back_to_app_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("APP_ENV", "TEST")

    setup_logging()

    assert emitted_environment() == "test"


def test_setup_logging_defaults_to_dev(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("APP_ENV", raising=False)

    setup_logging()

    assert emitted_environment() == "dev"


def test_environment_is_read_once_per_setup(monkeypatch: pytest.MonkeyPatch) -> None:
    setup_logging()
    monkeypatch.setenv("APP_ENV", "changed")

    assert emitted_environment() == "dev"


def test_mask_sensitive_data_masks_sensitive_values() -> None:
    event = {
        "username": "user",
        "access_token": "token-value",
        "api_key": "key-value",
        "auth_header": "bearer-value",
        "message": "hello",
    }

    result = mask_sensitive_data(None, "", event)

    assert result == {
        "username": "user",
        "access_token": "********",
        "api_key": "********",
        "auth_header": "********",
        "message": "hello",
    }


def test_mask_sensitive_data_is_case_insensitive() -> None:
    event = {
        "Password": "secret",
        "API_TOKEN": "token-value",
        "client_SECRET": "secret-value",
    }

    result = mask_sensitive_data(None, "", event)

    assert all(value == "********" for value in result.values())


def test_mask_sensitive_data_matches_whole_key_segments_only() -> None:
    event = {
        "monkey": "banana",
        "author": "alice",
        "keyboard": "qwerty",
        "db.password": "secret",
        "x-auth-token": "token-value",
        "apiKey": "key-value",
    }

    result = mask_sensitive_data(None, "", event)

    assert result == {
        "monkey": "banana",
        "author": "alice",
        "keyboard": "qwerty",
        "db.password": "********",
        "x-auth-token": "********",
        "apiKey": "********",
    }


def test_setup_logging_configures_pretty_console_logging() -> None:
    setup_logging(pretty_print=True)

    root_logger = logging.getLogger()

    assert root_logger.level == logging.INFO
    assert len(root_logger.handlers) == 1
    assert not isinstance(root_logger.handlers[0], logging.FileHandler)
    assert isinstance(console_renderer(root_logger.handlers[0]), structlog.dev.ConsoleRenderer)


def test_setup_logging_configures_json_console_logging() -> None:
    setup_logging(pretty_print=False)

    root_logger = logging.getLogger()

    assert root_logger.level == logging.INFO
    assert len(root_logger.handlers) == 1
    assert not isinstance(root_logger.handlers[0], logging.FileHandler)
    assert isinstance(console_renderer(root_logger.handlers[0]), structlog.processors.JSONRenderer)


def test_setup_logging_creates_rotating_log_file(tmp_path: Path) -> None:
    setup_logging(
        write_to_disk=True,
        log_dir=tmp_path,
        pretty_print=False,
    )

    log_file = tmp_path / "logs.json"

    assert log_file.exists()
    assert log_file.is_file()

    root_logger = logging.getLogger()

    assert len(root_logger.handlers) == 2
    assert any(isinstance(handler, RotatingFileHandler) for handler in root_logger.handlers)
    assert any(
        isinstance(handler, logging.StreamHandler) and not isinstance(handler, RotatingFileHandler)
        for handler in root_logger.handlers
    )


def test_configure_logging_uses_json_renderer_from_settings() -> None:
    configure_logging(LoggingSettings(json_output=True, level="WARNING"))

    root_logger = logging.getLogger()

    assert root_logger.level == logging.WARNING
    assert len(root_logger.handlers) == 1
    assert isinstance(console_renderer(root_logger.handlers[0]), structlog.processors.JSONRenderer)


def test_configure_logging_uses_console_renderer_from_settings() -> None:
    configure_logging(LoggingSettings(json_output=False, level="DEBUG"))

    root_logger = logging.getLogger()

    assert root_logger.level == logging.DEBUG
    assert isinstance(console_renderer(root_logger.handlers[0]), structlog.dev.ConsoleRenderer)


def test_configure_logging_writes_to_disk_from_settings(tmp_path: Path) -> None:
    configure_logging(LoggingSettings(write_to_disk=True, dir=tmp_path))

    assert (tmp_path / "logs.json").is_file()
    assert any(isinstance(handler, RotatingFileHandler) for handler in logging.getLogger().handlers)


def test_mask_sensitive_data_masks_nested_dicts() -> None:
    event = {"headers": {"Authorization": "bearer-value", "Accept": "application/json"}}

    result = mask_sensitive_data(None, "", event)

    assert result["headers"] == {"Authorization": "********", "Accept": "application/json"}


def test_mask_sensitive_data_masks_dicts_inside_lists() -> None:
    event = {"users": [{"name": "alice", "password": "secret"}, ("plain", {"api_key": "key-value"})]}

    result = mask_sensitive_data(None, "", event)

    assert result["users"] == [{"name": "alice", "password": "********"}, ("plain", {"api_key": "********"})]


def test_mask_sensitive_data_does_not_mutate_nested_values() -> None:
    headers = {"token": "token-value"}

    mask_sensitive_data(None, "", {"headers": headers})

    assert headers == {"token": "token-value"}


def test_mask_sensitive_data_keeps_harmless_nested_keys() -> None:
    event = {"book": {"author": "alice", "monkey": "banana", 1: "number-key"}}

    result = mask_sensitive_data(None, "", event)

    assert result["book"] == {"author": "alice", "monkey": "banana", 1: "number-key"}


def test_configure_logging_uses_rotation_settings(tmp_path: Path) -> None:
    configure_logging(LoggingSettings(write_to_disk=True, dir=tmp_path, max_file_size_mb=2, backup_count=5))

    file_handler = next(h for h in logging.getLogger().handlers if isinstance(h, RotatingFileHandler))
    assert file_handler.maxBytes == 2 * 1024 * 1024
    assert file_handler.backupCount == 5


def format_error(*, pretty_print: bool) -> str:
    setup_logging(pretty_print=pretty_print)
    handler = logging.getLogger().handlers[0]
    try:
        raise ZeroDivisionError("division by zero")
    except ZeroDivisionError:
        record = logging.LogRecord("test", logging.ERROR, __file__, 1, "boom", None, sys.exc_info())
    return handler.format(record)


def test_json_output_contains_the_traceback() -> None:
    event = json.loads(format_error(pretty_print=False))

    assert event["exception"].startswith("Traceback")
    assert "ZeroDivisionError: division by zero" in event["exception"]


def test_console_renderer_receives_the_unformatted_exception() -> None:
    output = format_error(pretty_print=True)

    formatter = logging.getLogger().handlers[0].formatter
    assert isinstance(formatter, structlog.stdlib.ProcessorFormatter)
    assert structlog.processors.format_exc_info not in [*(formatter.foreign_pre_chain or []), *formatter.processors]
    assert "Traceback" in output
    assert "ZeroDivisionError" in output


def test_disabled_levels_skip_the_processor_chain(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    calls: list[str] = []

    def record_call(_: object, __: str, event_dict: EventDict) -> EventDict:
        calls.append(str(event_dict["event"]))
        return event_dict

    monkeypatch.setattr("package_name.core.logger.mask_sensitive_data", record_call)
    setup_logging(level=logging.WARNING)
    logger = structlog.get_logger("level-test")

    logger.debug("hidden")
    logger.warning("shown")

    assert calls == ["shown"]
    assert "hidden" not in capsys.readouterr().out


class FakeStdout:
    def __init__(self, *, tty: bool) -> None:
        self.tty = tty

    def isatty(self) -> bool:
        return self.tty


def allow_colors(monkeypatch: pytest.MonkeyPatch, *, tty: bool) -> None:
    monkeypatch.setattr("sys.platform", "linux")
    monkeypatch.setattr("sys.stdout", FakeStdout(tty=tty))
    monkeypatch.delenv("NO_COLOR", raising=False)
    monkeypatch.delenv("FORCE_COLOR", raising=False)


def test_console_colors_follow_the_terminal(monkeypatch: pytest.MonkeyPatch) -> None:
    allow_colors(monkeypatch, tty=True)
    assert console_colors() is True

    allow_colors(monkeypatch, tty=False)
    assert console_colors() is False


def test_no_color_disables_colors(monkeypatch: pytest.MonkeyPatch) -> None:
    allow_colors(monkeypatch, tty=True)
    monkeypatch.setenv("NO_COLOR", "1")

    assert console_colors() is False


def test_force_color_enables_colors_without_a_terminal(monkeypatch: pytest.MonkeyPatch) -> None:
    allow_colors(monkeypatch, tty=False)
    monkeypatch.setenv("FORCE_COLOR", "1")

    assert console_colors() is True


def test_windows_without_colorama_has_no_colors(monkeypatch: pytest.MonkeyPatch) -> None:
    allow_colors(monkeypatch, tty=True)
    monkeypatch.setattr("sys.platform", "win32")
    monkeypatch.setattr("importlib.util.find_spec", lambda name: None)

    assert console_colors() is False
