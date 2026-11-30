"""Parse pandas doc/source/whatsnew/v*.rst → {issue: (fixed_in_version, section)} (PRD §8 ground truth)."""

from __future__ import annotations

import re
from pathlib import Path

from packaging.version import InvalidVersion, Version

SECTIONS = ("Fixed regressions", "Bug fixes")
_ISSUE_RE = re.compile(r":issue:`(\d+)`")
_FILE_RE = re.compile(r"^v(\d+\.\d+\.\d+)\.rst$")


def parse_text(text: str) -> dict[int, str]:
    """Map issue number → top-level section ('Fixed regressions' | 'Bug fixes') for one whatsnew file.

    Top-level sections are underlined with '~'; '^' subsections (e.g. 'Datetimelike') inherit their parent.
    """
    lines = text.splitlines()
    current: str | None = None
    out: dict[int, str] = {}
    for i, line in enumerate(lines):
        nxt = lines[i + 1] if i + 1 < len(lines) else ""
        if nxt and set(nxt) == {"~"} and len(nxt) >= len(line.strip()) > 0:
            current = line.strip()
            continue
        if nxt and set(nxt) == {"-"} and len(nxt) >= len(line.strip()) > 0:
            current = None  # page title
            continue
        if current in SECTIONS:
            for num in _ISSUE_RE.findall(line):
                out.setdefault(int(num), current)
    return out


def parse_dir(whatsnew_dir: Path, min_version: str = "3.0.1") -> dict[int, dict]:
    """All issues fixed in releases >= min_version. An issue listed in several files keeps the earliest release."""
    floor = Version(min_version)
    found: list[tuple[Version, Path]] = []
    for path in whatsnew_dir.glob("v*.rst"):
        m = _FILE_RE.match(path.name)
        if not m:
            continue
        try:
            v = Version(m.group(1))
        except InvalidVersion:
            continue
        if v >= floor:
            found.append((v, path))
    out: dict[int, dict] = {}
    for v, path in sorted(found):
        for issue, section in parse_text(path.read_text()).items():
            out.setdefault(issue, {"fixed_in": str(v), "section": section})
    return out
