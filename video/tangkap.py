"""Capture real report-site regions for the video (PRD §14: real UI only). Run after `brokensince report`.

    python3 video/tangkap.py        → video/assets/<scene>.png (1600 px wide CSS viewport, device scale 2)

Each scene names a page and the section to frame; the list is the only place to change what the video shows.
"""
import pathlib
import sys

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
OUT = ROOT / "video" / "assets"

# scene id → (page, CSS selector of the element to frame, optional text the element must contain)
SCENES = {
    "buka": ("case/65778.html", "pre.orig", None),
    "masalah": ("case/65778.html", "pre.orig", None),
    "sie": ("case/65778.html", "section", "What SIE extracted"),
    "claude": ("case/71567.html", "pre", None),
    "bukti": ("index.html", "section", "How a result counts"),
    "kes1": ("case/71567.html", "section.arm-run", None),
    "kes2": ("case/65778.html", "section", "What SIE extracted"),
    "kes3": ("case/72413.html", "section.arm-run", None),
    "tidakpasti": (None, "section.arm-run", "needs info"),  # page chosen by uncertain_case() (PRD §10 rule)
    "sekat": ("index.html", "section", "An unsafe action, blocked"),
    "angka": ("index.html", "section", "Measured, with and without SIE"),
    "tajuk": ("index.html", "p.headline", None),
}


def uncertain_case() -> int:
    """PRD §10 'uncertain' case: smallest-numbered control issue where SIE + Claude ran (not stopped by the gate) and answered
    needs_info, i.e. the agent itself says what is missing."""
    import json
    stamp = sorted(p for p in (ROOT / "eval" / "results").glob("eval-*") if p.is_dir())[-1]
    rows = [json.loads(f.read_text()) for f in (stamp / "control-B").glob("[0-9]*.json")]
    return min(r["issue"] for r in rows if r.get("verdict") == "needs_info" and not r.get("stopped_before_frontier"))


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1600, "height": 900}, device_scale_factor=2, color_scheme="light")
        for scene, (page, sel, text) in SCENES.items():
            page = page or f"case/{uncertain_case()}.html"
            pg.goto(f"file://{SITE / page}")
            loc = pg.locator(sel, has_text=text) if text else pg.locator(sel)
            el = loc.first
            el.screenshot(path=str(OUT / f"{scene}.png"))
            box = el.bounding_box()
            clip = {"width": box["width"], "height": box["height"]}
            print(scene, page, round(clip["width"]), "x", round(clip["height"]))
        b.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
