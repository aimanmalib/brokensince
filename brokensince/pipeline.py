"""One issue end to end, for either arm. Arm A = Claude + sandbox on the raw issue. Arm B = SIE record/decide first, then Claude.

After the agent finishes, the harness checks the work itself (the model's word is not proof):
- the final test is re-run on the reported release → must be gagal_sepadan;
- when the fixing release is known (eval), it is run there → must be lulus;
- the first broken release is bisected (R10).
"""

from __future__ import annotations

import json
import re
import time
import uuid
from pathlib import Path

from . import agent, config, progress, sie, dataset, duplicates, issues, record, sandbox, test_index, tools, triage, versions


def _prompt_a(pub: dict, reported: str, pyarrow: bool) -> str:
    return (f"GitHub issue pandas-dev/pandas#{pub['number']}\nTitle: {pub['title']}\n\n{pub['body']}\n\n"
            f"Reported release to test: pandas {reported}. Available releases: {', '.join(versions.releases())}."
            f"{' pyarrow is installed.' if pyarrow else ''}")


def _templates(similar: list[dict]) -> str:
    cfg = config.load()["test_index"]
    picked = similar[: cfg["prompt_k"]]
    if not picked:
        return ""
    body = "\n\n".join(f"# {s['file']}::{s['name']}\n{s['source'][: cfg['prompt_chars']]}" for s in picked)
    return f"\n\nClosest existing pandas test (style template, ranked by SIE Score):\n```python\n{body}\n```"


def _dups(dups: list[dict] | None) -> str:
    if not dups:
        return ""
    lines = "\n".join(f"- #{d['number']} ({d['state']}, cosine {d['cosine']}): {d['title']}" for d in dups[:3])
    return f"Possible earlier duplicates found by SIE Encode + Score:\n{lines}\n\n"


def _prompt_b(pub: dict, rec: record.BugRecord, decision: dict, reported: str, pyarrow: bool,
              similar: list[dict] | None = None, similar_dups: list[dict] | None = None) -> str:
    fields = {k: v for k, v in rec.to_dict().items() if k != "snippets" and v}
    snippets = "\n\n".join(f"```python\n{s[:3000]}\n```" for s in rec.snippets[:3])
    return (f"GitHub issue pandas-dev/pandas#{pub['number']}: {pub['title']}\n\n{_dups(similar_dups)}"
            f"Typed record extracted by SIE (value, source, confidence):\n{json.dumps(fields, indent=0)[:2500]}\n\n"
            f"SIE decision: kind={decision['kind']['answer']}, example={decision['reproducible_here']['answer']}, "
            f"regression={decision['is_regression']['answer']} (p={decision['is_regression']['p_yes']}).\n\n"
            f"Reporter's code:\n{snippets}\n\nReport text (template, version dump and traceback frames removed):\n"
            f"{triage.clean_text('', pub['body'], 1500)}\n\n"
            f"Reported release to test: pandas {reported}.{' pyarrow is installed.' if pyarrow else ''}"
            f"{_templates(similar or [])}")


def resolve(pub: dict, rec: record.BugRecord) -> tuple[str | None, str]:
    return dataset.resolve_version(rec.value("reported_version"), pub["created_at"], versions.releases())


def triage_issue(number: int, arm: str = "B", fixed_in: str | None = None, reported: str | None = None,
                 pyarrow: bool | None = None, out_root: Path | None = None, bisect_on: bool = True,
                 say: progress.Progress | None = None) -> dict:
    t0 = time.monotonic()
    say = say or progress.Progress()
    pub = issues.public_view(issues.fetch(number))
    say.issue(number, pub["title"], pub["body"])
    truth = record.regex_record(pub["body"])
    run_dir = (out_root or config.cache_dir("runs")) / f"{number}-{arm}-{uuid.uuid4().hex[:6]}"
    run_dir.mkdir(parents=True, exist_ok=True)
    if pyarrow is None:
        pyarrow = bool(re.search(r"pyarrow|ArrowDtype|\[pyarrow\]", "\n".join(truth.snippets)))
    result: dict = {"issue": number, "url": pub["url"], "title": pub["title"], "arm": arm, "run_dir": str(run_dir),
                    "fixed_in": fixed_in, "sie": None, "agent": None, "checks": {}}
    rec = truth
    if arm == "B":
        rec, meta = triage.sie_record(pub["title"], pub["body"])
        decision = triage.decide(pub["title"], pub["body"])
        go, why = triage.gate(decision, rec)
        say.record(rec.to_dict(), truth.api_names)
        say.decision(decision, go, why)
        result["sie"] = {"record": rec.to_dict(), "extract": meta, "decision": decision, "gate": {"go": go, "reason": why}}
        if go:
            try:
                dups = duplicates.find(number, pub["title"], pub["body"], pub["created_at"])
                opt = sie.options()
                result["sie"]["duplicates"] = [d for d in dups if d[opt["duplicate_field"]] >= opt["duplicate_min"]]
                result["sie"]["duplicates_considered"] = dups
                say.duplicates(result["sie"]["duplicates"], opt["duplicate_field"], opt["duplicate_min"])
            except Exception as exc:
                result["sie"]["duplicates_error"] = f"{type(exc).__name__}: {exc}"[:200]
            try:
                q = f"{pub['title']}\n{rec.value('error_type') or ''} {rec.value('error_message') or ''}"
                result["sie"]["similar_tests"] = test_index.similar_tests(q, rec.api_names)
                say.tests(result["sie"]["similar_tests"])
            except Exception as exc:  # templates are a help, not a requirement
                result["sie"]["similar_tests_error"] = f"{type(exc).__name__}: {exc}"[:200]
        if not go:
            result.update({"verdict": "needs_info", "explanation": why, "stopped_before_frontier": True})
            say.done(f"needs_info ({why})")
            return _finish(result, run_dir, t0)
    if reported is None:
        reported, how = resolve(pub, rec)
        result["reported_how"] = how
    if reported is None:
        result.update({"verdict": "needs_info", "explanation": "no usable pandas release in the report"})
        return _finish(result, run_dir, t0)
    result["reported_version"] = reported
    expected = truth.value("error_type") or (rec.value("error_type") if arm == "B" else None)
    ctx = tools.RunContext(number, arm, run_dir, reported, expected, pyarrow, say=say)
    prompt = _prompt_b(pub, rec, result["sie"]["decision"], reported, pyarrow,
                                result["sie"].get("similar_tests"), result["sie"].get("duplicates")) if arm == "B" else _prompt_a(pub, reported, pyarrow)
    result["agent"] = agent.run(ctx, prompt)
    final = ctx.final or {"verdict": "no_report", "test_code": ""}
    result.update({"verdict": final["verdict"], "explanation": final.get("explanation", ""),
                   "reply_draft": final.get("reply_draft", ""), "test_code": final.get("test_code", ""),
                   "duplicate_of": final.get("duplicate_of"),
                   "agent_test_runs": ctx.test_runs})
    if final["verdict"] == "reproduced" and final.get("test_code"):
        _verify(ctx, final["test_code"], fixed_in, result, bisect_on)
    say.done(final["verdict"] + ("" if not result["checks"] else f", proof {result['checks'].get('proof')}"))
    return _finish(result, run_dir, t0)


def _verify(ctx: tools.RunContext, code: str, fixed_in: str | None, result: dict, bisect_on: bool) -> None:
    extras = ["pyarrow"] if ctx.pyarrow else []
    if not tools.guard.check(code, use_sie=False, threshold=1.0)["allowed"]:
        result["checks"]["guard"] = "blocked"
        return
    on_rep = sandbox.run_test(code, ctx.reported_version, extras, ctx.run_dir)
    result["checks"]["reported"] = {"version": ctx.reported_version, "status": on_rep["status"],
                                    "symptom": tools.symptom(ctx, on_rep), "exc_type": on_rep.get("exc_type")}
    ctx.say.check("reported", ctx.reported_version, on_rep["status"], on_rep.get("exc_type"))
    if fixed_in:
        on_fix = sandbox.run_test(code, fixed_in, extras, ctx.run_dir)
        result["checks"]["fixed"] = {"version": fixed_in, "status": on_fix["status"], "exc_type": on_fix.get("exc_type")}
        ctx.say.check("fixed", fixed_in, on_fix["status"], on_fix.get("exc_type"))
    rep_ok = result["checks"]["reported"]["symptom"] == "gagal_sepadan"
    fix_ok = (not fixed_in) or result["checks"]["fixed"]["status"] == "lulus"
    result["checks"]["proof"] = bool(rep_ok and fix_ok)
    if bisect_on and rep_ok:
        result["checks"]["bisect"] = tools.bisect_releases(ctx, code)
        ctx.say.bisect(result["checks"]["bisect"])


def _finish(result: dict, run_dir: Path, t0: float) -> dict:
    result["seconds"] = round(time.monotonic() - t0, 1)
    (run_dir / "result.json").write_text(json.dumps(result, indent=1, default=str))
    return result
