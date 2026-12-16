"""Custom sieve handler: the checklab security-policy check."""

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
ADVISORY_RE = re.compile(r"https?://\S*(?:advisories|/security)", re.IGNORECASE)
NEGATION_RE = re.compile(r"\b(?:do not|don't|never|not|no longer|stop)\b", re.IGNORECASE)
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


def _confirmed_contact(text: str) -> str | None:
    for sentence in _sentences(text):
        for match in EMAIL_RE.finditer(sentence):
            if not NEGATION_RE.search(sentence):
                return f"email {match.group(0)}"
        for match in ADVISORY_RE.finditer(sentence):
            if not NEGATION_RE.search(sentence):
                return f"advisory link {match.group(0)}"
    return None


def security_policy_handler(config: dict, context: HandlerContext) -> HandlerResult:
    """Return PASS, FAIL, or INCONCLUSIVE with the same evidence as checklab."""
    repo = Path(context.local_path)
    names = tuple(config.get("files", DEFAULT_FILES))
    path = next((repo / name for name in names if (repo / name).is_file()), None)

    if path is None:
        return HandlerResult(
            status=HandlerResultStatus.FAIL,
            message="no SECURITY.md file found",
            evidence={"file": None},
        )
    text = path.read_text(encoding="utf-8", errors="replace")
    if not text.strip():
        return HandlerResult(
            status=HandlerResultStatus.FAIL,
            message=f"{path.name} is empty",
            evidence={"file": path.name},
        )
    if _is_placeholder(text):
        return HandlerResult(
            status=HandlerResultStatus.FAIL,
            message=f"{path.name} has only a heading, TODO or placeholder",
            evidence={"file": path.name},
        )

    contact = _confirmed_contact(text)
    if contact is not None:
        return HandlerResult(
            status=HandlerResultStatus.PASS,
            message=f"{path.name} names a reporting way: {contact}",
            evidence={"file": path.name, "contact": contact},
        )

    has_contact = bool(EMAIL_RE.search(text) or ADVISORY_RE.search(text))
    if has_contact:
        message = f"{path.name} mentions a contact, but it is negated or not a reporting way"
    else:
        message = f"{path.name} has text, but no reporting contact was confirmed"
    return HandlerResult(
        status=HandlerResultStatus.INCONCLUSIVE,
        message=message,
        evidence={"file": path.name, "unconfirmed": True},
    )
