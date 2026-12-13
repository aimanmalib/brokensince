"""Record the silent product tour described by a shot list (final/media/ui-tour.json).

Each shot is rendered in Playwright Chromium as screenshots (viewport × scale = 1920×1080) (sharper than the
browser's built-in VP8 recorder), with its caption drawn in the page. A scroll becomes a run of
frames; a still is one frame held for its duration. ffmpeg's concat demuxer joins the frames into
H.264 with no audio stream.

    uv run --no-project --with playwright==1.49.1 python final/media/record_tour.py final/media/ui-tour.json final/media/ui-tour.mp4

Needs: a Chromium for Playwright (`playwright install chromium`) and ffmpeg on PATH.
"""

from __future__ import annotations

import functools
import html
import http.server
import json
import re
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

CAPTION_CSS = """
#tour-caption{position:fixed;left:50%;bottom:36px;transform:translateX(-50%);z-index:2147483647;
 max-width:78%;padding:12px 24px;border-radius:10px;background:var(--ink);color:var(--paper);
 font:600 25px/1.3 var(--font-sans);text-align:center;box-shadow:var(--lift)}
#tour-caption:empty{display:none}
"""

TERMINAL_PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<link rel="stylesheet" href="/{css}"><style>
html,body{{height:100%;margin:0;background:var(--ground);color:var(--ink)}}
body{{display:flex;align-items:center;justify-content:center}}
.win{{width:1200px;border:1px solid var(--rule);border-radius:12px;background:var(--paper);box-shadow:var(--lift);overflow:hidden}}
.win h1{{margin:0;padding:11px 18px;border-bottom:1px solid var(--rule);font:500 16px var(--mono);color:var(--muted)}}
pre{{margin:0;padding:18px 20px 24px;min-height:290px;font:400 14px/1.6 var(--mono);white-space:pre-wrap;color:var(--ink)}}
.b{{font-weight:600}} .c6{{color:var(--accent)}} .c2{{color:var(--pass)}} .c1{{color:var(--fail)}} .c3{{color:var(--other)}}
.ok{{color:var(--pass);font-weight:600}} .cur{{background:var(--ink)}}
.card{{text-align:center;padding:0 54px}} .card h1{{font:700 44px/1.2 var(--font-sans);margin:0 0 26px}}
.card code{{display:inline-block;font:500 24px var(--mono);padding:16px 24px;border-radius:10px;background:var(--code-bg);border:1px solid var(--rule)}}
.card p{{font:500 20px var(--font-sans);color:var(--muted);margin-top:24px}}
</style></head><body>{body}</body></html>"""

SGR_CLASS = {"1": "b", "31": "c1", "32": "c2", "33": "c3", "36": "c6"}


def ansi_to_html(text: str) -> str:
    """Convert the SGR colour codes an asciinema cast uses into spans; other escapes are dropped."""
    out, open_spans = [], 0
    for part in re.split(r"(\x1b\[[0-9;]*[A-Za-z])", text.replace("\r", "")):
        m = re.fullmatch(r"\x1b\[([0-9;]*)m", part)
        if m:
            out.append("</span>" * open_spans)
            open_spans = 0
            classes = [SGR_CLASS[c] for c in m.group(1).split(";") if c in SGR_CLASS]
            if classes:
                out.append('<span class="%s">' % " ".join(classes))
                open_spans = 1
        elif not part.startswith("\x1b"):
            esc = html.escape(part)
            out.append(re.sub(r"\b(ok|PROVEN)\b", r'<span class="ok">\1</span>', esc))
    out.append("</span>" * open_spans)
    return "".join(out).lstrip("\n")


def read_cast(path: Path) -> list[tuple[float, str]]:
    lines = path.read_text(encoding="utf-8").splitlines()
    events = [json.loads(line) for line in lines[1:] if line.strip()]
    return [(float(t), data) for t, kind, data in events if kind == "o"]


def serve(root: Path) -> tuple[http.server.ThreadingHTTPServer, str]:
    handler = functools.partial(_QuietHandler, directory=str(root))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, "http://127.0.0.1:%d/" % server.server_port


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):  # keep the render log readable
        pass


class Frames:
    def __init__(self, folder: Path):
        self.folder, self.items = folder, []

    def shoot(self, page, seconds: float) -> None:
        path = self.folder / ("f%05d.png" % len(self.items))
        page.screenshot(path=str(path))
        self.items.append((path, seconds))

    def write_list(self) -> Path:
        listing = self.folder / "frames.txt"
        rows = ["file '%s'\nduration %.4f" % (p.name, s) for p, s in self.items]
        rows.append("file '%s'" % self.items[-1][0].name)  # concat demuxer needs the last file twice
        listing.write_text("\n".join(rows) + "\n", encoding="utf-8")
        return listing


def set_caption(page, text: str) -> None:
    page.evaluate(
        """([css, text]) => {
            let s = document.getElementById('tour-style');
            if (!s) { s = document.createElement('style'); s.id = 'tour-style'; s.textContent = css; document.head.append(s); }
            let c = document.getElementById('tour-caption');
            if (!c) { c = document.createElement('div'); c.id = 'tour-caption'; document.body.append(c); }
            c.textContent = text;
        }""",
        [CAPTION_CSS, text],
    )


def element_top(page, selector: str) -> float:
    box = page.locator(selector).first.bounding_box()
    if box is None:
        raise SystemExit("selector not found on page: %s" % selector)
    return max(0.0, page.evaluate("window.scrollY") + box["y"] - 24)


def page_shot(page, base: str, shot: dict, frames: Frames, cfg: dict) -> None:
    page.goto(base + shot["page"], wait_until="networkidle")
    page.evaluate("document.fonts.ready")
    page.add_style_tag(content="html{scroll-behavior:auto!important}")
    if shot.get("anchor"):
        page.evaluate("y => window.scrollTo(0, y)", element_top(page, shot["anchor"]))
    set_caption(page, shot["caption"])
    total = float(shot["seconds"])
    if not shot.get("scroll_to"):
        frames.shoot(page, total)
        return
    start = page.evaluate("window.scrollY")
    end = element_top(page, shot["scroll_to"])
    fps, glide = cfg["fps"], float(cfg["scroll_seconds"])
    steps = max(2, round(glide * fps))
    hold = max(0.5, (total - glide) / 2)
    frames.shoot(page, hold)
    for i in range(1, steps + 1):
        t = i / steps
        ease = t * t * (3 - 2 * t)
        page.evaluate("y => window.scrollTo(0, y)", start + (end - start) * ease)
        frames.shoot(page, 1 / fps)
    frames.shoot(page, max(0.5, total - glide - hold))


def terminal_shot(page, base: str, css: str, shot: dict, frames: Frames) -> None:
    events = read_cast(REPO / shot["cast"])
    title = html.escape(shot.get("title", ""))
    for i, (t, _) in enumerate(events):
        text = ansi_to_html("".join(d for _, d in events[: i + 1]))
        last = i == len(events) - 1
        cursor = "" if last else '<span class="cur"> </span>'
        body = '<div class="win"><h1>%s</h1><pre>%s%s</pre></div>' % (title, text, cursor)
        page.set_content(TERMINAL_PAGE.format(css=css, body=body), wait_until="load")
        page.evaluate("document.fonts.ready")
        set_caption(page, shot["caption"])
        # Hold each state for the real gap the cast recorded, then the configured pause at the end.
        seconds = float(shot["hold_after"]) if last else events[i + 1][0] - t
        frames.shoot(page, seconds)


def card_shot(page, css: str, shot: dict, frames: Frames) -> None:
    c = {k: html.escape(v) for k, v in shot["card"].items()}
    body = '<div class="card"><h1>%s</h1><code>%s</code><p>%s</p></div>' % (c["title"], c["command"], c["note"])
    page.set_content(TERMINAL_PAGE.format(css=css, body=body), wait_until="load")
    page.evaluate("document.fonts.ready")
    set_caption(page, shot["caption"])
    frames.shoot(page, float(shot["seconds"]))


def check_captions(cfg: dict) -> None:
    for shot in cfg["shots"]:
        words = len(shot.get("caption", "").split())
        if words > cfg["caption_max_words"]:
            raise SystemExit("caption over %d words: %r" % (cfg["caption_max_words"], shot["caption"]))


def encode(listing: Path, out: Path, cfg: dict) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(listing),
           "-vf", "fps=%d,format=yuv420p" % cfg["fps"], "-c:v", "libx264", "-preset", "slow", "-tune", "stillimage",
           "-crf", str(cfg["crf"]), "-an", "-movflags", "+faststart", str(out)]
    subprocess.run(cmd, check=True)


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__)
        return 2
    from playwright.sync_api import sync_playwright

    cfg = json.loads(Path(argv[1]).read_text(encoding="utf-8"))
    check_captions(cfg)
    site = REPO / cfg["site"]
    css = next(p.relative_to(site).as_posix() for p in sorted((site / "assets").glob("style-*.css")))
    server, base = serve(site)
    work = Path(tempfile.mkdtemp(prefix="ui-tour-"))
    try:
        frames = Frames(work)
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport=cfg["viewport"], device_scale_factor=cfg["scale"], color_scheme="light")
            for shot in cfg["shots"]:
                if "page" in shot:
                    page_shot(page, base, shot, frames, cfg)
                elif "cast" in shot:
                    page.goto(base + "index.html")  # same origin, so the terminal page can load the site's fonts
                    terminal_shot(page, base, css, shot, frames)
                else:
                    page.goto(base + "index.html")
                    card_shot(page, css, shot, frames)
            browser.close()
        encode(frames.write_list(), Path(argv[2]), cfg)
        total = sum(s for _, s in frames.items)
        print("frames %d · %.1f s · %s" % (len(frames.items), total, argv[2]))
    finally:
        server.shutdown()
        shutil.rmtree(work, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
