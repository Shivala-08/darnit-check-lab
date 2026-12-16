# darnit-checklab plugin

A Darnit plugin that ports the `checklab` security-policy check into Darnit.
It is based on `packages/darnit-hello` in the Darnit repository.

The plugin adds one framework, `checklab`, with one control:

- `CL-01.01 SecurityPolicyReporting`: the repository must state a way to
  report a vulnerability, such as an email address or an advisory link.

The verdict rules are the same as in `checklab/checks.py`:

| Situation | Handler result |
| --- | --- |
| File missing, empty, or only a heading or TODO | `FAIL` |
| A reporting contact is named and not negated | `PASS` |
| Real text with no confirmed reporting contact | `INCONCLUSIVE`, then a manual step |

## Install and run

Install the plugin from GitHub into the Python that has Darnit:

```sh
uv tool install "git+https://github.com/darnitdevorg/darnit"
uv pip install --python "$(dirname "$(readlink ~/.local/bin/darnit)")/python" \
  "darnit-checklab @ git+https://github.com/Shivala-08/darnit-check-lab.git#subdirectory=plugin"
cd /tmp   # the framework name "checklab" conflicts with the local checklab/ folder
darnit plan --framework checklab
darnit audit --framework checklab /path/to/repo
```

For a local checkout instead, use `-e plugin` in place of the GitHub URL.

## Test

```sh
pytest plugin/tests
```

The tests skip when `darnit` is not installed in the current Python.
