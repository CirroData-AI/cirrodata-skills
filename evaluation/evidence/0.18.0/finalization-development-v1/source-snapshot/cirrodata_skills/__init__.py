"""Installed entry points for the CirroData Skills control plane."""

from importlib.metadata import PackageNotFoundError, version
from pathlib import Path


version_file = Path(__file__).resolve().parent.parent / "VERSION"
if version_file.is_file():
    __version__ = version_file.read_text(encoding="utf-8").strip()
else:
    try:
        __version__ = version("cirrodata-skills")
    except PackageNotFoundError:
        __version__ = "0+unknown"


__all__ = ["__version__"]
