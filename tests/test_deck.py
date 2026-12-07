"""The deck (deck/kandungan.json -> docs/deck.pdf) says only what committed files say (PJ7)."""
import hashlib
import json
from pathlib import Path

from brokensince import deckshots

ROOT = Path(__file__).resolve().parents[1]
DECK = json.loads((ROOT / "deck" / "kandungan.json").read_text())


def slide(title: str) -> dict:
    return next(s for s in DECK["slaid"] if s["tajuk"] == title)


def text(s: dict) -> str:
    return "\n".join(s.get("poin", []) + [x for a in s.get("angka", []) for x in (a["nilai"], a["label"])] + s.get("kaki", []))


def test_flow_svg_is_rebuilt_from_its_text_and_the_site_tokens():
    spec = json.loads((ROOT / "docs" / "img" / "flow.json").read_text())
    assert (ROOT / "docs" / "img" / "flow.svg").read_text() == deckshots.flow_svg(spec, deckshots.tokens())


def test_flow_follows_the_pipeline_order():
    names = [s["name"] for s in json.loads((ROOT / "docs" / "img" / "flow.json").read_text())["steps"]]
    src = (ROOT / "brokensince" / "pipeline.py").read_text()
    order = [src.index(x) for x in ("triage.sie_record(", "triage.decide(", "duplicates.find(", "test_index.similar_tests(")]
    assert order == sorted(order)
    assert names.index("SIE Extract") < names.index("SIE Decide") < names.index("SIE Encode + Score") \
        < names.index("Agent writes the test")


def test_every_slide_picture_is_a_committed_file():
    for s in DECK["slaid"]:
        if s.get("gambar"):
            assert (ROOT / "deck" / s["gambar"]).resolve().is_file(), s["gambar"]


def test_duplicate_slide_matches_the_result_file():
    r = json.loads((ROOT / "eval/results/eval-20261205/control-B/65518.json").read_text())
    top = r["sie"]["duplicates"][0]
    assert f"#{top['number']} first (cosine {top['cosine']})" in text(slide("SIE found the earlier report"))


def test_queue_slide_matches_the_result_file():
    r = json.loads((ROOT / "eval/results/open-20261205/results.json").read_text())
    t = text(slide("This week's queue"))
    assert f"{r['ran']}/{r['n']}" in t
    assert [a["nilai"] for a in slide("This week's queue")["angka"]][1:] == [str(r["reproduced"]), str(r["stopped"])]
    assert f"{r['dated']} dated: all {r['broken_before_range']} also fail" in t
    for why, n in r["stop_reasons"].items():
        assert f"{why.replace('_', ' ').replace('sie gate', 'SIE gate')} {n}" in t


def test_pdf_and_content_match_the_generation_record():
    jana = json.loads((ROOT / "deck" / "JANA.json").read_text())
    assert hashlib.sha256((ROOT / jana["pdf"]).read_bytes()).hexdigest() == jana["sha256_pdf"]
    assert hashlib.sha256((ROOT / jana["kandungan"]["fail"]).read_bytes()).hexdigest() == jana["kandungan"]["sha256"]
    assert jana["slaid"] == len(DECK["slaid"])


def test_measured_slide_shows_the_two_significant_results_first():
    """Slide 'Measured' (JD3): duplicates, then file ranking, then turned away, then proven, each from its result file."""
    w = json.loads((ROOT / "eval/results/duplicates-20261205/paired.json").read_text())["wide"]
    dup = next(r for r in w["rows"] if (r["arm"], r["against"], r["k"]) == ("sie-score", "bm25", 1))
    loc = json.loads((ROOT / "eval/results/locate-20261206/results.json").read_text())
    pooled = next(x for x in (ROOT / "eval/results/control2-20261205/paired.md").read_text().splitlines() if "**pooled**" in x)
    n, b, a = [c.strip(" *") for c in pooled.split("|")[2:5]]
    s = slide("Measured, with and without SIE")
    assert [x["nilai"] for x in s["angka"]] == [f"{dup['arm_hits']}/{w['n']}", f"{loc['arms']['sie-score']['hits@1']}/{loc['n']}",
                                               f"{b}/{n}", "27/40"]
    labels = [x["label"] for x in s["angka"]]
    assert f"Keyword search: {dup['against_hits']}. p = {dup['p']:.4f}" in labels[0]
    assert f"Keyword search: {loc['arms']['bm25']['hits@1']}. p < 0.0001" in labels[1]
    assert f"Claude alone: {a}." in labels[2]
    assert "Claude alone: 28. No gain here" in labels[3]
    assert "proved 27 and Claude alone 28" in (ROOT / "eval/results/eval-20261205/summary.md").read_text()
    assert f"{w['issues_in_index']:,} pandas issues" in s["kaki"][0]


def test_where_is_the_bug_slide_matches_the_locate_run():
    loc = json.loads((ROOT / "eval/results/locate-20261206/results.json").read_text())
    s, arms = slide("Where is the bug?"), loc["arms"]
    assert [x["nilai"] for x in s["angka"]] == [f"{arms['sie-score']['hits@1']}/{loc['n']}", f"{arms['bm25']['hits@1']}/{loc['n']}",
                                               f"{arms['sie-score']['hits@3']}/{loc['n']}"]
    assert f"Keyword search: {arms['bm25']['hits@3']}" in s["angka"][2]["label"]
    row = next(r for r in loc["paired"] if (r["arm"], r["against"], r["k"]) == ("sie-score", "bm25", 1))
    assert row["p"] < 0.0001 and "p < 0.0001" in s["kaki"][0]


def test_patch_slide_matches_the_fix_run_and_shows_the_committed_diff():
    from brokensince import deckshots
    r = json.loads((ROOT / "eval/results/fix-20261207/results.json").read_text())
    s = slide("A patch the harness accepts")
    assert f"Accepted: {r['accepted']} of {r['tried']}." in text(s)
    n = int(s["gambar"].rsplit("fix-", 1)[1].split(".")[0])
    assert (ROOT / "docs" / "img" / f"fix-{n}.svg").read_text() == deckshots.fix_svg(n)
    diff = (ROOT / f"eval/results/fix-20261207/{n}.diff").read_text()
    assert s["kapsyen"].startswith(f"#{n}: the {len(diff.splitlines())}-line patch")
    assert "test_map.py`: 27 passed / 27 passed" in (ROOT / "eval/results/fix-20261207/summary.md").read_text()
    assert "test_map.py: 27 passed / 27 passed" in s["kapsyen"]
    titles = [x["tajuk"] for x in DECK["slaid"]]
    assert titles.index("Measured, with and without SIE") + 1 == titles.index("Where is the bug?") \
        == titles.index("A patch the harness accepts") - 1


def test_how_it_works_names_the_four_sie_models_of_the_run():
    models = json.loads((ROOT / "eval/results/eval-20261205/meta.json").read_text())["sie_models"]
    t = text(slide("How it works"))
    for name in models.values():
        assert name in t, name


def test_cases_picture_states_what_the_result_files_say():
    """deck/kad.html (rendered to docs/img/deck-cases.png) quotes the duplicate result file and the open-issue case."""
    kad = (ROOT / "deck" / "kad.html").read_text()
    top = json.loads((ROOT / "eval/results/eval-20261205/control-B/65518.json").read_text())["sie"]["duplicates"][0]
    assert f"<strong>#{top['number']}</strong> cosine {top['cosine']}" in kad
    for n in (71567, 65518, 72413):
        assert f"#{n}" in kad
    assert slide("Three cases, picked by rule")["gambar"].endswith("deck-cases.png")
