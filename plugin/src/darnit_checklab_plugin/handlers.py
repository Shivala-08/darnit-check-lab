"""Sieve handler adapter for the checklab security-policy check.

The plugin wheel includes the core checklab package (see plugin/pyproject.toml),
so this handler translates the core Result into Darnit's handler contract.
"""

from __future__ import annotations

from pathlib import Path

from darnit.sieve.handler_registry import (
    HandlerContext,
    HandlerResult,
    HandlerResultStatus,
)

from checklab.checks import (
    FAIL,
    PASS,
    UNKNOWN,
    check_license,
    check_security_policy,
)

DEFAULT_FILES = (
    "SECURITY.md",
    "SECURITY.txt",
    "SECURITY.rst",
    ".github/SECURITY.md",
)

STATUS_MAP = {
    PASS: HandlerResultStatus.PASS,
    FAIL: HandlerResultStatus.FAIL,
    UNKNOWN: HandlerResultStatus.INCONCLUSIVE,
}


def security_policy_handler(config: dict, context: HandlerContext) -> HandlerResult:
    """Translate the core checklab Result into a Darnit HandlerResult."""
    names = tuple(config.get("files", DEFAULT_FILES))
    result = check_security_policy(Path(context.local_path), names=names)
    return HandlerResult(
        status=STATUS_MAP[result.verdict],
        message=result.evidence,
        evidence={"reason_code": result.reason_code},
    )


def license_handler(config: dict, context: HandlerContext) -> HandlerResult:
    """Translate the core checklab license Result into a Darnit HandlerResult."""
    result = check_license(Path(context.local_path))
    return HandlerResult(
        status=STATUS_MAP[result.verdict],
        message=result.evidence,
        evidence={"reason_code": result.reason_code},
    )
