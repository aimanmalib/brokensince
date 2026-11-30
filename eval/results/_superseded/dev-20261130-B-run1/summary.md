# BrokenSince evaluation summary

SIE mode **S**, models {'extract': 'fastino/gliner2-large-v1', 'decide': 'fastino/GLiNER2.5-Decide', 'encode': 'BAAI/bge-m3', 'score': 'Qwen/Qwen3-Reranker-4B'}; agent `claude-sonnet-5-5`, max 12 turns. Same model, turns, sandbox and releases for both arms.

- `dev.json` sha256 `ce588cb0cb3b087d6ece2f57d951650dc240a3c8023248a69b071afc44652e73` (15 issues)

## Fixed bugs (must fail on reported release, pass on fixing release)

| Metric | dev-A | dev-B |
|---|---|---|
| ran / n | 15/15 | 15/15 |
| M1 proven | 11 (73.3%) | 4 (26.7%) |
| agent said reproduced | 14 | 4 |
| M2 wrong symptom | 0/14 | 0/4 |
| M3 frontier tokens / proven | 21082 | 13449 |
| M3 frontier tokens total | 231903 | 53796 |
| M5 regressions with adjacent pair | 2/2 | 2/2 |
| M6 stopped before Claude | 0 | 0 |
| M7 median s / issue | 43.3 | 79.8 |
| M7 SIE calls | 0 | 39 |
| M7 SIE cost (USD) | 0 | 0.0033 |
| harness errors | 0 | 11 |

## Runs

- dev-A: 15 issues in 13.2 min, ended 2026-11-30 13:14:34 UTC
- dev-B: 15 issues in 5.3 min, ended 2026-11-30 14:32:18 UTC
