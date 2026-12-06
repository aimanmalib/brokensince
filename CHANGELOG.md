# Changelog

## Unreleased

- Triage pipeline: SIE Extract / Decide / Encode / Score, Claude Agent SDK with in-process MCP tools, guarded network-less sandbox.
- Harness proof (fails on reported release, passes on fixing release) and first-broken-release bisect.
- `brokensince eval` over frozen sets (arms A/B), `brokensince report` (EN/MS static site), `brokensince mcp`, `brokensince redteam`.
- `brokensince verify <issue>` (`--open`, `--all`): re-runs a committed result's test on every release it claims something about,
  docker + PyPI only, no API key; `PROVEN` only when the test is byte-identical to the recorded one. CI job `verify` runs #71567.
- `brokensince approve <issue>`: human gate; only a typed `yes` writes the proven failing test as one commit on a local pandas
  branch (clone with no upstream address); any other answer writes nothing; one json line per decision.
- `brokensince triage`: the evidence block names the SIE models the run called (it said "no SIE call" for every CLI run).
