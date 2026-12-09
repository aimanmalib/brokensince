"""JD4: index numbers for "Where is the bug?" and the fix arm, the four SIE model names, the case-page patch block, and the case
screenshot that opens full size. Numbers are read from the committed result files, never typed into the test."""
import json
import re

from brokensince import config, report, sitefix

SITE = config.ROOT / "site"
FIX = max((config.ROOT / "eval" / "results").glob("fix-*/results.json"))
LOC = max((config.ROOT / "eval" / "results").glob("locate-*/results.json"))


def accepted() -> set[int]:
    return {n for n in json.loads(FIX.read_text())["issues"]
            if json.loads((FIX.parent / f"{n}.json").read_text()).get("accepted")}


def test_patch_block_on_accepted_case_pages_only():
    ok, tried = accepted(), set(json.loads(FIX.read_text())["issues"])
    assert len(ok) == json.loads(FIX.read_text())["accepted"]
    for root in (SITE, SITE / "ms"):
        with_block = {int(p.stem) for p in (root / "case").glob("*.html") if 'class="patch"' in p.read_text()}
        assert with_block == ok
        for n in tried - ok:   # a patch the harness did not accept is not shown as accepted
            assert 'class="patch"' not in (root / "case" / f"{n}.html").read_text()


def test_patch_block_shows_the_diff_and_both_checks():
    r = json.loads((FIX.parent / "71567.json").read_text())
    for root in (SITE, SITE / "ms"):
        html = (root / "case" / "71567.html").read_text()
        block = html.split('<section class="patch">')[1].split("</section>")[0]
        assert r["files_touched"][0] in block and r["checks"]["module"]["file"] in block
        assert r["checks"]["module"]["baseline_counts"] in block
        assert block.count('class="d-add"') >= 1 and block.count('class="d-del"') >= 1
        assert "fix-20261207/71567.diff" in block and "fix-20261207/summary.md" in block


def test_long_patch_starts_folded(monkeypatch):
    loc = report.load_locale("en")
    long = max(accepted(), key=lambda n: json.loads((FIX.parent / f"{n}.json").read_text())["diff_lines"])
    lines = json.loads((FIX.parent / f"{long}.json").read_text())["diff_lines"]
    cfg = {**report.site_cfg(), "fix_fold_lines": lines - 1}
    monkeypatch.setattr(sitefix, "site_cfg", lambda: cfg)
    assert '<details class="diff">' in sitefix.patch_html(long, loc)
    cfg["fix_fold_lines"] = lines
    assert '<details class="diff">' not in sitefix.patch_html(long, loc)


def test_diff_lines_are_classed_and_escaped():
    out = sitefix.diff_html("--- a/x.py\n+++ b/x.py\n@@ -1 +1 @@\n-a<b\n+a>b\n ctx\n")
    assert out.count('class="d-file"') == 2 and '<span class="d-hunk">' in out
    assert '<span class="d-del">-a&lt;b</span>' in out and '<span class="d-add">+a&gt;b</span>' in out


def test_index_numbers_come_from_the_result_files():
    d = json.loads(LOC.read_text())
    row = next(r for r in d["paired"] if (r["arm"], r["against"], r["k"]) == ("sie-score", "bm25", 1))
    f = json.loads(FIX.read_text())
    for root, vs, of in ((SITE, "vs", "of"), (SITE / "ms", "lawan", "daripada")):
        html = (root / "index.html").read_text()
        hero = html.split('<p class="lead-fig">')[1].split("</p>")[0]
        numbers = html.split('<section id="numbers">')[1].split("</section>")[0]
        assert f'{row["arm_hits"]} {vs} {row["against_hits"]}' in hero   # JE3: file ranking is the hero number
        assert f'{f["accepted"]} {of} {f["tried"]}' in numbers
        assert f"{LOC.parent.name}/summary.md" in hero and f"{FIX.parent.name}/summary.md" in numbers


def test_hero_number_is_the_readme_headline():
    """JE3: the site leads with the same number as the README Proof line (file ranking, k = 1), from the result file, in both
    languages with their own wording; the duplicate-search figure it replaced moves to the Numbers list."""
    d = json.loads(LOC.read_text())
    row = next(r for r in d["paired"] if (r["arm"], r["against"], r["k"]) == ("sie-score", "bm25", 1))
    en, ms = report.load_locale("en"), report.load_locale("ms")
    assert "keyword search" in en["hero_locate"] and ms["hero_locate"] != en["hero_locate"]
    dup = report.paired_duplicates()
    for root, loc in ((SITE, en), (SITE / "ms", ms)):
        html = (root / "index.html").read_text()
        hero = html.split('<p class="lead-fig">')[1].split("</p>")[0]
        assert report.t(loc, "fig_vs", x=row["arm_hits"], y=row["against_hits"]) in hero
        assert f'{d["n"]} ' in hero and "McNemar" in hero and sitefix.p_text(row["p"]).replace("<", "&lt;") in hero
        if dup:
            numbers = html.split('<section id="numbers">')[1].split("</section>")[0]
            assert report.t(loc, "fig_vs", x=dup["arm_hits"], y=dup["against_hits"]) in numbers


def test_index_names_the_four_sie_models():
    models = json.loads((report.latest_stamp() / "meta.json").read_text())["sie_models"]
    for root in (SITE, SITE / "ms"):
        how = (root / "index.html").read_text().split('<section id="how">')[1].split("</section>")[0]
        for name in models.values():
            assert f"<code>{name}</code>" in how


def test_case_screenshot_opens_full_size():
    for root, up in ((SITE, ""), (SITE / "ms", "../")):
        cases = (root / "index.html").read_text().split('<section id="cases">')[1]
        m = re.search(r'<figure class="shot"><a href="([^"]+)"[^>]*><img src="([^"]+)"', cases)
        assert m and m.group(1) == m.group(2) and m.group(1).startswith(up + "img/")


def test_file_names_in_the_checks_are_code_not_escaped_tags():
    html = (SITE / "case" / "71567.html").read_text()
    block = html.split('<section class="patch">')[1].split("</section>")[0]
    assert "&lt;code&gt;" not in block and "<code>pandas/core/arrays/datetimelike.py</code>" in block
