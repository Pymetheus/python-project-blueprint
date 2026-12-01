"""Entry point of the application."""

import structlog

from package_name.core.config import Settings, resolve_config_dir
from package_name.core.logger import configure_logging, setup_logging

logger: structlog.stdlib.BoundLogger = structlog.get_logger(__name__)


def main() -> None:
    """Main entry point of the application.

    Performs minimal setup:
      - Initializes minimal logging so errors while loading the configuration are logged
      - Loads configuration for the active environment (APP_ENV)
      - Reconfigures logging from the loaded settings
      - Logs the loaded environment and a simple startup message
    """

    setup_logging()

    settings = Settings.load()

    configure_logging(settings.logging, environment=settings.app_env)

    logger.info("Settings loaded.", config_dir=str(resolve_config_dir()))
    logger.info("Application started.", app_name=settings.app_name, host=settings.database.host)
    logger.info("Reached end of application.")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        logger.critical("Uncaught exception during startup", error=str(e))
        raise
