"""JC11: site chrome that is not a report table: brand mark + anchor nav in the header, the "Try it" block, the browser frame
around the hero case. Labels live in locales/, the anchor list and the commands in config [site]; this module only renders."""
from __future__ import annotations

from .report import esc, site_cfg, t

FONTS = ("figtree-latin-wght.woff2", "geist-mono-latin-400.woff2", "geist-mono-latin-500.woff2",
         "OFL-Figtree.txt", "OFL-GeistMono.txt")   # copied from brokensince/templates/fonts/ into site/fonts/


def header(loc: dict, up: str, other_href: str) -> str:
    """Logo + wordmark, language switch, then one row of anchors into the index (from a case page they point at index.html#…)."""
    home = f"{up}{'' if loc['lang'] == 'en' else 'ms/'}index.html"
    links = "".join(f'<li><a href="{home}#{a}">{t(loc, "nav_" + a)}</a></li>' for a in site_cfg()["nav"])
    other = "ms" if loc["lang"] == "en" else "en"
    return (f'<header class="top"><div class="bar"><a class="brand" href="{home}"><img src="{up}favicon.svg" alt="" width="60" '
            f'height="16">BrokenSince</a><a class="lang" href="{other_href}" hreflang="{other}">{t(loc, "other_lang")}</a></div>'
            f'<nav aria-label="{t(loc, "nav_label")}"><ul>{links}</ul></nav></header>')


def frame(n: int, body: str) -> str:
    """The hero case drawn inside a quiet browser window: the address bar names the real page the card links to."""
    url = esc(site_cfg()["base_url"].split("://", 1)[1] + f"case/{n}.html")
    return (f'<div class="frame"><div class="frame-bar" aria-hidden="true"><span class="dots"><i></i><i></i><i></i></span>'
            f'<span class="url">{url}</span></div>{body}</div>')


def try_html(loc: dict) -> str:
    """Two commands a reader can run with Docker and uv only (no API key); the README holds the full output."""
    cmds = "\n".join(esc(c) for c in site_cfg()["try_commands"])
    return (f'<section id="try"><h2>{t(loc, "nav_try")}</h2><p>{t(loc, "try_body")}</p><pre><code>{cmds}</code></pre>'
            f'<p class="note"><a href="{esc(site_cfg()["repo_url"])}#check-one-result-yourself-2-minutes-no-api-key">'
            f'{t(loc, "try_note")}</a></p></section>')
