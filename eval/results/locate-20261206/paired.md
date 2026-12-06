# Where is the bug? Paired by issue (exact McNemar, two-sided)

From `results.json` in this folder (set `eval/locate-20261206.json`), n = 95. Only the issues where exactly one arm ranked a ground-truth file within the top k decide the test.

| Arm | against | k | arm hits | against hits | only arm | only against | exact McNemar p |
|---|---|---|---|---|---|---|---|
| SIE Encode + SIE Score (rerank of the top files) | BM25 (lexical, no SIE) | 1 | 50/95 | 21/95 | 33 | 4 | < 0.0001 |
| SIE Encode + SIE Score (rerank of the top files) | BM25 (lexical, no SIE) | 3 | 70/95 | 36/95 | 38 | 4 | < 0.0001 |
| SIE Encode + SIE Score (rerank of the top files) | BM25 (lexical, no SIE) | 5 | 72/95 | 41/95 | 35 | 4 | < 0.0001 |
| SIE Encode (cosine) | BM25 (lexical, no SIE) | 1 | 29/95 | 21/95 | 17 | 9 | 0.1686 |
| SIE Encode (cosine) | BM25 (lexical, no SIE) | 3 | 52/95 | 36/95 | 27 | 11 | 0.0139 |
| SIE Encode (cosine) | BM25 (lexical, no SIE) | 5 | 59/95 | 41/95 | 29 | 11 | 0.0064 |
| SIE Encode + SIE Score (rerank of the top files) | SIE Encode (cosine) | 1 | 50/95 | 29/95 | 26 | 5 | 0.0002 |
| SIE Encode + SIE Score (rerank of the top files) | SIE Encode (cosine) | 3 | 70/95 | 52/95 | 19 | 1 | < 0.0001 |
| SIE Encode + SIE Score (rerank of the top files) | SIE Encode (cosine) | 5 | 72/95 | 59/95 | 16 | 3 | 0.0044 |
