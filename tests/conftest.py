import logging
from collections.abc import Iterator
from pathlib import Path

import pytest

REPOSITORY_CONFIG_DIR = Path(__file__).resolve().parents[1] / ".config"


@pytest.fixture(autouse=True)
def app_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """Run every test against the repository's development configuration, independent of the CWD.

    Settings resolve APP_ENV and APP_CONFIG_DIR when they are loaded, so setting them per test is enough.
    """

    monkeypatch.setenv("APP_ENV", "dev")
    monkeypatch.setenv("APP_CONFIG_DIR", str(REPOSITORY_CONFIG_DIR))


@pytest.fixture(autouse=True)
def restore_root_logging() -> Iterator[None]:
    """Restore the root logger after tests that call setup_logging(), which replaces its handlers."""

    root = logging.getLogger()
    handlers, level = root.handlers[:], root.level
    yield
    for handler in root.handlers:
        if handler not in handlers:
            handler.close()
    root.handlers[:] = handlers
    root.setLevel(level)


@pytest.fixture
def config_dir(tmp_path: Path) -> Path:
    """An empty configuration directory for tests that write their own config files."""

    directory = tmp_path / "config"
    directory.mkdir()
    return directory
