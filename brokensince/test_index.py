"""Closest existing pandas tests for an issue: pick files by API name, cut out test functions, rerank with SIE Score."""

from __future__ import annotations

import ast
import re
import subprocess
from functools import lru_cache
from pathlib import Path

from . import config, sie


def checkout() -> Path:
    tag = config.load()["test_index"]["tag"]
    root = config.cache_dir() / f"pandas-tests-{tag.lstrip('v')}"
    if not (root / "pandas" / "tests").exists():
        subprocess.run(["git", "clone", "-q", "--depth", "1", "--branch", tag, "--filter=blob:none", "--sparse",
                        "https://github.com/pandas-dev/pandas.git", str(root)], check=True, timeout=600)
        subprocess.run(["git", "-C", str(root), "sparse-checkout", "set", "pandas/tests"], check=True, timeout=600)
    return root / "pandas" / "tests"


@lru_cache(maxsize=1)
def _files() -> list[Path]:
    return sorted(checkout().rglob("test_*.py"))


def _functions(path: Path) -> list[tuple[str, str]]:
    src = path.read_text(errors="replace")
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return []
    out = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_"):
            seg = ast.get_source_segment(src, node) or ""
            if 40 < len(seg) < 2500:
                out.append((node.name, seg))
    return out


def candidates(api_names: list[str], limit: int, query: str = "") -> list[dict]:
    names = [n for n in api_names if len(n) > 2 and n not in {"DataFrame", "Series", "pd", "np"}][:6]
    if not names:
        return []
    pats = [re.compile(rf"\.{re.escape(n)}\(|\b{re.escape(n)}\(") for n in names]
    files = [p for p in _files() if any(n in p.as_posix() for n in names)] or _files()
    found: list[dict] = []
    for path in files:
        text = path.read_text(errors="replace")
        if not any(p.search(text) for p in pats):
            continue
        for name, seg in _functions(path):
            hits = sum(bool(p.search(seg)) for p in pats)
            if hits:
                found.append({"file": path.relative_to(checkout().parent.parent).as_posix(), "name": name,
                              "source": seg, "hits": hits})
    words = {w for w in re.findall(r"[a-z_]{4,}", query.lower())} - {"with", "when", "pandas", "raises", "returns", "that"}
    for f in found:
        f["overlap"] = sum(w in f["source"].lower() for w in words)
    found.sort(key=lambda f: (-f["overlap"], -f["hits"], len(f["source"])))
    return found[:limit]


def similar_tests(query: str, api_names: list[str]) -> list[dict]:
    cfg = config.load()["test_index"]
    cands = candidates(api_names, cfg["max_candidates"], query)
    if not cands:
        return []
    ranked = sie.score(query[:1500], [c["source"][:1500] for c in cands])
    out = []
    for r in ranked[: cfg["top_k"]]:
        c = cands[int(r["item_id"].lstrip("d"))]
        out.append({"file": c["file"], "name": c["name"], "score": round(float(r["score"]), 3), "source": c["source"]})
    return out
