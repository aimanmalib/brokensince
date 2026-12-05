# Culprit candidates for dated regressions (J11)

Source run `eval-20261205`; SIE mode **S**, score model `Qwen/Qwen3-Reranker-4B`. No Claude calls.

- Proven regressions dated to an adjacent release pair: **14**
- With a culprit PR named by the fixing PR and merged between the two tags (ground truth): **3**
- Published only when ground truth exists for at least 8: **no** (n = 3); recorded in the build log only

| Issue | Pair | Candidate commits | Fixing PRs | Ground truth | Issue-comment PRs | BM25 (lexical, no SIE) | SIE Score (rerank of every candidate commit) |
|---|---|---|---|---|---|---|---|
| #64044 | 2.3.3 → 3.0.0 | 3037 | #64068 | none | - | - | - |
| #64240 | 2.3.3 → 3.0.0 | 3037 | #64306, #66245 | none | - | - | - |
| #64322 | 2.3.3 → 3.0.0 | 3037 | #64332 | none | - | - | - |
| #64383 | 2.3.3 → 3.0.0 | 3037 | #64386 | none | - | - | - |
| #64655 | 2.3.3 → 3.0.0 | 3037 | #64631 | #62658 rejected | - | - | - |
| #64834 | 2.3.3 → 3.0.0 | 3037 | #64880, #66246, #66254 | none | - | - | - |
| #65112 | 2.3.3 → 3.0.0 | 3037 | #65113 | none | - | - | - |
| #65150 | 2.3.3 → 3.0.0 | 3037 | #65170 | none | - | - | - |
| #65837 | 2.3.3 → 3.0.0 | 3037 | #65840 | none | - | - | - |
| #66639 | 2.3.3 → 3.0.0 | 3037 | #66655, #66790 | #58668 | - | 466 | 18 |
| #66893 | 2.3.3 → 3.0.0 | 3037 | #68090 | none | - | - | - |
| #67375 | 2.3.3 → 3.0.0 | 3037 | #67725 | #58250 | #58250 | 1141 | 36 |
| #71567 | 3.0.6 → 3.1.0 | 2189 | - | none | - | - | - |
| #71743 | 2.3.3 → 3.0.0 | 3037 | #71744 | #61773 | - | 33 | 2 |

Rank = position of the culprit commit among the candidate commits (1 = first). Issue-comment PRs are shown, not counted.
Verdicts on named PRs (frozen in `eval/culprit-truth.json`, the fixing PR's sentence is in `results.json`): #64655 → #62658 rejected: the fixing PR links #62658 as the discussion of an example it does not fix, not as the change that broke it; #66639 → #58668 named: the fixing PR says GH-58668 deleted the sep=None branch in _clean_options, so sep=None reached the C parser; #67375 → #58250 named: the fixing PR says the three wrong names in the warning are all from #58250, shipped in 3.0.0; #71743 → #61773 named: the fixing PR says the NaT-zeroing step added in #61773 wrote into the caller's data.
SIE calls: 93 (0 failed), credits 8209.
