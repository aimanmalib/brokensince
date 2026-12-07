"""Site page for this week's queue (J7): eval/results/open-<date>/ → open.html (+ ms/open.html) and one case page per report.

Every figure comes from the committed results.json that `brokensince open summary` writes; nothing is recounted here."""

from __future__ import annotations

import json
from pathlib import Path

from . import config
from .report import esc, t


def latest() -> Path | None:
    runs = sorted(p.parent for p in (config.ROOT / "eval" / "results").glob("open-*/results.json"))
    return runs[-1] if runs else None


def load_results(root: Path | None = None) -> dict[int, dict[str, dict]]:
    """Per-issue result files as case-page runs under the key 'open-B' (action log attached, like the other runs)."""
    root = root or latest()
    out: dict[int, dict[str, dict]] = {}
    if root is None:
        return out
    for path in sorted((root / "open-B").glob("*.json")):
        r = json.loads(path.read_text())
        log = path.with_suffix(".actions.jsonl")
        r["_actions"] = [json.loads(x) for x in log.read_text().splitlines() if x.strip()] if log.exists() else []
        r["_key"] = "open-B"
        out[r["issue"]] = {"open-B": r}
    return out


def summary(root: Path | None = None) -> dict | None:
    root = root or latest()
    return json.loads((root / "results.json").read_text()) if root else None


def _counts(s: dict, loc: dict) -> str:
    return t(loc, "open_counts", ran=s["ran"], n=s["n"], rep=s["reproduced"], dated=s["dated"], old=s["broken_before_range"],
             stopped=s["stopped"])


def index_section(loc: dict) -> str:
    s = summary()
    if not s:
        return ""
    return (f'<section id="queue"><h2>{t(loc, "open_title")}</h2><p>{_counts(s, loc)}</p>'
            f'<p><a href="open.html">{t(loc, "open_link")}</a></p></section>')


def outcome(x: dict, loc: dict) -> str:
    if x["reproduced"]:
        return t(loc, "open_reproduced", rep=x["reported_version"])
    key = f"open_stop_{x['stop']}"
    return t(loc, key) if key in loc else esc(x["stop"])


def since(x: dict, loc: dict) -> str:
    if x["first_broken"]:
        return t(loc, "open_first_broken", broke=x["first_broken"])
    if x["bisect"] == "broken_before_range":
        return t(loc, "open_before_range", oldest=x.get("oldest_tested") or "?")
    return "—"


def _pr_link(n: int) -> str:
    return f'<a href="https://github.com/{config.load()["target"]["repo"]}/pull/{n}">#{n}</a>'


def next_cell(r: dict | None, loc: dict) -> str:
    """'Since then on GitHub' for one report: a linked PR is 'a fix is open', never a confirmation (JC14)."""
    if not r or not r.get("kind"):
        return "—"
    prs = [p for p in r["prs"] if (p["state"] == "OPEN" if r["kind"] == "fix_open" else p["merged"])]
    links = ", ".join(_pr_link(p["number"]) for p in prs)
    text = esc(loc[f"open_next_{r['kind']}"]).replace("{prs}", links)   # links are HTML; the locale text is escaped
    if any(p["by_reporter"] for p in prs):
        text += f' <span class="title">{t(loc, "open_next_by_reporter")}</span>'
    return text


def next_counts(f: dict, loc: dict) -> str:
    r, s = f["counts"]["reproduced"], f["counts"]["stopped"]
    return t(loc, "open_next_counts", read_at=f["read_at"], rep=r["n"], rep_fix=r["fix_open"] + r["fix_merged"],
             rep_closed=r["closed"], rep_none=r["none"], stop=s["n"], stop_fix=s["fix_open"] + s["fix_merged"])


def body(loc: dict) -> str:
    s = summary()
    if not s:
        return ""
    from . import followup
    f = followup.latest()
    nxt = {r["issue"]: r for r in f["issues"]} if f else {}
    reasons = "".join(f'<li>{t(loc, "open_stop_" + k) if "open_stop_" + k in loc else esc(k)}: {v}</li>'
                      for k, v in s["stop_reasons"].items())
    rows = "".join(f'<tr><td><a href="case/{x["issue"]}.html">#{x["issue"]}</a><span class="title">{esc(x["title"])}</span></td>'
                   f'<td>{outcome(x, loc)}</td><td>{since(x, loc)}</td>'
                   + (f'<td>{next_cell(nxt.get(x["issue"]), loc)}</td>' if f else "") + '</tr>' for x in s["issues"])
    return (f'<p class="back"><a href="index.html">{t(loc, "case_back")}</a></p><h1>{t(loc, "open_title")}</h1>'
            f'<p class="lede">{t(loc, "open_lede", n=s["n"], queue=s["queue"])}</p><p>{_counts(s, loc)}</p>'
            + (f'<h2>{t(loc, "open_col_next")}</h2><p>{next_counts(f, loc)}</p>' if f else "")
            + (f'<h2>{t(loc, "open_reasons_title")}</h2><ul>{reasons}</ul>' if reasons else "")
            + f'<div class="scroll"><table class="cases"><thead><tr><th scope="col">{t(loc, "col_issue")}</th>'
            f'<th scope="col">{t(loc, "open_col_outcome")}</th><th scope="col">{t(loc, "col_since")}</th>'
            + (f'<th scope="col">{t(loc, "open_col_next")}</th>' if f else "") + '</tr></thead>'
            f'<tbody>{rows}</tbody></table></div>'
            + f'<p class="note">{t(loc, "open_note", usd=s["sie_usd"], path="eval/results/" + s["queue"].removesuffix(".json") + "/summary.md")}</p>')
