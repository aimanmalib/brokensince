# BrokenSince — Track 2: Agentic Engineering

**Workflow:** Maintainers of large open-source libraries triage bug reports by hand: read a long issue, rebuild the reporter's environment, try the snippet, look for duplicates, then ask for what is missing. pandas closed 1,260 bug reports in 2026.
**Input:** A GitHub issue as people actually write it: prose, partial code, tracebacks and `pd.show_versions()` dumps.
**Action:** BrokenSince extracts a typed bug record with SIE, filters what it cannot reproduce, finds duplicates and the closest existing tests, writes a minimal pytest, runs it in a network-less sandbox across released versions, and returns a failing test, the first release that broke, and a reply draft for a human to approve.
**Proof:** The test must fail on the reported release with the reported error and pass on the release that fixed it. Measured with and without SIE on a frozen set of real, fixed pandas bugs (results land in `eval/results/`).

Problem statement: Do real engineering work end to end using SIE, and prove it worked

<img src="docs/img/logo.svg" alt="BrokenSince: two passing releases, the break, two failing releases" width="180">

[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-3b3fb6)](LICENSE) · Built by Aiman Malib (Malaysia) for
[Infer-a-thon with Superlinked (Geek Room)](https://luma.com/f7ef30j2), Track 2: Agentic Engineering · [Ringkasan Bahasa Melayu](README.ms.md)

> Status: in active build. The with/without-SIE comparison appears here when arm B has run on the frozen set.

## Results so far

Arm A (Claude alone, no SIE) on the frozen sets, from `eval/results/eval-20261130/summary.md`:

| | Eval set (40 fixed pandas bugs) | Control (20 closed without a fix) |
|---|---|---|
| Proven by the harness (fails on reported, passes on fixing release) | 28 / 40 |: |
| Regressions dated to an adjacent release pair, confirmed twice | 11 / 12 |: |
| Tests that failed for the wrong reason | 3 / 33 |: |
| Frontier tokens per proven reproduction | 22,779 |: |
| Answered correctly (cannot reproduce / not a bug / duplicate) |: | 9 / 20 |

Six of the 11 control misses are issues closed as duplicates: Claude alone reproduced the bug but could not know the earlier
issue. Arm B adds SIE duplicate search for exactly this.

<img src="docs/img/site-index.png" alt="Report site index: what BrokenSince is, how a result counts, and the measured table" width="720">

<img src="docs/img/site-case-iphone.png" alt="Case #64044 on an iPhone: proven on 3.0.0 and 3.0.1, release strip broken since 3.0.0 with 2.3.3 passing" width="300">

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

`set` = real pandas bugs fixed in 3.0.1 and later (16 from "Fixed regressions"); `control` = issues closed without a fix
(duplicate, usage question, closing candidate); `dev` = the only set prompts and thresholds were tuned on.

## Limitations

- pandas only, Linux x86-64 wheels, Python 3.12, releases 2.2.3 and later. Bugs on 32-bit, Windows or macOS are out of reach.
- A proven test asserts the behaviour the agent believes is right; when the fix chose a different behaviour, the test still fails
  on the fixing release and the case counts as not proven.
- SIE ran self-hosted on CPU with the small fallback models (disk budget on the build host, `docs/02-DECISIONS.md` D2, D5).

## AI use

Built with Claude Code. The agent uses Claude Sonnet 5.5 for reasoning and SIE models for extraction, decisions, retrieval and
code checks. README and site text were written with AI help in the author's voice; every number comes from `eval/results/`.

## License

Apache-2.0
