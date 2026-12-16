# Design proposal: a shared testing toolkit for Darnit frameworks

Status: proposal. This is not part of Darnit.

## Problem

Darnit's adversarial corpus runner lives at
`tests/darnit_baseline/corpus/runner.py`. It cannot be used as an installed
package. It imports `write_stand_in_tool` from `tests.conftest_helpers`, so a
plugin author would need a Darnit source checkout. That blocks the runner from
being a normal development dependency for plugins and other frameworks.

Open issue #1129 asks to move the runner out of `tests/darnit_baseline`.
Open PR #1082 already proposes a `packages/darnit-testkit` package. This
proposal builds on that package name and focuses on the contract a plugin
author and Baseline need.

RFC-0001 separates **dispositive** evidence from **suggestive** evidence.
Dispositive evidence settles a control. Suggestive evidence only proposes a
candidate. A text match on an email address is a good example of suggestive
evidence: the file contains an address, but the text does not prove the
address accepts vulnerability reports. The toolkit must record this difference
so that a report cannot confuse a candidate with a conclusion.

## Where the toolkit lives

Put the toolkit in `packages/darnit-testkit`, as a separate distribution
named `darnit-testkit` with the import package `darnit_testkit`.

- It depends on `darnit-core`, not on `darnit-baseline`, core test modules, or
  `tests/`. Move `write_stand_in_tool` into the toolkit or remove the helper
  dependency.
- It is an optional development dependency. The runtime `darnit-core`
  installation does not need it.
- It owns the fixture loader, `labels.toml` schema, isolated runner, step
  observation, report model and gate function.
- Corpus fixtures and labels stay with the framework that owns them. Baseline
  keeps its corpus and `known_false_pass.toml`. A plugin keeps its corpus in
  its own repository under `tests/corpus/`.
- The toolkit has its own tests and a pinned version. Other packages pin that
  version in their development dependencies.

The public API should be small:

- `load_fixtures(root)` reads `labels.toml` and fixture files.
- `run_corpus(framework, root, ...)` returns a report with control outcomes
  and per-step observations.
- `gate(report, known_false_pass)` returns unexpected and stale entries.
- A CLI runs the same code: `darnit-testkit run` and `darnit-testkit gate`.

The report records the handler, outcome, whether the step could conclude
PASS, and whether it concluded. A raw PASS from a suggestive step is a
candidate and is shown separately from a conclusive PASS. Only a dispositive
or asserted step can make a control PASS.

## How a plugin author calls it

The plugin author installs `darnit-testkit` as a development dependency and
installs the plugin normally, so its framework and handlers are discoverable
through the existing Darnit entry points.

```sh
pip install darnit-testkit
darnit-testkit run --framework checklab --corpus tests/corpus --format markdown
darnit-testkit gate --framework checklab --corpus tests/corpus \
  --known-false-pass tests/corpus/known_false_pass.toml
```

A fixture is a directory with plain files and a `labels.toml`:

```toml
[fixture]
description = "SECURITY.md gives only a press address."

[labels."CL-01.01"]
expected = "NOT_PASS"
why = "A press contact is not a way to report vulnerabilities."
```

`expected` is `PASS`, `FAIL`, `NOT_PASS` or `N/A`. `NOT_PASS` means any
outcome except PASS is acceptable. `N/A` means the control does not apply.

The author can also call the Python API from pytest:

```python
from darnit_testkit.corpus import gate, load_framework, run_corpus

report = run_corpus(load_framework("checklab"), Path("tests/corpus"))
unexpected, stale = gate(report, [])
assert not unexpected, [v.describe() for v in unexpected]
```

The runner keeps the current isolation: a scratch copy of each fixture,
scrubbed credentials, a scratch `HOME`, recorded platform responses, and
stand-in tools first on `PATH`. No network or model call is needed for a
deterministic run.

## How Baseline moves without weakening the gate

The move is a code move, not a change to the gate.

1. Move the runner code and helper into `darnit-testkit`. Keep the labels,
   `known_false_pass.toml`, control files and fixture directories unchanged.
2. Run the old runner and the toolkit on the Baseline corpus. Compare the
   control outcomes, violations, unknown labels and corpus version. Add a
   test that both reports agree on the current corpus and a stored snapshot.
3. Replace the Baseline test imports with the pinned toolkit. The Baseline
   tests still run their own gate in the Baseline CI job.
4. Keep the gate rule the same: a violation is a false PASS by a step that is
   allowed to conclude PASS, unless the entry is in the known list. Known
   entries still only shrink. A false PASS from a suggestive step is reported
   as a step disagreement, not as a concluded control PASS, and does not
   silently become gate-passing evidence.
5. After the equivalence check passes, delete the duplicate runner from
   `tests/darnit_baseline/corpus/`. Keep `tests/conftest_helpers.py` for other
   tests that need it, or move shared helpers only when another test needs
   them.

This does not promote any step, relabel any fixture, or let a suggestive step
conclude a control. Baseline's gate keeps failing on the same false PASS
conditions. The toolkit only makes the measurement available to every
framework as an installed package.
