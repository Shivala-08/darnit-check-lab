# darnit-checklab plugin

An experimental Darnit adapter for the `checklab` security-policy check.
It adds one framework, `checklab`, with one control:
`CL-01.01 SecurityPolicyReporting`.

The plugin wheel includes the core `checklab` package. Its handler calls
`checklab.checks.check_security_policy` and translates the result:
PASS -> PASS, FAIL -> FAIL, UNKNOWN -> INCONCLUSIVE. The control then has
a manual step, which Darnit reports as WARN.

## Verified status

Verified locally on 16 December 2026 with `darnit-core 0.1.1` and
`darnit 0.1.1` in a fresh Python 3.12 virtual environment from a built
wheel:
- `darnit plan --framework checklab` finds `CL-01.01`.
- `sec-email` gives PASS, `sec-missing` gives FAIL.
- `sec-unmonitored` and `sec-code-example` give WARN with a
  manual-review message on this Darnit version.
- `pytest plugin/tests -q` gives 18 passed in the existing Darnit tool
  environment.

A fresh GitHub URL install must be repeated after the current changes
are pushed.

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
