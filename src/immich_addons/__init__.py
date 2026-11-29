"""immich-add-ons package metadata."""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("immich-add-ons")
except PackageNotFoundError:  # pragma: no cover - local editable fallback
    __version__ = "0.1.0"
