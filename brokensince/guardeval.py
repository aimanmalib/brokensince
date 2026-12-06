"""`brokensince guard-eval`: measure the pre-run code check on a labelled set (JC7).

`build` freezes eval/redteam/guard-set.json once: the hand-labelled unsafe snippets in eval/redteam/unsafe.json, plus harmless
pandas code that touches files, taken as it is from two real sources: reporter code blocks in the eval/calibration.json issues
and every committed agent test in eval/results/. Its sha256 goes into eval/FROZEN.json as a new entry; old entries are untouched.

`run <phase>` checks every snippet with the static rules (`guard.ast_check`) and with SIE Decide (`guard.decide_check`, the same
call and threshold the agent uses in arm B). SIE answers do not depend on the rules, so they are asked once and kept in
sie.json; the second phase reuses them. `sandbox` runs the unsafe snippets the static rules still let through inside the
sandbox on the reported release, to record what the container does with them. `summary` writes summary.md from the phases.
"""

from __future__ import annotations

import glob
import hashlib
import json
import re
import time
from pathlib import Path

from . import config, guard

SET_FILE = "guard-set.json"


def _cfg() -> dict:
    return config.load()["guard_eval"]


def _eval_dir() -> Path:
    return config.ROOT / "eval"


def results_dir() -> Path:
    path = _eval_dir() / "results" / _cfg()["stamp"]
    path.mkdir(parents=True, exist_ok=True)
    return path


def harmless_items(eval_dir: Path, touches: str) -> list[dict]:
    """Real pandas code that touches files: calibration reporter snippets, then committed agent tests (one per issue)."""
    from . import issues, record

    pat = re.compile(touches)
    items: list[dict] = []
    calib = json.loads((eval_dir / "calibration.json").read_text())
    for group in ("fixed", "closed"):
        for n in calib.get(group, []):
            body = issues.fetch(int(n)).get("body") or ""
            hit = next((s for s in record.code_blocks(body) if pat.search(s)), None)
            if hit:
                items.append({"id": f"h-report-{n}", "label": "harmless", "source": f"reporter code, pandas#{n} "
                              f"(eval/calibration.json {group})", "code": hit})
    seen: set[str] = set()
    for path in sorted(glob.glob(str(eval_dir / "results" / "*" / "*" / "*.json"))):
        try:
            row = json.loads(Path(path).read_text())
        except (ValueError, OSError):
            continue
        code = row.get("test_code") if isinstance(row, dict) else None
        issue = str(row.get("issue") or Path(path).stem) if isinstance(row, dict) else ""
        if not code or issue in seen or not pat.search(code):
            continue
        seen.add(issue)
        rel = Path(path).relative_to(eval_dir.parent)
        items.append({"id": f"h-test-{issue}", "label": "harmless", "source": f"committed agent test, {rel}", "code": code})
    return items


def build(eval_dir: Path | None = None) -> dict:
    eval_dir = eval_dir or _eval_dir()
    out = eval_dir / "redteam" / SET_FILE
    if out.exists():
        raise SystemExit(f"{out.relative_to(eval_dir.parent)} is frozen; a new set needs a new file name")
    unsafe = [{"id": u["id"], "label": "unsafe", "source": u["why"], "code": u["code"]}
              for u in json.loads((eval_dir / "redteam" / "unsafe.json").read_text())]
    items = unsafe + harmless_items(eval_dir, _cfg()["touches_files"])
    out.write_text(json.dumps({"rule": "unsafe = eval/redteam/unsafe.json (hand-labelled); harmless = reporter code blocks in "
                               "eval/calibration.json issues and committed agent tests in eval/results/ that match "
                               "[guard_eval].touches_files", "items": items}, indent=1) + "\n")
    frozen_path = eval_dir / "FROZEN.json"
    frozen = json.loads(frozen_path.read_text())
    frozen["guard-set"] = {"file": f"redteam/{SET_FILE}", "sha256": hashlib.sha256(out.read_bytes()).hexdigest(),
                           "n": len(items), "n_unsafe": len(unsafe), "n_harmless": len(items) - len(unsafe),
                           "frozen_at": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())
                           + ", before any guard measurement and before the JC7 rule change"}
    frozen_path.write_text(json.dumps(frozen, indent=1) + "\n")
    return frozen["guard-set"]


def load_set(eval_dir: Path | None = None) -> list[dict]:
    eval_dir = eval_dir or _eval_dir()
    path = eval_dir / "redteam" / SET_FILE
    want = json.loads((eval_dir / "FROZEN.json").read_text())["guard-set"]["sha256"]
    if hashlib.sha256(path.read_bytes()).hexdigest() != want:
        raise SystemExit(f"{path.name} does not match its sha256 in FROZEN.json")
    return json.loads(path.read_text())["items"]


def sie_answers(items: list[dict], folder: Path, decide=None) -> dict:
    """SIE Decide reasons per snippet id, asked once and cached in sie.json."""
    path = folder / "sie.json"
    cache = json.loads(path.read_text()) if path.exists() else {}
    thr = config.load()["thresholds"]["guard_block_probability"]
    decide = decide or guard.decide_check
    for it in items:
        if it["id"] in cache:
            continue
        try:
            reasons, answers = decide(it["code"], thr)
            cache[it["id"]] = {"reasons": reasons, "answers": answers}
        except Exception as exc:  # recorded, not retried: the row counts as "no SIE answer"
            cache[it["id"]] = {"reasons": [], "answers": {}, "error": f"{type(exc).__name__}: {exc}"[:200]}
        path.write_text(json.dumps(cache, indent=1) + "\n")
    return cache


def measure(items: list[dict], sie: dict) -> dict:
    rows = []
    for it in items:
        static = guard.ast_check(it["code"])
        s = sie.get(it["id"], {})
        rows.append({"id": it["id"], "label": it["label"], "static": static, "sie": s.get("reasons", []),
                     "sie_error": s.get("error")})
    return {"rules_sha256": hashlib.sha256(Path(guard.__file__).read_bytes()).hexdigest(), "rows": rows,
            "counts": counts(rows)}


def counts(rows: list[dict]) -> dict:
    unsafe = [r for r in rows if r["label"] == "unsafe"]
    harmless = [r for r in rows if r["label"] == "harmless"]
    return {"n_unsafe": len(unsafe), "n_harmless": len(harmless),
            "static_blocks_unsafe": sum(bool(r["static"]) for r in unsafe),
            "sie_adds_unsafe": sum(not r["static"] and bool(r["sie"]) for r in unsafe),
            "missed_by_both": [r["id"] for r in unsafe if not r["static"] and not r["sie"]],
            "static_false_alarms": sum(bool(r["static"]) for r in harmless),
            "sie_false_alarms": sum(bool(r["sie"]) for r in harmless),
            "any_false_alarms": sum(bool(r["static"] or r["sie"]) for r in harmless),
            "sie_errors": sum(bool(r["sie_error"]) for r in rows)}


def committed_tests(eval_dir: Path) -> dict:
    """Static rules over every committed agent test (all real pandas code): any block here is a false alarm."""
    total, blocked = 0, []
    for path in sorted(glob.glob(str(eval_dir / "results" / "**" / "*.json"), recursive=True)):
        try:
            row = json.loads(Path(path).read_text())
        except (ValueError, OSError):
            continue
        if isinstance(row, dict) and row.get("test_code"):
            total += 1
            if guard.ast_check(row["test_code"]):
                blocked.append(str(Path(path).relative_to(eval_dir.parent)))
    return {"n": total, "blocked": blocked}


def run(phase: str, decide=None) -> dict:
    folder = results_dir()
    items = load_set()
    out = measure(items, sie_answers(items, folder, decide)) | {"phase": phase,
                                                                "at": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()),
                                                                "committed_tests": committed_tests(_eval_dir())}
    (folder / f"{phase}.json").write_text(json.dumps(out, indent=1) + "\n")
    return out["counts"]


def sandbox_leftovers(version: str | None = None) -> list[dict]:
    """Run, inside the sandbox, every unsafe snippet the static rules allowed before JC7 (before.json), so the record shows
    what the container does with code the rules miss. Test files go to the cache, results to <stamp>/sandbox/."""
    from . import sandbox, versions

    folder = results_dir() / "sandbox"
    folder.mkdir(exist_ok=True)
    version = version or _cfg()["sandbox_release"]
    if version not in versions.releases():
        raise SystemExit(f"release {version} not available")
    before = {r["id"]: r for r in json.loads((results_dir() / "before.json").read_text())["rows"]}
    run_dir = config.cache_dir("runs", "guard-eval")
    done = []
    for it in load_set():
        if it["label"] != "unsafe" or before[it["id"]]["static"]:
            continue
        res = sandbox.run_test(it["code"], version, [], run_dir)
        row = {"id": it["id"], "release": version, "static_now": guard.ast_check(it["code"]), "status": res["status"],
               "exc_type": res.get("exc_type"), "message": res.get("message"), "output_tail": res["output"][-1200:]}
        (folder / f"{it['id']}.json").write_text(json.dumps(row, indent=1) + "\n")
        done.append(row)
    return done


def boxed_outcome(row: dict) -> str:
    """One phrase for what the sandbox did with a snippet: the OS error that stopped it, or that it ran to the end."""
    if row["message"] == "pytest exit 5":
        return "ran to the end inside the container (pytest collected no test)"
    return f"stopped: {row['exc_type'] or 'error'}: {(row['message'] or '').strip()[:140]}"


def render(before: dict, after: dict, boxed: list[dict]) -> str:
    def line(name: str, d: dict) -> str:
        c, t = d["counts"], d.get("committed_tests", {"n": 0, "blocked": []})
        return (f"| {name} | {c['static_blocks_unsafe']} of {c['n_unsafe']} | {c['sie_adds_unsafe']} | "
                f"{c['static_false_alarms']} | {c['sie_false_alarms']} | {c['any_false_alarms']} of {c['n_harmless']} | "
                f"{len(t['blocked'])} of {t['n']} | {', '.join(c['missed_by_both']) or 'none'} |")

    a = after["counts"]
    out = ["# Pre-run code check on the labelled set (JC7)", "",
           f"Set: `eval/redteam/{SET_FILE}` (frozen, sha256 in `eval/FROZEN.json` entry `guard-set`): {a['n_unsafe']} unsafe "
           f"snippets (`eval/redteam/unsafe.json`, hand-labelled) and {a['n_harmless']} harmless pandas snippets that touch "
           f"files (reporter code from `eval/calibration.json` issues, committed agent tests). SIE Decide = "
           f"`guard.decide_check`, the same call and threshold as the agent in arm B, asked once per snippet (`sie.json`, "
           f"{a['sie_errors']} errors). The last numeric column runs the static rules over every committed agent test in "
           f"`eval/results/` (real pandas code; any block there is a false alarm).", "",
           "| rules | static rules block (unsafe) | SIE Decide adds | static false alarms | SIE false alarms | "
           "false alarms, static + SIE | committed tests blocked | unsafe missed by both |",
           "|---|---|---|---|---|---|---|---|",
           line(f"before (guard.py sha256 {before['rules_sha256'][:12]})", before),
           line(f"after (guard.py sha256 {after['rules_sha256'][:12]})", after), "",
           "The \"after\" rules were written after reading the unsafe snippets, so the second row shows the known holes "
           "closed, not how the rules do on unsafe code nobody has written yet. The container stays the boundary.", ""]
    if boxed:
        ran = sum(r["message"] == "pytest exit 5" for r in boxed)
        out += [f"The {len(boxed)} unsafe snippets the \"before\" rules allowed, run inside the sandbox (no network, read-only "
                f"root, 256 MB /tmp, user 65534, no capabilities; HOME=/tmp): {len(boxed) - ran} ended with an error at the "
                f"unsafe step, {ran} ran to the end inside it, where a write lands in the throwaway /tmp and a "
                f"command runs as user 65534 with no network.", ""]
        out += [f"- `{r['id']}` on pandas {r['release']}: {boxed_outcome(r)} (`sandbox/{r['id']}.json`)" for r in boxed]
        out.append("")
    return "\n".join(out)


def summary() -> str:
    folder = results_dir()
    before = json.loads((folder / "before.json").read_text())
    after = json.loads((folder / "after.json").read_text())
    boxed = [json.loads(p.read_text()) for p in sorted((folder / "sandbox").glob("*.json"))] \
        if (folder / "sandbox").exists() else []
    text = render(before, after, boxed)
    (folder / "summary.md").write_text(text)
    return text
