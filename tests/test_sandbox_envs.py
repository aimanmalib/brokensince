"""Env folder size limit (D15): LRU eviction by unique inode, envs in use are kept. No docker, no uv."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

from brokensince import config, sandbox

KB = 1024
FILE = 256 * KB


def _cfg(max_gb):
    sb = {"allowed_packages": ["pandas", "pytest", "pyarrow"]}
    if max_gb is not None:
        sb["envs_max_gb"] = max_gb
    return {"sandbox": sb, "target": {"python": "3.12"}, "paths": {"cache": "unused"}}


@pytest.fixture
def cache(tmp_path, monkeypatch):
    monkeypatch.setenv("BROKENSINCE_CACHE", str(tmp_path))
    root = tmp_path / "envs"
    root.mkdir()
    return root


def _env(root: Path, name: str, age_s: int, size: int = FILE) -> Path:
    env = root / name
    env.mkdir()
    (env / "payload.bin").write_bytes(os.urandom(size))
    marker = env / ".brokensince-ok"
    marker.write_text("{}")
    t = 1_000_000_000 - age_s
    os.utime(marker, (t, t))
    return env


def _limit_for(envs: int) -> int:
    """A limit that holds `envs` env-sized folders plus slack for directory and marker blocks."""
    return envs * FILE + 64 * KB


def test_oldest_env_is_evicted_newest_kept(cache):
    old = _env(cache, "pandas-2.2.3", age_s=300)
    mid = _env(cache, "pandas-3.0.0", age_s=200)
    new = _env(cache, "pandas-3.1.1", age_s=100)
    removed = sandbox.evict_envs(cache, _limit_for(3))
    assert removed == ["pandas-2.2.3"]
    assert not old.exists() and mid.exists() and new.exists()
    assert (cache / ".pandas-2.2.3.lock").exists()  # lock file lives outside the env folder


def test_env_held_by_another_process_is_not_evicted(cache):
    old = _env(cache, "pandas-2.2.3", age_s=300)
    second = _env(cache, "pandas-3.0.0", age_s=200)
    new = _env(cache, "pandas-3.1.1", age_s=100)
    holder = subprocess.Popen(
        [sys.executable, "-c",
         "import fcntl,sys,time; f=open(sys.argv[1],'a'); fcntl.flock(f, fcntl.LOCK_SH); print('held', flush=True); time.sleep(60)",
         str(cache / ".pandas-2.2.3.lock")],
        stdout=subprocess.PIPE, text=True)
    try:
        assert holder.stdout.readline().strip() == "held"
        removed = sandbox.evict_envs(cache, _limit_for(3))
    finally:
        holder.kill()
        holder.wait()
    assert removed == ["pandas-3.0.0"]
    assert old.exists() and not second.exists() and new.exists()


def test_hard_linked_files_are_counted_once(cache):
    a = _env(cache, "pandas-3.0.0", age_s=200)
    b = _env(cache, "pandas-3.1.1", age_s=100, size=0)
    os.unlink(b / "payload.bin")
    os.link(a / "payload.bin", b / "payload.bin")
    total = sandbox._unique_bytes([a, b])
    assert FILE <= total < 2 * FILE
    # Counted per folder this pair would exceed the limit; by unique inode it fits.
    assert sandbox.evict_envs(cache, int(total * 1.5) + 64 * KB) == []
    assert a.exists() and b.exists()


@pytest.mark.parametrize("max_gb", [0, None])
def test_no_limit_means_no_eviction(cache, monkeypatch, max_gb):
    for i in range(3):
        _env(cache, f"pandas-3.0.{i}", age_s=300 - i)
    monkeypatch.setattr(config, "load", lambda: _cfg(max_gb))

    def fake_uv(cmd, **kw):
        Path(cmd[cmd.index("--target") + 1]).mkdir()
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(sandbox.subprocess, "run", fake_uv)
    sandbox.build_env("3.1.1")
    assert sandbox.evict_envs(cache, int((max_gb or 0) * 10**9)) == []
    assert len([p for p in cache.iterdir() if p.name.startswith("pandas-")]) == 4


def test_build_env_evicts_before_uv_and_touches_existing_marker(cache, monkeypatch):
    monkeypatch.setattr(config, "load", lambda: _cfg(1.0))
    calls = []
    monkeypatch.setattr(sandbox, "evict_envs", lambda root, max_bytes, keep=None: calls.append(("evict", max_bytes, keep)))

    def fake_uv(cmd, **kw):
        calls.append(("uv",))
        Path(cmd[cmd.index("--target") + 1]).mkdir()
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(sandbox.subprocess, "run", fake_uv)
    target = sandbox.build_env("3.1.1", ["pyarrow"])
    assert calls == [("evict", 10**9, "pandas-3.1.1+pyarrow"), ("uv",)]
    assert (target / ".brokensince-ok").exists()

    existing = _env(cache, "pandas-3.0.0", age_s=300)
    before = (existing / ".brokensince-ok").stat().st_mtime
    calls.clear()
    assert sandbox.build_env("3.0.0") == existing
    assert calls == []  # reused: no eviction, no install
    assert (existing / ".brokensince-ok").stat().st_mtime > before


def test_use_env_holds_shared_lock(cache, monkeypatch):
    _env(cache, "pandas-2.2.3", age_s=300)
    _env(cache, "pandas-3.1.1", age_s=100)
    monkeypatch.setattr(config, "load", lambda: _cfg(1.0))
    with sandbox.use_env("2.2.3") as env:
        assert env == cache / "pandas-2.2.3"  # build_env touched it, so evict the other one instead
        os.utime(env / ".brokensince-ok", (1, 1))
        assert sandbox.evict_envs(cache, _limit_for(1)) == ["pandas-3.1.1"]
    assert env.exists()


def test_local_mode_runs_pytest_in_bare_interpreter(tmp_path, monkeypatch):
    """Image mode (D44): no nested docker; the child sees only the env folder on its path and inherits no host env."""
    monkeypatch.setenv("BROKENSINCE_LOCAL_PYTHON", "/usr/local/bin/python3")
    monkeypatch.setenv("SIE_API_KEY", "must-not-leak")
    cmd, env = sandbox.local_command(tmp_path / "env", tmp_path / "t.py", tmp_path / "run")
    assert cmd[:4] == ["/usr/local/bin/python3", "-s", "-m", "pytest"] and "docker" not in cmd
    assert str(tmp_path / "t.py") in cmd and f"--rootdir={tmp_path / 'run'}" in cmd
    assert env["PYTHONPATH"] == str(tmp_path / "env") and "SIE_API_KEY" not in env
    monkeypatch.delenv("BROKENSINCE_SANDBOX", raising=False)
    assert not sandbox.local_mode()
    monkeypatch.setenv("BROKENSINCE_SANDBOX", "local")
    assert sandbox.local_mode()


def test_local_mode_end_to_end(tmp_path, monkeypatch):
    """The real child interpreter runs a failing test and the result maps like a docker run does."""
    monkeypatch.setenv("BROKENSINCE_SANDBOX", "local")
    monkeypatch.setenv("BROKENSINCE_LOCAL_PYTHON", sys.executable)
    monkeypatch.setattr(config, "load", lambda: {"sandbox": {"timeout_s": 60}})
    env = Path(sys.modules["pytest"].__file__).resolve().parent.parent  # site-packages holding pytest
    r = sandbox._run_in_env(env, "def test_x():\n    raise KeyError('k')\n", "0", tmp_path)
    assert r["status"] == "gagal" and r["exc_type"] == "KeyError", r["output"]
