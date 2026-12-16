# darnit-check-lab

A standalone Python experiment about false passes in compliance checks.
It was built for a Darnit mentorship application (OpenSSF, LFX). It is not
part of Darnit and it is not a replacement for Darnit.

## Problem

A check that only tests whether a file exists can report compliance that
the file does not support. `examples/lic-not-mit/LICENSE` says:

```
This project does not use the MIT License. Ask the maintainer for the current terms.
```

The naive file-exists check returns PASS because a `LICENSE` file exists.
The file gives no license at all.

## Example

`examples/sec-negated-email/SECURITY.md` says:

```
Do not email security@example.com. This address is for press only and we do not accept vulnerability reports this way.
```

The naive check returns PASS because the file exists. An email-shaped
string is also present, so matching only for an email pattern is not enough.
The current security check returns UNKNOWN (`CONTACT_NEGATED`).

The license check does not trust the name "MIT". It compares text with
canonical license texts, so `lic-not-mit` and a license with an extra
restrictive clause get UNKNOWN (`LICENSE_UNRECOGNIZED`).

## Supported behavior

Each check takes a repository path and returns
`Result(verdict, evidence, reason_code)`.

| Situation | Security policy | License |
| --- | --- | --- |
| File missing | FAIL `FILE_NOT_FOUND` | FAIL `FILE_NOT_FOUND` |
| File empty or whitespace only | FAIL `EMPTY_FILE` | FAIL `EMPTY_FILE` |
| Only headings, rules or TODO markers | FAIL `PLACEHOLDER_CONTENT` | FAIL `PLACEHOLDER_CONTENT` |
| Text the check can confirm | PASS `REPORTING_METHOD_FOUND` | PASS `LICENSE_TEXT_MATCH` |
| Real text it cannot confirm | UNKNOWN, with a specific reason code | UNKNOWN `LICENSE_UNRECOGNIZED` |

Security filenames: `SECURITY.md`, `SECURITY.txt`, `SECURITY.rst`,
`.github/SECURITY.md`. Security contacts are emails or advisory links.
Text in fenced code, inline code or blockquotes is not treated as an
instruction. A contact is rejected when its sentence, or a follow-up
sentence with a pronoun, has a negation, an invalidation phrase such as
"do not monitor", or a non-reporting purpose such as press or sales.
If several candidate files exist, the check returns the first PASS, else
the first UNKNOWN, else the first FAIL.

License filenames: `LICENSE`, `LICENSE.md`, `LICENSE.txt`, `LICENCE`,
`LICENCE.md`, `LICENCE.txt`, `COPYING`, `COPYING.txt`. License matching
uses the canonical texts in `checklab/licenses/`:
- MIT must match the SPDX MIT text, except that the copyright line may
  have any year and holder.
- Apache-2.0 must match the Apache-2.0 text.
- Only line endings and repeated whitespace are normalized. Case is kept.
- Other licenses, truncated text, changed clauses and extra terms get UNKNOWN.

This is text recognition, not legal advice or a legal determination.
Unreadable files return UNKNOWN with `FILE_UNREADABLE`.

## Architecture

```
repo path -> check_security_policy / check_license -> Result
             (verdict, evidence, reason_code)
examples/ -> runner.py compares verdicts -> report metrics
plugin handler -> maps Result to Darnit PASS / FAIL / INCONCLUSIVE
```

- `checklab/checks.py`: checks, reason codes, canonical license loading.
- `checklab/licenses/`: canonical MIT and Apache-2.0 texts and sources.
- `checklab/runner.py`: cases, report and `--naive` mode.
- `examples/`: 30 hand-authored fixture repositories.
- `tests/test_checks.py`: 71 tests.
- `plugin/`: optional Darnit adapter and 18 tests. Its wheel includes
  `checklab`, so the handler calls the core check and does not copy it.

## Quickstart

```sh
git clone https://github.com/Shivala-08/darnit-check-lab.git
cd darnit-check-lab
python -m pip install pytest
pytest -q
python -m checklab.runner
python -m checklab.runner --naive
```

No runtime dependencies beyond Python. `pytest` is the only test dependency.
The root test run skips the plugin tests when Darnit is not installed.
The normal run gives 71 passed, 1 skipped here.

## Example output

Excerpt from `python -m checklab.runner` (rows omitted):

```
darnit-check-lab report (checks with verdict rules)

case                     check            expected  verdict   reason                           evidence
------------------------------------------------------------------------------------------------------------------------------------
sec-missing              security-policy  FAIL      FAIL      FILE_NOT_FOUND                   no SECURITY.md file found
sec-email                security-policy  PASS      PASS      REPORTING_METHOD_FOUND           SECURITY.md names a reporting way: email security@example.com
sec-negated-email        security-policy  UNKNOWN   UNKNOWN   CONTACT_NEGATED                  SECURITY.md mentions a contact, but it is negated, revoked or unmonitored
lic-mit-extra-clause     license          UNKNOWN   UNKNOWN   LICENSE_UNRECOGNIZED             LICENSE text does not match canonical MIT or Apache-2.0 text

Total cases: 30
Correct verdicts: 30
False passes: 0
False fails: 0
Unknown verdicts (actual): 13
Other wrong verdicts: 0
Incorrect verdicts: 0
```

## Evaluation

These are results on 30 hand-authored fixtures only (15 per check), not a
real-world accuracy claim. Both strategies run on the same fixtures.
The fixture set grew from 14 to 30, so the earlier 6/14 result is not
directly comparable. The MIT and Apache fixtures now hold full canonical
texts; the earlier files were partial texts and would get UNKNOWN now.

- **False pass:** actual PASS, expected FAIL or UNKNOWN.
- **False fail:** actual FAIL, expected PASS or UNKNOWN.
- **Other wrong verdict:** any remaining mismatch, such as UNKNOWN for a
  fixture expected to be PASS or FAIL.
- **Incorrect verdicts:** total cases minus correct verdicts.
- Actual UNKNOWN verdicts are counted separately; UNKNOWN is correct when
  the expected verdict is UNKNOWN.

| Strategy | Correct | False passes | False fails | Other wrong | Incorrect |
| --- | --- | --- | --- | --- | --- |
| Naive file-exists (`--naive`) | 9 / 30 | 21 | 0 | 0 | 21 |
| Checks with verdict rules | 30 / 30 | 0 | 0 | 0 | 0 |

## Plugin status

Experimental, verified locally on 16 December 2026 with `darnit-core 0.1.1`
and `darnit 0.1.1` in a fresh virtual environment from a built wheel.
It adds one framework `checklab` with one control:
`CL-01.01 SecurityPolicyReporting`. The handler maps PASS to PASS, FAIL to
FAIL, and UNKNOWN to INCONCLUSIVE; the control then has a manual step, which
the CLI reports as WARN.

Verified commands in the fresh environment:
- `darnit plan --framework checklab` finds `CL-01.01`.
- `darnit audit --framework checklab examples/sec-email` gives PASS.
- The same command on `sec-missing` gives FAIL.
- The same command on `sec-unmonitored` and `sec-code-example` gives WARN
  with a manual-review message on `darnit-core 0.1.1`.
- With the development install, audits of `sec-negated-email`,
  `sec-press`, `sec-multiple`, `sec-multiple-files` and `sec-unmonitored`
  gave WARN, WARN, PASS, PASS and WARN, with the handler message shown.

`pytest plugin/tests -q` gives 18 passed when Darnit is installed.
A fresh install from the GitHub URL was checked before these changes.
It must be repeated after this working tree is pushed. See
`plugin/README.md` for install commands.

## Limitations

- Security rules use short keyword, pronoun and punctuation rules, not
  natural-language understanding. A later cancellation with no recognized
  keyword or pronoun can still PASS. A sentence with unrelated negation
  can reject a real contact and return UNKNOWN.
- The checks test the shape of a contact only. They cannot tell whether an
  email address exists, is monitored, or accepts reports. They make no
  network calls.
- License matching only recognizes canonical MIT and Apache-2.0 text.
  Other valid licenses, case changes, a filled-in Apache appendix, or
  modified formatting can get UNKNOWN. A text match says nothing about
  legal validity or license compliance.
- Only fixed file names are checked. Multiple candidate files are reduced
  to one result as described above.
- The fixture set is small and hand-authored. Expected verdicts are chosen
  from fixture contents, not from the implementation output.

## Future work

- Test against a larger sample of real repositories with independent
  expected verdicts.
- Add explicit, tested rules for more contact and license patterns if a
  real case needs them; keep UNKNOWN for ambiguous text.
- Re-verify a fresh GitHub URL install and re-run the plugin tests after
  pushing.
