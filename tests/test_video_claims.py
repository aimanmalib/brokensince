"""Video v2: every narrated sentence that names SIE is backed by a field of a committed result file (video/sie-claims.json)."""
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
V = ROOT / "video"


def _field(ref: str):
    path, dotted = ref.split(":", 1)
    node = json.loads((ROOT / path).read_text())
    for key in dotted.split("."):
        node = node[int(key)] if isinstance(node, list) else node[key]
    return node


def _sie_sentences() -> list[str]:
    out = []
    for line in json.loads((V / "skrip.json").read_text())["baris"]:
        out += [s.strip() for s in re.split(r"(?<=[.!?])\s+", line["sari"]) if re.search(r"\bSIE\b", s)]
    return out


def test_every_sie_sentence_has_a_claim():
    claimed = [c["ayat"] for c in json.loads((V / "sie-claims.json").read_text())["klaim"]]
    missing = [s for s in _sie_sentences() if not any(s in c or c in s for c in claimed)]
    assert _sie_sentences() and not missing, missing


def test_every_claim_resolves_to_a_result_field_with_the_stated_value():
    for c in json.loads((V / "sie-claims.json").read_text())["klaim"]:
        assert c["bukti"], c["ayat"]
        for ref in c["bukti"]:
            assert _field(ref) not in (None, False, [], ""), ref
        for ref, value in c.get("sama", {}).items():
            assert _field(ref) == value, (ref, value)
        for n in re.findall(r"\d+", c["ayat"]):
            assert int(n) in c.get("sama", {}).values() or n in ("0",), (c["ayat"], n)


def test_run_lines_come_from_a_real_recorded_run():
    rec = json.loads((V / "assets" / "rakaman.json").read_text())
    steps = [ln["text"] for ln in rec["lines"] if ln["text"].startswith("[")]
    assert rec["rc"] == 0 and any("SIE Decide" in s and "go" in s for s in steps)
    assert any("broken since 3.1.0" in s for s in steps) and "/home/" not in json.dumps(rec)


def test_record_source_counts_in_readme_come_from_run_5():
    """README «SIE models» table, README.ms and AI_USAGE state the regex / SIE split that `brokensince summary` counts (JC8)."""
    from brokensince import metrics
    tot = metrics.sources_total(metrics.load(ROOT / "eval" / "results" / "eval-20261205"))
    regex, sie, n, with_sie = tot["fields"]["regex"], tot["fields"]["sie"], tot["issues"], tot["issues_with_sie_field"]
    readme, ms, usage = ((ROOT / f).read_text() for f in ("README.md", "README.ms.md", "AI_USAGE.md"))
    assert f"{sie} of {regex + sie} filled fields in run 5" in readme
    assert f"{sie} daripada {regex + sie} medan terisi dalam larian 5" in ms
    assert f"{regex} medan datang daripada\nregex dan {sie} daripada SIE; {with_sie} daripada {n} isu" in ms
    assert f"{regex} fields from regex, {sie} from SIE, {with_sie} of {n} issues" in usage
    assert f"| total | {regex} | {sie} | {with_sie}/{n} |" in (ROOT / "eval" / "results" / "eval-20261205" / "summary.md").read_text()


def test_recorded_run_labels_sie_only_on_sie_fields():
    """Run 5's recording showed 'SIE Extract 3.1.0 (regex) · ValueError (regex)' (JC8): the video's run must use the split trace."""
    steps = [ln["text"] for ln in json.loads((V / "assets" / "rakaman.json").read_text())["lines"] if ln["text"].startswith("[")]
    record = [s for s in steps if "] Record (regex) " in s]
    sie = [s for s in steps if "] SIE Extract " in s]
    assert len(record) == 1 and len(sie) == 1 and steps.index(record[0]) + 1 == steps.index(sie[0])
    assert "regex" not in sie[0].split("SIE Extract", 1)[1]


def test_claimed_empty_fields_are_empty():
    """'never named the earlier report' (case 2): Claude alone's duplicate_of is empty in the committed result file."""
    for c in json.loads((V / "sie-claims.json").read_text())["klaim"]:
        for ref in c.get("kosong", []):
            assert _field(ref) in (None, "", []), ref


def _steps(name: str) -> list[str]:
    rec = json.loads((V / "assets" / name).read_text())
    assert rec["rc"] == 0 and "/home/" not in json.dumps(rec), name
    return [ln["text"] for ln in rec["lines"] if ln["text"].startswith("[")]


def test_v3_cases_2_and_3_are_real_recorded_runs_that_back_the_narration():
    """JC4 v3: case 2 and case 3 are recorded runs, not panels; what the voice says about them is in the recording."""
    script = {b["id"]: b["sari"] for b in json.loads((V / "skrip.json").read_text())["baris"]}
    dup = _steps("rakaman-65518.json")
    assert any("SIE dups" in s and "closest #63879" in s for s in dup) and "63879" in script["kes2"]
    open_issue = _steps("rakaman-72413.json")
    assert any("harness" in s and "3.1.1: FAIL" in s for s in open_issue)
    assert any("bisect" in s and "2.2.3 FAIL" in s for s in open_issue) and "fails on 2.2.3" in script["kes3"]


def test_v3_mcp_clip_is_a_real_claude_code_session_calling_the_tools():
    rec = json.loads((V / "assets" / "rakaman-mcp.json").read_text())
    calls = [ln["text"] for ln in rec["lines"] if ln["kind"] == "call"]
    assert rec["rc"] == 0 and rec["result"]["is_error"] is False and "/home/" not in json.dumps(rec)
    assert calls and all(c.startswith("brokensince · ") for c in calls) and any("run_test(" in c for c in calls)


def test_v4_voice_starts_at_once_and_the_numbers_lead_with_the_significant_results():
    """Round-3 judges: v3 opened the numbers with 27 vs 28 (no gain). v4 leads with 28 vs 12 and 50 vs 21 and ends on the tie,
    said plainly; the voice still starts within 0.8 s."""
    film = json.loads((V / "filem.json").read_text())
    assert film["suara"][0]["mula"] <= 0.8
    angka = next(b["sari"] for b in json.loads((V / "skrip.json").read_text())["baris"] if b["id"] == "angka")
    assert angka.index("first 28 times") < angka.index("first 50 times") < angka.index("right 38 times") < angka.index("27 with SIE")
    assert angka.rstrip().endswith("No gain there, and we say so.")


def test_v4_fix_arm_scene_comes_from_the_recorded_result_file():
    """JD6: the fix-arm rows and diff on screen are read from eval/results/fix-20261207/71567.{json,diff}; it follows case 1."""
    import sys
    sys.path.insert(0, str(V))
    import baiki
    ids = [b["id"] for b in json.loads((V / "skrip.json").read_text())["baris"]]
    assert ids.index("baiki") == ids.index("kes1") + 1
    rec = baiki.record()
    text = " ".join(r["text"] for r in baiki.rows(rec))
    assert rec["accepted"] and "ACCEPTED" in text and "Nothing is sent" in text
    assert rec["checks"]["module"]["file"] in text and rec["checks"]["module"]["patched_counts"] in text
    assert all(f.rsplit("/", 1)[1] in text for f in rec["likely"]) and "1 passed" in text
    assert len(baiki.diff_lines()) == rec["diff_lines"]


def test_maintainer_comment_capture_has_no_author_bar():
    """Judge round 3 §7 point 4: the case-2 capture shows the comment text, not the maintainer's avatar or handle."""
    from PIL import Image
    im = Image.open(V / "assets" / "pendua-gh.png")
    assert im.height < 160


def test_jana_describes_the_committed_video():
    """video/JANA.json is the record of THIS demo.mp4: same sha256, measured length within 210 s (D46: the rules set no
    length; v5 adds the Docker + approval segment, target <= 3:30), voice within 0.8 s, no black frames, 20 frames."""
    import hashlib
    jana = json.loads((V / "JANA.json").read_text())
    assert jana["sha256_mp4"] == hashlib.sha256((V / "demo.mp4").read_bytes()).hexdigest()
    assert jana["ukur"]["lulus"] and jana["ukur"]["tempoh_video"] <= 210
    assert jana["v5"]["suara_mula_s"] <= 0.8 and all(s["mula"] >= 2.0 for s in jana["v5"]["senyap_1_5s"])
    assert len(jana["v5"]["bingkai"]) == 20 and jana["v5"]["hitam"] == []


def test_readme_deck_and_site_name_the_committed_video_length():
    """JD6: README (EN + MS), deck slide 1 and the site player state the length of THIS demo.mp4, and link the site copy."""
    n = round(json.loads((V / "JANA.json").read_text())["ukur"]["tempoh_video"])
    url = "https://aimanmalib.github.io/brokensince/media/demo.mp4"
    readme, ms = (ROOT / "README.md").read_text(), (ROOT / "README.ms.md").read_text()
    assert f'<a href="{url}"><b>▶︎ Demo video, {n} s</b></a>' in readme and f"[{n} s video]({url})" in readme
    assert f"[Video demo, {n} s]({url})" in ms
    assert f"Demo video ({n} s): {url}" in (ROOT / "deck" / "kandungan.json").read_text()
    assert f"{n} s" in (ROOT / "site" / "index.html").read_text()


def test_readme_links_the_youtube_copy_the_form_uses():
    """7 Dec (D46): the form links the same video on YouTube (_Jm30l25yRs, v5); README (EN + MS) say so and carry that link."""
    readme, ms = (ROOT / "README.md").read_text(), (ROOT / "README.ms.md").read_text()
    assert "The same video is on [YouTube](https://youtu.be/_Jm30l25yRs), the link in the submission form." in readme
    assert "video yang sama di [YouTube](https://youtu.be/_Jm30l25yRs), pautan dalam borang hantaran" in ms
    assert "g3m6J5AbEgU" not in readme + ms and "MdvF7RIyk3s" not in readme + ms
