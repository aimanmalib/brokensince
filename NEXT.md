# NEXT — BrokenSince

H1, H2 done; H3 code done (30 Nov 22:00 MYT). Owner review material due 2 Dec night; owner away 4–5 Dec; safe full version ≤ 6 Dec 22:00.

## Blocked
- **Arm B (every SIE number) cannot run: `/` has 16 GB free (30 Nov 22:35 MYT), below the R5 22 GB line**, falling all evening
  (other host workloads). Per PRD §13 mode L is stopped: old container removed, `~/.cache/brokensince/hf` deleted.
  The with/without-SIE number cannot be cut (PRD §12). **Fast path = owner: sign up at console.superlinked.com and put
  `SIE_API_KEY=...` in `~/brokensince/state/sie.env` (chmod 600)**: Baki KAU `k-1af2e4fd` (pemilik:login, target 1 Dec 12:00).
  Slow path: free space returns ≥ 22 GB by itself. Check: `uv run brokensince sie status`.
  Once unblocked: arm B dev → set → control, ~75 min total of runs at arm A speed + SIE time.

## Next, in order
1. ✓ Dev arm A (11/15) · ✓ eval set arm A (28/40, 11/12 regressions dated) · ✓ control arm A (9/20). Committed.
2. Arm B on dev, set, control (same stamps: `--out dev-20261130` / `--out eval-20261130`) as soon as `brokensince sie status`
   shows ≥ 22 GB or the SIE key lands. Chunks ≤ 85 min. Then headline + README numbers + site.
3. Demo case 3: try `eval/live-candidates.json` in order (max 5) with arm B on the latest release (no --fixed-in).
4. README to pass `gilap readme`: ≥ 2 real screenshots (site), logo + badge + "Aiman Malib" brand line + BM link in the first
   30 lines but AFTER the four PRD lines; event name; no em dashes in prose; repo description via `gilap meta`; move NEXT.md out
   of git before the public gate (S11). Community files (CONTRIBUTING, SECURITY, …).
5. H5 video (`video/skrip.json` draft has placeholders) + deck via `pakej` — ready for owner review by 2 Dec night.

Watch: SIE container `brokensince-sie` only up during arm B runs (`brokensince eval` starts and stops it).
