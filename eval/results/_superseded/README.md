# Superseded runs (kept, PRD §8.5)

`*-B-run1`: first arm B run in mode S, 30 Nov 2026 22:27–22:52 MYT. 22/40 set, 13/20 control and 11/15 dev issues ended in
`harness_error`: SIE Extract (gliner2-large-v1) returned a server error on every call whose schema carried field descriptions
for some texts (reproduced 4/4 times on #61709; the same schema without descriptions: OK). Fix in commit after this one:
descriptions removed, and a failed Extract call no longer ends the issue. Arm A folders are copies for completeness.

`*-B-run2`: second arm B run (30 Nov 22:55–23:25 MYT), stopped by hand once the cause was clear. gliner2-large-v1 on
Serverless returns a server error when the text is longer than about 1,000–1,500 characters (measured on #65210: 2,077 chars
fails, 1,500 ok; #66443: 1,500 fails, 1,000 ok); the entity pass then raised uncaught. Fix: Extract retries on 1,000 then 600
chars and records the length used (`sie.extract.chars_used`). Contains dev-B (15, 8 harness errors), set-B (40) and a partial
control-B.

`eval-20261130-B-run3`: the first valid arm B run (0 harness errors; the numbers in D13: proven 24/40, control 14/20). Superseded by
run 4 after the gate was recalibrated on a separate calibration set (D16). Kept unchanged.

`eval-20261130-B-run4-quota`: issues of arm B run 4 where the Claude Agent SDK returned "You've hit your 5-hour limit" before any
turn (4 in set-B, 18 in control-B, 2 Dec 23:2x MYT). Not agent results; those issues were re-run on another account of the owner
(account rotation, PELAN-KUOTA P4) into the same run-4 folders.

`eval-20261130-run4`: arm A plus arm B run 4 (proven 27/40, control 14/20). SIE Extract returned `INPUT_TOO_LONG` as a payload and was
not retried, so 17/60 arm B issues had no Extract; fixed in `84a3858` (D18). Superseded by run 5 (`eval-20261205`, both arms, same code).
See the folder's own README.md.

`fix-20261207-run1`: first run of the fix arm (JC12b, 7 Dec 00:23–00:43 UTC), 16 of 18 "accepted". Harness flaw: on 4 issues
(#61709, #61819, #62816, #66672) the nearest pandas test module did not collect, with or without the patch (numpy
DeprecationWarning during collection), so "no new failure" held vacuously and those patches were accepted without check 2. Fixed
in the same change (a module that did not run cannot accept; module runs ignore DeprecationWarning on both sides); all 18 re-run
into `eval/results/fix-20261207/`. Kept as recorded.
