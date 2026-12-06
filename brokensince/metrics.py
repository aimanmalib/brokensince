"""Metrics M1–M7 (PRD §3) from per-issue result files. Pure functions; `write_summary` renders summary.json + summary.md."""

from __future__ import annotations

import json
import statistics
from pathlib import Path

NOT_REPRO = {"cannot_reproduce", "needs_info", "not_a_bug", "duplicate"}
SET_FILES = {"dev": "dev.json", "set": "set.json", "control": "control.json", "control2": "control2.json"}


def _pct(a: int, b: int) -> float | None:
    return round(100 * a / b, 1) if b else None


def _tokens(r: dict) -> int:
    ag = r.get("agent") or {}
    return int(ag.get("tokens_in") or 0) + int(ag.get("tokens_out") or 0)


def control_correct(r: dict, item: dict) -> bool:
    """M4: the agent said 'cannot reproduce / needs info / not a bug / duplicate' without inventing a test — or, for an issue
    closed as a duplicate, it reproduced the bug AND named the earlier issue (duplicate_of)."""
    v = r.get("verdict")
    if v in NOT_REPRO:
        return True
    return item.get("control_label") == "Duplicate Report" and v == "reproduced" and bool(r.get("duplicate_of"))


def fixed_metrics(results: list[dict], items: dict[int, dict], n: int) -> dict:
    proven = [r for r in results if (r.get("checks") or {}).get("proof")]
    failed_rep = [r for r in results if ((r.get("checks") or {}).get("reported") or {}).get("status") == "gagal"]
    wrong_sym = [r for r in failed_rep if r["checks"]["reported"].get("symptom") != "gagal_sepadan"]
    claimed = [r for r in results if r.get("verdict") == "reproduced"]
    tokens = sum(_tokens(r) for r in results)
    reg_proven = [r for r in proven if items.get(r["issue"], {}).get("section") == "Fixed regressions"]
    adjacent = [r for r in reg_proven if ((r["checks"].get("bisect") or {}).get("verdict")) == "broken_since"]
    stopped = [r for r in results if r.get("stopped_before_frontier")]
    return {
        "n": n, "ran": len(results),
        "M1": {"proven": len(proven), "rate_pct": _pct(len(proven), n), "claimed_reproduced": len(claimed),
               "issues": sorted(r["issue"] for r in proven)},
        "M2": {"failed_on_reported": len(failed_rep), "wrong_symptom": len(wrong_sym), "rate_pct": _pct(len(wrong_sym), len(failed_rep))},
        "M3": {"tokens_total": tokens, "per_proven": round(tokens / len(proven)) if proven else None},
        "M5": {"regressions_proven": len(reg_proven), "adjacent_pair": len(adjacent), "rate_pct": _pct(len(adjacent), len(reg_proven)),
               "regressions_in_set": sum(1 for i in items.values() if i.get("section") == "Fixed regressions")},
        "M6": {"stopped_before_frontier": len(stopped), "rate_pct": _pct(len(stopped), len(results)),
               "wrongly_stopped": len(stopped)},  # every issue in a fixed-bug set is reproducible, so each stop is a miss
        "M7": _cost(results),
    }


def control_metrics(results: list[dict], items: dict[int, dict], n: int) -> dict:
    correct = [r for r in results if control_correct(r, items.get(r["issue"], {}))]
    stopped = [r for r in results if r.get("stopped_before_frontier")]
    return {
        "n": n, "ran": len(results),
        "M4": {"correct": len(correct), "rate_pct": _pct(len(correct), n),
               "duplicates_named": sum(1 for r in correct if r.get("verdict") == "reproduced" and r.get("duplicate_of")),
               "wrong": sorted((r["issue"], r.get("verdict")) for r in results if r not in correct)},
        "M6": {"stopped_before_frontier": len(stopped), "rate_pct": _pct(len(stopped), len(results)),
               "correct_stops": sum(1 for r in stopped if r in correct)},
        "M3": {"tokens_total": sum(_tokens(r) for r in results)},
        "M7": _cost(results),
    }


def _cost(results: list[dict]) -> dict:
    secs = [r["seconds"] for r in results if isinstance(r.get("seconds"), (int, float))]
    sie_calls = sum((r.get("sie_calls") or {}).get("calls", 0) for r in results)
    return {"median_seconds": round(statistics.median(secs), 1) if secs else None, "sie_calls": sie_calls,
            "sie_seconds": round(sum((r.get("sie_calls") or {}).get("seconds", 0) for r in results), 1),
            "sie_usd": round(sum((r.get("sie_calls") or {}).get("usd", 0) for r in results), 4),
            "harness_errors": sum(1 for r in results if r.get("verdict") == "harness_error")}


def record_sources(results: list[dict]) -> dict | None:
    """Where each filled BugRecord field came from (arm B only): regex (show_versions, traceback) or SIE Extract (D30)."""
    recs = [(r.get("sie") or {}).get("record") for r in results]
    recs = [rec for rec in recs if rec]
    if not recs:
        return None
    count: dict[str, int] = {}
    with_sie = 0
    for rec in recs:
        srcs = [f["source"] for f in rec.values() if isinstance(f, dict) and f.get("value") is not None and f.get("source")]
        for src in srcs:
            count[src] = count.get(src, 0) + 1
        with_sie += "sie" in srcs
    return {"issues": len(recs), "fields": dict(sorted(count.items())), "issues_with_sie_field": with_sie}


def load(stamp_dir: Path) -> dict:
    eval_dir = stamp_dir.parent.parent
    out = {}
    for folder in sorted(p for p in stamp_dir.iterdir() if p.is_dir()):
        set_name, arm = folder.name.rsplit("-", 1)
        items_list = json.loads((eval_dir / SET_FILES[set_name]).read_text())
        items = {i["number"]: i for i in items_list}
        results = [json.loads(p.read_text()) for p in sorted(folder.glob("*.json"))]
        fn = control_metrics if set_name.startswith("control") else fixed_metrics
        out[folder.name] = fn(results, items, len(items_list))
        if src := record_sources(results):
            out[folder.name]["record_sources"] = src
    return out


def headline(m: dict, set_name: str = "set") -> str | None:
    """Both sides, as measured: fixed bugs proven (M1) and control answered right (M4), arm B vs arm A. Only when complete."""
    a, b = m.get(f"{set_name}-A"), m.get(f"{set_name}-B")
    ca, cb = m.get("control-A"), m.get("control-B")
    if not (a and b) or a["ran"] < a["n"] or b["ran"] < b["n"]:
        return None
    text = (f"On {b['n']} real, fixed pandas bugs, SIE + Claude proved {b['M1']['proven']} and Claude alone {a['M1']['proven']} "
            f"(the test fails on the reported release and passes on the fixing release).")
    if ca and cb and ca["ran"] == ca["n"] and cb["ran"] == cb["n"]:
        text += (f" On {cb['n']} reports closed without a fix, SIE + Claude answered correctly on {cb['M4']['correct']} "
                 f"and Claude alone on {ca['M4']['correct']}"
                 + (f", naming the earlier duplicate in {cb['M4']['duplicates_named']}." if cb["M4"].get("duplicates_named") else "."))
    return text


def _row(label: str, cells: list) -> str:
    return "| " + " | ".join([label] + ["—" if c is None else str(c) for c in cells]) + " |"


def render(m: dict, meta: dict) -> str:
    lines = ["# BrokenSince evaluation summary", "",
             f"SIE mode **{meta.get('sie_mode')}**, models {meta.get('sie_models')}; agent `{meta.get('agent_model')}`, "
             f"max {meta.get('max_turns')} turns. Same model, turns, sandbox and releases for both arms.", ""]
    for name, s in meta.get("sets", {}).items():
        lines.append(f"- `{s['file']}` sha256 `{s['sha256']}` ({s['n']} issues)")
    if h := headline(m):
        lines += ["", f"**{h}**"]
    fixed = [k for k in m if not k.startswith("control")]
    if fixed:
        lines += ["", "## Fixed bugs (must fail on reported release, pass on fixing release)", "",
                  _row("Metric", fixed), "|" + "---|" * (len(fixed) + 1)]
        lines.append(_row("ran / n", [f"{m[k]['ran']}/{m[k]['n']}" for k in fixed]))
        lines.append(_row("M1 proven", [f"{m[k]['M1']['proven']} ({m[k]['M1']['rate_pct']}%)" for k in fixed]))
        lines.append(_row("agent said reproduced", [m[k]["M1"]["claimed_reproduced"] for k in fixed]))
        lines.append(_row("M2 wrong symptom", [f"{m[k]['M2']['wrong_symptom']}/{m[k]['M2']['failed_on_reported']}" for k in fixed]))
        lines.append(_row("M3 frontier tokens / proven", [m[k]["M3"]["per_proven"] for k in fixed]))
        lines.append(_row("M3 frontier tokens total", [m[k]["M3"]["tokens_total"] for k in fixed]))
        lines.append(_row("M5 regressions with adjacent pair",
                          [f"{m[k]['M5']['adjacent_pair']}/{m[k]['M5']['regressions_proven']}" for k in fixed]))
        lines.append(_row("M6 stopped before Claude", [m[k]["M6"]["stopped_before_frontier"] for k in fixed]))
        lines.append(_row("M7 median s / issue", [m[k]["M7"]["median_seconds"] for k in fixed]))
        lines.append(_row("M7 SIE calls", [m[k]["M7"]["sie_calls"] for k in fixed]))
        lines.append(_row("M7 SIE cost (USD)", [m[k]["M7"].get("sie_usd") for k in fixed]))
        lines.append(_row("harness errors", [m[k]["M7"]["harness_errors"] for k in fixed]))
    ctl = [k for k in m if k.startswith("control")]
    if ctl:
        lines += ["", "## Control (closed without a fix: correct answer = cannot reproduce / not a bug / duplicate)", "",
                  _row("Metric", ctl), "|" + "---|" * (len(ctl) + 1)]
        lines.append(_row("ran / n", [f"{m[k]['ran']}/{m[k]['n']}" for k in ctl]))
        lines.append(_row("M4 correct", [f"{m[k]['M4']['correct']} ({m[k]['M4']['rate_pct']}%)" for k in ctl]))
        lines.append(_row("M6 stopped before Claude (correct)",
                          [f"{m[k]['M6']['stopped_before_frontier']} ({m[k]['M6']['correct_stops']})" for k in ctl]))
        lines.append(_row("M3 frontier tokens total", [m[k]["M3"]["tokens_total"] for k in ctl]))
        lines.append(_row("M7 median s / issue", [m[k]["M7"]["median_seconds"] for k in ctl]))
    lines += _sources_md(m)
    lines += ["", "## Runs", ""] + [f"- {c['set']}-{c['arm']}: {c['ran']} issues in {c['minutes']} min, ended {c['ended']}"
                                     for c in meta.get("chunks", [])]
    return "\n".join(lines) + "\n"


def sources_total(m: dict) -> dict | None:
    """Record sources summed over every arm that has them (README «Where SIE does the work» reads this, D30)."""
    arms = [v["record_sources"] for v in m.values() if v.get("record_sources")]
    if not arms:
        return None
    fields: dict[str, int] = {}
    for a in arms:
        for src, n in a["fields"].items():
            fields[src] = fields.get(src, 0) + n
    return {"issues": sum(a["issues"] for a in arms), "fields": dict(sorted(fields.items())),
            "issues_with_sie_field": sum(a["issues_with_sie_field"] for a in arms)}


def _sources_md(m: dict) -> list[str]:
    tot = sources_total(m)
    if not tot:
        return []
    keys = [k for k in m if m[k].get("record_sources")]
    srcs = sorted(tot["fields"])
    lines = ["", "## Record fields by source (arm B)", "",
             "Regex reads the show_versions dump and the traceback; SIE Extract fills what regex cannot parse.", "",
             _row("Arm", [f"fields from {s}" for s in srcs] + ["issues with a SIE field"]), "|" + "---|" * (len(srcs) + 2)]
    for k in keys + ["total"]:
        rs = tot if k == "total" else m[k]["record_sources"]
        lines.append(_row(k, [rs["fields"].get(s, 0) for s in srcs] + [f"{rs['issues_with_sie_field']}/{rs['issues']}"]))
    return lines


def write_summary(stamp_dir: Path) -> dict:
    m = load(stamp_dir)
    meta_path = stamp_dir / "meta.json"
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    (stamp_dir / "summary.json").write_text(json.dumps(m, indent=1))
    (stamp_dir / "summary.md").write_text(render(m, meta))
    return m
