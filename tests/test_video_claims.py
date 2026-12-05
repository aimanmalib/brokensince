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
