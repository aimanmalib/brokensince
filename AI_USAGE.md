# AI use

## In the product (what runs when you use BrokenSince)

| Model | Where | What it does |
|---|---|---|
| Claude Sonnet 5.5 (`claude-sonnet-5-5`, Claude Agent SDK) | `brokensince/agent.py` | Writes one minimal pytest per issue, runs it through the sandbox tool, writes the verdict and an explanation. Its `reply_draft` field stays in the result file; the site and CLI show an evidence block instead (the test, the harness result on each release, one line naming the tool and models). Max 12 turns. |
| SIE `fastino/gliner2-large-v1` (Extract) | `brokensince/triage.py` | Fills the bug-record fields regex cannot parse (expected/actual, error messages, versions written in prose) and adds API-name entities. Regex reads the `show_versions` dump and the traceback first; each field keeps its source. Run 5, arm B: 203 fields from regex, 47 from SIE, 32 of 60 issues with a SIE field (`eval/results/eval-20261205/summary.md`). |
| SIE `fastino/GLiNER2.5-Decide` (Decide) | `brokensince/triage.py`, `brokensince/guard.py` | Kind / reproducible here / regression before any Claude call; second opinion on the reporter's code before it runs (labelled set: `eval/results/guard-20261206/summary.md`). |
| SIE `BAAI/bge-m3` (Encode) + `Qwen/Qwen3-Reranker-4B` (Score) | `brokensince/duplicates.py`, `brokensince/test_index.py` | Earlier duplicates among 1,195 pandas issues; closest existing pandas test. |

Model output is never trusted as proof: the harness re-runs every test on the reported and fixing releases
(`brokensince/pipeline.py`). Nothing the models write is posted anywhere; replies are drafts for a human.

## In building it

- Code, tests, documentation, the report site, the deck and the video script were written with Claude Code (Claude Opus 5.5),
  directed and reviewed by the author. Design decisions and their reasons: `docs/02-DECISIONS.md`.
- The video voice is an AI clone (ElevenLabs) of the author's own voice; the video says so on its last card.
- The video's MCP clip is a real headless Claude Code session (model claude-sonnet-5-5) calling three BrokenSince tools over
  MCP; `video/rakam_mcp.py` recorded it and its stream is in `video/assets/rakaman-mcp.json`. The three case runs are recorded the
  same way (`video/rakam.py`).
- Every number in the README, site, deck and video comes from committed files in `eval/results/`; none is written by hand.
