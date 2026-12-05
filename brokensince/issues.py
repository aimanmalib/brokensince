"""Fetch GitHub issues (read-only GET through `gh api`) with a local cache. Never writes to GitHub."""

from __future__ import annotations

import json
import subprocess
from concurrent.futures import ThreadPoolExecutor

from . import config


class FetchError(RuntimeError):
    pass


def _gh_get(path: str) -> object:
    if not path.startswith("repos/") or any(c in path for c in " ;|&$`"):
        raise FetchError(f"refusing path {path!r}")
    proc = subprocess.run(["gh", "api", "-X", "GET", path], capture_output=True, text=True, timeout=60)
    if proc.returncode != 0:
        raise FetchError(f"gh api {path}: {proc.stderr.strip()[:300]}")
    return json.loads(proc.stdout)


def fetch(number: int, repo: str | None = None, refresh: bool = False) -> dict:
    """Issue JSON plus `first_comments` (up to 3). Cached under <cache>/gh/<owner>__<repo>/<n>.json."""
    repo = repo or config.load()["target"]["repo"]
    path = config.cache_dir("gh", repo.replace("/", "__")) / f"{number}.json"
    if path.exists() and not refresh:
        return json.loads(path.read_text())
    issue = _gh_get(f"repos/{repo}/issues/{int(number)}")
    comments = []
    if isinstance(issue, dict) and issue.get("comments") and "pull_request" not in issue:
        comments = _gh_get(f"repos/{repo}/issues/{int(number)}/comments?per_page=3")
    issue["first_comments"] = [{"body": c.get("body", ""), "author_association": c.get("author_association")}
                               for c in comments][:3]
    path.write_text(json.dumps(issue))
    return issue


def fetch_many(numbers: list[int], workers: int = 6) -> dict[int, dict | Exception]:
    def one(n: int):
        try:
            return n, fetch(n)
        except Exception as exc:  # keep going; caller records the reason
            return n, exc
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return dict(pool.map(one, numbers))


def search(query: str, limit: int = 100, sort: str | None = None, page: int = 1) -> list[dict]:
    """GitHub issue search (GET). Returns the raw items, at most `limit`. sort="created" = newest first."""
    args = ["gh", "api", "-X", "GET", "search/issues", "-f", f"q={query}", "-f", f"per_page={min(limit, 100)}"]
    if page > 1:
        args += ["-f", f"page={int(page)}"]
    if sort:
        args += ["-f", f"sort={sort}", "-f", "order=desc"]
    proc = subprocess.run(args, capture_output=True, text=True, timeout=60)
    if proc.returncode != 0:
        raise FetchError(f"search failed: {proc.stderr.strip()[:300]}")
    return json.loads(proc.stdout).get("items", [])[:limit]


def public_view(issue: dict) -> dict:
    """What reports may show: number, URL, title, body, labels, dates. No reporter user names (PRD §9)."""
    return {
        "number": issue["number"],
        "url": issue["html_url"],
        "title": issue.get("title", ""),
        "body": issue.get("body") or "",
        "labels": [lbl["name"] for lbl in issue.get("labels", [])],
        "state": issue.get("state"),
        "state_reason": issue.get("state_reason"),
        "created_at": issue.get("created_at"),
        "closed_at": issue.get("closed_at"),
        "is_pull_request": "pull_request" in issue,
    }
