"""Top-level package of the application."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("DISTRIBUTION-NAME")
except PackageNotFoundError:
    __version__ = "unknown"
