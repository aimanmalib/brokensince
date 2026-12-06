from brokensince import report

RELS = ["2.3.3", "3.0.0", "3.0.1"]


def test_locales_have_same_keys():
    assert set(report.load_locale("en")) == set(report.load_locale("ms"))


def test_release_states_from_harness_checks():
    r = {"checks": {"reported": {"version": "3.0.0", "status": "gagal", "symptom": "gagal_sepadan"},
                    "fixed": {"version": "3.0.1", "status": "lulus"},
                    "bisect": {"verdict": "broken_since", "first_broken": "3.0.0", "last_good": "2.3.3",
                               "runs": {"2.3.3": "lulus", "3.0.0": "gagal"}}}}
    assert report.release_states(r, RELS) == {"2.3.3": "pass", "3.0.0": "fail", "3.0.1": "pass"}
    html = report.strip(r, RELS, report.load_locale("en"))
    assert html.count('class="cell') == 3 and "fail edge" in html


def test_reasons_localised():
    loc = report.load_locale("ms")
    assert report.reason("gagal_sepadan", loc) == loc["st_fail"]
    assert report.reason("call:shutil.rmtree", loc) == "call:shutil.rmtree"


def test_demo_cases_by_rule():
    ok = {"checks": {"proof": True, "bisect": {"verdict": "broken_since"}}}
    items = {1: {"section": "Fixed regressions", "fixed_in": "3.0.2", "body_chars": 10},
             2: {"section": "Fixed regressions", "fixed_in": "3.1.0", "body_chars": 50},
             3: {"section": "Fixed regressions", "fixed_in": "3.1.0", "body_chars": 20},
             4: {"section": "Bug fixes", "fixed_in": "3.1.0", "body_chars": 900}}
    results = {n: {"set-B": ok} for n in items} | {5: {"set-A": ok}}
    assert report.demo_cases(results, items) == {"regression": 2, "messy": 4}


def test_demo_cases_are_distinct():
    ok = {"checks": {"proof": True, "bisect": {"verdict": "broken_since"}}}
    items = {1: {"section": "Fixed regressions", "fixed_in": "3.1.0", "body_chars": 900},
             2: {"section": "Bug fixes", "fixed_in": "3.1.0", "body_chars": 100}}
    assert report.demo_cases({n: {"set-B": ok} for n in items}, items) == {"regression": 1, "messy": 2}


def _dup_run(named, top, cos, a_named=None):
    b = {"duplicate_of": named, "sie": {"duplicates": [{"number": top, "cosine": cos}]}}
    return {"control-B": b, "control-A": {"duplicate_of": a_named}}


def test_duplicate_case_by_rule():
    control = {n: {"control_label": "Duplicate Report"} for n in (10, 11, 12, 13, 14)} | {15: {"control_label": "Usage Question"}}
    results = {10: _dup_run(1, 1, 0.86),            # qualifies
               11: _dup_run(2, 2, 0.94),            # qualifies, highest cosine -> picked
               12: _dup_run(3, 9, 0.99),            # SIE ranked another issue first
               13: _dup_run(4, 4, 0.97, a_named=4), # Claude alone named it too
               14: _dup_run(None, 5, 0.98),         # arm B named none
               15: _dup_run(6, 6, 0.99)}            # not labelled a duplicate by pandas
    assert report.duplicate_case(results, control) == 11
    assert report.demo_cases(results, {}, control) == {"duplicate": 11}
    assert report.duplicate_case({}, control) is None


def test_demo_cases_on_published_run_pick_the_readme_trio():
    import json
    from brokensince import config
    stamp = config.ROOT / "eval" / "results" / "eval-20261205"
    results = report.load_results(stamp)
    items = {i["number"]: i for i in json.loads((config.ROOT / "eval" / "set.json").read_text())}
    control = {i["number"]: i for i in json.loads((config.ROOT / "eval" / "control.json").read_text())}
    picks = report.demo_cases(results, items, control)
    readme = (config.ROOT / "README.md").read_text()
    section = readme[readme.index("## Three demo cases"):readme.index("## How a result counts")]
    for n in (picks["regression"], picks["duplicate"], picks["messy"], report.live_pick()[0]):
        assert f"issues/{n})" in section and f"case/{n}.html" in section


def test_dup_section_reads_the_newest_results_file(tmp_path, monkeypatch):
    import json
    res = tmp_path / "eval" / "results" / "duplicates-20990101"
    res.mkdir(parents=True)
    arm = {"hits@1": 4, "hits@3": 7, "recall@1": 0.4, "recall@3": 0.7}
    idx = {"n": 10, "issues_in_index": 50, "arms": {"bm25": arm, "sie-encode": arm, "sie-score": {**arm, "hits@1": 9}}}
    (res / "results.json").write_text(json.dumps({"n_frozen": 12, "indexes": {"product": idx, "wide": idx}}))
    loc = report.load_locale("en")
    monkeypatch.setattr(report.config, "ROOT", tmp_path)
    html = report.dup_html(loc)
    assert "9 / 10" in html and "duplicates-20990101/summary.md" in html
    assert html.index("Wide index") < html.index("Product index")
    (res / "results.json").unlink()
    res.rmdir()
    assert report.dup_html(loc) == ""
