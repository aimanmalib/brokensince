"""`brokensince approve <issue>`: a human gate that really changes something, and never talks to GitHub (JC10, D34).

It shows the evidence block of a proven result and the pandas test file SIE Score ranked closest to the issue, then asks the
person to type the confirm word (config [approve]). Only then is the committed failing test written into that file as ONE
commit on a LOCAL branch `brokensince/<issue>` in a partial pandas clone under the cache. Anything else, or end of input,
writes nothing. Every decision is one json line (approved / denied, reason).

Network use is a read: the clone is a shallow, blob-filtered GET of pandas. The clone's push address is set to an invalid
value, and this module has no code path that sends anything upstream; post_comment stays a dry run (tools.py).

Every git call goes through `_git`, which drops GIT_* variables (a hook's GIT_DIR would otherwise point at the wrong repo).
"""

from __future__ import annotations

import ast
import datetime
import hashlib
import json
import os
import subprocess
from collections.abc import Callable
from pathlib import Path

from packaging.version import Version

from . import config, evidence, guard, report

Ask = Callable[[str], str]


def _cfg() -> dict:
    return config.load()["approve"]


def _git(args: list[str], cwd: Path | None = None, check: bool = True) -> subprocess.CompletedProcess:
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    return subprocess.run(["git", *args], cwd=cwd, env=env, check=check, capture_output=True, text=True, timeout=900)


def _short(path: Path) -> str:
    """Path for screens and logs without the home folder."""
    home = Path.home()
    return "~/" + path.relative_to(home).as_posix() if path.is_relative_to(home) else path.as_posix()


def _states(r: dict) -> dict[str, str]:
    """Release states from the result itself (no PyPI call): every release the harness ran, oldest first."""
    c = r.get("checks") or {}
    seen = set((c.get("bisect") or {}).get("runs") or {})
    seen |= {x["version"] for x in (c.get("reported"), c.get("fixed")) if x and x.get("version")}
    return report.release_states(r, sorted(seen, key=Version))


def plan(result_path: Path) -> dict:
    """What would be written, or {'refused': reason}. Only a proven result whose test the static guard allows."""
    r = json.loads(result_path.read_text())
    if not (r.get("checks") or {}).get("proof") or not r.get("test_code"):
        return {"issue": r.get("issue"), "refused": f"not proven (verdict: {r.get('verdict')})"}
    if not guard.check(r["test_code"], use_sie=False, threshold=1.0)["allowed"]:
        return {"issue": r["issue"], "refused": "the static guard blocks this test"}
    tests = (r.get("sie") or {}).get("similar_tests") or []
    if not tests:
        return {"issue": r["issue"], "refused": "SIE Score found no existing pandas test to put it next to"}
    top = tests[0]
    rep = r["checks"].get("reported") or {}
    rel = result_path.relative_to(config.ROOT) if result_path.is_relative_to(config.ROOT) else result_path
    return {"issue": r["issue"], "title": r.get("title", ""), "result": rel.as_posix(), "test_code": r["test_code"],
            "test_sha256": hashlib.sha256(r["test_code"].encode()).hexdigest(), "target_file": top["file"],
            "target_test": top["name"], "sie_score": top["score"], "fails_on": rep.get("version"),
            "exc_type": rep.get("exc_type"), "block": evidence.block(r, _states(r))}


def merge(target_src: str, test_code: str, issue: int, fails_on: str | None, exc: str | None) -> str:
    """target_src with the test appended: its missing top-level imports go after the file's last import; a test name the
    file already defines gets a `_gh<issue>` suffix."""
    new, old = ast.parse(test_code), ast.parse(target_src)
    have_imports = {ast.unparse(n) for n in old.body if isinstance(n, (ast.Import, ast.ImportFrom))}
    have_names = {n.name for n in old.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))}
    add_imports, body = [], []
    for node in new.body:
        seg = ast.get_source_segment(test_code, node) or ast.unparse(node)
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            if ast.unparse(node) not in have_imports:
                add_imports.append(seg)
            continue
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in have_names:
            seg = seg.replace(f"def {node.name}(", f"def {node.name}_gh{issue}(", 1)
        body.append(seg)
    lines = target_src.rstrip("\n").split("\n")
    last_import = max((n.end_lineno for n in old.body if isinstance(n, (ast.Import, ast.ImportFrom))), default=0)
    if add_imports:
        lines[last_import:last_import] = add_imports
    why = f"fails on pandas {fails_on}" + (f" with {exc}" if exc else "") if fails_on else "failing test"
    lines += ["", "", f"# GH {issue}: {why}; drafted by BrokenSince, approved by a person"] + "\n\n\n".join(body).split("\n")
    return "\n".join(lines) + "\n"


def clone(remote: str | None = None) -> Path:
    """Partial, shallow clone of pandas at [approve] ref (GET only). Its push address is made invalid on purpose."""
    cfg = _cfg()
    root = config.cache_dir() / cfg["clone_dir"]
    if not (root / ".git").exists():
        _git(["clone", "-q", "--depth", "1", "--branch", cfg["ref"], "--filter=blob:none", "--sparse",
              remote or cfg["remote"], str(root)])
        _git(["remote", "set-url", "--push", "origin", "no-upstream-writes-from-brokensince"], cwd=root)
    return root


def write_commit(root: Path, p: dict) -> dict:
    """One commit on the local branch. Returns {'commit', 'branch', 'patch'} or {'error'}; the clone is left on [approve] ref."""
    cfg = _cfg()
    branch = f"{cfg['branch_prefix']}{p['issue']}"
    if _git(["rev-parse", "--verify", "--quiet", f"refs/heads/{branch}"], cwd=root, check=False).returncode == 0:
        return {"branch": branch, "error": "the local branch already exists; nothing new written"}
    _git(["sparse-checkout", "add", str(Path(p["target_file"]).parent)], cwd=root)
    _git(["checkout", "-q", cfg["ref"]], cwd=root)
    path = root / p["target_file"]
    if not path.exists():
        return {"branch": branch, "error": f"{p['target_file']} is not in pandas {cfg['ref']}"}
    _git(["checkout", "-q", "-b", branch], cwd=root)
    try:
        path.write_text(merge(path.read_text(), p["test_code"], p["issue"], p["fails_on"], p["exc_type"]))
        _git(["add", "--", p["target_file"]], cwd=root)
        msg = (f"TST: add failing test for GH#{p['issue']}\n\nDrafted by BrokenSince from a proven result "
               f"({p['result']}, test sha256 {p['test_sha256'][:12]}); approved by a person. Local branch only.")
        _git(["-c", f"user.name={cfg['author_name']}", "-c", f"user.email={cfg['author_email']}", "commit", "-q", "-m", msg],
             cwd=root)
        sha = _git(["rev-parse", "HEAD"], cwd=root).stdout.strip()
        patch = _git(["format-patch", "-1", "--stdout", "HEAD"], cwd=root).stdout
    finally:
        _git(["checkout", "-q", cfg["ref"]], cwd=root)
    return {"branch": branch, "commit": sha, "patch": patch}


def approve(result_path: Path, out: Path, ask: Ask = input, say: Callable[[str], None] = print,
            remote: str | None = None) -> dict:
    """Show, ask, decide. Appends one json line to out/<log_name>; writes out/<issue>-<decision>.txt (screen) and, when a
    commit was made, out/<issue>.patch."""
    cfg = _cfg()
    t = evidence.en()
    screen: list[str] = []

    def show(line: str = "") -> None:
        screen.append(line)
        say(line)

    p = plan(result_path)
    row = {"time": datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds"), "issue": p["issue"]}
    if "refused" in p:
        show(t["ap_refused"].format(issue=p["issue"], reason=p["refused"]))
        row |= {"decision": "denied", "reason": p["refused"], "refused": True}
        return _record(out, row, screen, f"{p['issue']}-refused")
    root = config.cache_dir() / cfg["clone_dir"]
    branch = f"{cfg['branch_prefix']}{p['issue']}"
    show(f"#{p['issue']}  {p['title']}")
    show(f"{t['ap_result']}  {p['result']}")
    show("")
    show(p["block"])
    show("")
    show(t["ap_target"].format(file=p["target_file"], name=p["target_test"], score=p["sie_score"]))
    show(t["ap_will"].format(branch=branch, clone=_short(root), ref=cfg["ref"]))
    question = t["ap_ask"].format(word=cfg["confirm_word"])
    try:
        answer = ask(question + " ")
    except EOFError:
        answer = None
    screen.append(f"{question} {answer if answer is not None else ''}".rstrip())
    row |= {"result": p["result"], "test_sha256": p["test_sha256"], "target_file": p["target_file"],
            "target_test": p["target_test"], "sie_score": p["sie_score"], "branch": branch}
    if answer is None or answer.strip().lower() != cfg["confirm_word"]:
        reason = "end of input" if answer is None else f"typed {answer.strip()[:40]!r}"
        show(t["ap_denied"].format(reason=reason))
        row |= {"decision": "denied", "reason": reason, "commit": None}
        return _record(out, row, screen, f"{p['issue']}-denied")
    done = write_commit(clone(remote), p)
    row |= {"decision": "approved", "reason": f"typed {cfg['confirm_word']!r}", "commit": done.get("commit")}
    if "error" in done:
        row["error"] = done["error"]
        show(t["ap_error"].format(error=done["error"]))
    else:
        (out / f"{p['issue']}.patch").parent.mkdir(parents=True, exist_ok=True)
        (out / f"{p['issue']}.patch").write_text(done["patch"])
        show(t["ap_written"].format(commit=done["commit"][:12], branch=branch, clone=_short(root)))
        show(t["ap_local"])
    return _record(out, row, screen, f"{p['issue']}-approved")


def _record(out: Path, row: dict, screen: list[str], name: str) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    with (out / _cfg()["log_name"]).open("a") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    (out / f"{name}.txt").write_text("\n".join(screen).rstrip() + "\n")
    return row
