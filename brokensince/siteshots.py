"""Images the report site needs from its own rendered pages, plus the layout check (PJ6). Real UI only, no mock-ups.

    uv run brokensince report                  # build site/ first
    python3 -m brokensince.siteshots           # poster, case screenshot, og.png, favicon.ico, then the layout check
    python3 -m brokensince.siteshots --readme  # only the two README screenshots (docs/img/site-index.png, site-case-iphone.png)

Needs Playwright (Chromium + WebKit) and ffmpeg on the machine that runs it; the test suite never imports this module.
Writes site/media/poster.jpg, site/<case_shot>, site/og.png, site/favicon.ico and prints a JSON layout report
(horizontal overflow per page and viewport). Exit 1 when any page overflows or og.png is over the configured size.
"""
from __future__ import annotations

import functools
import http.server
import io
import json
import os
import subprocess
import sys
import threading

from PIL import Image

from . import config, report

SITE = config.ROOT / "site"
POSTER_AT = "00:00:46.2"   # v3: case 1 finished on screen, "Broken since 3.1.0" (JC4)
CHECK_PAGES = ["index.html", "ms/index.html", "case/{n}.html", "ms/case/{n}.html", "case/65518.html", "open.html", "ms/open.html"]
VIEWPORTS = {"chromium-1440": ("chromium", {"viewport": {"width": 1440, "height": 900}}),
             "chromium-320": ("chromium", {"viewport": {"width": 320, "height": 640}})}


def serve() -> tuple[http.server.ThreadingHTTPServer, str]:
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a) -> None:
            pass
    handler = functools.partial(Quiet, directory=str(SITE))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}/"


def poster() -> None:
    out = SITE / "media" / "poster.jpg"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", POSTER_AT, "-i", str(SITE / "media" / "demo.mp4"),
                    "-frames:v", "1", "-vf", "scale=1280:-2", "-q:v", "4", str(out)], check=True)


def png_small(data: bytes, path, colours: int = 256) -> None:
    """UI captures are flat colour: a 256-colour palette keeps text sharp at a fraction of the bytes."""
    Image.open(io.BytesIO(data)).convert("RGB").quantize(colours, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) \
        .save(path, optimize=True)


def overflow(page) -> dict:
    return page.evaluate("""() => {
      const d = document.documentElement, wide = [];
      for (const el of document.querySelectorAll('body *')) {
        const r = el.getBoundingClientRect();
        if (r.right > d.clientWidth + 1 && !el.closest('.scroll, pre')) wide.push(el.tagName + '.' + el.className);
      }
      return {scrollWidth: d.scrollWidth, clientWidth: d.clientWidth, wide: wide.slice(0, 5)};
    }""")


POSTER_SWAP = """() => { const v = document.querySelector('.film video'); if (!v) return;
  const i = document.createElement('img'); i.src = v.poster; i.style.cssText = 'display:block;width:100%;border-radius:8px';
  v.replaceWith(i); }"""


def hero_case() -> int:
    return int((SITE / "index.html").read_text().split('class="lead-case"><figcaption><a href="case/')[1].split(".")[0])


def readme_shots() -> int:
    """The README's two screenshots, taken from the built site so they show what a visitor sees today."""
    from playwright.sync_api import sync_playwright
    cfg, n = report.site_cfg(), hero_case()
    srv, base = serve()
    try:
        with sync_playwright() as p:
            br = p.chromium.launch()
            w, h = cfg["readme_index_size"]
            pg = br.new_page(viewport={"width": w, "height": h}, device_scale_factor=1.5, color_scheme="light")
            pg.goto(base, wait_until="networkidle")
            pg.evaluate(POSTER_SWAP)   # headless Chromium has no H.264: show the poster frame, not a spinner
            pg.wait_for_load_state("networkidle")
            png_small(pg.screenshot(), config.ROOT / cfg["readme_index_shot"])
            br.close()
            wk = p.webkit.launch()
            ctx = wk.new_context(**p.devices["iPhone 13"], color_scheme="light")
            pg = ctx.new_page()
            pg.goto(f"{base}case/{n}.html", wait_until="networkidle")
            png_small(pg.screenshot(), config.ROOT / cfg["readme_case_shot"])
            wk.close()
    finally:
        srv.shutdown()
    print(json.dumps({"case": n, "wrote": [cfg["readme_index_shot"], cfg["readme_case_shot"]]}))
    return 0


def main() -> int:
    from playwright.sync_api import sync_playwright
    cfg = report.site_cfg()
    n = hero_case()
    poster()
    srv, base = serve()
    rep: dict = {"case": n, "pages": {}}
    try:
        with sync_playwright() as p:
            br = p.chromium.launch()
            pg = br.new_page(viewport={"width": cfg["shot_width"], "height": cfg["shot_height"]}, device_scale_factor=1.5,
                             color_scheme="light")
            pg.goto(f"{base}case/{n}.html", wait_until="networkidle")
            shot = SITE / cfg["case_shot"].format(n=n)
            shot.parent.mkdir(exist_ok=True)
            box = pg.locator("main").bounding_box()   # the content column only: no second site header inside the page
            png_small(pg.screenshot(full_page=True, clip={"x": box["x"], "y": box["y"], "width": box["width"],
                                                          "height": box["width"] * cfg["shot_height"] / cfg["shot_width"]}), shot)
            pg = br.new_page(viewport={"width": 1200, "height": 630}, color_scheme="light")
            pg.goto(base, wait_until="networkidle")
            # A headless browser without H.264 draws a spinner over the player; show the poster frame a visitor sees instead.
            pg.evaluate(POSTER_SWAP)
            pg.wait_for_load_state("networkidle")
            png_small(pg.screenshot(), SITE / cfg["og_image"])
            pg = br.new_page(viewport={"width": 48, "height": 48}, color_scheme="light")
            pg.set_content(f'<body style="margin:0"><img src="data:image/svg+xml;base64,'
                           f'{__import__("base64").b64encode((config.ROOT / cfg["favicon_svg"]).read_bytes()).decode()}" '
                           f'style="width:48px;height:48px;display:block">')
            Image.open(io.BytesIO(pg.screenshot(omit_background=True))).save(SITE / "favicon.ico",
                                                                             sizes=[(16, 16), (32, 32), (48, 48)])
            br.close()
            runs = dict(VIEWPORTS) | {"webkit-iphone13": ("webkit", p.devices["iPhone 13"])}
            for name, (engine, opts) in runs.items():
                b = getattr(p, engine).launch()
                ctx = b.new_context(**opts)
                for path in (x.format(n=n) for x in CHECK_PAGES):
                    pg = ctx.new_page()
                    pg.goto(base + path, wait_until="networkidle")
                    pg.evaluate("window.scrollTo(0, 2000)")
                    rep["pages"][f"{name} {path}"] = overflow(pg)
                    if (bukti := os.environ.get("AUTOPILOT_BUKTI_DIR")) and name != "chromium-320" and path.endswith(("index.html", "open.html")):
                        w = pg.viewport_size["width"]   # the hero and the sections under it, not the whole cases table
                        pg.screenshot(path=f"{bukti}/site-{name}-{path.replace('/', '-')}.png", full_page=True,
                                      clip={"x": 0, "y": 0, "width": w, "height": 2400})
                    pg.close()
                b.close()
    finally:
        srv.shutdown()
    og_kb = (SITE / cfg["og_image"]).stat().st_size / 1024
    bad = [k for k, v in rep["pages"].items() if v["scrollWidth"] > v["clientWidth"] or v["wide"]]
    rep |= {"og_kb": round(og_kb, 1), "shot_kb": round(shot.stat().st_size / 1024, 1), "overflow": bad}
    print(json.dumps(rep, indent=1))
    return 1 if bad or og_kb > cfg["og_image_max_kb"] else 0


if __name__ == "__main__":
    sys.exit(readme_shots() if "--readme" in sys.argv[1:] else main())
