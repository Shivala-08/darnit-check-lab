# Posted upstream issue

Posted as issue #1207 in `darnitdevorg/darnit`:
https://github.com/darnitdevorg/darnit/issues/1207

Title: `OSPS-LE-03.01 regex concludes PASS on truncated Apache-2.0 and modified MIT licenses`

Labels: `needs triage`.

The issue reports that the `OSPS-LE-03.01` grant-language regex step concludes
PASS on three hand-authored fixtures labelled `NOT_PASS`:

- `lic-apache-truncated`: Apache-2.0 text cut off in section 4;
- `lic-mit-changed-clause`: MIT grant wording changed to "deal in the
  Software only with written permission";
- `lic-mit-extra-clause`: MIT text plus "This license does not allow
  commercial use.".

It also notes that the same regex returns INCONCLUSIVE on
`lic-mit-whitespace` (canonical MIT with extra spaces), and that PR #1110's
rewritten pattern still matches the three bad fixtures and still misses the
whitespace fixture.

The issue includes the reproduction steps, the corpus output, the
environment, related work (#508, #1109, PR #1110) and the required AI
disclosure. The fixtures are in this repository under `examples/` at commit
`af91740`.
