"""Run every check against every example repository and print the report.

Usage:
    python -m checklab.runner            # checks with verdict rules
    python -m checklab.runner --naive    # naive file-exists checks (before)

The example repositories are hand-authored fixtures. Results show behavior
on this controlled set only, not general real-world accuracy.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

from .checks import CHECKS, FAIL, NAIVE_CHECKS, PASS, UNKNOWN, Result

EXAMPLES_DIR = Path(__file__).resolve().parent.parent / "examples"


@dataclass(frozen=True)
class Case:
    name: str
    check: str
    expected: str


CASES = [
    # Security policy
    Case("sec-missing", "security-policy", FAIL),
    Case("sec-empty", "security-policy", FAIL),
    Case("sec-whitespace", "security-policy", FAIL),
    Case("sec-heading-only", "security-policy", FAIL),
    Case("sec-heading-todo", "security-policy", FAIL),
    Case("sec-email", "security-policy", PASS),
    Case("sec-advisory", "security-policy", PASS),
    Case("sec-unknown", "security-policy", UNKNOWN),
    Case("sec-negated-email", "security-policy", UNKNOWN),
    Case("sec-unmonitored", "security-policy", UNKNOWN),
    Case("sec-multiple", "security-policy", PASS),
    Case("sec-press", "security-policy", UNKNOWN),
    Case("sec-malformed", "security-policy", UNKNOWN),
    Case("sec-code-example", "security-policy", UNKNOWN),
    Case("sec-multiple-files", "security-policy", PASS),
    Case("sec-unread", "security-policy", UNKNOWN),
    Case("sec-shutdown", "security-policy", UNKNOWN),
    Case("sec-old-address", "security-policy", UNKNOWN),
    Case("sec-unsubscribe", "security-policy", UNKNOWN),
    Case("sec-billing", "security-policy", UNKNOWN),
    Case("sec-no-reporting-evidence", "security-policy", UNKNOWN),
    # License
    Case("lic-missing", "license", FAIL),
    Case("lic-empty", "license", FAIL),
    Case("lic-whitespace-only", "license", FAIL),
    Case("lic-heading-only", "license", FAIL),
    Case("lic-heading-todo", "license", FAIL),
    Case("lic-mit", "license", PASS),
    Case("lic-mit-whitespace", "license", PASS),
    Case("lic-apache", "license", PASS),
    Case("lic-mit-truncated", "license", UNKNOWN),
    Case("lic-mit-changed-clause", "license", UNKNOWN),
    Case("lic-mit-extra-clause", "license", UNKNOWN),
    Case("lic-mit-name-only", "license", UNKNOWN),
    Case("lic-apache-truncated", "license", UNKNOWN),
    Case("lic-other", "license", UNKNOWN),
    Case("lic-not-mit", "license", UNKNOWN),
]


def run(naive: bool = False, examples: Path = EXAMPLES_DIR) -> int:
    checks = NAIVE_CHECKS if naive else CHECKS
    mode = "naive file-exists checks" if naive else "checks with verdict rules"
    print(f"darnit-check-lab report ({mode})")
    print()
    print(
        f"{'case':<24} {'check':<16} {'expected':<9} {'verdict':<9} "
        f"{'reason':<32} evidence"
    )
    print("-" * 132)

    correct = 0
    false_passes: list[tuple[Case, Result]] = []
    false_fails: list[tuple[Case, Result]] = []
    other_wrong: list[tuple[Case, Result]] = []
    unknown_verdicts = 0

    for case in CASES:
        result = checks[case.check](examples / case.name)
        print(
            f"{case.name:<24} {case.check:<16} {case.expected:<9} "
            f"{result.verdict:<9} {result.reason_code:<32} {result.evidence}"
        )
        if result.verdict == UNKNOWN:
            unknown_verdicts += 1
        if result.verdict == case.expected:
            correct += 1
        elif result.verdict == PASS and case.expected in (FAIL, UNKNOWN):
            false_passes.append((case, result))
        elif result.verdict == FAIL and case.expected in (PASS, UNKNOWN):
            false_fails.append((case, result))
        else:
            other_wrong.append((case, result))

    incorrect = len(false_passes) + len(false_fails) + len(other_wrong)
    print()
    print(f"Total cases: {len(CASES)}")
    print(f"Correct verdicts: {correct}")
    print(f"False passes: {len(false_passes)}")
    print(f"False fails: {len(false_fails)}")
    print(f"Unknown verdicts (actual): {unknown_verdicts}")
    print(f"Other wrong verdicts: {len(other_wrong)}")
    print(f"Incorrect verdicts: {incorrect}")

    if false_passes:
        print()
        print("False passes (PASS where the expected verdict is FAIL or UNKNOWN):")
        for case, result in false_passes:
            print(
                f"  {case.name} [{case.check}] ({result.reason_code}): "
                f"expected {case.expected}, got PASS - {result.evidence}"
            )

    if false_fails:
        print()
        print("False fails (FAIL where the expected verdict is PASS or UNKNOWN):")
        for case, result in false_fails:
            print(
                f"  {case.name} [{case.check}] ({result.reason_code}): "
                f"expected {case.expected}, got FAIL - {result.evidence}"
            )

    if other_wrong:
        print()
        print("Other wrong cases:")
        for case, result in other_wrong:
            print(
                f"  {case.name} [{case.check}] ({result.reason_code}): "
                f"expected {case.expected}, got {result.verdict} - {result.evidence}"
            )

    return 0


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run checklab checks against example repositories."
    )
    parser.add_argument(
        "--naive", action="store_true", help="use the naive file-exists checks"
    )
    args = parser.parse_args()
    raise SystemExit(run(naive=args.naive))


if __name__ == "__main__":
    main()
