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

    # Legacy protocol members required by darnit-core 0.1.1 on PyPI.
    # Controls come from checklab.toml, so these return empty data.
    def get_all_controls(self) -> list:
        return []

    def get_controls_by_level(self, level: int) -> list:
        return []

    def get_rules_catalog(self) -> dict:
        return {}

    def get_remediation_registry(self) -> dict:
        return {}

    def register_controls(self) -> None:
        return None

    def register_handlers(self) -> None:
        import inspect

        from darnit.sieve.handler_registry import get_sieve_handler_registry

        from .handlers import license_handler, security_policy_handler

        registry = get_sieve_handler_registry()
        # darnit-core 0.1.1 on PyPI takes default_authority; newer builds take ceiling.
        params = inspect.signature(registry.register).parameters
        if "default_authority" in params:
            authority = {"default_authority": "dispositive"}
        else:
            authority = {"ceiling": {"pass", "fail"}}
        registry.set_plugin_context(self.name)
        registry.register(
            "security_policy",
            phase="deterministic",
            handler_fn=security_policy_handler,
            description="Check SECURITY.md names a reporting way (checklab rules)",
            **authority,
        )
        registry.register(
            "license",
            phase="deterministic",
            handler_fn=license_handler,
            description="Check LICENSE text against canonical texts (checklab rules)",
            **authority,
        )
        registry.set_plugin_context(None)
