"""`brokensince dup-eval`: duplicate search measured on its own, with no Claude call (J3).

Ground truth comes from pandas maintainers, not from us: an issue counts when it is closed and a comment by a MEMBER,
COLLABORATOR or OWNER says "Duplicate of #N" (N created before the issue). `build` freezes that list into eval/duplicates.json (+ sha256 in eval/FROZEN.json, old entries
untouched). `run` scores three arms on two frozen indexes: the product index (duplicates.build_index, issues since 2025-07-01) and
a wider index built the same way for this measurement only (issues since `wide_since`, D21):

  bm25        lexical BM25 over the same issue text (no SIE)
  sie-encode  SIE Encode cosine
  sie-score   SIE Encode cosine top-k, reranked by SIE Score (what triage shows the agent)

Only issues created BEFORE the query issue are candidates, and the query issue itself is never a candidate.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import subprocess
import time
from collections import Counter
from pathlib import Path

import numpy as np

from . import config, control2, duplicates, issues, sie, triage

FILE = "duplicates.json"
MAINTAINER = {"MEMBER", "COLLABORATOR", "OWNER"}
FROZEN_SETS = ("set.json", "control.json", "dev.json", "calibration.json")
DUP_RE = re.compile(r"duplicate of\s+(?:#|https://github\.com/pandas-dev/pandas/issues/)(\d+)", re.I)
ARMS = ("bm25", "sie-encode", "sie-score")


def _opts() -> dict:
    return dict(config.load()["dup_eval"])


def _gh_lines(args: list[str], cache: Path, paginate: bool = True) -> list[dict]:
    """Paginated GET through `gh api`, one JSON object per line, cached (the GitHub REST quota is shared)."""
    if not cache.exists():
        proc = subprocess.run(["gh", "api", "-X", "GET", *(["--paginate"] if paginate else []), *args], capture_output=True, text=True, timeout=600)
        if proc.returncode != 0:
            raise issues.FetchError(proc.stderr.strip()[:300])
        cache.write_text(proc.stdout)
    return [json.loads(line) for line in cache.read_text().splitlines() if line.strip()]


def _comments(repo: str, number: int) -> list[dict]:
    path = config.cache_dir("gh", repo.replace("/", "__"), "comments") / f"{number}.json"
    if not path.exists():
        path.write_text(json.dumps(issues._gh_get(f"repos/{repo}/issues/{int(number)}/comments?per_page=100")))
    return json.loads(path.read_text())


def maintainer_duplicate(comments: list[dict], number: int) -> dict | None:
    """First maintainer comment that names an earlier issue with 'Duplicate of #N' (N != the issue itself)."""
    for c in comments:
        if c.get("author_association") not in MAINTAINER:
            continue
        for m in DUP_RE.finditer(c.get("body") or ""):
            target = int(m.group(1))
            if target != number:
                return {"duplicate_of": target, "comment_url": c.get("html_url"),
                        "author_association": c["author_association"]}
    return None


def _frozen_numbers() -> set[int]:
    out: set[int] = set()
    for name in FROZEN_SETS:
        path = config.ROOT / "eval" / name
        if path.exists():
            out |= {int(n) for n in re.findall(r'"number":\s*(\d+)', path.read_text())}
    return out


def _months(since: str, until: str) -> list[tuple[str, str]]:
    y, m, out = int(since[:4]), int(since[5:7]), []
    while f"{y:04d}-{m:02d}" <= until[:7]:
        ny, nm = (y + 1, 1) if m == 12 else (y, m + 1)
        out.append((f"{y:04d}-{m:02d}-01", (f"{ny:04d}-{nm:02d}-01")))
        y, m = ny, nm
    return out


def wide_corpus() -> list[dict]:
    """Issues created in [wide_since, wide_until] via issue search, one month per query (< 1000 hits each), cached per month."""
    o, repo = _opts(), config.load()["target"]["repo"]
    path = config.cache_dir("dupindex-wide") / "issues.json"
    if path.exists():
        return json.loads(path.read_text())
    months, rows = config.cache_dir("dupindex-wide", "months"), {}
    jq = ".items[] | {number, title, body, created_at, state}"
    for start, end in _months(o["wide_since"], o["wide_until"]):
        cache = months / f"{start[:7]}.jsonl"
        fresh = not cache.exists()
        got = _gh_lines(["search/issues", "-f", f"q=repo:{repo} is:issue created:{start}..{end}", "-f", "per_page=100",
                         "--jq", jq], cache)
        if len(got) >= 1000:
            raise RuntimeError(f"{start[:7]}: 1000 search hits, the month must be split")
        rows.update({r["number"]: r for r in got if o["wide_since"] <= r["created_at"] <= o["wide_until"]})
        if fresh:
            time.sleep(o["search_pause_s"])  # search API: 30 requests per minute
    out = sorted(rows.values(), key=lambda r: r["number"])
    path.write_text(json.dumps(out))
    return out


def wide_index() -> tuple[list[dict], np.ndarray]:
    """Same text (duplicates._doc) and same SIE Encode model as the product index, over the wide corpus."""
    rows = wide_corpus()
    vec_path = config.cache_dir("dupindex-wide") / f"vectors-{sie.mode()}.npy"
    if vec_path.exists():
        mat = np.load(vec_path)
        if len(mat) == len(rows):
            return rows, mat
    vecs = []
    for i in range(0, len(rows), 64):
        vecs.extend(np.array(v, dtype=np.float32) for v in sie.encode([duplicates._doc(r) for r in rows[i:i + 64]]))
    mat = np.vstack(vecs)
    mat /= np.linalg.norm(mat, axis=1, keepdims=True) + 1e-9
    np.save(vec_path, mat)
    return rows, mat


def build() -> dict:
    """Collect candidates (label + comment search), keep maintainer-confirmed duplicates, freeze eval/duplicates.json."""
    o, repo = _opts(), config.load()["target"]["repo"]
    out_path = config.ROOT / "eval" / FILE
    if out_path.exists():
        raise SystemExit(f"{out_path} is frozen; a new set needs a new file name")
    cache = config.cache_dir("gh", repo.replace("/", "__"), "j3")
    jq = ".[] | select(.pull_request == null) | {number, created_at}"
    found = _gh_lines([f"repos/{repo}/issues", "-f", "state=all", "-f", f"labels={o['label']}", "-f", f"since={o['since']}",
                       "-f", "per_page=100", "--jq", jq], cache / f"dup-label-{o['since'][:10]}.jsonl")
    found += _gh_lines(["search/issues", "-f", f"q=repo:{repo} is:issue \"duplicate of\" created:>={o['since'][:10]}",
                        "-f", "per_page=100", "--jq", ".items[] | {number, created_at}"], cache / f"search-dupof-{o['since'][:10]}.jsonl")
    numbers = sorted({r["number"] for r in found if r["created_at"] >= o["since"]})
    frozen = _frozen_numbers()
    product = {r["number"] for r in duplicates.fetch_corpus()}
    wide = {r["number"] for r in wide_corpus()}
    rows, skipped = [], Counter()
    for n in numbers:
        if n in frozen:
            skipped["in an existing frozen set"] += 1
            continue
        hit = maintainer_duplicate(_comments(repo, n), n)
        if not hit:
            skipped["no maintainer 'Duplicate of #N' comment"] += 1
            continue
        issue, target = issues.fetch(n), issues.fetch(hit["duplicate_of"])
        if issue["state"] != "closed":
            skipped["still open"] += 1
            continue
        if target["created_at"] >= issue["created_at"]:
            skipped["named issue is newer than the report"] += 1
            continue
        rows.append({"number": n, "url": issue["html_url"], "title": issue["title"], "created_at": issue["created_at"],
                     "body_chars": len(issue.get("body") or ""), **hit, "duplicate_of_created_at": target["created_at"],
                     "in_product_index": hit["duplicate_of"] in product, "in_wide_index": hit["duplicate_of"] in wide})
    out_path.write_text(json.dumps(rows, indent=1) + "\n")
    frozen_path = config.ROOT / "eval" / "FROZEN.json"
    fz = json.loads(frozen_path.read_text())
    fz["duplicates"] = {"file": FILE, "sha256": hashlib.sha256(out_path.read_bytes()).hexdigest(), "n": len(rows),
                        "frozen_at": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()) + ", before any duplicate-search run"}
    frozen_path.write_text(json.dumps(fz, indent=1) + "\n")
    return {"candidates": len(numbers), "kept": len(rows), "in_product_index": sum(r["in_product_index"] for r in rows),
            "in_wide_index": sum(r["in_wide_index"] for r in rows),
            "skipped": dict(skipped)}


_TOKEN = re.compile(r"[a-z0-9_]+")


def tokens(text: str) -> list[str]:
    return _TOKEN.findall(text.lower())


class BM25:
    """Okapi BM25 (k1, b from config) over a fixed list of documents."""

    def __init__(self, docs: list[list[str]], k1: float, b: float):
        self.docs, self.k1, self.b = [Counter(d) for d in docs], k1, b
        self.len = np.array([len(d) for d in docs], dtype=float)
        self.avg = float(self.len.mean()) if len(docs) else 0.0
        df = Counter(t for d in self.docs for t in d)
        n = len(docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def scores(self, query: list[str]) -> np.ndarray:
        out = np.zeros(len(self.docs))
        for i, d in enumerate(self.docs):
            norm = self.k1 * (1 - self.b + self.b * self.len[i] / (self.avg or 1))
            out[i] = sum(self.idf[t] * d[t] * (self.k1 + 1) / (d[t] + norm) for t in set(query) if t in d)
        return out


def rank_of(target: int, ranked: list[int]) -> int | None:
    return ranked.index(target) + 1 if target in ranked else None


def _recall(ranks: list[int | None], k: int) -> float:
    return round(sum(1 for r in ranks if r is not None and r <= k) / len(ranks), 3) if ranks else 0.0


def _score_index(items: list[dict], rows: list[dict], mat: np.ndarray) -> dict:
    o = _opts()
    texts = [duplicates._doc(r) for r in rows]
    bm = BM25([tokens(t) for t in texts], o["bm25_k1"], o["bm25_b"])
    per = []
    for it in items:
        issue = issues.fetch(it["number"])
        query = triage.clean_text(issue["title"], issue.get("body") or "", 600)
        ok = [i for i, r in enumerate(rows) if r["number"] != it["number"] and r["created_at"] < it["created_at"]]
        bms = bm.scores(tokens(query))
        q = np.array(sie.encode([query])[0], dtype=np.float32)
        q /= np.linalg.norm(q) + 1e-9
        cos = mat @ q
        by_cos = sorted(ok, key=lambda i: -cos[i])
        top = by_cos[:duplicates.TOP_K]
        reranked = sie.score(triage.clean_text(issue["title"], issue.get("body") or "", 800), [texts[i] for i in top])
        order = {"bm25": sorted(ok, key=lambda i: -bms[i]), "sie-encode": by_cos,
                 "sie-score": [top[int(r["item_id"].lstrip("d"))] for r in reranked]}
        per.append({"number": it["number"], "duplicate_of": it["duplicate_of"], "candidates": len(ok),
                    "rank": {a: rank_of(it["duplicate_of"], [rows[i]["number"] for i in order[a]]) for a in ARMS}})
    arms = {a: {"recall@1": _recall([p["rank"][a] for p in per], 1), "recall@3": _recall([p["rank"][a] for p in per], 3),
                "hits@1": sum(1 for p in per if p["rank"][a] == 1),
                "hits@3": sum(1 for p in per if p["rank"][a] and p["rank"][a] <= 3)} for a in ARMS}
    return {"n": len(per), "issues_in_index": len(rows), "since": min(r["created_at"] for r in rows),
            "until": max(r["created_at"] for r in rows), "arms": arms, "issues": per}


def run(stamp: str | None = None) -> Path:
    items = json.loads((config.ROOT / "eval" / FILE).read_text())
    out = config.ROOT / "eval" / "results" / (stamp or f"duplicates-{time.strftime('%Y%m%d')}")
    out.mkdir(parents=True, exist_ok=True)
    log = out / "sie-calls.jsonl"
    log.unlink(missing_ok=True)
    os.environ["BROKENSINCE_SIE_LOG"] = str(log)
    indexes = {"product": _score_index([it for it in items if it["in_product_index"]], *duplicates.build_index()),
               "wide": _score_index([it for it in items if it["in_wide_index"]], *wide_index())}
    calls = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    usage: Counter = Counter()
    for c in calls:
        usage.update({k: v for k, v in (c.get("usage") or {}).items() if isinstance(v, (int, float))})
    res = {"set": FILE, "sha256": hashlib.sha256((config.ROOT / "eval" / FILE).read_bytes()).hexdigest(),
           "n_frozen": len(items), "sie_mode": sie.mode(), "models": {k: sie.models()[k] for k in ("encode", "score")},
           "top_k_rerank": duplicates.TOP_K, "indexes": indexes,
           "sie_calls": {"count": len(calls), "failed": sum(1 for c in calls if not c.get("ok")), "usage": dict(usage)}}
    (out / "results.json").write_text(json.dumps(res, indent=1) + "\n")
    (out / "summary.md").write_text(summary_md(res))
    return out


NAMES = {"bm25": "BM25 (lexical, no SIE)", "sie-encode": "SIE Encode (cosine)", "sie-score": "SIE Encode + SIE Score (rerank)"}
INDEX_NAMES = {"product": "Product index", "wide": "Wide index (measurement only, D21)"}


def summary_md(res: dict) -> str:
    lines = ["# Duplicate search on its own (no Claude call)", "",
             f"Set: `eval/{res['set']}` (sha256 `{res['sha256'][:12]}…`): {res['n_frozen']} pandas issues a maintainer marked "
             "\"Duplicate of #N\". An issue is scored on an index only if its earlier issue is in that index. Only issues "
             f"created before the query issue are candidates. SIE mode {res['sie_mode']}: Encode `{res['models']['encode']}`, "
             f"Score `{res['models']['score']}` over the top {res['top_k_rerank']} by cosine.", ""]
    for key, idx in res["indexes"].items():
        lines += [f"## {INDEX_NAMES[key]}: {idx['issues_in_index']} issues, {idx['since'][:10]} to {idx['until'][:10]}, "
                  f"n = {idx['n']}", "", "| Arm | recall@1 | recall@3 |", "|---|---|---|"]
        for a in ARMS:
            r = idx["arms"][a]
            lines.append(f"| {NAMES[a]} | {r['recall@1']} ({r['hits@1']}/{idx['n']}) | {r['recall@3']} ({r['hits@3']}/{idx['n']}) |")
        lines.append("")
    c = res["sie_calls"]
    lines += [f"SIE calls in this run: {c['count']} ({c['failed']} failed); usage {json.dumps(c['usage'])}.", ""]
    return "\n".join(lines)


def paired(res: dict, pairs: list[list[str]], ks: list[int]) -> dict:
    """Exact McNemar on the `rank` field of results.json: per index, pair and cutoff k, count issues where only one arm
    ranked the named issue within the top k. Reads a finished run; makes no SIE call."""
    out = {}
    for key, idx in res["indexes"].items():
        rows = []
        for arm, other in pairs:
            for k in ks:
                hit = {a: {p["number"] for p in idx["issues"] if p["rank"][a] is not None and p["rank"][a] <= k}
                       for a in (arm, other)}
                b, c = sorted(hit[arm] - hit[other]), sorted(hit[other] - hit[arm])
                rows.append({"arm": arm, "against": other, "k": k, "arm_hits": len(hit[arm]), "against_hits": len(hit[other]),
                             "only_arm": b, "only_against": c, "p": control2.mcnemar_exact(len(b), len(c))})
        out[key] = {"n": idx["n"], "issues_in_index": idx["issues_in_index"], "since": idx["since"], "until": idx["until"],
                    "rows": rows}
    return out


def paired_md(res: dict, p: dict) -> str:
    lines = ["# Duplicate search, paired by issue (exact McNemar, two-sided)", "",
             f"From `results.json` in this folder (set `eval/{res['set']}`, sha256 `{res['sha256'][:12]}…`); no new SIE call. "
             "A hit at k = the issue the maintainer named is ranked within the top k. Only the issues where exactly one "
             "arm hit decide the test.", ""]
    for key, idx in p.items():
        lines += [f"## {INDEX_NAMES[key]}: {idx['issues_in_index']} issues, {idx['since'][:10]} to {idx['until'][:10]}, "
                  f"n = {idx['n']}", "", "| Arm | against | k | arm hits | against hits | only arm | only against | exact McNemar p |",
                  "|---|---|---|---|---|---|---|---|"]
        for r in idx["rows"]:
            lines.append(f"| {NAMES[r['arm']]} | {NAMES[r['against']]} | {r['k']} | {r['arm_hits']}/{idx['n']} | "
                         f"{r['against_hits']}/{idx['n']} | {len(r['only_arm'])} | {len(r['only_against'])} | {r['p']:.4f} |")
        lines.append("")
    return "\n".join(lines)


def write_paired(stamp: str | None = None) -> dict:
    results = config.ROOT / "eval" / "results"
    folder = results / (stamp or sorted(d.name for d in results.glob("duplicates-*") if d.is_dir())[-1])
    res = json.loads((folder / "results.json").read_text())
    o = _opts()
    p = paired(res, o["paired"], o["paired_k"])
    (folder / "paired.json").write_text(json.dumps(p, indent=1) + "\n")
    text = paired_md(res, p)
    (folder / "paired.md").write_text(text)
    return {"indexes": p, "text": text}
