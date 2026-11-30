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
        "reported pandas version": {"type": "string", "description": "pandas version the reporter ran, like 2.3.3 or 3.0.0"},
        "error type": {"type": "string", "description": "Python exception class raised, like ValueError or TypeError"},
        "error message": {"type": "string", "description": "the text after the exception class in the traceback"},
        "expected behavior": {"type": "string", "description": "what the reporter says should happen"},
        "actual behavior": {"type": "string", "description": "what happens instead"},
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


def sie_record(title: str, body: str) -> tuple[BugRecord, dict]:
    """Regex record first (show_versions lines are exact), then SIE Extract fills or overrides the prose fields."""
    rec = record.regex_record(body)
    text = clean_text(title, body)
    res = sie.extract_schema(text, EXTRACT_SCHEMA, labels=EXTRACT_LABELS)
    data = res.get("data") or {}
    ents = res.get("entities") or []
    if not ents and not sie.options()["extract_labels"]:  # gliner2: schema and labels are separate passes
        ents = (sie.extract_entities(text, EXTRACT_LABELS).get("entities") or [])
    min_conf = config.load()["thresholds"]["field_min_confidence"]

    def conf_for(value: str) -> float:
        hits = [e["score"] for e in ents if e.get("text") and (e["text"] in value or value in e["text"])]
        return round(max(hits), 3) if hits else 0.5

    for key, attr in _FIELD_MAP.items():
        value = data.get(key)
        if not value or not isinstance(value, str):
            continue
        current = getattr(rec, attr)
        if current is not None and current.source == "regex" and current.confidence >= 1.0:
            continue  # an exact show_versions line beats any model
        conf = conf_for(value)
        if attr == "error_type":
            value = value.split(":")[0].strip().split(".")[-1]
            if not re.fullmatch(r"[A-Z]\w*(Error|Exception|Warning)", value):
                continue
        if conf >= min_conf:
            setattr(rec, attr, Field(value[:400], "sie", conf))
    apis = sorted({e["text"].split(".")[-1].strip("`()") for e in ents
                   if e.get("label") == "pandas function or method" and e.get("score", 0) >= min_conf
                   and not e["text"].strip("`").startswith("_")})
    rec.api_names = sorted(set(rec.api_names) | {a for a in apis if re.fullmatch(r"[A-Za-z_]\w*", a)})
    meta = {"model": res.get("model"), "usage": (res.get("request") or {}).get("usage"),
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
    if rep.get("answer") != "self_contained" and p_self < config.load()["thresholds"]["reproducible_min"]:
        return False, f"SIE Decide: example looks '{rep.get('answer')}' (self_contained p={p_self:.2f}); ask for what is missing"
    return True, "go"
