"""Tests for the two checks. Most tests build example repos in tmp_path."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

from checklab import checks
from checklab.checks import (
    CONTACT_NEGATED,
    CONTACT_NOT_FOR_REPORTS,
    CONTACT_ONLY_IN_CODE_OR_QUOTE,
    CONTACT_UNCONFIRMED,
    EMPTY_FILE,
    FAIL,
    FILE_NOT_FOUND,
    FILE_UNREADABLE,
    LICENSE_TEXT_MATCH,
    LICENSE_UNRECOGNIZED,
    PASS,
    PLACEHOLDER_CONTENT,
    REPORTING_METHOD_FOUND,
    UNKNOWN,
    Result,
)
from checklab.runner import CASES, run

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "examples"
MIT_TEXT = (ROOT / "checklab" / "licenses" / "MIT.txt").read_text(encoding="utf-8")
APACHE_TEXT = (ROOT / "checklab" / "licenses" / "Apache-2.0.txt").read_text(
    encoding="utf-8"
)
MIT_EXAMPLE = MIT_TEXT.replace("<year> <copyright holders>", "2026 Example")


def write_repo(tmp_path: Path, files: dict[str, str]) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    for name, content in files.items():
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="") as handle:
            handle.write(content)
    return repo


# Each row has an independently expected verdict and reason code.

SECURITY_CASES = [
    ("sec-missing", FAIL, FILE_NOT_FOUND),
    ("sec-empty", FAIL, EMPTY_FILE),
    ("sec-whitespace", FAIL, EMPTY_FILE),
    ("sec-heading-only", FAIL, PLACEHOLDER_CONTENT),
    ("sec-heading-todo", FAIL, PLACEHOLDER_CONTENT),
    ("sec-email", PASS, REPORTING_METHOD_FOUND),
    ("sec-advisory", PASS, REPORTING_METHOD_FOUND),
    ("sec-unknown", UNKNOWN, CONTACT_UNCONFIRMED),
    ("sec-negated-email", UNKNOWN, CONTACT_NEGATED),
    ("sec-unmonitored", UNKNOWN, CONTACT_NEGATED),
    ("sec-multiple", PASS, REPORTING_METHOD_FOUND),
    ("sec-press", UNKNOWN, CONTACT_NOT_FOR_REPORTS),
    ("sec-malformed", UNKNOWN, CONTACT_UNCONFIRMED),
    ("sec-code-example", UNKNOWN, CONTACT_ONLY_IN_CODE_OR_QUOTE),
    ("sec-multiple-files", PASS, REPORTING_METHOD_FOUND),
]

LICENSE_CASES = [
    ("lic-missing", FAIL, FILE_NOT_FOUND),
    ("lic-empty", FAIL, EMPTY_FILE),
    ("lic-whitespace-only", FAIL, EMPTY_FILE),
    ("lic-heading-only", FAIL, PLACEHOLDER_CONTENT),
    ("lic-heading-todo", FAIL, PLACEHOLDER_CONTENT),
    ("lic-mit", PASS, LICENSE_TEXT_MATCH),
    ("lic-mit-whitespace", PASS, LICENSE_TEXT_MATCH),
    ("lic-apache", PASS, LICENSE_TEXT_MATCH),
    ("lic-mit-truncated", UNKNOWN, LICENSE_UNRECOGNIZED),
    ("lic-mit-changed-clause", UNKNOWN, LICENSE_UNRECOGNIZED),
    ("lic-mit-extra-clause", UNKNOWN, LICENSE_UNRECOGNIZED),
    ("lic-mit-name-only", UNKNOWN, LICENSE_UNRECOGNIZED),
    ("lic-apache-truncated", UNKNOWN, LICENSE_UNRECOGNIZED),
    ("lic-other", UNKNOWN, LICENSE_UNRECOGNIZED),
    ("lic-not-mit", UNKNOWN, LICENSE_UNRECOGNIZED),
]


@pytest.mark.parametrize(("name", "verdict", "reason"), SECURITY_CASES)
def test_security_examples(name, verdict, reason):
    result = checks.check_security_policy(EXAMPLES / name)
    assert result.verdict == verdict
    assert result.reason_code == reason
    assert result.evidence
    assert str(EXAMPLES) not in result.evidence


@pytest.mark.parametrize(("name", "verdict", "reason"), LICENSE_CASES)
def test_license_examples(name, verdict, reason):
    result = checks.check_license(EXAMPLES / name)
    assert result.verdict == verdict
    assert result.reason_code == reason
    assert result.evidence
    assert str(EXAMPLES) not in result.evidence


# Security policy: extra edge cases built in tmp_path.

def test_security_missing_repo_path_is_fail(tmp_path):
    result = checks.check_security_policy(tmp_path / "does-not-exist")
    assert result.verdict == FAIL
    assert result.reason_code == FILE_NOT_FOUND


def test_security_inline_code_only_is_unknown(tmp_path):
    repo = write_repo(
        tmp_path,
        {"SECURITY.md": "# Security Policy\n\nUse `security@example.com` to report.\n"},
    )
    result = checks.check_security_policy(repo)
    assert result.verdict == UNKNOWN
    assert result.reason_code == CONTACT_ONLY_IN_CODE_OR_QUOTE


def test_security_blockquote_only_is_unknown(tmp_path):
    repo = write_repo(
        tmp_path,
        {"SECURITY.md": "# Security Policy\n\n> Email security@example.com to report.\n"},
    )
    result = checks.check_security_policy(repo)
    assert result.verdict == UNKNOWN
    assert result.reason_code == CONTACT_ONLY_IN_CODE_OR_QUOTE


def test_security_crlf_and_extra_whitespace_still_passes(tmp_path):
    repo = write_repo(
        tmp_path,
        {
            "SECURITY.md": "# Security Policy\r\n\r\nReport to   security@example.com.\r\n"
        },
    )
    result = checks.check_security_policy(repo)
    assert result.verdict == PASS
    assert result.reason_code == REPORTING_METHOD_FOUND


def test_security_nested_file_only(tmp_path):
    repo = write_repo(
        tmp_path,
        {
            ".github/SECURITY.md": "# Security Policy\n\n"
            "Report vulnerabilities at https://example.com/security/report.\n"
        },
    )
    result = checks.check_security_policy(repo)
    assert result.verdict == PASS
    assert result.reason_code == REPORTING_METHOD_FOUND
    assert "email" not in result.evidence


def test_security_multiple_candidate_files_prefers_valid_file(tmp_path):
    repo = write_repo(
        tmp_path,
        {
            "SECURITY.md": "# Security Policy\n\nTODO\n",
            ".github/SECURITY.md": "Report issues to security@example.com.\n",
        },
    )
    result = checks.check_security_policy(repo)
    assert result.verdict == PASS
    assert result.reason_code == REPORTING_METHOD_FOUND
    assert ".github/SECURITY.md" in result.evidence


def test_security_large_file_with_contact_passes(tmp_path):
    body = "# Security Policy\n\n" + ("General policy text. " * 5000)
    body += "\nReport vulnerabilities to security@example.com.\n"
    repo = write_repo(tmp_path, {"SECURITY.md": body})
    result = checks.check_security_policy(repo)
    assert result.verdict == PASS
    assert result.reason_code == REPORTING_METHOD_FOUND


@pytest.mark.parametrize("filename", checks.SECURITY_NAMES)
def test_security_all_candidate_filenames_accepted(tmp_path, filename):
    repo = write_repo(tmp_path, {filename: "Report issues to security@example.com.\n"})
    result = checks.check_security_policy(repo)
    assert result.verdict == PASS
    assert result.reason_code == REPORTING_METHOD_FOUND
    assert filename in result.evidence


def test_security_tilde_code_fence_only_is_unknown(tmp_path):
    repo = write_repo(
        tmp_path,
        {"SECURITY.md": "# Security Policy\n\n~~~\nsecurity@example.com\n~~~\n"},
    )
    result = checks.check_security_policy(repo)
    assert result.verdict == UNKNOWN
    assert result.reason_code == CONTACT_ONLY_IN_CODE_OR_QUOTE


def test_security_pronoun_invalidation_next_sentence_is_unknown(tmp_path):
    repo = write_repo(
        tmp_path,
        {
            "SECURITY.md": "# Security Policy\n\n"
            "Email security@example.com. This address is no longer monitored.\n"
        },
    )
    result = checks.check_security_policy(repo)
    assert result.verdict == UNKNOWN
    assert result.reason_code == CONTACT_NEGATED


def test_security_non_advisory_url_is_unknown(tmp_path):
    repo = write_repo(
        tmp_path,
        {"SECURITY.md": "See https://example.com/docs/overview for project details.\n"},
    )
    result = checks.check_security_policy(repo)
    assert result.verdict == UNKNOWN
    assert result.reason_code == CONTACT_UNCONFIRMED


def test_security_advisory_url_strips_trailing_punctuation(tmp_path):
    repo = write_repo(
        tmp_path,
        {"SECURITY.md": "Report at https://github.com/example/app/security/advisories.\n"},
    )
    result = checks.check_security_policy(repo)
    assert result.verdict == PASS
    assert result.reason_code == REPORTING_METHOD_FOUND
    assert result.evidence.endswith("https://github.com/example/app/security/advisories")


def test_security_combine_prefers_unknown_over_fail(tmp_path):
    repo = write_repo(
        tmp_path,
        {
            "SECURITY.md": "# Security Policy\n\nTODO\n",
            ".github/SECURITY.md": "We take security seriously.\n",
        },
    )
    result = checks.check_security_policy(repo)
    assert result.verdict == UNKNOWN
    assert result.reason_code == CONTACT_UNCONFIRMED


@pytest.mark.skipif(
    not hasattr(os, "geteuid") or os.geteuid() == 0,
    reason="permission test is not reliable as root",
)
def test_security_unreadable_file_is_unknown(tmp_path):
    repo = write_repo(tmp_path, {"SECURITY.md": "security@example.com\n"})
    path = repo / "SECURITY.md"
    path.chmod(0)
    try:
        result = checks.check_security_policy(repo)
    finally:
        path.chmod(0o600)
    assert result.verdict == UNKNOWN
    assert result.reason_code == FILE_UNREADABLE


# License: extra edge cases built in tmp_path.

def test_license_missing_repo_path_is_fail(tmp_path):
    result = checks.check_license(tmp_path / "does-not-exist")
    assert result.verdict == FAIL
    assert result.reason_code == FILE_NOT_FOUND


@pytest.mark.parametrize("filename", checks.LICENSE_NAMES)
def test_license_all_candidate_filenames_accepted(tmp_path, filename):
    repo = write_repo(tmp_path, {filename: MIT_EXAMPLE})
    result = checks.check_license(repo)
    assert result.verdict == PASS
    assert result.reason_code == LICENSE_TEXT_MATCH
    assert filename in result.evidence


def test_license_extra_text_after_license_is_unknown(tmp_path):
    repo = write_repo(tmp_path, {"LICENSE": MIT_EXAMPLE + "\nAdditional restriction.\n"})
    result = checks.check_license(repo)
    assert result.verdict == UNKNOWN
    assert result.reason_code == LICENSE_UNRECOGNIZED


def test_license_copyright_line_can_change(tmp_path):
    repo = write_repo(
        tmp_path,
        {"LICENSE": MIT_TEXT.replace("<year> <copyright holders>", "2030 Jane Doe")},
    )
    result = checks.check_license(repo)
    assert result.verdict == PASS
    assert result.reason_code == LICENSE_TEXT_MATCH


def test_license_copyright_symbol_is_accepted(tmp_path):
    repo = write_repo(
        tmp_path,
        {"LICENSE": MIT_TEXT.replace("(c) <year> <copyright holders>", "© 2026 Example")},
    )
    result = checks.check_license(repo)
    assert result.verdict == PASS
    assert result.reason_code == LICENSE_TEXT_MATCH


def test_license_crlf_and_tabs_still_pass(tmp_path):
    apache = APACHE_TEXT.replace("\n", "\r\n").replace("   ", "\t")
    repo = write_repo(tmp_path, {"LICENSE": apache})
    result = checks.check_license(repo)
    assert result.verdict == PASS
    assert result.reason_code == LICENSE_TEXT_MATCH


def test_license_case_change_is_unknown(tmp_path):
    repo = write_repo(tmp_path, {"LICENSE": MIT_TEXT.lower()})
    result = checks.check_license(repo)
    assert result.verdict == UNKNOWN
    assert result.reason_code == LICENSE_UNRECOGNIZED


def test_license_extra_text_before_license_is_unknown(tmp_path):
    repo = write_repo(tmp_path, {"LICENSE": "Notes about this file.\n\n" + MIT_EXAMPLE})
    result = checks.check_license(repo)
    assert result.verdict == UNKNOWN
    assert result.reason_code == LICENSE_UNRECOGNIZED


def test_license_second_file_is_used_when_first_is_empty(tmp_path):
    repo = write_repo(tmp_path, {"LICENSE": "\n", "COPYING": MIT_EXAMPLE})
    result = checks.check_license(repo)
    assert result.verdict == PASS
    assert result.reason_code == LICENSE_TEXT_MATCH
    assert "COPYING" in result.evidence


@pytest.mark.parametrize("filename", checks.SECURITY_NAMES)
def test_security_all_candidate_filenames_accepted(tmp_path, filename):
    repo = write_repo(tmp_path, {filename: "Report issues to security@example.com.\n"})
    result = checks.check_security_policy(repo)
    assert result.verdict == PASS
    assert result.reason_code == REPORTING_METHOD_FOUND
    assert filename in result.evidence


def test_security_tilde_code_fence_only_is_unknown(tmp_path):
    repo = write_repo(
        tmp_path,
        {"SECURITY.md": "# Security Policy\n\n~~~\nsecurity@example.com\n~~~\n"},
    )
    result = checks.check_security_policy(repo)
    assert result.verdict == UNKNOWN
    assert result.reason_code == CONTACT_ONLY_IN_CODE_OR_QUOTE


def test_security_pronoun_invalidation_next_sentence_is_unknown(tmp_path):
    repo = write_repo(
        tmp_path,
        {
            "SECURITY.md": "# Security Policy\n\n"
            "Email security@example.com. This address is no longer monitored.\n"
        },
    )
    result = checks.check_security_policy(repo)
    assert result.verdict == UNKNOWN
    assert result.reason_code == CONTACT_NEGATED


def test_security_non_advisory_url_is_unknown(tmp_path):
    repo = write_repo(
        tmp_path,
        {"SECURITY.md": "See https://example.com/docs/overview for project details.\n"},
    )
    result = checks.check_security_policy(repo)
    assert result.verdict == UNKNOWN
    assert result.reason_code == CONTACT_UNCONFIRMED


def test_security_advisory_url_strips_trailing_punctuation(tmp_path):
    repo = write_repo(
        tmp_path,
        {"SECURITY.md": "Report at https://github.com/example/app/security/advisories.\n"},
    )
    result = checks.check_security_policy(repo)
    assert result.verdict == PASS
    assert result.reason_code == REPORTING_METHOD_FOUND
    assert result.evidence.endswith("https://github.com/example/app/security/advisories")


def test_security_combine_prefers_unknown_over_fail(tmp_path):
    repo = write_repo(
        tmp_path,
        {
            "SECURITY.md": "# Security Policy\n\nTODO\n",
            ".github/SECURITY.md": "We take security seriously.\n",
        },
    )
    result = checks.check_security_policy(repo)
    assert result.verdict == UNKNOWN
    assert result.reason_code == CONTACT_UNCONFIRMED


@pytest.mark.skipif(
    not hasattr(os, "geteuid") or os.geteuid() == 0,
    reason="permission test is not reliable as root",
)
def test_license_unreadable_file_is_unknown(tmp_path):
    repo = write_repo(tmp_path, {"LICENSE": MIT_EXAMPLE})
    path = repo / "LICENSE"
    path.chmod(0)
    try:
        result = checks.check_license(repo)
    finally:
        path.chmod(0o600)
    assert result.verdict == UNKNOWN
    assert result.reason_code == FILE_UNREADABLE


# Result keeps the old two-field construction compatible.

def test_result_two_field_construction_still_works():
    result = Result(PASS, "example evidence")
    assert result.reason_code == ""


# Naive checks show the false passes they were built to catch.

def test_naive_security_passes_on_empty_file(tmp_path):
    repo = write_repo(tmp_path, {"SECURITY.md": ""})
    result = checks.naive_check_security_policy(repo)
    assert result.verdict == PASS


def test_naive_license_passes_on_empty_file(tmp_path):
    repo = write_repo(tmp_path, {"LICENSE": ""})
    result = checks.naive_check_license(repo)
    assert result.verdict == PASS


# Runner: all example repos match their expected verdicts with no false passes.

def test_runner_examples_have_no_false_passes(capsys):
    assert run() == 0
    out = capsys.readouterr().out
    assert "Total cases: 30" in out
    assert "Correct verdicts: 30" in out
    assert "False passes: 0" in out
    assert "False fails: 0" in out
    assert "Other wrong verdicts: 0" in out
    assert "Incorrect verdicts: 0" in out


def test_runner_naive_mode_shows_false_passes(capsys):
    assert run(naive=True) == 0
    out = capsys.readouterr().out
    assert "False passes: 21" in out
    assert "Correct verdicts: 9" in out
    assert "Incorrect verdicts: 21" in out


def test_runner_cases_cover_both_checks():
    check_names = {case.check for case in CASES}
    assert check_names == {"security-policy", "license"}
    for name in check_names:
        assert sum(1 for case in CASES if case.check == name) >= 5


def test_cli_exit_status_and_naive_flag():
    normal = subprocess.run(
        [sys.executable, "-m", "checklab.runner"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    naive = subprocess.run(
        [sys.executable, "-m", "checklab.runner", "--naive"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert normal.returncode == 0
    assert naive.returncode == 0
    assert "checks with verdict rules" in normal.stdout
    assert "naive file-exists checks" in naive.stdout
    assert "False passes: 0" in normal.stdout
    assert "False passes: 21" in naive.stdout
