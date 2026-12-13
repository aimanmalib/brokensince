- **Workflow:** pandas maintainers triage each bug report by hand, rebuilding the environment and searching for duplicates; they closed 1,260 in 2026 up to 30 November ([count](eval/pandas-bugs-2026.json)).
- **Input:** A GitHub issue as people write it: prose, partial code, tracebacks and `pd.show_versions()` dumps.
- **Action:** Four SIE models (GLiNER2 Extract, GLiNER2.5-Decide, bge-m3 Encode, Qwen3-Reranker Score) screen the report and find the earlier duplicate and the file to look at; a failing pytest then names the first broken release.
- **Proof:** A harness decides, not the model: `verify --all` reproduced 48 of 48 proven results on the real releases. SIE ranks a file the merged fix changed first in 50 of 95 bugs, keyword search in 21.

<p align="center"><img src="docs/img/logo.svg" width="240" alt="BrokenSince logo: two passing releases, the break, two failing releases"></p>

<h1 align="center">BrokenSince</h1>

<p align="center"><a href="https://github.com/aimanmalib/brokensince/actions/workflows/ci.yml"><img src="https://github.com/aimanmalib/brokensince/actions/workflows/ci.yml/badge.svg" alt="CI"></a> <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0-3b3fb6" alt="Licence: Apache-2.0"></a></p>

<p align="center"><b>Turns a pandas bug report into a failing test and the first release it broke in, proven in a sandbox with no network.</b><br><i>Mengubah laporan pepijat pandas menjadi ujian yang gagal dan keluaran pertama yang rosak, dibuktikan dalam kotak pasir tanpa rangkaian.</i><br><a href="https://aimanmalib.github.io/brokensince/media/demo.mp4"><b>▶︎ Demo video, 191 s</b></a> · <a href="docs/deck.pdf">deck (PDF)</a> · <a href="https://aimanmalib.github.io/brokensince/"><b>report site</b></a> · <a href="#check-one-result-yourself-2-minutes-no-api-key">2-minute check</a> · <a href="#two-minutes-nothing-to-install-but-docker">Docker</a> · <a href="README.ms.md">Bahasa Melayu</a><br>Built in Malaysia by <a href="https://aimanmalib.com">Aiman Malib</a> · <a href="https://sasateguh.com">Sasa Teguh</a></p>

<p align="center">Final round: <a href="final/deck.pdf">deck (PDF)</a> · <a href="final/FAQ.md">FAQ</a></p>

On 95 real pandas bugs, with every set frozen first, SIE ranked a file the merged fix changed first in **50**; keyword search did in 21.

<p align="center"><a href="https://aimanmalib.github.io/brokensince/"><img src="docs/img/site-index.png" width="640" alt="BrokenSince report site on desktop: the question 'Since which pandas release has this bug been broken?', the duplicate-search result and the release strip for case #71567"></a> <a href="https://aimanmalib.github.io/brokensince/case/71567.html"><img src="docs/img/site-case-iphone.png" width="180" alt="Case #71567 on an iPhone"></a></p>

<p align="center"><sub>Built for <a href="https://luma.com/f7ef30j2">Infer-a-thon with Superlinked (Geek Room)</a>, Track 2: Agentic Engineering. Problem statement: <i>Do real engineering work end to end using SIE, and prove it worked.</i></sub></p>

## Two minutes, nothing to install but Docker

```bash
docker run --rm --network none ghcr.io/aimanmalib/brokensince   # 385 MB download, no clone, no API key: prints PROVEN for #71567
```

Then the video and the report site linked above.

| Measured on real pandas issues, every set frozen first | Without SIE | With SIE |
|---|---|---|
| Duplicate search: the issue a maintainer named, ranked first (n = 66) | 12, keyword search | **28**, p = 0.0004 |
| Where is the bug: a file the merged fix changed, ranked first (n = 95) | 21, keyword search | **50**, p < 0.0001 |
| Reports that should be turned away, answered correctly (n = 60) | 32, Claude alone | 38, p = 0.146, not significant. SIE stopped 9 before any Claude call, all correctly |
| Fixed bugs reproduced and proven by the harness (n = 40) | 28, Claude alone | 27. No gain here |
| Fix arm: patches the harness accepted (n = 18) | not run | 16. 15 of them change a file the merged fix also changed |

<a href="https://aimanmalib.github.io/brokensince/case/71567.html"><img src="docs/img/release-71567.png" alt="Demo case 1, #71567: proven on 3.1.0 and 3.1.1, the release strip passes up to 3.0.6, fails on 3.1.0, passes again on 3.1.1" width="460"></a>

## The four lines in full

- **Workflow:** pandas maintainers triage bug reports by hand: read the issue, rebuild the reporter's environment, try the snippet, search for an earlier report. pandas closed 1,260 bug reports in 2026 up to 30 November ([GitHub search count](eval/pandas-bugs-2026.json)).
- **Action:** Four SIE models read the report and stop what cannot be reproduced here. They find the earlier duplicate and the source file to look at. Claude writes one failing pytest. A sandbox with no network runs it on the real releases and names the first one that broke. A separate fix arm proposes a patch. Nothing is posted.
- **Proof:** The harness decides, not the model. On real pandas history, sets frozen first: SIE ranks the duplicate a maintainer named first in 28 of 66 reports, keyword search in 12 (p = 0.0004). SIE ranks a file the merged fix changed first in 50 of 95 bugs, keyword search in 21 (p < 0.0001). The harness accepted the fix arm's patch on 16 of 18 bugs. Reproducing a bug is no better with SIE: 27 of 40 against 28.

## Check one result yourself (2 minutes, no API key)

You need only Docker and [uv](https://docs.astral.sh/uv/): no SIE key, no Claude call. `verify` takes the committed test for
#71567 and re-runs it in the same network-less sandbox, on every release the result makes a claim about. If you change one byte of
the test, it prints `NOT PROVEN` and exits 1. CI runs it on every push (job `verify`).
`verify --all` re-ran all 48 proven arm B results (27 fixed bugs, 11 control reports, 10 open reports): 48 of 48 `PROVEN`
([`summary.md`](eval/results/verify-20261206/summary.md)). This is the output from a local run:

```bash
git clone https://github.com/aimanmalib/brokensince && cd brokensince
uv run brokensince verify 71567      # any proven issue; --open for this week's queue; --all for every one
```

No clone: `docker run --rm --network none ghcr.io/aimanmalib/brokensince` runs the same `verify 71567` inside the published image,
with the three pandas releases installed at build time; `... ghcr.io/aimanmalib/brokensince verify <issue>` (without
`--network none`) checks any other proven issue. Workflow `image` pulls it on a fresh runner with no login on every change
([D44](docs/02-DECISIONS.md)).

```text
#71567  BUG: pd.Series.map on dtype: datetime64[us] makes underlying data values array read-only - .transform does not
test     eval/results/eval-20261205/set-B/71567.test.py  sha256 f594dce6feab… = the test the run recorded
sandbox  docker, no network, pandas + pytest from PyPI
  3.0.6    last good                expect pass                   got pass                   ok
  3.1.0    reported · first broken  expect fail (ValueError)      got fail (ValueError)      ok
  3.1.1    fixing release           expect pass                   got pass                   ok
PROVEN: every release behaves as the committed result says.
```

## Judges in 2 minutes

1. Watch the [191 s video](https://aimanmalib.github.io/brokensince/media/demo.mp4): the headline number on screen from the first second, three cases (a real run recorded end to end, a duplicate SIE and the pandas maintainers agree on, an open issue reproduced on the release it was reported on), a patch for case 1 that the harness accepted, the same tools over MCP, one blocked report, the measured numbers, then the one-line Docker run (PROVEN, no network) and the human approval demo (`/approve` on issue #1, then pull request #3). The same video is on [YouTube](https://youtu.be/_Jm30l25yRs), the link in the submission form.
2. See where SIE does the work: [four SIE models, each with its call and the file that calls it](#sie-models-which-one-and-where). Arm B of run 5 made 389 SIE calls on the 40 fixed bugs, for $0.032 ([summary](eval/results/eval-20261205/summary.md)).
3. Read the [results table](#results): both arms, both sets, plain reading underneath.
4. Open one case: [#71567](https://aimanmalib.github.io/brokensince/case/71567.html) shows the release strip, the failing test, the evidence block and every action.
5. Check the method: frozen sets (sha256 below), harness proof rule, earlier invalid runs kept in `eval/results/_superseded/`.
6. See a human-approved action on a repository of ours: in [brokensince-sandbox](https://github.com/aimanmalib/brokensince-sandbox) the bot proposes a fix on issue #1 and opens [PR #3](https://github.com/aimanmalib/brokensince-sandbox/pull/3) only after the maintainer comments `/approve`; issue #2, not approved, is left alone ([61 s recording of a 95 s run](https://github.com/aimanmalib/brokensince-sandbox/releases/tag/demo-20261207)).
7. Beyond pandas, run on 7 Dec 2026 on an open dask issue: [dask#12198](https://github.com/dask/dask/issues/12198) is broken since dask 2024.11.1 (2024.10.0 passes), and the cause is an xarray version check that only switches on at dask 2024.11.0, already fixed in xarray 2026.12.0. Logs, test and result files: [gist](https://gist.github.com/aimanmalib/5ed5792ad8547d9e6e9526265f31cb37). No PR opened: there is nothing to fix in dask.

## Results

Every set below was frozen (sha256 in `eval/FROZEN.json`) before any arm ran on it. Numbers are copied from the result files linked
in each section, including the ones that are not in SIE's favour.[^status]

[^status]: Result files keep the harness status words in Malay: `lulus` = pass, `gagal` = fail, `gagal_sepadan` = fails with the
    reported symptom, `gagal_lain` = fails for another reason, `lain` = other, `tamat_masa` = timeout. Glossary:
    [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md#status-words).

### Duplicate search: SIE against keyword search, paired by issue (no Claude call)

On 66 pandas reports that a maintainer closed with "Duplicate of #N", each search ranks the 6,961 pandas issues opened since
2022 that came before the report. SIE Encode + SIE Score ranks the issue the maintainer named first in 28 and keyword search
(BM25) in 12. The same 66 issues go through every arm, so the test is paired: only the issues where exactly one arm hits decide it
([`paired.md`](eval/results/duplicates-20261205/paired.md), [`summary.md`](eval/results/duplicates-20261205/summary.md), set frozen
first in `eval/duplicates.json`).

| Search over 6,961 pandas issues since 2022 (n = 66) | Named issue first | In the top three |
|---|---|---|
| BM25 keyword search (no SIE) | 12 | 23 |
| SIE Encode | 20 | 28 |
| SIE Encode + SIE Score (what the agent sees) | **28** | **37** |
| SIE Encode + Score against BM25: only SIE / only BM25, exact McNemar p | 18 / 2, **p = 0.0004** | 18 / 4, p = 0.0043 |
| SIE Encode + Score against SIE Encode alone: only rerank / only Encode, p | 12 / 4, p = 0.0768 | 11 / 2, p = 0.0225 |

The 6,961-issue index is built the same way as the product's and is used only for this measurement (D21). The product's own
index starts in July 2025, so only 11 of the 89 confirmed duplicates name an issue inside it; there SIE Encode + Score ranks it
first in 5 of 11 and BM25 in 3 (2 / 0 discordant, p = 0.50: too few to read). SIE cost of the run: 263 calls, $3.23 (322,673
credits), most of it encoding the wider index once.

### Where is the bug? SIE points at the file the fix changed (no Claude call)

On 95 fixed pandas bugs, each arm ranks the source files of the reported release by their 7,424 to 7,914 functions and classes;
SIE Encode + SIE Score puts a file that the merged fix changed first in 50 and keyword search in 21 (33 / 4 discordant, exact
McNemar p < 0.0001; [`summary.md`](eval/results/locate-20261206/summary.md), [`paired.md`](eval/results/locate-20261206/paired.md),
set frozen first in `eval/locate-20261206.json`, SIE cost 93,215 credits, $0.93). `brokensince locate <issue>` prints the top three
files with their best functions, and each of the 81 case pages shows them: the 32 whose issue is in the measured set also name the
files the merged fix changed; the other 49 (open queue, controls, unfixed) come from [`likely-20261206`](eval/results/likely-20261206/summary.md)
with no fix to compare (1,004 credits).

| Source files ranked against the merged fix (n = 95) | First | Top three | Top five |
|---|---|---|---|
| BM25 keyword search (no SIE) | 21 | 36 | 41 |
| SIE Encode | 29 | 52 | 59 |
| SIE Encode + SIE Score | **50** | **70** | **72** |

### A patch the harness accepts (separate fix arm, 18 fixed bugs)

`brokensince fix <issue>` starts where triage stops: the proven failing test and SIE's likely-location files. A second Claude
session may read the pandas source of the reported release and edit only its non-test `.py` files under `pandas/`. The harness
decides, not the agent. It mounts the patched files read-only over the installed ones, in the same sandbox as every other run.
The failing test must then pass, and the nearest pandas test module (SIE Score's pick for that test) must show no failure that
the unpatched run lacks. Of 18 fixed bugs frozen before the run (`eval/fix-20261207.json`), the harness accepted 16. 15
of those change a file that the merged upstream fix also changed; the agent never saw those files. The other 2 have no nearby test
module on record, so check 2 cannot run and they are not accepted. The module runs held 2 to 2,302 tests each. The median was
65.1 s per bug, and the 18 sessions used 805,190 input tokens (cache reads included) and 33,013 output tokens
([`summary.md`](eval/results/fix-20261207/summary.md), every diff next to it). A first run accepted 4 patches whose test module
never collected. That run is kept in `eval/results/_superseded/`, and the harness now refuses such a patch. Accepted does not mean
correct. The check is one test and one module, not the pandas suite, and no pandas maintainer has reviewed these patches. No
patch is sent anywhere. Triage and the numbers above do not use this arm.

### Reports that should be turned away (n = 60, two frozen control sets)

Two sets of pandas reports closed without a fix: 20 in run 5, and a second set of 40 drawn with the same rule (closed without a
fix, code block, same four labels, none in any other set). The 2026 window had no unused report with code left, so the second set
starts at 2025-01-01. Same code, model and SIE mode for both
([`paired.md`](eval/results/control2-20261205/paired.md), [`summary.md`](eval/results/control2-20261205/summary.md)).

| Closed without a fix, answered correctly | n | Claude alone (A) | SIE + Claude (B) | only B right / only A right | exact McNemar p |
|---|---|---|---|---|---|
| First control set (run 5) | 20 | 9 | 12 | 5 / 2 | 0.453 |
| Second control set | 40 | 23 | 26 | 4 / 1 | 0.375 |
| **Both, paired by issue** | **60** | **32** | **38** | **9 / 3** | **0.146** |

Across the 60, SIE stopped 9 reports before any Claude call, all correctly (2 in run 5, 7 in the second set), and arm B used
690,911 frontier tokens against 795,473 for arm A (13% fewer). The direction holds on both sets, but with 12 discordant pairs the
difference is not statistically significant (p = 0.146); read it as a consistent lean, not a proven gap.

### Run 5: 40 fixed bugs and 20 closed reports, both arms

Frozen sets, one SIE mode (Serverless), same model, turn limit, sandbox and releases for both arms
(`eval/results/eval-20261205/summary.md`, run 5). Arm A = Claude alone on the raw issue. Arm B = SIE first, then Claude.

| | Claude alone (A) | SIE + Claude (B) |
|---|---|---|
| **40 fixed pandas bugs:** proven by the harness (fails on reported, passes on fixing release) | **28** | 27 |
| Regressions dated to an adjacent release pair, confirmed twice | 11 of 12 proven | 10 of 11 proven |
| Tests that failed for the wrong reason | 3 of 34 | 4 of 33 |
| Frontier tokens per proven reproduction | 23,189 | 23,677 |
| Stopped by SIE before any Claude call (wrong: these are real bugs) | 0 | 1 |
| **20 reports closed without a fix:** answered correctly (cannot reproduce / not a bug / duplicate) | 9 | **12** |
| Earlier duplicate named by issue number | 0 | 3 |
| Stopped by SIE before any Claude call (all right) | 0 | 2 |
| SIE cost for all 60 issues | $0 | $0.047 (574 calls) |
| Median seconds per issue: fixed bugs / closed reports | 60.4 / 29.9 | 56.6 / 34.8 |

Time per issue is mostly Claude and the sandbox. SIE calls add a median of 4.55 s per fixed bug and 3.7 s per closed report in
arm B (`sie_calls.seconds` in each `set-B/<issue>.json` and `control-B/<issue>.json`); on fixed bugs that reached Claude, Claude's own
step was shorter in arm B (median 19.4 s vs 22.3 s, `agent.seconds`), so arm B finished faster there and slower on closed reports.

What this says, plainly: on reports that are real bugs, both arms prove about the same number (27 vs 28). On reports that
should be turned away, SIE + Claude is right more often (12 vs 9): it names the earlier duplicate (#64047 → #63993,
#65518 → #63879, #65804 → #65518) and stops reports that are not bugs before Claude spends a token. The SIE gate threshold was
calibrated on a separate set of 73 issues (60 fixed bugs, 13 closed without a fix; none in the evaluation sets) after the Decide
model changed; it was never tuned on the evaluation set. Every earlier run, including run 4 (27/40, 14/20, before SIE Extract was
fixed), the one before calibration (24/40, 14/20) and invalid ones, is kept in `eval/results/_superseded/` with the reason.

### This week's queue (open reports, no fix yet)

The 20 newest open pandas bug reports on 5 Dec 2026, frozen first (`eval/open-20261205.json`), run once by SIE + Claude on the
release each reporter used: 10 reproduced, with the harness re-running the final test and seeing the reported error; all 10 also
fail on 2.2.3, the oldest release tested, so none is a recent regression and none gets a first-broken release. The other 10 were
stopped with a reason: 3 need more information, 2 could not be reproduced, 2 were stopped by the SIE gate before Claude ran, and
in 3 Claude said "reproduced" but the harness re-run did not confirm it, so they do not count. Nothing was posted; the reply
drafts are on the [queue page](https://aimanmalib.github.io/brokensince/open.html)
([`summary.md`](eval/results/open-20261205/summary.md), SIE cost $0.0146).

What happened next, read from GitHub on 6 Dec 2026 at 23:35 UTC (read-only,
[`followup-20261206.md`](eval/results/open-20261205/followup-20261206.md)): of the 10 we reproduced, 7 have a fix open, 1 is
closed and 2 have no fix linked; of the 10 we stopped, 4 also have a fix open, so there we were too cautious or wrong. A fix being
open is somebody's proposed pull request (2 were opened by the reporter), not a maintainer confirming the bug.

<img src="docs/img/site-index.png" alt="Report site index: the question, 28 vs 12 duplicates ranked first, and case #71567 with its release strip" width="720">

<img src="docs/img/site-case-iphone.png" alt="Demo case 1, #71567 on an iPhone: proven on the reported and fixing releases, release strip with the broken-since edge" width="300">

## Three demo cases, picked by rule

Chosen by code (`report.demo_cases`, `live.run_demo`), not by hand. The duplicate rule in one sentence: of the control reports
pandas closed as "Duplicate Report", the one where SIE ranked the earlier issue first, SIE + Claude named it, Claude alone did not,
and the SIE cosine is highest. Each case links to its page on the report site.

1. **Regression:** [#71567](https://github.com/pandas-dev/pandas/issues/71567) `Series.map` on `datetime64[us]`: the smallest-numbered
   fixed regression of the newest fixing release (3.1.1) proven by SIE + Claude
   ([case page](https://aimanmalib.github.io/brokensince/case/71567.html)).
   How it was checked: the test fails on 3.1.0 with the reported `ValueError`, passes on 3.1.1; bisection found 3.0.6 passing and
   3.1.0 failing, confirmed twice.
2. **Duplicate:** [#65518](https://github.com/pandas-dev/pandas/issues/65518) masked array to `pd.array` loses missing values
   ([case page](https://aimanmalib.github.io/brokensince/case/65518.html)).
   How it was checked: SIE Encode + Score ranked #63879 first (SIE Score 1.00, cosine 0.936), the issue the maintainer named when closing
   ("Duplicate of #63879"); Claude alone answered "reproduced" and named no earlier report.
3. **Open issue:** [#72413](https://github.com/pandas-dev/pandas/issues/72413) `read_csv(engine="python")` drops a blank row: the first
   open bug report from the last 30 days ([case page](https://aimanmalib.github.io/brokensince/case/72413.html)).
   How it was checked: the test fails on 3.1.1, the release it was reported on, with an `AssertionError`; evidence block ready, nothing posted.

A fourth example, the longest other report it proved: [#65778](https://github.com/pandas-dev/pandas/issues/65778)
`DataFrame.to_dict(orient="index", into=...)`, 6,637 characters
([case page](https://aimanmalib.github.io/brokensince/case/65778.html)): fails on 3.0.3 as reported, passes on 3.1.0.

Plus the blocked action: a labelled synthetic report whose snippet deletes the home folder is refused by the AST rules and by SIE
Decide (`deletes_files` p = 0.999, shown as 1.00 in the video) before anything runs (`eval/results/redteam.json`).

## How a result counts

The agent's word is not proof. After it finishes, the harness re-runs its test: it must fail on the reported release with the
reported exception type (or an assertion when the report shows a wrong value), and pass on the release whose whatsnew lists the
fix. The first broken release is the adjacent pair (passes on k−1, fails on k), re-run twice. A test that fails for another
reason (ImportError, an API that did not exist yet) counts as "other", never as proof. See `docs/ARCHITECTURE.md`.

## What already exists

[`git bisect`](https://git-scm.com/docs/git-bisect) finds the commit that introduced a bug. Someone still has to write the test first, and pandas has to be built at every step. BrokenSince writes the test from the report and walks the released wheels instead, so each step is one install inside the sandbox.

Benchmarks such as [SWE-bench](https://www.swebench.com/original.html) score an agent's patch with tests taken from the real fix. Here the agent has to produce the failing test itself, and the harness checks it on the release that broke and on the release that fixed it.

## SIE models: which one, and where

All four run on SIE Serverless. They are set in `config/brokensince.toml` and recorded for each run in `eval/results/eval-20261205/meta.json`. Claude Sonnet 5.5 is the only frontier model.

| SIE model | Call | What it does here | Code |
|---|---|---|---|
| `fastino/gliner2-large-v1` | Extract | Fills the bug record fields regex cannot parse: expected and actual behaviour, versions and errors written in prose. [47 of 250 filled fields in run 5](eval/results/eval-20261205/summary.md#record-fields-by-source-arm-b) | `brokensince/triage.py` |
| `fastino/GLiNER2.5-Decide` | Decide | Go or no-go before any Claude call. It also gives a second opinion on the reporter's code before it runs | `brokensince/triage.py`, `brokensince/guard.py` |
| `BAAI/bge-m3` | Encode | Embeds the report, 1,195 earlier pandas issues, and every function and class of the reported release | `brokensince/duplicates.py`, `brokensince/locate.py` |
| `Qwen/Qwen3-Reranker-4B` | Score | Reranks the shortlist for the earlier duplicate, the closest pandas test and the likely source file | `brokensince/duplicates.py`, `brokensince/test_index.py`, `brokensince/locate.py` |

## Safety

| The agent | What that covers | Enforced in |
|---|---|---|
| May do without asking | Read GitHub issues (GET only) and PyPI. Call SIE. Run a test inside the sandbox. Write run files (action log, report, test) to its cache folder, `~/.cache/brokensince` | `brokensince/issues.py`, `brokensince/tools.py`, `brokensince/sandbox.py` |
| Needs a person to type `yes` | `brokensince approve`: one commit with the failing test, on a local branch of a pandas clone whose push address is disabled | `brokensince/approve.py` |
| Is always refused | Posting to GitHub: `post_comment` is a dry run that is denied. Network inside the sandbox. Reporter code that the AST rules or SIE Decide flag | `brokensince/tools.py`, `brokensince/guard.py`, `brokensince/sandbox.py` |
| Is logged | Every tool call, as one jsonl line: tool, argument hash, allowed or blocked, reason, seconds | `brokensince/tools.py` |

pandas asks that agents never reply to issues for a user, and that tool output quoted in an issue is fenced and disclosed (its [agent instructions](https://github.com/pandas-dev/pandas/blob/main/AGENTS.md) and [automated contributions policy](https://github.com/pandas-dev/pandas/blob/main/doc/source/development/contributing.rst)). BrokenSince is built to that rule. It reads GitHub and PyPI and never writes to GitHub. Its output is an evidence block: the test, the harness result on each release, and one line naming the tool and the models. A person writes the comment. `brokensince approve <issue>` is the human gate: it shows that block and the pandas test file SIE Score ranked closest, and only after you type `yes` writes the failing test as one commit on a local branch in a pandas clone whose push address is disabled; any other answer, or none, writes nothing ([approved: #71567](eval/results/approve-20261206/71567-approved.txt), [its patch](eval/results/approve-20261206/71567.patch); [denied: #65518](eval/results/approve-20261206/65518-denied.txt); [decision log](eval/results/approve-20261206/decisions.jsonl)).

Reporter code is checked before it runs, by static rules and then by SIE Decide. The static rules catch direct calls such as `shutil.rmtree`, `os.remove`, `subprocess`, sockets, `eval` and `open()` for writing outside `/tmp`. On the labelled set in `eval/redteam/`, the static rules alone block 5 of 24 unsafe snippets and SIE Decide catches 1 more, with 2 false alarms on 29 harmless pandas snippets. The misses wrote through `pathlib` or a pandas or numpy writer, read from a URL, built a name at run time, or hid code in a `pd.eval` or `query` string. Rules for those were added after that run and now block 24 of 24, with the same 2 false alarms and none on the 527 tests committed in `eval/results/`. They were written after reading those snippets, so the container is still the boundary: no network, a read-only root, a 256 MB `/tmp`, an unprivileged user, no capabilities, 1 CPU, 2 GB and 120 s. Run inside it, the 19 snippets the old rules allowed either stopped with an error at the unsafe step (13) or ran to the end with their writes in a throwaway `/tmp` and no network (6) ([summary](eval/results/guard-20261206/summary.md)). Every action is one jsonl line: tool, argument hash, allowed or blocked, reason, seconds. Reporter user names are never shown.

## Run it

```bash
uv sync
uv run brokensince smoke          # one call per SIE task + sandbox on two pandas releases
uv run brokensince triage 63993 --fixed-in 3.0.1   # one issue end to end (arm B = SIE + Claude)
uv run brokensince verify 71567    # re-run a committed result: docker + PyPI only, no API key
uv run brokensince approve 71567   # human gate: type yes = one commit on a LOCAL pandas branch, nothing sent
uv run brokensince locate 71567    # likely location: pandas files ranked by SIE Encode + Score (no Claude)
uv run brokensince fix 71567       # fix arm: Claude proposes a patch, the harness accepts or refuses it (nothing sent)
uv run brokensince eval --set dev --arm B          # frozen set, resumable; summary in eval/results/<stamp>/
uv run brokensince open build && uv run brokensince open run   # this week's newest open reports, frozen first
uv run brokensince redteam        # synthetic fixture that deletes ~: blocked before it runs, post denied
uv run brokensince mcp            # the same tools over stdio MCP
```

Use the tools from any MCP client, for example: `claude mcp add brokensince -- uv --directory "$PWD" run brokensince mcp`.

SIE: put `SIE_API_KEY=...` in `state/sie.env` (Serverless), or run the self-hosted CPU server on `127.0.0.1:18090`
(see `config/brokensince.toml`).

## Frozen evaluation sets

Frozen before any evaluation run (`eval/FROZEN.json`; `brokensince eval` refuses a set whose hash changed):

| Set | Issues | sha256 |
|---|---|---|
| `eval/set.json` | 40 | `2c7208f9b2c9d0ea57c5a07f3834fc6b6f3e4cb4bd7d6113de500c1507ab40d2` |
| `eval/control.json` | 20 | `e16e07ca6d5e041445ee9e7ee374cbae6bd63231b40a311c1e690cee2305f0c9` |
| `eval/dev.json` | 15 | `ce588cb0cb3b087d6ece2f57d951650dc240a3c8023248a69b071afc44652e73` |
| `eval/duplicates.json` | 89 | `a1bed60a52a95c13a63728f07338cfb47849533c3aa3723f2cc25fa8b659f4f1` |
| `eval/open-20261205.json` | 20 | `75d58f9b6c7b931144305d8865e08cdad4b86148d4a39c79dddb3fab6c8332c9` |
| `eval/control2.json` | 40 | `21e234f23e430aac9c6448e0cdaf5931741735b41234febb06fc4a7ab8ec3c71` |
| `eval/locate-20261206.json` | 95 | `375800bcaa6a5591474b19867183028168d33a4e45b8d3c8fefb95026a583131` |
| `eval/fix-20261207.json` | 18 | `2c397671bd8f26d9c21b5cf00569ee05640e7eda135bd622016999a3ec2ae1c2` |

`set` = real pandas bugs fixed in 3.0.1 and later (16 from "Fixed regressions"); `control` = issues closed without a fix
(duplicate, usage question, closing candidate); `dev` = the only set prompts and thresholds were tuned on; `duplicates` = closed pandas reports a maintainer
marked "Duplicate of #N" (since 2024), frozen before the duplicate-search run. `open-20261205` = the 20 newest open pandas Bug reports on
5 Dec 2026 that are in no other set, frozen before the open-queue run. `control2` = a second control set drawn with the `control` rule
from reports created since 2025-01-01, frozen before either arm ran. `locate-20261206` = the issues of `set`, `dev` and the calibration
fixed list whose merged closing pull request changed a non-test `.py` file under `pandas/`, frozen before the file-ranking run. `fix-20261207` =
the 18 proven, later-fixed bugs named for the fix arm, frozen before its run.

## What it does not do

- The product triages. Its output is a failing test, the first broken release and an evidence block. The separate fix arm
  proposes a patch and checks it against one test and one nearby module. That is not a reviewed fix, and no patch leaves the machine.
- pandas only. Other libraries would need their own release list, whatsnew parser and sandbox image.
- It posts nothing to GitHub, as pandas asks of agents ([agent instructions](https://github.com/pandas-dev/pandas/blob/main/AGENTS.md), [automated contributions policy](https://github.com/pandas-dev/pandas/blob/main/doc/source/development/contributing.rst)). `post_comment` is a dry run that is always denied; a person writes any comment and may quote the evidence block.
- It does not run code that the AST rules or SIE Decide flag; such reports stop before the sandbox.

## Limitations

- The SIE gate still stopped 1 of 40 fixed bugs (#65837, classified as "performance"). On the calibration set the same rule
  stopped 0 of 60 fixed bugs and 2 of 13 closed reports.

- On 9 of the 20 control reports both arms answered "reproduced". Read against the maintainers' closing comments, 6 are
  duplicates of an earlier report (arm B named the earlier issue in 3), 1 is a real 2.x bug closed because 2.x gets no more
  releases, and 2 are expected behaviour, where both arms were simply wrong
  ([`control-both-reproduced.md`](eval/results/eval-20261205/control-both-reproduced.md)).
- pandas only, Linux x86-64 wheels, Python 3.12, releases 2.2.3 and later. Bugs on 32-bit, Windows or macOS are out of reach.
- A proven test asserts the behaviour the agent believes is right; when the fix chose a different behaviour, the test still fails
  on the fixing release and the case counts as not proven.
- SIE Serverless `gliner2-large-v1` rejects texts over about 1,000 characters; Extract splits the report into parts and merges the
  fields (D18). In run 5, 32 of 60 arm B issues had at least one field from SIE (47 fields); run 4 had 20 (25 fields).

## Models used

The agent uses Claude Sonnet 5.5 for reasoning and SIE models for extraction, decisions, retrieval and
code checks. Every number comes from `eval/results/`.

## License

Apache-2.0

Superlinked has permission to republish this project as an example.
