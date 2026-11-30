# BrokenSince evaluation summary

SIE mode **S**, models {'extract': 'fastino/gliner2-large-v1', 'decide': 'fastino/GLiNER2.5-Decide', 'encode': 'BAAI/bge-m3', 'score': 'Qwen/Qwen3-Reranker-4B'}; agent `claude-sonnet-5-5`, max 12 turns. Same model, turns, sandbox and releases for both arms.

- `set.json` sha256 `2c7208f9b2c9d0ea57c5a07f3834fc6b6f3e4cb4bd7d6113de500c1507ab40d2` (40 issues)
- `control.json` sha256 `e16e07ca6d5e041445ee9e7ee374cbae6bd63231b40a311c1e690cee2305f0c9` (20 issues)

**Reproduced 8/40 real pandas bugs, proven on the release that broke and the release that fixed them; with SIE 8/40 vs 28/40 without, using 48% more frontier tokens per reproduction.**

## Fixed bugs (must fail on reported release, pass on fixing release)

| Metric | set-A | set-B |
|---|---|---|
| ran / n | 40/40 | 40/40 |
| M1 proven | 28 (70.0%) | 8 (20.0%) |
| agent said reproduced | 33 | 12 |
| M2 wrong symptom | 3/33 | 4/12 |
| M3 frontier tokens / proven | 22779 | 33650 |
| M3 frontier tokens total | 637803 | 269197 |
| M5 regressions with adjacent pair | 11/12 | 4/4 |
| M6 stopped before Claude | 0 | 3 |
| M7 median s / issue | 47.2 | 54.3 |
| M7 SIE calls | 0 | 146 |
| M7 SIE cost (USD) | 0 | 0.0112 |
| harness errors | 0 | 22 |

## Control (closed without a fix: correct answer = cannot reproduce / not a bug / duplicate)

| Metric | control-A | control-B |
|---|---|---|
| ran / n | 20/20 | 20/20 |
| M4 correct | 9 (45.0%) | 7 (35.0%) |
| M6 stopped before Claude (correct) | 0 (0) | 1 (1) |
| M3 frontier tokens total | 287801 | 81452 |
| M7 median s / issue | 27.6 | 30.0 |

## Runs

- set-A: 40 issues in 41.3 min, ended 2026-11-30 13:56:11 UTC
- control-A: 20 issues in 10.4 min, ended 2026-11-30 14:06:36 UTC
- set-B: 40 issues in 16.0 min, ended 2026-11-30 14:48:18 UTC
- control-B: 20 issues in 3.9 min, ended 2026-11-30 14:52:14 UTC
