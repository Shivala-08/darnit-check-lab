# darnit-checklab plugin

An experimental Darnit adapter for the `checklab` checks. It adds one
framework, `checklab`, with two controls:

- `CL-01.01 SecurityPolicyReporting`
- `CL-02.01 CanonicalLicenseText`

The plugin wheel includes the core `checklab` package. Each handler calls
`checklab.checks` and translates the result: PASS -> PASS, FAIL -> FAIL,
UNKNOWN -> INCONCLUSIVE. Each control then has a manual step, which Darnit
reports as WARN.

## Verified status

Verified locally on 16 December 2026 with `darnit-core 0.1.1` and
`darnit 0.1.1` in a fresh Python 3.12 virtual environment from a built
wheel:

- `darnit plan --framework checklab` finds `CL-01.01` and `CL-02.01`.
- `sec-email` gives PASS and `sec-unread` gives WARN on `CL-01.01`.
- `lic-mit` and `lic-apache` give PASS and `lic-not-mit` gives WARN on
  `CL-02.01`.
- The fresh install prints `Plugin 'checklab' failed verification but will be
  loaded anyway: Package 'checklab' not found`. The plugin still loads and
  audits correctly; the reason is not investigated yet.
- `pytest plugin/tests -q` gives 23 passed in the existing Darnit tool
  environment.

A fresh GitHub URL install was tested on 16 December 2026 from commit
`af91740` with `darnit-core 0.1.1`: all 36 examples gave the expected
PASS, FAIL or WARN result for their control. The same fresh install printed
the verification warning above. The Darnit corpus runner measured both
controls on all 36 examples offline: see `docs/corpus-results.md`.

## Install and run

```sh
uv tool install "git+https://github.com/darnitdevorg/darnit"
uv pip install --python "$(dirname "$(readlink ~/.local/bin/darnit)")/python" \
  "darnit-checklab @ git+https://github.com/Shivala-08/darnit-check-lab.git#subdirectory=plugin"
cd /tmp   # "checklab" conflicts with the checklab/ folder in the repo
darnit plan --framework checklab
darnit audit --framework checklab /path/to/repo
```

For a local checkout, build the wheel from the repository root:

```sh
uv build --wheel plugin --out-dir /tmp/dist
```

Then install that wheel into the Python that has Darnit.

## Test

```sh
pytest plugin/tests
```

The tests skip when `darnit` is not importable in the current Python.
