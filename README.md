# darnit-check-lab

A small Python experiment that tests whether compliance checks give false passes. Built
for a Darnit mentorship application (OpenSSF, LFX); it is not part of Darnit or a replacement.

## Why

A check that only asks whether a file exists can report compliance that the
file does not support. For example, `examples/lic-not-mit/LICENSE` says:

```
This project does not use the MIT License. Ask the maintainer for the current terms.
```

The naive file-exists check returns PASS because a `LICENSE` file exists.
The file gives no license at all.

## What it checks

Each check takes a repository path and returns a `Result` with a `verdict`
(`PASS`, `FAIL` or `UNKNOWN`), short `evidence` and a `reason_code`.

| Situation | Security policy | License |
| --- | --- | --- |
| File missing | FAIL | FAIL |
| File empty or whitespace only | FAIL | FAIL |
| Only headings, rules or TODO markers | FAIL | FAIL |
| Text the check can confirm | PASS: names a reporting email or advisory link outside code/quotes, not negated or non-reporting | PASS: matches canonical MIT or Apache-2.0 text (ignoring whitespace and MIT copyright line) |
| Real text the check cannot confirm | UNKNOWN | UNKNOWN |

The security check looks for `SECURITY.md`, `SECURITY.txt`, `SECURITY.rst`
or `.github/SECURITY.md`. The license check looks for common license file
names such as `LICENSE`, `LICENSE.md`, `COPYING` and `LICENCE`.

## Quickstart

```sh
git clone https://github.com/Shivala-08/darnit-check-lab.git
cd darnit-check-lab
python -m pip install pytest
pytest -q
python -m checklab.runner
python -m checklab.runner --naive
```

## Example output

Excerpt from `python -m checklab.runner` (rows omitted):

```
darnit-check-lab report (checks with verdict rules)

case                     check            expected  verdict   reason                           evidence
------------------------------------------------------------------------------------------------------------------------------------
sec-missing              security-policy  FAIL      FAIL      FILE_NOT_FOUND                   no SECURITY.md file found
sec-email                security-policy  PASS      PASS      REPORTING_METHOD_FOUND           SECURITY.md names a reporting way: email security@example.com
sec-negated-email        security-policy  UNKNOWN   UNKNOWN   CONTACT_NEGATED                  SECURITY.md mentions a contact, but it is negated, revoked or unmonitored
lic-not-mit              license          UNKNOWN   UNKNOWN   LICENSE_UNRECOGNIZED             LICENSE text does not match canonical MIT or Apache-2.0 text

Total cases: 30
Correct verdicts: 30
False passes: 0
False fails: 0
Unknown verdicts (actual): 12
Other wrong verdicts: 0
Incorrect verdicts: 0
```

## Results

Both versions can be run against the same 30 example repositories.
A false pass is a `PASS` where the expected verdict is `FAIL` or `UNKNOWN`.

| Version | Correct verdicts | False passes | Other wrong verdicts |
| --- | --- | --- | --- |
| Naive file-exists checks (`--naive`) | 9 / 30 | 21 | 0 |
| Checks with verdict rules | 30 / 30 | 0 | 0 |

## A case that fooled it

`examples/sec-negated-email/SECURITY.md` says:

```
Do not email security@example.com. This address is for press only and we do not accept vulnerability reports this way.
```

The naive check returns PASS because the file exists. An address is
present, so matching only for an email pattern is not enough. The current
check rejects a contact when its sentence (or a follow-up sentence referring
to it with a pronoun) contains a negation, invalidation or non-reporting
phrase. This file now gets UNKNOWN (`CONTACT_NEGATED`).

The license check uses the same idea: it does not trust the name "MIT". It
compares normalized text against canonical MIT and Apache-2.0 texts in
`checklab/licenses/`, so `lic-not-mit`, truncated licenses and modified
clauses get UNKNOWN (`LICENSE_UNRECOGNIZED`).

## Known limits

- Negation and invalidation are rule-based: a follow-up sentence that
  cancels a contact without a recognized pronoun or keyword can still pass.
- The check tests the shape of an email address or advisory link. It cannot
  tell whether the contact works or is monitored.
- The license check only recognizes canonical MIT and Apache-2.0 text;
  other valid open-source licenses (such as BSD or GPL) get UNKNOWN.
- The checks read only a fixed list of file names.

## Project structure

```
checklab/checks.py     the checks, naive checks, reason codes and Result type
checklab/licenses/     canonical MIT and Apache-2.0 reference texts
checklab/runner.py     cases, report and --naive mode
examples/              30 small example repositories
tests/test_checks.py   71 tests for the checks, edge cases, naive checks and report
plugin/                Darnit plugin for the security-policy check (verified with darnit)
darnit-check-lab PRD and TRD.md
```

## What I learned

A file-exists check is easy to write and gives many false passes. Checking
the file content is not enough: a file can name an email address and still
say not to use it. I learned to write example cases first, because they show
which rules are missing. Short evidence strings made wrong verdicts easy to
check, and UNKNOWN is more useful than a false PASS.
