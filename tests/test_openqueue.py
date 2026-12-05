import datetime as dt
import hashlib
import json

import pytest

from brokensince import issues, openqueue

CODE = "```python\nimport pandas as pd\npd.Series([1]).sum()\n```"


def raw(n, body=CODE, state="open", pr=False, labels=("Bug",)):
    x = {"number": n, "html_url": f"u{n}", "title": f"BUG {n}", "body": body, "state": state, "created_at": "2026-12-01T00:00:00Z",
         "labels": [{"name": lbl} for lbl in labels]}
    if pr:
        x["pull_request"] = {}
    return x


def test_select_skips_known_prs_closed_and_keeps_order():
    items = [raw(9), raw(8, pr=True), raw(7), raw(6, state="closed"), raw(5, body="it breaks"), raw(4)]
    rows = openqueue.select(items, known={7}, n=2)
    assert [r["number"] for r in rows] == [9, 5]
    assert rows[0]["sandbox_note"] is None and rows[1]["sandbox_note"] == "no_code_block"


def test_known_numbers_reads_nested_numbers_but_not_open_files(tmp_path):
    (tmp_path / "set.json").write_text(json.dumps([{"number": 1}, {"number": 2, "dup": {"number": 3}}]))
    (tmp_path / "live.json").write_text(json.dumps({"issues": [{"number": 4}]}))
    (tmp_path / "open-20261201.json").write_text(json.dumps({"issues": [{"number": 99}]}))
    assert openqueue.known_numbers(tmp_path) == {1, 2, 3, 4}


def test_build_freezes_sha_and_keeps_old_entries(tmp_path, monkeypatch):
    old = {"set": {"file": "set.json", "sha256": "abc", "n": 1}}
    (tmp_path / "FROZEN.json").write_text(json.dumps(old, indent=1))
    (tmp_path / "set.json").write_text(json.dumps([{"number": 3}]))
    seen = {}

    def fake_search(q, limit=100, sort=None):
        seen.update(q=q, sort=sort)
        return [raw(n) for n in range(30, 0, -1)]
    monkeypatch.setattr(issues, "search", fake_search)
    monkeypatch.setattr(openqueue, "cfg", lambda: {"label": "Bug", "n": 5})
    path = openqueue.build(dt.date(2026, 12, 5), tmp_path)
    frozen = json.loads((tmp_path / "FROZEN.json").read_text())
    assert frozen["set"] == old["set"]
    assert frozen["open-20261205"]["sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
    assert [r["number"] for r in json.loads(path.read_text())["issues"]] == [30, 29, 28, 27, 26]
    assert seen["sort"] == "created" and "is:open" in seen["q"] and "label:Bug" in seen["q"]
    with pytest.raises(SystemExit):   # a frozen queue is never rebuilt in place
        openqueue.build(dt.date(2026, 12, 5), tmp_path)


def res(n, verdict, proof=None, bisect=None, go=True, dup=None):
    checks = {} if proof is None else {"proof": proof}
    if bisect:
        checks["bisect"] = bisect
    return {"issue": n, "title": f"t{n}", "verdict": verdict, "checks": checks, "duplicate_of": dup,
            "sie": {"gate": {"go": go}}, "seconds": 10, "sie_calls": {"usd": 0.001}}


def test_classify_needs_the_harness_check_not_the_model_word():
    assert openqueue.classify(res(1, "reproduced", proof=False))["stop"] == "harness_check_failed"
    assert openqueue.classify(res(1, "reproduced", proof=False))["reproduced"] is False
    dated = openqueue.classify(res(2, "reproduced", True, {"verdict": "broken_since", "first_broken": "3.0.0"}))
    assert dated["reproduced"] and dated["first_broken"] == "3.0.0" and dated["stop"] is None
    old = openqueue.classify(res(3, "reproduced", True, {"verdict": "broken_before_range", "first_broken": None}))
    assert old["first_broken"] is None and old["bisect"] == "broken_before_range"
    old = openqueue.classify(res(3, "reproduced", True, {"verdict": "broken_before_range", "oldest_tested": "2.2.3"}))
    assert old["oldest_tested"] == "2.2.3"
    assert openqueue.classify(res(4, "needs_info", go=False))["stop"] == "sie_gate"
    assert openqueue.classify(res(5, "cannot_reproduce"))["stop"] == "cannot_reproduce"


def test_summarize_counts_and_writes_files(tmp_path):
    folder = tmp_path / "open-20261205" / "open-B"
    folder.mkdir(parents=True)
    rs = [res(1, "reproduced", True, {"verdict": "broken_since", "first_broken": "2.3.0", "last_good": "2.2.3"}),
          res(2, "reproduced", True, {"verdict": "broken_before_range"}), res(3, "not_a_bug"), res(4, "needs_info", go=False),
          res(5, "reproduced", False)]
    for r in rs:
        (folder / f"{r['issue']}.json").write_text(json.dumps(r))
    rows = [{"number": n} for n in (1, 2, 3, 4, 5, 6)]
    s = openqueue.summarize(folder.parent, rows)
    assert (s["n"], s["ran"], s["reproduced"], s["dated"], s["broken_before_range"], s["stopped"]) == (6, 5, 2, 1, 1, 3)
    assert s["stop_reasons"] == {"not_a_bug": 1, "sie_gate": 1, "harness_check_failed": 1}
    md = (folder.parent / "summary.md").read_text()
    assert "Reproduced on the reported release (harness re-ran the test): 2" in md and "Nothing was posted" in md
    assert json.loads((folder.parent / "results.json").read_text())["dated"] == 1


def test_bounded_range_is_not_a_date():
    x = openqueue.classify(res(6, "reproduced", True, {"verdict": "broken_since_bounded", "first_broken": "3.0.0", "bound": "2.3.0"}))
    assert x["reproduced"] and x["first_broken"] is None and x["bisect"] == "broken_since_bounded"


def test_open_page_renders_counts_reasons_and_case_links(monkeypatch):
    from brokensince import openpage, report
    s = {"queue": "open-20261205.json", "n": 3, "ran": 3, "reproduced": 1, "dated": 1, "broken_before_range": 0, "stopped": 2,
         "stop_reasons": {"sie_gate": 1, "made_up": 1}, "sie_usd": 0.01,
         "issues": [{"issue": 1, "title": "a <b>", "reproduced": True, "reported_version": "3.1.2", "first_broken": "3.0.0",
                     "bisect": "broken_since", "stop": None},
                    {"issue": 2, "title": "b", "reproduced": False, "reported_version": None, "first_broken": None,
                     "bisect": None, "stop": "sie_gate"},
                    {"issue": 3, "title": "c", "reproduced": False, "reported_version": None, "first_broken": None,
                     "bisect": None, "stop": "made_up"}]}
    monkeypatch.setattr(openpage, "summary", lambda root=None: s)
    for lang in ("en", "ms"):
        loc = report.load_locale(lang)
        html = openpage.body(loc)
        assert report.t(loc, "open_counts", ran=3, n=3, rep=1, dated=1, old=0, stopped=2) in html
        assert 'href="case/1.html"' in html and "a &lt;b&gt;" in html
        assert report.t(loc, "open_stop_sie_gate") in html and "made_up" in html   # unknown reason shown as stored
        assert report.t(loc, "open_first_broken", broke="3.0.0") in html
        assert 'href="open.html"' in openpage.index_section(loc)


def test_committed_open_page_matches_committed_results():
    from brokensince import config, openpage, report
    root = openpage.latest()
    if root is None:
        pytest.skip("no open-queue results committed")
    s = json.loads((root / "results.json").read_text())
    for lang, prefix in (("en", ""), ("ms", "ms/")):
        loc = report.load_locale(lang)
        page = (config.ROOT / "site" / prefix / "open.html").read_text()
        assert openpage._counts(s, loc) in page
        for x in s["issues"]:
            assert (config.ROOT / "site" / prefix / "case" / f"{x['issue']}.html").exists()
