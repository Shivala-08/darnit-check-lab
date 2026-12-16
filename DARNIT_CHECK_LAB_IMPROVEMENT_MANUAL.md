# Darnit Check Lab --- Improvement Instructions for a Vibecoding Agent

## Mission

Improve the existing `darnit-check-lab` repository into a stronger,
well-tested engineering experiment for a Darnit / LFX mentorship
application.

**Do not rebuild the project from scratch.** Preserve the existing
design and working behavior unless repository inspection proves a change
is necessary.

The project is a standalone Python experiment---not Darnit itself and
not a replacement for Darnit. Its purpose is to demonstrate how naive
repository-compliance checks can produce false passes, and how
evidence-aware checks with `PASS`, `FAIL`, and `UNKNOWN` verdicts can
reduce unsupported claims.

Repository: `https://github.com/Shivala-08/darnit-check-lab`

## 1. Non-negotiable working rules

1.  **Inspect before editing.** Read the complete README, source files,
    tests, fixtures, plugin implementation, project metadata, and CI
    configuration before proposing or making changes.
2.  **Establish a baseline.** Run the existing test suite and CLI in
    both normal and `--naive` modes. Record the current outputs and
    failures.
3.  **Preserve scope.** This is a focused prototype. Do not turn it into
    a general compliance platform.
4.  **Do not invent Darnit APIs.** Inspect the actual Darnit plugin
    interface and the repository's current plugin implementation before
    changing integration code. If the interface cannot be verified,
    document the uncertainty instead of claiming compatibility.
5.  **No unsupported claims.** Do not describe the project as integrated
    with Darnit, production-ready, legally validating licenses, or
    generally reliable unless the implementation and evidence justify
    that claim.
6.  **Keep changes small and reviewable.** Prefer focused
    commits/changes over broad rewrites.
7.  **Keep the CLI stable** unless a change is necessary. Preserve
    existing commands and output fields where practical.
8.  **Do not add unnecessary dependencies.** Explain the value of every
    new runtime or development dependency.
9.  **Never silently convert uncertainty into PASS.** When evidence is
    insufficient, ambiguous, contradictory, or outside the check's
    supported scope, return `UNKNOWN`.
10. After each meaningful change, run the relevant tests. At the end,
    run the full test suite and all documented quickstart commands.

## 2. Existing behavior to preserve

The README describes the following current behavior. Verify it against
the code before relying on it:

-   Security policy filenames include `SECURITY.md`, `SECURITY.txt`,
    `SECURITY.rst`, and `.github/SECURITY.md`.
-   License filenames include common variants such as `LICENSE`,
    `LICENSE.md`, `COPYING`, and `LICENCE`.
-   Checks return a verdict of `PASS`, `FAIL`, or `UNKNOWN`, with short
    evidence.
-   The security check looks for a usable reporting method, while trying
    to avoid treating a negated email address as a valid contact.
-   The license check recognizes key phrases from MIT or Apache-2.0
    license text.
-   The CLI can run the improved checks and a naive file-existence
    baseline using `python -m checklab.runner` and
    `python -m checklab.runner --naive`.
-   The project includes 14 example repositories, tests, and an optional
    security-policy plugin.

The existing README reports 14/14 correct verdicts and zero false passes
for the improved checks, compared with 6/14 correct and 8 false passes
for the naive baseline. Treat these as **results on the current
controlled fixture set only**, not evidence of general real-world
accuracy.

## 3. Phase 0 --- Repository audit and baseline

Before changing code:

-   Inspect the full repository tree.
-   Read `README.md`, `darnit-check-lab PRD and TRD.md`, all Python
    source files, all tests, all fixture contents, and the plugin files.
-   Inspect `pyproject.toml`, `setup.cfg`, `requirements*.txt`, GitHub
    Actions workflows, and other configuration if present.
-   Identify the actual entry points and public interfaces.
-   Run:
    -   `python -m pytest -q` (or the repository's documented
        equivalent).
    -   `python -m checklab.runner`.
    -   `python -m checklab.runner --naive`.
-   Record existing test counts, CLI output, warnings, and failures.
-   Do not "fix" pre-existing failures without identifying and
    explaining them.

**Deliverable:** a short audit note listing current architecture,
verified behavior, baseline test results, and risks. Do not edit code
until this inspection is complete.

## 4. Phase 1 --- Strengthen security-policy check cases

### Objective

Reduce unjustified `PASS` verdicts when a security policy mentions a
contact method that is not actually available for vulnerability
reporting.

### Inspect current implementation first

Understand exactly how the current code: - Splits text into sentences. -
Detects email addresses and advisory links. - Detects negation. -
Selects a security policy file. - Handles multiple candidate files and
multiple contact methods. - Constructs evidence and verdicts.

Do not replace the existing logic wholesale unless tests demonstrate
that it is necessary.

### Add adversarial fixtures and tests

Add small, readable fixture repositories for relevant cases, such as:

1.  A valid reporting email.
2.  A valid security advisory URL or reporting instructions, if
    supported by the current design.
3.  An email explicitly marked as not for vulnerability reports.
4.  A contact in one sentence that is revoked or described as
    unmonitored in a later sentence.
5.  Multiple contacts where one is invalidated and another remains
    valid.
6.  An email address used only for press, sales, or general enquiries.
7.  A malformed or incomplete contact.
8.  Contact information inside a code block or quoted example, if the
    current parser could mistake it for an instruction.
9.  Empty, whitespace-only, heading-only, TODO-only, and malformed
    policy files.
10. A policy file with useful instructions but no machine-detectable
    contact method.

### Expected behavior

-   Return `PASS` only when the supported rules find affirmative
    evidence of a usable reporting method.
-   Return `FAIL` when the policy is absent or clearly
    empty/placeholder-only, consistent with the project's documented
    rules.
-   Return `UNKNOWN` when the text is ambiguous, contradictory,
    unsupported, or the check cannot safely determine whether a contact
    is usable.
-   Do not claim to verify that an email inbox exists, is monitored, or
    accepts reports unless the implementation genuinely verifies that.
-   Do not treat the mere presence of an email-shaped string or URL as
    proof of a reporting channel.

### Important restraint

Do not attempt to solve natural-language understanding with a growing
collection of fragile negation keywords. Keep the supported rules
explicit and testable. If a case cannot be safely interpreted, prefer
`UNKNOWN` and document the limitation.

**Acceptance criteria:** - Every added fixture has a test and an
explicit expected verdict. - The tests cover both positive and
adversarial cases. - Evidence explains the reason for the verdict. -
Existing valid behavior remains covered. - No test passes merely because
it asserts the implementation's current output; expected results must be
independently reasoned from fixture contents.

## 5. Phase 2 --- Make license recognition safer

### Current limitation

The README says the license check uses key phrases from MIT or
Apache-2.0 text. Key phrases alone can survive in a modified document
that adds restrictions or changes the terms.

### Recommended first improvement

Implement exact matching against canonical license texts for the
licenses the project explicitly claims to recognize.

Suggested approach:

1.  Store or obtain canonical MIT and Apache-2.0 texts from
    authoritative sources.
2.  Record the source and version/date of each canonical text in project
    documentation.
3.  Normalize only harmless formatting differences, such as line endings
    and repeated whitespace.
4.  Compare the normalized candidate text with the normalized canonical
    text.
5.  Return `PASS` only when the supported matching rule is satisfied.
6.  Return `UNKNOWN` for modified, partial, ambiguous, or unrecognized
    license text.
7.  Preserve `FAIL` for missing, empty, or placeholder-only files where
    that is the documented policy.

Do not strip arbitrary clauses, ignore additional text, or use a
permissive similarity threshold that could make a restricted variant
pass.

### Tests to add

-   Exact canonical MIT text.
-   Exact canonical Apache-2.0 text.
-   Line-ending and harmless whitespace variants.
-   Truncated license.
-   A license with a changed clause.
-   A license with extra restrictive language appended.
-   A file that merely says "MIT".
-   A file that mentions MIT but explicitly says it is not the MIT
    License.
-   An unknown license.
-   Empty and placeholder-only files.

### Legal-accuracy boundary

This is a text-recognition experiment, not legal advice or a legal
determination. A text match does not prove that a project has correctly
selected, applied, or complied with a license. State this limitation in
the README.

**Acceptance criteria:** - A document with added restrictive terms must
not receive `PASS` merely because canonical phrases remain. - Tests
demonstrate the difference between exact supported text, harmless
formatting variation, and substantive modification. - Evidence describes
what was matched; it must not claim legal validity.

## 6. Phase 3 --- Improve result structure and reason codes

Inspect the existing `Result` type before changing it. Keep the public
API compatible where practical.

If the current result only contains a verdict and free-form evidence,
consider adding a stable machine-readable reason code, for example:

-   `FILE_NOT_FOUND`
-   `EMPTY_FILE`
-   `PLACEHOLDER_CONTENT`
-   `REPORTING_METHOD_FOUND`
-   `CONTACT_NEGATED`
-   `CONTACT_AMBIGUOUS`
-   `LICENSE_TEXT_MATCH`
-   `LICENSE_TEXT_MODIFIED`
-   `LICENSE_UNRECOGNIZED`

These are examples, not a mandatory list. Use names that match the
actual implementation.

A result may conceptually contain:

-   `verdict`: `PASS`, `FAIL`, or `UNKNOWN`
-   `reason_code`: stable machine-readable explanation
-   `evidence`: concise human-readable supporting evidence

Requirements:

-   Keep verdict and reason code separate.
-   Do not make consumers parse evidence strings to determine the result
    category.
-   Ensure evidence is concise, factual, and reproducible.
-   Avoid exposing absolute local paths or sensitive environment
    information in normal output.
-   Update tests and documentation for any public result-shape change.
-   Preserve backward compatibility where reasonable; if it cannot be
    preserved, document the breaking change.

Do not add elaborate severity systems, scoring, or a database.

## 7. Phase 4 --- Improve test quality and coverage

Use pytest features to reduce duplication and make cases easier to
extend.

Recommended work:

-   Use `pytest.mark.parametrize` for similar fixture/verdict
    combinations.
-   Keep fixture repositories small and understandable.
-   Add tests for missing files, empty files, malformed content, nested
    paths, and multiple candidate files.
-   Add boundary tests for sentence splitting and punctuation if those
    are part of the implementation.
-   Add Unicode and line-ending cases.
-   Add a reasonable large-file test if file size is relevant to the
    implementation.
-   Test CLI behavior, exit status, and `--naive` mode.
-   Test that evidence and reason codes are stable enough for their
    documented purpose.

### Optional: property-based testing

Consider Hypothesis only if it adds meaningful coverage and can be
introduced without distracting from the core project. Good candidates
include harmless whitespace/line-ending transformations and invariants
such as:

-   A missing file must never become `PASS`.
-   Empty or placeholder-only content must never become `PASS`.
-   Ambiguous or unsupported evidence must not become `PASS`.
-   Adding unrelated whitespace should not change a recognized canonical
    license result.

Do not add Hypothesis just to increase the dependency count. If time is
limited, strong deterministic tests are more important.

## 8. Phase 5 --- Verify the optional Darnit plugin

This phase is high priority because it may demonstrate relevance to the
mentorship, but **do not assume the current plugin works or matches
Darnit's latest interface**.

### Investigation steps

1.  Inspect the plugin code and its packaging/configuration.
2.  Identify the exact Darnit version or interface it targets.
3.  Consult the actual Darnit source code and current plugin
    documentation.
4.  Verify expected plugin metadata, entry points, input arguments,
    output format, error handling, and lifecycle.
5.  Compare those requirements against the local plugin implementation.
6.  Run a real integration test only if the required Darnit environment
    and interface are available.

### Possible outcomes

-   **Verified compatible:** add a reproducible integration example and
    test.
-   **Partially compatible:** document the exact missing interface
    pieces and fix only those that can be verified.
-   **Not currently verifiable:** retain it as an experimental adapter
    and clearly label it as unverified.
-   **Incompatible:** do not claim integration; document what would need
    to change.

### Architecture goal

Keep the core checks independent from Darnit-specific imports and
runtime assumptions. The optional adapter should translate between the
project's check/result model and Darnit's verified plugin contract.

Do not copy Darnit's implementation or create a fake local interface
merely to make a demo pass.

**Acceptance criteria:** - The README accurately states the plugin's
status. - Any integration claim is backed by a reproducible test or
command. - The standalone checks still work without Darnit installed, if
that is the intended design. - The plugin does not make the core package
depend on Darnit unnecessarily.

## 9. Phase 6 --- Improve evaluation and reporting

The current 14-case comparison is useful, but the README must explain
that it is a controlled demonstration using hand-authored fixtures.

Improve the report so it is clear and reproducible.

For each check strategy, report:

-   Total cases.
-   Correct verdicts.
-   False passes.
-   False fails, if applicable.
-   Unknown verdicts.
-   Incorrect verdicts overall.

Define the metrics precisely. In particular:

-   A **false pass** is a `PASS` when the fixture's expected verdict is
    `FAIL` or `UNKNOWN`, matching the project's current stated
    definition.
-   A **wrong verdict** is any actual verdict that differs from the
    fixture's expected verdict.
-   Do not call `UNKNOWN` a failure unless the expected verdict is
    different.
-   Do not present accuracy on this small fixture set as a real-world
    reliability guarantee.

If useful, add a confusion matrix or a per-case comparison. Avoid
introducing a dashboard or external analytics service.

### Important evaluation discipline

-   Keep the same fixtures when comparing naive and improved strategies.
-   Ensure expected verdicts are documented independently of the
    implementation.
-   Include the command needed to reproduce the report.
-   Do not alter fixtures simply to improve the headline score.
-   If a new rule changes an expected result, explain why the fixture's
    ground truth was corrected.

## 10. Phase 7 --- README and documentation updates

Update the README only after implementation and tests are stable.

The README should contain:

1.  **Project status:** standalone experiment; not Darnit itself or a
    replacement.
2.  **Problem:** why file-existence checks can produce false passes.
3.  **Example:** the misleading LICENSE or negated security-contact
    case.
4.  **Supported behavior:** exact filenames, supported license types,
    verdict semantics, and known rules.
5.  **Architecture:** a small diagram or text flow from repository path
    to check to result.
6.  **Quickstart:** verified setup and execution commands.
7.  **Examples:** real output copied from the current implementation.
8.  **Evaluation:** fixture count, definitions, and reproducible
    results.
9.  **Plugin status:** verified, partial, experimental, or
    unverified---whichever is true.
10. **Limitations:** what the checks cannot establish.
11. **Future work:** only realistic next steps.

Do not leave stale numbers, unsupported compatibility claims, or
examples that no longer match CLI output.

Keep the PRD/TRD aligned with the implemented behavior. Clearly
distinguish implemented functionality from proposed work.

## 11. Phase 8 --- Code quality and maintainability

Only make changes justified by the audit.

Check for:

-   Clear separation between check logic, result types, fixtures,
    runner, and optional plugin.
-   Type hints on public functions.
-   Useful docstrings for public interfaces.
-   Consistent error handling for unreadable files and invalid paths.
-   Deterministic output.
-   No unnecessary global state.
-   No duplicated logic that can be safely shared.
-   No broad exception handlers that hide defects.
-   No accidental network access during normal checks.
-   No unsafe path traversal when resolving repository-relative files.
-   Reasonable behavior for symlinks and directories where relevant.

Do not perform a large stylistic rewrite. Avoid changing names and
structure without a concrete benefit.

## 12. Suggested execution order

Follow this order and stop when the remaining work would not materially
improve the application:

  -----------------------------------------------------------------------
  Order                   Task                    Priority
  ----------------------- ----------------------- -----------------------
  1                       Inspect repository and  Mandatory
                          establish baseline      

  2                       Verify actual Darnit    Very high
                          plugin contract         

  3                       Add adversarial         High
                          security-policy         
                          fixtures                

  4                       Replace permissive      High
                          license phrase matching 
                          with safer canonical    
                          matching                

  5                       Add stable reason codes Medium
                          if useful               

  6                       Improve parametrized    High
                          and edge-case tests     

  7                       Clarify evaluation      High
                          methodology and metrics 

  8                       Update README and       Mandatory
                          PRD/TRD                 

  9                       Run all commands and    Mandatory
                          inspect final diff      
  -----------------------------------------------------------------------

If time is short, prioritize correctness, reproducible tests, verified
plugin claims, and accurate documentation. Skip optional tooling and
cosmetic work.

## 13. Final verification checklist

Before declaring the work complete, verify all of the following:

-   [ ] Existing behavior was inspected before changes.
-   [ ] Baseline test and CLI results were recorded.
-   [ ] No unsupported Darnit API assumptions were introduced.
-   [ ] Missing, empty, and placeholder files cannot produce an
    unjustified `PASS`.
-   [ ] Negated or ambiguous security contacts do not produce an
    unjustified `PASS`.
-   [ ] Multi-sentence and contradictory contact cases are tested.
-   [ ] Modified or restrictive license text does not pass merely
    because key phrases remain.
-   [ ] `UNKNOWN` is used when evidence is insufficient.
-   [ ] Result evidence is concise and factual.
-   [ ] Reason codes, if added, are stable and tested.
-   [ ] Naive and improved checks run against the same fixture set.
-   [ ] Evaluation definitions and numbers are reproducible.
-   [ ] Plugin status is accurately described.
-   [ ] README commands and sample output match the implementation.
-   [ ] PRD/TRD distinguishes implemented features from planned work.
-   [ ] Full test suite passes.
-   [ ] `python -m checklab.runner` works.
-   [ ] `python -m checklab.runner --naive` works.
-   [ ] Final diff contains no unrelated files, secrets, generated
    artifacts, or temporary debugging code.

## 14. Required final report from the agent

When finished, provide a concise report with:

1.  **Repository audit:** what was present before changes.
2.  **Changes made:** files changed and why.
3.  **Tests:** exact commands run and their actual results.
4.  **Evaluation:** updated results, fixture count, and metric
    definitions.
5.  **Darnit plugin:** what was verified, what was tested, and what
    remains unverified.
6.  **Known limitations:** remaining risks and unsupported cases.
7.  **README/PRD updates:** what claims or instructions changed.
8.  **Recommended next steps:** only the highest-value remaining work.

Do not claim a task is complete unless it was actually implemented and
verified. If a command could not be run, say so explicitly.

------------------------------------------------------------------------

## Guiding principle

**The goal is not to make the project look bigger. The goal is to make
its claims more trustworthy.**

A small, carefully tested experiment with explicit uncertainty,
reproducible evidence, and honestly verified plugin compatibility is
stronger than a larger project full of unverified features.
