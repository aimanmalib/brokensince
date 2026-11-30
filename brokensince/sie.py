"""Thin wrapper over sie-sdk: picks mode S or L (PRD R5), names models from config, logs every call with usage."""

from __future__ import annotations

import json
import os
import time
from functools import lru_cache
from typing import Any

from sie_sdk import SIEClient
from sie_sdk.types import Item

from . import config


def _read_key() -> str | None:
    path = config.ROOT / "state" / "sie.env"
    if not path.exists():
        return None
    for line in path.read_text().splitlines():
        if line.strip().startswith("SIE_API_KEY="):
            value = line.split("=", 1)[1].strip().strip('"').strip("'")
            return value or None
    return None


def mode() -> str:
    forced = os.environ.get("BROKENSINCE_SIE_MODE")
    if forced in {"S", "L"}:
        return forced
    return "S" if _read_key() else "L"


def models() -> dict[str, str]:
    return dict(config.load()["sie"]["models"][mode()])


@lru_cache(maxsize=1)
def client() -> SIEClient:
    cfg = config.load()["sie"]
    if mode() == "S":
        return SIEClient(cfg["serverless_url"], api_key=_read_key(), timeout_s=cfg["timeout_s"])
    return SIEClient(cfg["local_url"], timeout_s=cfg["timeout_s"])


_LOG_ENV = "BROKENSINCE_SIE_LOG"


def _log(entry: dict) -> None:
    path = os.environ.get(_LOG_ENV) or str(config.cache_dir("logs") / "sie-calls.jsonl")
    with open(path, "a") as fh:
        fh.write(json.dumps(entry) + "\n")


def _usage(result: Any) -> dict | None:
    if isinstance(result, dict):
        u = result.get("usage") or (result.get("request") or {}).get("usage")
        if isinstance(u, dict):
            return u
    if isinstance(result, list) and result and isinstance(result[0], dict):
        total: dict = {}
        for r in result:
            u = r.get("usage") or (r.get("request") or {}).get("usage") if isinstance(r, dict) else None
            for k, v in (u or {}).items():
                if isinstance(v, (int, float)):
                    total[k] = total.get(k, 0) + v
        return total or None
    return None


def _call(task: str, fn, *args, **kwargs) -> Any:
    model = models()[task]
    start = time.monotonic()
    ok = True
    result = None
    try:
        result = fn(model, *args, **kwargs)
        return result
    except Exception:
        ok = False
        raise
    finally:
        _log({"ts": time.time(), "task": task, "model": model, "mode": mode(), "ok": ok,
              "seconds": round(time.monotonic() - start, 3), "usage": _usage(result)})


def extract_schema(text: str, schema: dict, labels: list[str] | None = None) -> dict:
    """Structured record (+ optional entity labels) in one forward pass."""
    kwargs: dict[str, Any] = {"output_schema": schema}
    if labels:
        kwargs["labels"] = labels
    return _call("extract", client().extract, Item(text=text), **kwargs)


def decide(text: str, questions: dict) -> dict:
    """Typed questions (choice / noul / score) answered with probabilities."""
    return _call("decide", client().extract, Item(text=text), output_schema=questions)


def encode(texts: list[str]) -> list:
    """Dense vectors for a batch of texts."""
    results = _call("encode", client().encode, [Item(text=t) for t in texts])
    return [r["dense"] for r in results]


def score(query: str, docs: list[str]) -> list[dict]:
    """Rerank docs against query; returns [{item_id, score, rank}] best first."""
    res = _call("score", client().score, Item(text=query), [Item(text=d, id=f"d{i}") for i, d in enumerate(docs)])
    return res["scores"]
