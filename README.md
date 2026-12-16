# darnit-check-lab

A standalone Python experiment about false passes in compliance checks.
It is not part of Darnit. It tests two checks: security policy and license.

## What broke

A contact-shaped string was enough for a PASS. Five new `SECURITY.md`
sentences all returned PASS on the previous check:

- `Mail sent to security@acme.io goes unread.`
- `security@acme.io was shut down in 2024.`
- `Our old address was security@acme.io.`
- `To unsubscribe from the newsletter, write to news@acme.io.`
- `Questions about billing: billing@acme.io`

The old rule rejected some negative phrases, but did not require evidence
that the contact is for reporting vulnerabilities. Six fixtures lock this:
the five above, plus `sec-no-reporting-evidence` (a contact with no bad words
and no reporting context). All six return UNKNOWN.

## Change: require positive evidence

A contact needs positive reporting evidence before it can support PASS:

- the sentence mentions reporting or disclosure with a vulnerability, security issue, exploit or advisory; or
- a Markdown heading sets reporting context for later lines, such as `## Reporting a Vulnerability`.

Other text with a contact gets UNKNOWN (`CONTACT_UNCONFIRMED`). Negation,
invalidation ("goes unread", "shut down", "old address", "do not monitor")
and non-reporting purposes (press, sales, billing, newsletter) reject a
contact. Code fences, inline code and blockquotes are ignored. With several
candidate files, the check returns first PASS, else first UNKNOWN, else first FAIL.

## Checks today

Each check returns `Result(verdict, evidence, reason_code)`.

| Situation | Security policy | License |
| --- | --- | --- |
| File missing | FAIL `FILE_NOT_FOUND` | FAIL `FILE_NOT_FOUND` |
| Empty, headings or TODO only | FAIL `EMPTY_FILE` / `PLACEHOLDER_CONTENT` | FAIL `EMPTY_FILE` / `PLACEHOLDER_CONTENT` |
| Confirmed evidence | PASS `REPORTING_METHOD_FOUND` | PASS `LICENSE_TEXT_MATCH` |
| Text it cannot confirm | UNKNOWN with a reason code | UNKNOWN `LICENSE_UNRECOGNIZED` |

The license check compares text with canonical `checklab/licenses/MIT.txt`
and `Apache-2.0.txt`. MIT allows only a variable copyright line. Only line
endings and repeated whitespace are normalized; case is kept. Other licenses,
truncated text, changed clauses and extra terms get UNKNOWN. This is text
recognition, not legal advice.

## Evaluation on my own fixtures

All 36 fixtures are hand-authored (21 security, 15 license). Expected
verdicts come from file contents, not from the checks. Earlier 30/30 results
came from fixtures I wrote myself.

| Strategy | Correct | False passes | False fails | Other wrong | Incorrect |
| --- | --- | --- | --- | --- | --- |
| Naive file-exists (`--naive`) | 9 / 36 | 27 | 0 | 0 | 27 |
| Checks with verdict rules | 36 / 36 | 0 | 0 | 0 | 0 |

The improved run has 19 actual UNKNOWN verdicts. The security rules use
keywords and headings; they do not understand natural language.

## Darnit corpus format and Baseline

Each example directory has a `labels.toml` in Darnit's corpus format
(`PASS`, `FAIL`, `NOT_PASS`, `N/A`). I ran the fixtures through Darnit's
`tests/darnit_baseline/corpus/runner.py` at commit `06e2953`, offline.

- Checklab controls `CL-01.01` and `CL-02.01` matched all labels. UNKNOWN became WARN with the manual step; no step concluded PASS on a NOT_PASS fixture.
- Baseline `OSPS-LE-03.01` concluded PASS with its regex on three fixtures I labelled NOT_PASS: `lic-apache-truncated`, `lic-mit-changed-clause` and `lic-mit-extra-clause`.
- Baseline `OSPS-VM-02.01` did not conclude PASS on any security fixture. Its regex returned raw PASS (suggestive only) on 8 fixtures that checklab returns UNKNOWN for, then stopped at PENDING. It failed only on the missing file.
- The license comparison uses `OSPS-LE-03.01`, not `OSPS-LE-01.01`.

These are my fixtures and labels, not proof about real repositories. See
`docs/corpus-results.md`.

## Quickstart

```sh
git clone https://github.com/Shivala-08/darnit-check-lab.git
cd darnit-check-lab
python -m pip install pytest
pytest -q
python -m checklab.runner
python -m checklab.runner --naive
```

`pytest -q` gives 78 passed, 1 skipped here (the plugin module needs Darnit).
`pytest plugin/tests -q` gives 23 passed in the Darnit tool environment.
GitHub Actions runs the root tests and both runner modes on Python 3.11 and
3.12.

## Plugin

`plugin/` is an experimental Darnit adapter. Its wheel includes `checklab`.
It adds `CL-01.01 SecurityPolicyReporting` and `CL-02.01 CanonicalLicenseText`.
It maps PASS to PASS, FAIL to FAIL, and UNKNOWN to INCONCLUSIVE, then offers
a manual step. It was verified from a built wheel in a fresh environment with
`darnit-core 0.1.1`, with a verification warning noted in `plugin/README.md`.
A fresh GitHub URL install still needs a re-check after pushing.

## Limitations

- A file that only says "Contact security@example.com" gets UNKNOWN. The
  check makes no network calls and cannot tell if an address accepts mail.
- License matching recognizes only canonical MIT and Apache-2.0 text.
- The fixture labels are self-authored. The Baseline run had no LLM step.
- The upstream runner imports `tests.conftest_helpers`, so it is not usable
  as an installed package. See the design proposal.

## Docs

- `docs/shared-testing-toolkit.md`: design proposal for a shared corpus toolkit.
- `docs/corpus-results.md`: corpus commands, labels and Baseline differences.
- `docs/upstream-issue-le-03-01.md`: draft upstream issue, not posted yet.
