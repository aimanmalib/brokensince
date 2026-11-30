"""Load config/brokensince.toml and resolve paths. Every tunable value lives in that file."""

from __future__ import annotations

import os
import tomllib
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = Path(os.environ.get("BROKENSINCE_CONFIG", ROOT / "config" / "brokensince.toml"))


@lru_cache(maxsize=1)
def load() -> dict:
    with CONFIG_PATH.open("rb") as fh:
        return tomllib.load(fh)


def cache_dir(*parts: str) -> Path:
    base = Path(os.environ.get("BROKENSINCE_CACHE", load()["paths"]["cache"])).expanduser()
    path = base.joinpath(*parts)
    path.mkdir(parents=True, exist_ok=True)
    return path


def state_dir() -> Path:
    path = ROOT / "state"
    path.mkdir(mode=0o700, exist_ok=True)
    return path
