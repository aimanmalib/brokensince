# Control reports that both arms called "reproduced" (run 5)

Run 5 (`summary.md` in this folder), control set `eval/control.json` (20 pandas reports closed without a fix).
Both arm A (Claude alone) and arm B (SIE + Claude) returned the verdict `reproduced` on **9 of 20** reports.
This file asks why each of those reports was closed, using the pandas maintainers' own words. No result number changes:
the "counted correct" columns are the scores already in `summary.md` (`brokensince/metrics.py`, `control_correct`).

Source: the GitHub issue, its comments and its timeline, read on 5 Dec 2026. Quotes are shortened; the link holds the full text.

## Summary

| Class | Issues | Counted correct |
|---|---|---|
| Duplicate of an earlier report (the bug is real, it was already filed) | 6 | B 3, A 0 |
| Expected behaviour (maintainer: not a bug / usage question) | 2 | 0 |
| Real bug, closed for another reason (no more 2.x releases) | 1 | 0 |

So 7 of the 9 "reproduced" answers describe a real bug in the reported release. In 3 of the 6 duplicates arm B also named the
earlier issue, which is the correct answer under our rule; arm A named none. The 2 expected-behaviour reports are plain errors by
both arms.

## Each issue

| Issue | Control label | Class | Maintainer, at closing | A correct | B correct (duplicate named) |
|---|---|---|---|---|---|
| [#63581](https://github.com/pandas-dev/pandas/issues/63581) | Closing Candidate | Real bug, closed for another reason | Member: "With 3.0 due out quite soon, I think it is quite unlikely 2.x will see any more releases." Reporter closed it: "no plans to backport to 2.X". | no | no |
| [#64047](https://github.com/pandas-dev/pandas/issues/64047) | Duplicate Report | Duplicate | "Closing as a duplicate of #63993" | no | yes (#63993) |
| [#65308](https://github.com/pandas-dev/pandas/issues/65308) | Usage Question | Expected behaviour | "nothing actionable here because the pyarrow engine is following its documented behavior. Closing." | no | no |
| [#65518](https://github.com/pandas-dev/pandas/issues/65518) | Duplicate Report | Duplicate | "Duplicate of #63879, and this will be fixed in pandas 3.1" | no | yes (#63879) |
| [#65765](https://github.com/pandas-dev/pandas/issues/65765) | Duplicate Report | Duplicate | "Closing as a duplicate of #53521" | no | no |
| [#65804](https://github.com/pandas-dev/pandas/issues/65804) | Duplicate Report | Duplicate | "Duplicate of #63879, and this will be fixed in pandas 3.1 (it's fixed on main)" | no | yes (#65518, itself a duplicate of #63879) |
| [#66390](https://github.com/pandas-dev/pandas/issues/66390) | Closing Candidate | Expected behaviour | "Dates are not considered comparable to timestamps." … "Closing as correct." | no | no |
| [#70005](https://github.com/pandas-dev/pandas/issues/70005) | Duplicate Report | Duplicate | "Closing as a duplicate of #42102." (A contributor also found that main already returns a Series.) | no | no |
| [#70748](https://github.com/pandas-dev/pandas/issues/70748) | Duplicate Report | Duplicate | "Closing as a duplicate of #61707" | no | no |

Notes
- For #65804 arm B named #65518, not the issue the maintainer named (#63879). #65518 was itself closed as a duplicate of #63879,
  so the chain leads to the same bug; the scoring rule counts any named earlier issue and we did not change it after the run.
- No issue needed a "could not confirm" class: each of the 9 has a closing comment that states the reason.
