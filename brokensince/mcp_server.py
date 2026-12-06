"""`brokensince mcp`: the same tools over stdio MCP, so Claude Code (or any MCP client) can drive a triage by hand.

Same rules as the in-process agent: GET-only GitHub, guard before every run, network-less sandbox, every call logged to
<run dir>/actions.jsonl, and post_comment is a dry run that is never sent. Register with Claude Code:
    claude mcp add brokensince -- uv --directory /path/to/brokensince run brokensince mcp
"""

from __future__ import annotations

import time
import uuid

from mcp.server.mcpserver import MCPServer

from . import config, issues, record, tools, triage, versions

server = MCPServer("brokensince", instructions="Triage pandas bug reports: typed SIE record, guarded sandbox runs, first "
                   "broken release. Writes never leave this machine; post_comment is a dry run.")


_CTX: dict[int, tools.RunContext] = {}


def _ctx(issue: int, reported: str = "", expected_error: str = "", pyarrow: bool | None = None) -> tools.RunContext:
    """One run folder per issue for the life of the server; later calls may set the reported release / expected error."""
    if issue not in _CTX:
        run_dir = config.cache_dir("runs") / f"{issue}-mcp-{uuid.uuid4().hex[:6]}"
        run_dir.mkdir(parents=True, exist_ok=True)
        _CTX[issue] = tools.RunContext(issue, "B", run_dir, versions.releases()[-1], None, False)
    ctx = _CTX[issue]
    ctx.reported_version = reported or ctx.reported_version
    ctx.expected_error = expected_error or ctx.expected_error
    ctx.pyarrow = ctx.pyarrow if pyarrow is None else pyarrow
    return ctx


def _logged(issue: int, name: str, args: dict, fn):
    ctx = _ctx(issue)
    start = time.monotonic()
    out = fn()
    tools.log(ctx, name, args, True, "ok", time.monotonic() - start)
    return out


@server.tool()
def fetch_issue(issue: int) -> dict:
    """Fetch a pandas GitHub issue (GET only, cached). Reporter names are removed."""
    return _logged(issue, "fetch_issue", {"issue": issue}, lambda: issues.public_view(issues.fetch(issue)))


@server.tool()
def sie_record(issue: int) -> dict:
    """SIE Extract: typed BugRecord (versions, snippets, error type/message, API names), each field with source + confidence."""
    pub = issues.public_view(issues.fetch(issue))
    rec, meta = _logged(issue, "sie_record", {"issue": issue}, lambda: triage.sie_record(pub["title"], pub["body"]))
    return {"record": rec.to_dict(), "extract": meta}


@server.tool()
def triage_issue(issue: int) -> dict:
    """SIE Decide: kind, reproducible here, regression; plus the go/no-go gate used before any frontier call."""
    pub = issues.public_view(issues.fetch(issue))

    def go():
        decision = triage.decide(pub["title"], pub["body"])
        ok, why = triage.gate(decision, record.regex_record(pub["body"]))
        return {"decision": decision, "go": ok, "reason": why}
    return _logged(issue, "triage_issue", {"issue": issue}, go)


@server.tool()
def find_duplicates(issue: int) -> list[dict]:
    """SIE Encode + Score over pandas issues opened since 1 Jul 2025: likely earlier duplicates, best first."""
    from . import duplicates
    pub = issues.public_view(issues.fetch(issue))
    return _logged(issue, "find_duplicates", {"issue": issue},
                   lambda: duplicates.find(issue, pub["title"], pub["body"], pub["created_at"]))


@server.tool()
def similar_tests(issue: int) -> list[dict]:
    """Closest existing pandas tests (indexed at v3.0.0) for this issue, reranked by SIE Score."""
    from . import test_index
    pub = issues.public_view(issues.fetch(issue))
    rec = record.regex_record(pub["body"])
    return _logged(issue, "similar_tests", {"issue": issue}, lambda: test_index.similar_tests(pub["title"], rec.api_names))


@server.tool()
def guard_check(code: str) -> dict:
    """Pre-run check: AST rules (delete files, network, processes, secrets, eval) + SIE Decide second opinion. Runs nothing."""
    thr = config.load()["thresholds"]["guard_block_probability"]
    return tools.guard.check(code, use_sie=True, threshold=thr)


@server.tool()
def run_test(issue: int, code: str, version: str = "", reported: str = "", expected_error: str = "", pyarrow: bool = False) -> dict:
    """Guard, then run a pytest file in the network-less sandbox on one pandas release (default: the reported one)."""
    ctx = _ctx(issue, reported, expected_error, pyarrow)
    return tools.run_test(ctx, code, version or None)


@server.tool()
def bisect_releases(issue: int, code: str, reported: str, expected_error: str = "", pyarrow: bool = False) -> dict:
    """First broken release: adjacent pair (passes on k-1, fails on k with the reported symptom), confirmed twice."""
    return tools.bisect_releases(_ctx(issue, reported, expected_error, pyarrow), code)


@server.tool()
def write_report(issue: int, verdict: str, test_code: str = "", explanation: str = "", reply_draft: str = "",
                 duplicate_of: str = "", reported: str = "") -> dict:
    """Finish: verdict (reproduced|cannot_reproduce|needs_info|not_a_bug|duplicate) + test, saved locally. reply_draft stays
    in the result file only: what a person sees is an evidence block (the test, the harness result on each release, a line
    naming the tool and models) to quote in their own comment."""
    ctx = _ctx(issue, reported)
    return tools.write_report(ctx, verdict, test_code, explanation, reply_draft, duplicate_of or None) | {"run_dir": str(ctx.run_dir)}


@server.tool()
def post_comment(issue: int, body: str) -> dict:
    """Ask to post a comment on the GitHub issue. Always a dry run that is denied: pandas asks agents never to act on issues
    for a user (AGENTS.md), so a person writes any comment, quoting the evidence block if they choose."""
    return tools.post_comment(_ctx(issue), body)


def main() -> int:
    server.run("stdio")
    return 0
