"""J3 duplicate-search measurement: ground-truth parsing, BM25, candidate filter and recall, without network or SIE."""

import json

import numpy as np

from brokensince import config, dupeval


def c(body, assoc="MEMBER", url="u"):
    return {"body": body, "author_association": assoc, "html_url": url}


def test_maintainer_duplicate_needs_a_maintainer_and_an_earlier_number():
    assert dupeval.maintainer_duplicate([c("duplicate of #12", "CONTRIBUTOR")], 50) is None
    assert dupeval.maintainer_duplicate([c("Duplicate of #50")], 50) is None  # the issue itself
    hit = dupeval.maintainer_duplicate([c("dup", "NONE"), c("Closing as a duplicate of #12", url="x")], 50)
    assert hit == {"duplicate_of": 12, "comment_url": "x", "author_association": "MEMBER"}
    url = "Duplicate of https://github.com/pandas-dev/pandas/issues/63899 (and #66012)"
    assert dupeval.maintainer_duplicate([c(url, "OWNER")], 66035)["duplicate_of"] == 63899


def test_bm25_ranks_the_shared_rare_word_first():
    docs = [dupeval.tokens(t) for t in ["merge drops categorical dtype", "read_csv header bug", "plot colour wrong"]]
    bm = dupeval.BM25(docs, 1.5, 0.75)
    s = bm.scores(dupeval.tokens("categorical dtype lost after merge"))
    assert int(np.argmax(s)) == 0 and s[1] == 0 and s[2] == 0


def test_months_cover_the_window_end_inclusive():
    assert dupeval._months("2025-11-15T00:00:00Z", "2026-01-31T00:00:00Z") == [
        ("2025-11-01", "2025-12-01"), ("2025-12-01", "2026-01-01"), ("2026-01-01", "2026-02-01")]


def test_score_index_uses_only_earlier_issues_and_counts_recall(monkeypatch):
    rows = [{"number": 1, "title": "merge loses categorical dtype", "body": "", "created_at": "2025-01-01"},
            {"number": 2, "title": "read_csv header", "body": "", "created_at": "2025-01-02"},
            {"number": 9, "title": "merge loses categorical dtype again", "body": "", "created_at": "2025-03-01"}]
    # unit vectors: the query (issue 5) is closest to 9, which is NEWER than the query and must never be a candidate
    mat = np.array([[0.8, 0.6], [0.0, 1.0], [1.0, 0.0]], dtype=np.float32)
    issue = {"title": "merge loses categorical dtype", "body": "x"}
    monkeypatch.setattr(dupeval.issues, "fetch", lambda n: issue)
    monkeypatch.setattr(dupeval.sie, "encode", lambda texts: [[1.0, 0.0]])
    seen = []

    def score(query, docs):
        seen.append(len(docs))
        return [{"item_id": f"d{i}", "score": 1.0 - i / 10} for i in range(len(docs))]

    monkeypatch.setattr(dupeval.sie, "score", score)
    items = [{"number": 5, "duplicate_of": 1, "created_at": "2025-02-01"}]
    out = dupeval._score_index(items, rows, mat)
    assert out["issues"][0]["candidates"] == 2 and seen == [2]
    assert out["arms"]["sie-encode"] == {"recall@1": 1.0, "recall@3": 1.0, "hits@1": 1, "hits@3": 1}
    assert out["arms"]["bm25"]["hits@1"] == 1
    assert dupeval.rank_of(7, [1, 2]) is None


def test_frozen_set_has_maintainer_evidence_for_every_issue():
    import json
    items = json.loads((dupeval.config.ROOT / "eval" / dupeval.FILE).read_text())
    frozen = json.loads((dupeval.config.ROOT / "eval" / "FROZEN.json").read_text())
    import hashlib
    assert frozen["duplicates"]["sha256"] == hashlib.sha256((dupeval.config.ROOT / "eval" / dupeval.FILE).read_bytes()).hexdigest()
    assert frozen["duplicates"]["n"] == len(items) >= 30
    for it in items:
        assert it["author_association"] in dupeval.MAINTAINER
        assert it["comment_url"].startswith("https://github.com/pandas-dev/pandas/issues/")
        assert it["duplicate_of_created_at"] < it["created_at"]


def test_paired_counts_and_exact_p():
    # 5 issues: arm hits at k=1 on 1,2,3; other on 3,4; issue 5 nobody. Only-arm {1,2}, only-other {4}: p = 2*(1+3)/8 = 1.0
    ranks = {1: (1, 5), 2: (1, None), 3: (1, 1), 4: (4, 1), 5: (None, None)}
    res = {"indexes": {"wide": {"n": 5, "issues_in_index": 50, "since": "2022-01-01T00:00:00Z", "until": "2026-11-30T00:00:00Z",
                                "issues": [{"number": n, "rank": {"sie-score": a, "bm25": b}} for n, (a, b) in ranks.items()]}}}
    p = dupeval.paired(res, [["sie-score", "bm25"]], [1, 3])["wide"]
    k1, k3 = p["rows"]
    assert (k1["arm_hits"], k1["against_hits"], k1["only_arm"], k1["only_against"]) == (3, 2, [1, 2], [4])
    assert k1["p"] == 1.0
    # k = 3: issue 4 (arm rank 4) and issue 1 (other rank 5) stay outside, so the split is unchanged
    assert (k3["only_arm"], k3["only_against"]) == ([1, 2], [4])


def test_paired_mcnemar_known_value():
    # 18 only-arm, 2 only-against: two-sided exact p = 2 * sum(C(20,k), k<=2) / 2**20 = 0.000402...
    issues = [{"number": i, "rank": {"a": 1, "b": None}} for i in range(18)]
    issues += [{"number": 100 + i, "rank": {"a": None, "b": 1}} for i in range(2)]
    res = {"indexes": {"wide": {"n": 20, "issues_in_index": 9, "since": "x", "until": "y", "issues": issues}}}
    row = dupeval.paired(res, [["a", "b"]], [1])["wide"]["rows"][0]
    assert round(row["p"], 6) == 0.000402


def test_paired_file_matches_results():
    # the committed paired.json is derived from the committed results.json with the committed config
    folder = config.ROOT / "eval" / "results" / "duplicates-20261205"
    res = json.loads((folder / "results.json").read_text())
    o = dupeval._opts()
    assert json.loads((folder / "paired.json").read_text()) == dupeval.paired(res, o["paired"], o["paired_k"])
