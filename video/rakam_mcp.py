"""Record a REAL Claude Code session calling the `brokensince` tools over stdio MCP (video case: "the same tools run over MCP").

    python3 video/rakam_mcp.py      → video/assets/rakaman-mcp.json  {"cmd", "prompt", "commit", "rc", "lines": [{"t", "kind", "text"}]}

Claude Code runs headless (`claude -p --output-format stream-json`) from an empty folder with only this repo's MCP server
(`--strict-mcp-config`) and only three tools allowed. Every tool call and tool result in the film is a line of that stream,
with the second it arrived; nothing is typed in afterwards.
"""
import datetime
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "video" / "assets" / "rakaman-mcp.json"
ISSUE = 72413
TOOLS = ["fetch_issue", "triage_issue", "run_test"]
PROMPT = (f"Use the brokensince MCP tools on pandas issue {ISSUE}: call fetch_issue, then triage_issue, then write the "
          "shortest pytest test that shows the reported bug and call run_test with version 3.1.1. Call nothing else. "
          "Finish with one sentence.")
MODEL = "claude-sonnet-5-5"


def short(value, width: int = 110) -> str:
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    text = " ".join(text.split())
    return text if len(text) <= width else text[: width - 1] + "…"


def result_text(block: dict) -> str:
    content = block.get("content")
    if isinstance(content, list):
        content = " ".join(c.get("text", "") for c in content if isinstance(c, dict))
    return str(content or "")


def lines_of(event: dict) -> list[tuple[str, str]]:
    """stream-json event → (kind, text) lines in Claude Code's own terms: a tool call, its result, or Claude's text."""
    out = []
    msg = event.get("message") or {}
    blocks = msg.get("content") if isinstance(msg.get("content"), list) else []
    for block in blocks:
        if block.get("type") == "tool_use" and not block["name"].startswith("mcp__brokensince__"):
            out.append(("own", block["name"]))  # Claude Code's own step (e.g. ToolSearch loading the MCP tools); not shown in the film
        elif block.get("type") == "tool_use":
            name = block["name"].removeprefix("mcp__brokensince__")
            args = {k: (short(v, 48) if k == "code" else v) for k, v in block.get("input", {}).items()}
            out.append(("call", f"brokensince · {name}({', '.join(f'{k}={json.dumps(v, ensure_ascii=False)}' for k, v in args.items())})"))
        elif block.get("type") == "tool_result" and result_text(block).strip():
            out.append(("result", short(result_text(block))))
        elif block.get("type") == "text" and block.get("text", "").strip():
            out.append(("text", short(block["text"], 160)))
    return out


def main() -> int:
    home = str(pathlib.Path.home())
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    with tempfile.TemporaryDirectory() as work:
        mcp = pathlib.Path(work) / "mcp.json"
        mcp.write_text(json.dumps({"mcpServers": {"brokensince": {
            "command": "uv", "args": ["--directory", str(ROOT), "run", "--frozen", "brokensince", "mcp"]}}}))
        cmd = ["claude", "-p", PROMPT, "--model", MODEL, "--mcp-config", str(mcp), "--strict-mcp-config",
               "--allowedTools", ",".join(f"mcp__brokensince__{t}" for t in TOOLS),
               "--output-format", "stream-json", "--verbose"]
        t0, lines = time.monotonic(), []
        proc = subprocess.Popen(cmd, cwd=work, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
                                env={k: v for k, v in os.environ.items() if not k.startswith("GIT_")})
        final = {}
        for raw in proc.stdout:
            try:
                event = json.loads(raw)
            except json.JSONDecodeError:
                continue
            if event.get("type") == "result":
                final = {k: event.get(k) for k in ("is_error", "num_turns", "duration_ms")}
            for kind, text in lines_of(event):
                lines.append({"t": round(time.monotonic() - t0, 2), "kind": kind, "text": text.replace(home, "~")})
                print(kind, text, flush=True)
        rc = proc.wait()
    shown = f'claude -p "{PROMPT}"  # MCP server: brokensince'
    OUT.write_text(json.dumps({"cmd": shown, "prompt": PROMPT, "model": MODEL, "tools": TOOLS, "commit": commit, "rc": rc,
                               "result": final, "seconds": round(time.monotonic() - t0, 1),
                               "recorded_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                               "lines": lines}, indent=1, ensure_ascii=False) + "\n")
    return rc


if __name__ == "__main__":
    sys.exit(main())
