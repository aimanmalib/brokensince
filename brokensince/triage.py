"""SIE work before any frontier call: typed BugRecord (Extract) and the go / no-go decision (Decide). PRD R3."""

from __future__ import annotations

import re

from . import config, record, sie
from .record import BugRecord, Field

_TEMPLATE_NOISE = re.compile(r"### Pandas version checks.*?(?=###)", re.S)
_DETAILS = re.compile(r"### Installed Versions.*", re.S)
_TRACE_FRAMES = re.compile(r"^\s*(File \".*|\^+|~+)\s*$", re.M)

EXTRACT_SCHEMA = {
    "type": "object",
    "properties": {
        "reported pandas version": {"type": "string"},
        "error type": {"type": "string"},
        "error message": {"type": "string"},
        "expected behavior": {"type": "string"},
        "actual behavior": {"type": "string"},
    },
}
EXTRACT_LABELS = ["pandas function or method", "exception name"]
_FIELD_MAP = {"reported pandas version": "reported_version", "error type": "error_type", "error message": "error_message",
              "expected behavior": "expected", "actual behavior": "actual"}

DECIDE_QUESTIONS = {
    "kind": {"type": "choice", "instructions": "What kind of GitHub issue is this?", "criteria": {
        "bug": "pandas gives a wrong result, raises an unexpected error or crashes",
        "enhancement": "asks for a new feature or a behaviour change",
        "usage_question": "asks how to do something or misunderstands documented behaviour",
        "docs": "about documentation only",
        "performance": "about speed or memory only"}},
    "reproducible_here": {"type": "choice", "instructions": "What does the example need to run?", "criteria": {
        "self_contained": "only pandas/numpy code with inline data",
        "needs_file": "a data file the reporter has and we do not",
        "needs_network": "internet access, a database or a cloud service",
        "platform_specific": "only fails on Windows, macOS or unusual hardware",
        "needs_gui": "plotting, clipboard or an interactive display"}},
    "is_regression": {"type": "noul", "instructions": "Does the report say this worked in an earlier pandas version?"},
}


def clean_text(title: str, body: str, limit: int = 2500) -> str:
    """Title + the human part of the issue: no checkbox template, no show_versions dump, no traceback frame lines."""
    text = _DETAILS.sub("", _TEMPLATE_NOISE.sub("", body or ""))
    text = _TRACE_FRAMES.sub("", text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return f"{title}\n\n{text}"[:limit]


def _failed(res) -> str | None:
    """Why an SIE call gave no result, or None. Extract reports INPUT_TOO_LONG in the response body, not as an exception (D18)."""
    if not isinstance(res, dict):
        return "no result"
    err = res.get("error")
    if not err:
        return None
    return f"{err.get('code')}: {err.get('message')}" if isinstance(err, dict) else str(err)


def split_items(text: str, size: int, max_items: int) -> list[str]:
    """Items of at most `size` chars cut at paragraph / code-block boundaries (then lines, then a hard cut); first `max_items` kept."""
    pieces: list[tuple[str, str]] = []  # (text, separator before it)
    for para in re.split(r"\n[ \t]*\n", text):
        if not para.strip():
            continue
        if len(para) <= size:
            pieces.append((para.strip("\n"), "\n\n"))
            continue
        sep = "\n\n"
        for line in para.splitlines():
            while len(line) > size:
                pieces.append((line[:size], sep))
                line, sep = line[size:], ""
            if line.strip():
                pieces.append((line, sep))
            sep = "\n"
    items: list[str] = []
    cur = ""
    for piece, sep in pieces:
        if cur and len(cur) + len(sep) + len(piece) > size:
            items.append(cur)
            cur = piece
        else:
            cur = f"{cur}{sep}{piece}" if cur else piece
    if cur:
        items.append(cur)
    return items[:max_items]


def _extract(call, text: str) -> tuple[list[dict], dict]:
    """The whole text first; if SIE rejects it, one call per item from split_items. Returns (results that worked, info).

    Raises RuntimeError with the last reason when nothing worked."""
    try:
        res = call(text)
        err = _failed(res)
    except Exception as exc:
        res, err = None, f"{type(exc).__name__}: {exc}"
    if err is None:
        return [res], {"chars": len(text), "items": 1}
    opts = config.load()["sie"]
    size = int(opts["extract_chunk_chars"])
    if len(text) <= size:
        raise RuntimeError(err)
    items = split_items(text, size, int(opts["extract_max_chunks"]))
    ok, errors = [], [err]
    for item in items:
        try:
            out = call(item)
            e = _failed(out)
        except Exception as exc:
            out, e = None, f"{type(exc).__name__}: {exc}"
        if e is None:
            ok.append(out)
        else:
            errors.append(e)
    if not ok:
        raise RuntimeError(errors[-1])
    return ok, {"chars": sum(len(i) for i in items), "items": len(items), "items_ok": len(ok), "whole_text_error": err[:200]}


def _usage(results: list[dict]) -> dict | None:
    total: dict = {}
    for r in results:
        for k, v in ((r.get("request") or {}).get("usage") or {}).items():
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                total[k] = total.get(k, 0) + v
    return total or None


def sie_record(title: str, body: str) -> tuple[BugRecord, dict]:
    """Regex record first (show_versions lines are exact), then SIE Extract fills or overrides the prose fields."""
    rec = record.regex_record(body)
    text = clean_text(title, body)
    used: dict = {}
    results: list[dict] = []
    error = None
    try:
        results, used["schema"] = _extract(lambda t: sie.extract_schema(t, EXTRACT_SCHEMA, labels=EXTRACT_LABELS), text)
    except Exception as exc:  # one failed SIE call must not end the issue; the regex record and entity pass still stand
        error = f"{type(exc).__name__}: {exc}"[:200]
    ents = [e for r in results for e in (r.get("entities") or [])]
    if not ents and not sie.options()["extract_labels"]:  # gliner2: schema and labels are separate passes
        try:
            outs, used["labels"] = _extract(lambda t: sie.extract_entities(t, EXTRACT_LABELS), text)
            ents = [e for r in outs for e in (r.get("entities") or [])]
            results = results + outs
        except Exception as exc:
            error = error or f"entities {type(exc).__name__}: {exc}"[:200]
    min_conf = config.load()["thresholds"]["field_min_confidence"]

    def conf_for(value: str) -> float:
        hits = [e["score"] for e in ents if e.get("text") and (e["text"] in value or value in e["text"])]
        return round(max(hits), 3) if hits else 0.5

    for key, attr in _FIELD_MAP.items():
        values = [v for r in results for v in [(r.get("data") or {}).get(key)] if v and isinstance(v, str)]
        if not values:
            continue
        current = getattr(rec, attr)
        if current is not None and current.source == "regex" and current.confidence >= 1.0:
            continue  # an exact show_versions line beats any model
        if attr == "error_type":
            values = [v.split(":")[0].strip().split(".")[-1] for v in values]
            values = [v for v in values if re.fullmatch(r"[A-Z]\w*(Error|Exception|Warning)", v)]
            if not values:
                continue
        value = max(values, key=conf_for)  # highest confidence; the earliest item wins a tie
        conf = conf_for(value)
        if conf >= min_conf:
            setattr(rec, attr, Field(value[:400], "sie", conf))
    apis = sorted({e["text"].split(".")[-1].strip("`()") for e in ents
                   if e.get("label") == "pandas function or method" and e.get("score", 0) >= min_conf
                   and not e["text"].strip("`").startswith("_")})
    rec.api_names = sorted(set(rec.api_names) | {a for a in apis if re.fullmatch(r"[A-Za-z_]\w*", a)})
    model = next((r.get("model") for r in results if r.get("model")), None) or sie.models()["extract"]
    meta = {"model": model, "error": error, "chars_used": used, "chars_total": len(text), "usage": _usage(results),
            "entities": [{"text": e["text"], "label": e["label"], "score": round(e["score"], 3)} for e in ents[:40]]}
    return rec, meta


def decide(title: str, body: str) -> dict:
    """kind / reproducible_here / is_regression with probabilities."""
    res = sie.decide(clean_text(title, body, 1800), DECIDE_QUESTIONS)
    out = {}
    for key, ans in (res.get("data") or {}).items():
        if ans.get("type") == "choice":
            out[key] = {"answer": ans.get("choice"), "probabilities": {k: round(v, 3) for k, v in ans.get("probabilities", {}).items()}}
        else:
            out[key] = {"answer": bool(ans.get("answer")), "p_yes": round(float(ans.get("noul", 0.0)), 3)}
    out["usage"] = (res.get("request") or {}).get("usage")
    return out


def gate(decision: dict, rec: BugRecord) -> tuple[bool, str]:
    """Go / no-go before the frontier model is called (M6)."""
    if not rec.snippets:
        return False, "no runnable code block in the report; ask the reporter for a minimal example"
    kind = decision.get("kind", {}).get("answer")
    if kind in {"enhancement", "docs", "performance"}:
        return False, f"SIE Decide classifies this as '{kind}', not a reproducible bug"
    rep = decision.get("reproducible_here", {})
    p_self = rep.get("probabilities", {}).get("self_contained", 1.0)
    if rep.get("answer") != "self_contained" and p_self < sie.options()["reproducible_min"]:
        return False, f"SIE Decide: example looks '{rep.get('answer')}' (self_contained p={p_self:.2f}); ask for what is missing"
    return True, "go"
