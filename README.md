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
```

SIE: put `SIE_API_KEY=...` in `state/sie.env` (Serverless), or run the self-hosted CPU server on `127.0.0.1:18090`
(see `config/brokensince.toml`).

## License

Apache-2.0
