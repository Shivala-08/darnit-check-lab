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

## Darnit baseline audit

Before writing the checks, Darnit 0.1.1 was installed from source and run on
`the-return-of-npm`:

```sh
uv tool install git+https://github.com/darnitdevorg/darnit
darnit audit /path/to/the-return-of-npm
```

Result: `Total: 64 | Pass: 11 | Fail: 15 | Warn: 15 | N/A: 0 | Error: 3 | Pending: 20`.

What this showed:

- `OSPS-VM-02.01` (HasSecurityPolicy) failed: none of the required files
  were found, because the repository has no `SECURITY.md`. This is a true
  fail, not a false pass.
- `OSPS-LE-03.01` (license file) passed: the repository has a `LICENSE`
  file. This check is a pattern match on file content, so a file with the
  wrong text could still pass. This is the kind of gap `checklab` tests.
- 15 checks failed for missing files or branch protection settings, 15 gave
  warnings for manual review, 3 gave errors (`zizmor` not installed, and
  GitHub auth missing the `read:user` scope), and 20 were pending because
  they need an LLM consultation.

## Darnit plugin (stretch goal)

The `plugin/` directory ports the security-policy check into a Darnit
framework called `checklab`. The Darnit repository has no
`packages/darnit-example`, so the plugin is based on `packages/darnit-hello`.

- One control: `CL-01.01 SecurityPolicyReporting`.
- A custom sieve handler, `security_policy`, uses the same verdict rules as
  `checklab/checks.py`.
- `UNKNOWN` becomes `INCONCLUSIVE` and falls through to a manual step, which
  Darnit reports as `WARN`.

Install the plugin from GitHub into the Python that has Darnit:

```sh
uv tool install "git+https://github.com/darnitdevorg/darnit"
uv pip install --python "$(dirname "$(readlink ~/.local/bin/darnit)")/python" \
  "darnit-checklab @ git+https://github.com/Shivala-08/darnit-check-lab.git#subdirectory=plugin"
cd /tmp   # avoid the local checklab/ folder name when using --framework checklab
darnit plan --framework checklab
darnit audit --framework checklab /path/to/the-return-of-npm
```

For a local checkout, use `-e plugin` in place of the GitHub URL.

Observed results:

| Repository | Result |
| --- | --- |
| `the-return-of-npm` | `CL-01.01: FAIL - no SECURITY.md file found` |
| `examples/sec-email` | `CL-01.01: PASS - SECURITY.md names a reporting way: email security@example.com` |
| `examples/sec-negated-email` | `CL-01.01: WARN - SECURITY.md mentions a contact, but it is negated or not a reporting way` |

Run `pytest plugin/tests` with a Python that has Darnit installed. The plugin
tests skip when `darnit` is not importable.
