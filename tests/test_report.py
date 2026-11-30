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
