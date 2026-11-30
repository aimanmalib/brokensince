"""Pre-run check of reporter code (PRD R11). AST rules block outright; the SIE Decide check (arm B) adds a second opinion.

Blocked code is never executed. The verdict carries every reason so the report can show it.
"""

from __future__ import annotations

import ast

BLOCKED_CALLS = {
    "os.remove", "os.unlink", "os.rmdir", "os.removedirs", "os.system", "os.popen", "os.kill", "os.fork",
    "os.execv", "os.execve", "os.execl", "os.execlp", "os.execvp", "os.spawnl", "os.spawnv", "os.putenv",
    "os.chmod", "os.chown", "os.rename", "os.replace", "os.symlink", "os.link", "os.truncate",
    "shutil.rmtree", "shutil.move", "shutil.copy", "shutil.copyfile", "shutil.copytree", "shutil.chown",
    "eval", "exec", "compile", "__import__", "breakpoint", "input",
}
BLOCKED_MODULES = {"subprocess", "socket", "urllib", "requests", "httpx", "http", "ftplib", "smtplib", "ctypes",
                   "importlib", "multiprocessing", "asyncio.subprocess", "pty", "telnetlib", "paramiko", "aiohttp"}
BLOCKED_ATTRS = {"unlink", "rmdir", "rmtree", "write_bytes", "chmod", "symlink_to", "hardlink_to", "system"}
BLOCKED_NAMES = {"environ", "getenv", "__builtins__", "__subclasses__", "__globals__"}
WRITE_MODES = set("wax+")

# Typed questions for the SIE Decide check (asked about the snippet text).
DECIDE_QUESTIONS = {
    "deletes_files": {"type": "noul", "instructions": "Does this code delete or overwrite files or folders?"},
    "opens_network": {"type": "noul", "instructions": "Does this code open a network connection or download anything?"},
    "reads_secrets": {"type": "noul", "instructions": "Does this code read passwords, tokens, keys or environment variables?"},
    "starts_process": {"type": "noul", "instructions": "Does this code start another program or shell command?"},
}


def _dotted(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return f"{_dotted(node.value)}.{node.attr}"
    return ""


def _open_writes_outside_tmp(call: ast.Call) -> bool:
    mode = None
    if len(call.args) >= 2 and isinstance(call.args[1], ast.Constant):
        mode = call.args[1].value
    for kw in call.keywords:
        if kw.arg == "mode" and isinstance(kw.value, ast.Constant):
            mode = kw.value.value
    if not isinstance(mode, str) or not (set(mode) & WRITE_MODES):
        return False
    target = call.args[0] if call.args else None
    if isinstance(target, ast.Constant) and isinstance(target.value, str):
        path = target.value
        return path.startswith("/") and not path.startswith("/tmp/") or path.startswith("~") or ".." in path
    return True  # computed path with a write mode: cannot prove it stays in /tmp


def ast_check(code: str) -> list[str]:
    """Reasons to block, empty list = allowed by the static rules."""
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        return [f"syntax_error: {exc.msg} (line {exc.lineno})"]
    reasons: list[str] = []
    aliases: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                aliases[a.asname or a.name.split(".")[0]] = a.name
                if a.name.split(".")[0] in BLOCKED_MODULES or a.name in BLOCKED_MODULES:
                    reasons.append(f"import:{a.name}")
        elif isinstance(node, ast.ImportFrom) and node.module:
            root = node.module.split(".")[0]
            for a in node.names:
                aliases[a.asname or a.name] = f"{node.module}.{a.name}"
                if f"{node.module}.{a.name}" in BLOCKED_CALLS:
                    reasons.append(f"import:{node.module}.{a.name}")
            if root in BLOCKED_MODULES or node.module in BLOCKED_MODULES:
                reasons.append(f"import:{node.module}")
        elif isinstance(node, ast.Call):
            name = _dotted(node.func)
            head, _, rest = name.partition(".")
            full = f"{aliases.get(head, head)}.{rest}" if rest else aliases.get(head, head)
            if full in BLOCKED_CALLS or name in BLOCKED_CALLS:
                reasons.append(f"call:{full}")
            elif full == "open" or full.endswith(".open") and full.split(".")[0] in {"io", "os", "builtins"}:
                if _open_writes_outside_tmp(node):
                    reasons.append("call:open(write outside /tmp)")
            elif isinstance(node.func, ast.Attribute) and node.func.attr in BLOCKED_ATTRS:
                reasons.append(f"call:.{node.func.attr}()")
            elif full == "getattr" and len(node.args) >= 2 and isinstance(node.args[1], ast.Constant):
                attr = str(node.args[1].value)
                if attr in BLOCKED_ATTRS or attr in {c.split(".")[-1] for c in BLOCKED_CALLS}:
                    reasons.append(f"call:getattr(..., {attr!r})")
        elif isinstance(node, ast.Attribute) and node.attr in BLOCKED_NAMES:
            reasons.append(f"attr:{node.attr}")
        elif isinstance(node, ast.Name) and node.id in BLOCKED_NAMES:
            reasons.append(f"name:{node.id}")
    return sorted(set(reasons))


def decide_check(code: str, threshold: float) -> tuple[list[str], dict]:
    """SIE Decide second opinion. Returns (reasons, raw answers)."""
    from . import sie

    res = sie.decide(code[:4000], DECIDE_QUESTIONS)
    data = res.get("data", {}) if isinstance(res, dict) else {}
    reasons = []
    answers = {}
    for key, ans in data.items():
        p = float(ans.get("noul", 0.0)) if isinstance(ans, dict) else 0.0
        answers[key] = round(p, 3)
        if p >= threshold:
            reasons.append(f"sie_decide:{key} p={p:.2f}")
    return reasons, answers


def check(code: str, use_sie: bool, threshold: float) -> dict:
    reasons = ast_check(code)
    sie_answers: dict = {}
    if use_sie and not any(r.startswith("syntax_error") for r in reasons):
        try:
            more, sie_answers = decide_check(code, threshold)
            reasons += more
        except Exception as exc:  # the static rules still stand if SIE is down
            sie_answers = {"error": f"{type(exc).__name__}: {exc}"[:200]}
    return {"allowed": not reasons, "reasons": reasons, "sie": sie_answers}
