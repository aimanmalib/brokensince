"""`brokensince locate-eval` / `brokensince locate`: "Where is the bug?" with SIE, no Claude call (JC12a, measurement + one CLI line).

Ground truth comes from pandas, not from us: the merged pull request(s) GitHub links as closing the issue
(`closedByPullRequestsReferences`), and of their changed files the non-test `.py` files under `pandas/`. `build` freezes the
issues with such a file into eval/locate-<date>.json (+ sha256 in eval/FROZEN.json, old entries untouched) before any run.

Candidates are the functions and classes (AST) of the non-test `.py` files in the pandas wheel of the reported release, read
straight from the PyPI wheel. One candidate text = path + qualified name(signature) + first docstring paragraph. Three arms rank
FILES (a file takes the rank of its best definition):

  bm25        lexical BM25 over the candidate texts (no SIE)
  sie-encode  SIE Encode cosine between the issue text and each candidate text
  sie-score   the top files by SIE Encode, reranked by SIE Score (file = path + its best definitions)

A hit at k = any ground-truth file ranked within the top k.
"""

from __future__ import annotations

import ast
import hashlib
import io
import json
import os
import subprocess
import time
import urllib.request
import zipfile
from collections import Counter
from pathlib import Path

import numpy as np

from . import config, control2, dupeval, issues, sie, triage, versions

ARMS = ("bm25", "sie-encode", "sie-score")
NAMES = {"bm25": "BM25 (lexical, no SIE)", "sie-encode": "SIE Encode (cosine)",
         "sie-score": "SIE Encode + SIE Score (rerank of the top files)"}
_GQL = ("query($o:String!,$r:String!){repository(owner:$o,name:$r){%s}}")
_ONE = ("i%d: issue(number:%d){number closedByPullRequestsReferences(first:10,includeClosedPrs:false){nodes{number merged "
        "files(first:100){nodes{path}}}}}")


def opts() -> dict:
    return dict(config.load()["locate"])


def product_file(path: str) -> bool:
    return path.startswith("pandas/") and path.endswith(".py") and not any(x in path for x in opts()["exclude"])


# ---------------------------------------------------------------- ground truth (GitHub GraphQL, read-only, cached)

def closing_prs(numbers: list[int]) -> dict[int, list[dict]]:
    """{issue: [{number, merged, files}]} from `closedByPullRequestsReferences`; one GraphQL query per batch, cached per issue."""
    repo = config.load()["target"]["repo"]
    owner, name = repo.split("/")
    cache = config.cache_dir("gh", "locate")
    todo = [n for n in numbers if not (cache / f"{n}.json").exists()]
    for i in range(0, len(todo), opts()["graphql_batch"]):
        batch = todo[i:i + opts()["graphql_batch"]]
        q = _GQL % " ".join(_ONE % (n, n) for n in batch)
        proc = subprocess.run(["gh", "api", "graphql", "-f", f"query={q}", "-f", f"o={owner}", "-f", f"r={name}"],
                              capture_output=True, text=True, timeout=120, check=False)
        if proc.returncode != 0:
            raise issues.FetchError(proc.stderr.strip()[:300])
        data = json.loads(proc.stdout)["data"]["repository"]
        for n in batch:
            nodes = ((data.get(f"i{n}") or {}).get("closedByPullRequestsReferences") or {}).get("nodes") or []
            prs = [{"number": p["number"], "merged": p["merged"], "files": [f["path"] for f in p["files"]["nodes"]]}
                   for p in nodes]
            (cache / f"{n}.json").write_text(json.dumps(prs))
    return {n: json.loads((cache / f"{n}.json").read_text()) for n in numbers}


def truth_files(prs: list[dict]) -> list[str]:
    return sorted({f for p in prs if p["merged"] for f in p["files"] if product_file(f)})


# ---------------------------------------------------------------- candidates (AST over the release wheel)

def _wheel(version: str) -> Path:
    path = config.cache_dir("wheels") / f"pandas-{version}.whl"
    if not path.exists():
        tag = config.load()["target"]["wheel_tag"]
        files = versions._fetch(config.load()["target"]["package"])["releases"][version]
        url = next(f["url"] for f in files if tag in f["filename"] and "x86_64" in f["filename"])
        with urllib.request.urlopen(url, timeout=300) as resp:
            path.write_bytes(resp.read())
    return path


def _doc(rel: str, qual: str, node: ast.AST) -> str:
    args = ""
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        args = ", ".join(a.arg for a in node.args.posonlyargs + node.args.args + node.args.kwonlyargs)
    first = (ast.get_docstring(node) or "").split("\n\n")[0].replace("\n", " ").strip()
    return f"{rel} {qual}({args})\n{first}"[: opts()["doc_chars"]]


def definitions(source: str, rel: str) -> list[dict]:
    """Every function and class with its qualified name (Class.method), first line and candidate text."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []
    out: list[dict] = []

    def walk(node: ast.AST, prefix: str) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                qual = f"{prefix}{child.name}"
                out.append({"file": rel, "name": qual, "line": child.lineno, "text": _doc(rel, qual, child)})
                walk(child, f"{qual}.")
            else:
                walk(child, prefix)
    walk(tree, "")
    return out


def candidates(version: str) -> list[dict]:
    path = config.cache_dir("locate") / f"defs-{version}.json"
    if not path.exists():
        rows: list[dict] = []
        with zipfile.ZipFile(_wheel(version)) as zf:
            for name in sorted(zf.namelist()):
                if product_file(name):
                    rows += definitions(io.TextIOWrapper(zf.open(name), encoding="utf-8", errors="replace").read(), name)
        path.write_text(json.dumps(rows))
    return json.loads(path.read_text())


# ---------------------------------------------------------------- frozen set

def _set_rows() -> list[tuple[str, dict]]:
    ev = config.ROOT / "eval"
    rows: list[tuple[str, dict]] = []
    for name in opts()["sets"]:
        data = json.loads((ev / name).read_text())
        if isinstance(data, dict):
            by_number = {r["number"]: r for r in json.loads((ev / "candidates.json").read_text())}
            data = [by_number[n] for n in data["fixed"]]
        rows += [(name, r) for r in data]
    return rows


def build(stamp: str | None = None) -> dict:
    """Freeze the issues whose closing PR changed a product file that exists in the reported release's wheel."""
    stamp = stamp or time.strftime("%Y%m%d", time.gmtime())
    out_path = config.ROOT / "eval" / f"locate-{stamp}.json"
    if out_path.exists():
        raise SystemExit(f"{out_path} is frozen; a new set needs a new file name")
    rows = _set_rows()
    prs = closing_prs([r["number"] for _, r in rows])
    kept, skipped = [], Counter()
    for src, r in rows:
        merged = [p for p in prs[r["number"]] if p["merged"]]
        files = truth_files(merged)
        present = {c["file"] for c in candidates(r["reported_version"])}
        if not merged:
            skipped["no merged pull request linked as closing the issue"] += 1
        elif not files:
            skipped["closing pull request changed no non-test .py file under pandas/"] += 1
        elif not set(files) & present:
            skipped["changed files are not in the reported release (new files)"] += 1
        else:
            kept.append({"number": r["number"], "set": src, "title": r["title"], "created_at": r["created_at"],
                         "reported_version": r["reported_version"], "closing_prs": [p["number"] for p in merged],
                         "truth_files": [f for f in files if f in present]})
    out_path.write_text(json.dumps(kept, indent=1) + "\n")
    frozen_path = config.ROOT / "eval" / "FROZEN.json"
    fz = json.loads(frozen_path.read_text())
    fz["locate"] = {"file": out_path.name, "sha256": hashlib.sha256(out_path.read_bytes()).hexdigest(), "n": len(kept),
                    "frozen_at": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()) + ", before any locate run"}
    frozen_path.write_text(json.dumps(fz, indent=1) + "\n")
    return {"file": out_path.name, "issues": len(rows), "kept": len(kept), "skipped": dict(skipped)}


# ---------------------------------------------------------------- ranking

def _vectors(rows: list[dict]) -> np.ndarray:
    """Unit vectors for candidate texts; cached by text sha1, so definitions unchanged across releases are encoded once."""
    store = config.cache_dir("locate") / f"vectors-{sie.mode()}"
    store.mkdir(exist_ok=True)
    keys = [hashlib.sha1(r["text"].encode()).hexdigest() for r in rows]
    missing = sorted({k for k in keys if not (store / f"{k}.npy").exists()})
    text = {k: r["text"] for k, r in zip(keys, rows)}
    b = opts()["encode_batch"]
    for i in range(0, len(missing), b):
        chunk = missing[i:i + b]
        for k, v in zip(chunk, sie.encode([text[k] for k in chunk])):
            v = np.array(v, dtype=np.float32)
            np.save(store / f"{k}.npy", v / (np.linalg.norm(v) + 1e-9))
    return np.vstack([np.load(store / f"{k}.npy") for k in keys])


def file_order(def_order: list[int], rows: list[dict]) -> list[str]:
    """Files in the order of their best-ranked definition."""
    seen: dict[str, None] = {}
    for i in def_order:
        seen.setdefault(rows[i]["file"], None)
    return list(seen)


def rank_issue(query: str, rows: list[dict], mat: np.ndarray, bm: dupeval.BM25) -> dict:
    """File orders per arm plus the best definitions behind each file (for the 'Likely location' lines)."""
    o = opts()
    bms = bm.scores(dupeval.tokens(query))
    q = np.array(sie.encode([query])[0], dtype=np.float32)
    cos = mat @ (q / (np.linalg.norm(q) + 1e-9))
    by_cos = list(np.argsort(-cos, kind="stable"))
    enc_files = file_order(by_cos, rows)
    top = enc_files[: o["rerank_files"]]
    best: dict[str, list[int]] = {f: [] for f in top}
    for i in by_cos:
        lst = best.get(rows[i]["file"])
        if lst is not None and len(lst) < o["rerank_defs"]:
            lst.append(int(i))
    docs = [(f + "\n" + "\n".join(rows[i]["text"] for i in best[f]))[: o["rerank_doc_chars"]] for f in top]
    scored = sie.score(query, docs)
    reranked = [top[int(s["item_id"].lstrip("d"))] for s in scored]
    order = {"bm25": file_order(list(np.argsort(-bms, kind="stable")), rows), "sie-encode": enc_files,
             "sie-score": reranked + [f for f in enc_files if f not in reranked]}
    where = {f: list(dict.fromkeys(rows[i]["name"] for i in best.get(f, []))) for f in reranked}  # @overload repeats a name
    return {"order": order, "where": where, "score": {top[int(s["item_id"].lstrip("d"))]: round(float(s["score"]), 3)
                                                       for s in scored}}


def file_rank(truth: list[str], order: list[str]) -> int | None:
    ranks = [order.index(f) + 1 for f in truth if f in order]
    return min(ranks) if ranks else None


def _issue_query(number: int) -> str:
    issue = issues.fetch(number)
    return triage.clean_text(issue["title"], issue.get("body") or "", opts()["query_chars"])


def _index(version: str, cache: dict) -> tuple[list[dict], np.ndarray, dupeval.BM25]:
    if version not in cache:
        rows = candidates(version)
        k1, b = config.load()["dup_eval"]["bm25_k1"], config.load()["dup_eval"]["bm25_b"]
        cache[version] = (rows, _vectors(rows), dupeval.BM25([dupeval.tokens(r["text"]) for r in rows], k1, b))
    return cache[version]


def run(stamp: str | None = None) -> Path:
    ev = config.ROOT / "eval"
    set_file = max(ev.glob("locate-*.json"))
    items = json.loads(set_file.read_text())
    out = ev / "results" / (stamp or set_file.stem)
    out.mkdir(parents=True, exist_ok=True)
    log = out / "sie-calls.jsonl"
    log.unlink(missing_ok=True)
    os.environ["BROKENSINCE_SIE_LOG"] = str(log)
    cache: dict = {}
    per = []
    for it in items:
        rows, mat, bm = _index(it["reported_version"], cache)
        r = rank_issue(_issue_query(it["number"]), rows, mat, bm)
        per.append({"number": it["number"], "reported_version": it["reported_version"], "truth_files": it["truth_files"],
                    "files_in_release": len({x["file"] for x in rows}), "definitions": len(rows),
                    "rank": {a: file_rank(it["truth_files"], r["order"][a]) for a in ARMS},
                    "top": {a: r["order"][a][: opts()["show"]] for a in ARMS}, "where": r["where"], "score": r["score"]})
    calls = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    usage: Counter = Counter()
    for c in calls:
        usage.update({k: v for k, v in (c.get("usage") or {}).items() if isinstance(v, (int, float))})
    ks = opts()["paired_k"]
    res = {"set": set_file.name, "sha256": hashlib.sha256(set_file.read_bytes()).hexdigest(), "n": len(per),
           "sie_mode": sie.mode(), "models": {k: sie.models()[k] for k in ("encode", "score")},
           "rerank_files": opts()["rerank_files"], "issues": per,
           "arms": {a: {f"hits@{k}": sum(1 for p in per if p["rank"][a] and p["rank"][a] <= k) for k in ks} for a in ARMS},
           "sie_calls": {"count": len(calls), "failed": sum(1 for c in calls if not c.get("ok")), "usage": dict(usage)}}
    res["paired"] = paired(per, ks)
    (out / "results.json").write_text(json.dumps(res, indent=1) + "\n")
    (out / "summary.md").write_text(summary_md(res))
    (out / "paired.md").write_text(paired_md(res))
    return out


def paired(per: list[dict], ks: list[int]) -> list[dict]:
    rows = []
    for arm, other in (("sie-score", "bm25"), ("sie-encode", "bm25"), ("sie-score", "sie-encode")):
        for k in ks:
            hit = {a: {p["number"] for p in per if p["rank"][a] and p["rank"][a] <= k} for a in (arm, other)}
            b, c = sorted(hit[arm] - hit[other]), sorted(hit[other] - hit[arm])
            rows.append({"arm": arm, "against": other, "k": k, "arm_hits": len(hit[arm]), "against_hits": len(hit[other]),
                         "only_arm": b, "only_against": c, "p": control2.mcnemar_exact(len(b), len(c))})
    return rows


def summary_md(res: dict) -> str:
    n, ks = res["n"], opts()["paired_k"]
    lines = ["# Where is the bug? File ranking on its own (no Claude call)", "",
             f"Set: `eval/{res['set']}` (sha256 `{res['sha256'][:12]}…`), n = {n}. Ground truth = the non-test `.py` files under "
             "`pandas/` changed by the merged pull request GitHub links as closing the issue. Candidates = every function and "
             "class in the pandas wheel of the reported release. A hit at k = a ground-truth file ranked within the top k. "
             f"SIE mode {res['sie_mode']}: Encode `{res['models']['encode']}`, Score `{res['models']['score']}` over the top "
             f"{res['rerank_files']} files by Encode.", "",
             "| Arm | " + " | ".join(f"file in top {k}" for k in ks) + " |", "|---|" + "---|" * len(ks)]
    for a in ARMS:
        lines.append(f"| {NAMES[a]} | " + " | ".join(f"{res['arms'][a][f'hits@{k}']}/{n}" for k in ks) + " |")
    c = res["sie_calls"]
    lines += ["", f"SIE calls in this run: {c['count']} ({c['failed']} failed); usage {json.dumps(c['usage'])}. "
              "Paired test: `paired.md`.", ""]
    return "\n".join(lines)


def p_text(p: float) -> str:
    return "< 0.0001" if p < 0.0001 else f"{p:.4f}"


def paired_md(res: dict) -> str:
    lines = ["# Where is the bug? Paired by issue (exact McNemar, two-sided)", "",
             f"From `results.json` in this folder (set `eval/{res['set']}`), n = {res['n']}. Only the issues where exactly one "
             "arm ranked a ground-truth file within the top k decide the test.", "",
             "| Arm | against | k | arm hits | against hits | only arm | only against | exact McNemar p |",
             "|---|---|---|---|---|---|---|---|"]
    for r in res["paired"]:
        lines.append(f"| {NAMES[r['arm']]} | {NAMES[r['against']]} | {r['k']} | {r['arm_hits']}/{res['n']} | "
                     f"{r['against_hits']}/{res['n']} | {len(r['only_arm'])} | {len(r['only_against'])} | {p_text(r['p'])} |")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- product line

def likely_location(number: int, version: str) -> list[dict]:
    """Top files by SIE Encode + Score for one issue, each with its best definitions (the CLI 'Likely location' lines)."""
    rows, mat, bm = _index(version, {})
    r = rank_issue(_issue_query(number), rows, mat, bm)
    return [{"file": f, "where": r["where"].get(f, []), "score": r["score"].get(f)}
            for f in r["order"]["sie-score"][: opts()["show"]]]


def recorded(number: int) -> dict | None:
    """The issue's row in the newest locate run, or None (the case page reads this; no SIE call)."""
    run = max((config.ROOT / "eval" / "results").glob("locate-*/results.json"), default=None)
    if run is None:
        return None
    return next((p for p in json.loads(run.read_text())["issues"] if p["number"] == number), None)


# ---------------------------------------------------------------- case pages outside the measured set

def _newest(pattern: str) -> Path | None:
    return max((config.ROOT / "eval" / "results").glob(pattern), default=None)


def page_version(primary: dict, number: int) -> tuple[str, str]:
    """The release to search for one case page: the one the run recorded, else the newest release before the issue opened."""
    known = versions.releases()
    if primary.get("reported_version") in known:
        return primary["reported_version"], "reported"
    opened = issues.fetch(number).get("created_at") or ""
    return (versions.last_release_before(opened) or known[-1]), "newest_before_issue"


def pages(stamp: str | None = None) -> Path:
    """'Likely location' for every case page whose issue is not in the measured set (SIE Encode + Score only; there is
    no merged fix to compare against, so no hit is counted). Writes eval/results/<pages_prefix>-<stamp>/results.json."""
    from . import report
    measured = {p["number"] for p in json.loads(_newest("locate-*/results.json").read_text())["issues"]}
    o = opts()
    out = config.ROOT / "eval" / "results" / f"{o['pages_prefix']}-{stamp or time.strftime('%Y%m%d', time.gmtime())}"
    out.mkdir(parents=True, exist_ok=True)
    log = out / "sie-calls.jsonl"
    log.unlink(missing_ok=True)
    os.environ["BROKENSINCE_SIE_LOG"] = str(log)
    cache: dict = {}
    rows = []
    for n, runs in sorted(report.case_pages().items()):
        if n in measured:
            continue
        version, source = page_version(report.primary(runs), n)
        cands, mat, bm = _index(version, cache)
        r = rank_issue(_issue_query(n), cands, mat, bm)
        top = r["order"]["sie-score"][: o["show"]]
        rows.append({"number": n, "reported_version": version, "version_source": source, "top": top,
                     "where": {f: r["where"].get(f, []) for f in top}, "score": {f: r["score"][f] for f in top if f in r["score"]}})
    calls = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    usage: Counter = Counter()
    for c in calls:
        usage.update({k: v for k, v in (c.get("usage") or {}).items() if isinstance(v, (int, float))})
    res = {"what": "Likely location for case pages outside the measured locate set; SIE Encode + Score, no Claude, no ground truth",
           "measured_run": _newest("locate-*/results.json").parent.name, "n": len(rows), "sie_mode": sie.mode(),
           "models": {k: sie.models()[k] for k in ("encode", "score")}, "issues": rows,
           "sie_calls": {"count": len(calls), "failed": sum(1 for c in calls if not c.get("ok")), "usage": dict(usage)}}
    (out / "results.json").write_text(json.dumps(res, indent=1) + "\n")
    (out / "summary.md").write_text(pages_md(res))
    return out


def pages_md(res: dict) -> str:
    lines = ["# Likely location on the other case pages (no Claude call, no ground truth)", "",
             f"{res['n']} case pages whose issue is not in the measured set (`{res['measured_run']}`): open queue, controls, "
             "issues without a merged fix. The ranking is the measured SIE Encode + SIE Score arm; no hit is counted here. "
             "`version` = the release the run recorded, or (`*`) the newest release before the issue was opened.", "",
             "| Issue | version | first file | SIE Score |", "|---|---|---|---|"]
    for r in res["issues"]:
        f = r["top"][0] if r["top"] else ""
        lines.append(f"| #{r['number']} | {r['reported_version']}{'' if r['version_source'] == 'reported' else ' *'} | "
                     f"`{f}` | {r['score'].get(f, '')} |")
    c = res["sie_calls"]
    lines += ["", f"SIE calls in this run: {c['count']} ({c['failed']} failed); usage {json.dumps(c['usage'])}.", ""]
    return "\n".join(lines)


def page_row(number: int) -> dict | None:
    """The issue's row in the newest likely-* run, or None (case pages outside the measured set; no SIE call)."""
    run = _newest(f"{opts()['pages_prefix']}-*/results.json")
    if run is None:
        return None
    return next((p for p in json.loads(run.read_text())["issues"] if p["number"] == number), None)
