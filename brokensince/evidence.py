"""Evidence block: what BrokenSince hands a person for their own comment (pandas AGENTS.md, automated contributions policy).

pandas asks that agents never reply to issues for a user and that quoted tool output is fenced and disclosed. So the
tool output is one disclosure line naming the tool and the models, the test in a code fence, and the harness result on
each release in a code fence. The person writes the comment. Nothing here talks to GitHub.

The block text is for a pandas issue, so it is always built from locales/en.json. Models come from the result file
(agent model, SIE tasks called, SIE extract model) and config, never typed here.
"""

from __future__ import annotations

import json

from . import config


def en() -> dict:
    return json.loads((config.ROOT / "locales" / "en.json").read_text())


def sie_models(r: dict) -> list[str]:
    """SIE models this run used: tasks it called, mapped through the config mode whose extract model the run recorded."""
    tasks = [k for k, v in ((r.get("sie_calls") or {}).get("by_task") or {}).items() if v]
    if not tasks and "sie_calls" not in r:  # only result files written before the call log existed
        tasks = tasks_from_sie_block(r.get("sie") or {})
    if not tasks:
        return []
    used = ((r.get("sie") or {}).get("extract") or {}).get("model")
    modes = config.load()["sie"]["models"]
    table = next((m for m in modes.values() if m.get("extract") == used), None)
    if table is None:
        return []
    return [table[k] for k in ("extract", "decide", "encode", "score") if k in tasks and k in table]


def tasks_from_sie_block(sie: dict) -> list[str]:
    """Older result files (before the SIE call log) keep only the `sie` block: read the tasks from what it holds."""
    tasks = []
    ex = sie.get("extract") or {}
    if ex.get("model") and not ex.get("error"):
        tasks.append("extract")
    if sie.get("decision"):
        tasks.append("decide")
    hits = [h for key in ("duplicates_considered", "duplicates", "similar_tests") for h in (sie.get(key) or [])
            if isinstance(h, dict)]
    if any("cosine" in h for h in hits):
        tasks.append("encode")
    if any("rerank" in h or "score" in h for h in hits):
        tasks.append("score")
    return tasks


def disclosure(r: dict, loc: dict) -> str:
    agent = (r.get("agent") or {}).get("model") or config.load()["agent"]["model"]
    models = sie_models(r)
    if models:
        return loc["ev_disclose"].format(agent=agent, sie=", ".join(models))
    return loc["ev_disclose_nosie"].format(agent=agent)


def harness_lines(r: dict, states: dict[str, str], loc: dict) -> list[str]:
    """One line per release the harness ran, oldest first: version, outcome, and which role it played."""
    c = r.get("checks") or {}
    rep = (c.get("reported") or {}).get("version")
    fix = (c.get("fixed") or {}).get("version")
    ran = [v for v, s in states.items() if s != "none"]
    width = max((len(v) for v in ran), default=0)
    label = max((len(loc["st_" + states[v]]) for v in ran), default=0)
    out = []
    for v in ran:
        role = loc["ev_reported"] if v == rep else (loc["ev_fixed"] if v == fix else "")
        line = f"{v.ljust(width)}  {loc['st_' + states[v]].ljust(label)}  {role}"
        out.append(line.rstrip())
    return out


def block(r: dict, states: dict[str, str], loc: dict | None = None) -> str:
    """Markdown a person can paste under their own words; empty when there is no test to show."""
    if not r.get("test_code"):
        return ""
    loc = loc or en()
    parts = [f"> {disclosure(r, loc)}", "", loc["ev_test"], "```python", r["test_code"].rstrip(), "```"]
    if lines := harness_lines(r, states, loc):
        parts += ["", loc["ev_harness"], "```text", *lines, "```"]
    return "\n".join(parts)
