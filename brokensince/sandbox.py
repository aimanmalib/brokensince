"""Build per-version dependency folders and run a pytest file in a network-less container (PRD R8).

Environment build (network, PyPI only): `uv pip install --target` on the host, for the container's platform, into
<cache>/envs/<key>. Nothing from the issue runs at this step; only pinned packages from the allow-list are installed.

Test run (no network): `docker run` from a fixed template; the dependency folder and the test file are mounted read-only.
"""

from __future__ import annotations

import fcntl
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from . import config

_MARKER = ".brokensince-ok"
_PKG_RE = re.compile(r"^([A-Za-z0-9_.\-]+)(==[A-Za-z0-9_.+\-]+)?$")


class SandboxError(RuntimeError):
    pass


def check_packages(packages: list[str]) -> None:
    """Reject anything outside the allow-list, URLs, paths and extras."""
    sb = config.load()["sandbox"]
    allowed = set(sb["allowed_packages"]) | set(sb.get("module_packages", []))
    for spec in packages:
        m = _PKG_RE.match(spec)
        if not m or m.group(1).lower() not in allowed:
            raise SandboxError(f"package not allowed: {spec!r}")


def env_key(pandas_version: str, extras: list[str]) -> str:
    extra = "+".join(sorted(extras))
    return f"pandas-{pandas_version}" + (f"+{extra}" if extra else "")


def _env_lock(root: Path, name: str) -> Path:
    """Per-env lock file, kept outside the env folder so it is neither mounted nor removed with the env."""
    return root / f".{name}.lock"


def _last_used(env: Path) -> float:
    try:
        return (env / _MARKER).stat().st_mtime
    except FileNotFoundError:
        return 0.0


def _unique_bytes(envs: list[Path]) -> int:
    """Disk use of all envs, counting each inode once: `uv pip install --target` hard-links files between envs (D15)."""
    seen: set[tuple[int, int]] = set()
    total = 0
    for env in envs:
        for dirpath, dirnames, filenames in os.walk(env):
            for name in dirnames + filenames:
                st = os.lstat(os.path.join(dirpath, name))
                if (st.st_dev, st.st_ino) not in seen:
                    seen.add((st.st_dev, st.st_ino))
                    total += st.st_blocks * 512
    return total


def evict_envs(root: Path, max_bytes: int, keep: str | None = None) -> list[str]:
    """Remove least recently used envs until the folder plus one more env fits in max_bytes. Returns removed names.

    max_bytes <= 0 means no limit. Envs held by a running test (shared lock), `keep` and `.tmp-*` builds are never removed.
    """
    if max_bytes <= 0:
        return []
    removed: list[str] = []
    tried: set[str] = set()
    with open(root / ".evict.lock", "a") as gate:
        fcntl.flock(gate, fcntl.LOCK_EX)
        while True:
            envs = [p for p in root.iterdir() if p.is_dir() and p.name.startswith("pandas-")]
            total = _unique_bytes(envs)
            if not envs or total + total / len(envs) <= max_bytes:
                break
            victim = None
            for env in sorted((e for e in envs if e.name not in tried and e.name != keep), key=_last_used):
                tried.add(env.name)
                fh = open(_env_lock(root, env.name), "a")
                try:
                    fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    fh.close()  # in use by another test run
                    continue
                victim = (env, fh)
                break
            if victim is None:
                break
            env, fh = victim
            try:
                (env / _MARKER).unlink(missing_ok=True)  # a half-removed env must never look built
                shutil.rmtree(env, ignore_errors=True)
            finally:
                fh.close()
            freed = total - _unique_bytes([e for e in envs if e != env])
            print(f"brokensince: evicted env {env.name} ({freed} bytes freed)", file=sys.stderr)
            removed.append(env.name)
    return removed


def build_env(pandas_version: str, extras: list[str] | None = None) -> Path:
    """Install pandas==<v>, pytest and allowed extras into a target folder. Cached; safe to call repeatedly."""
    extras = sorted(extras or [])
    packages = [f"pandas=={pandas_version}", "pytest", *extras]
    check_packages(packages)
    root = config.cache_dir("envs")
    target = root / env_key(pandas_version, extras)
    marker = target / _MARKER
    if marker.exists():
        os.utime(marker)  # last-used time for evict_envs
        return target
    max_gb = float(config.load()["sandbox"].get("envs_max_gb", 0))
    evict_envs(root, int(max_gb * 10**9), keep=target.name)
    tmp = root / f".tmp-{uuid.uuid4().hex[:8]}"
    py = config.load()["target"]["python"]
    cmd = [
        "uv", "pip", "install", "--quiet", "--target", str(tmp),
        "--python-version", py, "--python-platform", "x86_64-manylinux_2_28",
        "--only-binary", ":all:", "--index-url", "https://pypi.org/simple", *packages,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    if proc.returncode != 0:
        shutil.rmtree(tmp, ignore_errors=True)
        raise SandboxError(f"env build failed for {packages}: {proc.stderr[-800:]}")
    marker_tmp = tmp / _MARKER
    marker_tmp.write_text(json.dumps({"packages": packages, "built": time.time()}))
    if target.exists():
        shutil.rmtree(target)
    tmp.rename(target)
    return target


@contextmanager
def use_env(pandas_version: str, extras: list[str] | None = None) -> Iterator[Path]:
    """Build (or reuse) an env and hold a shared lock on it so evict_envs leaves it alone until the block ends."""
    root = config.cache_dir("envs")
    with open(_env_lock(root, env_key(pandas_version, sorted(extras or []))), "a") as fh:
        fcntl.flock(fh, fcntl.LOCK_SH)
        yield build_env(pandas_version, extras)


def docker_command(env_dir: Path, test_file: Path, name: str) -> list[str]:
    """The only docker command this project runs for untrusted code. Tests assert its exact flags."""
    sb = config.load()["sandbox"]
    return [
        "docker", "run", "--rm", "--name", name,
        "--network", "none",
        "--cpus", sb["cpus"], "--memory", sb["memory"], "--pids-limit", str(sb["pids_limit"]),
        "--read-only", "--tmpfs", "/tmp:rw,size=256m",
        "--user", "65534:65534",
        "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
        "-e", "PYTHONPATH=/deps", "-e", "PYTHONDONTWRITEBYTECODE=1", "-e", "HOME=/tmp",
        "-e", "MPLBACKEND=Agg",
        "-v", f"{env_dir}:/deps:ro",
        "-v", f"{test_file}:/work/test_repro.py:ro",
        "-w", "/tmp",
        sb["image"],
        "python", "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "--rootdir=/tmp",
        "-o", "junit_family=xunit2", "--junitxml=/tmp/r.xml", "/work/test_repro.py",
        "--tb=short",
    ]


def local_mode() -> bool:
    """BROKENSINCE_SANDBOX=local: this process already runs inside the sandbox (the published image, D44), so the test runs
    in a child interpreter here instead of in a nested `docker run`. The image is meant to be started with --network none."""
    return os.environ.get("BROKENSINCE_SANDBOX", "docker") == "local"


def local_command(env_dir: Path, test_file: Path, rootdir: Path) -> tuple[list[str], dict]:
    """Image mode: the same pytest call as docker_command, run by a bare interpreter whose only packages are in env_dir."""
    python = os.environ.get("BROKENSINCE_LOCAL_PYTHON", "/usr/local/bin/python3")
    env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "PYTHONPATH": str(env_dir), "PYTHONDONTWRITEBYTECODE": "1",
           "HOME": str(rootdir), "MPLBACKEND": "Agg"}
    cmd = [python, "-s", "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", f"--rootdir={rootdir}",
           "-o", "junit_family=xunit2", f"--junitxml={rootdir}/r.xml", str(test_file), "--tb=short"]
    return cmd, env


_EXC_RE = re.compile(r"^E\s+([A-Za-z_][\w.]*(?:Error|Exception|Warning|Exit|Interrupt))\b:?\s*(.*)$", re.M)


def parse_pytest(rc: int, output: str) -> dict:
    """Map pytest exit code + output to status lulus|gagal|lain and the first raised exception."""
    m = _EXC_RE.search(output)
    exc_type = m.group(1).split(".")[-1] if m else None
    message = m.group(2).strip()[:500] if m else ""
    if rc == 0:
        return {"status": "lulus", "exc_type": None, "message": ""}
    if rc == 1:
        # Collection/import problems are not evidence about the bug (R9).
        if exc_type in {"ImportError", "ModuleNotFoundError", "SyntaxError", "NameError"} or "ERROR collecting" in output:
            return {"status": "lain", "exc_type": exc_type, "message": message}
        return {"status": "gagal", "exc_type": exc_type or "AssertionError", "message": message}
    return {"status": "lain", "exc_type": exc_type, "message": message or f"pytest exit {rc}"}


def run_test(test_source: str, pandas_version: str, extras: list[str] | None = None, run_dir: Path | None = None) -> dict:
    """Run test_source against pandas_version in the sandbox. Returns status, exception, output tail and seconds."""
    with use_env(pandas_version, extras) as env_dir:
        return _run_in_env(env_dir, test_source, pandas_version, run_dir)


def _run_in_env(env_dir: Path, test_source: str, pandas_version: str, run_dir: Path | None) -> dict:
    run_dir = run_dir or config.cache_dir("runs", "adhoc")
    digest = hashlib.sha256(test_source.encode()).hexdigest()[:12]
    test_file = run_dir / f"test_repro_{digest}.py"
    test_file.write_text(test_source)
    test_file.chmod(0o644)
    name = f"brokensince-run-{uuid.uuid4().hex[:10]}"
    timeout = config.load()["sandbox"]["timeout_s"]
    kwargs: dict = {}
    if local_mode():
        rootdir = run_dir / name
        rootdir.mkdir(parents=True, exist_ok=True)
        cmd, kwargs["env"] = local_command(env_dir, test_file, rootdir)
        kwargs["cwd"] = rootdir
    else:
        cmd = docker_command(env_dir, test_file, name)
    start = time.monotonic()
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, **kwargs)
    except subprocess.TimeoutExpired:
        if not local_mode():
            subprocess.run(["docker", "rm", "-fv", name], capture_output=True)
        return {"status": "tamat_masa", "exc_type": None, "message": f">{timeout}s", "seconds": timeout,
                "version": pandas_version, "output": ""}
    output = (proc.stdout + proc.stderr)[-4000:]
    result = parse_pytest(proc.returncode, output)
    result.update({"seconds": round(time.monotonic() - start, 2), "version": pandas_version, "output": output})
    return result
