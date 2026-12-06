# Likely location on the other case pages (no Claude call, no ground truth)

49 case pages whose issue is not in the measured set (`locate-20261206`): open queue, controls, issues without a merged fix. The ranking is the measured SIE Encode + SIE Score arm; no hit is counted here. `version` = the release the run recorded, or (`*`) the newest release before the issue was opened.

| Issue | version | first file | SIE Score |
|---|---|---|---|
| #63581 | 2.2.3 | `pandas/core/arrays/sparse/array.py` | 0.946 |
| #63757 | 2.2.3 | `pandas/plotting/_matplotlib/converter.py` | 0.969 |
| #64037 | 3.0.0 | `pandas/core/arrays/string_.py` | 0.932 |
| #64044 | 3.0.0 | `pandas/core/arrays/timedeltas.py` | 0.998 |
| #64047 | 3.0.0 | `pandas/core/generic.py` | 0.994 |
| #64129 | 3.0.0 | `pandas/core/algorithms.py` | 0.952 |
| #64184 | 3.0.0 | `pandas/core/internals/blocks.py` | 0.035 |
| #64240 | 3.0.1 | `pandas/core/tools/timedeltas.py` | 0.999 |
| #64655 | 3.0.1 | `pandas/io/parsers/readers.py` | 0.873 |
| #64834 | 3.0.1 | `pandas/core/indexes/datetimes.py` | 0.99 |
| #65150 | 3.0.2 | `pandas/core/tools/timedeltas.py` | 0.999 |
| #65308 | 3.0.2 | `pandas/io/parsers/arrow_parser_wrapper.py` | 0.986 |
| #65375 | 2.2.3 | `pandas/core/indexes/base.py` | 0.837 |
| #65518 | 3.0.0 | `pandas/core/arrays/masked.py` | 0.927 |
| #65676 | 3.0.3 | `pandas/core/computation/eval.py` | 0.991 |
| #65765 | 3.0.3 | `pandas/core/reshape/pivot.py` | 0.996 |
| #65804 | 3.0.3 | `pandas/core/construction.py` | 0.928 |
| #65838 | 3.0.3 | `pandas/core/indexes/base.py` | 0.945 |
| #65870 | 3.0.3 | `pandas/core/indexes/base.py` | 0.914 |
| #66009 | 3.0.3 | `pandas/errors/__init__.py` | 0.916 |
| #66389 | 3.0.3 * | `pandas/core/arrays/datetimes.py` | 0.999 |
| #66390 | 3.0.3 | `pandas/core/arrays/arrow/array.py` | 0.818 |
| #66524 | 3.0.5 | `pandas/io/parsers/readers.py` | 0.969 |
| #66525 | 3.0.5 | `pandas/io/parsers/readers.py` | 0.996 |
| #67756 | 3.0.5 | `pandas/core/base.py` | 0.989 |
| #70005 | 3.0.6 | `pandas/core/indexes/multi.py` | 0.801 |
| #70748 | 3.0.1 | `pandas/core/methods/describe.py` | 0.999 |
| #71254 | 3.0.6 * | `pandas/core/algorithms.py` | 0.995 |
| #72413 | 3.1.1 | `pandas/io/parsers/python_parser.py` | 0.992 |
| #72444 | 3.1.2 | `pandas/core/arrays/arrow/array.py` | 0.983 |
| #72449 | 3.1.2 | `pandas/core/reshape/tile.py` | 0.981 |
| #72466 | 3.1.2 * | `pandas/io/parsers/readers.py` | 0.996 |
| #72487 | 3.1.2 | `pandas/core/col.py` | 0.999 |
| #72488 | 3.1.2 | `pandas/io/excel/_base.py` | 1.0 |
| #72489 | 3.1.2 | `pandas/core/generic.py` | 1.0 |
| #72490 | 3.1.2 | `pandas/core/arrays/timedeltas.py` | 1.0 |
| #72493 | 3.1.2 | `pandas/io/formats/info.py` | 0.999 |
| #72503 | 3.1.1 | `pandas/core/frame.py` | 0.995 |
| #72504 | 3.1.2 | `pandas/core/generic.py` | 0.998 |
| #72508 | 3.1.2 | `pandas/io/formats/xml.py` | 0.999 |
| #72517 | 3.1.2 | `pandas/core/reshape/merge.py` | 0.998 |
| #72546 | 3.1.2 * | `pandas/io/common.py` | 1.0 |
| #72547 | 3.1.2 | `pandas/core/arrays/interval.py` | 1.0 |
| #72549 | 3.1.2 | `pandas/io/stata.py` | 1.0 |
| #72550 | 3.1.2 | `pandas/io/sas/sas7bdat.py` | 1.0 |
| #72552 | 3.1.2 | `pandas/core/series.py` | 0.986 |
| #72564 | 2.3.3 | `pandas/core/tools/timedeltas.py` | 0.99 |
| #72622 | 3.1.2 | `pandas/core/arrays/sparse/accessor.py` | 1.0 |
| #72627 | 3.1.2 | `pandas/core/_numba/kernels/var_.py` | 1.0 |

SIE calls in this run: 99 (0 failed); usage {"input_tokens": 261592, "credits_charged": 1004}.
