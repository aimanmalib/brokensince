"""pandas releases from PyPI that ship a CPython wheel for the configured tag, sorted by version."""

from __future__ import annotations

import json
import time
import urllib.request

from packaging.version import InvalidVersion, Version

from . import config

PYPI_URL = "https://pypi.org/pypi/{package}/json"
CACHE_TTL_S = 6 * 3600


def _fetch(package: str) -> dict:
    path = config.cache_dir("pypi") / f"{package}.json"
    if path.exists() and time.time() - path.stat().st_mtime < CACHE_TTL_S:
        return json.loads(path.read_text())
    with urllib.request.urlopen(PYPI_URL.format(package=package), timeout=60) as resp:
        data = json.load(resp)
    path.write_text(json.dumps(data))
    return data


def releases_with_wheel(data: dict, wheel_tag: str, min_version: str) -> list[str]:
    """Return final releases >= min_version that ship a wheel whose filename contains wheel_tag."""
    floor = Version(min_version)
    out: list[Version] = []
    for raw, files in data.get("releases", {}).items():
        try:
            v = Version(raw)
        except InvalidVersion:
            continue
        if v.is_prerelease or v.is_devrelease or v < floor:
            continue
        if any(wheel_tag in f.get("filename", "") and not f.get("yanked") for f in files):
            out.append(v)
    return [str(v) for v in sorted(out)]


def releases() -> list[str]:
    cfg = config.load()["target"]
    return releases_with_wheel(_fetch(cfg["package"]), cfg["wheel_tag"], cfg["min_version"])


def release_dates() -> dict[str, str]:
    """Upload time (ISO, UTC) of the first file of each release, for 'last release before date X'."""
    data = _fetch(config.load()["target"]["package"])
    dates = {}
    for raw, files in data.get("releases", {}).items():
        if files:
            dates[raw] = min(f["upload_time_iso_8601"] for f in files)
    return dates


def last_release_before(iso_date: str) -> str | None:
    dates = release_dates()
    candidates = [v for v in releases() if dates.get(v, "9999") < iso_date]
    return candidates[-1] if candidates else None
