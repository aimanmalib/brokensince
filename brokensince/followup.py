"""`brokensince open followup`: what happened on GitHub to this week's queue after the run (JC14). Read-only, nothing posted.

For every report in the newest open-queue results, one GraphQL read (cached per UTC date under the cache folder) gives the
issue state, its labels and the pull requests GitHub links to it as closing it (`closedByPullRequestsReferences`, closed PRs
included). Each report gets one of:

  closed     the issue is closed (state reason kept as GitHub gives it)
  fix_open   still open, and a linked pull request is open
  fix_merged still open, and a linked pull request is merged
  none       still open, no open or merged linked pull request

A linked pull request is somebody's proposed fix, not a maintainer confirming the bug; if its author is the reporter that is
recorded too (`by_reporter`). The counts are split by our own outcome (reproduced / stopped), so the page and README can say
where we stopped a report that somebody has since tried to fix. Writes eval/results/<queue>/followup-<date>.json + .md.
"""

from __future__ import annotations

import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from . import config, issues

KINDS = ("fix_open", "fix_merged", "closed", "none")
_GQL = "query($o:String!,$r:String!){repository(owner:$o,name:$r){%s}}"
_ONE = ("i%d: issue(number:%d){number state stateReason closedAt author{login} labels(first:30){nodes{name}} "
        "closedByPullRequestsReferences(first:20,includeClosedPrs:true){nodes{number state merged createdAt author{login}}}}")


def fetch(numbers: list[int], stamp: str) -> dict[int, dict]:
    """{issue: raw GraphQL node}; the whole read for one date is cached, so a rerun on the same day asks GitHub nothing."""
    path = config.cache_dir("gh", "followup") / f"{stamp}.json"
    have = json.loads(path.read_text()) if path.exists() else {}
    todo = [n for n in numbers if str(n) not in have]
    batch_n = config.load()["locate"]["graphql_batch"]
    owner, name = config.load()["target"]["repo"].split("/")
    for i in range(0, len(todo), batch_n):
        batch = todo[i:i + batch_n]
        q = _GQL % " ".join(_ONE % (n, n) for n in batch)
        proc = subprocess.run(["gh", "api", "graphql", "-f", f"query={q}", "-f", f"o={owner}", "-f", f"r={name}"],
                              capture_output=True, text=True, timeout=120, check=False)
        if proc.returncode != 0:
            raise issues.FetchError(proc.stderr.strip()[:300])
        data = json.loads(proc.stdout)["data"]["repository"]
        for n in batch:
            if data.get(f"i{n}"):
                have[str(n)] = data[f"i{n}"]
        path.write_text(json.dumps(have, sort_keys=True))
    return {n: have[str(n)] for n in numbers if str(n) in have}


def _login(node: dict | None) -> str | None:
    return (node or {}).get("login")


def classify(node: dict) -> dict:
    reporter = _login(node.get("author"))
    prs = [{"number": p["number"], "state": p["state"], "merged": bool(p["merged"]), "created_at": p["createdAt"],
            "by_reporter": reporter is not None and _login(p.get("author")) == reporter}
           for p in (node.get("closedByPullRequestsReferences") or {}).get("nodes") or []]
    if node["state"] == "CLOSED":
        kind = "closed"
    elif any(p["state"] == "OPEN" for p in prs):
        kind = "fix_open"
    elif any(p["merged"] for p in prs):
        kind = "fix_merged"
    else:
        kind = "none"
    return {"kind": kind, "state": node["state"], "state_reason": node.get("stateReason"), "closed_at": node.get("closedAt"),
            "labels": [x["name"] for x in (node.get("labels") or {}).get("nodes") or []], "prs": prs}


def build(results: dict, nodes: dict[int, dict], read_at: str) -> dict:
    """Join our outcome (results.json of the queue run) with GitHub's state; counts per our outcome."""
    rows, counts = [], {"reproduced": {k: 0 for k in KINDS}, "stopped": {k: 0 for k in KINDS}}
    for x in results["issues"]:
        node = nodes.get(x["issue"])
        ours = "reproduced" if x["reproduced"] else "stopped"
        gh = classify(node) if node else {"kind": None}
        if gh["kind"]:
            counts[ours][gh["kind"]] += 1
        rows.append({"issue": x["issue"], "ours": ours, "stop": x.get("stop"), **gh})
    return {"queue": results["queue"], "read_at": read_at, "n": len(rows), "read": sum(r["kind"] is not None for r in rows),
            "source": "GitHub GraphQL: issue state + closedByPullRequestsReferences (includeClosedPrs)",
            "counts": {k: {"n": sum(v.values()), **v} for k, v in counts.items()},
            "reporter_prs": sum(any(p["by_reporter"] for p in r.get("prs", [])) for r in rows), "issues": rows}


def summary_md(f: dict) -> str:
    out = [f"# What happened next: {f['queue']} on GitHub, read {f['read_at']}", "",
           f"Read-only ({f['source']}). {f['read']} of {f['n']} reports read. A linked pull request is a proposed fix, "
           "not a maintainer confirming the bug.", "",
           "| Our outcome | Reports | Fix open | Fix merged | Closed | Nothing linked |", "|---|---|---|---|---|---|"]
    for k in ("reproduced", "stopped"):
        c = f["counts"][k]
        out.append(f"| {k} | {c['n']} | {c['fix_open']} | {c['fix_merged']} | {c['closed']} | {c['none']} |")
    out += ["", f"Reports with a linked pull request opened by the reporter: {f['reporter_prs']}.", "",
            "| Issue | Our outcome | GitHub | Linked pull requests |", "|---|---|---|---|"]
    for r in f["issues"]:
        prs = ", ".join(f"#{p['number']} {p['state'].lower()}" + (" (reporter)" if p["by_reporter"] else "") for p in r.get("prs", []))
        ours = r["ours"] + (f": {r['stop']}" if r["stop"] else "")
        state = (r.get("state") or "not read").lower() + (f" ({r['state_reason'].lower()})" if r.get("state_reason") else "")
        out.append(f"| #{r['issue']} | {ours} | {state}, {r['kind']} | {prs or '-'} |")
    return "\n".join(out) + "\n"


def run(root: Path | None = None, now: datetime | None = None) -> Path:
    from . import openpage
    root = root or openpage.latest()
    if root is None:
        raise SystemExit("no open-queue results to follow up")
    now = now or datetime.now(timezone.utc)
    stamp = now.strftime("%Y%m%d")
    results = json.loads((root / "results.json").read_text())
    nodes = fetch([x["issue"] for x in results["issues"]], stamp)
    f = build(results, nodes, now.strftime("%Y-%m-%d %H:%M UTC"))
    path = root / f"followup-{stamp}.json"
    path.write_text(json.dumps(f, indent=1) + "\n")
    path.with_suffix(".md").write_text(summary_md(f))
    return path


def latest(root: Path | None = None) -> dict | None:
    from . import openpage
    root = root or openpage.latest()
    files = sorted(root.glob("followup-*.json")) if root else []
    return json.loads(files[-1].read_text()) if files else None
