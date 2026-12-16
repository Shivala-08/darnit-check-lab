# Corpus results

This page records the conversion of `examples/` to Darnit's corpus format and
the comparison with Baseline. The fixtures and labels are hand-authored by
the checklab author. They are not a real-world sample.

## Format and controls

Each example directory now contains a `labels.toml` in the format from
`tests/darnit_baseline/corpus/README.md` in Darnit. Labels use `PASS`, `FAIL`,
`NOT_PASS` or `N/A`.

Two controls are labelled per fixture:

- Security fixtures: `CL-01.01` (checklab security control) and
  `OSPS-VM-02.01` (Baseline security contacts).
- License fixtures: `CL-02.01` (checklab license control) and
  `OSPS-LE-03.01` (Baseline license in repository).

`NOT_PASS` is used when the requirement needs a human judgment or the text is
ambiguous. It means any outcome except PASS is acceptable.

## How the run was done

Darnit upstream was cloned at commit `06e2953`. The runner at
`tests/darnit_baseline/corpus/runner.py` was loaded from that checkout with
the Darnit tool environment (`darnit-core 0.1.1`). The plugin was installed in
editable mode from this repository, with the `checklab` framework and its two
handlers registered. Both frameworks were measured on the same 36 fixtures,
offline and without a model call.

The repo has a small wrapper for this run:

```sh
cd /path/to/darnit-checkout
PYTHONPATH=$PWD:/path/to/darnit-check-lab \
  /path/to/python /path/to/darnit-check-lab/scripts/run_corpus.py \
  --runner-repo $PWD --framework checklab --framework openssf-baseline
```

The Python must have `darnit-core` and the checklab plugin installed. Because
the runner lives under `tests/`, it is not usable from an installed Darnit
package. That is the problem in `docs/shared-testing-toolkit.md`.

## Checklab against its labels

The checklab corpus has 36 fixtures: 21 security and 15 license.

- Security: 4 PASS, 5 FAIL, 12 NOT_PASS (the check returns UNKNOWN).
- License: 3 PASS, 5 FAIL, 7 NOT_PASS (the check returns UNKNOWN).

In the Darnit runner, the checklab controls matched every label. PASS
concluded PASS, FAIL concluded FAIL, and UNKNOWN became INCONCLUSIVE and
stopped at the manual step. The runner reports a WARN control for those
INCONCLUSIVE cases and marks them `undetermined` because its labels are
three-valued while checklab has an explicit UNKNOWN. This is not a gate
violation: no checklab step concluded PASS on a NOT_PASS fixture.

The labels were written before the run. They are still the author's
judgments, not an independent review.

## Where checklab and Baseline disagree

Baseline was measured on the same fixtures. The results below are
control-level unless stated otherwise.

### Security: `OSPS-VM-02.01` (security contacts)

- Baseline gave FAIL only on `sec-missing`.
- On all 20 other security fixtures Baseline gave PENDING. Its regex step
  returned a raw PASS or INCONCLUSIVE, was not allowed to conclude PASS, and
  the next step was the LLM step, which the offline runner stops on.
- The regex step returned raw PASS (suggestive) on 8 fixtures where checklab
  returns UNKNOWN and the label is FAIL or NOT_PASS: `sec-negated-email`,
  `sec-unmonitored`, `sec-unread`, `sec-shutdown`, `sec-old-address`,
  `sec-press`, `sec-code-example`, `sec-malformed`. Baseline did not conclude
  PASS on any of them.
- Checklab returns PASS on `sec-email`, `sec-advisory`, `sec-multiple` and
  `sec-multiple-files`; Baseline leaves all four as PENDING because it stops
  before the LLM or manual step.
- `sec-multiple-files` shows a difference in file selection: the root
  `SECURITY.md` is empty and `.github/SECURITY.md` contains a valid report
  address. Checklab reads both candidates and returns PASS. Baseline's regex
  step read the empty root file and returned INCONCLUSIVE.
- Checklab returns FAIL on empty, whitespace-only, heading-only and TODO
  fixtures. Baseline returns PENDING on those, and FAIL on the missing file.

### License: `OSPS-LE-03.01` (license maintained in the repository)

Against the labels, Baseline had 3 correct outcomes, 3 false PASS outcomes
and 9 undetermined outcomes in the corpus runner:

| Fixture | checklab | Baseline `OSPS-LE-03.01` | Label | Note |
| --- | --- | --- | --- | --- |
| `lic-mit`, `lic-apache` | PASS | PASS | PASS | Agree |
| `lic-missing` | FAIL | FAIL | FAIL | Agree |
| `lic-mit-whitespace` | PASS | WARN | PASS | Baseline regex missed the extra whitespace |
| `lic-apache-truncated` | UNKNOWN | PASS | NOT_PASS | Baseline regex concluded PASS on truncated text |
| `lic-mit-changed-clause` | UNKNOWN | PASS | NOT_PASS | Baseline regex concluded PASS on changed grant wording |
| `lic-mit-extra-clause` | UNKNOWN | PASS | NOT_PASS | Baseline regex concluded PASS with an extra restriction |
| `lic-mit-truncated` | UNKNOWN | WARN | NOT_PASS | Agree on not PASS |
| `lic-mit-name-only` | UNKNOWN | WARN | FAIL | Agree on not PASS |
| `lic-not-mit` | UNKNOWN | WARN | FAIL | Agree on not PASS |
| `lic-other` | UNKNOWN | WARN | PASS | Baseline did not pass proprietary terms |
| `lic-empty`, `lic-whitespace-only`, `lic-heading-only`, `lic-heading-todo` | FAIL | WARN | FAIL | Baseline left them undetermined |

The three false PASS results are control-level PASS with
`concluded_by = regex`. The Baseline gate would fail on these three fixtures
because the regex step may conclude PASS. This is observed only on these
hand-authored fixtures. It does not show that Baseline is fooled by the naive
example in the checklab README.

## Consistency with RFC-0001

The results show why evidence authority matters:

- A text or regex match on an email address is **suggestive**. It shows words
  are present, not that the address accepts reports. Baseline's
  `OSPS-VM-02.01` regex step was not allowed to conclude PASS, so its raw
  PASS results stayed candidates. That is the correct safety behavior.
- `OSPS-LE-03.01` currently lets a grant-language regex conclude PASS. On the
  three modified or truncated license fixtures it did conclude PASS, while
  checklab returned UNKNOWN. That is a place where the label and Baseline
  disagree at the control level.

A shared toolkit should report these two cases separately: conclusive false
PASS (a gate violation) and suggestive disagreement (a recorded candidate
that does not conclude).
