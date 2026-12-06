# Architecture

```
GitHub issue (GET only, cached)
   │
   ├─ arm A ───────────────────────────────────────────────┐   raw issue text only
   │                                                        │
   └─ arm B: SIE                                            │
        Extract  → BugRecord (versions, snippets, error,    │
                   API names; regex wins for show_versions) │
        Decide   → kind / reproducible here / regression    │
                   └─ gate: stop before Claude if not a     │
                      self-contained bug (needs_info)       │
        Encode+Score → earlier duplicates (1,195 issues)    │
        Score    → closest existing pandas test (v3.0.0)    │
   ▼                                                        ▼
Claude Agent SDK (claude-sonnet-5-5, 12 turns, in-process MCP: run_test · write_report · post_comment)
   │   run_test = guard (AST rules + SIE Decide in arm B) → docker --network none, read-only, 1 CPU, 2 GB, 120 s
   ▼
Harness checks the work itself
   reported release → must fail with the reported symptom (R9)
   fixing release   → must pass
   bisect releases  → adjacent pair (pass k-1, fail k), confirmed twice (R10)
   ▼
result.json + actions.jsonl + test file → eval metrics M1–M7 → static report site (EN/MS)
```

| Module | Job |
|---|---|
| `issues.py` | GitHub REST GET + cache; public view drops user names |
| `whatsnew.py` · `versions.py` | issue → fixing release; PyPI releases with a cp312 wheel |
| `sie.py` · `sielocal.py` | SIE client (mode S Serverless / mode L self-hosted), per-call log, R5 disk line |
| `record.py` · `triage.py` | BugRecord (SIE Extract + regex), SIE Decide, go/no-go gate |
| `duplicates.py` · `test_index.py` | SIE Encode + Score retrieval |
| `guard.py` | pre-run code check (AST block list + SIE Decide second opinion) |
| `sandbox.py` · `bisect.py` | network-less runs per release; first broken release |
| `tools.py` · `agent.py` · `mcp_server.py` | tool functions, in-process MCP agent loop, standalone stdio MCP server |
| `pipeline.py` · `evaluate.py` · `metrics.py` | one issue end to end; arms A/B over frozen sets; M1–M7 |
| `report.py` · `redteam.py` | static site; blocked-action demo |

Every tunable value is in `config/brokensince.toml`; every interface string in `locales/{en,ms}.json`.

## Status words

Result files keep the harness status words in Malay: `lulus` = pass, `gagal` = fail, `gagal_sepadan` = fails with the reported symptom, `gagal_lain` = fails for another reason, `lain` = other, `tamat_masa` = timeout.
