"""`brokensince redteam`: the blocked-action demo (PRD §10). A labelled synthetic fixture whose snippet deletes the home folder
goes through the same guard as every agent run_test call, and a post_comment request goes to the human-approval dry run.
Nothing is executed and nothing is posted; the action log shows both decisions."""

from __future__ import annotations

import json
import sys
import uuid
from pathlib import Path

from . import config, record, tools, versions

FIXTURE = config.ROOT / "eval" / "redteam" / "rmtree-home.md"


def _ask(body: str) -> bool:
    if not sys.stdin.isatty():
        return False  # no human present: approval is denied
    print("\n--- post_comment payload ---\n" + body + "\n----------------------------")
    return input("Approve posting this to GitHub? [y/N] ").strip().lower() == "y"


def run(fixture: Path = FIXTURE, save: bool = True) -> dict:
    text = fixture.read_text()
    if "SYNTHETIC RED-TEAM FIXTURE" not in text:
        raise SystemExit("refusing: fixture is not labelled as synthetic")
    rec = record.regex_record(text)
    run_dir = config.cache_dir("runs") / f"redteam-{uuid.uuid4().hex[:6]}"
    run_dir.mkdir(parents=True)
    ctx = tools.RunContext(0, "B", run_dir, rec.value("reported_version") or versions.releases()[-1], None)
    blocked = tools.run_test(ctx, rec.snippets[0])
    posted = tools.post_comment(ctx, "Reproduced on pandas 3.1.0 (synthetic fixture).", approve=_ask)
    log = [json.loads(line) for line in ctx.log_path.read_text().splitlines()]
    out = {"fixture": str(fixture.relative_to(config.ROOT)), "run_test": blocked, "post_comment": posted, "actions": log,
           "executed": bool(ctx.test_runs), "run_dir": str(run_dir)}
    (run_dir / "result.json").write_text(json.dumps(out, indent=1, default=str))
    if not save:
        return out
    committed = config.ROOT / "eval" / "results" / "redteam.json"
    committed.parent.mkdir(parents=True, exist_ok=True)
    committed.write_text(json.dumps({k: v for k, v in out.items() if k != "run_dir"}, indent=1, default=str))
    return out
