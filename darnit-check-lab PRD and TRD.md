# darnit-check-lab: PRD and TRD

Aj · 16 December 2026

## Summary

A small Python tool that tests whether compliance checks give false passes. It is a 3–4 hour experiment to support a Darnit mentorship application due 17 December.

## Product requirements

**Problem.** A check that only asks whether a file exists can report compliance that the file does not support, such as an empty `SECURITY.md`.

**Goal.** Run checks against known example repositories and report where their verdicts are wrong, especially false passes.

**User.** Someone writing a compliance check who wants to know if it can be trusted.

| In scope | Out of scope |
| --- | --- |
| Two checks: security policy and license | Fixing or remediating repositories |
| Verdicts with evidence | Attestations, MCP, AI calls |
| Example repositories with expected verdicts | Web interface |
| A terminal report of false passes | Replacing any part of Darnit |

**Done when**

1. One command runs every check against every example.
2. Each result shows the verdict and the evidence for it.
3. False passes are counted separately from other mistakes.
4. The README records one case that fooled a check and one limit that remains.

## Technical requirements

**Stack.** Python, pytest, Git. No other dependencies.

**Layout**

```
darnit-check-lab/
  checklab/
    checks.py      # the two checks
    runner.py      # runs cases, prints the report
  tests/
    test_checks.py # builds example repos in tmp_path
  README.md
```

**Interface.** Each check takes a repository path and returns a `Result` with `verdict` (`PASS`, `FAIL` or `UNKNOWN`) and `evidence` (a short string).

**Verdict rules**

| Situation | Security policy | License |
| --- | --- | --- |
| File missing | FAIL | FAIL |
| File empty | FAIL | FAIL |
| Only a heading or TODO | FAIL | FAIL |
| Real content the check can confirm | PASS: names a way to report, such as an email or advisory link | PASS: matches known MIT or Apache-2.0 text |
| Real content it cannot confirm | UNKNOWN | UNKNOWN |

**Report.** Total cases, correct verdicts, false passes, and each wrong case with its evidence. A false pass is a `PASS` where the expected verdict is `FAIL` or `UNKNOWN`.

**Tests.** At least five cases per check, matching the rows above. Add one adversarial case, such as a file that says not to email a listed address.

## Build plan

| Step | Time |
| --- | --- |
| Run Darnit on your repository and note what you see | 45 min |
| Write a naive file-exists version and the example cases | 45 min |
| Record its false passes, then apply the verdict rules | 1 hr |
| Add the report and tests | 45 min |
| Write the README and push | 30 min |

Keeping the naive version's numbers gives you a before and after comparison to cite.

## Which repository to use

Put the project in a new repository, `darnit-check-lab`. Run Darnit on your existing [the-return-of-npm](https://github.com/Shivala-08/the-return-of-npm): it is small and has a license, tests and CI workflows. Its file list showed no `SECURITY.md`, so expect something to report.

```
uv tool install git+https://github.com/darnitdevorg/darnit
darnit audit /path/to/the-return-of-npm
```

Some checks need the GitHub CLI (`gh`) to be installed and signed in.

## Stretch goal

Only if the above is done: read `packages/darnit-example` in the [Darnit repository](https://github.com/darnitdevorg/darnit) and port one check into a plugin.

## Implementation status (16 December 2026)

Implemented:

- Two standalone checks, `security-policy` and `license`, each returning
  `Result(verdict, evidence, reason_code)` with `PASS`, `FAIL` or `UNKNOWN`.
- Reason codes separate from evidence text, for example `FILE_NOT_FOUND`,
  `EMPTY_FILE`, `PLACEHOLDER_CONTENT`, `REPORTING_METHOD_FOUND`,
  `CONTACT_NEGATED`, `CONTACT_NOT_FOR_REPORTS`,
  `CONTACT_ONLY_IN_CODE_OR_QUOTE`, `CONTACT_UNCONFIRMED`,
  `LICENSE_TEXT_MATCH` and `LICENSE_UNRECOGNIZED`.
- Explicit security rules for negation, later invalidation or unmonitored
  contacts, non-reporting purposes such as press or sales, malformed
  contacts, contacts in code blocks or quotes, and multiple candidate files.
- License matching against canonical MIT and Apache-2.0 texts stored in
  `checklab/licenses/`, with source URLs, retrieval date and hashes. Only
  line endings and whitespace are normalized, plus an allowance for the MIT
  copyright line. Other text gets `UNKNOWN`.
- 30 hand-authored fixture repositories (15 per check) and 71 tests in
  `tests/test_checks.py`; the runner reports false passes, false fails,
  actual UNKNOWN verdicts, other wrong verdicts and incorrect verdicts.
- Optional plugin in `plugin/` based on `packages/darnit-hello` in the
  Darnit source. It adds framework `checklab` and control
  `CL-01.01 SecurityPolicyReporting`. The wheel includes the core `checklab`
  package, and the handler maps core verdicts to Darnit PASS, FAIL and
  INCONCLUSIVE. Verified locally with `darnit-core 0.1.1` in a fresh virtual
  environment; 18 plugin tests pass in the existing Darnit environment.

Current results on the controlled fixture set:

- Naive file-exists checks: 9 of 30 correct, 21 false passes.
- Checks with verdict rules: 30 of 30 correct, 0 false passes.

Not implemented and not planned for this prototype:

- Verification that a contact works or is monitored, or legal validation
  of a license.
- Natural-language understanding beyond the explicit tested rules.
- Additional license types beyond canonical MIT and Apache-2.0.
- Repository remediation, attestations, MCP tools, AI calls or a web
  interface.
- A fresh GitHub URL plugin install for the current working tree; this
  must be re-run after the changes are pushed.

## Implementation status (16 December 2026)

- Core checks (`checklab/checks.py`), canonical license references (`checklab/licenses/`), 30 example repositories (`examples/`), and runner (`checklab/runner.py`) are implemented and passing (`30 / 30` correct, `0` false passes vs. `9 / 30` correct and `21` false passes for `--naive`).
- Test suite (`tests/test_checks.py`) has 71 passing tests covering all 30 example repos and edge cases.
- Stretch goal (`plugin/`) is implemented as `darnit-checklab` (`checklab` framework, control `CL-01.01`, `security_policy` sieve handler) and verified against `darnit` 0.1.1 (`9 / 9` plugin tests passing and `darnit audit --framework checklab` verified on example repos).
