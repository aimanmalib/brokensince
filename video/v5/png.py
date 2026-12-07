import json, sys
from playwright.sync_api import sync_playwright
OUT = sys.argv[1]
import base64
B64=base64.b64encode(open(sys.argv[2],"rb").read()).decode()
CSS = """
:root{--aksen:#3b3fb6;--dakwat:#1c1a17;--latar:#fffdf9;--lembut:#5a554c}
*{margin:0;padding:0;box-sizing:border-box}
html,body{background:transparent;font-family:IV,sans-serif}
.scene{width:1920px;height:1080px;position:relative;background:var(--dakwat);color:var(--latar)}
.label{position:absolute;left:244px;top:44px;font:700 46px/1.1 IV,sans-serif}
.cek{position:absolute;left:244px;top:106px;font:500 28px/1.2 IV,sans-serif;color:color-mix(in srgb,var(--latar) 62%,var(--dakwat))}
.laju{position:absolute;right:160px;top:56px;font:500 28px/1.2 IV,sans-serif;color:color-mix(in srgb,var(--latar) 60%,var(--dakwat))}
.note{position:absolute;left:130px;width:1660px;font:600 34px/1.3 IV,sans-serif;border-left:8px solid #a9acff;padding-left:26px}
.cap{display:inline-block;background:rgba(32,31,30,.92);color:#fff;font:600 40px/1.25 IV,sans-serif;padding:12px 24px;border-radius:12px}
.ban{display:inline-block;background:var(--aksen);color:#fff;padding:18px 28px;border-radius:14px;box-shadow:0 16px 40px rgba(20,25,34,.25);width:720px}
.ban .n{font:800 50px/1.05 IV,sans-serif;letter-spacing:-.01em;font-variant-numeric:tabular-nums}
.ban .t{font:500 25px/1.3 IV,sans-serif;margin-top:8px;opacity:.95}
"""
CSS = "@font-face{font-family:IV;src:url(data:font/ttf;base64,%s);font-weight:100 900}" % B64 + CSS
spec = json.load(open(OUT + "/png-spec.json"))
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1920, "height": 1080})
    for item in spec:
        pg.set_content("<style>%s</style><body>%s</body>" % (CSS, item["html"])); pg.evaluate("document.fonts.ready")
        el = pg.locator(item.get("sel", "body > *")).first
        el.screenshot(path=OUT + "/" + item["name"] + ".png", omit_background=True)
    b.close()
