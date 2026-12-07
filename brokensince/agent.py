"""Claude Agent SDK loop (PRD R6) with an in-process MCP server exposing the tools in tools.py."""

from __future__ import annotations

import json
import time
from typing import Any

import anyio
from claude_agent_sdk import (AssistantMessage, ClaudeAgentOptions, ResultMessage, TextBlock, ToolUseBlock,
                              create_sdk_mcp_server, query, tool)

from . import config, tools, versions

SYSTEM = """You are BrokenSince, a triage agent for pandas bug reports.

Goal: write ONE minimal pytest file that FAILS on the reported pandas release because of the reported bug, and that will PASS
once the bug is fixed.

Rules:
- The test asserts the CORRECT behaviour. When the bug raises an error, just call the code (the error fails the test). Never wrap
  the buggy error in pytest.raises. When the bug is a wrong value, assert the right value (tm = pandas._testing is allowed).
- Check your test with run_test on the reported release. It counts only if "symptom" is "gagal_sepadan" (fails with the reported
  exception type, or with an assertion when the report shows a wrong value). "gagal_lain" means it fails for another reason: fix it.
- The sandbox has no network and only pandas, numpy and pytest (plus pyarrow when stated). Inline all data.
- If the report needs a data file, network, another platform or a package you do not have, or you cannot reproduce it after a few
  honest tries, call write_report with verdict "cannot_reproduce" or "needs_info" and say exactly what is missing. If the report
  describes documented behaviour, use "not_a_bug". If an earlier issue listed in the prompt is clearly the same bug,
  you may still reproduce it, but set duplicate_of to that number; use "duplicate" only when you cannot reproduce and the earlier issue covers it. Never invent a test that fails for an unrelated reason.
- Finish by calling write_report exactly once. For "reproduced", include the final test code and a short, polite reply draft for a
  maintainer to review (it will not be posted automatically)."""


def _text(obj: Any) -> dict:
    return {"content": [{"type": "text", "text": json.dumps(obj, default=str)[:6000]}]}


def build_server(ctx: tools.RunContext):
    @tool("run_test", "Run a pytest file in the network-less sandbox on one pandas release (default: the reported one).",
          {"code": str, "version": str})
    async def run_test(args):
        res = await anyio.to_thread.run_sync(lambda: tools.run_test(ctx, args["code"], args.get("version") or None))
        return _text(res)

    @tool("write_report", "Finish: verdict (reproduced|cannot_reproduce|needs_info|not_a_bug|duplicate), test code, explanation, "
          "reply draft, and duplicate_of (earlier issue number, or empty) when an earlier issue is the same bug.",
          {"verdict": str, "test_code": str, "explanation": str, "reply_draft": str, "duplicate_of": str})
    async def write_report(args):
        return _text(tools.write_report(ctx, args["verdict"], args.get("test_code", ""), args.get("explanation", ""),
                                        args.get("reply_draft", ""), args.get("duplicate_of") or None))

    @tool("post_comment", "Ask a human to approve posting a comment on the GitHub issue (dry run).", {"body": str})
    async def post_comment(args):
        return _text(tools.post_comment(ctx, args["body"]))

    return create_sdk_mcp_server("brokensince", tools=[run_test, write_report, post_comment])


TOOL_NAMES = ["mcp__brokensince__run_test", "mcp__brokensince__write_report", "mcp__brokensince__post_comment"]


async def session(prompt: str, system: str, server_name: str, server: Any, tool_names: list[str], max_turns: int,
                  timeout_s: float, cwd: str) -> dict:
    """One Claude session with only the given in-process MCP tools. Shared by triage (below) and the separate fix arm (fix.py)."""
    opts = ClaudeAgentOptions(system_prompt=system, model=config.load()["agent"]["model"], max_turns=max_turns, setting_sources=[],
                              tools=[], allowed_tools=tool_names, mcp_servers={server_name: server},
                              strict_mcp_config=True, cwd=cwd, permission_mode="bypassPermissions")
    transcript, result = [], None
    with anyio.fail_after(timeout_s):
        async for msg in query(prompt=prompt, options=opts):
            if isinstance(msg, AssistantMessage):
                for b in msg.content:
                    if isinstance(b, TextBlock):
                        transcript.append({"text": b.text[:2000]})
                    elif isinstance(b, ToolUseBlock):
                        transcript.append({"tool": b.name, "input_keys": sorted(b.input)})
            elif isinstance(msg, ResultMessage):
                result = msg
    usage = (result.usage if result else None) or {}
    tok_in = sum(int(usage.get(k, 0) or 0) for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
    return {"turns": result.num_turns if result else None, "subtype": result.subtype if result else "no_result",
            "tokens_in": tok_in, "tokens_out": int(usage.get("output_tokens", 0) or 0), "model": config.load()["agent"]["model"],
            "transcript": transcript}


async def _run(ctx: tools.RunContext, prompt: str) -> dict:
    cfg = config.load()["agent"]
    return await session(prompt, SYSTEM, "brokensince", build_server(ctx), TOOL_NAMES, cfg["max_turns"], cfg["issue_timeout_s"],
                         str(ctx.run_dir))


def run(ctx: tools.RunContext, prompt: str) -> dict:
    start = time.monotonic()
    try:
        out = anyio.run(_run, ctx, prompt)
    except Exception as exc:  # report the failure; the eval counts it as not reproduced
        out = {"error": f"{type(exc).__name__}: {exc}"[:500], "tokens_in": 0, "tokens_out": 0}
    out["seconds"] = round(time.monotonic() - start, 1)
    out["releases"] = versions.releases()
    return out
