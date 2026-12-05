"""`brokensince eval`: arms A/B over a frozen set, one result file per issue, metrics M1–M7 (PRD §3, §8).

Layout: eval/results/<stamp>/<set>-<arm>/<issue>.json, plus summary.json + summary.md for the whole stamp folder.
A run is resumable (`--out <stamp>`): issues that already have a result file are skipped, so long runs can be cut into
chunks of at most `max_minutes` (R5: the CPU guard on this host warns after ~2 h of steady load).
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

from . import config, pipeline, sielocal, sie

USD_PER_CREDIT = 1e-5  # SIE Serverless: client.estimate(...)["usd_per_credit"] = 1/100000, measured 30 Nov 2026
SETS = {"dev": "dev.json", "set": "set.json", "control": "control.json", "control2": "control2.json"}


def eval_dir() -> Path:
    return config.ROOT / "eval"


def set_items(name: str) -> list[dict]:
    return json.loads((eval_dir() / SETS[name]).read_text())


def sha256(name: str) -> str:
    return hashlib.sha256((eval_dir() / SETS[name]).read_bytes()).hexdigest()


def _slim(res: dict) -> dict:
    """Result file kept in git: everything except the long agent transcript (kept in the run folder)."""
    out = dict(res)
    if out.get("agent"):
        out["agent"] = {k: v for k, v in out["agent"].items() if k not in ("transcript", "releases")}
    return out


def check_frozen(name: str) -> None:
    """PRD §8.5: sets are frozen before any eval run. A changed file stops the run instead of producing incomparable numbers."""
    frozen = json.loads((eval_dir() / "FROZEN.json").read_text())[name]["sha256"]
    if sha256(name) != frozen:
        raise SystemExit(f"eval/{SETS[name]} changed since it was frozen (sha256 {sha256(name)[:12]} != {frozen[:12]})")


def run(set_name: str, arm: str, out: str | None = None, limit: int | None = None, max_minutes: float = 85,
        only: list[int] | None = None) -> Path:
    check_frozen(set_name)
    stamp = out or time.strftime("%Y%m%d-%H%M%S")
    folder = eval_dir() / "results" / stamp / f"{set_name}-{arm}"
    folder.mkdir(parents=True, exist_ok=True)
    items = [i for i in set_items(set_name) if not only or i["number"] in only][: limit or None]
    meta_path = folder.parent / "meta.json"
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {"sets": {}, "chunks": []}
    meta["sets"][set_name] = {"file": SETS[set_name], "sha256": sha256(set_name), "n": len(set_items(set_name))}
    meta.update({"sie_mode": sie.mode(), "sie_models": sie.models(), "agent_model": config.load()["agent"]["model"],
                 "max_turns": config.load()["agent"]["max_turns"]})
    t0 = time.monotonic()
    done = run_items(items, folder, arm, max_minutes, stamp)
    collect(folder)
    meta["chunks"].append({"set": set_name, "arm": arm, "ran": done, "minutes": round((time.monotonic() - t0) / 60, 1),
                           "ended": time.strftime("%Y-%m-%d %H:%M:%S %Z")})
    meta_path.write_text(json.dumps(meta, indent=1))
    from . import metrics
    metrics.write_summary(folder.parent)
    return folder.parent


def run_items(items: list[dict], folder: Path, arm: str, max_minutes: float, stamp: str) -> int:
    """The resumable loop shared by frozen-set runs and the open queue: one result file per issue, quota hits keep nothing."""
    label = folder.name
    if arm == "B":
        print("SIE:", sielocal.up())
    t0, done = time.monotonic(), 0
    try:
        for item in items:
            path = folder / f"{item['number']}.json"
            if path.exists():
                continue
            if (time.monotonic() - t0) / 60 > max_minutes:
                print(f"chunk limit {max_minutes} min reached; resume with --out {stamp}")
                break
            ok, why = sielocal.disk_ok(needs_sie=arm == "B")
            if not ok:
                print("R5 disk stop:", why)
                break
            os.environ["BROKENSINCE_SIE_LOG"] = str(folder / f"{item['number']}.sie.jsonl")
            try:
                res = pipeline.triage_issue(item["number"], arm, fixed_in=item.get("fixed_in"),
                                            reported=item.get("reported_version"), pyarrow=item.get("pyarrow"))
            except Exception as exc:  # one broken issue must not end the run; it counts as not reproduced
                res = {"issue": item["number"], "arm": arm, "verdict": "harness_error",
                       "error": f"{type(exc).__name__}: {exc}"[:500], "checks": {}}
            if quota_hit(res):  # an account limit is not an agent answer: keep no result, stop, resume later (D17)
                print(f"#{item['number']}: Claude account limit hit; nothing recorded. Resume with --out {stamp}", flush=True)
                break
            res["sie_calls"] = _sie_calls(folder / f"{item['number']}.sie.jsonl")
            path.write_text(json.dumps(_slim(res), indent=1, default=str))
            done += 1
            print(f"{label} #{item['number']}: {res.get('verdict')} proof={res.get('checks', {}).get('proof')} "
                  f"{res.get('seconds')}s", flush=True)
    finally:
        if arm == "B":
            print("SIE:", sielocal.down())
        os.environ.pop("BROKENSINCE_SIE_LOG", None)
    return done


def quota_hit(res: dict) -> bool:
    err = ((res.get("agent") or {}).get("error") or "").lower()
    return "hit your" in err and "limit" in err


def collect(folder: Path) -> int:
    """Copy each run's action log and final test next to its result file, so committed results stand alone."""
    copied = 0
    for res_path in folder.glob("*.json"):
        run_dir = Path(json.loads(res_path.read_text()).get("run_dir") or "/nonexistent")
        for src, suffix in (("actions.jsonl", ".actions.jsonl"), ("test_repro.py", ".test.py")):
            dst = res_path.with_suffix(suffix)
            if (run_dir / src).exists() and not dst.exists():
                dst.write_text((run_dir / src).read_text())
                copied += 1
    return copied


def _sie_calls(path: Path) -> dict:
    if not path.exists():
        return {"calls": 0, "seconds": 0.0, "by_task": {}}
    rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    by: dict = {}
    for r in rows:
        by[r["task"]] = by.get(r["task"], 0) + 1
    credits = sum(int(((r.get("usage") or {}).get("credits_charged")) or 0) for r in rows)
    return {"calls": len(rows), "seconds": round(sum(r["seconds"] for r in rows), 1), "by_task": by,
            "failed": sum(not r["ok"] for r in rows), "credits": credits, "usd": round(credits * USD_PER_CREDIT, 5)}

