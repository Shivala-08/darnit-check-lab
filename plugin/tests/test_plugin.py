"""Tests for the darnit-checklab plugin. Skipped when darnit is not installed."""

from pathlib import Path

import pytest

darnit = pytest.importorskip("darnit")

from darnit.sieve.handler_registry import HandlerContext, HandlerResultStatus  # noqa: E402

from darnit_checklab_plugin import register  # noqa: E402
from darnit_checklab_plugin.handlers import (  # noqa: E402
    license_handler,
    security_policy_handler,
)

EXAMPLES = Path(__file__).resolve().parents[2] / "examples"


def run_handler(path: Path):
    return security_policy_handler(
        {}, HandlerContext(local_path=str(path), control_id="CL-01.01")
    )


SECURITY_CASES = [
    ("sec-missing", HandlerResultStatus.FAIL, "FILE_NOT_FOUND"),
    ("sec-empty", HandlerResultStatus.FAIL, "EMPTY_FILE"),
    ("sec-whitespace", HandlerResultStatus.FAIL, "EMPTY_FILE"),
    ("sec-heading-only", HandlerResultStatus.FAIL, "PLACEHOLDER_CONTENT"),
    ("sec-heading-todo", HandlerResultStatus.FAIL, "PLACEHOLDER_CONTENT"),
    ("sec-email", HandlerResultStatus.PASS, "REPORTING_METHOD_FOUND"),
    ("sec-advisory", HandlerResultStatus.PASS, "REPORTING_METHOD_FOUND"),
    ("sec-unknown", HandlerResultStatus.INCONCLUSIVE, "CONTACT_UNCONFIRMED"),
    ("sec-negated-email", HandlerResultStatus.INCONCLUSIVE, "CONTACT_NEGATED"),
    ("sec-unmonitored", HandlerResultStatus.INCONCLUSIVE, "CONTACT_NEGATED"),
    ("sec-multiple", HandlerResultStatus.PASS, "REPORTING_METHOD_FOUND"),
    ("sec-press", HandlerResultStatus.INCONCLUSIVE, "CONTACT_NOT_FOR_REPORTS"),
    ("sec-malformed", HandlerResultStatus.INCONCLUSIVE, "CONTACT_UNCONFIRMED"),
    (
        "sec-code-example",
        HandlerResultStatus.INCONCLUSIVE,
        "CONTACT_ONLY_IN_CODE_OR_QUOTE",
    ),
    ("sec-multiple-files", HandlerResultStatus.PASS, "REPORTING_METHOD_FOUND"),
]


@pytest.mark.parametrize(("example", "expected", "reason"), SECURITY_CASES)
def test_handler_matches_checklab_verdicts(example, expected, reason):
    result = run_handler(EXAMPLES / example)
    assert result.status == expected
    assert result.message
    assert result.evidence["reason_code"] == reason


LICENSE_CASES = [
    ("lic-missing", HandlerResultStatus.FAIL, "FILE_NOT_FOUND"),
    ("lic-empty", HandlerResultStatus.FAIL, "EMPTY_FILE"),
    ("lic-mit", HandlerResultStatus.PASS, "LICENSE_TEXT_MATCH"),
    ("lic-apache", HandlerResultStatus.PASS, "LICENSE_TEXT_MATCH"),
    ("lic-not-mit", HandlerResultStatus.INCONCLUSIVE, "LICENSE_UNRECOGNIZED"),
]


@pytest.mark.parametrize(("example", "expected", "reason"), LICENSE_CASES)
def test_license_handler_matches_checklab_verdicts(example, expected, reason):
    result = license_handler(
        {}, HandlerContext(local_path=str(EXAMPLES / example), control_id="CL-02.01")
    )
    assert result.status == expected
    assert result.message
    assert result.evidence["reason_code"] == reason


def test_handler_does_not_expose_local_path() -> None:
    result = run_handler(EXAMPLES / "sec-negated-email")
    assert str(EXAMPLES) not in result.message
    assert result.evidence["reason_code"] == "CONTACT_NEGATED"


def test_plugin_identity_and_config():
    impl = register()
    assert impl.name == "checklab"
    config = impl.get_framework_config_path()
    assert config is not None
    assert config.exists()
    text = config.read_text(encoding="utf-8")
    assert "CL-01.01" in text
    assert "CL-02.01" in text


def test_plugin_registers_handler():
    from darnit.sieve.handler_registry import get_sieve_handler_registry

    impl = register()
    impl.register_handlers()
    registry = get_sieve_handler_registry()
    assert registry.get("security_policy") is not None or "security_policy" in getattr(
        registry, "_handlers", {}
    )
    assert registry.get("license") is not None or "license" in getattr(
        registry, "_handlers", {}
    )
