# BrokenSince evaluation summary

SIE mode **L**, models {'extract': 'knowledgator/gliformer-base-v1', 'decide': 'convaiinnovations/laya', 'encode': 'sentence-transformers/all-MiniLM-L6-v2', 'score': 'cross-encoder/ms-marco-MiniLM-L-6-v2'}; agent `claude-sonnet-5-5`, max 12 turns. Same model, turns, sandbox and releases for both arms.

- `set.json` sha256 `2c7208f9b2c9d0ea57c5a07f3834fc6b6f3e4cb4bd7d6113de500c1507ab40d2` (40 issues)
- `control.json` sha256 `e16e07ca6d5e041445ee9e7ee374cbae6bd63231b40a311c1e690cee2305f0c9` (20 issues)

## Fixed bugs (must fail on reported release, pass on fixing release)

| Metric | set-A |
|---|---|
| ran / n | 40/40 |
| M1 proven | 28 (70.0%) |
| agent said reproduced | 33 |
| M2 wrong symptom | 3/33 |
| M3 frontier tokens / proven | 22779 |
| M3 frontier tokens total | 637803 |
| M5 regressions with adjacent pair | 11/12 |
| M6 stopped before Claude | 0 |
| M7 median s / issue | 47.2 |
| M7 SIE calls | 0 |
| harness errors | 0 |

## Control (closed without a fix: correct answer = cannot reproduce / not a bug / duplicate)

| Metric | control-A |
|---|---|
| ran / n | 20/20 |
| M4 correct | 9 (45.0%) |
| M6 stopped before Claude (correct) | 0 (0) |
| M3 frontier tokens total | 287801 |
| M7 median s / issue | 27.6 |

## Runs

- set-A: 40 issues in 41.3 min, ended 2026-11-30 13:56:11 UTC
- control-A: 20 issues in 10.4 min, ended 2026-11-30 14:06:36 UTC
