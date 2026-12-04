"""BugRecord: the typed record SIE extracts from an issue, with a regex fallback for show_versions and code fences.

Every field carries its source ('sie' | 'regex' | 'inferred') and a confidence.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field

FENCE_RE = re.compile(r"```[ \t]*(?:python|py|python3|pycon|ipython)?[ \t]*\r?\n(.*?)```", re.S | re.I)
_VER_LINE = r"^\s*{name}\s*:\s*([0-9][^\s]*)"
_EXC_RE = re.compile(r"^[ \t]*([A-Z][A-Za-z]*(?:Error|Exception|Warning))[ \t]*:[ \t]*(.*)$", re.M)  # one line only
_OS_RE = re.compile(r"^\s*OS\s*:\s*(\S+)", re.M)
_REPORTED_RE = re.compile(r"\bpandas\s*(?:version|==|v)?\s*:?\s*([23]\.\d+\.\d+(?:\.dev\S*)?)", re.I)


@dataclass
class Field:
    value: object
    source: str
    confidence: float


@dataclass
class BugRecord:
    reported_version: Field | None = None
    python_version: Field | None = None
    numpy_version: Field | None = None
    pyarrow_version: Field | None = None
    os: Field | None = None
    snippets: list[str] = field(default_factory=list)
    expected: Field | None = None
    actual: Field | None = None
    error_type: Field | None = None
    error_message: Field | None = None
    api_names: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)

    def value(self, name: str):
        f = getattr(self, name)
        return f.value if isinstance(f, Field) else None


def code_blocks(body: str) -> list[str]:
    blocks = [b.strip() for b in FENCE_RE.findall(body or "")]
    return [b for b in blocks if b and "INSTALLED VERSIONS" not in b and _looks_like_code(b)]


def _looks_like_code(block: str) -> bool:
    """Keep runnable code; drop pure tracebacks and output dumps."""
    if block.lstrip().startswith("Traceback"):
        return False
    return bool(re.search(r"^\s*(import |from \w+ import|\w+\s*=|pd\.|\w+\.\w+\()", block, re.M))


def show_versions(body: str) -> dict[str, str]:
    """Parse a `pd.show_versions()` dump (anywhere in the body)."""
    idx = (body or "").find("INSTALLED VERSIONS")
    if idx < 0:
        return {}
    dump = body[idx: idx + 6000]
    out = {}
    for key, name in (("pandas", "pandas"), ("python", "python"), ("numpy", "numpy"), ("pyarrow", "pyarrow")):
        m = re.search(_VER_LINE.format(name=name), dump, re.M)
        if m and m.group(1).lower() not in {"none"}:
            out[key] = m.group(1).rstrip(",")
    m = _OS_RE.search(dump)
    if m:
        out["os"] = m.group(1)
    return out


def regex_record(body: str) -> BugRecord:
    """Fallback record from plain patterns. Confidence 1.0 for a show_versions line, 0.6 for loose text."""
    rec = BugRecord()
    sv = show_versions(body)
    for key, attr in (("pandas", "reported_version"), ("python", "python_version"),
                      ("numpy", "numpy_version"), ("pyarrow", "pyarrow_version"), ("os", "os")):
        if key in sv:
            setattr(rec, attr, Field(sv[key], "regex", 1.0))
    if rec.reported_version is None:
        m = _REPORTED_RE.search(body or "")
        if m:
            rec.reported_version = Field(m.group(1), "regex", 0.6)
    rec.snippets = code_blocks(body)
    m = _EXC_RE.search(body or "")
    if m:
        rec.error_type = Field(m.group(1), "regex", 0.7)
        msg = m.group(2).strip()
        if msg and not msg.startswith("```"):  # a bare "AssertionError:" before a closing fence has no message (#65778)
            rec.error_message = Field(msg[:300], "regex", 0.7)
    rec.api_names = sorted(set(re.findall(r"\b(?:pd|df|ser|s|DataFrame|Series)\.([a-z_][a-z0-9_]*)\(", body or "")))
    return rec
