"""Every `file:line` reference in final/FAQ.md must still point at the text it describes.

A reference looks like `README.md:32-35` (28 vs 12, p = 0.0004). Each number in the note must occur in the cited
lines; a note without numbers must share at least one word of five letters or more with them. Inserting
lines above a cited line (K8 added two to README.md) moves the target and fails this test.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REF = re.compile(r"`([\w./-]+\.md):(\d+)(?:-(\d+))?` \(((?:[^()]|\([^()]*\))*)\)")
NUM = re.compile(r"\d[\d,.]*\d|\d")
WORD = re.compile(r"[a-z]{5,}")


def refs(text):
    for m in REF.finditer(text):
        a = int(m.group(2))
        yield m.group(1), a, int(m.group(3) or a), m.group(4)


def problems(faq_text, root=ROOT):
    out = []
    for path, a, b, note in refs(faq_text):
        lines = (root / path).read_text(encoding="utf-8").splitlines()
        if b > len(lines) or a < 1 or a > b:
            out.append(f"{path}:{a}-{b} out of range")
            continue
        target = "\n".join(lines[a - 1 : b])
        low = target.lower()
        for n in NUM.findall(note):
            if n not in target:
                out.append(f"{path}:{a}-{b} lacks {n!r} ({note})")
        words = WORD.findall(note.lower())
        if not NUM.findall(note) and words and not any(w in low for w in words):
            out.append(f"{path}:{a}-{b} shares no word with ({note})")
    return out


def test_faq_has_references():
    assert len(list(refs((ROOT / "final/FAQ.md").read_text(encoding="utf-8")))) >= 15


def test_faq_references_point_at_their_text():
    assert problems((ROOT / "final/FAQ.md").read_text(encoding="utf-8")) == []


def test_shifted_reference_is_caught():
    faq = (ROOT / "final/FAQ.md").read_text(encoding="utf-8")
    shifted = faq.replace("`README.md:32-35`", "`README.md:30-33`")
    assert shifted != faq and problems(shifted)
