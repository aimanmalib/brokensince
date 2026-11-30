"""Lay out the film from the real voice lengths: writes video/filem.json (timings, titles) and video/index.tmpl (scenes).

    python3 video/susun.py && python3 -P -E ~/hackathon/pakej video bina ~/brokensince

Scene order = skrip.json order. Each scene shows video/assets/<id>.png (real site capture from tangkap.py) with a slow camera
move; titles live in filem.json "teks" (t_<id>) so they change without code. HOLD = seconds the picture stays after the voice.
"""
import json
import pathlib
import subprocess

from PIL import Image

V = pathlib.Path(__file__).resolve().parent
HOLD, INTRO, OUTRO = 4.6, 3.2, 6.0
FRAME_W, FRAME_H, PAD = 1444, 744, 28  # image width shown, visible image height, inner padding (frame = +2*PAD)
PAN = {"buka", "masalah", "angka"}  # scenes whose point is further down the capture; the rest keep their top (strip, record) in view  # px the screenshot is shown at / visible window height
TITLES = {
    "buka": "A real pandas bug report", "masalah": "Triage today: by hand", "apa": "BrokenSince",
    "sie": "SIE: typed record + decision", "claude": "Claude: one minimal pytest", "bukti": "The harness checks the work",
    "kes1": "Case 1 · regression #71567", "kes2": "Case 2 · messiest report #65778", "kes3": "Case 3 · open issue #72413",
    "tidakpasti": "Not sure? It says so", "sekat": "Unsafe code: blocked", "angka": "Measured, with and without SIE",
    "tutup": "BrokenSince",
}
IMAGE = {"apa": "tajuk", "tutup": None, "masalah": "langkah"}  # "langkah" = animated text card of the manual steps  # scene → asset (default: same id); None = text card


def dur(scene: str) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                          str(V / "work" / "suara" / f"{scene}.mp3")], capture_output=True, text=True, check=True)
    return float(out.stdout)


def main() -> None:
    lines = [b["id"] for b in json.loads((V / "skrip.json").read_text())["baris"]]
    t, plan = INTRO, []
    for sid in lines:
        d = dur(sid)
        length = d + HOLD + (OUTRO - HOLD if sid == lines[-1] else 0)
        plan.append((sid, round(t, 2), round(length, 2)))
        t += length
    total = round(t, 2)
    filem = json.loads((V / "filem.json").read_text())
    filem.update({"tempoh": total, "suara": [{"id": s, "mula": round(st + 0.3, 2)} for s, st, _ in plan]})
    filem["sari"] = {"maks_perkataan": 7, "tanpa": ["tutup"]}
    filem.setdefault("teks", {}).update({f"t_{k}": v for k, v in TITLES.items()})
    filem["teks"].update({"tajuk": "BrokenSince", "slogan": "pandas bug reports, reproduced and dated.",
                          "url": "github.com/aimanmalib/brokensince", "badge": "1,260 pandas bug reports closed in 2026",
                          "label_ai": "Voice: AI clone of the author's own voice. Built with Claude Code; agent uses Claude + SIE."})
    (V / "filem.json").write_text(json.dumps(filem, indent=1, ensure_ascii=False) + "\n")

    scenes, tweens = [], []
    scenes.append(f'<div id="s-intro" class="clip scene card" data-start="0" data-duration="{INTRO}" data-track-index="1" '
                  f'data-track-kind="graphics"><div class="garis-aksen"></div><div class="tajuk">{{{{tajuk}}}}</div>'
                  f'<div class="slogan">{{{{slogan}}}}</div></div>')
    tweens.append('tl.fromTo("#s-intro .garis-aksen", {width: 0}, {width: 160, duration: 0.8, ease: "expo.out"}, 0.1);')
    tweens.append('tl.fromTo("#s-intro .slogan", {y: 24, opacity: 0}, {y: 0, opacity: 1, duration: 0.8, ease: "expo.out"}, 0.6);')
    for sid, st, ln in plan:
        img = IMAGE.get(sid, sid)
        if img == "langkah":
            steps = ["Read a long issue", "Rebuild the reporter's setup", "Try the snippet", "Hunt for duplicates",
                     "Ask for what is missing"]
            lis = "".join(f'<li id="m{i}">{x}</li>' for i, x in enumerate(steps))
            scenes.append(f'<div id="s-{sid}" class="clip scene card" data-start="{st}" data-duration="{ln}" data-track-index="1" '
                          f'data-track-kind="graphics"><div class="label">{{{{t_{sid}}}}}</div><ol class="langkah">{lis}</ol></div>')
            for i in range(len(steps)):
                tweens.append(f'tl.fromTo("#m{i}", {{x: -40, opacity: 0}}, {{x: 0, opacity: 1, duration: 0.5, ease: "expo.out"}}, {st + 0.4 + i * 1.15:.2f});')
            continue
        if img is None:
            body = ('<div class="garis-aksen"></div><div id="tutup-tajuk" class="tajuk">{{tajuk}}</div>'
                    '<div id="tutup-url" class="url">{{url}}</div><div class="halus">{{label_ai}}</div>')
            scenes.append(f'<div id="s-{sid}" class="clip scene card" data-start="{st}" data-duration="{ln}" data-track-index="1" '
                          f'data-track-kind="graphics">{body}</div>')
            tweens.append(f'tl.fromTo("#tutup-tajuk", {{clipPath: "inset(0 100% 0 0)"}}, {{clipPath: "inset(0 0% 0 0)", duration: 0.6, ease: "power3.out"}}, {st + 0.1});')
            continue
        w, h = Image.open(V / "assets" / f"{img}.png").size
        shown = FRAME_W * h / w
        pan = max(0.0, shown - FRAME_H) if sid in PAN else 0.0
        frame_h = round(min(FRAME_H, shown) + 2 * PAD)
        scenes.append(f'<div id="s-{sid}" class="clip scene shot" data-start="{st}" data-duration="{ln}" data-track-index="1" '
                      f'data-track-kind="graphics"><div class="label">{{{{t_{sid}}}}}</div><div class="frame" style="height: {frame_h}px">'
                      f'<img id="i-{sid}" src="assets/{img}.png" alt=""></div></div>')
        if sid == "buka":  # reading the report top-down, then the scale of the problem
            tweens.append(f'tl.fromTo("#s-buka .frame", {{clipPath: "inset(0 0 100% 0)"}}, {{clipPath: "inset(0 0 0% 0)", duration: 4.5, ease: "power1.inOut"}}, {st});')
            tweens.append(f'tl.fromTo("#badge", {{scale: 0.8, opacity: 0}}, {{scale: 1, opacity: 1, duration: 0.6, ease: "back.out(1.6)"}}, {st + 4.8});')
            scenes[-1] = scenes[-1].replace("</div></div>", '</div><div id="badge" class="badge">{{badge}}</div></div>', 1)
        if pan:
            tweens.append(f'tl.fromTo("#i-{sid}", {{y: 0}}, {{y: -{pan:.0f}, duration: {max(ln - 1.5, 1):.2f}, ease: "sine.inOut"}}, {st + 0.8});')
        else:
            tweens.append(f'tl.fromTo("#s-{sid} .frame", {{y: 14, opacity: 0.6}}, {{y: 0, opacity: 1, duration: 0.6, ease: "expo.out"}}, {st});')
        tweens.append(f'tl.fromTo("#s-{sid} .label", {{y: 18, opacity: 0}}, {{y: 0, opacity: 1, duration: 0.5, ease: "expo.out"}}, {st + 0.05});')
    tmpl = (V / "rangka.tmpl").read_text()
    tmpl = tmpl.replace("<!--ADEGAN-->", "\n      ".join(scenes)).replace("/*TWEEN*/", "\n      ".join(tweens))
    (V / "index.tmpl").write_text(tmpl)
    print(f"{len(plan)} scenes, {total} s")


if __name__ == "__main__":
    main()
