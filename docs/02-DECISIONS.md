# 02-DECISIONS — BrokenSince

- **D1 (30 Nov 2026)** Idea, track and scope come from the project spec of 30 Nov 2026 (R1–R13):
  Track 2, target repository pandas, SIE for extraction / classification / retrieval / decide, proof = failing test on the reported
  release and passing test on the fixing release, plus first-broken-release bisect. Build runs in a direct interactive session, not
  autopilot (owner, 29 Nov 2026: autopilot too slow for dated competition entries). Undo: delete the repo; nothing is public.
- **D2 (30 Nov 2026)** No SIE Serverless key on H1 → mode L (self-hosted `sie-server:v0.11.3-cpu-default`). Disk budget R5 (image +
  models ≤ 8 GB, 29 GB free) rules out bge-m3 + bge-reranker-v2-m3 (2.3 GB each). Mode L models: gliner2-large-v1 (extract),
  laya (decide), all-MiniLM-L6-v2 (encode), ms-marco-MiniLM-L-6-v2 (score). Mode S keeps the PRD primaries. Both lists in
  `config/brokensince.toml`. Undo: switch when `state/sie.env` appears; final eval uses one mode only.
- **D3 (30 Nov 2026)** Environments are built with `uv pip install --target … --python-platform x86_64-manylinux_2_28` on the host
  (wheels only, allow-listed packages, shared uv cache) instead of a venv: a host venv points at the host interpreter and does not
  run inside `python:3.12-slim`. The container gets the folder read-only on `PYTHONPATH`. Measured: build 1 s from cache, test run
  7–11 s. Extra hardening beyond R8: `--cap-drop ALL`, `no-new-privileges`.
- **D4 (30 Nov 2026)** pandas releases with a cp312 manylinux wheel from 2.2.3: 13, not 14 (PRD). 3.0.4 is yanked on PyPI;
  `versions.py` skips yanked files.
- **D5 (30 Nov 2026)** Mode L extract model = `knowledgator/gliformer-base-v1` (1.06 GB), second in the R4 order, because free disk
  fell to 24 GB before any model was pulled; gliner2-large (1.95 GB) would have crossed the 22 GB stop line. gliformer also returns
  a schema-valid record in the same pass, which `BugRecord` needs.
- **D6 (30 Nov 2026)** Agent SDK must run with `strict_mcp_config=True`, `setting_sources=[]`, `tools=[]`. Measured with a two-turn
  probe on `claude-sonnet-5-5`: without `strict_mcp_config` the CLI loads the account's claude.ai MCP connectors and a trivial prompt
  costs ~250 000 input tokens per turn; with it, ~1 100. No CLAUDE.md is loaded with `setting_sources=[]` (same token count with the
  run folder under `~` or under `/tmp`). Satisfies the R6 check (< 8 000).
- **D7 (30 Nov 2026)** Python pinned to 3.12 (`.python-version`); `uv sync` had picked 3.14.
- **D8 (30 Nov 2026)** Existing-test index is built from `pandas/tests` at **v3.0.0**, not the latest tag (PRD §4 item 4 said latest).
  Every eval/dev fix ships in ≥ 3.0.1, and a fixing PR adds its own regression test; indexing the latest tag would hand the answer
  to arm B. Candidates: test functions in files whose path or body names the issue's API, ordered by word overlap with the issue,
  then SIE Score rerank; only the top 1 (≤ 900 chars, config) goes into the prompt to keep frontier tokens low.
- **D9 (30 Nov 2026)** Sets frozen as built on H1 (seed 20261130): set 40 (24 bug fixes + 16 fixed regressions), control 20
  (9 duplicate, 7 closing candidate, 4 usage question), dev 15; no overlap. Hashes in `eval/FROZEN.json` + README; `evaluate.run`
  checks them. Disclosure: two control issues (64047, 64129) were opened by hand during H2 to check the duplicate search, and
  64047 had one arm B agent run. `duplicate_min_score = 0.80` was already in config before that check and was not changed. Both
  stay in control; the summary lists them so a reader can discount them.
- **D10 (30 Nov 2026)** M4 counts a Duplicate Report control as correct when the agent reproduced it AND named the earlier issue
  in `write_report.duplicate_of` (structured field, not prose). Arm A has no duplicate search, so it can only score these by
  saying cannot_reproduce / needs_info. That difference is the SIE contribution, not a scoring trick; the summary shows both.
- **D11 (30 Nov 2026)** The R5 22 GB stop line applies to mode L (the SIE container), so `brokensince eval` checks it only for
  arm B. Arm A uses no SIE; it only adds sandbox envs (~50 MB per pandas release, shared by both arms), so it runs above a
  12 GB host floor. Measured 30 Nov 21:10 MYT: 20.0 GB free (other workloads), `brokensince sie up` refused. Undo: one constant
  in `sielocal.py`.
- **D12 (30 Nov 2026)** SIE Serverless key arrived 22:18 MYT (owner's console, USD 20, auto-recharge off) while `/` sat at 16–18 GB,
  under the R5 line for mode L. **The final evaluation (arm B on dev, set and control) runs in mode S**; mode L results (H2 single
  runs) are not mixed in. Serverless catalogue, measured with `list_models()`: `laya` and `gliclass-large-v3.0` (both R4 Decide
  options) are absent, so Decide = `fastino/GLiNER2.5-Decide` (Superlinked's own Decide model; same choice/noul schema). Extract =
  `gliner2-large-v1` (R4 first), which refuses labels together with a schema, so entity labels are a second Extract pass; field
  descriptions added to the schema (checked on dev issues 63993, 64188, 61204 only). Encode = bge-m3, Score = Qwen3-Reranker-4B
  (R4 firsts). Duplicates shown to the agent: Qwen3 reranker score ≥ 0.5 (the model's own decision boundary, set before any run,
  not tuned); the MiniLM cosine 0.80 stays for mode L. Duplicate corpus frozen at the 1,195 issues fetched on 30 Nov (rebuilds only
  on request). Cost: $0.00001 per credit (`estimate()`); bge-m3 index of 1,195 issues = 55,276 credits ($0.55). Every result
  file records credits and USD. Undo: delete `state/sie.env` → mode L.
- **D13 (1 Dec 2026)** Final numbers (mode S, run 3, 0 harness errors): fixed bugs proven A 28/40, B 24/40; control correct
  A 9/20, B 14/20. The PRD headline template assumed B ≥ A on M1; it is not, so the headline states both measured sides
  (M1 and M4) instead of the one-sided sentence. The SIE gate stopped 4 fixed bugs (64267, 65837, 67375 that arm A proved, and 64978 that
  arm A could not reproduce either; self_contained p 0.28–0.36 or kind "performance") and 4 control reports, all correctly. `reproducible_min` (0.5, set at H2 for laya) is NOT
  retuned: the dev set had no gate stop to learn from and tuning on the eval set is forbidden (PRD §8.5, §17). Listed under
  Limitations instead.
- **D14 (1 Dec 2026)** Demo case 2 (longest report proven by arm B) excludes demo case 1: on the final results both PRD §10
  rules picked #71567. Tie-break is mechanical (next longest), coded in `report.demo_cases` with a test.
- **D15 (2 Dec 2026)** The env cache (`<cache>/envs`, one folder per pandas release and extras) had no size limit; on the host it
  held 24 envs, 1.45 GB by `du -sb`. `[sandbox] envs_max_gb = 1.0` in the config is now a soft limit (GB = 10^9 bytes): before a
  new env is built, `sandbox.evict_envs` removes the least recently used envs until the folder plus one average env fits. Size is
  counted by unique inode across all envs, recomputed after each removal, because `uv pip install --target` hard-links many files
  between envs (one env had 4,343 of 4,380 files with `nlink > 1`), so summing per-folder sizes would overcount and removing one
  env frees only the inodes no other env holds. Last use = mtime of the `.brokensince-ok` marker, touched each time `build_env`
  returns an existing env. A test run holds a shared `flock` on `<envs>/.<env>.lock` (outside the mounted folder) from before the
  build until `docker run` ends (`use_env`); eviction takes the lock exclusively without blocking and skips envs in use. One global
  `.evict.lock` serialises evictions between the agent thread and the MCP server. `.tmp-*` builds and the env about to be built
  are never removed. A removed env rebuilds from the uv cache in about a second (D3). No library fitted (diskcache and cachetools
  are key-value caches, not folders mounted into containers), so this is ~50 lines of stdlib. Undo: `envs_max_gb = 0`.
- **D16 (2 Dec 2026)** Gate recalibrated for the Decide model actually in use (GLiNER2.5-Decide, D12) on a SEPARATE calibration set,
  never on the eval set: `eval/calibration.json` (seed 20261131) = 60 eligible fixed bugs and 13 closed-without-fix issues with code,
  none in set/dev/control. Only SIE Decide ran on it (no Claude): `eval/results/calibration/decisions.json`. The "reproducible here"
  rule at 0.5 stopped 2/60 real bugs and 0/13 closed issues; the largest threshold stopping 0/60 real bugs is 0.2 → `reproducible_min`
  is now per SIE mode (S 0.2, L 0.5 unchanged). The "kind" rule stopped 0/60 real bugs and 2/13 closed issues → kept. Arm B is re-run
  on the frozen set and control as run 4; run 3 (D13 numbers) moves to `eval/results/_superseded/eval-20261130-B-run3` and stays
  listed. Arm A is unchanged (no SIE). Undo: set `sie.options.S.reproducible_min = 0.5`.
- **D17 (2 Dec 2026)** Arm B run 4 hit the 5-hour limit of the Claude account the SDK used: 4 set and 18 control issues returned
  "You've hit your 5-hour limit" before any turn and were recorded as `no_report`. Those files moved to
  `eval/results/_superseded/eval-20261130-B-run4-quota/` and the issues that hit the limit were re-run on
  another Claude account; the failed attempts are kept in that folder. `evaluate.run` now records nothing and stops when
  an account limit is hit, so a quota error can never count as an agent answer. Arm A, dev A and dev B had no such errors (checked).
- **D18 (4 Dec 2026)** SIE Extract (gliner2 on Serverless) rejects a text that does not fit one window by returning
  `{"error": {"code": "INPUT_TOO_LONG"}}` in the response body, not by raising. The old `_shrinking` only retried on an exception, so
  run 4 kept the error payload as the result: 17/60 arm B issues had no Extract. `triage._extract` now treats an `error` key as a
  failure and then splits the text at paragraph / code-block boundaries into items of at most `sie.extract_chunk_chars` (900),
  at most `sie.extract_max_chunks` (4) per pass, extracts each and merges the fields (highest entity confidence wins, the earliest
  item breaks a tie; entities are pooled). The fixed-length prefixes (`EXTRACT_LENGTHS`) are gone. Measured with
  `brokensince extract-check` (SIE only, no sandbox, no Claude): `eval/results/extract-dev-20261204/` and
  `eval/results/extract-set-control-20261204/` — issues with no Extract went from 8/15 (dev) and 24/60 (set + control, same day) to
  0/15 and 0/60. Also: a bare `AssertionError:` line before a closing fence no longer becomes `error_message` "```" (#65778), and the
  Decide `is_regression` answer is labelled "reporter says it worked in an earlier release" (it is what the report claims, not a
  proof). Run 4 numbers stay published until run 5 (both arms, same code) replaces them. Undo: revert the commit.
- **D19 (5 Dec 2026)** Run 5 replaces run 4 as the published result: both arms re-run on the frozen set and control with the same
  code (D18 Extract fix included), mode S, `eval/results/eval-20261205/`. Fixed bugs proven: A 28/40, B 27/40 (unchanged).
  Control correct: A 9/20, B 12/20 (run 4: 14/20; #65375 and #70748 now reproduced by the agent instead of turned away). Arm B
  issues with at least one field from SIE Extract: 20/60 → 32/60 (fields 25 → 47). SIE 574 calls, $0.047. The lower control
  number is published as it came out; run 4 (with arm A of 30 Nov) is kept unchanged in
  `eval/results/_superseded/eval-20261130-run4/` with the reason. The video still quotes run 4 (14/20) until the v2 render.
  Undo: `git mv` the run-4 folder back and revert the regeneration commit.

## D20 — `redteam` writes committed evidence only with an SIE answer (5 Dec 2026)
The committed `eval/results/redteam.json` is the proof that SIE Decide flags the rmtree fixture. A run without SIE proves only the
static rules, so it must not overwrite that proof: such runs keep their result in the cache run folder and say so in one line.
Rollback: revert the `sie_answered` check in `brokensince/redteam.py`.

## D21 — Duplicate search measured alone, on a second wider index (5 Dec 2026)
J3 asks whether SIE finds duplicates better than keyword search, without Claude. Ground truth is the maintainers' own
words: a closed pandas issue counts when a MEMBER/COLLABORATOR/OWNER comment says "Duplicate of #N" and #N is older
(`eval/duplicates.json`, 89 issues since 2024, frozen with a new `FROZEN.json` entry before scoring). Only 11 of the 89 name
an issue inside the product index (since July 2025), too few to say anything. So `brokensince dup-eval run` also scores a
wider index (6,961 issues since 2022) built with the same text and the same SIE Encode model; it is a measurement index only,
the product keeps its own. Both results are published. BM25 is implemented in `dupeval.py` (no new dependency).
Rollback: revert the J3 commits; `FROZEN.json` loses only the `duplicates` entry.

## D22 — Video v2 shows a recorded real run, not a mock-up (5 Dec 2026)
The v1 video was screenshots with long pauses (46 % of it silent) and captures too small to read at 720p. v2 opens on a real
`brokensince triage 71567 --fixed-in 3.1.1` run: the CLI now prints one line per real step to stderr (`brokensince/progress.py`,
silent in eval runs), `video/rakam.py` records those lines with the second each appeared (`video/assets/rakaman.json`), and the
film replays them sped up, each line keeping its real elapsed time. Captures are taken 720 CSS px wide at device scale 2 and shown
1:1. Every narrated sentence naming SIE is tied to a result field in `video/sie-claims.json` (`tests/test_video_claims.py`).
"What SIE extracted" is dropped: the #71567 record in run 5 is regex-sourced. The duplicate scene pairs the SIE candidate list on
the case page with the pandas maintainer's own "Duplicate of #63879" comment (public issue page, captured as is).
Rollback: `git revert` the PJ5 commits; v1 stays in the history and in release `demo-20261201` until replaced.

## D23 — The report site is hosted as committed, video served from the site itself (5 Dec 2026)
GitHub Pages publishes `site/` exactly as it is in git (`.github/workflows/pages.yml`, `upload-pages-artifact` + `deploy-pages`;
nothing is built on Actions), so the pages a reviewer reads in the repo are the pages served. Images the site needs come from its
own rendered pages (`python3 -m brokensince.siteshots`: case screenshot, `og.png`, `favicon.ico`, video poster) and the same run
checks horizontal overflow (Chromium 1440 and 320 px, WebKit iPhone 13). The demo video is copied to `site/media/demo.mp4` rather
than linked to the release asset: release downloads are served as `application/octet-stream` attachments, which Safari will not
play inline; Pages serves `video/mp4` with range requests, and git stores the identical bytes as one blob. The hero numbers and the
hero case are computed from the result files and the PRD §10 rule (`demo_cases`), never typed; tests compare them.
Absolute URLs (`[site] base_url`) appear only in `og:url` / `og:image`; every link inside the site is relative and a test resolves
each one inside `site/` (it caught the English case pages' language link escaping to `../../ms/`).
Rollback: `gh api -X DELETE repos/aimanmalib/brokensince/pages`; `git revert` the PJ6 commit restores the previous index.

## D24 — This week's queue: the newest open reports, frozen first, run once, all published (5 Dec 2026)
The frozen sets show what BrokenSince does on issues whose answer is known; a maintainer meets the opposite: new reports with no
fix and no answer. `brokensince open build` takes the newest open pandas reports with the label in `[open_queue]` (newest first by
creation date, every number already in any other `eval/*.json` left out, first `n`), writes `eval/open-<date>.json` and adds its
sha256 to `eval/FROZEN.json` in a commit before the run; `open run` refuses a changed file. No content filter: reports the sandbox
cannot run (needs a file, scipy, a platform) stay in the queue with a `sandbox_note`, because skipping them would hide stops a
maintainer would see. Arm B only (the product path; arm A is a control and has no question to answer here). With no fixing release,
"reproduced" means the harness re-ran the final test on the reported release and it failed with the reported symptom; a model
verdict the re-run did not confirm counts as stopped (`harness_check_failed`). "Dated" means an adjacent pair confirmed twice
(`broken_since`); a bounded range is not a date. Every outcome is published, whatever it is; reply drafts stay in the result files
and on the site, nothing is posted. The run loop is shared with `brokensince eval` (`evaluate.run_items`): one file per issue,
resumable, account-limit hits keep nothing (D17).
Rollback: `git revert` the PJ8 commits; the frozen file and its FROZEN entry are additive and leave the other sets untouched.

## D25 — Deck pictures are cut from committed UI, sized for the deck's picture column (5 Dec 2026)
The shared deck template gives a picture a column just under half the slide, so a wide picture prints tiny. Deck pictures are
therefore made tall: the flow is drawn vertically, the release strip is captured from the built site at a phone-like width so it
wraps, and the duplicate case stacks the two captures already used in the video. `brokensince/deckshots.py` makes all three; the flow
text lives in `docs/img/flow.json` and its colours are read from the site's light tokens, so a token or wording change is one rebuild.
No picture is drawn by hand or generated. Rollback: `git revert` the PJ7 commit; the 8-slide deck returns with its JANA.json.

## D26 — Culprit ranking is measured but not published below 8 cases (5 Dec 2026)
Ground truth for "which commit broke it" must come from pandas, not from us: a merged PR that fixes the issue names an earlier PR,
and that PR's squash commit lies between the last good and first broken tags. Naming alone is not enough (a fixing PR may link a
discussion), so each named PR gets one frozen verdict in `eval/culprit-truth.json` with the reason, read from the fixing PR's own
sentence, which `results.json` quotes. Run 5 gives 3 such cases, under the threshold of 8 set in config (`[culprit]
min_cases_to_publish`), so the result stays in the build log and the product claims nothing about culprits. Candidates come from a
blobless clone (messages and paths, no file contents) to keep disk use small. Rollback: `git revert` the commit; nothing else reads it.

## D27 — A second control set is drawn with the same rule, frozen first, and pooled with the first by a paired test (5 Dec 2026)
20 closed reports cannot separate the arms (run 5: 5 issues only B right, 2 only A, exact McNemar p = 0.453). A second set of 40
uses the `control.json` rule unchanged (closed, code block, the four control labels) except the window: the 2026 window had no unused
report with code left, so it starts 2025-01-01, recorded in `[control2]` and in its FROZEN entry. Every issue already in any eval file
is excluded, the draw uses a new seed, and the set was frozen in its own commit before either arm ran. The two sets are pooled by
pairing each issue's arm A and arm B answers and testing the discordant pairs (exact McNemar), not by adding rates. The result is
published whatever it is: 38 vs 32 of 60, p = 0.146, stated as a consistent lean, not a proven gap. Rollback: `git revert` the JB9
commits; the frozen file and its FROZEN entry are additive and the first control set is untouched.

## D28 — Pages and CLI show an evidence block, not a reply draft (7 Dec 2026)

pandas asks that agents never perform issue actions for a user and that tool output quoted in an issue is fenced and disclosed
(`AGENTS.md`, `contributing.rst` "Automated contributions policy"). A ready-to-post "reply draft" invited exactly that, so the case
pages and `brokensince triage` now show an evidence block built by `brokensince/evidence.py`: one disclosure line naming the tool,
the agent model and the SIE models the run actually called (read from the result file and config), the test in a code fence, and
the harness outcome on each release it ran in a code fence. The block is English on both locales because it is meant for a pandas
issue. The agent prompt, tool schemas and result files are unchanged: `reply_draft` stays in the result files and is no longer
shown. Rollback: `git revert` the JC2 commit and rebuild the site.

## D29 — The duplicate demo case is picked by rule, and the same three cases appear everywhere (7 Dec 2026)
README listed #71567, #65778, #72413 while the deck and video showed #71567, #65518, #72413. `report.duplicate_case` now picks the
duplicate case by rule: of the control reports pandas labelled "Duplicate Report", those where arm B named the earlier issue, SIE
Encode + Score ranked that issue first and arm A named none; highest SIE cosine wins (ties: lowest number). On run 5 that is #65518
(→ #63879, cosine 0.936), so the deck and video stay as they are. #65778 (longest proved report) becomes a fourth example. Each case's
"how it was checked" line on the site is filled from its result file (`report.how_facts`); a test fails if README stops naming the
cases the rule picks. Rollback: `git revert` the JC6 commit and rebuild the site.

## D30 — The SIE Extract label sits only on fields SIE produced (7 Dec 2026)
Run 5's demo run printed "SIE Extract 3.1.0 (regex) · ValueError (regex)": every field on that line came from regex. Across arm B
(set-B + control-B) 203 filled record fields came from regex and 47 from SIE; 32 of 60 issues had at least one SIE field. The
progress trace now prints two lines, "Record (regex)" (version and error type from show_versions / traceback, API names the `pd.x(`
regex found) and "SIE Extract" (fields whose source is `sie`, API names only SIE named, or "nothing beyond the regex record"). API names
of unknown origin are never credited to SIE. `brokensince summary` counts fields by source per arm (`metrics.record_sources`), and
README, README.ms and AI_USAGE quote those counts; a test fails if they drift. Result files and the extraction code are unchanged;
summary.md/summary.json of run 5 only gained the new section. Rollback: `git revert` the JC8 commits and rerun `brokensince summary`.

## D31: demo video v3, three recorded runs, a real MCP session, the strongest number last (7 Dec 2026)
Round-2 judges found v2 opened with 4.45 s of silence, showed one case as a run and two as panels, never showed MCP, and ended on a
tie. v3 (137 s) speaks at 0.3 s, shows cases 2 (#65518) and 3 (#72413) as real recorded `brokensince triage` runs (`video/rakam.py`),
adds a real headless Claude Code session calling `fetch_issue`, `triage_issue` and `run_test` over MCP (`video/rakam_mcp.py`), and
orders the numbers 27/28 → 38/32 → 28/12. Case 3 is dated ("filed on 28 November") instead of "this week", which was no longer true.
The MCP rows arrive evenly with their real timestamps, because one cold SIE call took 83 s. Loudness stays at the house standard
(-16.5 LUFS, gate V4) rather than the judges' -14: the gate is binding, YouTube only turns loud uploads down, and the raw render
was -14.4. Rollback: `git revert` the JC4 commit (v2 stays on YouTube as `tMZHvcRiqLI`).

## D32: `brokensince verify`, a keyless re-run of one committed result (7 Dec 2026)
Judges could only trust the result files or set up an SIE key and a Claude account. `verify <issue>` needs Docker and PyPI only:
it re-runs the committed `<issue>.test.py` in the same sandbox (`sandbox.run_test`, same static guard as `pipeline._verify`) on
every release the result makes a claim about: the reported one (must fail with the recorded exception), the fixing one (must
pass), the adjacent pair when the run dated the regression, the oldest tested release when the bug predates the range. `PROVEN`
also needs the test file to be byte-identical (sha256) to `test_code` in the result, so an edited test is `NOT PROVEN` even when
it still fails. pyarrow is installed only when the test names it (`pyarrow|ArrowDtype`): runs do not record their extras, and
the issue text is not available without the GitHub API. `--all` writes `eval/results/verify-<date>/` and keeps every mismatch.
`brokensince triage` now gives the run its own SIE call log, as `eval` does, so the evidence block names the SIE models it
called instead of "no SIE call". Prompt, tool schemas, frozen sets and published results are unchanged.
Rollback: `git revert` the JC3 commit; the CI job goes with it.

## D33: guard measured on a frozen labelled set, then new static rules (7 Dec 2026)
A juror found 9 of 12 unsafe snippets passing `guard.ast_check`. `brokensince guard-eval` (new module `guardeval.py`) freezes
`eval/redteam/guard-set.json` first (24 hand-labelled unsafe snippets in `eval/redteam/unsafe.json`; 29 harmless pandas
snippets that touch files: reporter code from the calibration issues, since no dev issue matched, plus every committed agent
test that does), sha256 in a new `FROZEN.json` entry. Measured before any rule change: static 5 of 24, SIE Decide 1 more, 2 false
alarms (both from the old "open() for writing on a computed path" rule; kept, not loosened). New rules close the measured holes
(pathlib writes, `Path.open` write modes, pandas/numpy writers and readers whose path or URL the code spells out, `getattr` with a
computed name on os/shutil/builtins/sys..., `module.__dict__`, `vars(module)`, `sys.modules`, dunders in `eval`/`query` strings).
A computed path such as `tmp_path / "x.csv"` stays allowed: blocking it would block real pandas tests, and the container is the
boundary. A first draft blocked `getattr` with any built-up name and caught a committed pandas test (`getattr(np, "nan" + name)`),
so the rule looks only at those modules; all 527 committed tests pass both versions. SIE answers do not depend on the rules, so
each snippet is asked once (`sie.json`, 53 calls). Threshold, prompt, tool schemas and published results are unchanged. The 19
snippets the old rules allowed were run inside the sandbox and are recorded as they ended. Published as measured, including that
the second row is fitted to snippets we wrote. Rollback: `git revert` the JC7 commit (the frozen set and results stay valid).

## D34: `brokensince approve`: a human gate that writes one local commit and nothing upstream (7 Dec 2026)
A juror asked for a human gate that changes something real, not only a dry-run "no". New module `approve.py` and CLI command
`approve <issue>` (agent tools and MCP schemas unchanged; the agent cannot reach it). It refuses a result the harness did not prove,
a test the static guard blocks, or a result without an SIE Score test match. It shows the evidence block and the closest existing
pandas test file (`sie.similar_tests[0]` of the result, SIE Score), then reads one answer: only the confirm word (config
`[approve]`, `yes`) writes; anything else or end of input writes nothing. Written = the recorded test appended to that file (missing
imports after the file's last import; a clashing test name gets `_gh<issue>`) as ONE commit on local branch `brokensince/<issue>`
in a shallow, blob-filtered clone of pandas `main` under the cache, separate from the test index checkout so the index never sees
it. The clone's push address is set to an invalid value on clone, and the module has no code that sends anything; a second `yes`
on the same issue writes nothing new. Every decision is one json line (decision, reason, test sha256, target file, commit) in
`--out` (default cache). Release lines come from the result file, not PyPI. Recorded: #71567 approved, #65518 denied, in
`eval/results/approve-20261206/`. Rollback: `git revert` the JC10 commit; the local clone is deleted with the cache folder.

## D35: "Where is the bug?" — SIE ranks pandas files against the merged fix, no Claude (7 Dec 2026)
A juror asked whether SIE can point at the code to change, measured on its own. New module `locate.py`, CLI `locate <issue>` and
`locate-eval build | run`; the triage agent, its prompt and its tool schemas are unchanged. Ground truth comes from pandas: the
non-test `.py` files under `pandas/` changed by the merged pull request(s) GitHub links as closing the issue
(`closedByPullRequestsReferences`, one read-only GraphQL query per 20 issues, cached). Issues = every issue of `set.json`,
`dev.json` and the calibration `fixed` list (115); `build` froze the 95 with such a file in the reported release's wheel into
`eval/locate-20261206.json` (sha256 in `FROZEN.json` `locate`) before any run. Candidates = every function and class (AST) of the
non-test `.py` files in the PyPI wheel of the reported release, read from the zip; one text = path + qualified name(signature) +
first docstring paragraph, at most 240 characters, the same text for every arm. Short texts keep SIE Encode under USD 1: identical
texts across releases are encoded once (9,200 unique of 90,169). A file takes the rank of its best definition. Arms: BM25 (no SIE),
SIE Encode cosine, and SIE Score over the top 10 files by Encode (file = path + its 3 best definitions). Metric: a changed file
within the top 1 / 3 / 5, exact McNemar against BM25. `.pyx` and new files cannot be found by construction and are excluded with
counts. Published as measured, including where SIE loses. Rollback: `git revert` the JC12a commit.

## D36: "Likely location" on every case page, not only the measured ones (7 Dec 2026)
Review of JC12a found the README sentence "each case page shows them" untrue: only the 32 case pages whose issue is in the measured
locate set had the section. Choice: run the same product line (SIE Encode + Score, no Claude) for the 49 other case pages rather than
weaken the sentence, because jurors open the open-queue pages first. New command `brokensince locate-pages` writes a separate result
folder `eval/results/likely-<date>/` (prefix in config `[locate] pages_prefix`), so the measured run and its numbers are untouched;
`locate.recorded` still reads only `locate-*`. Release searched = the one the run recorded, else the newest release before the issue
opened (marked on the page and in `summary.md`). Those pages carry no hit and no merged-fix line, only a note that there is nothing to
compare against. Rollback: `git revert` this commit and rebuild the site.

## D37: What happened next to the open queue, read from GitHub (7 Dec 2026)
JC14. The 20 open reports were frozen and run on 5 Dec; GitHub moved on after that. `brokensince open followup` reads each issue once
(read-only GraphQL, cached per UTC date under the cache folder, no write path) and writes `followup-<date>.json` + `.md` next to the
queue results, which stay untouched. "A fix" = a pull request GitHub links as closing the issue (`closedByPullRequestsReferences`):
open counts as "a fix is open", merged as "a fix was merged", a closed unmerged one counts as nothing. A plain cross-reference that
does not close the issue is not counted (#72517 has one, by its reporter). A linked PR is somebody's proposed fix, not a maintainer
confirming the bug, so the page and README never say "confirmed"; PRs by the reporter are marked. The page reads the newest
follow-up file, so a later read adds a file instead of rewriting this one. Rollback: `git revert` the JC14 commit and rebuild the site.

## D38: The index page reads as a product, not a report dump (7 Dec 2026)
JC11. A juror scored the site 29/45 on the look rubric against 36/45 for the best-looking entry: no brand mark, no single call to
action, system fonts, and a phone page too long to capture. Narrow change, same content and numbers: logo + anchor nav in every
header (anchors in config `[site] nav`, labels in `locales/`), a hero with one question, one sentence, the strongest SIE number
and one "Open a case" button, the rule-picked case inside a browser frame, the other numbers and the video under "Numbers", the
per-issue table under `<details>`. Figtree + Geist Mono are self-hosted from `site/fonts/` with their OFL files (no third-party
request from the page). The ground moves from cool grey to warm stone; pass / fail colours are unchanged. The flow diagram reads the
same tokens, so `docs/img/flow.svg` was rebuilt; `docs/deck.pdf` still carries the older colours until the deck is rebuilt.
Menindih: the "system UI stack" and "cool grey ground" lines of DESIGN.md (that file is not rewritten in this change; this record
wins where they differ). Rollback: `git revert` the JC11 commit and run
`brokensince report` + `python3 -m brokensince.siteshots` (+ `--readme`).

## D39: A separate fix arm, accepted by the harness, never by the agent (7 Dec 2026)
JC12b. A juror asked for something technically harder than triage. The fix arm is a new module (`brokensince/fix.py`,
`brokensince fix <issue> | build | run | summary`); the triage prompt, the triage tool schema, the frozen sets and the published
run are untouched. It starts from a failing test the harness already proved and SIE's likely-location files (JC12a). A separate
Claude session (same model as triage, config `[fix]`) has five tools of its own: read and search the installed pandas source of the
reported release, edit non-test `.py` files under `pandas/` on a copy, run the checks, finish. The pandas wheel ships `pandas/tests`,
so nothing is compiled; compiled modules cannot be patched and the prompt says so.
Acceptance belongs to the harness: the patched files are mounted read-only over the installed ones in the same sandbox command as
every other run, and (1) the failing test must pass on the reported release, (2) the nearest pandas test module (SIE Score's first
similar test that exists in that release) must have no failure that the unpatched run of the same module lacks. The harness runs
both checks again after the agent finishes, whatever the agent said. pandas' `conftest.py` imports hypothesis, so module runs use
an env with it; `[sandbox] module_packages` allows it for those envs only (the triage envs are unchanged).
The 18 candidates were named in the plan before the run and frozen as `eval/fix-20261207.json` (new FROZEN.json entry). One
smoke run of #71567 went to the cache before freezing; it is not used. The upstream fix's files are recorded next to each patch but
never shown to the agent. "Accepted" means two checks passed, not that the patch is right: no pandas maintainer has reviewed any of
them, and none is sent anywhere (no push, no pull request, no comment).
Rollback: `git revert` the JC12b commit; nothing else reads `eval/results/fix-*`.

## D40: Deck v4 stays at 12 slides; the two #71567 slides become one (7 Dec 2026)
JD3 asked for two new slides after the measured slide ("Where is the bug?" and "A patch the harness accepts"), which would make 13.
The submission check allows at most 12 slides (`dek_slaid_maks`, enforced by both the deck engine and the hand-in gate), so one
slide had to go. "One real run: #71567" and "Checks its own work" told one story about the same issue; they are now one slide,
"One real run: #71567, checked by the harness", with the release-strip picture (the proof) and the record's key line ("203 fields
from regex, 47 from SIE"). The record table picture (`docs/img/deck-record-71567.png`) stays in the repository, unused by the deck.
The four SIE model names sit on "How it works" as bullet lines, not a table: the deck engine has no table type.
Rollback: `git revert` the JD3 commit and re-upload `docs/deck.pdf` to the `demo-20261201` release.

## D41: Site shows the fix arm only where the harness accepted the patch (7 Dec 2026)
Case pages carry the "Patch the harness accepted" block only for the 16 accepted patches. The 2 patches that were not accepted are
listed in `eval/results/fix-20261207/summary.md`, which the index links, so a case page never shows a patch the harness rejected
as if it were accepted. The four SIE model names sit under "How a result counts" on the index, where a reader looking for how
SIE is used finds them. The list is read from the published run's `meta.json`, so it cannot drift from the run. The screenshot under
"Cases" opens the full-size image (a jury saw 1632 px shown at 358 px on a phone); the case page stays one tap away in the caption.
Rollback: `git revert` the JD4 commit and run `uv run brokensince report`.

## D42: The repository plays video v4 from the site; YouTube keeps v3 (7 Dec 2026)
v4 (171 s) adds the fix arm and puts the significant numbers first. Only the author can upload to YouTube and edit the form, so the
repository links the copy that Pages serves (`media/demo.mp4`, the same file as `video/demo.mp4`). YouTube and the form keep v3
(137 s), and the README says that the form links an earlier cut without the patch. `[site] youtube` is empty because the caption
says "Also on YouTube" for a copy of the same video, and v3 is not a copy of v4. If the author uploads v4: set `[site] youtube`,
put the new link in the README link line, and run `brokensince report` + `pakej dek`.
The fix-arm scene is replayed from the result file and is labelled that way. It is not a new recording: a new run could give a
different patch than the published, measured one.
Rollback: `git revert` the JD6 commit, run `uv run brokensince report`, and upload the reverted `video/demo.mp4` and
`docs/deck.pdf` to the `demo-20261201` release.

## D43: YouTube and the form now carry the same video as the site (7 Dec 2026)
Menindih: D42 (YouTube keeps v3). v4 was re-rendered off-host with the same layout and timings (169.2 s, V3-V5 pass); the end
card no longer carries the small label line. That file was uploaded Unlisted (https://youtu.be/MdvF7RIyk3s) and the form's Demo
field now links it, so the form, README, deck and site show one video. `[site] youtube` is set, the README link line names it.
v3 (g3m6J5AbEgU) stays online, not deleted.
Rollback: put g3m6J5AbEgU back in the form and the README line, empty `[site] youtube`, `git revert` this commit, `brokensince report`.

## D44: A published image re-runs the demo proof with no clone and no key (7 Dec 2026)
`docker run --rm --network none ghcr.io/aimanmalib/brokensince` runs `brokensince verify 71567`. The image is itself the sandbox:
with `BROKENSINCE_SANDBOX=local` the committed test runs in a child interpreter (user 65534, only the pandas env on its path, no
inherited environment) instead of a nested `docker run`, which would need the host's docker socket. The three pandas releases
the #71567 result claims something about are installed at build time, so the default command needs no network. Other issues
(`... verify <issue>`) install their releases from PyPI first. `.dockerignore` lets in only code, config, locales and `eval/`:
no `state/`, no `.env`. The verdict rules, the sha256 check and the release list are the same code as `uv run brokensince verify`.
Workflow `image` pushes `latest` + the commit sha, then pulls the sha tag on a fresh runner with no login and runs the line above.
Rollback: delete `Dockerfile`, `.dockerignore`, `.github/workflows/image.yml`, the README line, and `git revert` this commit; the
default `docker` sandbox path is unchanged.

## D45: The deck and the site show the one-line Docker run and the human-approved action (7 Dec 2026)
A judge reading only the deck or the site did not see the two things added on 7 Dec (D44 image, sandbox `/approve` → PR #3).
The deck keeps the 12-slide ceiling of the packaging engine, so "One real run: #71567" was folded into slide 2 (its harness rule)
and slide 8 (its release strip is in the three-cases card); its place goes to "A person approves, then the agent acts", with the
last frame of the sandbox's 61 s recording. Slide 1 now states the problem and the headline number and carries the Docker line;
the last slide leads with it. On the site, "Try it" leads with the Docker line and "Safety" links PR #3 (`[site] approve_demo_url`).
The video is unchanged: a new segment needs new narration, a remote render, a new upload and a form edit in the last hours.
Rollback: `git revert` this commit and rebuild with `python3 -P -E ~/hackathon/pakej dek .` and `uv run brokensince report`.

## D46: Video v5 shows the Docker run, the human approval and the headline number early (7 Dec 2026)
Judge pass 21:53 MYT: the video did not show (a) the one-line Docker run, (b) the `/approve` → PR #3 demo, and the headline
number (50/95 vs 21/95) came only at the end. v5 = v4 unchanged plus a card with 50/95 vs 21/95 over the opening frames
(0.5–15 s) and a 21.8 s segment before the end card: the real `docker run --rm --network none ghcr.io/aimanmalib/brokensince`
(recorded in a clean Depot sandbox, real time, PROVEN), then the sandbox's recorded `/approve` run (retimed, labelled "shown
faster"). Two new narration lines in the same voice as v4. 191 s: the rules set no length (hand-in guide), the target was ≤ 3:30.
Built off the host by `video/v5/jalan.sh` (inputs and retime anchors in its header). New Unlisted upload
https://youtu.be/_Jm30l25yRs; the form's Demo field, README, README.ms, deck and site link it. v4 (MdvF7RIyk3s) stays online.
`video/srt.py` would rebuild `demo.srt` from `index.html` without the v5 lines: do not run it for v5.
Menindih: D43 (form + README link v4).
Rollback: put https://youtu.be/MdvF7RIyk3s back in the form's Demo field, `git revert` this commit, run
`uv run brokensince report` + `python3 -P -E ~/hackathon/pakej dek .`, and upload the reverted `video/demo.mp4` and `demo.srt`
to release `demo-20261201`.

## D47: Fresh-judge pass fixes text only (7 Dec 2026)

A review as a new judge (README, deck, video, site, form, sandbox, `docker run` on a clean Depot machine) found and fixed:
the last narrated line (3:03.7 to 3:08.8) had no caption in `video/demo.srt` (two cues added by hand, times from the voice;
`srt.py` still must not be run, D46); pandas #71953 now answers 404, so `[site] deleted_issues` shows it as text on the #72490
case pages; README item 6 says the 61 s recording is of a 95 s run (`demo.cast` ends at 94.4 s); README.ms no longer calls
duplicate search the strongest number (the headline is 50/95) and says the CI `verify` job does use docker.
Not changed: the site hero still leads with 28 vs 12 (true, and the README screenshot shows it).
Rollback: `git revert` this commit, `uv run brokensince report`, upload the reverted `demo.srt` to release `demo-20261201`.

## D48: README and deck name the MCP interface, not one client (9 Dec 2026)
The MCP server works with any MCP client, so the README and the deck say «any MCP client» and give `claude mcp add …` as one example. `AI_USAGE.md` is gone: the event guide does not ask for it and nothing linked to it; the test that read it now checks README and README.ms only. The submitted video is unchanged. Rollback: `git revert` the two D48 commits.

## D49: The final-round kit lives in `final/`; submitted material stays frozen (13 Dec 2026)
BrokenSince is a finalist. The talk material (deck, FAQ, fresh evidence, silent product tour) goes in `final/`, next to the
submitted material, which does not change: the hand-in form links `docs/deck.pdf` and video v5, so `deck/`, `docs/deck.pdf`,
`video/`, `site/`, `eval/` and the product code stay as handed in. Files under `final/` are public, in English, and cite a
repository file for every number. Spoken notes go in `final/private/`, which `.gitignore` keeps out of the repository.
Rollback: `git rm -r final/` and drop the `final/private/` line from `.gitignore`.

## D50: Final-round kit complete; README gets one link line (13 Dec 2026)
`final/` now holds the eight-slide deck (`final/deck.pdf`, 8 pages, built from `final/deck/kandungan.json`), the answers
to eight likely questions with file:line evidence (`final/FAQ.md`), a 78-second silent product tour
(`final/media/ui-tour.mp4`, no audio stream), the signed image record (`final/evidence/image.md`: digest
`sha256:44aa5971…`, one build-provenance attestation) and the clean-machine re-run (`final/evidence/verify-all-20261213.md`:
48 of 48 `PROVEN` on two fresh machines). The spoken notes stay in `final/private/`, outside the repository. `README.md`
gets one line under the existing links ("Final round: deck (PDF) · FAQ"); the submitted deck, video and site are unchanged.
Rollback: delete that README line; `final/` rolls back with D49.

## D51: FAQ line references are checked against the text they cite (13 Dec 2026)
The D50 link line moved every `README.md` line after line 13 down by two, so the FAQ references pointed two lines early.
Every `README.md:N` with N ≥ 14 in `final/FAQ.md` is moved by two and checked by hand; `final/README.md:8-11` becomes
`9-12` (it was one row off). `tests/test_final_faq_refs.py` now fails when a cited line no longer holds the numbers in the
reference's note (or, for a note without numbers, any of its words); it reports 7 problems on the D50 FAQ. `README.ms.md`
gets the same final-round line in Malay. Rollback: revert this commit.
