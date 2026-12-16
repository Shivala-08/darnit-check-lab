"""Tests for the darnit-checklab plugin. Skipped when darnit is not installed."""

from pathlib import Path

import pytest

darnit = pytest.importorskip("darnit")

from darnit.sieve.handler_registry import HandlerContext, HandlerResultStatus  # noqa: E402

from darnit_checklab_plugin import register  # noqa: E402
from darnit_checklab_plugin.handlers import security_policy_handler  # noqa: E402

EXAMPLES = Path(__file__).resolve().parents[2] / "examples"


def run_handler(path: Path):
    return security_policy_handler({}, HandlerContext(local_path=str(path), control_id="CL-01.01"))


@pytest.mark.parametrize(
    ("example", "expected"),
    [
        ("sec-missing", HandlerResultStatus.FAIL),
        ("sec-empty", HandlerResultStatus.FAIL),
        ("sec-heading-todo", HandlerResultStatus.FAIL),
        ("sec-email", HandlerResultStatus.PASS),
        ("sec-advisory", HandlerResultStatus.PASS),
        ("sec-unknown", HandlerResultStatus.INCONCLUSIVE),
        ("sec-negated-email", HandlerResultStatus.INCONCLUSIVE),
    ],
)
def test_handler_matches_checklab_verdicts(example, expected):
    result = run_handler(EXAMPLES / example)
    assert result.status == expected
    assert result.message


def test_plugin_identity_and_config():
    impl = register()
    assert impl.name == "checklab"
    config = impl.get_framework_config_path()
    assert config is not None
    assert config.exists()
    assert "CL-01.01" in config.read_text(encoding="utf-8")


def test_plugin_registers_handler():
    from darnit.sieve.handler_registry import get_sieve_handler_registry

    impl = register()
    impl.register_handlers()
    registry = get_sieve_handler_registry()
    assert registry.get("security_policy") is not None or "security_policy" in getattr(
        registry, "_handlers", {}
    )
