"""Compliance implementation for the checklab framework."""

from __future__ import annotations

from pathlib import Path


class ChecklabImplementation:
    """Darnit implementation with one control, loaded from checklab.toml."""

    @property
    def name(self) -> str:
        return "checklab"

    @property
    def display_name(self) -> str:
        return "checklab — Security Policy Verdicts"

    @property
    def version(self) -> str:
        import importlib.metadata

        try:
            return importlib.metadata.version("darnit-checklab")
        except importlib.metadata.PackageNotFoundError:
            return "dev"

    @property
    def spec_version(self) -> str:
        return "checklab v0.1"

    def get_framework_config_path(self) -> Path | None:
        return Path(__file__).parent / "checklab.toml"

    def register_handlers(self) -> None:
        from darnit.sieve.handler_registry import get_sieve_handler_registry

        from .handlers import security_policy_handler

        registry = get_sieve_handler_registry()
        registry.set_plugin_context(self.name)
        registry.register(
            "security_policy",
            phase="deterministic",
            handler_fn=security_policy_handler,
            description="Check SECURITY.md names a reporting way (checklab rules)",
            ceiling={"pass", "fail"},
        )
        registry.set_plugin_context(None)
