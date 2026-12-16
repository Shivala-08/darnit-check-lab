# darnit-check-lab

A small Python tool that tests whether compliance checks give false passes.
It runs two checks, **security policy** and **license**, against example
repositories and reports where the verdicts are wrong.

## Run

```sh
python -m checklab.runner          # checks with verdict rules
python -m checklab.runner --naive  # naive file-exists checks (before)
pytest
```

No dependencies beyond Python and pytest.

## What the checks do

Each check takes a repository path and returns a `Result` with a `verdict`
(`PASS`, `FAIL` or `UNKNOWN`) and short `evidence`.

| Situation | Security policy | License |
| --- | --- | --- |
| File missing | FAIL | FAIL |
| File empty | FAIL | FAIL |
| Only a heading or TODO | FAIL | FAIL |
| Real content the check can confirm | PASS: names a reporting way, such as an email or advisory link | PASS: matches known MIT or Apache-2.0 text |
| Real content it cannot confirm | UNKNOWN | UNKNOWN |

The example repositories live in `examples/`. Expected verdicts are in
`checklab/runner.py`. A false pass is a `PASS` where the expected verdict is
`FAIL` or `UNKNOWN`.

## Before and after

The naive version only asks whether the file exists.

| Version | Correct verdicts | False passes | Other wrong |
| --- | --- | --- | --- |
| Naive file-exists | 6 / 14 | 8 | 0 |
| Checks with verdict rules | 14 / 14 | 0 | 0 |

The naive version gave a false pass on every empty, TODO-only and
unconfirmed file, for example an empty `SECURITY.md` and a `LICENSE` that
says the project does not use the MIT License.

## One case that fooled a check

`examples/sec-negated-email/SECURITY.md` says:

```
Do not email security@example.com. This address is for press only and we do
not accept vulnerability reports this way.
```

The naive file-exists check passes it because the file exists. A check that
only looks for an email address also passes it, because an address is
present. The verdict rules reject an address when the same sentence negates
it, so this file gets `UNKNOWN`, not `PASS`.

`examples/lic-not-mit/LICENSE` does the same for the license check: it names
the MIT License but contains no license text, so it gets `UNKNOWN`.

## One limit that remains

The checks read text, not meaning, and they only check that a reporting way
is named. A file can name an email address and still be wrong or useless:
for example, an address that no longer works, or a sentence such as "Email
security@example.com, but we do not monitor it." The negation rule only sees
words in the same sentence, so a later sentence can cancel the contact and
the check still returns `PASS`. In the same way, the license check matches
key phrases of MIT and Apache-2.0 text, so a license with an extra
restrictive clause can still pass. A `PASS` means "worth a human look", not
"legally safe".

## Notes

- Darnit was not installed or run for this experiment. The plan suggested a
  baseline audit of `the-return-of-npm`; this is not done yet.
