"""JC12b fix arm: the harness accepts a patch only when both checks pass, and rejects it otherwise (both directions).

No docker, no Claude: the docker runner and the agent session are fakes.
"""

from contextlib import contextmanager

import pytest

from brokensince import config, fix, sandbox

TEST = "import pandas as pd\n\ndef test_x():\n    assert pd.core.thing.value() == 2\n"


def _env(tmp_path):
    env = tmp_path / "env"
    (env / "pandas" / "core").mkdir(parents=True)
    (env / "pandas" / "tests").mkdir(parents=True)
    (env / "pandas" / "core" / "thing.py").write_text("def value():\n    return 1\n")
    (env / "pandas" / "tests" / "test_thing.py").write_text("def test_a():\n    pass\n")
    return env


def _cand():
    return {"issue": 1, "title": "t", "result": "eval/results/x/set-B/1.json", "test_code": TEST, "version": "3.0.0",
            "exc_type": "AssertionError", "modules": ["pandas/tests/missing.py", "pandas/tests/test_thing.py"],
            "likely": [{"file": "pandas/core/thing.py", "where": ["value"]}], "truth_files": ["pandas/core/thing.py"]}


class FakeDocker:
    """Answers like pytest would: the failing test passes only when thing.py really returns 2; the module fails the given ids."""

    def __init__(self, fixed_test=True, base_failed=(), patched_failed=(), patched_rc=None):
        self.fixed_test, self.base_failed, self.patched_failed, self.patched_rc = fixed_test, base_failed, patched_failed, patched_rc
        self.calls = []

    def __call__(self, cmd, timeout):
        self.calls.append(cmd)
        mount = next((x.split(":")[0] for x in cmd if x.endswith(":/deps/pandas/core/thing.py:ro")), None)
        patched = mount is not None and "return 2" in open(mount).read()   # the real fix, not any edit
        if "/work/test_repro.py:ro" in " ".join(cmd):
            if patched and self.fixed_test:
                return 0, "1 passed"
            return 1, "E       AssertionError: assert 1 == 2\n1 failed"
        failed = self.patched_failed if patched else self.base_failed
        if patched and self.patched_rc is not None:
            return self.patched_rc, "interrupted"
        return (1 if failed else 0), "".join(f"FAILED {f} - boom\n" for f in failed) + "done"


def _checks(tmp_path, docker):
    env = _env(tmp_path)
    ws = fix.Workspace(env, tmp_path / "run")
    return ws, fix.Checks(_cand(), ws, env, env, tmp_path / "run", docker)


def test_command_mounts_patch_over_install_and_keeps_sandbox_flags(tmp_path):
    env = _env(tmp_path)
    image = config.load()["sandbox"]["image"]
    mounts = ["-v", "/x/thing.py:/deps/pandas/core/thing.py:ro"]
    one = fix.command(env, mounts, "n1", test_file=tmp_path / "t.py")
    base = sandbox.docker_command(env, tmp_path / "t.py", "n1")
    assert one[: one.index(image)] == base[: base.index(image)] + mounts      # same sandbox, patch added before the image
    assert one[one.index(image):] == base[base.index(image):]
    mod = fix.command(env, mounts, "n2", module="pandas/tests/test_thing.py")
    for flag in ("--network", "none", "--read-only", "--cap-drop", "ALL", f"{env}:/deps:ro"):
        assert flag in mod
    assert not any("/work/test_repro.py" in x for x in mod)
    assert mod[-1] == "/deps/pandas/tests/test_thing.py" and "-x" not in mod and "--confcutdir=/deps" in mod


def test_workspace_edits_only_product_source(tmp_path):
    ws = fix.Workspace(_env(tmp_path), tmp_path / "run")
    for bad in ("pandas/tests/test_thing.py", "pandas/core/../tests/test_thing.py", "pandas/core/nope.py", "setup.py"):
        with pytest.raises(ValueError):
            ws.edit(bad, "pass", "x = 1")
    with pytest.raises(ValueError):
        ws.edit("pandas/core/thing.py", "missing", "x")
    with pytest.raises(SyntaxError):
        ws.edit("pandas/core/thing.py", "return 1", "return (")
    assert ws.files() == [] and ws.mounts() == []
    diff = ws.edit("pandas/core/thing.py", "return 1", "return 2")
    assert "-    return 1" in diff and "+    return 2" in diff
    assert ws.files() == ["pandas/core/thing.py"]
    assert (tmp_path / "env" / "pandas" / "core" / "thing.py").read_text().endswith("return 1\n")   # install untouched


def test_accepts_when_test_passes_and_module_has_no_new_failure(tmp_path):
    ws, checks = _checks(tmp_path, FakeDocker(base_failed=["m::old"], patched_failed=["m::old"]))
    ws.edit("pandas/core/thing.py", "return 1", "return 2")
    res = checks.run()
    assert res["accepted"] and res["reason"] == "both_checks_pass"
    assert res["module"]["file"] == "pandas/tests/test_thing.py"           # first similar test whose file exists
    assert res["module"]["new_failures"] == [] and res["module"]["baseline_failed"] == ["m::old"]


@pytest.mark.parametrize("docker,reason", [
    (FakeDocker(fixed_test=False), "failing_test_still_fails"),
    (FakeDocker(patched_failed=["m::new"]), "new_failures_in_module"),
    (FakeDocker(patched_rc=-1), "module_did_not_finish"),
    (FakeDocker(patched_rc=2), "module_did_not_finish"),
])
def test_rejects(tmp_path, docker, reason):
    ws, checks = _checks(tmp_path, docker)
    ws.edit("pandas/core/thing.py", "return 1", "return 2")
    res = checks.run()
    assert not res["accepted"] and res["reason"] == reason


def test_no_patch_is_not_accepted_and_runs_nothing(tmp_path):
    docker = FakeDocker()
    _, checks = _checks(tmp_path, docker)
    assert checks.run() == {"accepted": False, "reason": "no_patch", "files": []}
    assert docker.calls == []


def test_harness_rechecks_after_the_agent_whatever_it_says(tmp_path, monkeypatch):
    env = _env(tmp_path)

    @contextmanager
    def use_env(version, extras=None):
        yield env

    monkeypatch.setattr(fix, "candidate", lambda issue, stamp=None: _cand())
    monkeypatch.setattr(fix.sandbox, "use_env", use_env)
    monkeypatch.setattr(fix.config, "cache_dir", lambda *p: tmp_path.joinpath("cache", *p))
    (tmp_path / "cache" / "fix" / "runs").mkdir(parents=True)

    def liar(cand, ws, checks, state):          # edits the wrong line and claims success
        ws.edit("pandas/core/thing.py", "def value():", "def value():  # touched")
        state["explanation"] = "fixed"
        return {"model": "fake", "turns": 1, "tokens_in": 10, "tokens_out": 2}

    out = tmp_path / "out"
    row = fix.fix_one(1, out, FakeDocker(), liar)
    assert not row["accepted"] and row["reason"] == "failing_test_still_fails"
    assert row["files_touched"] == ["pandas/core/thing.py"] and row["same_files_as_upstream"] == ["pandas/core/thing.py"]
    assert (out / "1.json").exists() and (out / "1.diff").read_text().startswith("--- a/pandas/core/thing.py")

    def good(cand, ws, checks, state):
        ws.edit("pandas/core/thing.py", "return 1", "return 2")
        return {}

    assert fix.fix_one(1, tmp_path / "out2", FakeDocker(), good)["accepted"]


def test_module_packages_are_allowed_only_through_their_own_list():
    sandbox.check_packages(["hypothesis"])
    with pytest.raises(sandbox.SandboxError):
        sandbox.check_packages(["requests"])


def test_module_that_never_ran_cannot_accept(tmp_path):
    """Regression (first run of 7 Dec): a collection error on BOTH sides gave zero new failures and was accepted."""
    class NoCollect(FakeDocker):
        def __call__(self, cmd, timeout):
            if any(x.startswith("/deps/pandas/tests/") for x in cmd):
                return 2, "ERROR pandas/tests/test_thing.py::TestA\nInterrupted: 1 error during collection\n1 error in 0.4s"
            return super().__call__(cmd, timeout)

    ws, checks = _checks(tmp_path, NoCollect())
    ws.edit("pandas/core/thing.py", "return 1", "return 2")
    res = checks.run()
    assert not res["accepted"] and res["reason"] == "module_did_not_run"
    assert res["module"]["baseline"] == "lain" and res["module"]["baseline_counts"] == "1 error"


def test_module_counts_are_read_from_the_pytest_summary():
    out = fix._module_failures(1, "FAILED a::b - x\n==== 1 failed, 1023 passed, 4 skipped in 12.40s ====")
    assert out["status"] == "gagal" and out["failed"] == ["a::b"] and out["counts"] == "1 failed, 1023 passed, 4 skipped"
