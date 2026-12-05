"""J3 duplicate-search measurement: ground-truth parsing, BM25, candidate filter and recall, without network or SIE."""

import numpy as np

from brokensince import dupeval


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
