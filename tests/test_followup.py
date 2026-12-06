"""JC14: what happened on GitHub to the open queue after the run. Read-only GraphQL, cached per date; 'a fix is open', never 'confirmed'."""

import json
import subprocess

import pytest

from brokensince import config, followup, openpage, report


def node(n, state="OPEN", reason=None, prs=(), author="rep"):
    return {"number": n, "state": state, "stateReason": reason, "closedAt": None, "author": {"login": author},
            "labels": {"nodes": [{"name": "Bug"}]},
            "closedByPullRequestsReferences": {"nodes": [
                {"number": p, "state": st, "merged": st == "MERGED", "createdAt": "2026-12-05T00:00:00Z", "author": {"login": who}}
                for p, st, who in prs]}}


def test_classify_closed_open_merged_none_and_reporter():
    assert followup.classify(node(1, "CLOSED", "COMPLETED"))["kind"] == "closed"
    c = followup.classify(node(2, prs=[(10, "CLOSED", "x"), (11, "OPEN", "rep")]))
    assert c["kind"] == "fix_open" and [p["by_reporter"] for p in c["prs"]] == [False, True]
    assert followup.classify(node(3, prs=[(12, "MERGED", "x")]))["kind"] == "fix_merged"
    assert followup.classify(node(4, prs=[(13, "CLOSED", "x")]))["kind"] == "none"   # a closed, unmerged PR is no fix
    assert followup.classify({**node(5, prs=[(14, "OPEN", "x")]), "author": None})["prs"][0]["by_reporter"] is False


def test_build_splits_counts_by_our_outcome_and_keeps_unread():
    results = {"queue": "open-x.json", "issues": [
        {"issue": 1, "reproduced": True, "stop": None}, {"issue": 2, "reproduced": True, "stop": None},
        {"issue": 3, "reproduced": False, "stop": "needs_info"}, {"issue": 4, "reproduced": False, "stop": "sie_gate"}]}
    nodes = {1: node(1, prs=[(9, "OPEN", "rep")]), 2: node(2, "CLOSED", "COMPLETED"), 3: node(3, prs=[(8, "OPEN", "x")])}
    f = followup.build(results, nodes, "2026-12-06 00:00 UTC")
    assert f["n"] == 4 and f["read"] == 3 and f["reporter_prs"] == 1
    assert f["counts"]["reproduced"] == {"n": 2, "fix_open": 1, "fix_merged": 0, "closed": 1, "none": 0}
    assert f["counts"]["stopped"] == {"n": 1, "fix_open": 1, "fix_merged": 0, "closed": 0, "none": 0}
    assert f["issues"][3]["kind"] is None
    md = followup.summary_md(f)
    assert "| reproduced | 2 | 1 | 0 | 1 | 0 |" in md and "#9 open (reporter)" in md and "not read" in md


def test_fetch_reads_github_once_per_date(tmp_path, monkeypatch):
    monkeypatch.setenv("BROKENSINCE_CACHE", str(tmp_path))
    calls = []

    def fake(cmd, **kw):
        calls.append(cmd)
        data = {f"i{n}": node(n) for n in (1, 2)}
        return subprocess.CompletedProcess(cmd, 0, json.dumps({"data": {"repository": data}}), "")

    monkeypatch.setattr(followup.subprocess, "run", fake)
    assert set(followup.fetch([1, 2], "20261206")) == {1, 2}
    assert set(followup.fetch([1, 2], "20261206")) == {1, 2}
    assert len(calls) == 1 and calls[0][4].startswith("query=query(")
    assert not any("mutation" in part for part in calls[0])                                    # read-only


@pytest.mark.parametrize("lang", ["en", "ms"])
def test_column_says_a_fix_is_open_never_confirmed(lang):
    loc = report.load_locale(lang)
    r = followup.classify(node(1, prs=[(72450, "OPEN", "rep"), (72457, "CLOSED", "x")]))
    cell = openpage.next_cell(r, loc)
    assert '<a href="https://github.com/pandas-dev/pandas/pull/72450">#72450</a>' in cell and "72457" not in cell
    assert report.t(loc, "open_next_by_reporter") in cell
    texts = [loc[k] for k in loc if k.startswith("open_next_")]
    assert texts and not any("confirmed" in x.lower() and "not" not in x.lower() for x in texts)
    assert "disahkan" not in " ".join(texts).lower()
    assert openpage.next_cell(None, loc) == "—"


def test_committed_followup_matches_readme_and_site():
    f = followup.latest()
    if f is None:
        pytest.skip("no follow-up committed")
    stamp = f["read_at"][:10].replace("-", "")
    r, s = f["counts"]["reproduced"], f["counts"]["stopped"]
    readme = " ".join((config.ROOT / "README.md").read_text().split())
    assert f"followup-{stamp}.md" in readme
    assert (f"of the {r['n']} we reproduced, {r['fix_open']} have a fix open, {r['closed']} is closed and {r['none']} have no fix "
            f"linked; of the {s['n']} we stopped, {s['fix_open']} also have a fix open") in readme
    assert f"({f['reporter_prs']} were opened by the reporter)" in readme
    for lang, prefix in (("en", ""), ("ms", "ms/")):
        loc = report.load_locale(lang)
        page = (config.ROOT / "site" / prefix / "open.html").read_text()
        assert openpage.next_counts(f, loc) in page and report.t(loc, "open_col_next") in page
