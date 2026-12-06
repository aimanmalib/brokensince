# Duplicate search, paired by issue (exact McNemar, two-sided)

From `results.json` in this folder (set `eval/duplicates.json`, sha256 `a1bed60a52a9…`); no new SIE call. A hit at k = the issue the maintainer named is ranked within the top k. Only the issues where exactly one arm hit decide the test.

## Product index: 1195 issues, 2025-07-01 to 2026-11-30, n = 11

| Arm | against | k | arm hits | against hits | only arm | only against | exact McNemar p |
|---|---|---|---|---|---|---|---|
| SIE Encode + SIE Score (rerank) | BM25 (lexical, no SIE) | 1 | 5/11 | 3/11 | 2 | 0 | 0.5000 |
| SIE Encode + SIE Score (rerank) | BM25 (lexical, no SIE) | 3 | 8/11 | 7/11 | 3 | 2 | 1.0000 |
| SIE Encode (cosine) | BM25 (lexical, no SIE) | 1 | 5/11 | 3/11 | 2 | 0 | 0.5000 |
| SIE Encode (cosine) | BM25 (lexical, no SIE) | 3 | 9/11 | 7/11 | 3 | 1 | 0.6250 |
| SIE Encode + SIE Score (rerank) | SIE Encode (cosine) | 1 | 5/11 | 5/11 | 2 | 2 | 1.0000 |
| SIE Encode + SIE Score (rerank) | SIE Encode (cosine) | 3 | 8/11 | 9/11 | 1 | 2 | 1.0000 |

## Wide index (measurement only, D21): 6961 issues, 2022-01-01 to 2026-11-30, n = 66

| Arm | against | k | arm hits | against hits | only arm | only against | exact McNemar p |
|---|---|---|---|---|---|---|---|
| SIE Encode + SIE Score (rerank) | BM25 (lexical, no SIE) | 1 | 28/66 | 12/66 | 18 | 2 | 0.0004 |
| SIE Encode + SIE Score (rerank) | BM25 (lexical, no SIE) | 3 | 37/66 | 23/66 | 18 | 4 | 0.0043 |
| SIE Encode (cosine) | BM25 (lexical, no SIE) | 1 | 20/66 | 12/66 | 10 | 2 | 0.0386 |
| SIE Encode (cosine) | BM25 (lexical, no SIE) | 3 | 28/66 | 23/66 | 7 | 2 | 0.1797 |
| SIE Encode + SIE Score (rerank) | SIE Encode (cosine) | 1 | 28/66 | 20/66 | 12 | 4 | 0.0768 |
| SIE Encode + SIE Score (rerank) | SIE Encode (cosine) | 3 | 37/66 | 28/66 | 11 | 2 | 0.0225 |
