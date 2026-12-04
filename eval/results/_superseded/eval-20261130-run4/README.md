# Run 4 (superseded by run 5)

Arm A (30 Nov 2026) and arm B run 4 (2–3 Dec 2026, gate recalibrated in D16) on the frozen set and control.
Numbers: proven 27/40 (arm A 28), control correct 14/20 (arm A 9).

Why superseded: SIE Extract returned `INPUT_TOO_LONG` as an error payload (`{"error": ...}`), not as an exception, so it was
never retried with shorter text; 17/60 arm B issues ran with no Extract. Fixed in commit `84a3858` (D18: split the report,
extract each part, merge the fields). Run 5 (`eval/results/eval-20261205/`) re-runs both arms with the same code.

Kept unchanged except for this file and the folder name (was `eval/results/eval-20261130/`).
