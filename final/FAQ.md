# BrokenSince — questions and answers

One likely question per topic (G1–G8), a short answer, where to check it, and the follow-up question that usually comes next.
Every number below is in the file and line given next to it, at this commit. "Not measured" means exactly that.

## G1 · Did you contribute fixes back to SIE or another upstream project?

**Answer:** No. On pandas, BrokenSince reads GitHub and never writes to it: pandas asks that agents do not reply to issues for a user, and the tool is built to that rule. The only write we demonstrate is a pull request on a sandbox repository of our own, opened only after a person types `/approve` (PR #3). The fix arm had 16 of 18 patches accepted by the harness; none was sent anywhere, because no maintainer has reviewed them.

**Evidence:** `README.md:269` (pandas agent policy, read-only design) · `README.md:81` (`/approve`, then PR #3 on the sandbox repository) · `eval/results/fix-20261207/summary.md:5-7` (18 tried, 16 accepted, not reviewed) · https://github.com/aimanmalib/brokensince-sandbox/pull/3

**Likely follow-up:** If 15 of the accepted patches touch the same file as the real fix, why not open pull requests?

**Follow-up answer:** Accepted is not correct. The check runs one failing test and one nearby test module, not the pandas suite (`README.md:141-143`). Posting unreviewed agent patches is what the pandas policy asks tools not to do; a maintainer runs `brokensince approve`, which only writes a local commit after `yes` (`README.md:265`).

## G2 · Can I see the product itself, not just a terminal?

**Answer:** Yes. `final/media/ui-tour.mp4` is a 78-second silent tour of the real report site: the headline numbers, case #71567 with its failing test and first broken release, case #65518 with the closest earlier issues, the open-issue queue, the safety section with the approved PR, then the recorded `docker run` ending in `PROVEN`. The 191-second demo video and the public report site cover the same pages.

**Evidence:** `final/README.md:21-22` (tour, 78 s, no audio, shot list) · `final/media/ui-tour.json:1-3` · `README.md:76` (191 s demo video) · https://aimanmalib.github.io/brokensince/case/71567.html

**Likely follow-up:** Is the site a mock-up made for the video?

**Follow-up answer:** No. Every page is generated from the committed result files and published on GitHub Pages; each shot in the tour is a screenshot of a `site/` page or a replay of the recorded terminal session `video/v5/docker-recorded.cast` (`final/README.md:21-23`).

## G3 · Is there a released artifact I can run without cloning?

**Answer:** Yes: the public container image. `docker run --rm --network none ghcr.io/aimanmalib/brokensince` needs no clone, no login and no API key, and prints `PROVEN` for case #71567. Since this week the image carries signed build provenance for its exact digest, and the build workflow verifies that signature before it runs the image.

**Evidence:** `README.md:25` (one-line run) · `README.md:59-62` (what the image runs; pulled on a fresh runner on every change) · `final/evidence/image.md:9-13` (commit, digest, workflow run, 1 attestation)

**Likely follow-up:** Why not a PyPI package or an editor extension?

**Follow-up answer:** The result has to be reproduced on real pandas releases inside a network-less sandbox; the image ships those releases and the sandbox together, so one command proves a result. A PyPI package would still need Docker and the releases (`README.md:59-60`). Not published elsewhere.

## G4 · Has anyone re-run your numbers on a machine you do not control?

**Answer:** Yes. On 13 Dec, `brokensince verify --all` ran from a `git archive` of the repository on two fresh remote machines, with no cache, no SIE key and no API key: 48 of 48 proven results reproduced on both, and each generated summary is byte-identical to the 6 Dec run. Separately, the fix arm's patch was accepted by the harness on 16 of 18 fixed bugs.

**Evidence:** `final/evidence/verify-all-20261213.md:8` (48 of 48 on both runs) · `final/evidence/verify-all-20261213.md:21-22` (machine, wall time) · `eval/results/verify-20261206/summary.md:6` (first run, 48 of 48) · `eval/results/fix-20261207/summary.md:5`

**Likely follow-up:** Does it work outside the evaluation sets, on a live bug?

**Follow-up answer:** On 7 Dec it was run on an open dask issue: dask#12198 is broken since dask 2024.11.1 (2024.10.0 passes), with logs, test and result files in a public gist (`README.md:82`). The 20 newest open pandas bug reports were also run once, frozen first (`README.md:193`).

## G5 · How much of the work does SIE actually do?

**Answer:** Four SIE calls carry the measured gains. Finding the file a merged fix changed: SIE Encode + Score ranks it first in 50 of 95 bugs, keyword search in 21. Finding the duplicate a maintainer named: 28 of 66 against 12 (p = 0.0004). SIE Decide stops non-bugs before the frontier model runs. Reproducing a real bug is not better with SIE: 27 of 40 against 28, and we report that.

**Evidence:** `eval/results/locate-20261206/summary.md:7-9` (21/95, 29/95, 50/95) · `README.md:32-35` (28 vs 12, p = 0.0004; 27 vs 28) · `eval/results/eval-20261205/summary.md:8`

**Likely follow-up:** Your 27 vs 28 shows no gain. Why keep SIE in the loop?

**Follow-up answer:** Because the gain is in triage, not in writing the test. On 20 reports that should be turned away, SIE + Claude is right on 12 against 9: it names the earlier duplicate and stops non-bugs before a token is spent (`README.md:184-186`). Arm B made 389 SIE calls on the 40 fixed bugs for $0.032 (`eval/results/eval-20261205/summary.md:23-24`).

## G6 · Can I trust the image, and see the product without a terminal?

**Answer:** The image `ghcr.io/aimanmalib/brokensince` has a SLSA build provenance attestation for its digest, signed by the GitHub workflow that built it, with no private key to leak. Anyone can check it with `gh attestation verify`. Without a terminal: the public report site, the 191-second demo video, the 78-second silent product tour and an eight-slide deck sized for a five-minute talk.

**Evidence:** `final/evidence/image.md:9-15` (digest, run, attestation count, predicate type, builder) · https://slsa.dev/spec/v1.0/provenance · `final/README.md:9-12` (deck, FAQ, evidence, tour) · https://aimanmalib.github.io/brokensince/

**Likely follow-up:** What does the attestation prove, and what does it not?

**Follow-up answer:** It proves the image with that digest was built by `.github/workflows/image.yml` on `main` of this repository, on a GitHub-hosted runner (`final/evidence/image.md:3-5`). It does not prove the code is correct; that is what `PROVEN` from `verify` is for, and the same workflow run ended with it (`final/evidence/image.md:17-20`).

## G7 · Can a maintainer talk to it, for example by voice?

**Answer:** No, and not planned for now. The users are pandas maintainers, and their triage work happens in GitHub issue text: read the report, rebuild the environment, try the snippet, search for an earlier report. BrokenSince works on that text and returns a test, a release and an evidence block. A voice front end would not change any number we measure, so it is not measured.

**Evidence:** `README.md:42` (the maintainer workflow) · `README.md:264-266` (what it may do, what needs a person, what is refused)

**Likely follow-up:** How does a maintainer use it then?

**Follow-up answer:** From the command line or over MCP: `brokensince` commands such as `locate` and `approve` (`README.md:277-281`), the same tools exposed over MCP as shown in the demo video (`README.md:76`), and the case pages on the report site.

## G8 · Why only four SIE models?

**Answer:** Each of the four moves a number we measured: GLiNER2 Extract fills record fields regex cannot parse (47 of 250), GLiNER2.5-Decide gates reports and checks reporter code before it runs, bge-m3 Encode and Qwen3-Reranker Score find the duplicate and the file. The code check is the guard: 24 of 24 unsafe snippets blocked, 2 false alarms on 29 harmless ones. Adding a model without a number would be decoration.

**Evidence:** `README.md:253-258` (model, call, code) · `eval/results/guard-20261206/summary.md:7-8` (before and after: 24 of 24, 2 of 29)

**Likely follow-up:** Did SIE Decide catch anything the static rules missed?

**Follow-up answer:** Before the extra rules, static rules blocked 5 of 24 unsafe snippets and SIE Decide caught 1 more (`eval/results/guard-20261206/summary.md:7`). The extra rules were written after reading those snippets, so the container stays the boundary: no network, read-only root, unprivileged user (`eval/results/guard-20261206/summary.md:10`).
