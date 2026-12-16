# Canonical license texts

The license check compares a repository's license file with these two
canonical texts. The comparison is a text-recognition experiment. It is
not legal advice and it does not prove license compliance.

| File | Source | Retrieved | SHA-256 |
| --- | --- | --- | --- |
| `MIT.txt` | https://raw.githubusercontent.com/spdx/license-list-data/main/text/MIT.txt (SPDX license list data) | 2026-12-16 | `b05785f9f18e6716bab63424b11454513b9943a222595b70411009202fc592b5` |
| `Apache-2.0.txt` | https://www.apache.org/licenses/LICENSE-2.0.txt | 2026-12-16 | `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30` |

## Matching rules

- Line endings are converted to LF. Repeated whitespace is collapsed to
  one space. The text is not lowercased.
- MIT text must match the SPDX MIT text, except that the copyright notice
  line may have any year and holder in place of
  `Copyright (c) <year> <copyright holders>`. The prefix `(c)` or the
  character `©` is accepted.
- Apache-2.0 text must match the canonical Apache-2.0 text exactly after
  the whitespace rules above.
- Any other text, including a truncated license, a changed clause, or a
  license with extra terms, gets `UNKNOWN`.
