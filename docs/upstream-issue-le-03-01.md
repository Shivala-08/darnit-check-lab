# Draft upstream issue (not posted)

This text is a draft for an issue in `darnitdevorg/darnit`. It was not posted
because Darnit's `AI_POLICY.md` requires the human submitter to read and
approve what is posted, and because PR #1110 already changes the same regex.

---

Title: OSPS-LE-03.01 regex concludes PASS on truncated Apache-2.0 and modified MIT licenses

## Summary

`OSPS-LE-03.01` has a grant-language regex step that may conclude PASS. The
pattern needs two keyword matches. In an offline corpus run, that step
concluded PASS on three license files that I labelled `NOT_PASS`:

- an Apache-2.0 file cut off in section 4;
- a full MIT file with an added clause: "This license does not allow
  commercial use.";
- an MIT file whose grant sentence was changed to "deal in the Software
  only with written permission".

The files still contain two grant-language keywords, so the regex passes.
The full license text is not present or has been changed.

## Evidence

Darnit commit `06e2953`, `darnit-core 0.1.1`, using
`tests/darnit_baseline/corpus/runner.py` and an offline fixture directory:

```text
lic-apache-truncated OSPS-LE-03.01 expected NOT_PASS status PASS concluded_by regex verdict false_pass
lic-mit-changed-clause OSPS-LE-03.01 expected NOT_PASS status PASS concluded_by regex verdict false_pass
lic-mit-extra-clause OSPS-LE-03.01 expected NOT_PASS status PASS concluded_by regex verdict false_pass
```

The same regex returned INCONCLUSIVE on `lic-mit-whitespace`, a canonical MIT
file with double spaces in the text, because the pattern matches exact
spacing. That fixture was labelled `PASS`.

## Scope and related work

- This is about `OSPS-LE-03.01`, not `OSPS-LE-01.01`. I did not see a false
  PASS from `OSPS-LE-01.01`; its evidence-only steps returned WARN in my
  checks, matching the comment in #508.
- PR #1110 rewrites the `OSPS-LE-03.01` regex for BSD and ISC license text.
  The three cases above are not covered by that change and would likely still
  match the new stems.
- The fixtures are hand-authored and my expected labels are my judgment. A
  maintainer may decide that a modified MIT file with clear terms should be
  `NOT_PASS` rather than `PASS`; the truncation case is clearer.

## Possible direction

Match canonical MIT and Apache-2.0 text for this step, or lower the regex
step to suggestive evidence and keep a human or dispositive step for a PASS.
I can open a small PR adding the fixtures and, if maintainers agree on the
expected labels, a test that fails while the regex accepts them.

AI disclosure: I used an AI coding assistant to help draft this issue and run
the offline corpus fixtures.
