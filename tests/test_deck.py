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
