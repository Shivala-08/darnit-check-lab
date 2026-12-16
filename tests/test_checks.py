"""Tests for the two checks. Each test builds an example repo in tmp_path."""

from pathlib import Path

import pytest

from checklab import checks
from checklab.checks import FAIL, PASS, UNKNOWN, Result
from checklab.runner import CASES, run

MIT_TEXT = """\
MIT License

Copyright (c) 2026 Example

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED.
"""

APACHE_TEXT = """\
Apache License
Version 2.0, January 2004
http://www.apache.org/licenses/

Licensed under the Apache License, Version 2.0 (the "License");
you may not use this file except in compliance with the License.
You may obtain a copy of the License at
http://www.apache.org/licenses/LICENSE-2.0
"""


def repo(tmp_path: Path, name: str, content: str | None = None) -> Path:
    path = tmp_path / name
    path.mkdir()
    if content is not None:
        (path / name).write_text(content, encoding="utf-8")
    return path


# Security policy: one case per row of the verdict table, plus adversarial.

def test_security_missing_file_fails(tmp_path):
    result = checks.check_security_policy(tmp_path)
    assert result.verdict == FAIL
    assert "no SECURITY.md" in result.evidence


def test_security_empty_file_fails(tmp_path):
    (tmp_path / "SECURITY.md").write_text("", encoding="utf-8")
    result = checks.check_security_policy(tmp_path)
    assert result.verdict == FAIL
    assert "empty" in result.evidence


def test_security_heading_and_todo_fails(tmp_path):
    (tmp_path / "SECURITY.md").write_text(
        "# Security Policy\n\nTODO: add contact details.\n", encoding="utf-8"
    )
    result = checks.check_security_policy(tmp_path)
    assert result.verdict == FAIL
    assert "placeholder" in result.evidence


def test_security_email_passes(tmp_path):
    (tmp_path / "SECURITY.md").write_text(
        "Please report vulnerabilities to security@example.com.\n", encoding="utf-8"
    )
    result = checks.check_security_policy(tmp_path)
    assert result.verdict == PASS
    assert "security@example.com" in result.evidence


def test_security_advisory_link_passes(tmp_path):
    (tmp_path / "SECURITY.md").write_text(
        "Report issues at https://github.com/example/app/security/advisories/new.\n",
        encoding="utf-8",
    )
    result = checks.check_security_policy(tmp_path)
    assert result.verdict == PASS
    assert "advisory link" in result.evidence


def test_security_real_text_without_contact_is_unknown(tmp_path):
    (tmp_path / "SECURITY.md").write_text(
        "We take security seriously and review all reports.\n", encoding="utf-8"
    )
    result = checks.check_security_policy(tmp_path)
    assert result.verdict == UNKNOWN
    assert "no reporting contact" in result.evidence


def test_security_negated_email_is_not_a_false_pass(tmp_path):
    # Adversarial: names an address but says not to use it.
    (tmp_path / "SECURITY.md").write_text(
        "# Security Policy\n\nDo not email security@example.com. "
        "We do not accept reports at this address.\n",
        encoding="utf-8",
    )
    result = checks.check_security_policy(tmp_path)
    assert result.verdict == UNKNOWN
    assert "negated" in result.evidence


# License: one case per row of the verdict table, plus adversarial.

def test_license_missing_file_fails(tmp_path):
    result = checks.check_license(tmp_path)
    assert result.verdict == FAIL
    assert "no LICENSE" in result.evidence


def test_license_empty_file_fails(tmp_path):
    (tmp_path / "LICENSE").write_text("  \n", encoding="utf-8")
    result = checks.check_license(tmp_path)
    assert result.verdict == FAIL
    assert "empty" in result.evidence


def test_license_heading_only_fails(tmp_path):
    (tmp_path / "LICENSE").write_text("# License\n\nTODO\n", encoding="utf-8")
    result = checks.check_license(tmp_path)
    assert result.verdict == FAIL
    assert "placeholder" in result.evidence


def test_license_mit_passes(tmp_path):
    (tmp_path / "LICENSE").write_text(MIT_TEXT, encoding="utf-8")
    result = checks.check_license(tmp_path)
    assert result.verdict == PASS
    assert "MIT" in result.evidence


def test_license_apache_passes(tmp_path):
    (tmp_path / "LICENSE").write_text(APACHE_TEXT, encoding="utf-8")
    result = checks.check_license(tmp_path)
    assert result.verdict == PASS
    assert "Apache-2.0" in result.evidence


def test_license_other_real_text_is_unknown(tmp_path):
    (tmp_path / "LICENSE").write_text(
        "All rights reserved. Proprietary code, no copying allowed.\n",
        encoding="utf-8",
    )
    result = checks.check_license(tmp_path)
    assert result.verdict == UNKNOWN
    assert "does not match" in result.evidence


def test_license_mentioning_name_but_not_text_is_unknown(tmp_path):
    # Adversarial: names MIT but does not contain the license text.
    (tmp_path / "LICENSE").write_text(
        "# License\n\nThis project does not use the MIT License. "
        "Ask the maintainer for the terms.\n",
        encoding="utf-8",
    )
    result = checks.check_license(tmp_path)
    assert result.verdict == UNKNOWN


# Naive checks show the false passes they were built to catch.

def test_naive_security_passes_on_empty_file(tmp_path):
    (tmp_path / "SECURITY.md").write_text("", encoding="utf-8")
    result = checks.naive_check_security_policy(tmp_path)
    assert result.verdict == PASS


def test_naive_license_passes_on_empty_file(tmp_path):
    (tmp_path / "LICENSE").write_text("", encoding="utf-8")
    result = checks.naive_check_license(tmp_path)
    assert result.verdict == PASS


# Runner: all example repos match their expected verdicts with no false passes.

def test_runner_examples_have_no_false_passes(capsys):
    assert run() == 0
    out = capsys.readouterr().out
    assert "False passes: 0" in out
    assert "Other wrong verdicts: 0" in out

def test_runner_naive_mode_shows_false_passes(capsys):
    assert run(naive=True) == 0
    out = capsys.readouterr().out
    assert "False passes:" in out
    assert "False passes: 0" not in out


def test_runner_cases_cover_both_checks():
    check_names = {case.check for case in CASES}
    assert check_names == {"security-policy", "license"}
    for name in check_names:
        assert sum(1 for case in CASES if case.check == name) >= 5
