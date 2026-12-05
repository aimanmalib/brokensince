"""JB9: a second control set (n = 40) and the paired test that pools it with the first (n = 20).

`build` draws with the rule of eval/control.json (closed issue, code block, one of dataset.CONTROL_LABELS, created on or after
[control2].created_since) from every search page, drops any issue already in an eval file, shuffles with a new seed and keeps
[control2].n. It writes eval/control2.json and adds its sha256 to eval/FROZEN.json; existing entries are not touched.
`paired` pairs each issue's arm A and arm B answers (metrics.control_correct) over both control sets and runs an exact
McNemar test on the discordant pairs. Every number it prints comes from the committed result files.
"""

from __future__ import annotations

import hashlib
import json
import random
import time
from math import comb
from pathlib import Path

from . import config, dataset, issues, metrics, record


def cfg() -> dict:
    return config.load()["control2"]


def _walk(obj, out: set[int]) -> None:
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in ("number", "duplicate_of", "issue") and isinstance(v, int):
                out.add(v)
            elif isinstance(k, str) and k.isdigit():
                out.add(int(k))
                _walk(v, out)
            else:
                _walk(v, out)
    elif isinstance(obj, list):
        for v in obj:
            if isinstance(v, int):
                out.add(v)
            else:
                _walk(v, out)


def known_numbers(eval_dir: Path, own_file: str) -> set[int]:
    """Every issue number in any eval file (frozen sets, calibration, duplicates and their targets, pools, queues)."""
    out: set[int] = set()
    for path in sorted(eval_dir.glob("*.json")):
        if path.name not in ("FROZEN.json", own_file):
            _walk(json.loads(path.read_text()), out)
    return out


def pool(known: set[int], since: str, pages: int, repo: str) -> list[dict]:
    seen: dict[int, dict] = {}
    for label in dataset.CONTROL_LABELS:
        q = f'repo:{repo} is:issue is:closed created:>={since} label:"{label}"'
        for page in range(1, pages + 1):
            items = issues.search(q, page=page)
            for item in items:
                n = item["number"]
                if n in known or n in seen or "pull_request" in item:
                    continue
                pub = issues.public_view(issues.fetch(n))
                rec = record.regex_record(pub["body"])
                seen[n] = {"number": n, "url": pub["url"], "title": pub["title"], "created_at": pub["created_at"],
                           "labels": pub["labels"], "control_label": label, "has_code": bool(rec.snippets),
                           "body_chars": len(pub["body"]), "expected": "not_reproducible_or_not_a_bug_or_duplicate"}
            if len(items) < 100:
                break
    return sorted((r for r in seen.values() if r["has_code"]), key=lambda r: r["number"])


def draw(rows: list[dict], n: int, seed: int) -> list[dict]:
    rows = sorted(rows, key=lambda r: r["number"])
    random.Random(seed).shuffle(rows)
    return sorted(rows[:n], key=lambda r: r["number"])


def build(eval_dir: Path | None = None) -> dict:
    eval_dir = eval_dir or config.ROOT / "eval"
    c = cfg()
    path = eval_dir / c["file"]
    if path.exists():
        raise SystemExit(f"{path.name} is already frozen; a new control set gets a new file")
    rows = pool(known_numbers(eval_dir, c["file"]), c["created_since"], int(c["search_pages"]),
                config.load()["target"]["repo"])
    chosen = draw(rows, int(c["n"]), int(c["seed"]))
    path.write_text(json.dumps(chosen, indent=1) + "\n")
    frozen_path = eval_dir / "FROZEN.json"
    frozen = json.loads(frozen_path.read_text())
    frozen[path.stem] = {"file": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "n": len(chosen),
                         "frozen_at": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()) + ", before any control2 run",
                         "rule": f"control.json rule (closed, code block, labels {', '.join(dataset.CONTROL_LABELS)}, created "
                                 f">= {c['created_since']}), not in any other eval file; pool {len(rows)}, seed {c['seed']}"}
    frozen_path.write_text(json.dumps(frozen, indent=1) + "\n")
    return {"file": path.name, "pool": len(rows), "n": len(chosen)}


def mcnemar_exact(b: int, c: int) -> float:
    """Two-sided exact McNemar p: binomial(b + c, 1/2) on the discordant pairs."""
    n = b + c
    if n == 0:
        return 1.0
    tail = sum(comb(n, k) for k in range(min(b, c) + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def _answers(folder: Path, items: dict[int, dict]) -> dict[int, bool]:
    return {r["issue"]: metrics.control_correct(r, items.get(r["issue"], {}))
            for r in (json.loads(p.read_text()) for p in sorted(folder.glob("*.json")))}


def paired(results_dir: Path, eval_dir: Path, sources: list[tuple[str, str, str]]) -> dict:
    """sources = (stamp, set name, set file). Only issues with both arms answered are paired."""
    out = {"sets": [], "b_only": 0, "a_only": 0, "both": 0, "neither": 0}
    for stamp, name, file in sources:
        items = {i["number"]: i for i in json.loads((eval_dir / file).read_text())}
        a = _answers(results_dir / stamp / f"{name}-A", items)
        b = _answers(results_dir / stamp / f"{name}-B", items)
        nums = sorted(set(a) & set(b))
        row = {"stamp": stamp, "set": name, "n": len(nums), "A_correct": sum(a[n] for n in nums),
               "B_correct": sum(b[n] for n in nums), "b_only": sorted(n for n in nums if b[n] and not a[n]),
               "a_only": sorted(n for n in nums if a[n] and not b[n])}
        row["p"] = mcnemar_exact(len(row["b_only"]), len(row["a_only"]))
        out["sets"].append(row)
        out["b_only"] += len(row["b_only"])
        out["a_only"] += len(row["a_only"])
        out["both"] += sum(a[n] and b[n] for n in nums)
        out["neither"] += sum(not a[n] and not b[n] for n in nums)
    out["n"] = sum(s["n"] for s in out["sets"])
    out["A_correct"] = sum(s["A_correct"] for s in out["sets"])
    out["B_correct"] = sum(s["B_correct"] for s in out["sets"])
    out["p"] = mcnemar_exact(out["b_only"], out["a_only"])
    return out


def render(p: dict) -> str:
    lines = ["# Control sets pooled: SIE + Claude (arm B) vs Claude alone (arm A), paired by issue", "",
             "Correct = the control rule in `brokensince/metrics.py` (`control_correct`). Exact McNemar test, two-sided, on the "
             "issues where exactly one arm was right.", "",
             "| Set | n | arm B correct | arm A correct | only B right | only A right | exact McNemar p |", "|---|---|---|---|---|---|---|"]
    for s in p["sets"]:
        lines.append(f"| `{s['set']}` ({s['stamp']}) | {s['n']} | {s['B_correct']} | {s['A_correct']} | {len(s['b_only'])} | "
                     f"{len(s['a_only'])} | {s['p']:.4f} |")
    lines.append(f"| **pooled** | {p['n']} | {p['B_correct']} | {p['A_correct']} | {p['b_only']} | {p['a_only']} | {p['p']:.4f} |")
    lines += ["", f"Both right {p['both']}, both wrong {p['neither']}."]
    for s in p["sets"]:
        lines.append(f"- `{s['set']}`: only B right {s['b_only'] or 'none'}; only A right {s['a_only'] or 'none'}")
    return "\n".join(lines) + "\n"


def write_paired(stamp: str | None = None) -> dict:
    eval_dir = config.ROOT / "eval"
    results = eval_dir / "results"
    c = cfg()
    stamp = stamp or sorted(p.name for p in results.glob("control2-*") if p.is_dir())[-1]
    p = paired(results, eval_dir, [(c["first_stamp"], "control", "control.json"), (stamp, "control2", c["file"])])
    (results / stamp / "paired.json").write_text(json.dumps(p, indent=1) + "\n")
    text = render(p)
    (results / stamp / "paired.md").write_text(text)
    return {**p, "text": text}
