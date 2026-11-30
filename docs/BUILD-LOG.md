# BUILD-LOG — BrokenSince

Measured facts only; each line says how it was measured.

## H1 — 30 Nov 2026

- `brokensince smoke` (mode L, CPU container `sie-server:v0.11.3-cpu-default`, `--cpus=2 --memory=10g`): GREEN.
  extract `knowledgator/gliformer-base-v1` 87.5 s (first call, includes download + load) → `{'reported version': '3.1.0',
  'error type': 'ValueError'}`; decide `convaiinnovations/laya` 54.6 s (first call) → kind=bug p=0.96, is_regression=yes p=0.83;
  encode MiniLM 10.3 s → 384 dims; score ms-marco 10.2 s. Sandbox: version test fails on 3.1.0, passes on 3.1.1 (8.1 s / 7.1 s).
- Free disk on `/` moved 29 → 21 → 23 GB during the session while this project added ~1.1 GB image + < 0.1 GB steady-state weights
  (the SIE container keeps only the last model in its HF cache; measured with `du` on the bind mount). Other host workloads cause the
  swings; the R5 22 GB stop rule is checked before each long run.

## H2 — 30 Nov 2026

- Gate met: `brokensince triage 63993 --arm B --fixed-in 3.0.1` (dev-set regression). SIE record + decide → Claude
  (`claude-sonnet-5-5`, 3 turns, 10 863 input / 1 093 output tokens) wrote a 6-line `tm.assert_frame_equal` test; harness
  re-ran it: 3.0.0 `gagal_sepadan` (AssertionError), 3.0.1 `lulus`; bisect → broken since 3.0.0, 2.3.3 passes, adjacent pair
  confirmed twice. 124.7 s end to end. Action log: `run_test` allowed, `write_report`, `bisect_releases`.
- Three dev issues, arm B, harness proof (fails on reported with matching symptom, passes on fixing release):
  63993 (10.9k in / 1.1k out tokens, 3 turns), 64188 (10.1k / 1.1k, 4 turns, 68.7 s), 61204 (13.1k / 1.1k, 3 turns, 73.8 s).
  Arm A on 63993: also proven, 14.1k / 1.1k tokens, 34.1 s. Single issues, not a metric.
- Duplicate search (SIE Encode MiniLM over 1 195 pandas issues created since 1 Jul 2025, cosine top 10 → SIE Score rerank):
  control issues labelled "Duplicate Report" 64047 → #63993 rank 1 (cosine 0.875); 64129 → #63876 rank 1 (cosine 0.811).
  Corpus fetch 149 s, index build 135 s on CPU.
- 64047 (control, duplicate) arm B: the agent reproduced it on 3.0.0 and named #63993 as the same bug in its explanation.

## H3 — 30 Nov 2026

- `brokensince eval --set dev --arm A --out dev-20261130`: 15/15 run in 13.2 min; harness proof 11/15 (73.3 %), agent claimed
  "reproduced" 14, wrong symptom 0/14, 21 082 frontier tokens per proven repro, regressions dated to an adjacent pair 2/2, median
  43.3 s/issue (`eval/results/dev-20261130/summary.md`).
- The four not proven, read from the result files: 62051, 66518, 66552 — the test fails on the reported release with the reported
  symptom but also fails on the fixing release (the fix chose a different correct behaviour than the agent asserted; 66518 now
  raises TypeError). 67066 — agent answered cannot_reproduce: the bug is 32-bit only (no platform label on the issue, so the
  dataset filter kept it). No prompt change made for these.
- R5 guard measured: `brokensince sie up` refused at 20.0 GB free; arm B waits. SIE fail-fast: guard with the container down
  went from > 100 s (client retries) to 0.6 s.
- MCP stdio server checked with a real MCP client: 10 tools listed; `guard_check` on `shutil.rmtree(~)` → blocked; `post_comment`
  → not sent.
