# AI use

## In the product (what runs when you use BrokenSince)

| Model | Where | What it does |
|---|---|---|
| Claude Sonnet 5.5 (`claude-sonnet-5-5`, Claude Agent SDK) | `brokensince/agent.py` | Writes one minimal pytest per issue, runs it through the sandbox tool, writes the verdict and an explanation. Its `reply_draft` field stays in the result file; the site and CLI show an evidence block instead (the test, the harness result on each release, one line naming the tool and models). Max 12 turns. |
| SIE `fastino/gliner2-large-v1` (Extract) | `brokensince/triage.py` | Typed bug record (versions, error type and message, expected/actual) and API-name entities. |
| SIE `fastino/GLiNER2.5-Decide` (Decide) | `brokensince/triage.py`, `brokensince/guard.py` | Kind / reproducible here / regression before any Claude call; second opinion on the reporter's code before it runs. |
| SIE `BAAI/bge-m3` (Encode) + `Qwen/Qwen3-Reranker-4B` (Score) | `brokensince/duplicates.py`, `brokensince/test_index.py` | Earlier duplicates among 1,195 pandas issues; closest existing pandas test. |

Model output is never trusted as proof: the harness re-runs every test on the reported and fixing releases
(`brokensince/pipeline.py`). Nothing the models write is posted anywhere; replies are drafts for a human.

## In building it

- Code, tests, documentation, the report site, the deck and the video script were written with Claude Code (Claude Opus 5.5),
  directed and reviewed by the author. Design decisions and their reasons: `docs/02-DECISIONS.md`.
- The video voice is an AI clone (ElevenLabs) of the author's own voice; the video says so on its last card.
- Every number in the README, site, deck and video comes from committed files in `eval/results/`; none is written by hand.
