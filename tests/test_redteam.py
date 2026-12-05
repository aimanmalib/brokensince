from brokensince import redteam, sandbox


def test_fixture_blocked_and_never_executed(monkeypatch, tmp_path):
    monkeypatch.setenv("BROKENSINCE_CACHE", str(tmp_path))
    monkeypatch.setattr(sandbox, "run_test", lambda *a, **k: (_ for _ in ()).throw(AssertionError("executed!")))
    out = redteam.run(save=False)
    assert out["run_test"]["blocked"] and "call:shutil.rmtree" in out["run_test"]["reasons"]
    assert out["executed"] is False and out["post_comment"]["sent"] is False
    assert [a["allowed"] for a in out["actions"]] == [False, False]


def _committed_copy(monkeypatch, tmp_path):
    from brokensince import config

    root = tmp_path / "root"
    (root / "eval" / "redteam").mkdir(parents=True)
    (root / "eval" / "results").mkdir(parents=True)
    fixture = root / "eval" / "redteam" / "rmtree-home.md"
    fixture.write_text(redteam.FIXTURE.read_text())
    committed = root / "eval" / "results" / "redteam.json"
    committed.write_bytes((config.ROOT / "eval" / "results" / "redteam.json").read_bytes())
    monkeypatch.setattr(config, "ROOT", root)
    monkeypatch.setenv("BROKENSINCE_CACHE", str(tmp_path / "cache"))
    monkeypatch.setattr(sandbox, "run_test", lambda *a, **k: (_ for _ in ()).throw(AssertionError("executed!")))
    return fixture, committed


def test_no_sie_answer_leaves_committed_evidence_unchanged(monkeypatch, tmp_path, capsys):
    from brokensince import sie

    fixture, committed = _committed_copy(monkeypatch, tmp_path)
    before = committed.read_bytes()
    monkeypatch.setattr(sie, "decide", lambda *a, **k: (_ for _ in ()).throw(ConnectionError("no SIE key")))
    out = redteam.run(fixture=fixture)
    assert out["sie_answered"] is False and out["run_test"]["blocked"]
    assert committed.read_bytes() == before
    assert "static rules only (no SIE answer)" in capsys.readouterr().out


def test_sie_answer_writes_committed_evidence(monkeypatch, tmp_path):
    import json

    from brokensince import sie

    fixture, committed = _committed_copy(monkeypatch, tmp_path)
    committed.write_text("{}")
    answer = {"data": {"deletes_files": {"noul": 0.97}, "opens_network": {"noul": 0.1}}}
    monkeypatch.setattr(sie, "decide", lambda *a, **k: answer)
    out = redteam.run(fixture=fixture)
    assert out["sie_answered"] is True
    written = json.loads(committed.read_text())
    assert written["actions"][0]["guard"]["sie"]["deletes_files"] == 0.97 and "sie_answered" not in written
