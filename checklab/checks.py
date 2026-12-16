"""Two compliance checks with evidence, plus the naive file-exists versions.

Each check takes a repository path and returns a Result with a verdict
(PASS, FAIL or UNKNOWN) and a short evidence string.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

PASS = "PASS"
FAIL = "FAIL"
UNKNOWN = "UNKNOWN"

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
ADVISORY_RE = re.compile(r"https?://\S*(?:advisories|/security)", re.IGNORECASE)
NEGATION_RE = re.compile(r"\b(?:do not|don't|never|not|no longer|stop)\b", re.IGNORECASE)
PLACEHOLDER_RE = re.compile(
    r"^\W*(?:todo|tbd|to be added|to be written|to do|placeholder|coming soon)\b",
    re.IGNORECASE,
)

SECURITY_NAMES = ("SECURITY.md", "SECURITY.txt", "SECURITY.rst", ".github/SECURITY.md")
LICENSE_NAMES = (
    "LICENSE",
    "LICENSE.md",
    "LICENSE.txt",
    "LICENCE",
    "LICENCE.md",
    "LICENCE.txt",
    "COPYING",
    "COPYING.txt",
)


@dataclass(frozen=True)
class Result:
    verdict: str
    evidence: str


def _find(repo: Path, names: tuple[str, ...]) -> Path | None:
    for name in names:
        path = repo / name
        if path.is_file():
            return path
    return None


def _lines(text: str) -> list[str]:
    return [line.strip() for line in text.splitlines()]


def _is_placeholder(text: str) -> bool:
    """True when the file has only headings, rules, blanks or TODO markers."""
    for line in _lines(text):
        if not line:
            continue
        if line.startswith("#"):
            continue
        if re.fullmatch(r"[-=_*]{3,}", line):
            continue
        if PLACEHOLDER_RE.match(line):
            continue
        return False
    return True


def _sentences(text: str) -> list[str]:
    # Split at sentence ends and new lines, but not at dots inside an email.
    parts = re.split(r"(?<=[.!?])\s+|\n+", text)
    return [part.strip() for part in parts if part.strip()]


def _confirmed_contact(text: str) -> str | None:
    """Return the first reporting contact that is not negated in its sentence."""
    for sentence in _sentences(text):
        for match in EMAIL_RE.finditer(sentence):
            if not NEGATION_RE.search(sentence):
                return f"email {match.group(0)}"
        for match in ADVISORY_RE.finditer(sentence):
            if not NEGATION_RE.search(sentence):
                return f"advisory link {match.group(0)}"
    return None


def check_security_policy(repo: str | Path) -> Result:
    """Check that the repository states a way to report a vulnerability."""
    path = _find(Path(repo), SECURITY_NAMES)
    if path is None:
        return Result(FAIL, "no SECURITY.md file found")
    text = path.read_text(encoding="utf-8", errors="replace")
    if not text.strip():
        return Result(FAIL, f"{path.name} is empty")
    if _is_placeholder(text):
        return Result(FAIL, f"{path.name} has only a heading, TODO or placeholder")

    contact = _confirmed_contact(text)
    if contact is not None:
        return Result(PASS, f"{path.name} names a reporting way: {contact}")

    has_contact = bool(EMAIL_RE.search(text) or ADVISORY_RE.search(text))
    if has_contact:
        return Result(
            UNKNOWN,
            f"{path.name} mentions a contact, but it is negated or not a reporting way",
        )
    return Result(UNKNOWN, f"{path.name} has text, but no reporting contact was confirmed")


def _normalize(text: str) -> str:
    text = text.lower()
    text = text.replace("\u2019", "'").replace("\u201c", '"').replace("\u201d", '"')
    return re.sub(r"\s+", " ", text).strip()


def _license_kind(text: str) -> str | None:
    norm = _normalize(text)
    mit_parts = (
        "permission is hereby granted, free of charge, to any person obtaining a copy",
        "the software is provided \"as is\", without warranty of any kind",
    )
    if all(part in norm for part in mit_parts):
        return "MIT"
    apache_parts = (
        "apache license",
        "version 2.0",
        "apache.org/licenses/",
    )
    if all(part in norm for part in apache_parts):
        return "Apache-2.0"
    return None


def check_license(repo: str | Path) -> Result:
    """Check that the repository has license text matching MIT or Apache-2.0."""
    path = _find(Path(repo), LICENSE_NAMES)
    if path is None:
        return Result(FAIL, "no LICENSE file found")
    text = path.read_text(encoding="utf-8", errors="replace")
    if not text.strip():
        return Result(FAIL, f"{path.name} is empty")
    if _is_placeholder(text):
        return Result(FAIL, f"{path.name} has only a heading, TODO or placeholder")

    kind = _license_kind(text)
    if kind is not None:
        return Result(PASS, f"{path.name} matches the {kind} license text")
    return Result(UNKNOWN, f"{path.name} has text, but it does not match MIT or Apache-2.0")


def naive_check_security_policy(repo: str | Path) -> Result:
    """The naive version: pass if any security file exists."""
    path = _find(Path(repo), SECURITY_NAMES)
    if path is None:
        return Result(FAIL, "no SECURITY.md file found")
    return Result(PASS, f"{path.name} exists")


def naive_check_license(repo: str | Path) -> Result:
    """The naive version: pass if any license file exists."""
    path = _find(Path(repo), LICENSE_NAMES)
    if path is None:
        return Result(FAIL, "no LICENSE file found")
    return Result(PASS, f"{path.name} exists")


CHECKS = {
    "security-policy": check_security_policy,
    "license": check_license,
}

NAIVE_CHECKS = {
    "security-policy": naive_check_security_policy,
    "license": naive_check_license,
}
