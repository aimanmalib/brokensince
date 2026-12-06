# BrokenSince evaluation summary

SIE mode **S**, models {'extract': 'fastino/gliner2-large-v1', 'decide': 'fastino/GLiNER2.5-Decide', 'encode': 'BAAI/bge-m3', 'score': 'Qwen/Qwen3-Reranker-4B'}; agent `claude-sonnet-5-5`, max 12 turns. Same model, turns, sandbox and releases for both arms.

- `set.json` sha256 `2c7208f9b2c9d0ea57c5a07f3834fc6b6f3e4cb4bd7d6113de500c1507ab40d2` (40 issues)
- `control.json` sha256 `e16e07ca6d5e041445ee9e7ee374cbae6bd63231b40a311c1e690cee2305f0c9` (20 issues)

**On 40 real, fixed pandas bugs, SIE + Claude proved 27 and Claude alone 28 (the test fails on the reported release and passes on the fixing release). On 20 reports closed without a fix, SIE + Claude answered correctly on 12 and Claude alone on 9, naming the earlier duplicate in 3.**

## Fixed bugs (must fail on reported release, pass on fixing release)

| Metric | set-A | set-B |
|---|---|---|
| ran / n | 40/40 | 40/40 |
| M1 proven | 28 (70.0%) | 27 (67.5%) |
| agent said reproduced | 34 | 34 |
| M2 wrong symptom | 3/34 | 4/33 |
| M3 frontier tokens / proven | 23189 | 23677 |
| M3 frontier tokens total | 649294 | 639275 |
| M5 regressions with adjacent pair | 11/12 | 10/11 |
| M6 stopped before Claude | 0 | 1 |
| M7 median s / issue | 60.4 | 56.6 |
| M7 SIE calls | 0 | 389 |
| M7 SIE cost (USD) | 0 | 0.032 |
| harness errors | 0 | 0 |

## Control (closed without a fix: correct answer = cannot reproduce / not a bug / duplicate)

| Metric | control-A | control-B |
|---|---|---|
| ran / n | 20/20 | 20/20 |
| M4 correct | 9 (45.0%) | 12 (60.0%) |
| M6 stopped before Claude (correct) | 0 (0) | 2 (2) |
| M3 frontier tokens total | 289649 | 281413 |
| M7 median s / issue | 29.9 | 34.8 |

## Record fields by source (arm B)

Regex reads the show_versions dump and the traceback; SIE Extract fills what regex cannot parse.

| Arm | fields from regex | fields from sie | issues with a SIE field |
|---|---|---|---|
| control-B | 43 | 14 | 10/20 |
| set-B | 160 | 33 | 22/40 |
| total | 203 | 47 | 32/60 |

## Runs

- set-B: 40 issues in 40.5 min, ended 2026-12-04 22:25:59 UTC
- control-B: 20 issues in 13.1 min, ended 2026-12-04 22:39:06 UTC
- set-A: 40 issues in 40.6 min, ended 2026-12-04 23:19:42 UTC
- control-A: 20 issues in 11.2 min, ended 2026-12-04 23:30:54 UTC
