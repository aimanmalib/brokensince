"""JC12a fix: case pages outside the measured locate set read their 'Likely location' rows from eval/results/likely-*,
without a merged-fix line (there is no ground truth for them). No network, no SIE."""

import json

from brokensince import config, locate, report, versions


def _runs(tmp_path, likely_rows):
    res = tmp_path / "eval" / "results"
    (res / "locate-20260101").mkdir(parents=True)
    (res / "locate-20260101" / "results.json").write_text(json.dumps({"n": 42, "issues": [{"number": 5}]}))
    (res / "likely-20260102").mkdir()
    (res / "likely-20260102" / "results.json").write_text(json.dumps({"n": len(likely_rows), "issues": likely_rows}))


def _row(n, source="reported"):
    return {"number": n, "reported_version": "3.1.2", "version_source": source, "top": ["pandas/io/common.py"],
            "where": {"pandas/io/common.py": ["infer_compression"]}, "score": {"pandas/io/common.py": 0.71}}


def test_unmeasured_issue_gets_the_section_without_a_fix_line(tmp_path, monkeypatch):
    _runs(tmp_path, [_row(9), _row(10, "newest_before_issue")])
    locs = {lang: report.load_locale(lang) for lang in ("en", "ms")}
    monkeypatch.setattr(config, "ROOT", tmp_path)
    for lang in ("en", "ms"):
        html = report.locate_html(9, locs[lang])
        assert locs[lang]["loc_title"] in html and "pandas/io/common.py" in html and "infer_compression" in html
        assert "3.1.2" in html and "42" in html and "0.71" in html
        assert locs[lang]["loc_unmeasured"] in html
        assert locs[lang]["loc_fixed"].split("{")[0] not in html            # no merged-fix claim
        assert locs[lang]["loc_version_newest"].split("(")[0] not in html   # the run recorded the release
        assert locs[lang]["loc_version_newest"].split("(")[0] in report.locate_html(10, locs[lang])
    assert report.locate_html(11, locs["en"]) == ""


def test_page_row_reads_the_newest_likely_run(tmp_path, monkeypatch):
    _runs(tmp_path, [_row(9)])
    (tmp_path / "eval" / "results" / "likely-20260103").mkdir()
    (tmp_path / "eval" / "results" / "likely-20260103" / "results.json").write_text(
        json.dumps({"issues": [{**_row(9), "reported_version": "3.1.1"}]}))
    monkeypatch.setattr(config, "ROOT", tmp_path)
    assert locate.page_row(9)["reported_version"] == "3.1.1"
    assert locate.page_row(12) is None
    assert locate.recorded(9) is None      # likely-* never counts as the measured run


def test_page_version_falls_back_to_the_newest_release_before_the_issue(monkeypatch):
    monkeypatch.setattr(versions, "releases", lambda: ["3.0.0", "3.0.1", "3.1.0"])
    monkeypatch.setattr(versions, "last_release_before", lambda iso: "3.0.1" if iso.startswith("2025") else None)
    monkeypatch.setattr(locate.issues, "fetch", lambda n: {"created_at": "2025-06-01T00:00:00Z"})
    assert locate.page_version({"reported_version": "3.1.0"}, 1) == ("3.1.0", "reported")
    assert locate.page_version({"reported_version": None}, 1) == ("3.0.1", "newest_before_issue")
    assert locate.page_version({"reported_version": "main"}, 1) == ("3.0.1", "newest_before_issue")
