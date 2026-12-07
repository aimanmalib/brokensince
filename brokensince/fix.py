"""`brokensince fix <issue>`: a separate FIX arm (JC12b). It never touches the triage pipeline or the published numbers.

Start: a failing test the harness already proved (arm B of the published run) and the "Likely location" files SIE ranked (JC12a,
no Claude). A separate Claude session gets five tools of its own: read and search the pandas source of the reported release, edit
non-test `.py` files under `pandas/` (on a copy), run the checks, finish. The pandas wheel ships `pandas/tests`, so nothing is built.

The HARNESS, not the agent, accepts a patch. Every patched file is mounted read-only over the installed one
(`-v <file>:/deps/pandas/<path>:ro`) in the same sandbox as every other run (sandbox.docker_command), and:
1. the failing test now passes on the reported release;
2. the nearest pandas test module (SIE Score's first similar test, recorded in the result) has no failure that the same module
   run without the patch does not also have.
Recorded per issue: diff, files touched against the files the merged upstream fix changed (never shown to the agent), tokens,
seconds. Patches go nowhere: no push, no pull request, no comment.

The docker runner and the agent session are injected so the unit tests need neither docker nor Claude.
"""

from __future__ import annotations

import datetime
import difflib
import hashlib
import json
import re
import subprocess
import time
import uuid
from collections.abc import Callable
from pathlib import Path

from . import config, guard, locate, report, sandbox, triage, issues

Docker = Callable[[list[str], int], tuple[int, str]]   # (command, timeout) -> (returncode, output); rc -1 = timeout
_PYARROW = re.compile(r"pyarrow|ArrowDtype|\[pyarrow\]")
_FAILED = re.compile(r"^(?:FAILED|ERROR) (\S+)", re.M)


def opts() -> dict:
    return dict(config.load()["fix"])


def _docker(cmd: list[str], timeout: int) -> tuple[int, str]:
    name = cmd[cmd.index("--name") + 1]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "rm", "-fv", name], capture_output=True)
        return -1, f">{timeout}s"
    return proc.returncode, proc.stdout + proc.stderr


# ---------------------------------------------------------------- the patch workspace

class Workspace:
    """Copies of the files the agent edits; the installed release (env) stays untouched."""

    def __init__(self, env_dir: Path, run_dir: Path):
        self.env_dir, self.root = env_dir, run_dir / "patched"
        self.root.mkdir(parents=True, exist_ok=True)

    def check_path(self, rel: str) -> str:
        rel = rel.strip().lstrip("/")
        if ".." in rel.split("/") or not locate.product_file(rel) or not (self.env_dir / rel).is_file():
            raise ValueError(f"not an editable pandas source file: {rel!r} (non-test .py under pandas/ only)")
        return rel

    def original(self, rel: str) -> str:
        return (self.env_dir / self.check_path(rel)).read_text()

    def current(self, rel: str) -> str:
        p = self.root / self.check_path(rel)
        return p.read_text() if p.exists() else self.original(rel)

    def edit(self, rel: str, old: str, new: str) -> str:
        rel = self.check_path(rel)
        src = self.current(rel)
        if not old or src.count(old) != 1:
            raise ValueError(f"`old` must occur exactly once in {rel} (found {src.count(old) if old else 0})")
        out = src.replace(old, new, 1)
        compile(out, rel, "exec")          # a patch that does not parse never reaches the sandbox
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(out)
        path.chmod(0o644)
        return self.diff([rel])

    def files(self) -> list[str]:
        return sorted(p.relative_to(self.root).as_posix() for p in self.root.rglob("*.py")
                      if p.read_text() != (self.env_dir / p.relative_to(self.root)).read_text())

    def diff(self, files: list[str] | None = None) -> str:
        out = []
        for rel in files if files is not None else self.files():
            out += difflib.unified_diff(self.original(rel).splitlines(True), self.current(rel).splitlines(True),
                                        f"a/{rel}", f"b/{rel}")
        return "".join(out)

    def mounts(self) -> list[str]:
        return [x for rel in self.files() for x in ("-v", f"{self.root / rel}:/deps/{rel}:ro")]


def command(env_dir: Path, mounts: list[str], name: str, test_file: Path | None = None, module: str | None = None) -> list[str]:
    """sandbox.docker_command with the patched files mounted over the installed ones. With `module`, pandas' own test module
    runs instead of the failing test (whole module, no -x, pandas' conftest loaded)."""
    base = sandbox.docker_command(env_dir, test_file or Path("/dev/null"), name)
    image = config.load()["sandbox"]["image"]
    i = base.index(image)
    head = base[:i]
    if module is not None:
        j = head.index(f"{Path('/dev/null')}:/work/test_repro.py:ro")
        head = head[: j - 1] + head[j + 1:]
        tail = [image, "python", "-m", "pytest", "-q", "-p", "no:cacheprovider", "--rootdir=/deps", "--confcutdir=/deps",
                "-rfE", "--tb=no", *opts()["module_pytest_args"], f"/deps/{module}"]
    else:
        tail = base[i:]
    return head + mounts + tail


_COUNTS = re.compile(r"^\W*(\d+ (?:passed|failed|error|errors)\b.*?) in [\d.]+s", re.M)


def _module_failures(rc: int, output: str) -> dict:
    """pytest rc 0 = every test passed, 1 = some failed; anything else (collection error, interrupted, timeout) = the module
    did not run, so it says nothing about the patch."""
    if rc == -1:
        return {"status": "tamat_masa", "failed": [], "counts": ""}
    status = "lulus" if rc == 0 else "gagal" if rc == 1 else "lain"
    counts = _COUNTS.findall(output)
    return {"status": status, "failed": sorted(set(_FAILED.findall(output))), "counts": counts[-1] if counts else "",
            "tail": output[-1200:]}


# ---------------------------------------------------------------- one candidate: inputs and the acceptance checks

def candidate(issue: int, stamp: str | None = None) -> dict:
    """What the fix arm starts from, read from committed files (no network, no SIE call)."""
    root = config.ROOT / "eval" / "results" / (stamp or report.latest_stamp().name)
    path = next((p for p in sorted(root.glob("*-B/*.json")) if p.name == f"{issue}.json"), None)
    if path is None:
        raise FileNotFoundError(f"#{issue}: no arm B result in {root.relative_to(config.ROOT)}")
    r = json.loads(path.read_text())
    c = r.get("checks") or {}
    if not c.get("proof") or not r.get("test_code"):
        raise ValueError(f"#{issue}: no proven failing test (verdict {r.get('verdict')})")
    loc = locate.recorded(issue) or {}
    likely = [{"file": f, "where": (loc.get("where") or {}).get(f, [])} for f in (loc.get("top") or {}).get("sie-score", [])]
    return {"issue": issue, "title": r.get("title", ""), "result": path.relative_to(config.ROOT).as_posix(),
            "test_code": r["test_code"], "version": c["reported"]["version"], "exc_type": c["reported"].get("exc_type"),
            "modules": [t["file"] for t in (r.get("sie") or {}).get("similar_tests") or []],
            "likely": likely[: locate.opts()["show"]], "truth_files": loc.get("truth_files") or []}


class Checks:
    """Runs the two acceptance checks; the baseline module run (no patch) is done once and kept."""

    def __init__(self, cand: dict, ws: Workspace, test_env: Path, module_env: Path, run_dir: Path, docker: Docker = _docker):
        self.cand, self.ws, self.test_env, self.module_env, self.run_dir, self.docker = cand, ws, test_env, module_env, run_dir, docker
        self.module = next((m for m in cand["modules"] if (module_env / m).is_file()), None)
        self.baseline: dict | None = None
        self.runs = 0

    def _name(self) -> str:
        return f"brokensince-fix-{uuid.uuid4().hex[:10]}"

    def failing_test(self) -> dict:
        src = self.cand["test_code"]
        test_file = self.run_dir / f"test_repro_{hashlib.sha256(src.encode()).hexdigest()[:12]}.py"
        test_file.write_text(src)
        test_file.chmod(0o644)
        rc, out = self.docker(command(self.test_env, self.ws.mounts(), self._name(), test_file=test_file),
                              config.load()["sandbox"]["timeout_s"])
        if rc == -1:
            return {"status": "tamat_masa", "exc_type": None, "message": out}
        res = sandbox.parse_pytest(rc, out[-4000:])
        res["tail"] = out[-1200:]
        return res

    def module_run(self, patched: bool) -> dict:
        mounts = self.ws.mounts() if patched else []
        rc, out = self.docker(command(self.module_env, mounts, self._name(), module=self.module), opts()["module_timeout_s"])
        return _module_failures(rc, out)

    def run(self) -> dict:
        self.runs += 1
        files = self.ws.files()
        if not files:
            return {"accepted": False, "reason": "no_patch", "files": []}
        ft = self.failing_test()
        out = {"files": files, "failing_test": ft}
        if ft["status"] != "lulus":
            return {**out, "accepted": False, "reason": "failing_test_still_fails"}
        if self.module is None:
            return {**out, "accepted": False, "reason": "no_nearby_module"}
        if self.baseline is None:
            self.baseline = self.module_run(patched=False)
        after = self.module_run(patched=True)
        new = sorted(set(after["failed"]) - set(self.baseline["failed"]))
        out["module"] = {"file": self.module, "baseline": self.baseline["status"], "baseline_counts": self.baseline["counts"],
                         "baseline_failed": self.baseline["failed"], "patched": after["status"], "patched_counts": after["counts"],
                         "patched_failed": after["failed"], "new_failures": new}
        if self.baseline["status"] not in ("lulus", "gagal"):     # check 2 cannot pass on a module that never ran
            return {**out, "accepted": False, "reason": "module_did_not_run", "module_tail": self.baseline.get("tail", "")}
        if after["status"] not in ("lulus", "gagal"):
            return {**out, "accepted": False, "reason": "module_did_not_finish", "module_tail": after.get("tail", "")}
        if new:
            return {**out, "accepted": False, "reason": "new_failures_in_module"}
        return {**out, "accepted": True, "reason": "both_checks_pass"}


# ---------------------------------------------------------------- the agent (separate Claude session, own tools)

SYSTEM = """You are the BrokenSince fix arm. A pandas bug is already proven by a failing pytest test on one pandas release.
Goal: the smallest correct change to pandas' own source that makes that test pass without breaking pandas' nearby tests.

Rules:
- You may only edit non-test .py files under pandas/ of the reported release. Compiled modules (.pyx/.so) cannot be edited:
  if the bug lives there, say so and finish without a patch.
- Start from the likely-location files, read before you edit, and keep the change minimal. Never edit the test, never special-case
  the test's data, never silence the error with a broad try/except.
- run_checks runs the harness checks: the failing test on the reported release, then the nearest pandas test module with and
  without your patch. Only the harness decides acceptance.
- Finish by calling finish exactly once with a short explanation of the cause and the change (or why you could not fix it)."""


def prompt(cand: dict) -> str:
    issue = issues.fetch(cand["issue"])
    text = triage.clean_text(issue["title"], issue.get("body") or "", opts()["issue_chars"])
    likely = "\n".join(f"- {x['file']}: {', '.join(x['where'][:3])}" for x in cand["likely"]) or "- (none recorded)"
    return (f"pandas issue #{cand['issue']} on pandas {cand['version']}.\n\nReport:\n{text}\n\nProven failing test "
            f"(fails with {cand['exc_type']}):\n```python\n{cand['test_code']}\n```\n\nLikely location (SIE Encode + Score):\n{likely}\n")


def build_server(ws: Workspace, checks: Checks, state: dict):
    from claude_agent_sdk import create_sdk_mcp_server, tool
    import anyio

    from .agent import _text

    def guarded(fn):
        async def wrapper(args):
            try:
                return _text(await fn(args))
            except (ValueError, SyntaxError, OSError) as exc:
                return _text({"error": f"{type(exc).__name__}: {exc}"[:600]})
        return wrapper

    @tool("read_source", "Read lines start..end (1-based) of a pandas source file of the reported release.",
          {"path": str, "start": int, "end": int})
    @guarded
    async def read_source(a):
        lines = ws.current(a["path"]).splitlines()
        s = max(1, int(a.get("start") or 1))
        e = min(len(lines), int(a.get("end") or s + 199), s + opts()["read_max_lines"] - 1)
        return {"path": a["path"], "lines": len(lines), "text": "\n".join(f"{i}: {lines[i - 1]}" for i in range(s, e + 1))}

    @tool("search_source", "Regex search over non-test pandas .py files (optional path prefix, e.g. pandas/core/).",
          {"pattern": str, "prefix": str})
    @guarded
    async def search_source(a):
        pat, prefix, hits = re.compile(a["pattern"]), (a.get("prefix") or "pandas/"), []
        for p in sorted((ws.env_dir / "pandas").rglob("*.py")):
            rel = p.relative_to(ws.env_dir).as_posix()
            if rel.startswith(prefix) and locate.product_file(rel):
                hits += [f"{rel}:{i}: {line.strip()[:160]}" for i, line in enumerate(p.read_text().splitlines(), 1) if pat.search(line)]
            if len(hits) >= opts()["search_max_hits"]:
                break
        return {"hits": hits[: opts()["search_max_hits"]]}

    @tool("edit_source", "Replace the exact text `old` (must occur once) with `new` in one pandas source file.",
          {"path": str, "old": str, "new": str})
    @guarded
    async def edit_source(a):
        return {"diff": ws.edit(a["path"], a["old"], a["new"])[-4000:]}

    @tool("run_checks", "Run the harness checks on the current patch.", {})
    @guarded
    async def run_checks(a):
        if checks.runs >= opts()["max_check_runs"]:
            return {"error": "check budget used up; call finish"}
        res = await anyio.to_thread.run_sync(checks.run)
        state["last_checks"] = res
        return res

    @tool("finish", "Finish: a short explanation of the cause and the change, or why there is no patch.", {"explanation": str})
    @guarded
    async def finish(a):
        state["explanation"] = a.get("explanation", "")[:2000]
        return {"ok": True}

    tools = [read_source, search_source, edit_source, run_checks, finish]
    return create_sdk_mcp_server("brokensince_fix", tools=tools), [f"mcp__brokensince_fix__{t.name}" for t in tools]


def _session(cand: dict, ws: Workspace, checks: Checks, state: dict) -> dict:
    import anyio

    from . import agent
    server, names = build_server(ws, checks, state)
    o = opts()
    return anyio.run(agent.session, prompt(cand), SYSTEM, "brokensince_fix", server, names, o["max_turns"], o["issue_timeout_s"],
                     str(checks.run_dir))


Session = Callable[[dict, Workspace, Checks, dict], dict]


def fix_one(issue: int, out: Path, docker: Docker = _docker, session: Session = _session, stamp: str | None = None) -> dict:
    """Run the fix arm for one proven issue; write <issue>.json (+ <issue>.diff) into out. The harness re-runs the checks after
    the agent finishes, whatever the agent said."""
    cand = candidate(issue, stamp)
    if not guard.check(cand["test_code"], use_sie=False, threshold=1.0)["allowed"]:
        raise ValueError(f"#{issue}: the static guard blocks the recorded test")
    extras = ["pyarrow"] if _PYARROW.search(cand["test_code"]) else []
    run_dir = config.cache_dir("fix", "runs", f"{issue}-{uuid.uuid4().hex[:6]}")
    start = time.monotonic()
    with sandbox.use_env(cand["version"], extras) as test_env, \
            sandbox.use_env(cand["version"], sorted(extras + opts()["module_extras"])) as module_env:
        ws = Workspace(test_env, run_dir)
        checks = Checks(cand, ws, test_env, module_env, run_dir, docker)
        state: dict = {}
        try:
            meta = session(cand, ws, checks, state)
        except Exception as exc:          # recorded, never dropped
            meta = {"error": f"{type(exc).__name__}: {exc}"[:500]}
        final = checks.run()              # the harness verdict on the patch as the agent left it
        diff = ws.diff()
    files = final.get("files", [])
    row = {"issue": issue, "title": cand["title"], "version": cand["version"], "result": cand["result"],
           "test_sha256": hashlib.sha256(cand["test_code"].encode()).hexdigest(), "likely": [x["file"] for x in cand["likely"]],
           "accepted": final["accepted"], "reason": final["reason"], "checks": final, "files_touched": files,
           "upstream_files": cand["truth_files"], "same_files_as_upstream": sorted(set(files) & set(cand["truth_files"])),
           "diff_sha256": hashlib.sha256(diff.encode()).hexdigest() if diff else None, "diff_lines": diff.count("\n"),
           "explanation": state.get("explanation", ""), "agent_check_runs": checks.runs - 1,
           "agent": {k: meta.get(k) for k in ("model", "turns", "subtype", "tokens_in", "tokens_out", "error")},
           "seconds": round(time.monotonic() - start, 1)}
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{issue}.json").write_text(json.dumps(row, indent=1, ensure_ascii=False) + "\n")
    if diff:
        (out / f"{issue}.diff").write_text(diff)
    return row


# ---------------------------------------------------------------- frozen list, run, summary

def freeze(date: str | None = None) -> Path:
    """eval/fix-<date>.json from config [fix] candidates + its sha256 as a NEW FROZEN.json entry (old entries untouched)."""
    date = date or datetime.datetime.now(datetime.UTC).strftime("%Y%m%d")
    eval_dir = config.ROOT / "eval"
    path = eval_dir / f"fix-{date}.json"
    body = {"rule": opts()["rule"], "issues": list(opts()["candidates"])}
    path.write_text(json.dumps(body, indent=1) + "\n")
    frozen_path = eval_dir / "FROZEN.json"
    frozen = json.loads(frozen_path.read_text())
    key = f"fix-{date}"
    if key in frozen:
        raise SystemExit(f"{key} is already frozen")
    frozen[key] = {"file": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "n": len(body["issues"]),
                   "frozen_at": datetime.datetime.now(datetime.UTC).strftime("%Y-%m-%d %H:%M UTC") + ", before any fix-arm run"}
    frozen_path.write_text(json.dumps(frozen, indent=1) + "\n")
    return path


def frozen_list(name: str) -> list[int]:
    eval_dir = config.ROOT / "eval"
    want = json.loads((eval_dir / "FROZEN.json").read_text())[name]["sha256"]
    path = eval_dir / f"{name}.json"
    if hashlib.sha256(path.read_bytes()).hexdigest() != want:
        raise SystemExit(f"{path.name} does not match its sha256 in FROZEN.json")
    return json.loads(path.read_text())["issues"]


def run(name: str, docker: Docker = _docker, session: Session = _session, say: Callable[[str], None] = print) -> Path:
    """Every frozen candidate once (resumable: an issue with a result file is skipped), then summary.md."""
    out = config.ROOT / "eval" / "results" / name
    for issue in frozen_list(name):
        if (out / f"{issue}.json").exists():
            continue
        try:
            row = fix_one(issue, out, docker, session)
            say(f"#{issue:<6} {'ACCEPTED' if row['accepted'] else 'not accepted'} ({row['reason']}) {row['seconds']}s")
        except (FileNotFoundError, ValueError) as exc:
            out.mkdir(parents=True, exist_ok=True)
            (out / f"{issue}.json").write_text(json.dumps({"issue": issue, "accepted": False, "reason": "not_started",
                                                           "error": str(exc)}, indent=1) + "\n")
            say(f"#{issue:<6} not started: {exc}")
    summary(out, name)
    return out


def summary(out: Path, name: str) -> Path:
    rows = [json.loads((out / f"{i}.json").read_text()) for i in frozen_list(name) if (out / f"{i}.json").exists()]
    acc = [r for r in rows if r["accepted"]]
    same = [r for r in acc if r.get("same_files_as_upstream")]
    md = ["# Fix arm (JC12b): a patch the harness accepts", "",
          "A separate Claude session starts from a proven failing test and the files SIE ranked as the likely location, and may "
          "edit only non-test `.py` files under `pandas/` of the reported release. The harness accepts a patch only when, in the "
          "same sandbox with the patched files mounted read-only over the installed ones, (1) the failing test passes and (2) the "
          "nearest pandas test module has no failure that the unpatched run does not also have. Patches are not sent anywhere.", "",
          f"Candidates frozen before the run: `eval/{name}.json` (sha256 in `eval/FROZEN.json`). Tried: **{len(rows)}**. "
          f"Accepted by the harness: **{len(acc)}**. Accepted patches that touch at least one file the merged upstream fix "
          f"changed: **{len(same)}**.", "",
          "Accepted is not correct: the checks run one failing test and one nearby module, not the pandas suite, and no pandas "
          "maintainer has reviewed any of these patches.", "",
          "Reasons: `both_checks_pass` = accepted; `no_nearby_module` = SIE Score recorded no similar pandas test for the issue, so "
          "check 2 cannot run and the patch is not accepted, even when the failing test passes; `failing_test_still_fails`, "
          "`new_failures_in_module`, `module_did_not_run`, `module_did_not_finish`, `no_patch` = not accepted. Each patch is the "
          "`<issue>.diff` file next to this page.", "",
          "| issue | release | accepted | reason | failing test with patch | files touched | same file as upstream fix | nearest module, without / with patch | new failures | diff lines | tokens in / out | seconds |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        c = r.get("checks") or {}
        m, a = c.get("module") or {}, r.get("agent") or {}
        files = ", ".join(f"`{f}`" for f in r.get("files_touched", [])) or "none"
        mod = f"`{m['file']}`: {m.get('baseline_counts') or m['baseline']} / {m.get('patched_counts') or m['patched']}" if m else "not run"
        newf = len(m.get("new_failures", [])) if m else "not run"
        md.append(f"| #{r['issue']} | {r.get('version', '')} | {'yes' if r['accepted'] else 'no'} | {r['reason']} | "
                  f"{(c.get('failing_test') or {}).get('status', 'not run').replace('lulus', 'passes').replace('gagal', 'fails')} | "
                  f"{files} | {'yes' if r.get('same_files_as_upstream') else 'no'} | {mod} | {newf} | {r.get('diff_lines', 0)} | "
                  f"{a.get('tokens_in') or 0:,} / {a.get('tokens_out') or 0:,} | {r.get('seconds', '')} |")
    (out / "summary.md").write_text("\n".join(md) + "\n")
    (out / "results.json").write_text(json.dumps({"name": name, "tried": len(rows), "accepted": len(acc),
                                                  "accepted_same_file_as_upstream": len(same),
                                                  "issues": [r["issue"] for r in rows]}, indent=1) + "\n")
    return out / "summary.md"
