"""Run every check against every example repository and print the report.

Usage:
    python -m checklab.runner            # checks with verdict rules
    python -m checklab.runner --naive    # naive file-exists checks (before)
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

from .checks import CHECKS, FAIL, NAIVE_CHECKS, PASS, UNKNOWN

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
    Case("sec-heading-todo", "security-policy", FAIL),
    Case("sec-email", "security-policy", PASS),
    Case("sec-advisory", "security-policy", PASS),
    Case("sec-unknown", "security-policy", UNKNOWN),
    Case("sec-negated-email", "security-policy", UNKNOWN),
    # License
    Case("lic-missing", "license", FAIL),
    Case("lic-empty", "license", FAIL),
    Case("lic-heading-todo", "license", FAIL),
    Case("lic-mit", "license", PASS),
    Case("lic-apache", "license", PASS),
    Case("lic-other", "license", UNKNOWN),
    Case("lic-not-mit", "license", UNKNOWN),
]


def run(naive: bool = False, examples: Path = EXAMPLES_DIR) -> int:
    checks = NAIVE_CHECKS if naive else CHECKS
    mode = "naive file-exists checks" if naive else "checks with verdict rules"
    print(f"darnit-check-lab report ({mode})")
    print()
    print(f"{'case':<20} {'check':<16} {'expected':<9} {'verdict':<9} evidence")
    print("-" * 92)

    correct = 0
    false_passes: list[tuple[Case, str]] = []
    other_wrong: list[tuple[Case, str]] = []

    for case in CASES:
        result = checks[case.check](examples / case.name)
        print(
            f"{case.name:<20} {case.check:<16} {case.expected:<9} "
            f"{result.verdict:<9} {result.evidence}"
        )
        if result.verdict == case.expected:
            correct += 1
        elif result.verdict == PASS and case.expected in (FAIL, UNKNOWN):
            false_passes.append((case, result.evidence))
        else:
            other_wrong.append((case, result.evidence))

    print()
    print(f"Total cases: {len(CASES)}")
    print(f"Correct verdicts: {correct}")
    print(f"False passes: {len(false_passes)}")
    print(f"Other wrong verdicts: {len(other_wrong)}")

    if false_passes:
        print()
        print("False passes (PASS where the expected verdict is FAIL or UNKNOWN):")
        for case, evidence in false_passes:
            print(f"  {case.name} [{case.check}]: expected {case.expected}, got PASS - {evidence}")

    if other_wrong:
        print()
        print("Other wrong cases:")
        for case, evidence in other_wrong:
            print(f"  {case.name} [{case.check}]: expected {case.expected} - {evidence}")

    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Run checklab checks against example repositories.")
    parser.add_argument("--naive", action="store_true", help="use the naive file-exists checks")
    args = parser.parse_args()
    raise SystemExit(run(naive=args.naive))


if __name__ == "__main__":
    main()
