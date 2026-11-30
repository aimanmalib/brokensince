# NEXT — BrokenSince

H1 done, H2 gate met (30 Nov). Next, in order (PRD §12 H3):

1. `write_report` gets a structured `duplicate_of` field; eval M4 counts "reproduced + duplicate_of earlier issue" as correct for
   controls labelled "Duplicate Report" (seen on 64047).
2. `evaluate.py`: arms A/B over a set, per-issue `result.json`, metrics M1–M7 → `eval/results/<stamp>/summary.md`;
   `brokensince eval --set dev|set|control --arm A|B`.
3. Freeze `eval/set.json` + `eval/control.json` (sha256 into README) BEFORE any eval run; dev run A/B → `summary.md`.
4. Standalone stdio MCP server (`brokensince mcp`), red-team fixture (synthetic, labelled) for the blocked-action demo.
5. Report pages (`report.py`, locales en/ms) — H4.

Watch: free disk on `/` (R5 stop at < 22 GB; 23 GB on 30 Nov). SIE container `brokensince-sie` stays up only while running.
