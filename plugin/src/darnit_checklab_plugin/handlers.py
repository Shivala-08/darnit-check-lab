"""Custom sieve handler: the checklab security-policy check.

This adapter keeps the same explicit rules as checklab/checks.py. It uses
only the verified Darnit handler interface (HandlerContext, HandlerResult,
HandlerResultStatus) so the core checks stay independent of Darnit.
"""

from __future__ import annotations

import re
from pathlib import Path

from darnit.sieve.handler_registry import (
    HandlerContext,
    HandlerResult,
    HandlerResultStatus,
)

DEFAULT_FILES = (
    "SECURITY.md",
    "SECURITY.txt",
    "SECURITY.rst",
    ".github/SECURITY.md",
)
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
URL_RE = re.compile(r"https?://[^\s<>()]+", re.IGNORECASE)
ADVISORY_PATH_RE = re.compile(r"(?:advisories|/security)(?:[/?#]|$)", re.IGNORECASE)
NEGATION_RE = re.compile(r"\b(?:do not|don't|never|not|no longer|stop)\b", re.IGNORECASE)
INVALIDATION_RE = re.compile(
    r"\b(?:do not|don't|never|no longer|stop|not)\b.{0,40}"
    r"\b(?:monitor(?:ed)?|check(?:ed)?|read|accept|receive|use|valid|active|available)\b"
    r"|\bunmonitored\b|\binactive\b|\brevoked\b|\bdisabled\b",
    re.IGNORECASE,
)
NON_REPORTING_RE = re.compile(
    r"\b(?:press|sales|media|marketing|partnerships?"
    r"|general (?:enquir|inquir)(?:y|ies)|business (?:enquir|inquir)(?:y|ies))\b",
    re.IGNORECASE,
)
PRONOUN_RE = re.compile(
    r"\b(?:this|that|the|such)\s+(?:email|address|mailbox|inbox|link|url|contact)\b"
    r"|\bit\b|\bhere\b",
    re.IGNORECASE,
)
CODE_FENCE_RE = re.compile(
    r"^[ \t]*(`{3,}|~{3,})[^\n]*\n.*?^[ \t]*\1[ \t]*$",
    re.MULTILINE | re.DOTALL,
)
INLINE_CODE_RE = re.compile(r"`[^`\n]*`")
PLACEHOLDER_RE = re.compile(
    r"^\W*(?:todo|tbd|to be added|to be written|to do|placeholder|coming soon)\b",
    re.IGNORECASE,
)


def _is_placeholder(text: str) -> bool:
    for line in (part.strip() for part in text.splitlines()):
        if not line or line.startswith("#") or re.fullmatch(r"[-=_*]{3,}", line):
            continue
        if PLACEHOLDER_RE.match(line):
            continue
        return False
    return True


def _sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+|\n+", text)
    return [part.strip() for part in parts if part.strip()]


def _instruction_text(text: str) -> str:
    text = CODE_FENCE_RE.sub("\n", text)
    lines = [line for line in text.splitlines() if not line.lstrip().startswith(">")]
    text = "\n".join(lines)
    return INLINE_CODE_RE.sub(" ", text)


def _contacts_in(sentence: str) -> list[tuple[str, str]]:
    contacts = [("email", match.group(0)) for match in EMAIL_RE.finditer(sentence)]
    for match in URL_RE.finditer(sentence):
        url = match.group(0).rstrip(".,;:!?\"'")
        if ADVISORY_PATH_RE.search(url):
            contacts.append(("advisory link", url))
    return contacts


def _label(repo: Path, path: Path) -> str:
    try:
        return path.relative_to(repo).as_posix()
    except ValueError:
        return path.name


def _result(status: HandlerResultStatus, message: str, label, reason_code: str, **extra):
    evidence = {"file": label, "reason_code": reason_code}
    evidence.update(extra)
    return HandlerResult(status=status, message=message, evidence=evidence)


def _check_file(repo: Path, path: Path) -> HandlerResult:
    label = _label(repo, path)
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return _result(
            HandlerResultStatus.INCONCLUSIVE,
            f"could not read {label}",
            label,
            "FILE_UNREADABLE",
        )
    if not text.strip():
        return _result(
            HandlerResultStatus.FAIL,
            f"{label} is empty or has whitespace only",
            label,
            "EMPTY_FILE",
        )
    if _is_placeholder(text):
        return _result(
            HandlerResultStatus.FAIL,
            f"{label} has only a heading, TODO or placeholder",
            label,
            "PLACEHOLDER_CONTENT",
        )

    active = _instruction_text(text)
    confirmed: list[tuple[str, str]] = []
    rejected: dict[tuple[str, str], str] = {}
    last_contact: tuple[str, str] | None = None

    for sentence in _sentences(active):
        contacts = _contacts_in(sentence)
        negated = bool(NEGATION_RE.search(sentence) or INVALIDATION_RE.search(sentence))
        not_for_reports = bool(NON_REPORTING_RE.search(sentence))

        if negated or not_for_reports:
            reason = "CONTACT_NEGATED" if negated else "CONTACT_NOT_FOR_REPORTS"
            if contacts:
                for contact in contacts:
                    rejected.setdefault(contact, reason)
                last_contact = contacts[-1]
            elif last_contact is not None and PRONOUN_RE.search(sentence):
                rejected.setdefault(last_contact, reason)
        else:
            for contact in contacts:
                if contact not in rejected and contact not in confirmed:
                    confirmed.append(contact)
            if contacts:
                last_contact = contacts[-1]

    valid = [contact for contact in confirmed if contact not in rejected]
    if valid:
        kind, value = valid[0]
        return _result(
            HandlerResultStatus.PASS,
            f"{label} names a reporting way: {kind} {value}",
            label,
            "REPORTING_METHOD_FOUND",
            contact=value,
        )

    if rejected:
        reasons = set(rejected.values())
        if reasons == {"CONTACT_NOT_FOR_REPORTS"}:
            return _result(
                HandlerResultStatus.INCONCLUSIVE,
                f"{label} names a contact, but only for a non-reporting purpose",
                label,
                "CONTACT_NOT_FOR_REPORTS",
            )
        return _result(
            HandlerResultStatus.INCONCLUSIVE,
            f"{label} mentions a contact, but it is negated, revoked or unmonitored",
            label,
            "CONTACT_NEGATED",
        )

    if _contacts_in(text):
        return _result(
            HandlerResultStatus.INCONCLUSIVE,
            f"{label} mentions a contact only in code or a quoted example",
            label,
            "CONTACT_ONLY_IN_CODE_OR_QUOTE",
        )
    return _result(
        HandlerResultStatus.INCONCLUSIVE,
        f"{label} has text, but no reporting contact was confirmed",
        label,
        "CONTACT_UNCONFIRMED",
    )


def security_policy_handler(config: dict, context: HandlerContext) -> HandlerResult:
    """Return PASS, FAIL, or INCONCLUSIVE with the same rules as checklab."""
    repo = Path(context.local_path)
    names = tuple(config.get("files", DEFAULT_FILES))
    paths = [repo / name for name in names if (repo / name).is_file()]
    if not paths:
        return _result(
            HandlerResultStatus.FAIL,
            "no SECURITY.md file found",
            None,
            "FILE_NOT_FOUND",
        )

    results = [_check_file(repo, path) for path in paths]
    for result in results:
        if result.status == HandlerResultStatus.PASS:
            return result
    for result in results:
        if result.status == HandlerResultStatus.INCONCLUSIVE:
            return result
    return results[0]
