"""Mode L lifecycle (PRD R5): start the self-hosted SIE CPU container only while a run needs it, stop it afterwards.

Every value (image, name, CPUs, memory, URL) comes from config/brokensince.toml. The disk rule is checked here so a long run
cannot start below the stop line.
"""

from __future__ import annotations

import shutil
import subprocess
import time
import urllib.request
from urllib.parse import urlparse

from . import config, sie

DISK_STOP_GB = 22  # PRD R5: below this, mode L stops and the run waits for mode S
SANDBOX_FLOOR_GB = 12  # D11: arm A uses no SIE, only sandbox envs (~50 MB per pandas release); host safety floor


def free_gb(path: str = "/") -> float:
    return shutil.disk_usage(path).free / 1e9


def disk_ok(needs_sie: bool = True) -> tuple[bool, str]:
    gb = free_gb()
    line = DISK_STOP_GB if needs_sie and sie.mode() == "L" else SANDBOX_FLOOR_GB
    return gb >= line, f"{gb:.1f} GB free on / (stop line {line} GB)"


def _cfg() -> dict:
    return config.load()["sie"]


def running() -> bool:
    out = subprocess.run(["docker", "ps", "-q", "--filter", f"name=^{_cfg()['local_container']}$"],
                         capture_output=True, text=True)
    return bool(out.stdout.strip())


def healthy(timeout: float = 3) -> bool:
    try:
        with urllib.request.urlopen(_cfg()["local_url"] + "/healthz", timeout=timeout) as r:
            return r.status == 200
    except Exception:
        return False


def up_command() -> list[str]:
    cfg = _cfg()
    port = urlparse(cfg["local_url"]).port
    hf = config.cache_dir("hf")
    (hf / ".kekal").touch()
    return ["docker", "run", "-d", "--name", cfg["local_container"], "--cpus", cfg["local_cpus"], "--memory", cfg["local_memory"],
            "-p", f"127.0.0.1:{port}:8080", "-e", "SIE_TELEMETRY_DISABLED=1", "-v", f"{hf}:/app/.cache/huggingface",
            cfg["local_image"]]


def up(wait_s: int = 180) -> str:
    if sie.mode() == "S":
        return "mode S: nothing to start"
    if running() and healthy():
        return "already running"
    ok, why = disk_ok()
    if not ok:
        raise RuntimeError(f"R5 disk stop: {why}")
    subprocess.run(["docker", "rm", "-fv", _cfg()["local_container"]], capture_output=True)
    subprocess.run(up_command(), check=True, capture_output=True)
    deadline = time.monotonic() + wait_s
    while time.monotonic() < deadline:
        if healthy():
            return "started"
        time.sleep(2)
    raise RuntimeError("SIE container did not become healthy")


def down() -> str:
    subprocess.run(["docker", "rm", "-fv", _cfg()["local_container"]], capture_output=True)
    return "stopped"
