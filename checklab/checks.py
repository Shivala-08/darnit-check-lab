"""Two compliance checks with evidence, plus the naive file-exists versions.

Each check takes a repository path and returns a Result with a verdict
(PASS, FAIL or UNKNOWN), short evidence and a stable reason code.

The security check uses explicit, small rules. It does not understand
natural language. A contact needs positive reporting evidence (a reporting
or disclosure phrase with a security target, or a reporting heading).
Text it cannot interpret safely gets UNKNOWN.

The license check compares text with canonical MIT and Apache-2.0 texts
stored in checklab/licenses/. It recognizes text; it gives no legal advice.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

PASS = "PASS"
FAIL = "FAIL"
UNKNOWN = "UNKNOWN"

# Reason codes are stable, machine-readable names for the result category.
FILE_NOT_FOUND = "FILE_NOT_FOUND"
FILE_UNREADABLE = "FILE_UNREADABLE"
EMPTY_FILE = "EMPTY_FILE"
PLACEHOLDER_CONTENT = "PLACEHOLDER_CONTENT"
FILE_EXISTS = "FILE_EXISTS"
REPORTING_METHOD_FOUND = "REPORTING_METHOD_FOUND"
CONTACT_NEGATED = "CONTACT_NEGATED"
CONTACT_NOT_FOR_REPORTS = "CONTACT_NOT_FOR_REPORTS"
CONTACT_ONLY_IN_CODE_OR_QUOTE = "CONTACT_ONLY_IN_CODE_OR_QUOTE"
CONTACT_UNCONFIRMED = "CONTACT_UNCONFIRMED"
LICENSE_TEXT_MATCH = "LICENSE_TEXT_MATCH"
LICENSE_UNRECOGNIZED = "LICENSE_UNRECOGNIZED"

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
URL_RE = re.compile(r"https?://[^\s<>()]+", re.IGNORECASE)
ADVISORY_PATH_RE = re.compile(r"(?:advisories|/security)(?:[/?#]|$)", re.IGNORECASE)
NEGATION_RE = re.compile(r"\b(?:do not|don't|never|not|no longer|stop)\b", re.IGNORECASE)
INVALIDATION_RE = re.compile(
    r"\b(?:do not|don't|never|no longer|stop|not)\b.{0,40}"
    r"\b(?:monitor(?:ed)?|check(?:ed)?|read|accept|receive|use|valid|active|available)\b"
    r"|\bunmonitored\b|\binactive\b|\brevoked\b|\bdisabled\b"
    r"|\bgoes?\s+unread\b|\bunread\b|\bshut\s+down\b|\bdecommissioned\b"
    r"|\bold\s+(?:email\s+|contact\s+)?address\b"
    r"|\b(?:former|previous)\s+(?:email\s+|contact\s+)?address\b",
    re.IGNORECASE,
)
NON_REPORTING_RE = re.compile(
    r"\b(?:press|sales|media|marketing|partnerships?"
    r"|general (?:enquir|inquir)(?:y|ies)|business (?:enquir|inquir)(?:y|ies)"
    r"|unsubscribe|newsletter|billing|invoices?)\b",
    re.IGNORECASE,
)
# Positive evidence that a contact is for reporting vulnerabilities.
# A sentence without this evidence does not confirm a contact.
REPORTING_EVIDENCE_RE = re.compile(
    r"\b(?:report|reports|reporting|reported|disclos(?:e|es|ed|ing|ure)|submit)\b"
    r".{0,100}\b(?:vulnerabilit(?:y|ies)"
    r"|security\s+(?:issues?|bugs?|flaws?|problems?|incidents?|concerns?|matters?|reports?)"
    r"|exploits?|advis(?:ory|ories)|coordinated disclosure|responsible disclosure)\b"
    r"|\b(?:vulnerabilit(?:y|ies)"
    r"|security\s+(?:issues?|bugs?|flaws?|problems?|incidents?|concerns?|matters?)"
    r"|exploits?|advis(?:ory|ories))\b.{0,100}"
    r"\b(?:report|reports|reporting|reported|disclos(?:e|es|ed|ing|ure)|submit)\b",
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

LICENSES_DIR = Path(__file__).resolve().parent / "licenses"


@dataclass(frozen=True)
class Result:
    verdict: str
    evidence: str
    reason_code: str = ""


@dataclass(frozen=True)
class Contact:
    kind: str
    value: str

    def label(self) -> str:
        return f"{self.kind} {self.value}"


def _find_all(repo: Path, names: tuple[str, ...]) -> list[Path]:
    return [repo / name for name in names if (repo / name).is_file()]


def _label(repo: Path, path: Path) -> str:
    try:
        return path.relative_to(repo).as_posix()
    except ValueError:
        return path.name


def _read_text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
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


def _instruction_text(text: str) -> str:
    """Remove fenced code, inline code and blockquotes before reading contacts."""
    text = CODE_FENCE_RE.sub("\n", text)
    lines = [line for line in text.splitlines() if not line.lstrip().startswith(">")]
    text = "\n".join(lines)
    return INLINE_CODE_RE.sub(" ", text)


def _advisory_urls(sentence: str) -> list[str]:
    found = []
    for match in URL_RE.finditer(sentence):
        url = match.group(0).rstrip(".,;:!?\"'")
        if ADVISORY_PATH_RE.search(url):
            found.append(url)
    return found


def _contacts_in(sentence: str) -> list[Contact]:
    contacts = [Contact("email", match.group(0)) for match in EMAIL_RE.finditer(sentence)]
    contacts.extend(Contact("advisory link", url) for url in _advisory_urls(sentence))
    return contacts


def _check_security_file(repo: Path, path: Path) -> Result:
    label = _label(repo, path)
    text = _read_text(path)
    if text is None:
        return Result(UNKNOWN, f"could not read {label}", FILE_UNREADABLE)
    if not text.strip():
        return Result(FAIL, f"{label} is empty or has whitespace only", EMPTY_FILE)
    if _is_placeholder(text):
        return Result(
            FAIL,
            f"{label} has only a heading, TODO or placeholder",
            PLACEHOLDER_CONTENT,
        )

    active = _instruction_text(text)
    confirmed: list[Contact] = []
    unconfirmed: list[Contact] = []
    rejected: dict[tuple[str, str], str] = {}
    last_contact: Contact | None = None
    reporting_heading = False

    for line in active.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.startswith("#"):
            heading = stripped.lstrip("#").strip()
            reporting_heading = bool(REPORTING_EVIDENCE_RE.search(heading))
            continue
        for sentence in _sentences(stripped):
            contacts = _contacts_in(sentence)
            negated = bool(NEGATION_RE.search(sentence) or INVALIDATION_RE.search(sentence))
            not_for_reports = bool(NON_REPORTING_RE.search(sentence))
            has_evidence = reporting_heading or bool(
                REPORTING_EVIDENCE_RE.search(sentence)
            )

            if negated or not_for_reports:
                reason = CONTACT_NEGATED if negated else CONTACT_NOT_FOR_REPORTS
                if contacts:
                    for contact in contacts:
                        rejected.setdefault((contact.kind, contact.value), reason)
                    last_contact = contacts[-1]
                elif last_contact is not None and PRONOUN_RE.search(sentence):
                    rejected.setdefault((last_contact.kind, last_contact.value), reason)
            else:
                for contact in contacts:
                    key = (contact.kind, contact.value)
                    if key in rejected:
                        continue
                    if has_evidence:
                        if contact not in confirmed:
                            confirmed.append(contact)
                    elif contact not in unconfirmed:
                        unconfirmed.append(contact)
                if contacts:
                    last_contact = contacts[-1]

    valid = [c for c in confirmed if (c.kind, c.value) not in rejected]
    if valid:
        contact = valid[0]
        return Result(
            PASS,
            f"{label} names a reporting way: {contact.label()}",
            REPORTING_METHOD_FOUND,
        )

    if rejected:
        reasons = set(rejected.values())
        if reasons == {CONTACT_NOT_FOR_REPORTS}:
            return Result(
                UNKNOWN,
                f"{label} names a contact, but only for a non-reporting purpose",
                CONTACT_NOT_FOR_REPORTS,
            )
        return Result(
            UNKNOWN,
            f"{label} mentions a contact, but it is negated, revoked or unmonitored",
            CONTACT_NEGATED,
        )

    if unconfirmed:
        return Result(
            UNKNOWN,
            f"{label} names a contact without evidence that it is for vulnerability reporting",
            CONTACT_UNCONFIRMED,
        )

    if _contacts_in(text):
        return Result(
            UNKNOWN,
            f"{label} mentions a contact only in code or a quoted example",
            CONTACT_ONLY_IN_CODE_OR_QUOTE,
        )
    return Result(
        UNKNOWN,
        f"{label} has text, but no reporting contact was confirmed",
        CONTACT_UNCONFIRMED,
    )


def _combine(results: list[Result]) -> Result:
    """Pick the strongest supported result across multiple candidate files."""
    for result in results:
        if result.verdict == PASS:
            return result
    for result in results:
        if result.verdict == UNKNOWN:
            return result
    return results[0]


def check_security_policy(
    repo: str | Path, names: tuple[str, ...] = SECURITY_NAMES
) -> Result:
    """Check that the repository states a way to report a vulnerability."""
    repo_path = Path(repo)
    paths = _find_all(repo_path, names)
    if not paths:
        return Result(FAIL, "no SECURITY.md file found", FILE_NOT_FOUND)
    results = [_check_security_file(repo_path, path) for path in paths]
    return _combine(results)


def _normalize(text: str) -> str:
    """Normalize line endings and repeated whitespace only. Keep the case."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return re.sub(r"\s+", " ", text).strip()


def _canonical_text(name: str) -> str:
    return (LICENSES_DIR / name).read_text(encoding="utf-8")


_MIT_PLACEHOLDER = "Copyright (c) <year> <copyright holders>"
_MIT_NORM = _normalize(_canonical_text("MIT.txt"))
_MIT_INDEX = _MIT_NORM.find(_MIT_PLACEHOLDER)
if _MIT_INDEX == -1:
    raise RuntimeError("canonical MIT text does not contain the expected marker")
_MIT_PREFIX = _MIT_NORM[:_MIT_INDEX]
_MIT_SUFFIX = _MIT_NORM[_MIT_INDEX + len(_MIT_PLACEHOLDER) :]
_MIT_RE = re.compile(
    re.escape(_MIT_PREFIX) + r"Copyright\s*(?:\(c\)|©)\s+\S.*?" + re.escape(_MIT_SUFFIX)
)
_APACHE_NORM = _normalize(_canonical_text("Apache-2.0.txt"))


def _license_kind(text: str) -> str | None:
    """Return the matched canonical license name, or None."""
    norm = _normalize(text)
    if _MIT_RE.fullmatch(norm):
        return "MIT"
    if norm == _APACHE_NORM:
        return "Apache-2.0"
    return None


def _check_license_file(repo: Path, path: Path) -> Result:
    label = _label(repo, path)
    text = _read_text(path)
    if text is None:
        return Result(UNKNOWN, f"could not read {label}", FILE_UNREADABLE)
    if not text.strip():
        return Result(FAIL, f"{label} is empty or has whitespace only", EMPTY_FILE)
    if _is_placeholder(text):
        return Result(
            FAIL,
            f"{label} has only a heading, TODO or placeholder",
            PLACEHOLDER_CONTENT,
        )

    kind = _license_kind(text)
    if kind is not None:
        return Result(
            PASS,
            f"{label} matches canonical {kind} text",
            LICENSE_TEXT_MATCH,
        )
    return Result(
        UNKNOWN,
        f"{label} text does not match canonical MIT or Apache-2.0 text",
        LICENSE_UNRECOGNIZED,
    )


def check_license(repo: str | Path) -> Result:
    """Check that the repository has canonical MIT or Apache-2.0 license text."""
    repo_path = Path(repo)
    paths = _find_all(repo_path, LICENSE_NAMES)
    if not paths:
        return Result(FAIL, "no LICENSE file found", FILE_NOT_FOUND)
    results = [_check_license_file(repo_path, path) for path in paths]
    return _combine(results)


def naive_check_security_policy(repo: str | Path) -> Result:
    """The naive version: pass if any security file exists."""
    paths = _find_all(Path(repo), SECURITY_NAMES)
    if not paths:
        return Result(FAIL, "no SECURITY.md file found", FILE_NOT_FOUND)
    return Result(PASS, f"{_label(Path(repo), paths[0])} exists", FILE_EXISTS)


def naive_check_license(repo: str | Path) -> Result:
    """The naive version: pass if any license file exists."""
    paths = _find_all(Path(repo), LICENSE_NAMES)
    if not paths:
        return Result(FAIL, "no LICENSE file found", FILE_NOT_FOUND)
    return Result(PASS, f"{_label(Path(repo), paths[0])} exists", FILE_EXISTS)


CHECKS = {
    "security-policy": check_security_policy,
    "license": check_license,
}

NAIVE_CHECKS = {
    "security-policy": naive_check_security_policy,
    "license": naive_check_license,
}
