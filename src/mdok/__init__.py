"""mdok - Document-grade Markdown Reader for CLI."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("mdok")
except PackageNotFoundError:
    __version__ = "0.1.5"
