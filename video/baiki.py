"""The fix-arm scene of the v4 film (JD6): issue #71567 after case 1, replayed from its RECORDED result file.

The fix arm (`brokensince fix 71567`) prints one line at the end, so there is no line-by-line recording to replay. Every row and
the diff on screen come from eval/results/fix-20261207/71567.json and 71567.diff, the committed result of that run (65 s); the
corner label says so. Rows appear when the voice says the matching phrase (PHRASES, the judge round 3 §8 H script).
"""
import html
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
RUN = ROOT / "eval" / "results" / "fix-20261207"
ISSUE = 71567
# row → the phrase of the SPOKEN line ("baca") it waits for (video/skrip.json id "baiki")
PHRASES = ["S I E ranks", "A second Claude", "It passes", "The nearest", "The harness accepted"]
DIFF_AT = "The harness mounts"


def record() -> dict:
    return json.loads((RUN / f"{ISSUE}.json").read_text())


def diff_lines() -> list[str]:
    return (RUN / f"{ISSUE}.diff").read_text().splitlines()


def rows(rec: dict) -> list[dict]:
    chk, mod = rec["checks"], rec["checks"]["module"]
    files = rec["files_touched"]
    plus = sum(1 for ln in diff_lines() if ln.startswith("+") and not ln.startswith("+++"))
    minus = sum(1 for ln in diff_lines() if ln.startswith("-") and not ln.startswith("---"))
    ft = chk["failing_test"]["tail"].strip().splitlines()[-1].split(" in ")[0]
    upstream = "the file the merged pandas fix changed" if rec["same_files_as_upstream"] else "not the file pandas changed"
    verdict = "ACCEPTED: both checks pass" if rec["accepted"] else f"not accepted: {rec['reason']}"
    return [
        {"step": "SIE locate", "text": "likely files: " + " · ".join(f.rsplit("/", 1)[1] for f in rec["likely"])},
        {"step": "Claude", "text": f"{rec['agent']['model']}, {rec['agent']['turns']} turns: edits {', '.join(files)} (+{plus} −{minus})"},
        {"step": "harness", "text": f"failing test, patch mounted read-only: {ft}"},
        {"step": "harness", "text": f"{mod['file']}: {mod['baseline_counts']} before, {mod['patched_counts']} after"},
        {"step": "verdict", "text": f"{verdict}; {upstream}. Nothing is sent.", "fin": True, "stamp": f"{rec['seconds']:.1f}s"},
    ]


def checked(rec: dict) -> str:
    mod = rec["checks"]["module"]
    return (f"Checked: the harness re-ran the failing test on {rec['version']} with the patch (passes) and "
            f"{mod['file'].rsplit('/', 1)[1]} ({mod['patched_counts']}, no new failure)")


def scene(sid: str, st: float, at, voice_in: float, tween) -> tuple[str, list[str]]:
    """→ (scene body html, tweens). `at(sid, phrase)` = seconds into the voice line."""
    rec, e = record(), html.escape
    cells = "".join(f'<div class="tl{" fin" if r.get("fin") else ""}" id="{sid}-l{i}"><span class="ts">{e(r.get("stamp", ""))}</span>'
                    f'<span class="st">{e(r["step"])}</span><span class="tx">{e(r["text"])}</span></div>'
                    for i, r in enumerate(rows(rec)))
    body_lines = [ln for ln in diff_lines() if not ln.startswith(("---", "+++"))]
    kind = {"+": "add", "-": "del", "@": "hunk"}
    diff = "".join(f'<div class="d-{kind.get(ln[:1], "ctx")}">{e(ln) or "&nbsp;"}</div>' for ln in body_lines)
    file = rec["files_touched"][0]
    body = (f'<div class="term term-fix"><div class="cmd"><span class="pr">$</span> brokensince fix {ISSUE}</div>'
            f'<div class="out">{cells}</div></div>'
            f'<div class="laju">recorded run, {rec["seconds"]:.0f} s, replayed from its result</div>'
            f'<div class="diff" id="{sid}-diff"><div class="d-file">{e(file)}</div>{diff}</div>')
    tw = [tween(f"#{sid}-l{i}", "{opacity: 0, x: -12}", '{opacity: 1, x: 0, duration: 0.25, ease: "power2.out"}',
                st + voice_in + at(sid, p)) for i, p in enumerate(PHRASES)]
    tw.append(tween(f"#{sid}-diff", "{opacity: 0, y: 24}", '{opacity: 1, y: 0, duration: 0.5, ease: "expo.out"}',
                    st + voice_in + at(sid, DIFF_AT) - 1.2))
    return body, tw
