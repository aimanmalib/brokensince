"""JC2: the evidence block (tool output a person quotes in their own comment) is read from the result file and config."""
from brokensince import config, evidence, report

RELS = ["2.3.3", "3.0.0", "3.0.1", "3.0.2"]


def run(**kw) -> dict:
    s = config.load()["sie"]["models"]["S"]
    r = {"test_code": "def test_x():\n    assert 1 == 2\n", "agent": {"model": "agent-x"},
         "sie": {"extract": {"model": s["extract"]}}, "sie_calls": {"by_task": {"extract": 1, "decide": 1, "encode": 0}},
         "reply_draft": "Thanks for the report! This is a ready-to-post reply.",
         "checks": {"reported": {"version": "3.0.0", "status": "gagal", "symptom": "gagal_sepadan"},
                    "fixed": {"version": "3.0.2", "status": "lulus"},
                    "bisect": {"runs": {"2.3.3": "lulus", "3.0.0": "gagal"}}}}
    return r | kw


def test_disclosure_names_the_agent_and_only_the_sie_models_called():
    s = config.load()["sie"]["models"]["S"]
    line = evidence.disclosure(run(), evidence.en())
    assert "BrokenSince" in line and "agent-x" in line and s["extract"] in line and s["decide"] in line
    assert s["encode"] not in line and s["score"] not in line


def test_disclosure_without_sie_calls_says_so():
    line = evidence.disclosure(run(sie_calls={"by_task": {}}, sie={}), evidence.en())
    assert line == evidence.en()["ev_disclose_nosie"].format(agent="agent-x")


def test_block_fences_test_and_harness_and_leaves_out_the_reply_draft():
    r = run()
    text = evidence.block(r, report.release_states(r, RELS))
    assert text.startswith("> Tool output from BrokenSince")
    assert "```python\ndef test_x():\n    assert 1 == 2\n```" in text
    harness = text.split("```text\n")[1].split("\n```")[0].splitlines()
    assert [h.split()[0] for h in harness] == ["2.3.3", "3.0.0", "3.0.2"]   # 3.0.1 was not run
    loc = evidence.en()
    assert harness[1].endswith(loc["ev_reported"]) and harness[2].endswith(loc["ev_fixed"])
    assert "ready-to-post" not in text


def test_no_test_no_block():
    r = run(test_code="")
    assert evidence.block(r, report.release_states(r, RELS)) == ""


def test_case_page_shows_evidence_not_reply():
    r = run(verdict="reproduced", _actions=[], seconds=1, title="t", url="https://github.com/pandas-dev/pandas/issues/1")
    html = report.evidence_html(r, RELS, report.load_locale("en"))
    assert "Evidence block" in html and "Tool output from BrokenSince" in html and "ready-to-post" not in html
