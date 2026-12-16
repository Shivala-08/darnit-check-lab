# darnit-check-lab

A small Python experiment that tests whether compliance checks give false passes. It was
built for a Darnit mentorship application (OpenSSF, LFX); it is not part of Darnit or a
replacement for it.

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
(`PASS`, `FAIL` or `UNKNOWN`) and short `evidence`.

| Situation | Security policy | License |
| --- | --- | --- |
| File missing | FAIL | FAIL |
| File empty | FAIL | FAIL |
| Only headings, rules or TODO markers | FAIL | FAIL |
| Text the check can confirm | PASS: names a reporting email or advisory link that is not negated in the same sentence | PASS: contains key phrases of MIT or Apache-2.0 text |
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

case                 check            expected  verdict   evidence
--------------------------------------------------------------------------------------------
sec-missing          security-policy  FAIL      FAIL      no SECURITY.md file found
sec-email            security-policy  PASS      PASS      SECURITY.md names a reporting way: email security@example.com
sec-negated-email    security-policy  UNKNOWN   UNKNOWN   SECURITY.md mentions a contact, but it is negated or not a reporting way
lic-not-mit          license          UNKNOWN   UNKNOWN   LICENSE has text, but it does not match MIT or Apache-2.0

Total cases: 14
Correct verdicts: 14
False passes: 0
Other wrong verdicts: 0
```

## Results

Both versions can be run against the same 14 example repositories.
A false pass is a `PASS` where the expected verdict is `FAIL` or `UNKNOWN`.

| Version | Correct verdicts | False passes | Other wrong verdicts |
| --- | --- | --- | --- |
| Naive file-exists checks (`--naive`) | 6 / 14 | 8 | 0 |
| Checks with verdict rules | 14 / 14 | 0 | 0 |

## A case that fooled it

`examples/sec-negated-email/SECURITY.md` says:

```
Do not email security@example.com. This address is for press only and we do not accept vulnerability reports this way.
```

The naive check returns PASS because the file exists. An address is
present, so matching only for an email pattern is not enough. The current
check rejects a contact when the same sentence contains a negation word
such as "do not", "never" or "not". This file now gets UNKNOWN.

The license check uses the same idea: it does not trust the name "MIT". It
requires key phrases of the MIT text, so `lic-not-mit` gets UNKNOWN.

## Known limits

- The negation rule only reads the same sentence. A later sentence can
  cancel the contact, and the check still returns PASS.
- The check tests the shape of an email address or advisory link. It cannot
  tell whether the contact works or is monitored.
- The license check matches key phrases, not the full license. A modified
  license that keeps those phrases and adds a restriction can still pass.
- The checks read only a fixed list of file names.

## Project structure

```
checklab/checks.py     the checks, naive checks and Result type
checklab/runner.py     cases, report and --naive mode
examples/              14 small example repositories
tests/test_checks.py   tests for the checks, naive checks and report
plugin/                optional Darnit plugin for the security-policy check
darnit-check-lab PRD and TRD.md
```

## What I learned

A file-exists check is easy to write and gives many false passes. Checking
the file content is not enough: a file can name an email address and still
say not to use it. I learned to write example cases first, because they show
which rules are missing. Short evidence strings made wrong verdicts easy to
check, and UNKNOWN is more useful than a false PASS.
