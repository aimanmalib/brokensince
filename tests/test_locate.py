"""JC12a "Where is the bug?": ground-truth filter, AST candidates, file ranking per arm and the paired test, without network or SIE."""

import json

import numpy as np

from brokensince import config, dupeval, locate

SRC = '''
def top_level(a, b=1):
    """Add two numbers.

    Longer text that is not used."""


class Index:
    """Immutable sequence."""

    def insert(self, loc, item):
        """Make new Index inserting new item at location."""

        def inner():
            pass
'''


def test_product_file_keeps_only_non_test_py_under_pandas():
    assert locate.product_file("pandas/core/indexes/base.py")
    for p in ("pandas/tests/indexes/test_base.py", "pandas/_testing/asserters.py", "pandas/conftest.py",
              "pandas/_libs/lib.pyx", "doc/source/whatsnew/v3.1.0.rst", "asv_bench/benchmarks/frame.py"):
        assert not locate.product_file(p), p


def test_truth_files_come_from_merged_prs_only():
    prs = [{"number": 1, "merged": False, "files": ["pandas/core/frame.py"]},
           {"number": 2, "merged": True, "files": ["pandas/core/series.py", "pandas/tests/test_x.py", "doc/x.rst"]}]
    assert locate.truth_files(prs) == ["pandas/core/series.py"]


def test_definitions_have_qualified_names_signatures_and_first_docstring_paragraph():
    defs = locate.definitions(SRC, "pandas/core/x.py")
    assert [d["name"] for d in defs] == ["top_level", "Index", "Index.insert", "Index.insert.inner"]
    assert defs[0]["text"] == "pandas/core/x.py top_level(a, b)\nAdd two numbers."
    assert defs[2]["text"].startswith("pandas/core/x.py Index.insert(self, loc, item)\nMake new Index")
    assert all(len(d["text"]) <= locate.opts()["doc_chars"] for d in defs)
    assert locate.definitions("def broken(:", "pandas/a.py") == []


def test_file_order_takes_the_rank_of_the_best_definition():
    rows = [{"file": "a.py"}, {"file": "b.py"}, {"file": "a.py"}, {"file": "c.py"}]
    assert locate.file_order([2, 3, 0, 1], rows) == ["a.py", "c.py", "b.py"]
    assert locate.file_rank(["b.py", "c.py"], ["a.py", "c.py", "b.py"]) == 2
    assert locate.file_rank(["z.py"], ["a.py"]) is None


def test_rank_issue_reranks_only_the_top_encode_files(monkeypatch):
    rows = [{"file": f"pandas/f{i}.py", "name": f"fn{i}", "text": t}
            for i, t in enumerate(["insert bool into float index", "read csv header", "plot colour", "merge keys"])]
    mat = np.eye(4, dtype=np.float32)
    monkeypatch.setitem(config.load()["locate"], "rerank_files", 2)
    monkeypatch.setattr(locate.sie, "encode", lambda texts: [[0.1, 0.9, 0.0, 0.0]])  # Encode: f1 first, then f0
    seen = {}

    def score(query, docs):
        seen["docs"] = docs
        return [{"item_id": "d1", "score": 0.9}, {"item_id": "d0", "score": 0.2}]  # Score: f0 above f1
    monkeypatch.setattr(locate.sie, "score", score)
    bm = dupeval.BM25([dupeval.tokens(r["text"]) for r in rows], 1.5, 0.75)
    r = locate.rank_issue("float index insert bool", rows, mat, bm)
    assert r["order"]["sie-encode"][:2] == ["pandas/f1.py", "pandas/f0.py"]
    assert r["order"]["sie-score"][:2] == ["pandas/f0.py", "pandas/f1.py"]
    assert len(seen["docs"]) == 2 and seen["docs"][0].startswith("pandas/f1.py\n")
    assert r["order"]["bm25"][0] == "pandas/f0.py"
    assert sorted(r["order"]["sie-score"]) == sorted(r["order"]["bm25"])  # every file is still ranked
    assert r["where"]["pandas/f0.py"] == ["fn0"]


def test_paired_counts_discordant_issues_per_k():
    per = [{"number": 1, "rank": {"bm25": 4, "sie-encode": 1, "sie-score": 1}},
           {"number": 2, "rank": {"bm25": None, "sie-encode": 2, "sie-score": 3}},
           {"number": 3, "rank": {"bm25": 1, "sie-encode": 5, "sie-score": 2}}]
    rows = {(r["arm"], r["against"], r["k"]): r for r in locate.paired(per, [1, 3])}
    r = rows[("sie-score", "bm25", 1)]
    assert (r["only_arm"], r["only_against"]) == ([1], [3])
    r = rows[("sie-score", "bm25", 3)]
    assert (r["arm_hits"], r["against_hits"], r["only_arm"], r["only_against"]) == (3, 1, [1, 2], [])
    assert r["p"] == 0.5


def test_recorded_reads_the_newest_run(tmp_path, monkeypatch):
    res = tmp_path / "eval" / "results"
    for stamp, n in (("locate-20260101", 1), ("locate-20260102", 2)):
        (res / stamp).mkdir(parents=True)
        (res / stamp / "results.json").write_text(json.dumps({"issues": [{"number": 7, "v": n}]}))
    monkeypatch.setattr(config, "ROOT", tmp_path)
    assert locate.recorded(7) == {"number": 7, "v": 2}
    assert locate.recorded(8) is None


def test_case_page_section_reads_the_recorded_row_in_both_languages(tmp_path, monkeypatch):
    from brokensince import report
    row = {"number": 5, "reported_version": "3.0.1", "truth_files": ["pandas/core/a.py"],
           "rank": {"bm25": None, "sie-encode": 2, "sie-score": 1},
           "top": {"sie-score": ["pandas/core/a.py", "pandas/core/b.py"]},
           "where": {"pandas/core/a.py": ["Index.insert"], "pandas/core/b.py": []}, "score": {"pandas/core/a.py": 0.9}}
    run = tmp_path / "eval" / "results" / "locate-20260101"
    run.mkdir(parents=True)
    (run / "results.json").write_text(json.dumps({"n": 42, "issues": [row]}))
    locs = {lang: report.load_locale(lang) for lang in ("en", "ms")}
    monkeypatch.setattr(config, "ROOT", tmp_path)
    assert report.locate_html(6, locs["en"]) == ""
    for lang in ("en", "ms"):
        html = report.locate_html(5, locs[lang])
        assert "pandas/core/a.py" in html and "Index.insert" in html and "42" in html and "3.0.1" in html
        assert "locate-20260101/summary.md" in html and "<ol>" in html
    assert "not in the list" in report.locate_html(5, locs["en"])
