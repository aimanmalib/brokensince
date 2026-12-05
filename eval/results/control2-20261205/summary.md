# BrokenSince evaluation summary

SIE mode **S**, models {'extract': 'fastino/gliner2-large-v1', 'decide': 'fastino/GLiNER2.5-Decide', 'encode': 'BAAI/bge-m3', 'score': 'Qwen/Qwen3-Reranker-4B'}; agent `claude-sonnet-5-5`, max 12 turns. Same model, turns, sandbox and releases for both arms.

- `control2.json` sha256 `21e234f23e430aac9c6448e0cdaf5931741735b41234febb06fc4a7ab8ec3c71` (40 issues)

## Control (closed without a fix: correct answer = cannot reproduce / not a bug / duplicate)

| Metric | control2-A | control2-B |
|---|---|---|
| ran / n | 40/40 | 40/40 |
| M4 correct | 23 (57.5%) | 26 (65.0%) |
| M6 stopped before Claude (correct) | 0 (0) | 7 (7) |
| M3 frontier tokens total | 505824 | 409498 |
| M7 median s / issue | 30.9 | 37.6 |

## Runs

- control2-B: 40 issues in 28.7 min, ended 2026-12-05 11:05:25 UTC
- control2-A: 40 issues in 19.3 min, ended 2026-12-05 11:24:46 UTC
