import runpy
import sys

import pytest
import structlog
from structlog.testing import capture_logs

import package_name.main as main_module


def disable_logging_setup(monkeypatch: pytest.MonkeyPatch) -> None:

    def noop(*args: object, **kwargs: object) -> None:
        return None

    monkeypatch.setattr("package_name.core.logger.setup_logging", noop)
    monkeypatch.setattr("package_name.core.logger.configure_logging", noop)
    monkeypatch.setattr(main_module, "setup_logging", noop)
    monkeypatch.setattr(main_module, "configure_logging", noop)


def test_main_emits_startup_event(monkeypatch: pytest.MonkeyPatch) -> None:
    disable_logging_setup(monkeypatch)
    monkeypatch.setattr(main_module, "logger", structlog.get_logger("package_name.main"))

    with capture_logs() as logs:
        main_module.main()

    loaded = [entry for entry in logs if entry["event"] == "Settings loaded."]
    assert len(loaded) == 1
    assert loaded[0]["config_dir"].endswith(".config")

    startup = [entry for entry in logs if entry["event"] == "Application started."]
    assert len(startup) == 1
    assert startup[0]["app_name"] == "[[REPO_NAME]]"
    assert startup[0]["host"] == "db.develop.com"


def test_main_runs_as_script(monkeypatch: pytest.MonkeyPatch) -> None:

    disable_logging_setup(monkeypatch)
    monkeypatch.delitem(sys.modules, "package_name.main", raising=False)

    with capture_logs() as logs:
        runpy.run_module("package_name.main", run_name="__main__")

    assert any(entry["event"] == "Reached end of application." for entry in logs)
