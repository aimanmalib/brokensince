"""`brokensince verify`: both directions with a fake sandbox runner (no docker in CI's test job).

PROVEN needs the committed test byte for byte AND every claimed release to behave as recorded; an edited test, a reported release
that passes, or the wrong exception is NOT PROVEN.
"""

import json
import shutil

import pytest

from brokensince import cli, config, sandbox, verify

CASE = config.ROOT / "eval" / "results" / "eval-20261205" / "set-B" / "71567.json"


def _copy(tmp_path, case=CASE):
    dst = tmp_path / case.name
    shutil.copy(case, dst)
    shutil.copy(case.with_name(case.stem + ".test.py"), tmp_path / (case.stem + ".test.py"))
    return dst


def _faithful(result: dict, calls: list):
    """A runner that behaves exactly as the committed result says (fails with the recorded exception where it claims a fail)."""
    exc = result["checks"]["reported"]["exc_type"]
    plan = {v: exp for v, _, exp in verify.expectations(result)}

    def run(source, version, extras):
        calls.append((version, extras, source))
        return {"status": "gagal", "exc_type": exc} if plan[version] == "fail" else {"status": "lulus", "exc_type": None}
    return run


def test_expectations_cover_reported_fixed_and_adjacent_pair():
    result = json.loads(CASE.read_text())
    b = result["checks"]["bisect"]
    got = verify.expectations(result)
    assert [v for v, _, _ in got] == sorted({result["reported_version"], result["fixed_in"], b["last_good"], b["first_broken"]},
                                            key=lambda v: tuple(map(int, v.split("."))))
    by_v = {v: (roles, exp) for v, roles, exp in got}
    assert by_v[result["reported_version"]] == (["reported", "first_broken"] if b["first_broken"] == result["reported_version"]
                                                else ["reported"], "fail")
    assert by_v[result["fixed_in"]][1] == "pass" and by_v[b["last_good"]][1] == "pass"


def test_committed_result_is_proven(tmp_path):
    path, calls, lines = _copy(tmp_path), [], []
    result = json.loads(path.read_text())
    assert verify.verify(path, _faithful(result, calls), lines.append) is True
    assert lines[-1].startswith("PROVEN") and len(calls) == len(verify.expectations(result))
    assert all(src == result["test_code"] for _, _, src in calls)


def test_test_edited_so_it_no_longer_fails_is_not_proven(tmp_path):
    path, lines = _copy(tmp_path), []
    result = json.loads(path.read_text())
    test = path.with_name(f"{result['issue']}.test.py")
    test.write_text(test.read_text() + "\n    assert True\n")
    calls: list = []
    faithful = _faithful(result, calls)
    # Even when every release still behaves as recorded, a changed test is not the evidence the run committed.
    assert verify.verify(path, faithful, lines.append) is False
    assert "test was changed" in "\n".join(lines) and lines[-1].startswith("NOT PROVEN")
    # And the usual way to "edit a test so it passes": the reported release now passes.
    lines.clear()
    passing = lambda s, v, e: {"status": "lulus", "exc_type": None}
    assert verify.verify(path, passing, lines.append) is False
    assert any("MISMATCH" in ln for ln in lines)


@pytest.mark.parametrize("outcome", [{"status": "lulus", "exc_type": None}, {"status": "gagal", "exc_type": "KeyError"},
                                     {"status": "lain", "exc_type": "ImportError"}, {"status": "tamat_masa", "exc_type": None}])
def test_reported_release_must_fail_with_the_recorded_exception(tmp_path, outcome):
    path, lines = _copy(tmp_path), []
    result = json.loads(path.read_text())
    rep = result["checks"]["reported"]["version"]
    good = _faithful(result, [])
    runner = lambda s, v, e: dict(outcome) if v == rep else good(s, v, e)
    assert verify.verify(path, runner, lines.append) is False


def test_fixing_release_must_pass(tmp_path):
    path, lines = _copy(tmp_path), []
    result = json.loads(path.read_text())
    good = _faithful(result, [])
    runner = lambda s, v, e: {"status": "gagal", "exc_type": "ValueError"} if v == result["fixed_in"] else good(s, v, e)
    assert verify.verify(path, runner, lines.append) is False


def test_unproven_result_runs_nothing(tmp_path):
    path = _copy(tmp_path)
    result = json.loads(path.read_text())
    result["checks"]["proof"] = False
    path.write_text(json.dumps(result))
    never = lambda *a: (_ for _ in ()).throw(AssertionError("ran"))
    assert verify.verify(path, never, lambda s: None) is False


def test_pyarrow_installed_only_when_the_test_needs_it(tmp_path):
    path = _copy(tmp_path)
    result = json.loads(path.read_text())
    calls: list = []
    verify.verify(path, _faithful(result, calls), lambda s: None)
    assert {tuple(e) for _, e, _ in calls} == {()}
    src = result["test_code"] + "\nx = pd.ArrowDtype\n"
    result["test_code"] = src
    path.write_text(json.dumps(result))
    path.with_name(f"{result['issue']}.test.py").write_text(src)
    calls.clear()
    verify.verify(path, _faithful(result, calls), lambda s: None)
    assert {tuple(e) for _, e, _ in calls} == {("pyarrow",)}


def test_cli_exit_codes(monkeypatch, capsys):
    result = json.loads(CASE.read_text())
    monkeypatch.setattr(verify, "_default_runner", _faithful(result, []))
    assert cli.main(["verify", str(result["issue"])]) == 0
    monkeypatch.setattr(sandbox, "run_test", lambda *a, **k: {"status": "lulus", "exc_type": None})
    monkeypatch.setattr(verify, "_default_runner", lambda s, v, e: sandbox.run_test(s, v, e))
    assert cli.main(["verify", f"https://github.com/pandas-dev/pandas/issues/{result['issue']}"]) == 1
    assert cli.main(["verify", "1"]) == 1
    assert "No committed result for #1" in capsys.readouterr().err


def test_verify_all_records_every_proven_result_and_mismatches(monkeypatch, tmp_path):
    paths = verify.proven_results()
    assert paths and all(json.loads(p.read_text())["checks"]["proof"] for p in paths)
    first = json.loads(paths[0].read_text())
    by_code = {r["test_code"]: r for r in (json.loads(p.read_text()) for p in paths)}
    good = {}

    def runner(source, version, extras):
        r = by_code[source]
        good.setdefault(r["issue"], _faithful(r, []))
        if r["issue"] == first["issue"] and version == first["checks"]["reported"]["version"]:
            return {"status": "lulus", "exc_type": None}  # one sabotaged line must show up, not vanish
        return good[r["issue"]](source, version, extras)
    summary = verify.verify_all(tmp_path, runner, lambda s: None)
    assert summary["n"] == len(paths) and summary["proven"] == len(paths) - 1
    md = (tmp_path / "summary.md").read_text()
    assert f"**{len(paths) - 1} of {len(paths)} `PROVEN`.**" in md and f"#{first['issue']}" in md


def test_readme_shows_the_real_output_of_verify_71567():
    """The README block is the command's own output (same lines as a run where every release behaves as recorded)."""
    result, lines = json.loads(CASE.read_text()), []
    verify.verify(CASE, _faithful(result, []), lines.append)
    readme = (config.ROOT / "README.md").read_text()
    assert "```text\n" + "\n".join(lines) + "\n```" in readme


def test_readme_verify_all_numbers_come_from_the_committed_file():
    folders = sorted((config.ROOT / "eval" / "results").glob("verify-*"))
    s = json.loads((folders[-1] / "results.json").read_text())
    by = {k: sum(1 for r in s["issues"] if r["set"] == k) for k in ("set-B", "control-B", "open-B")}
    readme = (config.ROOT / "README.md").read_text()
    assert (f"re-ran all {s['n']} proven arm B results ({by['set-B']} fixed bugs, {by['control-B']} control reports, "
            f"{by['open-B']} open reports): {s['proven']} of {s['n']} `PROVEN`") in readme.replace("\n", " ")
    assert f"eval/results/{folders[-1].name}/summary.md" in readme
    assert s["n"] == len(verify.proven_results())
