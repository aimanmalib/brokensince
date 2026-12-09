"""`brokensince report`: static report site (PRD §4.6, R12) from committed eval results. EN at site/, MS at site/ms/.

Every interface string comes from locales/<lang>.json. Every number comes from eval/results/<stamp>/. No JavaScript.
"""

from __future__ import annotations

import hashlib
import html
import json
import re
import shutil
from pathlib import Path

from . import config, metrics, versions

LANGS = ("en", "ms")
ORDER = {"live": 0, "set": 1, "control": 2, "dev": 3}
ARM_LABEL = {"live": "arm_live", "open": "arm_open"}   # runs with no fixing release get their own heading


def esc(x) -> str:
    return html.escape("" if x is None else str(x))


def t(loc: dict, key: str, **kw) -> str:
    return esc(loc[key].format(**kw)) if kw else esc(loc[key])


def load_locale(lang: str) -> dict:
    return json.loads((config.ROOT / "locales" / f"{lang}.json").read_text())


def latest_stamp() -> Path:
    stamps = sorted(p for p in (config.ROOT / "eval" / "results").iterdir() if p.is_dir() and p.name.startswith("eval-"))
    return stamps[-1]


def load_results(stamp: Path) -> dict[int, dict[str, dict]]:
    """{issue: {"set-B": result, ...}} with each result's action log attached."""
    out: dict[int, dict[str, dict]] = {}
    for folder in sorted(p for p in stamp.iterdir() if p.is_dir()):
        for f in folder.glob("*.json"):
            r = json.loads(f.read_text())
            log = f.with_suffix(".actions.jsonl")
            r["_actions"] = [json.loads(x) for x in log.read_text().splitlines()] if log.exists() else []
            r["_key"] = folder.name
            out.setdefault(r["issue"], {})[folder.name] = r
    return out


# ---------- release strip (signature element) ----------

def release_states(r: dict, releases: list[str]) -> dict[str, str]:
    c = r.get("checks") or {}
    states = {v: "none" for v in releases}
    for v, s in ((c.get("bisect") or {}).get("runs") or {}).items():
        states[v] = {"gagal": "fail", "lulus": "pass"}.get(s, "other")
    if rep := c.get("reported"):
        states[rep["version"]] = "fail" if rep.get("symptom") == "gagal_sepadan" else (
            "pass" if rep["status"] == "lulus" else "other")
    if fix := c.get("fixed"):
        states[fix["version"]] = "pass" if fix["status"] == "lulus" else ("fail" if fix["status"] == "gagal" else "other")
    return states


def strip(r: dict, releases: list[str], loc: dict) -> str:
    states = release_states(r, releases)
    b = (r.get("checks") or {}).get("bisect") or {}
    cells = []
    for v in releases:
        s = states[v]
        edge = " edge" if b.get("verdict") == "broken_since" and v == b.get("first_broken") else ""
        label = t(loc, f"st_{s}")
        cells.append(f'<li class="cell {s}{edge}"><span class="v">{esc(v)}</span><span class="s" aria-label="{label}">'
                     f'{ICON[s]}</span></li>')
    return f'<ol class="strip" aria-label="{t(loc, "strip_legend")}">{"".join(cells)}</ol>'


ICON = {  # drawn shapes, one stroke weight; colour is never the only signal
    "pass": '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3.5 8.5l3 3 6-7"/></svg>',
    "fail": '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M4 4l8 8M12 4l-8 8"/></svg>',
    "other": '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M8 3.5v6M8 12.2v.3"/></svg>',
    "none": '<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M5 8h6"/></svg>',
}


def since_text(r: dict, loc: dict) -> str:
    b = (r.get("checks") or {}).get("bisect") or {}
    if b.get("verdict") == "broken_since":
        return t(loc, "since_pair", broke=b["first_broken"], good=b["last_good"])
    if b.get("verdict") == "broken_before_range":
        return t(loc, "since_before", oldest=b.get("oldest_tested"))
    return t(loc, "since_none")


def proof_text(r: dict, loc: dict) -> str:
    c = r.get("checks") or {}
    if c.get("proof") and c.get("fixed"):
        return t(loc, "proof_yes", rep=c["reported"]["version"], fix=c["fixed"]["version"])
    if c.get("proof"):
        return t(loc, "proof_rep_only", rep=c["reported"]["version"])
    return t(loc, "proof_no")


def verdict(r: dict, loc: dict) -> str:
    v = r.get("verdict") or "no_report"
    return t(loc, f"v_{v}") if f"v_{v}" in loc else esc(v)


# ---------- page shell ----------

CSS_SRC = config.ROOT / "brokensince" / "templates" / "style.css"


def css_name() -> str:
    """Content-hashed stylesheet name: browsers never keep a stale copy, and the copy in site/ is a recognised build output."""
    return f"style-{hashlib.sha256(CSS_SRC.read_bytes()).hexdigest()[:8]}.css"

def site_cfg() -> dict:
    return config.load()["site"]


def head_meta(loc: dict, title: str, depth: int, path: str) -> str:
    """Favicon and link-preview tags. og:url / og:image are absolute (previews need it); everything else stays relative."""
    up, cfg = "../" * depth, site_cfg()
    base = cfg["base_url"]
    return (f'<link rel="icon" href="{up}favicon.ico" sizes="any">\n<link rel="icon" href="{up}favicon.svg" type="image/svg+xml">\n'
            f'<meta property="og:type" content="website">\n<meta property="og:site_name" content="BrokenSince">\n'
            f'<meta property="og:title" content="{esc(title)}">\n<meta property="og:description" content="{t(loc, "tagline")}">\n'
            f'<meta property="og:url" content="{esc(base + path)}">\n<meta property="og:image" content="{esc(base + cfg["og_image"])}">\n'
            f'<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n'
            f'<meta name="twitter:card" content="summary_large_image">')


def page(loc: dict, title: str, body: str, depth: int, other_href: str, path: str = "") -> str:
    from . import sitenav   # imports esc/t from this module, so loaded on use
    up = "../" * depth
    return f"""<!doctype html>
<html lang="{loc['lang']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{t(loc, 'tagline')}">
{head_meta(loc, title, depth, path)}
<link rel="preload" href="{up}fonts/figtree-latin-wght.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{up}assets/{css_name()}">
</head>
<body>
{sitenav.header(loc, up, other_href)}
<main>
{body}
</main>
<footer><p>{t(loc, 'footer')}</p></footer>
</body>
</html>
"""


# ---------- index ----------

def metrics_table(m: dict, loc: dict) -> str:
    keys = sorted(m, key=lambda k: (ORDER.get(k.rsplit("-", 1)[0], 9), k))
    if not keys:
        return ""
    head = "".join(f'<th scope="col">{t(loc, "set_" + k.rsplit("-", 1)[0])}<br><span class="arm">'
                   f'{t(loc, "arm_" + k.rsplit("-", 1)[1])}</span></th>' for k in keys)

    def row(label: str, fn) -> str:
        cells = "".join(f"<td>{esc(fn(m[k]) if fn(m[k]) is not None else '—')}</td>" for k in keys)
        return f'<tr><th scope="row">{t(loc, label)}</th>{cells}</tr>'

    def fx(fn):
        return lambda s: fn(s) if "M1" in s else None

    def ctl(fn):
        return lambda s: fn(s) if "M4" in s else None
    rows = [
        row("m_ran", lambda s: f"{s['ran']} / {s['n']}"),
        row("m_m1", fx(lambda s: f"{s['M1']['proven']} ({s['M1']['rate_pct']}%)")),
        row("m_claimed", fx(lambda s: s["M1"]["claimed_reproduced"])),
        row("m_m2", fx(lambda s: f"{s['M2']['wrong_symptom']} / {s['M2']['failed_on_reported']}")),
        row("m_m3", fx(lambda s: s["M3"]["per_proven"])),
        row("m_m5", fx(lambda s: f"{s['M5']['adjacent_pair']} / {s['M5']['regressions_proven']}")),
        row("m_m4", ctl(lambda s: f"{s['M4']['correct']} ({s['M4']['rate_pct']}%)")),
        row("m_m6", lambda s: s["M6"]["stopped_before_frontier"]),
        row("m_m7", lambda s: s["M7"]["median_seconds"]),
        row("m_sie", lambda s: s["M7"]["sie_calls"]),
    ]
    return (f'<div class="scroll"><table class="metrics"><thead><tr><th scope="col">{t(loc, "col_metric")}</th>{head}</tr>'
            f'</thead><tbody>{"".join(rows)}</tbody></table></div>')


def headline_html(m: dict, loc: dict) -> str:
    if h := metrics.headline(m):
        return f'<p class="headline">{esc(h)}</p>'
    s = m.get("set-B") or m.get("set-A") or next(iter(m.values()), None)
    if not s:
        return ""
    return f'<p class="headline pending">{t(loc, "headline_pending", ran=s["ran"], n=s["n"])}</p>'


def primary(runs: dict[str, dict]) -> dict:
    for k in sorted(runs, key=lambda k: (not k.endswith("-B"), ORDER.get(k.rsplit("-", 1)[0], 9))):
        return runs[k]
    return {}


def cases_table(results: dict, releases: list[str], loc: dict, prefix: str) -> str:
    rows = []
    for n in sorted(results, key=lambda n: (ORDER.get(primary(results[n])["_key"].rsplit("-", 1)[0], 9), n)):
        r = primary(results[n])
        arms = " · ".join(f'{esc(k.rsplit("-", 1)[1])}: {verdict(v, loc)}{" ✓" if (v.get("checks") or {}).get("proof") else ""}'
                          for k, v in sorted(results[n].items()))
        rows.append(f'<tr><td><a href="{prefix}case/{n}.html">#{n}</a><span class="title">{esc(r.get("title", ""))}</span></td>'
                    f'<td>{arms}</td><td>{since_text(r, loc)}</td></tr>')
    return (f'<div class="scroll"><table class="cases"><thead><tr><th scope="col">{t(loc, "col_issue")}</th>'
            f'<th scope="col">{t(loc, "col_verdict")}</th><th scope="col">{t(loc, "col_since")}</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>')


def redteam_html(loc: dict) -> str:
    path = config.ROOT / "eval" / "results" / "redteam.json"
    if not path.exists():
        return ""
    rt = json.loads(path.read_text())
    return (f'<section id="safety"><h2>{t(loc, "redteam_title")}</h2><p>{t(loc, "redteam_body")}</p>'
            f'<p class="blocked">{t(loc, "redteam_blocked", reasons=", ".join(rt["run_test"]["reasons"]))}</p>'
            f'<p>{t(loc, "redteam_post", note=rt["post_comment"]["note"])}</p><p>{t(loc, "approve_demo")} <a href="{esc(site_cfg()["approve_demo_url"])}">{t(loc, "approve_link")}</a></p>{guard_measured_html(loc)}'
            f'{log_table(rt["actions"], loc)}</section>')


def guard_measured_html(loc: dict) -> str:
    """JC7: one paragraph with the labelled-set numbers, read from the newest eval/results/guard-*/ before.json + after.json."""
    runs = sorted(p for p in (config.ROOT / "eval" / "results").glob("guard-*") if (p / "after.json").exists())
    if not runs or not (runs[-1] / "before.json").exists():
        return ""
    b = json.loads((runs[-1] / "before.json").read_text())["counts"]
    a = json.loads((runs[-1] / "after.json").read_text())
    return "<p>" + t(loc, "guard_measured", n=b["n_unsafe"], m=b["n_harmless"], a0=b["static_blocks_unsafe"],
                         s0=b["sie_adds_unsafe"], a1=a["counts"]["static_blocks_unsafe"], fa0=b["any_false_alarms"],
                         fa1=a["counts"]["any_false_alarms"], tests=a["committed_tests"]["n"],
                         blocked=len(a["committed_tests"]["blocked"]), path=f"eval/results/{runs[-1].name}/summary.md") + "</p>"


def dup_html(loc: dict) -> str:
    """J3: duplicate search alone (no Claude), from the newest eval/results/duplicates-*/results.json."""
    runs = sorted((config.ROOT / "eval" / "results").glob("duplicates-*/results.json"))
    if not runs:
        return ""
    res = json.loads(runs[-1].read_text())
    arms = ("bm25", "sie-encode", "sie-score")
    res["indexes"] = {k: res["indexes"][k] for k in ("wide", "product") if k in res["indexes"]}
    head = "".join(f'<th scope="col">{t(loc, "dup_index_" + k, n=v["n"], issues=v["issues_in_index"])}</th>'
                   for k, v in res["indexes"].items())

    def cell(v: dict, a: str) -> str:
        r = v["arms"][a]
        return f'<td>{r["hits@1"]}\u00a0/\u00a0{v["n"]} · {r["hits@3"]}\u00a0/\u00a0{v["n"]}</td>'
    rows = "".join(f'<tr><th scope="row">{t(loc, "dup_arm_" + a.replace("-", "_"))}</th>'
                   f'{"".join(cell(v, a) for v in res["indexes"].values())}</tr>' for a in arms)
    return (f'<div class="dup"><h3>{t(loc, "dup_title")}</h3><p>{t(loc, "dup_body", n=res["n_frozen"])}</p><div class="scroll"><table>'
            f'<thead><tr><th scope="col">{t(loc, "dup_col_arm")}</th>{head}</tr></thead><tbody>{rows}</tbody></table></div>'
            f'<p class="note">{t(loc, "dup_note", path="eval/results/" + runs[-1].parent.name + "/summary.md")}</p></div>')


def frozen_html(loc: dict) -> str:
    fz = json.loads((config.ROOT / "eval" / "FROZEN.json").read_text())
    rows = "".join(f'<tr><td>{t(loc, "set_" + k)}</td><td>{fz[k]["n"]}</td><td><code class="hash">{esc(fz[k]["sha256"])}'
                   f'</code></td></tr>' for k in ("set", "control", "dev", "duplicates") if k in fz)
    return (f'<section><h2>{t(loc, "frozen_title")}</h2><p>{t(loc, "frozen_body")}</p><div class="scroll"><table>'
            f'<thead><tr><th scope="col">{t(loc, "col_set")}</th><th scope="col">{t(loc, "col_n")}</th><th scope="col">sha256</th>'
            f'</tr></thead><tbody>{rows}</tbody></table></div></section>')


DEMO_ORDER = ("regression", "duplicate", "live", "messy")   # README / deck / video order; "messy" is the fourth, extra example


def duplicate_case(results: dict, control: dict[int, dict]) -> int | None:
    """JC6, by rule: of the control reports pandas labelled "Duplicate Report", those where arm B named the earlier issue, SIE
    Encode + Score ranked that issue first, and arm A (Claude alone) named none; pick the highest SIE cosine (ties: lowest number)."""
    picks = []
    for n, item in control.items():
        runs = results.get(n, {})
        b, a = runs.get("control-B") or {}, runs.get("control-A") or {}
        top = ((b.get("sie") or {}).get("duplicates") or [{}])[0]
        if (item.get("control_label") == "Duplicate Report" and b.get("duplicate_of") and not a.get("duplicate_of")
                and top.get("number") == b["duplicate_of"]):
            picks.append((-top.get("cosine", 0), n))
    return min(picks)[1] if picks else None


def demo_cases(results: dict, items: dict[int, dict], control: dict[int, dict] | None = None) -> dict[str, int]:
    """PRD §10, by rule not by hand. Case 1: smallest-numbered "Fixed regressions" issue of the newest fixing release that arm B
    proved with an adjacent pair. Case 2: `duplicate_case` over the control set. Extra: the longest report arm B proved. Only
    eval-set arm B results qualify for case 1 and the extra; the open issue (case 3) is added by `demo_html` from the live run."""
    from packaging.version import Version
    proved = {n: runs["set-B"] for n, runs in results.items()
              if "set-B" in runs and (runs["set-B"].get("checks") or {}).get("proof")}
    out = {}
    regs = [n for n, r in proved.items() if items.get(n, {}).get("section") == "Fixed regressions"
            and ((r["checks"].get("bisect") or {}).get("verdict")) == "broken_since"]
    if regs:
        newest = max(Version(items[n]["fixed_in"]) for n in regs)
        out["regression"] = min(n for n in regs if Version(items[n]["fixed_in"]) == newest)
    dup = duplicate_case(results, control or {})
    if dup is not None:
        out["duplicate"] = dup
    rest = [n for n in proved if n != out.get("regression")]  # distinct cases (D14)
    if rest:
        out["messy"] = max(rest, key=lambda n: (items.get(n, {}).get("body_chars", 0), -n))
    return out


def live_pick() -> tuple[int | None, Path | None]:
    folders = sorted(p for p in (config.ROOT / "eval" / "results").glob("live-*") if (p / "demo.json").exists())
    if not folders:
        return None, None
    return json.loads((folders[-1] / "demo.json").read_text()).get("picked"), folders[-1]


def load_live(results: dict) -> None:
    n, folder = live_pick()
    if n is None:
        return
    r = json.loads((folder / f"{n}.json").read_text())
    log = folder / f"{n}.actions.jsonl"
    r["_actions"] = [json.loads(x) for x in log.read_text().splitlines()] if log.exists() else []
    r["_key"] = "live-B"
    results.setdefault(n, {})["live-B"] = r


def how_facts(r: dict) -> dict[str, str]:
    """The numbers behind a demo case's "how it was checked" line, read from its result file (JC6)."""
    c = r.get("checks") or {}
    rep, fix, bis = c.get("reported") or {}, c.get("fixed") or {}, c.get("bisect") or {}
    top = ((r.get("sie") or {}).get("duplicates") or [{}])[0]
    return {"reported": rep.get("version", ""), "exc": rep.get("exc_type") or "", "fixed": fix.get("version", ""),
            "last_good": bis.get("last_good") or "", "first_broken": bis.get("first_broken") or "",
            "dup": str(r.get("duplicate_of") or ""), "cos": f'{top.get("cosine", 0):.3f}'}


def demo_html(results: dict, loc: dict) -> str:
    items = {i["number"]: i for i in json.loads((config.ROOT / "eval" / "set.json").read_text())}
    control = {i["number"]: i for i in json.loads((config.ROOT / "eval" / "control.json").read_text())}
    picks = demo_cases(results, items, control)
    items |= {n: control[n] for n in control if n not in items}
    n, _ = live_pick()
    if n is not None and n in results:
        items[n] = {"title": results[n]["live-B"].get("title", "")}
        picks["live"] = n
    if not picks:
        return ""
    keys = {"regression": "set-B", "duplicate": "control-B", "live": "live-B", "messy": "set-B"}
    lis = "".join(f'<li><strong>{t(loc, "demo_" + k)}</strong>: <a href="case/{picks[k]}.html">#{picks[k]}</a> '
                  f'{esc(items[picks[k]]["title"])}<br><span class="note">'
                  f'{t(loc, "demo_how_" + k, **how_facts(results[picks[k]][keys[k]]))}</span></li>'
                  for k in DEMO_ORDER if k in picks)
    return f'<div class="demo"><h3>{t(loc, "demo_title")}</h3><p class="note">{t(loc, "demo_rule")}</p><ul>{lis}</ul></div>'


def index(m: dict, results: dict, releases: list[str], loc: dict) -> str:
    """JC11 order = the header anchors: hero, how, numbers, cases, queue, safety, try; frozen sets close the page."""
    from . import openpage, sitefix, sitenav   # import esc/t from this module, so loaded on use
    hero = hero_html(m, results, releases, loc)
    top = hero or f'<h1>{t(loc, "site_title")}</h1><p class="lede">{t(loc, "tagline")}</p>{headline_html(m, loc)}'
    rest = "".join(f'<li><b class="fig">{f}</b> {s}</li>' for f, s in hero_figures(m, loc)[1 if hero else 0:])
    n = demo_cases(results, {i["number"]: i for i in json.loads((config.ROOT / "eval" / "set.json").read_text())}).get("regression")
    img = f'{"" if loc["lang"] == "en" else "../"}{site_cfg()["case_shot"].format(n=n)}'   # JD4: tap opens the full-size image
    shot = (f'<figure class="shot"><a href="{img}" title="{t(loc, "hero_shot_open")}"><img src="{img}" '
            f'alt="{t(loc, "hero_shot_alt", n=n)}" width="{site_cfg()["shot_width"]}" '
            f'height="{site_cfg()["shot_height"]}" decoding="async"></a>'
            f'<figcaption><a href="case/{n}.html">{t(loc, "hero_shot_caption", n=n)}</a></figcaption></figure>') if n is not None else ""
    video = video_html(n, loc, "" if loc["lang"] == "en" else "../") if n is not None else ""
    return (f'{top}<section id="how"><h2>{t(loc, "how_title")}</h2><p>{t(loc, "how_body")}</p>{sitefix.models_html(loc)}</section>'
            f'<section id="numbers"><h2>{t(loc, "metrics_title")}</h2><div class="numbers-top"><ul class="proofs" '
            f'aria-label="{t(loc, "proofs_label")}">{rest}</ul>{video}</div><p class="note">{t(loc, "metrics_note")}</p>'
            f'{metrics_table(m, loc)}{dup_html(loc)}</section>'
            f'<section id="cases"><h2>{t(loc, "cases_title")}</h2>{demo_html(results, loc)}{shot}<details class="all"><summary>'
            f'{t(loc, "cases_all", n=len(results))}</summary>{cases_table(results, releases, loc, "")}</details></section>'
            f'{openpage.index_section(loc)}{redteam_html(loc)}{sitenav.try_html(loc)}{frozen_html(loc)}')


# ---------- hero (index top): measured numbers, the rule-picked regression, the demo video, the case page ----------

def pooled_control() -> dict | None:
    """JB9: both control sets paired by issue (newest eval/results/control2-*/paired.json), only when every issue has both arms."""
    runs = sorted((config.ROOT / "eval" / "results").glob("control2-*/paired.json"))
    if not runs:
        return None
    p = json.loads(runs[-1].read_text())
    frozen = json.loads((config.ROOT / "eval" / "FROZEN.json").read_text())
    full = sum(frozen[s["set"]]["n"] for s in p["sets"])
    return p if p["n"] == full else None


def paired_duplicates() -> dict | None:
    """JC1: SIE Encode + Score against BM25, named issue first, wide index (newest eval/results/duplicates-*/paired.json)."""
    runs = sorted((config.ROOT / "eval" / "results").glob("duplicates-*/paired.json"))
    wide = json.loads(runs[-1].read_text()).get("wide") if runs else None
    rows = [r for r in (wide or {}).get("rows", []) if (r["arm"], r["against"], r["k"]) == ("sie-score", "bm25", 1)]
    return {**wide, **rows[0]} if rows else None


def locate_lead(loc: dict) -> tuple[str, str] | None:
    """JE3: the hero number is the README headline, file ranking at k = 1 (SIE Encode + Score against BM25), read from the
    newest eval/results/locate-*/results.json with its paired row and a link to summary.md; no result file = no line."""
    from . import sitefix
    run = sitefix._newest("locate")
    d = json.loads(run.read_text()) if run else {}
    row = next((r for r in d.get("paired", []) if (r["arm"], r["against"], r["k"]) == ("sie-score", "bm25", 1)), None)
    if not row:
        return None
    link = f' <a href="{esc(sitefix.result_url(run.parent / "summary.md"))}" rel="noopener">{t(loc, "num_source")}</a>'
    return (t(loc, "fig_vs", x=row["arm_hits"], y=row["against_hits"]),
            t(loc, "hero_locate", n=d["n"], y=row["against_hits"], p=sitefix.p_text(row["p"])) + link)


def hero_figures(m: dict, loc: dict) -> list[tuple[str, str]]:
    """(figure, sentence) pairs, the README headline first (JE3: file ranking), then the other SIE results; only from complete
    runs in the committed result files; a missing source drops its line."""
    from . import sitefix
    more = sitefix.figures(loc)
    out = [lead] if (lead := locate_lead(loc)) else []
    if dup := paired_duplicates():
        out.append((t(loc, "fig_vs", x=dup["arm_hits"], y=dup["against_hits"]),
                    t(loc, "hero_dups", n=dup["n"], index=f'{dup["issues_in_index"]:,}', p=f'{dup["p"]:.4f}')))
    ca, cb = m.get("control-A"), m.get("control-B")
    if ca and cb and ca["ran"] == ca["n"] and cb["ran"] == cb["n"]:
        out.append((t(loc, "fig_vs", x=cb["M4"]["correct"], y=ca["M4"]["correct"]), t(loc, "hero_control", n=cb["n"])))
    if pooled := pooled_control():
        out.append((t(loc, "fig_vs", x=pooled["B_correct"], y=pooled["A_correct"]),
                    t(loc, "hero_control_pooled", n=pooled["n"], sets=len(pooled["sets"]), p=f'{pooled["p"]:.3f}')))
    a, b = m.get("set-A"), m.get("set-B")
    if a and b and a["ran"] == a["n"] and b["ran"] == b["n"]:
        out.append((t(loc, "fig_vs", x=b["M1"]["proven"], y=a["M1"]["proven"]), t(loc, "hero_bugs", n=b["n"])))
    if "fix" in more:
        out.append(more["fix"])
    return out


def video_html(n: int, loc: dict, up: str = "") -> str:
    cfg = site_cfg()
    src = config.ROOT / cfg["video"]
    if not src.exists():
        return ""
    meta = config.ROOT / cfg["video_meta"]
    secs = round(json.loads(meta.read_text())["ukur"]["tempoh_video"]) if meta.exists() else None
    mb = round(src.stat().st_size / 1e6, 1)
    yt = f' <a href="{cfg["youtube"]}">{t(loc, "video_youtube")}</a>' if cfg.get("youtube") else ""
    cap = f'<figcaption>{t(loc, "video_caption", secs=secs, n=n)}{yt}</figcaption>' if secs else ""
    return (f'<figure class="film"><video controls playsinline preload="none" poster="{up}media/poster.jpg" width="1920" '
            f'height="1080"><source src="{up}media/demo.mp4" type="video/mp4"><a href="{up}media/demo.mp4">'
            f'{t(loc, "video_fallback", mb=mb)}</a></video>{cap}</figure>')


def hero_html(m: dict, results: dict, releases: list[str], loc: dict) -> str:
    """JC11: one question, one sentence, ONE number (the strongest SIE result), one action; the rule-picked case in a browser frame."""
    from . import sitenav
    figs = hero_figures(m, loc)
    items = {i["number"]: i for i in json.loads((config.ROOT / "eval" / "set.json").read_text())}
    n = demo_cases(results, items).get("regression")
    if not figs or n is None:
        return ""
    r = results[n]["set-B"]
    fig, sentence = figs[0]
    card = (f'<figure class="lead-case"><figcaption><a href="case/{n}.html">{t(loc, "hero_case", n=n, title=r.get("title", ""))}</a>'
            f'<span class="proof">{proof_text(r, loc)} {since_text(r, loc)}</span></figcaption>{strip(r, releases, loc)}</figure>')
    return (f'<section class="hero"><div class="hero-copy"><h1>{t(loc, "hero_title")}</h1><p class="lede">{t(loc, "hero_lede")}</p>'
            f'<p class="lead-fig"><b class="fig">{fig}</b> {sentence}</p>'
            f'<p><a class="cta" href="case/{n}.html">{t(loc, "hero_cta")}</a></p></div>{sitenav.frame(n, card)}</section>')


# ---------- case page ----------

REASONS = {"gagal_sepadan": "st_fail", "gagal_lain": "st_other", "lulus": "st_pass", "lain": "st_other"}


def reason(r, loc: dict) -> str:
    if r in REASONS:
        return t(loc, REASONS[r])
    if isinstance(r, str) and f"v_{r}" in loc:
        return t(loc, f"v_{r}")
    return esc(r)


def log_table(actions: list[dict], loc: dict) -> str:
    if not actions:
        return ""
    rows = "".join(f'<tr class="{"ok" if a.get("allowed") else "no"}"><td><code>{esc(a.get("tool"))}</code>'
                   f'{" <code>" + esc(a["version"]) + "</code>" if a.get("version") else ""}</td>'
                   f'<td>{t(loc, "yes") if a.get("allowed") else t(loc, "no")}</td><td>{reason(a.get("reason"), loc)}</td>'
                   f'<td class="num">{esc(a.get("seconds"))}</td></tr>' for a in actions)
    return (f'<div class="scroll"><table class="log"><thead><tr><th scope="col">{t(loc, "col_tool")}</th>'
            f'<th scope="col">{t(loc, "col_allowed")}</th><th scope="col">{t(loc, "col_reason")}</th>'
            f'<th scope="col">{t(loc, "col_secs")}</th></tr></thead><tbody>{rows}</tbody></table></div>')


def record_html(r: dict, loc: dict) -> str:
    sie = r.get("sie") or {}
    rec = sie.get("record")
    if not rec:
        return ""
    rows = []
    for k, f in rec.items():
        if k == "snippets" or not f:
            continue
        if isinstance(f, list):
            rows.append(f'<tr><th scope="row">{esc(k)}</th><td>{esc(", ".join(map(str, f)))}</td><td></td><td></td></tr>')
            continue
        conf = f.get("confidence")
        rows.append(f'<tr><th scope="row">{esc(k)}</th><td>{esc(f.get("value"))}</td><td>{esc(f.get("source"))}</td>'
                    f'<td class="num"><span class="conf" style="--c:{float(conf or 0):.2f}">{esc(conf)}</span></td></tr>')
    d = sie.get("decision") or {}
    dec = ""
    if d:
        dec = (f'<h3>{t(loc, "decision_title")}</h3><p>{t(loc, "decision_line", kind=d["kind"]["answer"], example=d["reproducible_here"]["answer"], reg=t(loc, "yes" if d["is_regression"]["answer"] else "no"), p=d["is_regression"]["p_yes"])}</p>')
    return (f'<section><h2>{t(loc, "record_title")}</h2><p class="note">{t(loc, "record_note")}</p><div class="scroll"><table>'
            f'<thead><tr><th scope="col">{t(loc, "col_field")}</th><th scope="col">{t(loc, "col_value")}</th>'
            f'<th scope="col">{t(loc, "col_source")}</th><th scope="col">{t(loc, "col_conf")}</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>{dec}</section>')


def original(n: int) -> str:
    from . import issues
    try:
        body = issues.public_view(issues.fetch(n))["body"] or ""
    except Exception:
        return ""
    body = re.sub(r"@[A-Za-z0-9-]+", "@…", body)  # PRD §9: no reporter or mention names
    return body[:6000]


def evidence_html(x: dict, releases: list[str], loc: dict) -> str:
    """The evidence block (evidence.py) in a code fence; the run's reply_draft field is kept in the file, not shown."""
    from . import evidence
    text = evidence.block(x, release_states(x, releases))
    return (f'<h3>{t(loc, "evidence_title")}</h3><p class="note">{t(loc, "ev_note")}</p><pre><code>{esc(text)}</code></pre>'
            if text else "")


def locate_html(n: int, loc: dict) -> str:
    """JC12a: the issue's 'Likely location' rows (no SIE call here). Issues in the measured set read the newest
    eval/results/locate-*/results.json and add the merged-fix line; every other case page reads the newest
    eval/results/likely-*/results.json (`brokensince locate-pages`), which has no fix to compare against."""
    from . import locate
    run = max((config.ROOT / "eval" / "results").glob("locate-*/results.json"), default=None)
    row = locate.recorded(n)
    page = None if row else locate.page_row(n)
    if not (row or page) or run is None:
        return ""
    src = row or page
    files = src["top"]["sie-score"] if row else src["top"]
    items = "".join(f'<li><code>{esc(f)}</code><br><span class="note">{esc(", ".join(dict.fromkeys(src["where"].get(f, []))))}'
                    f'{"; SIE Score " + esc(src["score"][f]) if f in src["score"] else ""}</span></li>' for f in files)
    total = json.loads(run.read_text())["n"]
    href = locate.opts()["summary_url"].format(stamp=run.parent.name)
    head = (f'<section><h2>{t(loc, "loc_title")}</h2><p class="note">{t(loc, "loc_note", version=src["reported_version"], n=total)} '
            f'<a href="{href}" rel="noopener">{t(loc, "loc_link")}</a></p><ol>{items}</ol>')
    if page:
        guess = f' {t(loc, "loc_version_newest", version=page["reported_version"])}' if page["version_source"] != "reported" else ""
        return head + f'<p class="note">{t(loc, "loc_unmeasured")}{guess}</p></section>'
    rank = {a: row["rank"][a] or t(loc, "loc_none") for a in ("sie-score", "bm25")}
    return head + f'<p>{t(loc, "loc_fixed", files=", ".join(row["truth_files"]), score=rank["sie-score"], bm25=rank["bm25"])}</p></section>'


def case(n: int, runs: dict[str, dict], releases: list[str], loc: dict) -> str:
    r = primary(runs)
    parts = [f'<p class="back"><a href="../index.html">{t(loc, "case_back")}</a></p>',
             f'<h1><span class="num">#{n}</span> {esc(r.get("title"))}</h1>',
             f'<p><a href="{esc(r.get("url"))}" rel="noopener">{t(loc, "case_github")}</a></p>']
    for key in sorted(runs, key=lambda k: not k.endswith("-B")):
        x = runs[key]
        ag = x.get("agent") or {}
        parts.append(f'<section class="arm-run"><h2>{t(loc, ARM_LABEL.get(key.rsplit("-", 1)[0], "arm_" + key.rsplit("-", 1)[1]))}: {verdict(x, loc)}</h2>'
                     f'<p class="proof">{proof_text(x, loc)} {since_text(x, loc)}</p>{strip(x, releases, loc)}'
                     f'<p class="note">{t(loc, "cost_line", tin=ag.get("tokens_in", 0), tout=ag.get("tokens_out", 0), turns=ag.get("turns") or 0, secs=x.get("seconds"))}</p>'
                     + (f'<p>{t(loc, "dup_named", n=x["duplicate_of"])}</p>' if x.get("duplicate_of") else "")
                     + (f'<h3>{t(loc, "test_title" if x.get("verdict") == "reproduced" else "test_title_draft")}</h3><pre><code>{esc(x["test_code"])}</code></pre>' if x.get("test_code") else "")
                     + (f'<h3>{t(loc, "explain_title")}</h3><p>{esc(x["explanation"])}</p>' if x.get("explanation") else "")
                     + evidence_html(x, releases, loc)
                     + f'<h3>{t(loc, "log_title")}</h3>{log_table(x.get("_actions", []), loc)}</section>')
    parts.append(record_html(r, loc))
    parts.append(locate_html(n, loc))
    from . import sitefix
    parts.append(sitefix.patch_html(n, loc))   # JD4: only issues whose fix-arm patch the harness accepted
    dups = (r.get("sie") or {}).get("duplicates") or []
    if dups:
        gone = set(site_cfg().get("deleted_issues", []))   # GitHub answers 404 for these: number as text, no link
        items = "".join((f'<li>#{d["number"]} <span class="note">({t(loc, "issue_deleted")})</span> ' if d["number"] in gone
                         else f'<li><a href="https://github.com/pandas-dev/pandas/issues/{d["number"]}">#{d["number"]}</a> ')
                        + f'{esc(d["title"])} <span class="note">cosine {esc(d["cosine"])}</span></li>' for d in dups)
        parts.append(f'<section><h2>{t(loc, "dups_title")}</h2><ul>{items}</ul></section>')
    if body := original(n):
        parts.append(f'<section><h2>{t(loc, "original_title")}</h2><pre class="orig">{esc(body)}</pre></section>')
    return "".join(parts)


def merge_pages(results: dict, open_runs: dict) -> dict[int, dict[str, dict]]:
    return {**results, **{n: {**results.get(n, {}), **runs} for n, runs in open_runs.items()}}


def case_pages(stamp: Path | None = None) -> dict[int, dict[str, dict]]:
    """Every issue that gets a case page, with its runs (the same list build() writes)."""
    from . import openpage
    results = load_results(stamp or latest_stamp())
    load_live(results)
    return merge_pages(results, openpage.load_results())


def build(stamp: Path | None = None, out: Path | None = None) -> Path:
    stamp = stamp or latest_stamp()
    out = out or config.ROOT / "site"
    m = metrics.write_summary(stamp)
    results = load_results(stamp)
    load_live(results)
    releases = versions.releases()
    (out / "assets").mkdir(parents=True, exist_ok=True)
    for old in (out / "assets").glob("style*.css"):
        old.unlink()
    shutil.copy(CSS_SRC, out / "assets" / css_name())
    from . import sitenav
    (out / "fonts").mkdir(exist_ok=True)
    for f in sitenav.FONTS:
        shutil.copy(CSS_SRC.parent / "fonts" / f, out / "fonts" / f)
    cfg = site_cfg()
    shutil.copy(config.ROOT / cfg["favicon_svg"], out / "favicon.svg")
    if (video := config.ROOT / cfg["video"]).exists():   # same bytes as the committed video: git stores one blob
        (out / "media").mkdir(exist_ok=True)
        shutil.copy(video, out / "media" / "demo.mp4")
    from . import openpage
    open_runs = openpage.load_results()
    pages = merge_pages(results, open_runs)
    for lang in LANGS:
        loc = load_locale(lang)
        root = out if lang == "en" else out / lang
        (root / "case").mkdir(parents=True, exist_ok=True)
        for old in (root / "case").glob("*.html"):   # pages from an earlier stamp must not outlive their results
            old.unlink()
        (root / "index.html").write_text(page(loc, loc["site_title"], index(m, results, releases, loc), 0 if lang == "en" else 1,
                                              loc["other_href"], "" if lang == "en" else "ms/"))
        if open_runs:
            (root / "open.html").write_text(page(loc, f'{loc["open_title"]} · BrokenSince', openpage.body(loc),
                                                 0 if lang == "en" else 1, "ms/open.html" if lang == "en" else "../open.html",
                                                 "open.html" if lang == "en" else "ms/open.html"))
        for n, runs in pages.items():
            other = f"../ms/case/{n}.html" if lang == "en" else f"../../case/{n}.html"   # stay inside site/
            (root / "case" / f"{n}.html").write_text(
                page(loc, f"#{n} · BrokenSince", case(n, runs, releases, loc), 1 if lang == "en" else 2, other,
                     f"{'' if lang == 'en' else 'ms/'}case/{n}.html"))
    (out / ".nojekyll").touch()
    return out
