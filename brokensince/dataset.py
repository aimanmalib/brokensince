"""Build the eval / dev / control sets from pandas whatsnew + GitHub issues (PRD §8). Every exclusion keeps its reason."""

from __future__ import annotations

import ast
import json
import random
import re
import sys
from pathlib import Path

from packaging.version import InvalidVersion, Version

from . import config, issues, record, versions, whatsnew

SEED = 20261130
EVAL_N, EVAL_MIN_REGRESSIONS, DEV_N, CONTROL_N = 40, 10, 15, 20
CONTROL_LABELS = ["Usage Question", "Closing Candidate", "Needs Info", "Duplicate Report"]
PLATFORM_LABELS = {"Windows", "OS X", "macOS", "32bit", "ARM"}

EXCLUDE_PATTERNS = [
    ("network", re.compile(r"https?://|s3://|gs://|requests\.|urllib", re.I)),
    ("clipboard", re.compile(r"clipboard", re.I)),
    ("gui_plot", re.compile(r"\.plot\b|matplotlib|plt\.|\.hist\(|\.boxplot\(|\.style\b|Styler", re.I)),
    ("excel_sql", re.compile(r"excel|read_sql|to_sql|sqlalchemy|sqlite3|openpyxl|xlsxwriter|odf", re.I)),
    ("hdf5", re.compile(r"HDFStore|read_hdf|to_hdf|import tables", re.I)),
]
_READ_LITERAL = re.compile(r"read_\w+\(\s*[rbf]?[\"']([^\"']+)[\"']")


def _top_imports(code: str) -> set[str]:
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return {m.split(".")[0] for m in re.findall(r"^\s*(?:import|from)\s+([\w.]+)", code, re.M)}
    mods = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            mods |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            mods.add(node.module.split(".")[0])
    return mods


def exclusion(code: str, labels: list[str]) -> str | None:
    """Reason this issue cannot run in the sandbox, or None."""
    if PLATFORM_LABELS & set(labels):
        return "platform_specific"
    for reason, pat in EXCLUDE_PATTERNS:
        if pat.search(code):
            return reason
    written = set(re.findall(r"to_\w+\(\s*[rbf]?[\"']([^\"']+)[\"']", code))
    if any(path not in written for path in _READ_LITERAL.findall(code)):
        return "needs_file"
    allowed = {p.replace("-", "_") for p in config.load()["sandbox"]["allowed_packages"]} | {"dateutil"}
    extra = _top_imports(code) - set(sys.stdlib_module_names) - allowed
    if extra:
        return "needs_package:" + ",".join(sorted(extra))
    return None


def resolve_version(raw: str | None, created_at: str, rels: list[str]) -> tuple[str | None, str]:
    """Reported version → (release with wheel, how). Dev/local builds and missing versions → last release before created_at."""
    if raw:
        try:
            v = Version(raw.split("+")[0].replace(".final.0", ""))
            if not (v.is_devrelease or v.is_prerelease or v.local) and str(v) in rels:
                return str(v), "reported"
            if not (v.is_devrelease or v.is_prerelease) and str(v) not in rels:
                return None, f"no_wheel:{v}"
        except InvalidVersion:
            pass
    inferred = versions.last_release_before(created_at)
    return inferred, "inferred"


def first_release_at_or_after(ver: str, rels: list[str]) -> str | None:
    target = Version(ver)
    for r in rels:
        if Version(r) >= target:
            return r
    return None


def build_candidates(whatsnew_dir: Path) -> list[dict]:
    rels = versions.releases()
    fixed = whatsnew.parse_dir(whatsnew_dir, "3.0.1")
    fetched = issues.fetch_many(sorted(fixed))
    out = []
    for num in sorted(fixed):
        raw = fetched[num]
        row = {"number": num, "section": fixed[num]["section"], "fixed_in_whatsnew": fixed[num]["fixed_in"]}
        if isinstance(raw, Exception):
            out.append({**row, "status": "excluded", "reason": f"fetch_error:{raw}"})
            continue
        pub = issues.public_view(raw)
        row.update({"url": pub["url"], "title": pub["title"], "created_at": pub["created_at"], "labels": pub["labels"],
                    "body_chars": len(pub["body"])})
        if pub["is_pull_request"]:
            out.append({**row, "status": "excluded", "reason": "pull_request"})
            continue
        if "Bug" not in pub["labels"] and "Regression" not in pub["labels"]:
            out.append({**row, "status": "excluded", "reason": "not_labelled_bug"})
            continue
        rec = record.regex_record(pub["body"])
        if not rec.snippets:
            out.append({**row, "status": "excluded", "reason": "no_code_block"})
            continue
        reported, how = resolve_version(rec.value("reported_version"), pub["created_at"], rels)
        fixed_in = first_release_at_or_after(fixed[num]["fixed_in"], rels)
        row.update({"reported_version": reported, "reported_how": how, "fixed_in": fixed_in,
                    "pyarrow": bool(re.search(r"pyarrow|\[pyarrow\]|ArrowDtype", "\n".join(rec.snippets)))})
        if reported is None or fixed_in is None:
            out.append({**row, "status": "excluded", "reason": f"version:{how}"})
            continue
        if Version(reported) >= Version(fixed_in):
            out.append({**row, "status": "excluded", "reason": "reported_not_before_fix"})
            continue
        why = exclusion("\n".join(rec.snippets), pub["labels"])
        if why:
            out.append({**row, "status": "excluded", "reason": why})
            continue
        out.append({**row, "status": "eligible", "reason": ""})
    return out


def sample(candidates: list[dict]) -> tuple[list[dict], list[dict]]:
    """Seeded draw: eval gets up to EVAL_MIN_REGRESSIONS regressions first, then a shuffled mix; dev = next DEV_N."""
    rng = random.Random(SEED)
    ok = [c for c in candidates if c["status"] == "eligible"]
    regs = [c for c in ok if c["section"] == "Fixed regressions"]
    rest = [c for c in ok if c["section"] != "Fixed regressions"]
    rng.shuffle(regs)
    rng.shuffle(rest)
    eval_set = regs[:EVAL_MIN_REGRESSIONS]
    pool = regs[EVAL_MIN_REGRESSIONS:] + rest
    rng.shuffle(pool)
    k = max(0, EVAL_N - len(eval_set))
    eval_set += pool[:k]
    dev = pool[k:k + DEV_N]
    return sorted(eval_set, key=lambda c: c["number"]), sorted(dev, key=lambda c: c["number"])


def build_control_pool(fixed_numbers: set[int]) -> list[dict]:
    """Every closed-without-fix issue with code under CONTROL_LABELS (sorted by number); build_control samples from it."""
    seen: dict[int, dict] = {}
    for label in CONTROL_LABELS:
        q = f'repo:pandas-dev/pandas is:issue is:closed created:>=2026-01-01 label:"{label}"'
        res = issues.search(q)
        for item in res:
            n = item["number"]
            if n in fixed_numbers or n in seen:
                continue
            pub = issues.public_view(issues.fetch(n))
            rec = record.regex_record(pub["body"])
            seen[n] = {"number": n, "url": pub["url"], "title": pub["title"], "created_at": pub["created_at"],
                       "labels": pub["labels"], "control_label": label, "has_code": bool(rec.snippets),
                       "body_chars": len(pub["body"]), "expected": "not_reproducible_or_not_a_bug_or_duplicate"}
    return sorted((r for r in seen.values() if r["has_code"]), key=lambda r: r["number"])


def build_control(fixed_numbers: set[int]) -> list[dict]:
    rows = build_control_pool(fixed_numbers)
    rng = random.Random(SEED)
    rng.shuffle(rows)
    return sorted(rows[:CONTROL_N], key=lambda r: r["number"])


def write_all(out_dir: Path, whatsnew_dir: Path) -> dict:
    cands = build_candidates(whatsnew_dir)
    eval_set, dev = sample(cands)
    control = build_control({c["number"] for c in cands})
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, data in (("candidates", cands), ("set", eval_set), ("dev", dev), ("control", control)):
        (out_dir / f"{name}.json").write_text(json.dumps(data, indent=1) + "\n")
    return {"candidates": len(cands), "eligible": sum(c["status"] == "eligible" for c in cands),
            "eval": len(eval_set), "eval_regressions": sum(c["section"] == "Fixed regressions" for c in eval_set),
            "dev": len(dev), "control": len(control)}
