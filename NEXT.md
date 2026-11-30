# NEXT — BrokenSince

H1, H2 done; H3 code done (30 Nov 22:00 MYT). Owner review material due 2 Dec night; owner away 4–5 Dec; safe full version ≤ 6 Dec 22:00.

## Blocked
- **Arm B (anything using SIE) cannot run while `/` has < 22 GB free** (PRD R5; `brokensince sie up` refuses, measured 18–20 GB on
  30 Nov evening, caused by other host workloads). Unblocks by itself when free space returns ≥ 22 GB (it was 23–30 GB earlier on
  30 Nov), or when the owner puts the SIE Serverless key in `state/sie.env` (Baki KAU `k-1af2e4fd`, pemilik:login, target 1 Dec
  12:00). Check: `uv run brokensince sie status`.

## Next, in order
1. Dev arm A finishing → `eval/results/dev-20261130/` (resume: `brokensince eval --set dev --arm A --out dev-20261130`).
2. Dev arm B on the same stamp (`--set dev --arm B --out dev-20261130`) as soon as `sie status` shows ≥ 22 GB → dev summary.md
   (H3 gate), commit results.
3. Full eval set A + B and control A + B (H4), chunks ≤ 85 min, one SIE mode only. Arm A for set/control can run now.
4. Demo cases by PRD §10 rules (code it in report.py: smallest regression from latest patch release proven by B; longest body
   proven by B; open issue ≤ 30 days), README numbers from summary, site/ published with the repo.
5. H5: video + deck via the house jury kit (`pakej video`, `pakej dek`) — must be ready for owner review by 2 Dec night.

Watch: SIE container `brokensince-sie` only up during arm B runs (`brokensince eval` starts and stops it).
