"""Capture the real report site (and one public pandas issue page) for the video. Real UI only, no mock-ups.

    python3 video/tangkap.py        → video/assets/<scene>.png

Pages are opened 720 CSS px wide at device scale 2, so a capture is ~1440 px wide and is shown 1:1 in the 1920×1080 frame:
body text stays ~2× its web size and is legible at 720p. SCENES is the only place to change what the video shows.
"""
import json
import pathlib
import sys

from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
OUT = ROOT / "video" / "assets"
WIDTH, SCALE = 720, 2

# scene id → (page, CSS selector of the element to frame, text the element must contain or None)
SCENES = {
    "bukti": ("index.html", "section", "How a result counts"),
    "pendua": ("case/65518.html", "section", "Closest earlier issues"),
    "kes3": ("case/72413.html", "section.arm-run", None),
    "tidakpasti": (None, "section.arm-run", "needs info"),  # page chosen by uncertain_case() (PRD §10 rule)
    "sekat": ("index.html", "section", "An unsafe action, blocked"),
}
# The maintainer's own words on the public pandas issue: the comment that names the earlier report.
GITHUB = {"pendua-gh": ("https://github.com/pandas-dev/pandas/issues/65518", "Duplicate of")}
# The opening shot: the real issue as the reporter wrote it (title + the top of the body), before the command runs.
ISSUE = {"gh-71567": "https://github.com/pandas-dev/pandas/issues/71567"}


def uncertain_case() -> int:
    """PRD §10 'uncertain' case: smallest-numbered control issue where SIE + Claude ran (not stopped by the gate) and answered
    needs_info, i.e. the agent itself says what is missing."""
    stamp = sorted(p for p in (ROOT / "eval" / "results").glob("eval-*") if p.is_dir())[-1]
    rows = [json.loads(f.read_text()) for f in (stamp / "control-B").glob("[0-9]*.json")]
    return min(r["issue"] for r in rows if r.get("verdict") == "needs_info" and not r.get("stopped_before_frontier"))


def trim_bottom(path: pathlib.Path, pad: int) -> None:
    """Drop empty paper below the last line so the video doesn't pan into blank."""
    im = Image.open(path).convert("RGB")
    bg = Image.new("RGB", im.size, im.getpixel((im.width - 1, im.height - 1)))
    box = ImageChops.difference(im, bg).getbbox()
    if box and box[3] + pad < im.height:
        im.crop((0, 0, im.width, box[3] + pad)).save(path)


def drop_author(path: pathlib.Path) -> None:
    """Keep the comment text, drop GitHub's author bar (avatar + username) above it: the video shows a pandas maintainer's words,
    not their face or handle (judge round 3 §7, point 4). The bar ends at the first full-width grey border row."""
    im = Image.open(path).convert("RGB")
    for y in range(10, im.height // 2):
        row = [im.getpixel((x, y)) for x in range(20, im.width - 20, 40)]
        if all(180 < sum(px) / 3 < 235 for px in row):
            im.crop((0, y + 2, im.width, im.height)).save(path)
            return
    raise SystemExit(f"{path.name}: no author bar border found")


def github_comment(pg, url: str, text: str, path: pathlib.Path) -> None:
    pg.goto(url, wait_until="domcontentloaded")
    hit = pg.get_by_text(text).first
    hit.wait_for(timeout=30000)
    # the whole comment (author line, member badge, text) = GitHub's react-issue-comment box around the hit
    hit.locator("xpath=ancestor::div[contains(@class,'react-issue-comment')][1]").screenshot(path=str(path), animations="disabled")


def github_issue(pg, url: str, path: pathlib.Path) -> None:
    pg.goto(url, wait_until="domcontentloaded")
    pg.locator("h1").first.wait_for(timeout=30000)
    top = pg.locator("h1").first.bounding_box()["y"] - 24
    pg.screenshot(path=str(path), clip={"x": 0, "y": max(top, 0), "width": pg.viewport_size["width"], "height": 760},
                  animations="disabled")


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch()
        for scene, (page, sel, text) in SCENES.items():
            pg = b.new_page(viewport={"width": WIDTH, "height": 900}, device_scale_factor=SCALE, color_scheme="light")
            page = page or f"case/{uncertain_case()}.html"
            pg.goto(f"file://{SITE / page}")
            pg.evaluate("document.fonts.ready")
            loc = pg.locator(sel, has_text=text) if text else pg.locator(sel)
            loc.first.screenshot(path=str(OUT / f"{scene}.png"), animations="disabled")
            trim_bottom(OUT / f"{scene}.png", 16 * SCALE)
            print(scene, page, Image.open(OUT / f"{scene}.png").size)
            pg.close()
        for scene, (url, text) in GITHUB.items():
            pg = b.new_page(viewport={"width": WIDTH + 280, "height": 900}, device_scale_factor=SCALE, color_scheme="light")
            github_comment(pg, url, text, OUT / f"{scene}.png")
            drop_author(OUT / f"{scene}.png")
            print(scene, url, Image.open(OUT / f"{scene}.png").size)
            pg.close()
        for scene, url in ISSUE.items():
            pg = b.new_page(viewport={"width": WIDTH + 280, "height": 1400}, device_scale_factor=SCALE, color_scheme="light")
            github_issue(pg, url, OUT / f"{scene}.png")
            print(scene, url, Image.open(OUT / f"{scene}.png").size)
            pg.close()
        b.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
