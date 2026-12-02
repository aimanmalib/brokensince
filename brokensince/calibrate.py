"""Gate calibration on a SEPARATE set (D16): eligible fixed bugs never used in set/dev/control, plus closed-without-fix issues
outside the frozen control set. Only SIE Decide runs here (no Claude), so the gate threshold for the Decide model actually in
use (D12) is chosen without looking at the evaluation set.

    uv run brokensince calibrate build    → eval/calibration.json (seeded sample, frozen like the other sets)
    uv run brokensince calibrate run      → eval/results/calibration/decisions.json (one SIE Decide per issue)
    uv run brokensince calibrate report   → stops per rule and threshold
"""

from __future__ import annotations

import json
import random

from . import config, dataset, issues, record, triage

N_FIXED, N_CLOSED = 60, 30


def _path():
    return config.ROOT / "eval" / "calibration.json"


def _out():
    p = config.ROOT / "eval" / "results" / "calibration"
    p.mkdir(parents=True, exist_ok=True)
    return p / "decisions.json"


def build() -> dict:
    ev = config.ROOT / "eval"
    used = {i["number"] for n in ("set", "dev", "control") for i in json.loads((ev / f"{n}.json").read_text())}
    cands = json.loads((ev / "candidates.json").read_text())
    fixed = sorted(c["number"] for c in cands if c.get("status") == "eligible" and c["number"] not in used)
    closed = [r["number"] for r in dataset.build_control_pool({c["number"] for c in cands}) if r["number"] not in used]
    rng = random.Random(dataset.SEED + 1)
    rng.shuffle(fixed)
    rng.shuffle(closed)
    data = {"seed": dataset.SEED + 1, "rule": "eligible fixed bugs and closed-without-fix issues with code, none in set/dev/control",
            "fixed": sorted(fixed[:N_FIXED]), "closed": sorted(closed[:N_CLOSED])}
    _path().write_text(json.dumps(data, indent=1) + "\n")
    return {"fixed": len(data["fixed"]), "closed": len(data["closed"])}


def run() -> dict:
    data = json.loads(_path().read_text())
    out = json.loads(_out().read_text()) if _out().exists() else {}
    for kind in ("fixed", "closed"):
        for n in data[kind]:
            if str(n) in out:
                continue
            pub = issues.public_view(issues.fetch(n))
            rec = record.regex_record(pub["body"])
            try:
                d = triage.decide(pub["title"], pub["body"])
            except Exception as exc:
                d = {"error": f"{type(exc).__name__}: {exc}"[:200]}
            out[str(n)] = {"kind": kind, "decision": d, "has_snippet": bool(rec.snippets)}
            _out().write_text(json.dumps(out, indent=1))
    return {"decided": len(out)}


def stops(d: dict, p_self_min: float, kinds_stop: set[str], kind_p_min: float) -> bool:
    """The gate's SIE part, parameterised: stop when the example looks not self-contained (self_contained p below p_self_min and
    another class on top), or when a non-bug kind wins with probability >= kind_p_min."""
    kind = d.get("kind", {})
    if kind.get("answer") in kinds_stop and max(kind.get("probabilities", {}).values() or [0]) >= kind_p_min:
        return True
    rep = d.get("reproducible_here", {})
    p_self = rep.get("probabilities", {}).get("self_contained", 1.0)
    return rep.get("answer") != "self_contained" and p_self < p_self_min


def report() -> list[dict]:
    out = json.loads(_out().read_text())
    rows = []
    for p_self_min in (0.5, 0.4, 0.3, 0.25, 0.2, 0.15, 0.1, 0.0):
        for kind_p_min in (0.0, 0.5, 0.6, 0.7, 0.8, 1.01):
            st = {k: 0 for k in ("fixed", "closed")}
            n = {k: 0 for k in ("fixed", "closed")}
            for r in out.values():
                if "error" in r["decision"]:
                    continue
                n[r["kind"]] += 1
                st[r["kind"]] += stops(r["decision"], p_self_min, {"enhancement", "docs", "performance"}, kind_p_min)
            rows.append({"p_self_min": p_self_min, "kind_p_min": kind_p_min, "fixed_stopped": st["fixed"], "fixed_n": n["fixed"],
                         "closed_stopped": st["closed"], "closed_n": n["closed"]})
    return rows
