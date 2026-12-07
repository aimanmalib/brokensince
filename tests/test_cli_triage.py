"""`brokensince triage` prints the evidence block with the SIE models the run really called (finding after JC9: the CLI said
"no SIE call" for every arm B run, because only `eval` counted the SIE call log)."""

import json
import os
import time

from brokensince import cli, config, pipeline, sie, versions

CASE = config.ROOT / "eval" / "results" / "eval-20261205" / "set-B" / "71567.json"


def _fake_run(tasks):
    def triage_issue(num, arm, **kw):
        for task in tasks:
            sie._log({"ts": time.time(), "task": task, "model": "m", "mode": "S", "ok": True, "seconds": 0.1, "usage": None})
        res = json.loads(CASE.read_text())
        res.pop("sie_calls")
        res["arm"] = arm
        return res
    return triage_issue


def _run(monkeypatch, tmp_path, capsys, tasks, arm):
    monkeypatch.setenv("BROKENSINCE_CACHE", str(tmp_path))
    monkeypatch.delenv("BROKENSINCE_SIE_LOG", raising=False)
    monkeypatch.setattr(pipeline, "triage_issue", _fake_run(tasks))
    monkeypatch.setattr(versions, "releases", lambda: ["3.0.6", "3.1.0", "3.1.1"])
    assert cli.main(["triage", "71567", "--arm", arm, "--no-bisect"]) == 0
    return capsys.readouterr().out


def test_arm_b_evidence_names_sie_models(monkeypatch, tmp_path, capsys):
    out = _run(monkeypatch, tmp_path, capsys, ["extract", "decide", "encode", "score"], "B")
    line = next(ln for ln in out.splitlines() if "Tool output from BrokenSince" in ln)
    assert "no SIE call" not in line and "; SIE " in line
    assert "BROKENSINCE_SIE_LOG" not in os.environ


def test_no_sie_calls_still_says_so(monkeypatch, tmp_path, capsys):
    out = _run(monkeypatch, tmp_path, capsys, [], "A")
    assert "no SIE call" in next(ln for ln in out.splitlines() if "Tool output from BrokenSince" in ln)


def test_old_result_with_sie_block_names_sie_models():
    """Case 3 (#72413, run of 30 Nov) predates the SIE call log; its `sie` block still shows Extract, Decide, Encode, Score."""
    import json
    from pathlib import Path
    from brokensince import evidence
    r = json.loads((Path(__file__).resolve().parent.parent / "eval/results/live-2026-11-30/72413.json").read_text())
    assert "sie_calls" not in r
    assert evidence.sie_models(r) == ["fastino/gliner2-large-v1", "fastino/GLiNER2.5-Decide", "BAAI/bge-m3",
                                      "Qwen/Qwen3-Reranker-4B"]
    assert evidence.sie_models({"arm": "A"}) == []
