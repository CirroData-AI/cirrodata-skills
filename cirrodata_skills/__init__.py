"""Installed entry points for the CirroData Skills control plane."""

from importlib.metadata import PackageNotFoundError, version


try:
    __version__ = version("cirrodata-skills")
except PackageNotFoundError:  # source checkout without installed metadata
    __version__ = "0+unknown"


__all__ = ["__version__"]
