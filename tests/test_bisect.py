from brokensince.bisect import bisect

RELS = ["2.2.3", "2.3.0", "2.3.1", "3.0.0", "3.0.1", "3.0.2", "3.1.0"]


def fake(broken_from, lain=()):
    calls = []

    def runner(v):
        calls.append(v)
        if v in lain:
            return {"status": "lain"}
        return {"status": "gagal" if RELS.index(v) >= RELS.index(broken_from) else "lulus"}
    return runner, calls


def test_adjacent_pair_confirmed_twice():
    runner, calls = fake("3.0.0")
    r = bisect(RELS, "3.0.2", runner)
    assert r["verdict"] == "broken_since" and r["first_broken"] == "3.0.0" and r["last_good"] == "2.3.1"
    assert r["confirm"] == [("lulus", "gagal"), ("lulus", "gagal")]
    assert "3.1.0" not in calls  # never runs past the reported release


def test_broken_before_range():
    runner, _ = fake("2.2.3")
    assert bisect(RELS, "3.0.1", runner)["verdict"] == "broken_before_range"


def test_not_failing_on_reported():
    runner, _ = fake("3.1.0")
    assert bisect(RELS, "3.0.2", runner)["verdict"] == "not_failing_on_reported"


def test_lain_is_a_bound_not_evidence():
    runner, _ = fake("3.0.0", lain={"2.3.1"})
    r = bisect(RELS, "3.0.2", runner)
    assert r["first_broken"] == "3.0.0"
    assert r["verdict"] == "broken_since_bounded" and r["bound"] == "2.3.1"


def test_flaky_detected():
    base, _ = fake("3.0.0")
    seen = {"2.3.1": 0}

    def runner(v):
        if v == "2.3.1":
            seen[v] += 1
            return {"status": "gagal" if seen[v] == 3 else "lulus"}  # flips on the second confirmation
        return base(v)
    r = bisect(RELS, "3.0.2", runner)
    assert r["verdict"] == "flaky" and r["first_broken"] == "3.0.0"
