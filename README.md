# BrokenSince — Track 2: Agentic Engineering

**Workflow:** Maintainers of large open-source libraries triage bug reports by hand: read a long issue, rebuild the reporter's environment, try the snippet, look for duplicates, then ask for what is missing.
**Input:** A GitHub issue as people actually write it: prose, partial code, tracebacks and `pd.show_versions()` dumps.
**Action:** BrokenSince extracts a typed bug record with SIE, filters what it cannot reproduce, finds duplicates and the closest existing tests, writes a minimal pytest, runs it in a network-less sandbox across released versions, and returns a failing test, the first release that broke, and a reply draft for a human to approve.
**Proof:** The test must fail on the reported release with the reported error and pass on the release that fixed it. Measured with and without SIE on a frozen set of real, fixed pandas bugs (results land in `eval/results/`).

Problem statement: Do real engineering work end to end using SIE, and prove it worked

> Status: in active build. Numbers appear here only after the frozen evaluation runs.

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

## License

Apache-2.0
