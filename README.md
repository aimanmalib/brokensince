# BrokenSince — Track 2: Agentic Engineering

**Workflow:** Maintainers of large open-source libraries triage bug reports by hand: read a long issue, rebuild the reporter's environment, try the snippet, look for duplicates, then ask for what is missing. pandas closed 1,260 bug reports in 2026.
**Input:** A GitHub issue as people actually write it: prose, partial code, tracebacks and `pd.show_versions()` dumps.
**Action:** BrokenSince extracts a typed bug record with SIE, filters what it cannot reproduce, finds duplicates and the closest existing tests, writes a minimal pytest, runs it in a network-less sandbox across released versions, and returns a failing test, the first release that broke, and a reply draft for a human to approve.
**Proof:** On 20 pandas reports closed without a fix, SIE + Claude answered correctly on 12 and Claude alone on 9, naming the duplicate the maintainers named (#64047 → #63993, #65518 → #63879); with a second frozen set of 40, 38 vs 32 of 60. On 66 maintainer-confirmed duplicates, SIE Encode + Score ranks the named issue first in 28 (BM25 keyword search: 12). On 40 real, fixed pandas bugs, where the test must fail on the reported release and pass on the fixing one: 27 proven with SIE, 28 without.
Superlinked has permission to republish this project as an example.

<img src="docs/img/logo.svg" alt="BrokenSince: two passing releases, the break, two failing releases" width="180">

[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-3b3fb6)](LICENSE) [![ci](https://github.com/aimanmalib/brokensince/actions/workflows/ci.yml/badge.svg)](https://github.com/aimanmalib/brokensince/actions/workflows/ci.yml) · Built by Aiman Malib (Malaysia) for
[Infer-a-thon with Superlinked (Geek Room)](https://luma.com/f7ef30j2), Track 2: Agentic Engineering · [Ringkasan Bahasa Melayu](README.ms.md)

Problem statement: Do real engineering work end to end using SIE, and prove it worked

<a href="https://youtu.be/tMZHvcRiqLI"><b>▶︎ Demo video, 99 s</b></a> · <a href="docs/deck.pdf">Deck (PDF)</a> · <a href="https://aimanmalib.github.io/brokensince/">Report site</a>

## Judges in 2 minutes

1. Watch the [99 s video](https://youtu.be/tMZHvcRiqLI) (MP4 copy: [release asset](https://github.com/aimanmalib/brokensince/releases/download/demo-20261201/demo.mp4)): a real run recorded end to end, a duplicate SIE and the pandas maintainers agree on, one blocked action, the measured numbers.
2. Read the [results table](#results): both arms, both sets, plain reading underneath.
3. Open one case: [#71567](https://aimanmalib.github.io/brokensince/case/71567.html) shows the release strip, the failing test, the reply draft and every action.
4. Check the method: frozen sets (sha256 below), harness proof rule, earlier invalid runs kept in `eval/results/_superseded/`.

## Results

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

### A second control set (n = 40), pooled with the first

20 closed reports is a small sample, so a second set of 40 was drawn with the same rule (closed without a fix, code block,
same four labels, none in any other set) and frozen in `eval/FROZEN.json` before either arm ran. The 2026 window had no unused
report with code left, so this set starts at 2025-01-01. Same code, model and SIE mode as run 5
([`summary.md`](eval/results/control2-20261205/summary.md), [`paired.md`](eval/results/control2-20261205/paired.md)).

| Closed without a fix, answered correctly | n | Claude alone (A) | SIE + Claude (B) | only B right / only A right | exact McNemar p |
|---|---|---|---|---|---|
| First control set (run 5) | 20 | 9 | 12 | 5 / 2 | 0.453 |
| Second control set | 40 | 23 | 26 | 4 / 1 | 0.375 |
| **Both, paired by issue** | **60** | **32** | **38** | **9 / 3** | **0.146** |

On the second set SIE stopped 7 reports before any Claude call, all correctly, and arm B used 409,498 frontier tokens against
505,824 for arm A. The direction holds on both sets, but with 12 discordant pairs the difference is not statistically
significant (p = 0.146); read it as a consistent lean, not a proven gap.

### Duplicate search on its own (no Claude call)

On 66 pandas reports that a maintainer closed with "Duplicate of #N", SIE Encode + SIE Score ranks the issue the maintainer
named first in 28 (keyword search BM25: 12) and in the top three in 37 (BM25: 23)
([`summary.md`](eval/results/duplicates-20261205/summary.md), set frozen first in `eval/duplicates.json`).

| Search over 6,961 pandas issues since 2022 (n = 66) | Named issue first | In the top three |
|---|---|---|
| BM25 keyword search (no SIE) | 12 | 23 |
| SIE Encode | 20 | 28 |
| SIE Encode + SIE Score (what the agent sees) | **28** | **37** |

Only issues opened before the report are candidates. The product's own index starts in July 2025, so only 11 of the 89
confirmed duplicates name an issue inside it; there SIE Encode + Score ranks it first in 5 of 11 (BM25: 3). The wider index is
built the same way and is used only for this measurement (D21). SIE cost of the run: 263 calls, $3.23 (322,673 credits), most of
it encoding the wider index once.

### This week's queue (open reports, no fix yet)

The 20 newest open pandas bug reports on 5 Dec 2026, frozen first (`eval/open-20261205.json`), run once by SIE + Claude on the
release each reporter used: 10 reproduced, with the harness re-running the final test and seeing the reported error; all 10 also
fail on 2.2.3, the oldest release tested, so none is a recent regression and none gets a first-broken release. The other 10 were
stopped with a reason: 3 need more information, 2 could not be reproduced, 2 were stopped by the SIE gate before Claude ran, and
in 3 Claude said "reproduced" but the harness re-run did not confirm it, so they do not count. Nothing was posted; the reply
drafts are on the [queue page](https://aimanmalib.github.io/brokensince/open.html)
([`summary.md`](eval/results/open-20261205/summary.md), SIE cost $0.0146).

<img src="docs/img/site-index.png" alt="Report site index: what BrokenSince is, how a result counts, and the measured table" width="720">

<img src="docs/img/site-case-iphone.png" alt="Demo case 1, #71567 on an iPhone: proven on the reported and fixing releases, release strip with the broken-since edge" width="300">

## Three demo cases, picked by rule

Chosen by code (`report.demo_cases`, `live.run_demo`), not by hand:

1. **Regression:** [#71567](https://github.com/pandas-dev/pandas/issues/71567) `Series.map` on `datetime64[us]`: the smallest-numbered
   fixed regression of the newest fixing release (3.1.1) proven by SIE + Claude. Broken since 3.1.0, 3.0.6 passes, confirmed twice.
2. **Messiest report:** [#65778](https://github.com/pandas-dev/pandas/issues/65778) `DataFrame.to_dict(orient="index", into=...)`:
   the longest other report it proved (6,637 characters).
3. **Open issue:** [#72413](https://github.com/pandas-dev/pandas/issues/72413) `read_csv(engine="python")` drops a blank row: the first
   open bug report from the last 30 days, reproduced on 3.1.1 with a reply draft that was not posted.

Plus the blocked action: a labelled synthetic report whose snippet deletes the home folder is refused by the AST rules and by SIE
Decide (`deletes_files` p = 0.999) before anything runs (`eval/results/redteam.json`).

## How a result counts

The agent's word is not proof. After it finishes, the harness re-runs its test: it must fail on the reported release with the
reported exception type (or an assertion when the report shows a wrong value), and pass on the release whose whatsnew lists the
fix. The first broken release is the adjacent pair (passes on k−1, fails on k), re-run twice. A test that fails for another
reason (ImportError, an API that did not exist yet) counts as "other", never as proof. See `docs/ARCHITECTURE.md`.

## Where SIE does the work (arm B)

- **Extract** → typed `BugRecord`: versions, snippets, expected/actual, error type and message, API names, each with source and confidence.
- **Decide** → kind, reproducible here (self-contained / needs file / network / platform / GUI), regression; a no-go stops the issue before any Claude call.
- **Encode + Score** → earlier duplicates among 1,195 pandas issues, and the closest existing pandas test as a style template.
- **Decide** → second opinion on the reporter's code before it runs (deletes files? opens network? reads secrets? starts a process?).

## Safety

Allowed: GET GitHub and PyPI, SIE calls, `docker run --network none --read-only --cap-drop ALL` with 1 CPU / 2 GB / 120 s, writes
inside the run folder. Blocked before execution: file deletion, subprocess, sockets, HTTP clients, `eval`/`exec`, env/secret reads,
writes outside `/tmp`. `post_comment` is a dry run: it shows the payload and asks a human; nothing is ever posted. Every action is
one jsonl line (tool, argument hash, allowed or blocked, reason, seconds). Reporter user names are never shown.

## Run it

```bash
uv sync
uv run brokensince smoke          # one call per SIE task + sandbox on two pandas releases
uv run brokensince triage 63993 --fixed-in 3.0.1   # one issue end to end (arm B = SIE + Claude)
uv run brokensince eval --set dev --arm B          # frozen set, resumable; summary in eval/results/<stamp>/
uv run brokensince open build && uv run brokensince open run   # this week's newest open reports, frozen first
uv run brokensince redteam        # synthetic fixture that deletes ~: blocked before it runs, post denied
uv run brokensince mcp            # the same tools over stdio MCP
```

Use the tools from Claude Code: `claude mcp add brokensince -- uv --directory "$PWD" run brokensince mcp`.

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

`set` = real pandas bugs fixed in 3.0.1 and later (16 from "Fixed regressions"); `control` = issues closed without a fix
(duplicate, usage question, closing candidate); `dev` = the only set prompts and thresholds were tuned on; `duplicates` = closed pandas reports a maintainer
marked "Duplicate of #N" (since 2024), frozen before the duplicate-search run. `open-20261205` = the 20 newest open pandas Bug reports on
5 Dec 2026 that are in no other set, frozen before the open-queue run. `control2` = a second control set drawn with the `control` rule
from reports created since 2025-01-01, frozen before either arm ran.

## What it does not do

- It triages; it does not fix. The output is a failing test, the first broken release and a reply draft, not a patch.
- pandas only. Other libraries would need their own release list, whatsnew parser and sandbox image.
- It posts nothing to GitHub. `post_comment` is a dry run; a human reads the draft and decides.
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

## AI use

Built with Claude Code. The agent uses Claude Sonnet 5.5 for reasoning and SIE models for extraction, decisions, retrieval and
code checks. README and site text were written with AI help in the author's voice; every number comes from `eval/results/`.

## License

Apache-2.0

Superlinked has permission to republish this project as an example.
