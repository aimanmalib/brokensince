# Where is the bug? File ranking on its own (no Claude call)

Set: `eval/locate-20261206.json` (sha256 `375800bcaa6a…`), n = 95. Ground truth = the non-test `.py` files under `pandas/` changed by the merged pull request GitHub links as closing the issue. Candidates = every function and class in the pandas wheel of the reported release. A hit at k = a ground-truth file ranked within the top k. SIE mode S: Encode `BAAI/bge-m3`, Score `Qwen/Qwen3-Reranker-4B` over the top 10 files by Encode.

| Arm | file in top 1 | file in top 3 | file in top 5 |
|---|---|---|---|
| BM25 (lexical, no SIE) | 21/95 | 36/95 | 41/95 |
| SIE Encode (cosine) | 29/95 | 52/95 | 59/95 |
| SIE Encode + SIE Score (rerank of the top files) | 50/95 | 70/95 | 72/95 |

SIE calls in this run: 343 (0 failed); usage {"input_tokens": 23561621, "credits_charged": 93215}. Paired test: `paired.md`.
