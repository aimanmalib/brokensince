# `brokensince verify --all` — clean-machine re-run, 13 Dec 2026

The same command that produced [`eval/results/verify-20261206/summary.md`](../../eval/results/verify-20261206/summary.md)
(the first run, 6 Dec, on the author's machine) was run again on fresh remote machines. Each machine started from a
`git archive` of commit `265d69a` (tracked files only: no local cache, no `state/`, no SIE key, no API key) and installed
everything from `uv.lock` and PyPI.

**48 of 48 `PROVEN`** on both runs.

| set | proven results in the repository | re-run `PROVEN` (Docker) | re-run `PROVEN` (no Docker) |
|---|---|---|---|
| control-B | 11 | 11 | 11 |
| set-B | 27 | 27 | 27 |
| open-B | 10 | 10 | 10 |

Both runs checked the same 48 result files as the 6 Dec run, and each generated summary is byte-identical to the
6 Dec `summary.md`. No result came out `NOT PROVEN`.

## Run 1: Docker sandbox (the same path as 6 Dec)

- Machine: Depot remote sandbox, 8 vCPU AMD EPYC 9R45, 3 GB RAM, Linux 6.12, Docker 28.0.4, uv 0.13.15; job `berat-20261213-152630-91f5`
- Wall time: 3 min 12 s for `verify --all` (peak memory of the harness 106 MB), after `uv sync --frozen`
- Command: `uv sync --frozen && uv run --frozen brokensince verify --all`
- Output: [`verify-all-20261213/docker/verify.log`](verify-all-20261213/docker/verify.log),
  [`verify-all-20261213/docker/results.json`](verify-all-20261213/docker/results.json)

Each committed test ran with `docker run --network none` and read-only mounts (`brokensince/sandbox.py`, `docker_command`).

## Run 2: no Docker daemon (the published image's mode)

- Machine: Depot remote build machine, 16 vCPU AMD EPYC 9R45, Linux 6.18, fresh `python:3.12-slim` container; job `berat-20261213-152948-d73d`
- Wall time: 136 s for `verify --all`
- Command: `uv sync --frozen && BROKENSINCE_SANDBOX=local uv run --frozen brokensince verify --all`
- Output: [`verify-all-20261213/local/verify.log`](verify-all-20261213/local/verify.log),
  [`verify-all-20261213/local/results.json`](verify-all-20261213/local/results.json)

Each committed test ran in a child Python interpreter whose only packages are the recorded release. This is the mode
the published image uses (`docs/02-DECISIONS.md`, D44), with the same pytest call as the Docker path.

## Attempts that produced no result

An earlier Docker sandbox attempt the same day ended after 43 minutes when the connection to the machine dropped,
and returned no output. It is not counted above: it produced no result, PROVEN or NOT PROVEN.
