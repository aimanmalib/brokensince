from brokensince import metrics

ITEMS = {1: {"number": 1, "section": "Fixed regressions"}, 2: {"number": 2, "section": "Bug fixes"},
         3: {"number": 3, "section": "Bug fixes"}}


def res(n, proof=None, symptom="gagal_sepadan", status="gagal", verdict="reproduced", tok=(1000, 100), bis=None, **kw):
    checks = {"reported": {"status": status, "symptom": symptom}}
    if proof is not None:
        checks["proof"] = proof
    if bis:
        checks["bisect"] = {"verdict": bis}
    return {"issue": n, "verdict": verdict, "checks": checks, "seconds": 10.0,
            "agent": {"tokens_in": tok[0], "tokens_out": tok[1]}, **kw}


def test_fixed_metrics_counts_only_harness_proof():
    rs = [res(1, True, bis="broken_since"), res(2, False, symptom="gagal_lain"), res(3, False, status="lulus")]
    m = metrics.fixed_metrics(rs, ITEMS, 3)
    assert m["M1"]["proven"] == 1 and m["M1"]["claimed_reproduced"] == 3
    assert m["M2"] == {"failed_on_reported": 2, "wrong_symptom": 1, "rate_pct": 50.0}
    assert m["M3"]["per_proven"] == 3300
    assert m["M5"]["adjacent_pair"] == 1 and m["M5"]["regressions_proven"] == 1


def test_control_duplicate_needs_named_earlier_issue():
    items = {5: {"control_label": "Duplicate Report"}, 6: {"control_label": "Closing Candidate"}}
    assert metrics.control_correct({"verdict": "reproduced", "duplicate_of": 4}, items[5])
    assert not metrics.control_correct({"verdict": "reproduced", "duplicate_of": None}, items[5])
    assert not metrics.control_correct({"verdict": "reproduced", "duplicate_of": 4}, items[6])
    assert metrics.control_correct({"verdict": "needs_info"}, items[6])


def test_headline_only_when_both_arms_complete():
    a = metrics.fixed_metrics([res(1, True), res(2, False)], ITEMS, 2)
    b = metrics.fixed_metrics([res(1, True, tok=(500, 100)), res(2, True, tok=(500, 100))], ITEMS, 2)
    h = metrics.headline({"set-A": a, "set-B": b})
    assert "SIE + Claude proved 2 and Claude alone 1" in h
    assert metrics.headline({"set-A": a}) is None


def test_sets_match_frozen_hashes():
    from brokensince import evaluate
    for name in ("dev", "set", "control"):
        evaluate.check_frozen(name)


def test_quota_error_is_not_a_result():
    from brokensince import evaluate
    assert evaluate.quota_hit({"agent": {"error": "ResultError: You've hit your 5-hour limit · resets 7pm (UTC)"}})
    assert not evaluate.quota_hit({"agent": {"error": "TimeoutError"}})
    assert not evaluate.quota_hit({"verdict": "reproduced"})
