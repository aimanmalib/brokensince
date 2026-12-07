"""JD4: the parts of the report site that show "Where is the bug?" (locate) and the fix arm, plus the four SIE model names.
Every number is read from the committed result files when the site is built (newest eval/results/locate-*/results.json and
eval/results/fix-*/results.json + <issue>.json + <issue>.diff); labels live in locales/, links and the fold length in config [site].
This module only renders; it calls no model."""
from __future__ import annotations

import json
from pathlib import Path

from . import config
from .report import esc, latest_stamp, site_cfg, t

CALLS = ("extract", "decide", "encode", "score")   # SIE call names, same keys as config [sie.models.S] and meta.json sie_models


def _newest(prefix: str) -> Path | None:
    return max((config.ROOT / "eval" / "results").glob(f"{prefix}-*/results.json"), default=None)


def result_url(path: Path) -> str:
    return site_cfg()["results_url"].format(path=path.relative_to(config.ROOT).as_posix())


def t_html(loc: dict, key: str, **parts: str) -> str:
    """Like report.t (the locale text is escaped), but each keyword is ready HTML (a <code> file name) put in after escaping."""
    out = t(loc, key, **{k: f"\x00{k}\x00" for k in parts})
    for k, v in parts.items():
        out = out.replace(f"\x00{k}\x00", v)
    return out


def p_text(p: float) -> str:
    return "< 0.0001" if p < 0.0001 else f"= {p:.4f}"


# ---------- index: numbers + model names ----------

def figures(loc: dict) -> dict[str, tuple[str, str]]:
    """{'locate': (figure, sentence), 'fix': (...)}; a missing result file drops its line."""
    out = {}
    if run := _newest("locate"):
        d = json.loads(run.read_text())
        row = next((r for r in d["paired"] if (r["arm"], r["against"], r["k"]) == ("sie-score", "bm25", 1)), None)
        if row:
            link = f' <a href="{esc(result_url(run.parent / "summary.md"))}" rel="noopener">{t(loc, "num_source")}</a>'
            out["locate"] = (t(loc, "fig_vs", x=row["arm_hits"], y=row["against_hits"]),
                             t(loc, "num_locate", n=d["n"], p=p_text(row["p"])) + link)
    if run := _newest("fix"):
        d = json.loads(run.read_text())
        link = f' <a href="{esc(result_url(run.parent / "summary.md"))}" rel="noopener">{t(loc, "num_source")}</a>'
        out["fix"] = (t(loc, "fig_of", x=d["accepted"], y=d["tried"]),
                      t(loc, "num_fix", same=d["accepted_same_file_as_upstream"]) + link)
    return out


def models_html(loc: dict) -> str:
    """The four SIE models of the published run (meta.json sie_models; config [sie.models.S] when the run has none)."""
    meta = latest_stamp() / "meta.json"
    models = (json.loads(meta.read_text()).get("sie_models") if meta.exists() else None) or config.load()["sie"]["models"]["S"]
    rows = "".join(f'<tr><th scope="row"><code>{esc(models[c])}</code></th><td>{t(loc, "call_" + c)}</td>'
                   f'<td>{t(loc, "model_" + c)}</td></tr>' for c in CALLS if c in models)
    return (f'<h3 id="models">{t(loc, "models_title")}</h3><p class="note">{t(loc, "models_note")}</p>'
            f'<div class="scroll"><table class="models"><thead><tr><th scope="col">{t(loc, "col_model")}</th>'
            f'<th scope="col">{t(loc, "col_call")}</th><th scope="col">{t(loc, "col_job")}</th></tr></thead>'
            f'<tbody>{rows}</tbody></table></div>')


# ---------- case page: "Patch the harness accepted" ----------

def record(n: int) -> tuple[dict, Path] | None:
    """The fix-arm record of issue n, only when the harness accepted its patch."""
    run = _newest("fix")
    f = run.parent / f"{n}.json" if run else None
    if not (f and f.exists()):
        return None
    r = json.loads(f.read_text())
    return (r, f.with_suffix(".diff")) if r.get("accepted") and f.with_suffix(".diff").exists() else None


def diff_html(text: str) -> str:
    """The unified diff, one span per line so added and removed lines are tinted; scrolls sideways inside its own block."""
    def cls(line: str) -> str:
        if line.startswith(("+++", "---", "diff ", "index ")):
            return "d-file"
        return {"+": "d-add", "-": "d-del", "@": "d-hunk"}.get(line[:1], "d-ctx")
    lines = text.rstrip("\n").split("\n")
    return '<pre class="diff"><code>' + "".join(f'<span class="{cls(x)}">{esc(x) or " "}</span>' for x in lines) + "</code></pre>"


def patch_html(n: int, loc: dict) -> str:
    got = record(n)
    if not got:
        return ""
    r, diff = got
    m = r["checks"]["module"]
    same = r.get("same_files_as_upstream") or []
    upstream = (t_html(loc, "fix_upstream_yes", files=", ".join(f"<code>{esc(x)}</code>" for x in same)) if same
                else t_html(loc, "fix_upstream_no", files=", ".join(f"<code>{esc(x)}</code>" for x in r.get("upstream_files") or [])))
    checks = (f'<li>{t(loc, "fix_check_test")}</li>'
              f'<li>{t_html(loc, "fix_check_module", file=f"<code>{esc(m["file"])}</code>", before=esc(m["baseline_counts"]), after=esc(m["patched_counts"]), new=str(len(m["new_failures"])))}</li>'
              f'<li>{upstream}</li>')
    text = diff.read_text()
    body = diff_html(text)
    lines = r.get("diff_lines") or text.count("\n")
    if lines > site_cfg()["fix_fold_lines"]:
        body = f'<details class="diff"><summary>{t(loc, "fix_diff_open", n=lines)}</summary>{body}</details>'
    links = (f'<a href="{esc(result_url(diff))}" rel="noopener">{t(loc, "fix_diff_file")}</a>, '
             f'<a href="{esc(result_url(diff.parent / "summary.md"))}" rel="noopener">{t(loc, "fix_summary_link")}</a>')
    return (f'<section class="patch"><h2>{t(loc, "fix_title")}</h2><p>{t(loc, "fix_note")}</p>'
            f'<ul class="checks">{checks}</ul>{body}'
            f'<p class="note">{t(loc, "fix_not_correct")} {links}</p>'
            + (f'<h3>{t(loc, "fix_explain")}</h3><p>{esc(r["explanation"])}</p>' if r.get("explanation") else "")
            + '</section>')
