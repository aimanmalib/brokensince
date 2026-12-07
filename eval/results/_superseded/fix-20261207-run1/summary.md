# Fix arm (JC12b): a patch the harness accepts

A separate Claude session starts from a proven failing test and the files SIE ranked as the likely location, and may edit only non-test `.py` files under `pandas/` of the reported release. The harness accepts a patch only when, in the same sandbox with the patched files mounted read-only over the installed ones, (1) the failing test passes and (2) the nearest pandas test module has no failure that the unpatched run does not also have. Patches are not sent anywhere.

Candidates frozen before the run: `eval/fix-20261207.json` (sha256 in `eval/FROZEN.json`). Tried: **18**. Accepted by the harness: **16**. Accepted patches that touch at least one file the merged upstream fix changed: **14**.

Accepted is not correct: the checks run one failing test and one nearby module, not the pandas suite, and no pandas maintainer has reviewed any of these patches.

| issue | release | accepted | reason | files touched | same file as upstream fix | nearest module: new failures | diff lines | tokens in / out | seconds |
|---|---|---|---|---|---|---|---|---|---|
| #64322 | 3.0.1 | yes | both_checks_pass | `pandas/core/missing.py` | yes | 0 | 11 | 17,223 / 1,137 | 61.7 |
| #64657 | 3.0.1 | yes | both_checks_pass | `pandas/core/arrays/string_.py`, `pandas/core/frame.py` | yes | 0 | 33 | 346,220 / 6,334 | 154.8 |
| #71567 | 3.1.0 | yes | both_checks_pass | `pandas/core/arrays/datetimelike.py` | yes | 0 | 12 | 26,415 / 1,173 | 51.2 |
| #61709 | 2.3.0 | yes | both_checks_pass | `pandas/core/indexes/base.py` | no | 0 | 24 | 66,507 / 2,409 | 78.0 |
| #66672 | 3.0.5 | yes | both_checks_pass | `pandas/core/reshape/reshape.py` | yes | 0 | 12 | 27,706 / 1,237 | 58.8 |
| #63903 | 3.0.0 | yes | both_checks_pass | `pandas/core/arrays/masked.py` | yes | 0 | 17 | 95,736 / 2,814 | 75.0 |
| #65112 | 3.0.2 | no | no_nearby_module | `pandas/core/arrays/_arrow_string_mixins.py` | yes | not run | 15 | 25,867 / 1,370 | 37.9 |
| #71743 | 3.1.0 | yes | both_checks_pass | `pandas/core/arrays/arrow/array.py` | yes | 0 | 17 | 20,469 / 1,125 | 55.0 |
| #61819 | 2.3.0 | yes | both_checks_pass | `pandas/core/generic.py` | yes | 0 | 17 | 27,420 / 1,182 | 52.8 |
| #65315 | 3.0.2 | yes | both_checks_pass | `pandas/core/indexes/base.py` | yes | 0 | 18 | 18,004 / 1,306 | 59.3 |
| #64383 | 3.0.1 | yes | both_checks_pass | `pandas/core/sorting.py` | no | 0 | 11 | 53,645 / 1,857 | 59.8 |
| #65588 | 3.0.0 | yes | both_checks_pass | `pandas/core/generic.py` | yes | 0 | 24 | 21,629 / 1,510 | 57.7 |
| #65778 | 3.0.3 | yes | both_checks_pass | `pandas/core/methods/to_dict.py` | yes | 0 | 46 | 23,458 / 1,496 | 101.9 |
| #66100 | 3.0.3 | no | no_nearby_module | `pandas/core/indexers/utils.py` | yes | not run | 28 | 30,017 / 1,337 | 34.3 |
| #63939 | 3.0.0 | yes | both_checks_pass | `pandas/core/col.py` | yes | 0 | 29 | 16,947 / 982 | 41.6 |
| #64267 | 3.0.1 | yes | both_checks_pass | `pandas/core/col.py` | yes | 0 | 26 | 36,443 / 1,012 | 53.0 |
| #67375 | 3.0.5 | yes | both_checks_pass | `pandas/io/parsers/c_parser_wrapper.py` | yes | 0 | 25 | 55,524 / 2,663 | 78.5 |
| #62816 | 2.3.0 | yes | both_checks_pass | `pandas/core/reshape/reshape.py` | yes | 0 | 43 | 62,950 / 3,704 | 74.1 |
