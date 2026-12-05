"""Culprit candidates for dated regressions (J11, measurement only; no Claude).

For each regression in the latest evaluation run that was proven and dated to an adjacent release pair (last good,
first broken), list the pandas commits between the two tags and rank them against the failing test with:

  bm25       lexical BM25 over commit subject + body + changed file paths (no SIE)
  sie-score  SIE Score (reranker) over every candidate commit, in batches

Ground truth is strict: a merged pandas PR that fixes the issue names an earlier PR, and that PR's squash commit
"(#N)" lies between the two tags. Exactly one such PR = a candidate; several = ambiguous (not counted). Each candidate is
reviewed once against the fixing PR's own sentence (quoted in results.json) and the verdict is frozen in
eval/culprit-truth.json: only "culprit": true counts (a "see #N for the discussion" link is not a cause). A maintainer
issue comment that names an in-range PR is reported beside it but not counted. The result is published (README, site)
only when ground truth exists for at least `min_cases_to_publish` regressions; otherwise it is recorded in the build log.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import time
from collections import Counter
from pathlib import Path

from . import config, dupeval, issues, report, sie

ARMS = ("bm25", "sie-score")
NAMES = {"bm25": "BM25 (lexical, no SIE)", "sie-score": "SIE Score (rerank of every candidate commit)"}
MAINTAINERS = {"MEMBER", "COLLABORATOR", "OWNER"}
_REF = re.compile(r"(?:GH[#-]|#)(\d{3,6})\b")
_PR_IN_SUBJECT = re.compile(r"\(#(\d+)\)\s*$")


def _opts() -> dict:
    return dict(config.load()["culprit"])


def _get(path: str, cache: Path) -> object:
    """Read-only GET through `gh api`, cached (the GitHub REST quota is shared)."""
    if not cache.exists():
        cache.write_text(json.dumps(issues._gh_get(path)))
    return json.loads(cache.read_text())


def refs(text: str) -> set[int]:
    return {int(n) for n in _REF.findall(text or "")}


def fixing_prs(number: int, timeline: list[dict], repo: str) -> list[int]:
    """Merged PRs in `repo` that cross-reference the issue and name it in their title or body."""
    out = []
    for e in timeline:
        src = (e.get("source") or {}).get("issue") or {}
        if e.get("event") != "cross-referenced" or not (src.get("pull_request") or {}).get("merged_at"):
            continue
        if repo not in (src.get("repository_url") or src.get("html_url") or ""):
            continue
        if number in refs(f"{src.get('title', '')}\n{src.get('body') or ''}") and src["number"] not in out:
            out.append(src["number"])
    return out


def named_culprit(issue: int, fixers: list[int], fixer_texts: list[str], in_range: dict[int, str]) -> dict:
    """Apply the ground-truth rule to the fixing PRs' text. `in_range` maps PR number -> commit sha between the tags."""
    named = sorted({n for t in fixer_texts for n in refs(t)} - {issue, *fixers})
    hits = [n for n in named if n in in_range]
    status = "named" if len(hits) == 1 else ("ambiguous" if hits else "none")
    return {"status": status, "pr": hits[0] if len(hits) == 1 else None, "named_prs": named, "in_range": hits}


def evidence(texts: list[str], prs: list[int]) -> list[str]:
    """The fixing PRs' lines that name each in-range PR, kept so the verdict can be checked."""
    return [line.strip()[:400] for t in texts for line in t.splitlines() if any(n in refs(line) for n in prs)]


def adjudicate(res: dict, verdict: dict | None) -> dict:
    """A named candidate counts only with a frozen verdict for the same PR saying culprit: true."""
    if res["status"] != "named":
        return res
    if not verdict or verdict.get("pr") != res["pr"]:
        return res | {"status": "unreviewed"}
    if not verdict.get("culprit"):
        return res | {"status": "rejected", "reason": verdict.get("reason", "")}
    return res | {"reason": verdict.get("reason", "")}


def _verdicts() -> dict:
    path = config.ROOT / "eval" / _opts()["truth_file"]
    return json.loads(path.read_text()) if path.exists() else {}


def comment_names(comments: list[dict], issue: int, in_range: dict[int, str]) -> list[int]:
    """In-range PRs named in maintainer comments on the issue (reported, not counted)."""
    found = set()
    for c in comments:
        if c.get("author_association") in MAINTAINERS:
            found |= {n for n in refs(c.get("body") or "") if n in in_range and n != issue}
    return sorted(found)


def _history() -> Path:
    path = config.cache_dir() / _opts()["history_dir"]
    if not (path / "HEAD").exists():
        url = f"https://github.com/{config.load()['target']['repo']}.git"
        subprocess.run(["git", "clone", "--bare", "--filter=blob:none", "-q", url, str(path)], check=True, timeout=1800)
    return path


def candidates(last_good: str, first_broken: str) -> list[dict]:
    """Commits in v<last_good>..v<first_broken>: sha, PR number from the squash subject, and the ranking text."""
    o = _opts()
    out = subprocess.run(["git", "-C", str(_history()), "log", "--format=%x1e%H%x00%s%x00%b%x00", "--name-only",
                          f"v{last_good}..v{first_broken}"], capture_output=True, text=True, check=True, timeout=600).stdout
    rows = []
    for chunk in out.split("\x1e")[1:]:
        sha, subject, body, files = (chunk.split("\x00") + ["", "", ""])[:4]
        paths = [p for p in files.split("\n") if p.strip()][: o["doc_max_files"]]
        m = _PR_IN_SUBJECT.search(subject)
        rows.append({"sha": sha, "pr": int(m.group(1)) if m else None, "subject": subject,
                     "text": f"{subject}\n{body.strip()[: o['doc_body_chars']]}\n{' '.join(paths)}"})
    return rows


def cases(stamp: Path) -> list[dict]:
    """Proven regressions with an adjacent pair, one row per issue (arm B's test when B proved it, else arm A's)."""
    by_issue: dict[int, dict] = {}
    for arm in ("B", "A"):
        for f in sorted((stamp / f"set-{arm}").glob("*.json")):
            r = json.loads(f.read_text())
            b = (r.get("checks") or {}).get("bisect") or {}
            if r["checks"].get("proof") and b.get("verdict") == "broken_since" and b.get("last_good") and r["issue"] not in by_issue:
                by_issue[r["issue"]] = {"number": r["issue"], "title": r["title"], "arm": arm, "last_good": b["last_good"],
                                        "first_broken": b["first_broken"], "test_code": r.get("test_code") or ""}
    return [by_issue[n] for n in sorted(by_issue)]


def truth(case: dict, in_range: dict[int, str]) -> dict:
    repo = config.load()["target"]["repo"]
    gh = config.cache_dir("gh", "culprit")
    tl = _get(f"repos/{repo}/issues/{case['number']}/timeline?per_page=100", gh / f"tl-{case['number']}.json")
    fixers = fixing_prs(case["number"], tl, repo)
    texts = []
    for m in fixers:
        p = _get(f"repos/{repo}/pulls/{m}", gh / f"pr-{m}.json")
        texts.append(f"{p.get('title', '')}\n{p.get('body') or ''}")
    res = named_culprit(case["number"], fixers, texts, in_range)
    res["evidence"] = evidence(texts, res["in_range"])
    res = adjudicate(res, _verdicts().get(str(case["number"])))
    res["fixing_prs"] = fixers
    res["issue_comment_prs"] = comment_names(dupeval._comments(repo, case["number"]), case["number"], in_range)
    return res


def rank(case: dict, rows: list[dict], target_sha: str) -> dict:
    o = _opts()
    query = f"{case['title']}\n\n{case['test_code']}"[: o["query_chars"]]
    bm = dupeval.BM25([dupeval.tokens(r["text"]) for r in rows], o["bm25_k1"], o["bm25_b"]).scores(dupeval.tokens(query))
    scored: list[tuple[float, int]] = []
    for start in range(0, len(rows), o["score_batch"]):
        batch = rows[start:start + o["score_batch"]]
        for s in sie.score(query, [r["text"] for r in batch]):
            scored.append((float(s["score"]), start + int(s["item_id"].lstrip("d"))))
    order = {"bm25": sorted(range(len(rows)), key=lambda i: -bm[i]), "sie-score": [i for _, i in sorted(scored, key=lambda x: -x[0])]}
    return {a: dupeval.rank_of(target_sha, [rows[i]["sha"] for i in order[a]]) for a in ARMS}


def run(stamp: str | None = None) -> Path:
    o = _opts()
    source = report.latest_stamp()
    out = config.ROOT / "eval" / "results" / (stamp or f"culprit-{time.strftime('%Y%m%d')}")
    out.mkdir(parents=True, exist_ok=True)
    log = out / "sie-calls.jsonl"
    log.unlink(missing_ok=True)
    os.environ["BROKENSINCE_SIE_LOG"] = str(log)
    per = []
    for case in cases(source):
        rows = candidates(case["last_good"], case["first_broken"])
        in_range = {r["pr"]: r["sha"] for r in rows if r["pr"]}
        t = truth(case, in_range)
        row = {k: case[k] for k in ("number", "title", "arm", "last_good", "first_broken")} | {"candidates": len(rows), "truth": t}
        if t["status"] == "named":
            row["culprit_sha"] = in_range[t["pr"]]
            row["rank"] = rank(case, rows, row["culprit_sha"])
        per.append(row)
    calls = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    usage: Counter = Counter()
    for c in calls:
        usage.update({k: v for k, v in (c.get("usage") or {}).items() if isinstance(v, (int, float))})
    n = sum(1 for p in per if "rank" in p)
    res = {"source_run": source.name, "sie_mode": sie.mode(), "model": sie.models()["score"], "regressions": len(per),
           "n_truth": n, "min_cases_to_publish": o["min_cases_to_publish"], "publish": n >= o["min_cases_to_publish"],
           "issues": per, "sie_calls": {"count": len(calls), "failed": sum(1 for c in calls if not c.get("ok")), "usage": dict(usage)},
           "config_sha256": hashlib.sha256(json.dumps(o, sort_keys=True).encode()).hexdigest()[:16]}
    (out / "results.json").write_text(json.dumps(res, indent=1) + "\n")
    (out / "summary.md").write_text(summary_md(res))
    return out


def summary_md(res: dict) -> str:
    lines = ["# Culprit candidates for dated regressions (J11)", "",
             f"Source run `{res['source_run']}`; SIE mode **{res['sie_mode']}**, score model `{res['model']}`. No Claude calls.", "",
             f"- Proven regressions dated to an adjacent release pair: **{res['regressions']}**",
             f"- With a culprit PR named by the fixing PR and merged between the two tags (ground truth): **{res['n_truth']}**",
             f"- Published only when ground truth exists for at least {res['min_cases_to_publish']}: "
             + ("**yes**" if res["publish"] else f"**no** (n = {res['n_truth']}); recorded in the build log only"), "",
             "| Issue | Pair | Candidate commits | Fixing PRs | Ground truth | Issue-comment PRs | " + " | ".join(NAMES[a] for a in ARMS) + " |",
             "|---|---|---|---|---|---|" + "---|" * len(ARMS)]
    for p in res["issues"]:
        t = p["truth"]
        gt = f"#{t['pr']}" if t["status"] == "named" else (f"#{t['pr']} {t['status']}" if t.get("pr") else t["status"])
        ranks = [str((p.get("rank") or {}).get(a) or "-") for a in ARMS]
        lines.append(f"| #{p['number']} | {p['last_good']} → {p['first_broken']} | {p['candidates']} | "
                     f"{', '.join(f'#{m}' for m in t['fixing_prs']) or '-'} | {gt} | "
                     f"{', '.join(f'#{m}' for m in t['issue_comment_prs']) or '-'} | " + " | ".join(ranks) + " |")
    u = res["sie_calls"]
    lines += ["", "Rank = position of the culprit commit among the candidate commits (1 = first). Issue-comment PRs are shown, not counted.",
              "Verdicts on named PRs (frozen in `eval/culprit-truth.json`, the fixing PR's sentence is in `results.json`): "
              + "; ".join(f"#{p['number']} → #{p['truth']['pr']} {p['truth']['status']}: {p['truth'].get('reason', '')}"
                          for p in res["issues"] if p["truth"].get("pr")) + ".",
              f"SIE calls: {u['count']} ({u['failed']} failed), credits {u['usage'].get('credits_charged', 0)}.", ""]
    return "\n".join(lines)
