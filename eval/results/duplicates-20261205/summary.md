# Duplicate search on its own (no Claude call)

Set: `eval/duplicates.json` (sha256 `a1bed60a52a9…`): 89 pandas issues a maintainer marked "Duplicate of #N". An issue is scored on an index only if its earlier issue is in that index. Only issues created before the query issue are candidates. SIE mode S: Encode `BAAI/bge-m3`, Score `Qwen/Qwen3-Reranker-4B` over the top 10 by cosine.

## Product index: 1195 issues, 2025-07-01 to 2026-11-30, n = 11

| Arm | recall@1 | recall@3 |
|---|---|---|
| BM25 (lexical, no SIE) | 0.273 (3/11) | 0.636 (7/11) |
| SIE Encode (cosine) | 0.455 (5/11) | 0.818 (9/11) |
| SIE Encode + SIE Score (rerank) | 0.455 (5/11) | 0.727 (8/11) |

## Wide index (measurement only, D21): 6961 issues, 2022-01-01 to 2026-11-30, n = 66

| Arm | recall@1 | recall@3 |
|---|---|---|
| BM25 (lexical, no SIE) | 0.182 (12/66) | 0.348 (23/66) |
| SIE Encode (cosine) | 0.303 (20/66) | 0.424 (28/66) |
| SIE Encode + SIE Score (rerank) | 0.424 (28/66) | 0.561 (37/66) |

SIE calls in this run: 263 (0 failed); usage {"input_tokens": 84835255, "credits_charged": 322673}.
