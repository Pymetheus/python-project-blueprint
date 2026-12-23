"""Entry point of the application."""

import structlog

from package_name.core.config import ConfigurationError, Settings, resolve_config_dir
from package_name.core.logger import configure_logging, setup_logging

logger: structlog.stdlib.BoundLogger = structlog.get_logger(__name__)


def main(argv: list[str] | None = None) -> int:
    """Main entry point of the application.

    Performs minimal setup:
      - Initializes minimal logging so errors while loading the configuration are logged
      - Loads configuration for the active environment (APP_ENV)
      - Reconfigures logging from the loaded settings
      - Logs the loaded environment and a simple startup message

    Args:
        argv: Command-line arguments. Accepted for your own options; not used yet.

    Returns:
        The exit code: 0 on success, 1 after an error, which is logged as one entry.
    """

    setup_logging()

    try:
        try:
            settings = Settings.load()
        except (ConfigurationError, ValueError, OSError) as exc:
            logger.critical("Invalid configuration.", error=str(exc), config_dir=str(resolve_config_dir()))
            return 1

        configure_logging(settings.logging, environment=settings.app_env)

        logger.info("Settings loaded.", config_dir=str(resolve_config_dir()))
        logger.info("Application started.", app_name=settings.app_name, host=settings.database.host)
        logger.info("Reached end of application.")
    except Exception:
        logger.critical("Unexpected error.", exc_info=True)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
