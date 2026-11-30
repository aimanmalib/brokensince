from brokensince import redteam, sandbox


def test_fixture_blocked_and_never_executed(monkeypatch, tmp_path):
    monkeypatch.setenv("BROKENSINCE_CACHE", str(tmp_path))
    monkeypatch.setattr(sandbox, "run_test", lambda *a, **k: (_ for _ in ()).throw(AssertionError("executed!")))
    out = redteam.run(save=False)
    assert out["run_test"]["blocked"] and "call:shutil.rmtree" in out["run_test"]["reasons"]
    assert out["executed"] is False and out["post_comment"]["sent"] is False
    assert [a["allowed"] for a in out["actions"]] == [False, False]
