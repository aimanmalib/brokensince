"""Culprit measurement (J11): the ground-truth rule, the frozen verdicts and the publish threshold. No network, no SIE."""

import hashlib
import json

from brokensince import config, culprit

IN_RANGE = {58250: "aaa", 61773: "bbb", 62658: "ccc"}


def test_named_culprit_counts_only_in_range_prs_other_than_issue_and_fixer():
    text = "closes #67375\nAll three names are from #58250. Older change #40000 is not in range. See #67725."
    res = culprit.named_culprit(67375, [67725], [text], IN_RANGE)
    assert res["status"] == "named" and res["pr"] == 58250
    assert res["named_prs"] == [40000, 58250]


def test_two_in_range_prs_are_ambiguous_and_none_is_none():
    assert culprit.named_culprit(1, [2], ["from #58250 and GH-61773"], IN_RANGE)["status"] == "ambiguous"
    assert culprit.named_culprit(64044, [64068], ["closes #64044"], IN_RANGE)["status"] == "none"


def test_fixing_prs_need_merged_pr_in_target_repo_naming_the_issue():
    def ev(n, repo, body, merged=True):
        return {"event": "cross-referenced", "source": {"issue": {
            "number": n, "title": "t", "body": body, "repository_url": f"https://api.github.com/repos/{repo}",
            "pull_request": {"merged_at": "2026-01-01" if merged else None}}}}
    tl = [ev(10, "pandas-dev/pandas", "closes #64044"), ev(11, "someone/pandas", "closes #64044"),
          ev(12, "pandas-dev/pandas", "closes #64044", merged=False), ev(13, "pandas-dev/pandas", "unrelated #64045"),
          ev(14, "pandas-dev/pandas", "follow-up to GH#64044")]
    assert culprit.fixing_prs(64044, tl, "pandas-dev/pandas") == [10, 14]


def test_verdict_gates_a_named_candidate():
    named = {"status": "named", "pr": 62658}
    assert culprit.adjudicate(named, None)["status"] == "unreviewed"
    assert culprit.adjudicate(named, {"pr": 1, "culprit": True})["status"] == "unreviewed"
    assert culprit.adjudicate(named, {"pr": 62658, "culprit": False, "reason": "discussion"})["status"] == "rejected"
    assert culprit.adjudicate(named, {"pr": 62658, "culprit": True})["status"] == "named"
    assert culprit.adjudicate({"status": "none", "pr": None}, {"pr": 62658, "culprit": True})["status"] == "none"


def test_comment_names_only_maintainers():
    comments = [{"author_association": "NONE", "body": "introduced by #61773"},
                {"author_association": "MEMBER", "body": "Introduced by #58250."}]
    assert culprit.comment_names(comments, 1, IN_RANGE) == [58250]


def test_evidence_quotes_the_naming_line():
    assert culprit.evidence(["intro\nall from #58250, shipped in 3.0.0\nend"], [58250]) == ["all from #58250, shipped in 3.0.0"]


def _res(n_truth):
    return {"source_run": "eval-x", "sie_mode": "S", "model": "m", "regressions": 9, "n_truth": n_truth,
            "min_cases_to_publish": 8, "publish": n_truth >= 8, "issues": [], "sie_calls": {"count": 0, "failed": 0, "usage": {}}}


def test_summary_states_publish_decision_from_threshold():
    assert "**no** (n = 3); recorded in the build log only" in culprit.summary_md(_res(3))
    assert "Published only when ground truth exists for at least 8: **yes**" in culprit.summary_md(_res(8))


def test_verdict_file_matches_frozen_sha_and_shape():
    frozen = json.loads((config.ROOT / "eval" / "FROZEN.json").read_text())["culprit-truth"]
    path = config.ROOT / "eval" / frozen["file"]
    assert hashlib.sha256(path.read_bytes()).hexdigest() == frozen["sha256"]
    verdicts = json.loads(path.read_text())
    assert len(verdicts) == frozen["n"]
    for v in verdicts.values():
        assert isinstance(v["pr"], int) and isinstance(v["culprit"], bool) and v["reason"]
