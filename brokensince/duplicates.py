"""Duplicate search: SIE Encode over pandas issues since a start date, cosine top-k, SIE Score rerank (PRD R3)."""

from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path

import numpy as np

from . import config, sie, triage

START = "2025-07-01T00:00:00Z"
TOP_K = 10


def _index_dir() -> Path:
    return config.cache_dir("dupindex")


def fetch_corpus(refresh: bool = False) -> list[dict]:
    path = _index_dir() / "issues.json"
    if path.exists() and not refresh:  # frozen corpus: same index for every eval run (D12); refresh on request only
        return json.loads(path.read_text())
    repo = config.load()["target"]["repo"]
    proc = subprocess.run(["gh", "api", "-X", "GET", "--paginate", f"repos/{repo}/issues",
                           "-f", "state=all", "-f", f"since={START}", "-f", "per_page=100",
                           "--jq", '.[] | select(.pull_request == null) | {number, title, body, created_at, state}'],
                          capture_output=True, text=True, timeout=1800)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr[-300:])
    rows = [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]
    rows = [r for r in rows if r["created_at"] >= START]
    rows.sort(key=lambda r: r["number"])
    path.write_text(json.dumps(rows))
    return rows


def _doc(r: dict) -> str:
    return triage.clean_text(r["title"], r.get("body") or "", 600)


def build_index(refresh: bool = False) -> tuple[list[dict], np.ndarray]:
    rows = fetch_corpus(refresh)
    vec_path = _index_dir() / f"vectors-{sie.mode()}.npy"
    meta_path = _index_dir() / f"vectors-{sie.mode()}.json"
    if vec_path.exists() and meta_path.exists() and json.loads(meta_path.read_text()) == [r["number"] for r in rows]:
        return rows, np.load(vec_path)
    vecs = []
    for i in range(0, len(rows), 64):
        vecs.extend(np.array(v, dtype=np.float32) for v in sie.encode([_doc(r) for r in rows[i:i + 64]]))
    mat = np.vstack(vecs)
    mat /= np.linalg.norm(mat, axis=1, keepdims=True) + 1e-9
    np.save(vec_path, mat)
    meta_path.write_text(json.dumps([r["number"] for r in rows]))
    return rows, mat


def find(number: int, title: str, body: str, created_at: str) -> list[dict]:
    """Earlier issues that look like the same report. Only issues created BEFORE this one are candidates."""
    rows, mat = build_index()
    q = np.array(sie.encode([triage.clean_text(title, body, 600)])[0], dtype=np.float32)
    q /= np.linalg.norm(q) + 1e-9
    sims = mat @ q
    order = [i for i in np.argsort(-sims) if rows[i]["number"] != number and rows[i]["created_at"] < created_at][:TOP_K]
    if not order:
        return []
    ranked = sie.score(triage.clean_text(title, body, 800), [_doc(rows[i]) for i in order])
    out = []
    for r in ranked:
        row = rows[order[int(r["item_id"].lstrip("d"))]]
        out.append({"number": row["number"], "title": row["title"], "state": row["state"],
                    "cosine": round(float(sims[order[int(r["item_id"].lstrip('d'))]]), 3), "rerank": round(float(r["score"]), 3)})
    return out[:5]
