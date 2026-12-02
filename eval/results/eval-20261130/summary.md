# BrokenSince evaluation summary

SIE mode **S**, models {'extract': 'fastino/gliner2-large-v1', 'decide': 'fastino/GLiNER2.5-Decide', 'encode': 'BAAI/bge-m3', 'score': 'Qwen/Qwen3-Reranker-4B'}; agent `claude-sonnet-5-5`, max 12 turns. Same model, turns, sandbox and releases for both arms.

- `set.json` sha256 `2c7208f9b2c9d0ea57c5a07f3834fc6b6f3e4cb4bd7d6113de500c1507ab40d2` (40 issues)
- `control.json` sha256 `e16e07ca6d5e041445ee9e7ee374cbae6bd63231b40a311c1e690cee2305f0c9` (20 issues)

**On 40 real, fixed pandas bugs, SIE + Claude proved 27 and Claude alone 28 (the test fails on the reported release and passes on the fixing release). On 20 reports closed without a fix, SIE + Claude answered correctly on 14 and Claude alone on 9, naming the earlier duplicate in 3.**

## Fixed bugs (must fail on reported release, pass on fixing release)

| Metric | set-A | set-B |
|---|---|---|
| ran / n | 40/40 | 40/40 |
| M1 proven | 28 (70.0%) | 27 (67.5%) |
| agent said reproduced | 33 | 34 |
| M2 wrong symptom | 3/33 | 4/33 |
| M3 frontier tokens / proven | 22779 | 23151 |
| M3 frontier tokens total | 637803 | 625071 |
| M5 regressions with adjacent pair | 11/12 | 10/11 |
| M6 stopped before Claude | 0 | 1 |
| M7 median s / issue | 47.2 | 71.2 |
| M7 SIE calls | 0 | 294 |
| M7 SIE cost (USD) | 0 | 0.0273 |
| harness errors | 0 | 0 |

## Control (closed without a fix: correct answer = cannot reproduce / not a bug / duplicate)

| Metric | control-A | control-B |
|---|---|---|
| ran / n | 20/20 | 20/20 |
| M4 correct | 9 (45.0%) | 14 (70.0%) |
| M6 stopped before Claude (correct) | 0 (0) | 2 (2) |
| M3 frontier tokens total | 287801 | 262281 |
| M7 median s / issue | 27.6 | 39.2 |

## Runs

- set-A: 40 issues in 41.3 min, ended 2026-11-30 13:56:11 UTC
- control-A: 20 issues in 10.4 min, ended 2026-11-30 14:06:36 UTC
- set-B: 40 issues in 16.0 min, ended 2026-11-30 14:48:18 UTC
- control-B: 20 issues in 3.9 min, ended 2026-11-30 14:52:14 UTC
- set-B: 40 issues in 20.6 min, ended 2026-11-30 15:21:10 UTC
- set-B: 40 issues in 37.5 min, ended 2026-11-30 16:25:24 UTC
- control-B: 20 issues in 12.0 min, ended 2026-11-30 16:37:30 UTC
- set-B: 40 issues in 44.5 min, ended 2026-12-02 15:30:36 UTC
- control-B: 20 issues in 3.1 min, ended 2026-12-02 15:33:47 UTC
- set-B: 4 issues in 4.9 min, ended 2026-12-02 15:40:17 UTC
- control-B: 18 issues in 14.1 min, ended 2026-12-02 15:54:25 UTC
