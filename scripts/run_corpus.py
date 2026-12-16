#!/usr/bin/env python3
"""Run examples/ through Darnit's tests corpus runner.

This script needs a Darnit source checkout because the runner lives under
tests/. Set PYTHONPATH to include this repository so the checklab plugin and
package can import, then run:

    python scripts/run_corpus.py --runner-repo /path/to/darnit
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--runner-repo",
        required=True,
        help="path to a Darnit checkout containing tests/darnit_baseline/corpus/runner.py",
    )
    parser.add_argument(
        "--corpus",
        default=str(ROOT / "examples"),
        help="directory of fixture directories (default: examples/)",
    )
    parser.add_argument(
        "--framework",
        action="append",
        dest="frameworks",
        help="framework name to measure (default: checklab and openssf-baseline)",
    )
    args = parser.parse_args()

    sys.path.insert(0, str(Path(args.runner_repo).resolve()))
    from tests.darnit_baseline.corpus.runner import (  # noqa: PLC0415
        corpus_version,
        gate,
        load_fixtures,
        load_framework,
        measure,
    )

    corpus = Path(args.corpus).resolve()
    fixtures = load_fixtures(corpus)
    version = corpus_version(corpus)
    frameworks = args.frameworks or ["checklab", "openssf-baseline"]
    print(f"corpus: {corpus}")
    print(f"fixtures: {len(fixtures)}; version: {version}")

    for name in frameworks:
        framework = load_framework(name)
        report = measure(framework, fixtures, version)
        unexpected, stale = gate(report, [])
        print(f"\n== {name}: {len(report.controls)} labelled controls")
        print(f"gate violations: {len(unexpected)}; stale known entries: {len(stale)}")
        for violation in unexpected:
            print(f"  {violation.describe()}")
        for outcome in report.controls:
            if outcome.verdict == "undetermined":
                continue
            print(
                f"  {outcome.fixture:<28} {outcome.control_id:<16} "
                f"expected {outcome.expected:<8} status {outcome.status:<5} "
                f"verdict {outcome.verdict}"
            )
        for step in report.steps:
            if step.false_pass or step.true_pass:
                print(
                    f"  step {step.control_id} pass[{step.step_index}] {step.handler}: "
                    f"may_conclude_pass={step.may_conclude_pass} "
                    f"true_pass={step.true_pass} false_pass={step.false_pass}"
                )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
