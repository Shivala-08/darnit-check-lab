"""darnit-checklab — Darnit plugin that ports the checklab security-policy check."""

from pathlib import Path

from .implementation import ChecklabImplementation


def register() -> ChecklabImplementation:
    """Entry point called by Darnit plugin discovery."""
    return ChecklabImplementation()


def get_framework_path() -> Path:
    """Entry point for framework TOML config discovery."""
    return Path(__file__).parent / "checklab.toml"


__all__ = ["ChecklabImplementation", "register", "get_framework_path"]
