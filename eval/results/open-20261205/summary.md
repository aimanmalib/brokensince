# This week's queue: open-20261205.json (arm B, open reports, no fixing release yet)

- Reports run: 20 of 20
- Reproduced on the reported release (harness re-ran the test): 10
- Dated to the first broken release: 0
- Failing on every release back to the oldest tested: 10
- Stopped with a reason: 10 (needs_info 3, harness_check_failed 3, cannot_reproduce 2, sie_gate 2)
- Earlier duplicate named: 0
- SIE cost: $0.0146

Nothing was posted to GitHub: reply drafts stay in the result files.

| Issue | Reported | Outcome | First broken | Seconds |
|---|---|---|---|---|
| #72627 BUG: Rolling.var/std with engine="numba" give wrong results after a le | 3.1.2 | stopped: needs_info | - | 66.2 |
| #72622 BUG: Series.sparse.from_coo returns duplicate index entries and omits  | 3.1.2 | stopped: cannot_reproduce | - | 21.8 |
| #72564 BUG: Timedelta raises a numpy warning | 2.3.3 | reproduced | broken_before_range | 55.1 |
| #72552 BUG: mean/std of an empty complex Series emits ComplexWarning | 3.1.2 | reproduced | broken_before_range | 38.6 |
| #72550 BUG: SAS7BDATReader.read(0) on an exhausted reader raises AssertionErr | 3.1.2 | stopped: cannot_reproduce | - | 24.2 |
| #72549 BUG: read_stata(columns=tuple) raises KeyError | 3.1.2 | reproduced | broken_before_range | 49.8 |
| #72547 BUG: IntervalArray min/max raise IndexError when every value is NA | 3.1.2 | reproduced | broken_before_range | 38.9 |
| #72546 BUG: compression="infer" ignores URLs with a query string | - | stopped: sie_gate | - | 3.5 |
| #72517 BUG: merge_ordered with left_by silently drops rows with missing group | 3.1.2 | reproduced | broken_before_range | 39.2 |
| #72508 BUG: DataFrame.to_xml raises TypeError when writing to a text buffer | 3.1.2 | reproduced | broken_before_range | 36.9 |
| #72504 BUG: where/mask non-inplace still upcast | 3.1.2 | stopped: harness_check_failed | - | 52.8 |
| #72503 BUG: `pd.DataFrame.assign` fails on column named `"self"`. | 3.1.1 | stopped: needs_info | - | 33.6 |
| #72493 BUG: DataFrame.info omits the "+" memory qualifier for str[python] and | 3.1.2 | reproduced | broken_before_range | 38.5 |
| #72490 BUG: timedelta_range(start, end, periods=) returns wrong values past ~ | 3.1.2 | reproduced | broken_before_range | 37.9 |
| #72489 BUG: DataFrame.clip raises for a 0-d ndarray bound | 3.1.2 | stopped: harness_check_failed | - | 45.4 |
| #72488 BUG: ExcelWriter invalid-extension error shows `<property object>` ins | 3.1.2 | stopped: needs_info | - | 61.2 |
| #72487 BUG: `pd.col` ufunc with keyword arguments raises TypeError | 3.1.2 | stopped: harness_check_failed | - | 45.7 |
| #72466 PERF: parallel read_csv is ~150x slower than serial when a converter c | - | stopped: sie_gate | - | 5.4 |
| #72449 BUG: cut with integer bins drops the minimum value for short datetime  | 3.1.2 | reproduced | broken_before_range | 34.2 |
| #72444 BUG: np.all / np.any fail on bool[pyarrow] arrays | 3.1.2 | reproduced | broken_before_range | 58.4 |
