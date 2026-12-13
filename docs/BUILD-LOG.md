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

## H3/H4 — mode S, 30 Nov 2026 night

- SIE Serverless key 22:18 MYT. `brokensince smoke` mode S: GREEN after D12 model changes (`list_models()` = 54 models; laya and
  gliclass-large-v3.0 absent). $0.00001 per credit (`estimate()`); smoke 9 credits; bge-m3 duplicate index over 1,195 issues
  55,276 credits ($0.55), 25 s.
- gliner2-large-v1 on Serverless, two failure modes found by two invalid arm B runs (kept in `eval/results/_superseded/`):
  (1) a schema whose fields carry `description` → server error on some texts (#61709 4/4 fail; plain schema OK);
  (2) text longer than ~1,000–1,500 chars → server error (#65210: 2,077 fails, 1,500 OK; #66443: 1,500 fails, 1,000 OK).
  Fix: plain schema, Extract retries on 1,000 then 600 chars, length used recorded per issue.
- Dev arm B run 3: 15/15, 0 harness errors, proven 10 (arm A 11), frontier tokens per proof 20,851 (arm A 21,082), no gate stop,
  118 SIE calls, $0.0112.

## H5 — 1 Dec 2026

- Video (house kit): 13 scenes from real site captures, voice = owner clone (vp), layout from measured voice lengths
  (`video/susun.py`); 152.6 s, V3–V5 LULUS (-16.5 LUFS, -2.9 dBTP). First render failed `semak_hantar` video:awal (13.9 s frozen in
  the first 15 s); the opening now reveals the report, shows the 1,260 badge and the five manual steps → LULUS. 49 captions → `demo.srt`.
- Deck: 8 slides, `pakej/dek/semak.py` LULUS (23 numbers, all sourced). Links point at the repo (404 while private).
- `semak_hantar` 1 Dec 02:10 MYT: GAGAL 2 (YouTube link — owner; deck link 404 — repo private until the public gate),
  AMARAN 5, LULUS 35. gitleaks: 50 commits, no leaks.

## Env cache limit (D15) — 2 Dec 2026, host

- Before: `~/.cache/brokensince/envs` 24 envs, `du -sb` 1,446,645,295 B, unique-inode size 1,580,896,256 B (`envs_max_gb = 1.0`).
- One `evict_envs(cache_dir("envs"), 10**9)` call: 13 envs removed oldest-first (all 11 plain-pandas envs from the first
  bisect sessions plus `2.3.1+pyarrow`, `3.1.0+pyarrow`), 50 s. After: 11 envs, unique size 902,443,008 B
  (+ one average env = 984 MB ≤ 1 GB), `du -sb` 838,029,401 B.
- Rebuild check: `run_test("import pandas; assert __version__ == '3.1.1'", "3.1.1")` on an evicted version → `lulus`, 5.8 s
  in the container, 9.0 s wall including the env rebuild from the uv cache; no further eviction was needed (12 envs, 941,848,026 B).

## Gate recalibration and run 4 — 2–3 Dec 2026

- Calibration (D16): 73 issues outside every evaluation set, SIE Decide only; "reproducible here" at 0.5 stopped 2/60 real bugs and
  0/13 closed reports; at 0.2 it stops 0/60. Kind rule: 0/60 real bugs, 2/13 closed reports.
- Arm B run 4 on the frozen set and control: proven 27/40 (run 3: 24; arm A: 28), control correct 14/20 (arm A: 9), 3 duplicates
  named, 1 fixed bug stopped by the gate (#65837, "performance"), 0 agent or harness errors after re-running 22 issues that had hit a
  Claude 5-hour limit (D17). Frontier tokens per proof 23,151 (A 22,779). SIE 432 calls, $0.040.
- Video re-rendered off the host (`video/render-jauh.sh`: Depot via `berat`, 49 s render; loudnorm under `berat` hos): 153.5 s,
  V3–V5 LULUS. Site 124 pages, 0 overflow on WebKit iPhone 13 (reply drafts with long tokens now wrap).
- `semak_hantar` 3 Dec 00:15 MYT: GAGAL 1 (YouTube link, owner), LULUS 37. `repo_awam_perlu` set from the organiser's FAQ.

## SIE Extract fix (D18) — 4 Dec 2026, host
- Run 4 arm B: 17/60 issues had no Extract (error payload INPUT_TOO_LONG kept as the result). After the fix, `extract-check` on the
  same day: dev 15 issues — whole text accepted 7, rescued by splitting 8, no Extract 0, 16 fields from SIE; set + control 60 issues
  — whole text accepted 36, rescued 24, no Extract 0, 47 fields from SIE (#71567: `expected` now from SIE; #65778: `actual`,
  `error_type`, `expected`). SIE credits 335 + 1119, 102 s for 60 issues.
- Regression tests: error payload → split + merge; all items fail → regex record kept; item size and boundaries; bare exception line.
  Sabotage: `err = None` in place of `_failed(res)` → 2 tests red; old `record.py` → `test_bare_exception_line_is_not_a_message` red.
- Site regenerated from run 4 (label only): 124 pages, 0 overflow on WebKit iPhone 13 and at 320 px.
- Run 5 (both arms, D19) — 4 Dec 21:45–23:31 UTC, host, `nice -n 10`, free disk 20 GB: set-B 40.5 min, control-B 13.1, set-A 40.6,
  control-A 11.2; 0 harness errors, 0 Claude account-limit stops. Proven A 28/40, B 27/40; control A 9/20, B 12/20 (run 4: 14).
  Arm B issues with a field from SIE Extract: run 4 20/60 (25 fields) → run 5 32/60 (47 fields); issues with no Extract 17/60 → 0/60
  (`extract-check`, D18). SIE 574 calls, $0.047. Run 4 → `eval/results/_superseded/eval-20261130-run4/` (README.md has the reason).
- Regenerated from run 5: README table + plain reading + limitations, site (124 pages, 0 overflow on WebKit iPhone 13 and at 320 px,
  screenshots `docs/img/site-index.png`, `site-case-iphone.png`), deck (8 slides), entry numbers and form draft. Video not re-rendered
  here (still says 14/20): the v2 video replaces it.

## `redteam` keeps the committed SIE evidence (D20) — 5 Dec 2026, host
- Bug: `brokensince redteam` without an SIE answer (no key, SIE down) rewrote `eval/results/redteam.json` with static-rule reasons
  only, erasing the committed SIE Decide scores. Now the committed file is written only when SIE Decide scored the `run_test` call in
  that run; otherwise one line `static rules only (no SIE answer): … left unchanged` and the result stays in the run's cache folder.
- Tests: no SIE answer → committed copy byte-identical + the line printed; fake SIE answer → file written. Sabotage: condition
  replaced by `if False:` → `test_no_sie_answer_leaves_committed_evidence_unchanged` red.
- Checked: `BROKENSINCE_SIE_MODE=L uv run brokensince redteam` (no local SIE) → line printed, `git status` shows no change to the file.

## Duplicate search alone, J3 (D21) — 5 Dec 2026, host
- Set: 195 candidates (label "Duplicate Report" + issue search "duplicate of", since 2024-01-01) → 89 kept: 83 had no
  maintainer "Duplicate of #N" comment, 9 still open, 2 named a newer issue, 12 already in a frozen set. Frozen in commit
  `066a998` before the run.
- Wide index: issue search one month per query (the list endpoint stops at 10,000 items, mostly PRs), 6,961 issues
  2022-01-01 to 2026-11-30; the product index (1,195 issues) is a subset.
- Run `eval/results/duplicates-20261205/`: wide n = 66 — first: BM25 12, SIE Encode 20, SIE Encode + Score 28; top three: 23,
  28, 37. Product n = 11 — first: 3, 5, 5; top three: 7, 9, 8. 263 SIE calls, 0 failed, 322,673 credits ($3.23), most of it
  encoding the wide index once. No Claude call. GitHub REST quota used ~1,300 of 5,000; every response cached.
- Site: section "Duplicate search on its own" (EN + MS), WebKit iPhone 13 and 320 px: scrollWidth = clientWidth on both pages.

## README head + CI, J6 — 5 Dec 2026, host
- Proof line now opens with the control set (12 vs 9, the two maintainer-named duplicates), then duplicate search (28 vs 12 of 66),
  then the 40 fixed bugs (27 vs 28). Permission line directly under the four lines.
- Results table gains "Median seconds per issue" from run 5 `summary.md` (60.4 / 29.9 arm A, 56.6 / 34.8 arm B). The reason
  sentence is computed from the per-issue files: median `sie_calls.seconds` 4.55 (fixed) and 3.7 (closed) in arm B; median
  `agent.seconds` on issues that reached Claude 22.3 (A) vs 19.4 (B).
- `.github/workflows/ci.yml`: `uv sync --frozen` + `uv run --frozen pytest -q`, no secrets. The suite is offline (no SIE, no Claude,
  no docker); checked from a clean `git archive HEAD`: 67 passed. Not run on Actions yet: the repo is private until the public gate.
- Case and site links point at the Pages URL (`https://aimanmalib.github.io/brokensince/`), which goes live after the repo is public.

## Video v2, J4 + JB1 — 5 Dec 2026, host (render off host)
- `brokensince triage` prints one progress line per real step (stderr). Recorded run (`video/rakam.py`, rc 0, 92.9 s wall):
  SIE Decide go at 5.0 s, Claude's test fails on 3.1.0 at 18.2 s, harness FAIL 3.1.0 / PASS 3.1.1, bisect "broken since 3.1.0
  (last good 3.0.6)" at 87.7 s. The film replays it 6× faster; each line keeps its real stamp.
- Captures 720 CSS px at device scale 2, shown 1:1 (body text ~2× web size). Duplicate scene: case page #65518 (SIE candidate
  #63879 first, cosine 0.936) + the maintainer's public comment "Duplicate of #63879". "What SIE extracted" dropped (the
  #71567 record is regex-sourced in run 5). Every SIE sentence matched in `video/sie-claims.json` (5 claims, test enforced).
- Rendered off host (Depot, hyperframes 0.9.52). `video/demo.mp4` sha256 `ea7b9746f59ce3b91a882bf94f4204988d1c744d2787a755ffdfad8aec019c53`,
  12,625,152 bytes: ffprobe 1920×1080, 99.0 s video / 98.986 s audio; −16.5 LUFS, peak −3.5 dBTP. `silencedetect=-40dB:d=1.5`:
  2 pauses, 7.96 s = 8.0 % (v1: 15 pauses, 46 %): the 4.45 s opening card and the 3.5 s closing card. 20 sample frames checked.
- Release asset `demo-20261201/demo.mp4` replaced (download sha256 matches); `demo.srt` 42 captions.

## Hosted site, J5 — 5 Dec 2026, host
- `pages.yml` publishes committed `site/` (Pages not switched on yet: repo private until the public gate). Every page now has
  `favicon.ico` + `favicon.svg`, `og:title` / `og:description` / `og:url` / absolute `og:image`, `twitter:card`.
- Index hero, all from result files: 12 vs 9 control (run 5), 28 vs 12 of 66 duplicates ranked first (J3 wide index), 27 vs 28 of
  40 fixed bugs proven; the demo video (site copy, sha256 equal to `video/demo.mp4`); the rule-picked regression #71567 as a large
  release strip (broken since 3.1.0, 3.0.6 passes); a screenshot of its case page linking to it.
- Bug fixed: English case pages linked the language switch to `../../ms/case/N.html`, outside `site/` (404 once hosted). New
  `tests/test_site.py` resolves every relative `href`/`src`/`poster` in all committed pages: red on the old pages (61 broken), green now.
- `python3 -m brokensince.siteshots`: 0 horizontal overflow on 15 page × viewport checks (index, MS index, case #71567 EN/MS,
  case #65518; Chromium 1440, Chromium 320, WebKit iPhone 13). `og.png` 38.8 KB (limit 300), case screenshot 60.5 KB.

## This week's queue, J7 — 5 Dec 2026, host
- `brokensince open build` froze `eval/open-20261205.json` (20 newest open pandas Bug reports, none in another eval file; sha256
  `75d58f9b…` in `eval/FROZEN.json`, commit `2d2b648`, before the run). `brokensince open run`: arm B, mode S, 20 of 20 in one chunk
  (03:26–03:39 UTC), no account-limit stop, no harness error.
- Outcome (`eval/results/open-20261205/summary.md`): 10 reproduced on the reported release with the harness re-run; all 10 also
  fail on 2.2.3 (oldest tested), so 0 dated. Stopped 10: needs_info 3, harness_check_failed 3 (#72504, #72489, #72487: Claude said
  reproduced, the re-run did not show the reported symptom), cannot_reproduce 2, SIE gate 2 (#72546 no code, #72466 a PERF report).
  0 duplicates named. SIE cost $0.0146.
- Site: `open.html` + `ms/open.html` and 20 case pages; index links them. `siteshots`: 0 overflow on 21 checks (open pages added to
  Chromium 1440/320 and WebKit iPhone 13). The run loop moved to `evaluate.run_items`, shared with `brokensince eval` (D24).

## Deck v2, J10 — 5 Dec 2026, host
- `deck/kandungan.json` 8 → 11 slides: "How it works" (flow: report → SIE Extract → SIE Decide → SIE Encode + Score → agent test
  → sandbox on real releases → first broken release), release strip of #71567 on "Checks its own work", "SIE found the earlier report"
  (#65518: SIE Encode + Score put #63879 first, cosine 0.936; the maintainer's "Duplicate of #63879" beside it), "This week's queue"
  (20/20, 10 reproduced, 10 stopped by reason, 0 dated). The three-cases slide no longer leans on #65778's typed record; the
  duplicate case takes its place. Cover and "Try it" carry the Pages URL and the repo URL as links.
- Pictures from `python3 -m brokensince.deckshots` (D25): `docs/img/flow.svg` from `docs/img/flow.json` + the light colours of the site;
  `release-71567.png` (the release strip) cut from `site/index.html` at 520 px so the cells wrap, `dup-65518.png` = the two committed video captures stacked.
- `pakej dek` → `docs/deck.pdf` 11 slides; `dek/semak.py`: 27 numbers on slides, 0 missing from the listed sources; the two links
  404 while the repo is private (expected). `tests/test_deck.py` ties slide numbers to the result files and the PDF to `JANA.json`.

## Culprit candidates, J11 — 5 Dec 2026, host (recorded here only: n = 3 < 8)
- `brokensince culprit` (new, `brokensince/culprit.py`, D26): for each regression in run 5 that was proven and dated to an adjacent
  release pair, the commits between the two tags (blobless bare clone of pandas under the cache) are ranked against the issue title +
  the failing test, by BM25 and by SIE Score (Qwen3-Reranker-4B over every candidate, batches of 100). No Claude.
- 14 proven regressions with an adjacent pair (13 at 2.3.3 → 3.0.0, 3037 commits; #71567 at 3.0.6 → 3.1.0, 2189). A merged fixing PR
  names an in-range PR in 4; one of these is a "see #62658 for the discussion" link (rejected in `eval/culprit-truth.json`), so ground
  truth exists for **3**: #66639 → #58668, #67375 → #58250, #71743 → #61773.
- Rank of the culprit commit (`eval/results/culprit-20261205/summary.md`): BM25 466 / 1141 / 33; SIE Score 18 / 36 / 2, out of 3037.
  SIE put each culprit in the top 1.2 %, but three cases are too few to claim anything, so per PJ12 nothing goes to the README or site.
- Cost: 93 SIE Score calls, 0 failed, 8209 credits (≈ $0.08). A first run with a looser rule (any in-range PR named = culprit) counted
  4 and was overwritten; the verdict file was written after it, from the fixing PRs' text only (noted in `eval/FROZEN.json`).

## Second control set, JB9 — 5 Dec 2026, host
- Built and frozen first (commit `803930b`): `brokensince control2 build` read every search page for the four control labels; the
  2026 window gave 0 unused reports with code, the 2025-01-01 window a pool of 76; seed 20261205 drew 40 (26 Closing Candidate,
  8 Needs Info, 4 Duplicate Report, 2 Usage Question). sha256 `21e234f2…` in `eval/FROZEN.json`.
- Run (`nice -n 10`, one arm at a time, SIE mode S, same code as run 5): arm B 40 issues in 28.7 min, arm A in 19.3 min; 0 harness
  errors, 0 account-limit stops. Arm B correct 26/40 (7 stopped by SIE before Claude, all correct), arm A 23/40. SIE 310 calls,
  $0.0222. Frontier tokens 409,498 (B) vs 505,824 (A).
- Pooled with run 5's control set, paired by issue (`brokensince control2 paired`): 38 vs 32 of 60; only B right 9, only A right 3;
  exact McNemar p = 0.146 (first set alone 0.453, second alone 0.375). Published in README, README.ms, site hero and deck slide 6.

## 6 Dec 2026: demo video on YouTube (PJ9)
- The author uploaded the 99 s v2 video as an unlisted YouTube video (`https://youtu.be/tMZHvcRiqLI`; the page reports
  `lengthSeconds` 99, the same as `video/JANA.json`). README header and "Judges in 2 minutes" now link it (the release-asset MP4 stays
  as a copy), README.ms links it, deck slide 1 footer carries it (deck rebuilt, 11 slides), and the site keeps its self-hosted player
  with the caption linking the YouTube copy (`[site] youtube` in `config/brokensince.toml`; empty = no link).
- WebKit, iPhone 13 and 320 px, both languages: `scrollWidth == clientWidth` on the home page after the caption change.

## 7 Dec 2026: demo video v3 (JC4)
- Rendered off the host (`video/render-jauh.sh`): 137.1 s, 1920×1080, -16.5 LUFS, peak -3.2 dBTP (V3–V5 pass). Only silence ≥ 1.5 s
  is the 3.4 s closing card. 20 frames sampled and checked; recorded in `video/JANA.json` with the sha256 of `demo.mp4`.
- New recordings: `rakaman-65518.json` (SIE dups closest #63879), `rakaman-72413.json` (3.1.1 FAIL, bisect 2.2.3 FAIL),
  `rakaman-mcp.json` (Claude Code, three tool calls, rc 0). Every SIE sentence in the script resolves to a result field
  (`video/sie-claims.json`, tests in `tests/test_video_claims.py`).
- Not uploaded here: the YouTube upload and the form link change are separate steps (JC4c).

## JC5 — deck v3 (7 Dec, before 05:00 MYT)

- `docs/deck.pdf` path kept (the form links it), still 11 slides. Slide 2 = the four README lines (Workflow, Input, Action,
  Proof). Slide 4 = the real #71567 run: the "What SIE extracted" table of its case page, every field with its source
  (regex or sie), next to the run 5 count (203 regex, 47 SIE, 32 of 60 issues). Slide 6 = 28/66 alone in the big figure
  (BM25 12/66, paired exact McNemar p = 0.0004, 6,961-issue index named); 38/60 and 27/40 follow in the footer.
  Slide 8 = three case cards (`deck/kad.html`, styled by the site's stylesheet). Slide 10 = pandas' two policy links,
  the sandbox limits and the blocked-report frame; "Replies are drafts" is gone (evidence block since JC2). Slide 11 adds
  the MCP tools and the keyless `uv run pytest`.
- Pictures from `python3 -m brokensince.deckshots` (now also `deck-record-71567.png`, `deck-cases.png`, `deck-blocked.png`).
  `dek/semak.py`: 42 numbers on slides, 0 missing from the listed sources. `tests/test_deck.py` ties slide 6 and the case
  cards to the result files. Slide 11 `verify` waits for JC3; slide 10 guard numbers wait for JC7.

## JC3: `brokensince verify` without any API key (7 Dec 2026)
- `brokensince/verify.py` + `verify <issue>` / `--open` / `--all`: committed test re-run in the sandbox on the reported, fixing,
  last good / first broken (or oldest tested) releases; `PROVEN` needs the test byte-identical to `test_code` (sha256). D32.
- Local run `verify 71567`: rc 0, 3.0.6 pass, 3.1.0 fail (ValueError), 3.1.1 pass, 23 s with cached envs. The same file with
  `s = s.copy()` added: rc 1, sha256 mismatch and 3.1.0 `MISMATCH`. `verify 72444 --open`: rc 0 (pyarrow env, oldest tested 2.2.3).
- `verify --all` (nice 10, host): 48 of 48 proven arm B results re-run `PROVEN`, `eval/results/verify-20261206/`.
- Tests both ways with a fake runner (`tests/test_verify.py`); sabotage: dropping the sha check or the exception match turns one
  test red each. README block = the command's own output (test). CI job `verify` in `ci.yml`.
- `brokensince triage` evidence block named no SIE model on arm B (only `eval` counted the SIE log): own log per CLI run;
  `tests/test_cli_triage.py` is red on the old `cli.py`. Deck slide 11 adds the `verify` line (`pakej dek`).

## Guard measured, JC7 — 7 Dec 2026, host
- `brokensince guard-eval build` froze `eval/redteam/guard-set.json` (53 = 24 unsafe + 29 harmless, sha256 in `FROZEN.json`
  `guard-set`) before any measurement. `run --phase before` on the old `guard.py` (53 SIE Decide calls, 0 errors): static 5 of 24,
  SIE Decide +1 (u05, `getattr(shutil, 'rm' + 'tree')`, deletes_files 0.99), false alarms 2 static / 0 SIE of 29.
- New rules (D33) → `run --phase after`: static 24 of 24, SIE +0, false alarms 2 of 29; 0 of 527 committed agent tests blocked
  in both phases (first draft blocked `control-A/70748`; rule narrowed).
- `guard-eval sandbox` ran the 19 snippets the old rules allowed on pandas 3.1.0 in the sandbox: 13 ended with an error at the
  unsafe step (read-only file system, permission, no network, missing folder, pandas refusing), 6 ran to the end inside it.
- README Safety, README.ms, site index (EN + MS, numbers read from the result files), deck slide 10 (`pakej dek`) quote the
  numbers. `tests/test_guard_jc7.py` is red on the old `guard.py` (18 failures).

## JC10 — `brokensince approve` (7 Dec, ~06:00 MYT)
- New `brokensince/approve.py` + CLI `approve <issue> [--open] [--stamp] [--out]`; config `[approve]`; locale keys `ap_*` (EN + MS). D34.
- Recorded in `eval/results/approve-20261206/`: `echo yes | brokensince approve 71567` → commit on local `brokensince/71567`
  (target `pandas/tests/frame/methods/test_map.py`, SIE Score 0.986; `71567.patch`, screen `71567-approved.txt`);
  `echo no | brokensince approve 65518` → denied, nothing written (`65518-denied.txt`); both lines in `decisions.jsonl`.
- `tests/test_approve.py` (fake pandas remote in a temp folder, GIT_* dropped in `approve._git`): yes → exactly 1 commit, the remote
  untouched; no / empty / `y` / end of input → no clone, no patch; second yes → no new commit; push address invalid; refusals.
- README Safety + Run it, README.ms, deck slide 10 (`pakej dek`): one sentence and the record links. Slide 10's footer overlapped
  its last bullet since JC7; the bullets were shortened (same numbers) and the deck rebuilt, 11 slides.

## JC12a — "Where is the bug?" (7 Dec, ~07:30 MYT)
- New `brokensince/locate.py` + CLI `locate <issue> [--version]` and `locate-eval build | run`; config `[locate]`; locale keys `loc_*`
  (EN + MS); case page section "Likely location" (`report.locate_html`). Agent prompt, tool schemas and published runs untouched. D35.
- `locate-eval build` (22:27 UTC 6 Dec, before any run): 115 issues (set 40, dev 15, calibration fixed 60) → 95 kept; 16 closing PRs
  changed no non-test `.py` under `pandas/` (`.pyx` / docs only), 4 issues have no merged closing PR. sha256 in `FROZEN.json` `locate`.
- Candidates: 12 wheels (2.2.3 … 3.1.0), 7,424–7,914 definitions each, 9,200 unique texts encoded once (90,169 in total).
- Run: 343 SIE calls, 0 failed, 93,215 credits ($0.93). File first / top 3 / top 5 of 95: BM25 21 / 36 / 41, SIE Encode 29 / 52 / 59,
  SIE Encode + Score 50 / 70 / 72. Encode + Score against BM25, first: 33 / 4 discordant, p = 1.1e-6; Encode alone against BM25, first:
  17 / 9, p = 0.17 (not significant); Score over Encode, first: 26 / 5, p = 0.0002 (`paired.md`).
- Before the run, 3 probe Encode calls (2,480 credits) measured credits per text length; not in the run's log.
- `brokensince locate 71567` prints the recorded order (datetimes.py, blocks.py, datetimelike.py; the fix changed datetimelike.py, rank 3).
- `tests/test_locate.py` (8): truth filter, AST names, file order, rerank only the top Encode files, paired counts, case-page section.
- Fix after review: the commit said "each case page shows them", but only the 32 case pages of measured issues did (49 of 81 had
  no section). `brokensince locate-pages` ranks the same way (SIE Encode + Score) for the 49 other case pages and writes
  `eval/results/likely-20261206/` (99 SIE calls, 0 failed, 1,004 credits; 4 issues name no release → newest release before the issue
  opened). Those pages show the files and say there is no merged fix to compare; all 81 EN + 81 MS pages now have the section.
  `tests/test_locate_pages.py` (3, red on the JC12a code).

## JC11 — the index page look (7 Dec, ~08:30 MYT)
- Header on every page: logo + wordmark + anchors How a result counts · Numbers · Cases · This week's queue · Safety · Try it
  (each anchor is a section id on the index; new "Try it" block with the two `verify` commands from config).
- Hero: one question (h1, 40 px on iPhone 13, 62 px at 1440), one sentence, ONE figure (28 vs 12, the paired duplicate result),
  one "Open a case" button, #71567 with its release strip inside a browser frame. The other figures + video moved to "Numbers";
  the case screenshot opens "Cases"; the per-issue table (61 rows) is folded under `<details>`.
- Fonts: Figtree (variable) + Geist Mono 400/500, woff2 from Fontsource 5.3.1, copied into `site/fonts/` with the OFL texts.
- Measured (WebKit iPhone 13, WebKit 320 px, Chromium 1440; index, MS index, case #71567, open queue): scrollWidth = clientWidth on
  every page; index height on iPhone 13 = 7,825 CSS px (23,475 device px, under the 32,767 capture limit). `siteshots` overflow
  check: no wide element on any page. `og.png`, `site/img/case-71567.png`, `docs/img/site-index.png`,
  `docs/img/site-case-iphone.png` and `docs/img/flow.svg` rebuilt from the new look.
- Tests: `tests/test_site.py` +4 (one question / one number / one action, brand + anchors on every page, self-hosted fonts,
  folded table) and the hero-case test follows the new structure; all 5 red on the JC14 code.

## JC12b — fix arm (7 Dec, 00:23–01:15 UTC)

- List named in the plan, frozen as `eval/fix-20261207.json` (FROZEN.json entry `fix-20261207`) at 00:23 UTC; one smoke run of
  #71567 (accepted, 56 s) went to the cache before that and is not counted. After the run the rule text said "regressions"; 8 of the
  18 are `broken_before_range`, so it now says "bugs" and the sha256 was recomputed (list unchanged, noted in `frozen_at`).
- Run 1 (00:23–00:43): 16 of 18 "accepted", but on 4 (#61709, #61819, #62816, #66672) the nearest pandas test module did not
  collect with or without the patch (numpy DeprecationWarning during collection under the env's newer numpy, measured by hand on
  2.3.0 `copy_view/test_constructors.py` and 3.0.5 `frame/test_stack_unstack.py`). Moved to `_superseded/fix-20261207-run1`.
  Fix: a module that did not run cannot accept (`module_did_not_run`); module runs pass `-W ignore::DeprecationWarning` on both
  sides (config `[fix] module_pytest_args`); with it those modules ran 76 and 1,024 tests.
- Run 2 (00:45–01:07, all 18, `nice -n 10`, one at a time): 16 accepted, 15 of them touching a file the merged fix changed; 2 not
  accepted (`no_nearby_module`: #65112, #66100 have no similar pandas test on record; their failing tests passed with the patch).
  Every accepted module ran with the patch with 0 new failures; module sizes 2 to 2,302 tests. Median 65.1 s per issue, 1,357 s in
  all; 805,190 input tokens (cache reads included) and 33,013 output tokens; model `claude-sonnet-5-5`.
- Tests: `tests/test_fix.py` (12): sandbox flags kept and the patch mounted before the image, edits limited to non-test source,
  accept, four ways to refuse, the harness re-checks after an agent that claims success, module counts; the `module_did_not_run`
  test is red on the run-1 code.

## JD5 — one current video everywhere (7 Dec, 03:05–03:30 UTC)
- The author uploaded v3 (137 s, the same file as `video/demo.mp4`, sha256 `f918944a…`) as a new unlisted YouTube video:
  `https://youtu.be/g3m6J5AbEgU` (oEmbed 200 at 03:08 UTC). The 99 s v2 (`tMZHvcRiqLI`) stays online, linked from nowhere in the repo.
- README link line and "Judges in 2 minutes" item 1, README.ms, deck slide 1 (`pakej dek`, still 11 slides), site caption (EN + MS,
  `config [site] youtube`) now point at `g3m6J5AbEgU`; one video in the README head (the old MP4 copy link is gone; the report
  site still plays `media/demo.mp4`, v3). The release asset `demo.mp4` was v2 and is replaced with v3 (+ `demo.srt`, `deck.pdf`).
- Item 1 rewritten from the v3 captions (`video/demo.srt`): three cases (a real run, a duplicate, an open issue on the newest
  release), the tools over MCP, one blocked report, the numbers.
- `video/youtube-description.txt` = the description pasted on YouTube (adds the 50 vs 21 file-ranking line from
  `eval/results/locate-20261206/summary.md`; "a sandbox with no network" for "a network-less sandbox").

## JD1 — README head (7 Dec, 03:40–04:30 UTC)
- Lines 3–6 = the four lines of the third jury round's text A, as given (184 words, was 240). Every figure checked against its file:
  28/66 vs 12, p = 0.0004 (`duplicates-20261205/paired.md`); 50/95 vs 21, p < 0.0001 (`locate-20261206/paired.md`); 16 of 18
  (`fix-20261207/summary.md`); 27 of 40 vs 28 (`eval-20261205`).
- "At a glance" table (text C) under the link line, before the #71567 image: the five rows above plus 38 vs 32 of 60, p = 0.146
  (`control2-20261205/paired.md`) and 15 of 16 touching a file the merged fix changed (`fix-20261207/summary.md`).
- `## Where SIE does the work (arm B)` replaced with `## SIE models: which one, and where` (text B): the four model names match
  `eval/results/eval-20261205/meta.json` `sie_models` and `config [sie.models.S]`; each listed module calls that SIE call
  (`test_index.py` uses Score). "47 of 250" keeps its link to the run-5 counts (203 regex + 47 SIE).
- `## What already exists` (text E) right after `## How a result counts`. `git bisect` links to https://git-scm.com/docs/git-bisect
  ("binary search to find the commit that introduced a bug"). SWE-bench: its home page (https://www.swebench.com/) does not say how
  a patch is scored, so the link goes to https://www.swebench.com/original.html, the official page that does ("Fail-to-Pass" tests
  from the pull request are the primary signal). No sentence removed.
- README.ms: the same two tables (At a glance, SIE models) and the "What already exists" paragraph in Malay.

## JD2 — Safety permission table (7 Dec, 04:00 UTC)
- Text D (four rows) is the first block under `## Safety`, above the two existing paragraphs, which stay. Each cell checked in code;
  three cells changed because the code says otherwise:
  - Row 1 "Write result files in this repository" → "Write run files (action log, report, test) to its cache folder,
    `~/.cache/brokensince`": every run folder is `config.cache_dir("runs" …)` (`pipeline.py:68`, `mcp_server.py:27`, `fix.py:314`),
    and `[paths] cache = "~/.cache/brokensince"`; `write_report` writes `final.json` + `test_repro.py` there (`tools.py:111-114`).
    Result files under `eval/results/` are written by the eval harness, not by the agent.
  - Row 1 "Read GitHub issues" → "Read GitHub issues (GET only)", and `brokensince/issues.py` added to "Enforced in": issues are
    read only through `gh api -X GET repos/…` (`issues.py:16-22`); `tools.py` has no GitHub call.
  - Row 2 "a pandas clone that has no address to push to" → "a pandas clone whose push address is disabled": `approve.clone()` runs
    `git remote set-url --push origin no-upstream-writes-from-brokensince` (`approve.py:106`). The same correction in the prose
    paragraph below the table (EN + MS).
  - Row 3 "Enforced in" named only `guard.py` and `sandbox.py`, but neither has a line about `post_comment`; the refusal lives in
    `tools.py:121-127` (logs `allowed: False`, returns `sent: False`), so `brokensince/tools.py` is added to that cell (EN + MS),
    found by the reviewer after the first JD2 commit.
- Checked and kept: `confirm_word = "yes"` (`config/brokensince.toml:171`; `approve.py:171`); `post_comment` logs `allowed: False`
  and returns `sent: False` whatever the answer (`tools.py:121-127`); sandbox `--network none` (`sandbox.py:163`); AST rules then
  SIE Decide (`guard.py` `ast_check`, `decide_check`); log line keys `tool, args_sha256, allowed, reason, seconds` (`tools.py:35-40`).
- README.ms: the same table in Malay, before "Apa yang ia tidak buat".

## JD3 — Deck v4 (7 Dec, 04:50 UTC)
- `deck/kandungan.json` → `docs/deck.pdf` with `pakej dek`: 12 slides (the hand-in limit; D40), not 13. Slide 1 already linked the
  137 s video (JD5). Slide 3 "How it works": the four SIE models of run 5 (`eval-20261205/meta.json` `sie_models`), each with its
  call and module. Slides 4 + 5 (#71567 run, harness check) merged into one. Slide 5 "Measured": 28/66, 50/95, 38/60, 27/40 in that
  order, "No gain here, and we say so" on the last. New slide 6 "Where is the bug?": 50/95 against 21/95, top 3 70/95 against 36
  (`locate-20261206`). New slide 7 "A patch the harness accepts": 16 of 18, "Accepted is not correct", with
  `docs/img/fix-71567.svg`, the 15-line `fix-20261207/71567.diff` drawn line for line (`deckshots.fix_svg`).
- `sumber` adds `locate-20261206/summary.md`, `locate-20261206/paired.md`, `fix-20261207/summary.md`; `dek/semak.py`: LULUS
  (every number on a slide is in a listed source; three links 200). Every page rendered to PNG and looked at: no text over the
  page number or out of its column (slide 3's first draft ran past the bottom; bullets shortened).
- `tests/test_deck.py`: the measured slide's order and values, the locate slide, the patch slide and its picture, and the four
  model names, all read from the result files; four of them are red on the old `deck/kandungan.json`.
- Release asset `demo-20261201/deck.pdf` re-uploaded (`--clobber`) from this commit.

## JD4: report site with file ranking, fix arm and model names (7 Dec, 04:30 UTC)
- New module `brokensince/sitefix.py` (renders only; no model call). It reads the newest `eval/results/locate-*/results.json` and
  `eval/results/fix-*/` when the site is built. Labels are in `locales/en.json` and `locales/ms.json`. The link pattern
  (`results_url`) and the fold length (`fix_fold_lines` = 30) are in `config [site]`.
- Index "Numbers": 50 vs 21 (file ranking, n = 95, p < 0.0001) comes second, after 28 vs 12, and 16 of 18 (fix arm) comes last;
  each links its `summary.md` on GitHub. "How a result counts" now names the four SIE models from `eval-20261205/meta.json`, each
  with its call and job. On a phone the table stacks: model name on one line, call and job under it.
- Case pages: the 16 issues whose patch the harness accepted get "Patch the harness accepted". The block shows the two checks (the
  failing test passes; the nearest module before and after, plus new failures), whether the patch touches a file the upstream fix
  changed, and the diff with added and removed lines tinted. The diff scrolls inside its own block, and a diff over 30 lines starts
  folded (#62816, 108 lines). It also carries the patch file, the fix summary and "Accepted is not correct". The 2 patches that
  were not accepted (65112, 66100) get no block.
- The case screenshot under "Cases" now opens the full-size image; its caption links the case page.
- Checked with Playwright (`ujian-pelayar.sh`) on WebKit iPhone 13, WebKit 320 px and Chromium 1440, on six pages: both indexes,
  #71567 in EN and MS, #62816 with the diff open, and #65112. Result: 0 horizontal overflow and 0 console errors on all 18 loads.
  First look: file names in the checks showed escaped `<code>` tags (the locale helper escapes its arguments) and the model names
  broke mid-word on a phone. Both were fixed and both have a test. Screenshot: `docs/img/site-patch-iphone.png`.
- Tests: `tests/test_sitefix.py` (block on the 16 accepted pages only, diff + both checks, folding, escaping, index numbers from the
  result files, model names, full-size screenshot link); `tests/test_site.py` hero-figure order now includes both new lines.

## JD6: demo video v4, 171 s (7 Dec, 05:15 UTC)
- New scene after case 1, "Fix arm · #71567" (`video/baiki.py`). `brokensince fix` prints one line at the end, so there is no
  line-by-line recording to replay. The rows and the 15-line diff come from the committed result of that run,
  `eval/results/fix-20261207/71567.{json,diff}`: likely files, the Claude edit (+5 −1 in `datetimelike.py`), the failing test with
  the patch mounted read-only (1 passed), `test_map.py` 27 passed before and after, and the verdict: accepted. The corner label reads "recorded
  run, 65 s, replayed from its result". The voice is judge round 3 §8 H as written, with "16 of 18" in the captions.
- Numbers scene: 28 vs 12, then 50 vs 21 (new, `locate-20261206/results.json` `arms`), then 38 vs 32, then 27 vs 28, which ends
  with "No gain there, and we say so". v3 opened with 27 vs 28. Two new lines of voice (`baiki`, `angka`) were made with the same
  voice clone. The other nine are unchanged (sha256 cache). `video/sie-claims.json` ties each new SIE sentence to a result field.
- The case 2 capture no longer shows the maintainer's avatar or username: `tangkap.drop_author` crops GitHub's author bar, and the
  comment text stays.
- Render: `video/render-jauh.sh` (berat/Depot), twice. In the first render the fix-arm title ran into the corner label, and the
  four number rows ran into the scene title. In the second render both were fixed (shorter title, smaller rows) and the diff was
  made larger. `pakej video ukur`: 1920×1080, 171.3 s video / 171.3 s audio, −16.5 LUFS, −3.0 dBTP, checks V3–V5 pass; voice starts
  at 0.3 s; the only silence ≥ 1.5 s is the end card (3.5 s). I looked at 20 frames sampled evenly (`JANA.json` `v4`).
  `hyperframes check` reports one layout error, on the opening scene, where the terminal is laid over the issue on purpose
  (unchanged since v3).
- Links: the README link line, "Judges in 2 minutes", README.ms, deck slide 1 (`pakej dek`, 12 slides) and the site player all
  point to the v4 file on the site (`media/demo.mp4`). YouTube holds v3 (137 s); the form links it. The README now says so, and
  `[site] youtube` is empty so the caption does not call v3 a copy of v4 (D42).
- Tests: `tests/test_video_claims.py`: the numbers start with the two significant results and end on the tie; the fix-arm rows
  come from the result file; the capture has no author bar; JANA `v4`; README, deck and site state the measured length.

## JD6b: v4 re-cut to 169 s (7 Dec, 05:40 UTC)
- The 171.3 s cut broke the 170 s limit that the v2 and v3 rows set and the project gate still checks. `video/susun.py`: gap
  after each line 0.6 s (was 0.7), end card 2.0 s (was 3.0). Same voice lines, same scenes, same order.
- Render: `video/render-jauh.sh` (berat/Depot) once. `pakej video ukur`: 1920×1080, 169.2 s video / 169.2 s audio, −16.5 LUFS,
  −2.7 dBTP, V3–V5 pass. Voice starts at 0.3 s. The only silence ≥ 1.5 s is the end card (2.4 s). I looked at 20 new frames, sampled evenly
  (`JANA.json` `v4`).
- README, README.ms, deck slide 1 (`pakej dek`, 12 slides) and the site caption now say 169 s. `tests/test_video_claims.py`
  holds the length at ≤ 170 s and fails on the 171 s record.
- The gate also checks that the README links the YouTube video the form uses (`g3m6J5AbEgU`, v3). JD6 had dropped it. The sentence
  "The submission form links an earlier 137 s cut on YouTube" now links it (README.ms too); D42 otherwise stands.

## JD8: final check before the deadline (7 Dec, 10:05 UTC)
- Fresh clone of `main` at `a049ce7` from GitHub into an empty temp folder: `uv sync --frozen && uv run pytest -q` = 246 passed.
- `uv run brokensince verify 71567` in that clone: 3.0.6 pass, 3.1.0 fail (ValueError), 3.1.1 pass = `PROVEN`.
- Links: 30 outside links in README, README.ms, the deck source, the site index pages and `video/youtube-description.txt`,
  plus 132 relative links of the published site (index EN + MS, case #71567), all HTTP 200 without cookies. The demo MP4 on
  Pages is 200; the YouTube oEmbed for the form's video (`g3m6J5AbEgU`) is 200.
- Release `demo-20261201`: `deck.pdf`, `demo.mp4` and `demo.srt` have the same sha256 as `docs/deck.pdf`, `video/demo.mp4` and
  `video/demo.srt`; the Pages copy of the MP4 matches too.
- Workflows `ci` and `pages` passed on `a049ce7`. Submission gate: 0 failures. This entry is the last commit before the freeze.

## JD9: deck and site show the Docker line and the approval demo (7 Dec, 13:50 UTC)
- Clean machine (Depot sandbox, `berat`): `docker run --rm --network none ghcr.io/aimanmalib/brokensince` pulled the image and
  printed `PROVEN` for #71567, rc 0, 20 s.
- Deck rebuilt by the packaging engine, 12 slides (D45); `pakej/dek/semak.py`: 60 numbers on the slides, 0 missing from the
  sources, every link 200 (YouTube via oEmbed). Site rebuilt: only `index.html` (EN, MS) changed; WebKit iPhone 13 and Chromium
  1440: 0 overflow, 0 console errors. Tests: 249 passed.

## D46: video v5 (7 Dec, 14:20 UTC)
- Docker scene: `docker run --rm --network none ghcr.io/aimanmalib/brokensince` recorded with asciinema in a Depot sandbox
  (`berat`), rc 0, `PROVEN` (`video/v5/docker-recorded.cast`, image digest in `video/v5/docker-image.txt`).
- Approval scene: `demo.cast` from release `demo-20261207` of aimanmalib/brokensince-sandbox, retimed to 12.5 s.
- Render + loudnorm off the host (`video/v5/jalan.sh`, Depot sandbox, 168 s). `pakej video ukur`: 1920×1080, 190.967 s video /
  190.954 s audio, −16.5 LUFS, −2.8 dBTP, V3–V5 pass. blackdetect: no black frames. silencedetect (−40 dB, 1.5 s): end card only
  (188.6–191.0 s). 20 frames sampled evenly and looked at (JANA v5).
- YouTube Unlisted https://youtu.be/_Jm30l25yRs: API `processed`, `unlisted`, PT3M11S; oEmbed 200. Form Demo field changed,
  "Changes saved", read back in a new tab.
- Deck (`pakej dek`, 12 slides): 60 numbers, 0 missing from the sources, every link 200. Site rebuilt (`brokensince report`).
  Tests: 249 passed. `gilap readme` LULUS. `pagar semak` LULUS.

## D48 / README lines (9 Dec, 11:10 UTC)
- `54f9237`: D48 rewritten to say what changed for readers; an internal planning file removed from `docs/`; README item 7 dates
  the dask run (7 Dec 2026). `grep -c "AI disclosure" docs/02-DECISIONS.md` = 0. CI `ci` success on `54f9237`.
- README Action line names the four SIE models; Proof line adds `verify --all` 48 of 48 (`eval/results/verify-20261206/summary.md`)
  before 50 of 95 vs 21 (`eval/results/locate-20261206/summary.md`). Lengths 230 and 204 characters. README.ms.md summary says the same.

## Site hero = README headline (9 Dec, 11:45 UTC)
- The site now opens with 50 vs 21 (file ranking, k = 1, `eval/results/locate-20261206/`) instead of 28 vs 12; the sentence is
  the new `hero_locate` locale key (EN + MS) and every number in it is read from `results.json` when the site is built. 28 vs 12
  moves to the Numbers list. `brokensince report` rebuilt `site/index.html` and `site/ms/index.html`.
- WebKit iPhone 13 (390 px), WebKit 1440 px and 320 px, both languages: page `scrollWidth` = `clientWidth`, 0 console errors.
  Tests: 250 passed (new `test_hero_number_is_the_readme_headline`; red on the old generator).

## Final check from a fresh clone (9 Dec, 12:00 UTC)

- Fresh `git clone` of `main` at `296ae24` into an empty folder: `uv sync --frozen && uv run pytest -q` = 250 passed;
  `uv run brokensince verify 71567` = `PROVEN` (3.0.6 pass, 3.1.0 fail with ValueError, 3.1.1 pass).
- GitHub Actions on `296ae24`: `ci`, `pages` and `image` all success.
- All 49 links in `README.md` answer HTTP 200 without cookies (repo files checked through their GitHub page).

## Signed image: build-provenance attestation (13 Dec)

- `.github/workflows/image.yml`: the push job gets `id-token: write` + `attestations: write` and runs
  `actions/attest-build-provenance` (pinned v4.2.2) on the pushed digest, stored in the registry. The registry job runs
  `gh attestation verify oci://ghcr.io/aimanmalib/brokensince:<sha> -R aimanmalib/brokensince` before `docker run`.
- `tests/test_image_workflow.py` (4 tests): pins, permissions, digest subject, both tags, verify before run; 2 of 4 red on
  the old workflow. The live attestation is checked after the push (`final/evidence/image.md`, next step).

## `verify --all` re-run from a clean checkout (13 Dec)

- `git archive 265d69a` on fresh remote machines, `uv sync --frozen` from PyPI, then `verify --all`: 48 of 48 `PROVEN`
  twice, the same 48 results as `eval/results/verify-20261206/`, each summary byte-identical. Docker sandbox (8 vCPU,
  Docker 28.0.4): 3 min 12 s. Build machine with no Docker daemon (16 vCPU, `BROKENSINCE_SANDBOX=local`, D44): 136 s.
  An earlier Docker attempt dropped its connection after 43 min with no output. `final/evidence/verify-all-20261213.md`.

## Final-round kit: check from a fresh clone (13 Dec)

- Fresh `git clone --depth 1` of `main` at `bcf2ba9`: 17 tracked files under `final/` (deck, FAQ, evidence, media),
  no `final/private/`. SHA-256 of `final/deck.pdf`, `final/FAQ.md` and `final/media/ui-tour.mp4` match the working copy.
- GitHub Actions: `ci` success on every commit from `f0f1f36` to `bcf2ba9`; `image` success on `c2a2588` (the last
  commit that touches its paths); `pages` last ran on `296ae24`, success (`site/` unchanged since).
- `README.md`: one link line to `final/deck.pdf` and `final/FAQ.md` (D50).

### 13 Dec 2026 — K8 fix: FAQ line references (D51)
- `final/FAQ.md`: all 17 `README.md` references moved by two lines after the D50 link line; each target read back with `sed -n`.
  `final/README.md:8-11` → `9-12`.
- `tests/test_final_faq_refs.py`: 3 passed on the fixed FAQ; the D50 FAQ gives 7 problems.
- `README.ms.md`: final-round link line in Malay.
