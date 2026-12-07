# Fix arm (JC12b): a patch the harness accepts

A separate Claude session starts from a proven failing test and the files SIE ranked as the likely location, and may edit only non-test `.py` files under `pandas/` of the reported release. The harness accepts a patch only when, in the same sandbox with the patched files mounted read-only over the installed ones, (1) the failing test passes and (2) the nearest pandas test module has no failure that the unpatched run does not also have. Patches are not sent anywhere.

Candidates frozen before the run: `eval/fix-20261207.json` (sha256 in `eval/FROZEN.json`). Tried: **18**. Accepted by the harness: **16**. Accepted patches that touch at least one file the merged upstream fix changed: **15**.

Accepted is not correct: the checks run one failing test and one nearby module, not the pandas suite, and no pandas maintainer has reviewed any of these patches.

Reasons: `both_checks_pass` = accepted; `no_nearby_module` = SIE Score recorded no similar pandas test for the issue, so check 2 cannot run and the patch is not accepted, even when the failing test passes; `failing_test_still_fails`, `new_failures_in_module`, `module_did_not_run`, `module_did_not_finish`, `no_patch` = not accepted. Each patch is the `<issue>.diff` file next to this page.

| issue | release | accepted | reason | failing test with patch | files touched | same file as upstream fix | nearest module, without / with patch | new failures | diff lines | tokens in / out | seconds |
|---|---|---|---|---|---|---|---|---|---|---|---|
| #64322 | 3.0.1 | yes | both_checks_pass | passes | `pandas/core/missing.py` | yes | `pandas/tests/series/methods/test_interpolate.py`: 127 passed, 71 skipped, 1 xfailed / 127 passed, 71 skipped, 1 xfailed | 0 | 11 | 36,228 / 1,282 | 59.0 |
| #64657 | 3.0.1 | yes | both_checks_pass | passes | `pandas/core/arrays/string_.py`, `pandas/core/frame.py` | yes | `pandas/tests/frame/test_reductions.py`: 2 failed, 2300 passed, 26 skipped, 2 xfailed / 2 failed, 2300 passed, 26 skipped, 2 xfailed | 0 | 51 | 135,406 / 4,578 | 141.5 |
| #71567 | 3.1.0 | yes | both_checks_pass | passes | `pandas/core/arrays/datetimelike.py` | yes | `pandas/tests/frame/methods/test_map.py`: 27 passed / 27 passed | 0 | 15 | 40,539 / 1,710 | 65.1 |
| #61709 | 2.3.0 | yes | both_checks_pass | passes | `pandas/core/arrays/masked.py` | yes | `pandas/tests/arrays/floating/test_astype.py`: 9 passed / 9 passed | 0 | 15 | 44,392 / 2,119 | 70.9 |
| #66672 | 3.0.5 | yes | both_checks_pass | passes | `pandas/core/reshape/reshape.py` | yes | `pandas/tests/frame/test_stack_unstack.py`: 1024 passed / 1024 passed | 0 | 12 | 24,622 / 1,184 | 99.6 |
| #63903 | 3.0.0 | yes | both_checks_pass | passes | `pandas/core/arrays/masked.py` | yes | `pandas/tests/series/methods/test_isna.py`: 2 passed / 2 passed | 0 | 11 | 51,382 / 1,827 | 65.1 |
| #65112 | 3.0.2 | no | no_nearby_module | passes | `pandas/core/arrays/_arrow_string_mixins.py` | yes | not run | not run | 15 | 20,472 / 1,295 | 38.9 |
| #71743 | 3.1.0 | yes | both_checks_pass | passes | `pandas/core/arrays/arrow/array.py` | yes | `pandas/tests/frame/methods/test_convert_dtypes.py`: 27 passed / 27 passed | 0 | 17 | 21,919 / 1,226 | 68.0 |
| #61819 | 2.3.0 | yes | both_checks_pass | passes | `pandas/core/generic.py` | yes | `pandas/tests/copy_view/test_constructors.py`: 76 passed / 76 passed | 0 | 12 | 22,006 / 1,295 | 54.6 |
| #65315 | 3.0.2 | yes | both_checks_pass | passes | `pandas/core/indexes/base.py` | yes | `pandas/tests/series/methods/test_rename.py`: 16 passed / 16 passed | 0 | 17 | 17,601 / 976 | 55.4 |
| #64383 | 3.0.1 | yes | both_checks_pass | passes | `pandas/core/sorting.py` | no | `pandas/tests/frame/methods/test_sort_index.py`: 65 passed / 65 passed | 0 | 10 | 53,676 / 1,772 | 72.3 |
| #65588 | 3.0.0 | yes | both_checks_pass | passes | `pandas/core/generic.py` | yes | `pandas/tests/frame/test_query_eval.py`: 139 passed, 222 skipped / 139 passed, 222 skipped | 0 | 23 | 21,336 / 1,564 | 60.0 |
| #65778 | 3.0.3 | yes | both_checks_pass | passes | `pandas/core/methods/to_dict.py` | yes | `pandas/tests/frame/methods/test_to_dict.py`: 102 passed / 102 passed | 0 | 46 | 35,904 / 1,291 | 66.8 |
| #66100 | 3.0.3 | no | no_nearby_module | passes | `pandas/core/indexers/utils.py` | yes | not run | not run | 11 | 29,292 / 1,157 | 57.8 |
| #63939 | 3.0.0 | yes | both_checks_pass | passes | `pandas/core/col.py` | yes | `pandas/tests/test_col.py`: 45 passed / 45 passed | 0 | 31 | 31,351 / 1,274 | 58.8 |
| #64267 | 3.0.1 | yes | both_checks_pass | passes | `pandas/core/col.py` | yes | `pandas/tests/test_col.py`: 51 passed / 51 passed | 0 | 26 | 38,372 / 1,143 | 54.3 |
| #67375 | 3.0.5 | yes | both_checks_pass | passes | `pandas/io/parsers/c_parser_wrapper.py` | yes | `pandas/tests/io/parser/usecols/test_usecols_basic.py`: 135 passed, 45 skipped / 135 passed, 45 skipped | 0 | 22 | 50,558 / 2,137 | 78.5 |
| #62816 | 2.3.0 | yes | both_checks_pass | passes | `pandas/core/reshape/reshape.py` | yes | `pandas/tests/frame/test_stack_unstack.py`: 1013 passed / 1013 passed | 0 | 108 | 130,134 / 5,183 | 190.6 |
