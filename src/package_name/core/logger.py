"""Logging setup with structlog: JSON or console output, optional rotating log file, sensitive values masked."""

import importlib.util
import logging
import os
import re
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import TYPE_CHECKING, Any

import structlog
from structlog.typing import EventDict, Processor, WrappedLogger

if TYPE_CHECKING:
    from package_name.core.config import LoggingSettings

SENSITIVE_KEY_SEGMENTS = frozenset(
    {"password", "passwd", "token", "secret", "key", "apikey", "auth", "authorization", "credential", "credentials"}
)
KEY_SEGMENT_SEPARATORS = re.compile(r"[_\-.]+")
MASK = "********"


def setup_logging(
    write_to_disk: bool = False,
    log_dir: Path | None = None,
    pretty_print: bool = False,
    level: int | str = logging.INFO,
    environment: str | None = None,
    max_file_size_mb: int = 10,
    backup_count: int = 3,
) -> None:
    """Configure structlog and standard logging for the application.

    Args:
        write_to_disk: Whether to save logs to a physical file.
        log_dir: Directory where log files will be stored.
        pretty_print: Use colorized console output instead of JSON.
        level: The logging level (e.g., logging.INFO or "INFO").
        environment: Environment name added to every event as `_env`.
            Falls back to `APP_ENV`, then to `dev`, read once per call.
        max_file_size_mb: Size in MB at which the log file is rotated.
        backup_count: Number of rotated log files to keep.
    """

    environment_name = (environment or os.getenv("APP_ENV") or "dev").strip().lower()

    custom_processors: list[Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_logger_name,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        environment_processor(environment_name),
        structlog.stdlib.ExtraAdder(),
        mask_sensitive_data,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.StackInfoRenderer(),
    ]

    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            *custom_processors,
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )

    json_processors: list[Processor] = [structlog.processors.format_exc_info, structlog.processors.JSONRenderer()]
    handlers: list[logging.Handler] = []

    if write_to_disk:
        log_dir = log_dir or Path(".log")
        log_dir.mkdir(parents=True, exist_ok=True)
        file_handler = RotatingFileHandler(
            log_dir / "logs.json",
            maxBytes=max_file_size_mb * 1024 * 1024,
            backupCount=backup_count,
            encoding="utf-8",
        )
        handlers.append(with_renderer(file_handler, json_processors, custom_processors))

    console_processors: list[Processor] = (
        [structlog.dev.ConsoleRenderer(colors=console_colors())] if pretty_print else json_processors
    )
    handlers.append(with_renderer(logging.StreamHandler(sys.stdout), console_processors, custom_processors))

    logging.basicConfig(level=level, handlers=handlers, force=True)


def with_renderer(handler: logging.Handler, processors: list[Processor], pre_chain: list[Processor]) -> logging.Handler:
    """Attach a structlog formatter that renders events with `processors` to a logging handler.

    Args:
        handler: The handler to configure.
        processors: The final processors, ending with a renderer such as `JSONRenderer`.
        pre_chain: Processors applied to log records from the standard library.

    Returns:
        The same handler, with its formatter set.
    """

    handler.setFormatter(
        structlog.stdlib.ProcessorFormatter(
            foreign_pre_chain=pre_chain,
            processors=[structlog.stdlib.ProcessorFormatter.remove_processors_meta, *processors],
        )
    )
    return handler


def console_colors() -> bool:
    """Decide whether console output is colored, following structlog's default rules.

    Returns:
        False if `NO_COLOR` is set, True if `FORCE_COLOR` is set, otherwise whether stdout is a terminal.
        Always False on Windows without colorama, which structlog needs for colors there.
    """

    if sys.platform == "win32" and importlib.util.find_spec("colorama") is None:
        return False
    if os.environ.get("NO_COLOR"):
        return False
    if os.environ.get("FORCE_COLOR"):
        return True
    return sys.stdout is not None and sys.stdout.isatty()


def configure_logging(settings: LoggingSettings, environment: str | None = None) -> None:
    """Configure logging from the application's logging settings.

    Args:
        settings: The `logging` section of the loaded settings.
        environment: The active environment, usually `Settings.app_env`.
    """

    setup_logging(
        write_to_disk=settings.write_to_disk,
        log_dir=settings.dir,
        pretty_print=not settings.json_output,
        level=settings.level,
        environment=environment,
        max_file_size_mb=settings.max_file_size_mb,
        backup_count=settings.backup_count,
    )


def environment_processor(environment: str) -> Processor:
    """Create a processor that adds a fixed environment name to every log event.

    Args:
        environment: The environment name, stored under the `_env` key.

    Returns:
        A structlog processor.
    """

    def add_environment_info(_: WrappedLogger, __: str, event_dict: EventDict) -> EventDict:
        event_dict["_env"] = environment
        return event_dict

    return add_environment_info


def mask_sensitive_data(_: WrappedLogger, __: str, event_dict: EventDict) -> EventDict:
    """Mask the values of log event keys that contain a sensitive key segment, including nested keys.

    Args:
        _: The logger instance (unused).
        __: The method name (unused).
        event_dict: The current log event dictionary.

    Returns:
        Updated dictionary with sensitive values replaced by asterisks.
    """

    for key, value in list(event_dict.items()):
        event_dict[key] = MASK if is_sensitive_key(key) else mask_nested(value)
    return event_dict


def is_sensitive_key(key: object) -> bool:
    """Check whether a key contains a sensitive key segment.

    Non-string keys are never sensitive.
    """

    if not isinstance(key, str):
        return False
    return not SENSITIVE_KEY_SEGMENTS.isdisjoint(KEY_SEGMENT_SEPARATORS.split(key.lower()))


def mask_nested(value: Any) -> Any:
    """Return a copy of `value` with sensitive keys masked in all nested dicts, lists and tuples."""

    if isinstance(value, dict):
        return {key: MASK if is_sensitive_key(key) else mask_nested(item) for key, item in value.items()}
    if isinstance(value, list):
        return [mask_nested(item) for item in value]
    if isinstance(value, tuple):
        return tuple(mask_nested(item) for item in value)
    return value
