"""Build per-version dependency folders and run a pytest file in a network-less container (PRD R8).

Environment build (network, PyPI only): `uv pip install --target` on the host, for the container's platform, into
<cache>/envs/<key>. Nothing from the issue runs at this step; only pinned packages from the allow-list are installed.

Test run (no network): `docker run` from a fixed template; the dependency folder and the test file are mounted read-only.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
import time
import uuid
from pathlib import Path

from . import config

_PKG_RE = re.compile(r"^([A-Za-z0-9_.\-]+)(==[A-Za-z0-9_.+\-]+)?$")


class SandboxError(RuntimeError):
    pass


def check_packages(packages: list[str]) -> None:
    """Reject anything outside the allow-list, URLs, paths and extras."""
    allowed = set(config.load()["sandbox"]["allowed_packages"])
    for spec in packages:
        m = _PKG_RE.match(spec)
        if not m or m.group(1).lower() not in allowed:
            raise SandboxError(f"package not allowed: {spec!r}")


def env_key(pandas_version: str, extras: list[str]) -> str:
    extra = "+".join(sorted(extras))
    return f"pandas-{pandas_version}" + (f"+{extra}" if extra else "")


def build_env(pandas_version: str, extras: list[str] | None = None) -> Path:
    """Install pandas==<v>, pytest and allowed extras into a target folder. Cached; safe to call repeatedly."""
    extras = sorted(extras or [])
    packages = [f"pandas=={pandas_version}", "pytest", *extras]
    check_packages(packages)
    root = config.cache_dir("envs")
    target = root / env_key(pandas_version, extras)
    marker = target / ".brokensince-ok"
    if marker.exists():
        return target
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
    marker_tmp = tmp / ".brokensince-ok"
    marker_tmp.write_text(json.dumps({"packages": packages, "built": time.time()}))
    if target.exists():
        shutil.rmtree(target)
    tmp.rename(target)
    return target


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
    env_dir = build_env(pandas_version, extras)
    run_dir = run_dir or config.cache_dir("runs", "adhoc")
    digest = hashlib.sha256(test_source.encode()).hexdigest()[:12]
    test_file = run_dir / f"test_repro_{digest}.py"
    test_file.write_text(test_source)
    test_file.chmod(0o644)
    name = f"brokensince-run-{uuid.uuid4().hex[:10]}"
    cmd = docker_command(env_dir, test_file, name)
    timeout = config.load()["sandbox"]["timeout_s"]
    start = time.monotonic()
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "rm", "-fv", name], capture_output=True)
        return {"status": "tamat_masa", "exc_type": None, "message": f">{timeout}s", "seconds": timeout,
                "version": pandas_version, "output": ""}
    output = (proc.stdout + proc.stderr)[-4000:]
    result = parse_pytest(proc.returncode, output)
    result.update({"seconds": round(time.monotonic() - start, 2), "version": pandas_version, "output": output})
    return result
