"""This week's queue (J7): arm B over the newest open pandas bug reports, the way a maintainer meets them.

`build` freezes the list (newest first by creation date, label from config, every number already in another eval file left
out) into eval/open-<date>.json and adds its sha256 to eval/FROZEN.json; existing entries are not touched. `run` checks the
sha, runs arm B on the reported release (no fixing release exists yet), and `summarize` counts what came out: reproduced on
the reported release with the harness check, dated to the first broken release, or stopped with a reason. Each case page
shows an evidence block for a person's own comment (evidence.py); post_comment is never called.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import time
from collections import Counter
from pathlib import Path

from . import config, dataset, evaluate, issues, record

DATED = ("broken_since",)  # an adjacent pair confirmed twice; a bounded range is not a date


def cfg() -> dict:
    return config.load()["open_queue"]


def _numbers(obj, out: set[int]) -> set[int]:
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == "number" and isinstance(v, int):
                out.add(v)
            else:
                _numbers(v, out)
    elif isinstance(obj, list):
        for v in obj:
            _numbers(v, out)
    return out


def known_numbers(eval_dir: Path) -> set[int]:
    """Every issue number already in an eval file (frozen sets, calibration, duplicates, candidate pools, live demo)."""
    out: set[int] = set()
    for path in sorted(eval_dir.glob("*.json")):
        if path.name.startswith("open-") or path.name == "FROZEN.json":
            continue
        _numbers(json.loads(path.read_text()), out)
    return out


def select(raw_items: list[dict], known: set[int], n: int) -> list[dict]:
    rows = []
    for raw in raw_items:
        pub = issues.public_view(raw)
        if pub["is_pull_request"] or pub["state"] != "open" or pub["number"] in known:
            continue
        rec = record.regex_record(pub["body"])
        note = dataset.exclusion("\n".join(rec.snippets), pub["labels"]) if rec.snippets else "no_code_block"
        rows.append({"number": pub["number"], "title": pub["title"], "created_at": pub["created_at"], "labels": pub["labels"],
                     "reporter_version": rec.value("reported_version"), "sandbox_note": note})
        if len(rows) == n:
            break
    return rows


def build(today: dt.date | None = None, eval_dir: Path | None = None) -> Path:
    eval_dir = eval_dir or config.ROOT / "eval"
    today = today or dt.date.today()
    name = f"open-{today:%Y%m%d}"
    path = eval_dir / f"{name}.json"
    if path.exists():
        raise SystemExit(f"{path.name} is already frozen; a new queue gets a new date")
    c = cfg()
    repo = config.load()["target"]["repo"]
    raw = issues.search(f"repo:{repo} is:issue is:open label:{c['label']}", limit=100, sort="created")
    rows = select(raw, known_numbers(eval_dir), int(c["n"]))
    path.write_text(json.dumps({"built": today.isoformat(), "rule": f"open, label {c['label']}, newest first by creation date, "
                                f"not in any other eval file; first {c['n']}; every report is run (sandbox_note is information)",
                                "issues": rows}, indent=1) + "\n")
    frozen_path = eval_dir / "FROZEN.json"
    frozen = json.loads(frozen_path.read_text())
    frozen[name] = {"file": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "n": len(rows),
                    "frozen_at": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()) + ", before the open-queue run"}
    frozen_path.write_text(json.dumps(frozen, indent=1) + "\n")
    return path


def latest_name(eval_dir: Path | None = None) -> str | None:
    names = sorted(p.stem for p in (eval_dir or config.ROOT / "eval").glob("open-*.json"))
    return names[-1] if names else None


def run(name: str | None = None, max_minutes: float = 85) -> Path:
    eval_dir = config.ROOT / "eval"
    name = name or latest_name(eval_dir)
    if not name:
        raise SystemExit("no eval/open-*.json; run `brokensince open build` first")
    path = eval_dir / f"{name}.json"
    frozen = json.loads((eval_dir / "FROZEN.json").read_text())[name]["sha256"]
    if hashlib.sha256(path.read_bytes()).hexdigest() != frozen:
        raise SystemExit(f"{path.name} changed since it was frozen")
    rows = json.loads(path.read_text())["issues"]
    root = eval_dir / "results" / name
    folder = root / "open-B"
    folder.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()
    done = evaluate.run_items([{"number": r["number"]} for r in rows], folder, "B", max_minutes, name)
    evaluate.collect(folder)
    meta_path = root / "meta.json"
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {"queue": path.name, "sha256": frozen, "chunks": []}
    from . import sie
    meta.update({"sie_mode": sie.mode(), "sie_models": sie.models(), "agent_model": config.load()["agent"]["model"]})
    meta["chunks"].append({"ran": done, "minutes": round((time.monotonic() - t0) / 60, 1),
                           "ended": time.strftime("%Y-%m-%d %H:%M:%S %Z")})
    meta_path.write_text(json.dumps(meta, indent=1) + "\n")
    summarize(root, rows)
    return root


def classify(r: dict) -> dict:
    """One open report → what the harness can say about it. A model verdict without the harness check is not 'reproduced'."""
    checks = r.get("checks") or {}
    bis = checks.get("bisect") or {}
    gate = ((r.get("sie") or {}).get("gate") or {})
    reproduced = r.get("verdict") == "reproduced" and bool(checks.get("proof"))
    if reproduced:
        stop = None
    elif gate.get("go") is False:
        stop = "sie_gate"
    elif r.get("verdict") == "reproduced":
        stop = "harness_check_failed"
    else:
        stop = r.get("verdict") or "no_report"
    return {"issue": r["issue"], "title": r.get("title", ""), "reported_version": r.get("reported_version"),
            "verdict": r.get("verdict"), "reproduced": reproduced, "bisect": bis.get("verdict") if reproduced else None,
            "first_broken": bis.get("first_broken") if reproduced and bis.get("verdict") in DATED else None,
            "oldest_tested": bis.get("oldest_tested") if reproduced else None,
            "duplicate_of": r.get("duplicate_of"), "stop": stop, "seconds": r.get("seconds"),
            "sie_usd": (r.get("sie_calls") or {}).get("usd", 0.0)}


def summarize(root: Path, rows: list[dict]) -> dict:
    folder = root / "open-B"
    results = {}
    for p in folder.glob("*.json"):
        r = json.loads(p.read_text())
        results[r["issue"]] = r
    per = [classify(results[r["number"]]) for r in rows if r["number"] in results]
    out = {"queue": f"{root.name}.json", "n": len(rows), "ran": len(per),
           "reproduced": sum(x["reproduced"] for x in per),
           "dated": sum(x["first_broken"] is not None for x in per),
           "broken_before_range": sum(x["bisect"] == "broken_before_range" for x in per),
           "stopped": sum(x["stop"] is not None for x in per),
           "stop_reasons": dict(Counter(x["stop"] for x in per if x["stop"]).most_common()),
           "duplicates_named": sum(bool(x["duplicate_of"]) for x in per),
           "sie_usd": round(sum(x["sie_usd"] or 0 for x in per), 4),
           "issues": per}
    (root / "results.json").write_text(json.dumps(out, indent=1) + "\n")
    (root / "summary.md").write_text(render(out))
    return out


def render(s: dict) -> str:
    lines = [f"# This week's queue: {s['queue']} (arm B, open reports, no fixing release yet)", "",
             f"- Reports run: {s['ran']} of {s['n']}",
             f"- Reproduced on the reported release (harness re-ran the test): {s['reproduced']}",
             f"- Dated to the first broken release: {s['dated']}",
             f"- Failing on every release back to the oldest tested: {s['broken_before_range']}",
             f"- Stopped with a reason: {s['stopped']} ({', '.join(f'{k} {v}' for k, v in s['stop_reasons'].items()) or 'none'})",
             f"- Earlier duplicate named: {s['duplicates_named']}",
             f"- SIE cost: ${s['sie_usd']}", "", "Nothing was posted to GitHub: each case page shows an evidence block for a person's own comment.", "",
             "| Issue | Reported | Outcome | First broken | Seconds |", "|---|---|---|---|---|"]
    for x in s["issues"]:
        outcome = "reproduced" if x["reproduced"] else f"stopped: {x['stop']}"
        lines.append(f"| #{x['issue']} {x['title'][:70].replace('|', '/')} | {x['reported_version'] or '-'} | {outcome} | "
                     f"{x['first_broken'] or (x['bisect'] or '-')} | {x['seconds']} |")
    return "\n".join(lines) + "\n"
