"""Deck images cut from the rendered report site (PJ7). Real UI only, no mock-ups.

    uv run brokensince report            # build site/ first
    python3 -m brokensince.deckshots     # writes docs/img/flow.svg, release-<n>.png, dup-<n>.png and the deck-*.png

The deck's picture column is a little under half a slide wide, so pictures are cut tall, not wide:
- the flow diagram, text from docs/img/flow.json, colours from the site's light tokens (templates/style.css);
- the release strip of the rule-picked regression, from site/index.html at a phone-like width so the cells wrap;
- the duplicate case: the SIE candidates captured for the video stacked over the maintainer's public GitHub comment;
- deck-record-<n>.png: the "What SIE extracted" table of the lead case page (source of every field);
- deck-cases.png: deck/kad.html, the three demo cases, styled by the site's own stylesheet;
- deck-blocked.png: the blocked unsafe report, one frame of video/demo.mp4 without its burned-in caption (needs ffmpeg);
- fix-<n>.svg: the patch the fix arm's harness accepted for the lead case, eval/results/fix-20261207/<n>.diff verbatim.
Needs Playwright Chromium; the test suite never imports this module.
"""
from __future__ import annotations

import html
import json
import re
import sys

from PIL import Image

from . import config
from .siteshots import SITE, png_small, serve

OUT = config.ROOT / "docs" / "img"
STRIP_WIDTH = 520                     # css px: the strip wraps to rows of about five releases
DUP_CASE = 65518                      # the duplicate case the video shows (video/sie-claims.json)
DUP_PARTS = ["video/assets/pendua.png", "video/assets/pendua-gh.png"]   # SIE candidates, then the maintainer comment
PANEL_WIDTH = 760                     # css px: about the width the deck shows a picture at on a 1920 px slide
CASES_HTML = config.ROOT / "deck" / "kad.html"
BLOCKED_AT_S = 104                    # video/demo.mp4 second showing the blocked report
BLOCKED_CROP = (230, 120, 1690, 950)  # px of the 1920x1080 frame: the panel, above the caption
FIX_DIR = config.ROOT / "eval" / "results" / "fix-20261207"   # the fix arm run the deck quotes


STYLE = config.ROOT / "brokensince" / "templates" / "style.css"
KIND = {"none": ("none-bg", "none"), "accent": ("paper", "accent"), "ink": ("paper", "ink"), "pass": ("pass-bg", "pass")}


def tokens() -> dict:
    """Light-scheme custom properties of the report site (the first :root block)."""
    root = re.search(r":root\s*\{(.*?)\}", STYLE.read_text(), re.S).group(1)
    return dict(re.findall(r"--([\w-]+):\s*([^;]+);", root))


def flow_svg(spec: dict, tok: dict, w: int = 840, box_x: int = 150, box_h: int = 78, gap: int = 22, top: int = 20) -> str:
    """Vertical flow: one box per step, a bracket per group on the left."""
    esc = html.escape
    steps, box_w = spec["steps"], w - box_x - 20
    h = top * 2 + len(steps) * box_h + (len(steps) - 1) * gap
    ys = [top + i * (box_h + gap) for i in range(len(steps))]
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
         f'font-family="{esc(tok["font-sans"])}">', f"<title>{esc(spec['title'])}</title>",
         f'<rect width="{w}" height="{h}" fill="{tok["ground"]}"/>']
    for i, (s, y) in enumerate(zip(steps, ys)):
        bg, fg = (tok[k] for k in KIND[s["kind"]])
        o.append(f'<rect x="{box_x}" y="{y}" width="{box_w}" height="{box_h}" rx="10" fill="{bg}" stroke="{fg}" '
                 f'stroke-width="{1.5 if s["kind"] == "none" else 3}"/>')
        o.append(f'<text x="{box_x + 22}" y="{y + 34}" font-size="25" font-weight="700" fill="{fg}">{esc(s["name"])}</text>')
        o.append(f'<text x="{box_x + 22}" y="{y + 62}" font-size="20" fill="{tok["muted"]}">{esc(s["what"])}</text>')
        if i:
            o.append(f'<path d="M{box_x + 60} {y - gap + 3} v{gap - 7} m-6 -6 l6 6 l6 -6" fill="none" '
                     f'stroke="{tok["muted"]}" stroke-width="2.5"/>')
    for g in spec["groups"]:
        a, b, x, c = ys[g["from"]], ys[g["to"]] + box_h, box_x - 18, tok[KIND[g["kind"]][1]]
        o.append(f'<path d="M{x + 10} {a} h-10 V{b} h10" fill="none" stroke="{c}" stroke-width="3"/>')
        o.append(f'<text x="{x - 10}" y="{(a + b) / 2 + 8}" font-size="21" font-weight="700" fill="{c}" '
                 f'text-anchor="end">{esc(g["label"])}</text>')
    return "\n".join(o + ["</svg>"]) + "\n"


def diff_svg(diff: str, tok: dict, title: str, font: int = 19, pad: int = 18) -> str:
    """A unified diff as a picture, line for line: removed lines on the fail tint, added on the pass tint."""
    esc = html.escape
    lines = diff.rstrip("\n").split("\n")
    step, cw = round(font * 1.5), font * 0.61
    w = round(pad * 2 + max(len(x) for x in lines) * cw)
    h = pad * 2 + len(lines) * step
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
         f'font-family="{esc(tok["mono"])}" font-size="{font}">', f"<title>{esc(title)}</title>",
         f'<rect width="{w}" height="{h}" rx="10" fill="{tok["code-bg"]}"/>']
    for i, x in enumerate(lines):
        y = pad + i * step
        bg, fg = ("fail-bg", "fail") if x[:1] == "-" and not x.startswith("---") else \
            ("pass-bg", "pass") if x[:1] == "+" and not x.startswith("+++") else (None, "accent" if x.startswith("@@") else
                                                                                   "muted" if x[:3] in ("---", "+++") else "ink")
        if bg:
            o.append(f'<rect x="0" y="{y}" width="{w}" height="{step}" fill="{tok[bg]}"/>')
        o.append(f'<text x="{pad}" y="{y + step * 0.72:.1f}" fill="{tok[fg]}" xml:space="preserve">{esc(x)}</text>')
    return "\n".join(o + ["</svg>"]) + "\n"


def fix_svg(n: int) -> str:
    return diff_svg((FIX_DIR / f"{n}.diff").read_text(), tokens(), f"Patch accepted by the harness for pandas #{n}")


def lead_case() -> int:
    """Issue number of the hero case, read from the built page (the page picked it by rule)."""
    m = re.search(r'<figure class="lead-case"><figcaption><a href="case/(\d+)\.html"', (SITE / "index.html").read_text())
    if not m:
        raise SystemExit("site/index.html has no lead case: run `uv run brokensince report` first")
    return int(m.group(1))


def main() -> int:
    from playwright.sync_api import sync_playwright
    n = lead_case()
    srv, base = serve()
    try:
        with sync_playwright() as p:
            br = p.chromium.launch()
            page = br.new_page(viewport={"width": STRIP_WIDTH, "height": 900}, device_scale_factor=2,
                               color_scheme="light")
            page.goto(base + "index.html")
            png_small(page.locator("figure.lead-case").screenshot(), OUT / f"release-{n}.png")
            page.set_viewport_size({"width": PANEL_WIDTH, "height": 900})
            page.goto(base + f"case/{n}.html")
            png_small(page.locator("section:has(h2:text-is('What SIE extracted'))").screenshot(),
                      OUT / f"deck-record-{n}.png")
            page.goto(CASES_HTML.as_uri())
            png_small(page.locator(".panel").screenshot(), OUT / "deck-cases.png")
            br.close()
    finally:
        srv.shutdown()
    video_frame(BLOCKED_AT_S, BLOCKED_CROP, OUT / "deck-blocked.png")
    tok = tokens()
    (OUT / "flow.svg").write_text(flow_svg(json.loads((OUT / "flow.json").read_text()), tok))
    (OUT / f"fix-{n}.svg").write_text(fix_svg(n))
    stack(DUP_PARTS, OUT / f"dup-{DUP_CASE}.png", tok["ground"])
    print(OUT / "flow.svg", OUT / f"release-{n}.png", OUT / f"dup-{DUP_CASE}.png")
    return 0


def video_frame(at_s: float, box: tuple, out) -> None:
    """One frame of the demo video, cropped."""
    import subprocess
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        frame = f"{d}/frame.png"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", str(at_s), "-i", str(config.ROOT / "video" / "demo.mp4"),
                        "-frames:v", "1", frame], check=True)
        Image.open(frame).convert("RGB").crop(box).save(out, optimize=True)


def stack(parts: list[str], out, ground: str, gap: int = 48) -> None:
    """Captures one above the other on the page ground colour, left aligned."""
    ims = [Image.open(config.ROOT / x).convert("RGB") for x in parts]
    w = max(i.width for i in ims)
    sheet = Image.new("RGB", (w, sum(i.height for i in ims) + gap * (len(ims) - 1)), ground)
    y = 0
    for im in ims:
        sheet.paste(im, (0, y))
        y += im.height + gap
    sheet.save(out, optimize=True)


if __name__ == "__main__":
    sys.exit(main())
