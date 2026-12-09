"""PJ6: the committed site/ is self-contained and ready to host (Pages publishes site/ as it is in git)."""
import hashlib
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

from brokensince import config, metrics, report

SITE = config.ROOT / "site"
PAGES = sorted(SITE.rglob("*.html"))


class Refs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs, self.meta = [], {}

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        for k in ("href", "src", "poster"):
            if a.get(k):
                self.refs.append(a[k])
        if tag == "meta" and (a.get("property") or a.get("name")):
            self.meta[a.get("property") or a.get("name")] = a.get("content")


def parse(page: Path) -> Refs:
    r = Refs()
    r.feed(page.read_text())
    return r


def test_every_relative_link_resolves_inside_site():
    assert len(PAGES) > 2
    broken = []
    for page in PAGES:
        for ref in parse(page).refs:
            u = urlsplit(ref)
            if u.scheme or ref.startswith("#"):
                continue
            target = (page.parent / u.path).resolve()
            if target.is_dir():
                target = target / "index.html"
            if not target.is_relative_to(SITE.resolve()) or not target.exists():
                broken.append(f"{page.relative_to(SITE)} -> {ref}")
    assert broken == []


def test_every_page_has_favicon_and_link_preview_tags():
    cfg = report.site_cfg()
    for page in PAGES:
        r, rel = parse(page), page.relative_to(SITE).as_posix()
        assert r.meta["og:image"] == cfg["base_url"] + cfg["og_image"], rel
        assert r.meta["twitter:card"] == "summary_large_image" and r.meta["og:title"], rel
        assert r.meta["og:url"] == cfg["base_url"] + re.sub(r"(^|/)index\.html$", r"\1", rel), rel
        assert any(x.endswith("favicon.ico") for x in r.refs) and any(x.endswith("favicon.svg") for x in r.refs), rel


def test_preview_image_and_icons_exist_and_fit():
    cfg = report.site_cfg()
    og = SITE / cfg["og_image"]
    assert og.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n" and og.stat().st_size <= cfg["og_image_max_kb"] * 1024
    assert (SITE / "favicon.ico").stat().st_size > 0
    assert (SITE / "favicon.svg").read_bytes() == (config.ROOT / cfg["favicon_svg"]).read_bytes()


def test_site_video_is_the_committed_video():
    cfg = report.site_cfg()
    src = config.ROOT / cfg["video"]
    if not src.exists():   # a clone without the video: the page must not point at a missing file (link test covers it)
        return
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()  # noqa: E731
    assert sha(SITE / "media" / "demo.mp4") == sha(src)
    assert (SITE / "media" / "poster.jpg").exists()


def test_hero_numbers_come_from_the_result_files():
    """The hero figures equal the committed summary and duplicate results, the README headline (file ranking, JE3) first and
    paired duplicates (JC1) second; both languages show the same numbers."""
    stamp = report.latest_stamp()
    m = json.loads((stamp / "summary.json").read_text())
    dup = json.loads(sorted((config.ROOT / "eval" / "results").glob("duplicates-*/results.json"))[-1].read_text())
    wide = dup["indexes"]["wide"]["arms"]
    want = [(wide["sie-score"]["hits@1"], wide["bm25"]["hits@1"]),
            (m["control-B"]["M4"]["correct"], m["control-A"]["M4"]["correct"]),
            (m["set-B"]["M1"]["proven"], m["set-A"]["M1"]["proven"])]
    if pooled := report.pooled_control():   # JB9: both control sets paired, from eval/results/control2-*/paired.json
        want.insert(2, (pooled["B_correct"], pooled["A_correct"]))
    # JE3: file ranking (locate, SIE Score vs BM25 at k = 1) first, as in the README Proof line; the fix arm (accepted of tried) last
    loc_run = json.loads(max((config.ROOT / "eval" / "results").glob("locate-*/results.json")).read_text())
    want.insert(0, (loc_run["arms"]["sie-score"]["hits@1"], loc_run["arms"]["bm25"]["hits@1"]))
    fix_run = json.loads(max((config.ROOT / "eval" / "results").glob("fix-*/results.json")).read_text())
    want.append((fix_run["accepted"], fix_run["tried"]))
    p = report.paired_duplicates()
    assert (p["arm_hits"], p["against_hits"]) == want[1]   # paired.json agrees with results.json
    for page in (SITE / "index.html", SITE / "ms" / "index.html"):
        text = page.read_text()
        figs = re.findall(r'<b class="fig">(\d+) \w+ (\d+)</b>', text)
        assert [tuple(map(int, f)) for f in figs] == want, page
        assert f"p = {p['p']:.4f}" in text, page


def test_hero_case_is_the_rule_pick_with_strip_and_screenshot():
    """JC11: the rule-picked case sits in the hero's browser frame with its release strip; its screenshot opens the Cases section."""
    html = (SITE / "index.html").read_text()
    n = re.search(r'class="lead-case"><figcaption><a href="case/(\d+)\.html"', html).group(1)
    hero = html.split('<section class="hero">')[1].split("</section>")[0]
    assert 'class="frame"' in hero and f"brokensince/case/{n}.html</span>" in hero
    assert 'class="strip"' in hero and "fail edge" in hero
    cases = html.split('<section id="cases">')[1].split("</section>")[0]
    assert report.site_cfg()["case_shot"].format(n=n) in cases


def test_hero_has_one_question_one_number_one_action():
    """JC11 (rubric R2/R3): one h1, ONE figure (the first, strongest SIE result) and one call to action to the hero case."""
    for page in (SITE / "index.html", SITE / "ms" / "index.html"):
        hero = page.read_text().split('<section class="hero">')[1].split("</section>")[0]
        assert hero.count("<h1>") == 1 and hero.count('class="fig"') == 1 and hero.count('class="cta"') == 1, page
        n = re.search(r'class="lead-case"><figcaption><a href="case/(\d+)\.html"', hero).group(1)
        assert f'class="cta" href="case/{n}.html"' in hero, page


def test_header_brand_and_anchor_nav_on_every_page():
    """JC11 (R1/R5): every page shows the logo in its header and the same anchors; each anchor is a section id on that
    language's index page (from a case page the anchor points at index.html#id)."""
    ids = report.site_cfg()["nav"]
    for lang, idx in (("en", SITE / "index.html"), ("ms", SITE / "ms" / "index.html")):
        text = idx.read_text()
        assert all(f'<section id="{i}">' in text for i in ids), (lang, [i for i in ids if f'id="{i}"' not in text])
    for page in PAGES:
        head = page.read_text().split("<main>")[0]
        assert 'class="brand"' in head and "favicon.svg\" alt=\"\"" in head, page
        assert [h.split("#")[1] for h in re.findall(r'href="([^"]*index\.html#[a-z]+)"', head)] == ids, page


def test_fonts_are_self_hosted_with_licence():
    """JC11 (R4): Figtree + Geist Mono come from site/fonts/ (no font CDN), with their OFL licence files beside them."""
    from brokensince import sitenav
    css = (SITE / "assets" / report.css_name()).read_text()
    for f in sitenav.FONTS:
        assert (SITE / "fonts" / f).read_bytes() == (config.ROOT / "brokensince" / "templates" / "fonts" / f).read_bytes()
    for f in (x for x in sitenav.FONTS if x.endswith(".woff2")):
        assert f'url("../fonts/{f}")' in css
    assert "googleapis" not in css and all("fonts.g" not in p.read_text() for p in PAGES)


def test_per_issue_table_is_folded_on_the_index():
    """JC11 (R6): the long per-issue table sits under <details>, so the phone index stays short enough to capture."""
    for page in (SITE / "index.html", SITE / "ms" / "index.html"):
        text = page.read_text()
        assert re.search(r'<details class="all"><summary>[^<]+</summary><div class="scroll"><table class="cases">', text), page


def test_hero_falls_back_to_headline_when_runs_are_incomplete():
    loc = report.load_locale("en")
    part = {"control-A": {"ran": 3, "n": 20}, "control-B": {"ran": 3, "n": 20}}
    assert report.hero_html(part, {}, [], loc) == ""
    assert metrics.headline(part) is None


def test_links_name_a_file_not_a_folder():
    """Pages serves folders, but a bare "../" also resolves to site/ itself from case pages; naming index.html keeps every link
    a file inside site/ (and works when the pages are opened from disk)."""
    bare = [f"{p.relative_to(SITE)} -> {r}" for p in PAGES for r in parse(p).refs
            if not urlsplit(r).scheme and not r.startswith("#") and (r.endswith("/") or r in ("", ".", ".."))]
    assert bare == []


def test_pooled_hero_needs_every_issue_of_both_sets(tmp_path, monkeypatch):
    """A partial control2 run must not reach the hero: n must equal the frozen sizes of both sets."""
    res = tmp_path / "eval" / "results" / "control2-x"
    res.mkdir(parents=True)
    (tmp_path / "eval" / "FROZEN.json").write_text(json.dumps({"control": {"n": 20}, "control2": {"n": 40}}))
    p = {"sets": [{"set": "control", "n": 20}, {"set": "control2", "n": 39}], "n": 59, "A_correct": 1, "B_correct": 2, "p": 1.0}
    (res / "paired.json").write_text(json.dumps(p))
    monkeypatch.setattr(config, "ROOT", tmp_path)
    assert report.pooled_control() is None
    p["sets"][1]["n"], p["n"] = 40, 60
    (res / "paired.json").write_text(json.dumps(p))
    assert report.pooled_control()["n"] == 60


def test_video_caption_links_youtube_only_when_configured(monkeypatch):
    """PJ9: the self-hosted player stays; the caption adds the YouTube copy when [site] youtube is set, and nothing when not."""
    cfg = dict(report.site_cfg())
    loc = report.load_locale("en")
    if not (config.ROOT / cfg["video"]).exists():
        return
    monkeypatch.setattr(report, "site_cfg", lambda: {**cfg, "youtube": "https://youtu.be/AAAAAAAAAAA"})
    html = report.video_html(1, loc)
    assert '<source src="media/demo.mp4"' in html
    assert '<a href="https://youtu.be/AAAAAAAAAAA"' in html and loc["video_youtube"] in html
    monkeypatch.setattr(report, "site_cfg", lambda: {k: v for k, v in cfg.items() if k != "youtube"})
    assert "youtu" not in report.video_html(1, loc)


def test_committed_pages_carry_the_configured_youtube_link():
    url = report.site_cfg().get("youtube")
    if not url or not (config.ROOT / report.site_cfg()["video"]).exists():
        return
    for page in (SITE / "index.html", SITE / "ms" / "index.html"):
        assert f'href="{url}"' in page.read_text()


def test_no_page_shows_a_reply_draft():
    """JC2: pandas asks agents never to reply for a user; pages show an evidence block, not a ready-to-post reply."""
    for page in PAGES:
        text = page.read_text().lower()
        assert "reply draft" not in text and "draf balasan" not in text, page


def test_case_pages_carry_the_evidence_block_with_disclosure():
    en, ms = report.load_locale("en"), report.load_locale("ms")
    page = (SITE / "case" / "71567.html").read_text()
    assert report.esc(en["evidence_title"]) in page and "Tool output from BrokenSince (agent " in page
    assert report.esc(ms["evidence_title"]) in (SITE / "ms" / "case" / "71567.html").read_text()
