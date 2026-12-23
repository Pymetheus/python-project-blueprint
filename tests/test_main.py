import json
import subprocess
import sys
from pathlib import Path

import pytest

from package_name.main import main


def test_valid_configuration_logs_startup_events_and_returns_zero(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("LOGGING__JSON_OUTPUT", "true")

    exit_code = main([])

    loaded, started, ended = map(json.loads, capsys.readouterr().out.splitlines())
    assert exit_code == 0
    assert loaded["event"] == "Settings loaded."
    assert loaded["config_dir"].endswith(".config")
    assert started["event"] == "Application started."
    assert started["app_name"] == "[[REPO_NAME]]"
    assert started["host"] == "db.develop.com"
    assert ended["event"] == "Reached end of application."


@pytest.mark.parametrize(
    "command",
    [
        [sys.executable, "-m", "package_name.main"],
        [str(Path(sys.executable).with_name("DISTRIBUTION-NAME"))],
    ],
    ids=["module", "console-script"],
)
def test_mistyped_section_exits_with_one_log_line(
    command: list[str], monkeypatch: pytest.MonkeyPatch, config_dir: Path
) -> None:
    (config_dir / "config.dev.toml").write_text('[databse]\nhost = "db.local"\n', encoding="utf-8")
    monkeypatch.setenv("APP_CONFIG_DIR", str(config_dir))

    result = subprocess.run(command, capture_output=True, encoding="utf-8", check=False)  # noqa: S603

    assert result.returncode == 1
    assert result.stderr == ""
    (line,) = result.stdout.splitlines()
    entry = json.loads(line)
    assert entry["event"] == "Invalid configuration."
    assert "databse" in entry["error"]
    assert "exception" not in entry


def test_missing_config_file_returns_one_and_names_the_path(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], config_dir: Path
) -> None:
    monkeypatch.setenv("APP_CONFIG_DIR", str(config_dir))

    exit_code = main([])

    (line,) = capsys.readouterr().out.splitlines()
    entry = json.loads(line)
    assert exit_code == 1
    assert entry["event"] == "Invalid configuration."
    assert str(config_dir.resolve() / "config.dev.toml") in entry["error"]


def test_rejected_secret_returns_one_and_is_not_logged(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("LOGGING__PASSWORD", "hunter2")

    exit_code = main([])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "logging.password" in captured.out
    assert "hunter2" not in captured.out + captured.err


def test_unexpected_error_while_loading_settings_returns_one_with_one_entry(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv("USERPROFILE", raising=False)
    monkeypatch.delenv("HOMEPATH", raising=False)
    monkeypatch.setenv("APP_CONFIG_DIR", "~no-such-user/config")

    exit_code = main([])

    (line,) = capsys.readouterr().out.splitlines()
    entry = json.loads(line)
    assert exit_code == 1
    assert entry["event"] == "Unexpected error."
    assert "RuntimeError" in entry["exception"]


def test_unexpected_error_returns_one_with_the_traceback_in_one_entry(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    log_dir = tmp_path / "not-a-directory"
    log_dir.touch()
    monkeypatch.setenv("LOGGING__WRITE_TO_DISK", "true")
    monkeypatch.setenv("LOGGING__DIR", str(log_dir))

    exit_code = main([])

    (line,) = capsys.readouterr().out.splitlines()
    entry = json.loads(line)
    assert exit_code == 1
    assert entry["event"] == "Unexpected error."
    assert "Traceback (most recent call last)" in entry["exception"]
    assert "FileExistsError" in entry["exception"]
