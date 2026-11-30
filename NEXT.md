# NEXT — BrokenSince

H1, H2 done; H3 code done (30 Nov 22:00 MYT). Owner review material due 2 Dec night; owner away 4–5 Dec; safe full version ≤ 6 Dec 22:00.

## Unblocked 30 Nov 22:18 MYT
SIE Serverless key in `state/sie.env` (Baki KAU k-1af2e4fd closed). Final eval = mode S (D12). Mode L stopped; image kept.
Budget: $0.00001/credit, USD 20 credit, auto-recharge off; every result file records credits + USD.

## Next, in order
1. ✓ Dev arm A (11/15) · ✓ eval set arm A (28/40, 11/12 regressions dated) · ✓ control arm A (9/20). Committed.
2. RUNNING (started 30 Nov ~22:50 MYT): arm B dev → set → control, mode S (logs `~/.cache/brokensince/logs/eval-*-B.log`;
   resume with the same `--out`). Then headline + README numbers + site + redteam re-run with SIE Decide.
3. Demo case 3: try `eval/live-candidates.json` in order (max 5) with arm B on the latest release (no --fixed-in).
4. README to pass `gilap readme`: ≥ 2 real screenshots (site), logo + badge + "Aiman Malib" brand line + BM link in the first
   30 lines but AFTER the four PRD lines; event name; no em dashes in prose; repo description via `gilap meta`; move NEXT.md out
   of git before the public gate (S11). Community files (CONTRIBUTING, SECURITY, …).
5. H5 video (`video/skrip.json` draft has placeholders) + deck via `pakej` — ready for owner review by 2 Dec night.

Watch: SIE container `brokensince-sie` only up during arm B runs (`brokensince eval` starts and stops it).
