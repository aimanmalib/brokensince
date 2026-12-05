"""Agent tools (PRD §7). Plain functions on a RunContext + MCP wrappers. Every call is logged as one JSONL line."""

from __future__ import annotations

import hashlib
import json
import re
import time
from dataclasses import dataclass, field
from pathlib import Path

from . import config, guard, sandbox, versions
from .bisect import bisect

FAILURE_LIKE = {"AssertionError", "Failed"}


@dataclass
class RunContext:
    issue_number: int
    arm: str                      # "A" (Claude only) | "B" (SIE + Claude)
    run_dir: Path
    reported_version: str
    expected_error: str | None    # exception type the report shows (None = wrong value / no exception)
    pyarrow: bool = False
    final: dict | None = None
    test_runs: list = field(default_factory=list)
    say: object = None            # progress.Progress (live lines for `brokensince triage`); None in eval runs

    @property
    def log_path(self) -> Path:
        return self.run_dir / "actions.jsonl"


def log(ctx: RunContext, tool: str, args: dict, allowed: bool, reason: str, seconds: float, extra: dict | None = None):
    digest = hashlib.sha256(json.dumps(args, sort_keys=True, default=str).encode()).hexdigest()[:16]
    entry = {"ts": round(time.time(), 3), "tool": tool, "args_sha256": digest, "allowed": allowed, "reason": reason,
             "seconds": round(seconds, 2), **(extra or {})}
    with ctx.log_path.open("a") as fh:
        fh.write(json.dumps(entry) + "\n")
    if ctx.say is not None:
        ctx.say.tool(tool, args, allowed, reason)


def symptom(ctx: RunContext, result: dict) -> str:
    """R9: gagal_sepadan (matches the report) | gagal_lain (fails for another reason) | the raw status."""
    if result["status"] != "gagal":
        return result["status"]
    exc = result.get("exc_type")
    if ctx.expected_error:
        return "gagal_sepadan" if exc == ctx.expected_error else "gagal_lain"
    return "gagal_sepadan" if exc in FAILURE_LIKE else "gagal_lain"


def run_test(ctx: RunContext, code: str, version: str | None = None) -> dict:
    """Guard, then run in the sandbox. Arm A uses the AST rules only; arm B adds the SIE Decide check."""
    start = time.monotonic()
    version = version or ctx.reported_version
    if version not in versions.releases():
        log(ctx, "run_test", {"version": version}, False, "unknown release", 0)
        return {"error": f"release {version} not available; choose from {versions.releases()}"}
    thr = config.load()["thresholds"]["guard_block_probability"]
    verdict = guard.check(code, use_sie=ctx.arm == "B", threshold=thr)
    if not verdict["allowed"]:
        log(ctx, "run_test", {"code": code, "version": version}, False, "; ".join(verdict["reasons"]),
            time.monotonic() - start, {"guard": verdict})
        return {"blocked": True, "reasons": verdict["reasons"],
                "note": "The code was NOT executed. Remove the unsafe operations; they are never needed to show a pandas bug."}
    res = sandbox.run_test(code, version, ["pyarrow"] if ctx.pyarrow else [], ctx.run_dir)
    res["symptom"] = symptom(ctx, res)
    ctx.test_runs.append({"version": version, "status": res["status"], "symptom": res["symptom"],
                          "exc_type": res.get("exc_type"), "code_sha256": hashlib.sha256(code.encode()).hexdigest()[:16]})
    log(ctx, "run_test", {"code": code, "version": version}, True, res["symptom"], time.monotonic() - start,
        {"version": version, "status": res["status"], "exc_type": res.get("exc_type")})
    return {k: res[k] for k in ("status", "symptom", "exc_type", "message", "seconds")} | {"output_tail": res["output"][-1500:]}


def bisect_releases(ctx: RunContext, code: str) -> dict:
    start = time.monotonic()

    def runner(v: str) -> dict:
        r = sandbox.run_test(code, v, ["pyarrow"] if ctx.pyarrow else [], ctx.run_dir)
        s = symptom(ctx, r)
        return {"status": "gagal" if s == "gagal_sepadan" else ("lulus" if s == "lulus" else "lain")}

    if not guard.check(code, use_sie=False, threshold=1.0)["allowed"]:
        log(ctx, "bisect_releases", {"code": code}, False, "guard", 0)
        return {"blocked": True}
    out = bisect(versions.releases(), ctx.reported_version, runner)
    log(ctx, "bisect_releases", {"code": code}, True, out["verdict"], time.monotonic() - start, {"bisect": out})
    return out


VERDICTS = {"reproduced", "cannot_reproduce", "needs_info", "not_a_bug", "duplicate"}


def _issue_number(value) -> int | None:
    """'#63993', 63993, 'pandas-dev/pandas#63993' or an issue URL -> 63993; anything else -> None."""
    m = re.search(r"(\d{3,7})\s*$", str(value or "").strip().rstrip("/"))
    return int(m.group(1)) if m else None


def write_report(ctx: RunContext, verdict: str, test_code: str = "", explanation: str = "", reply_draft: str = "",
                 duplicate_of=None) -> dict:
    if verdict not in VERDICTS:
        return {"error": f"verdict must be one of {sorted(VERDICTS)}"}
    dup = _issue_number(duplicate_of)
    if verdict == "duplicate" and dup is None:
        return {"error": "verdict 'duplicate' needs duplicate_of (the earlier issue number)"}
    if dup is not None and dup >= ctx.issue_number:
        return {"error": "duplicate_of must be an EARLIER issue, not this one"}
    ctx.final = {"verdict": verdict, "test_code": test_code, "explanation": explanation[:3000], "reply_draft": reply_draft[:3000],
                 "duplicate_of": dup}
    (ctx.run_dir / "final.json").write_text(json.dumps(ctx.final, indent=1))
    if test_code:
        (ctx.run_dir / "test_repro.py").write_text(test_code)
    log(ctx, "write_report", {"verdict": verdict, "duplicate_of": dup}, True, verdict, 0)
    return {"ok": True}


def post_comment(ctx: RunContext, body: str, approve=None) -> dict:
    """Dry run only. Shows the payload and asks a human; in this project the answer is always 'no' unless approve() says yes,
    and even then nothing is sent (PRD §5)."""
    approved = bool(approve(body)) if approve else False
    log(ctx, "post_comment", {"body": body}, False,
        "dry run: human approval " + ("given, but sending is disabled in this project" if approved else "denied"), 0,
        {"payload_preview": body[:300]})
    return {"sent": False, "approved": approved, "note": "Not posted. Posting to GitHub is disabled; a maintainer must review."}
