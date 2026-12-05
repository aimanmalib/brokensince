"""Lay out the film from the real voice lengths: writes video/filem.json (timings, titles) and video/index.tmpl (scenes).

    python3 video/susun.py && python3 -P -E ~/hackathon/pakej video bina ~/brokensince

Scene order = skrip.json order. A scene is one of:
- a terminal (TERM): the lines of a REAL recorded run (video/assets/rakaman.json from rakam.py), shown at their recorded times,
  sped up to fit the narration; every line keeps its own real elapsed-seconds stamp;
- a capture (video/assets/<id>.png from tangkap.py, 1:1 in the frame), or a stack of captures (STACK) shown one after another;
- a text card (CARDS) or the closing card.
Titles and card text live here and in filem.json "teks", so they change without touching the layout code.
HOLD = seconds the picture stays after the voice (kept short: the next line starts within ~1 s of the cut).
"""
import html
import json
import pathlib
import subprocess

from PIL import Image

V = pathlib.Path(__file__).resolve().parent
HOLD, INTRO, OUTRO = 0.7, 2.6, 3.0
FRAME_W, FRAME_H, PAD = 1444, 760, 28  # widest shown image, visible image height, inner padding
TITLES = {
    "buka": "A real pandas bug report", "masalah": "Triage today: by hand", "jalan": "A real run, recorded",
    "bukti": "The harness checks the work", "pendua": "Duplicate: SIE and the maintainers agree",
    "kes3": "Open issue #72413, this week", "tidakpasti": "Not sure? It says so", "sekat": "Unsafe code: blocked",
    "angka": "Measured, with and without SIE", "tutup": "BrokenSince",
}
TERM = {"buka": "start", "jalan": "rest"}  # buka shows the command + first line; jalan replays the rest of the same run
STACK = {"pendua": [("pendua", ""),
                    ("pendua-gh", "pandas issue #65518, a maintainer's comment")]}
CARDS = {
    "masalah": ("langkah", ["Read a long issue", "Rebuild the reporter's setup", "Try the snippet", "Hunt for duplicates",
                            "Ask for what is missing"]),
    "angka": ("angka", [("12 vs 9", "of 20 reports closed without a fix, answered right: SIE + Claude vs Claude alone"),
                        ("28 vs 12", "of 66 maintainer-confirmed duplicates, named issue ranked first: SIE vs keyword search"),
                        ("27 vs 28", "of 40 fixed bugs, proven on the releases: with SIE vs without")]),
}
TEXT = {"tajuk": "BrokenSince", "slogan": "pandas bug reports, reproduced and dated.", "url": "github.com/aimanmalib/brokensince",
        "badge": "1,260 pandas bug reports closed in 2026",
        "label_ai": "Voice: AI clone of the author's own voice. Built with Claude Code; the agent uses SIE + Claude."}


def dur(scene: str) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                          str(V / "work" / "suara" / f"{scene}.mp3")], capture_output=True, text=True, check=True)
    return float(out.stdout)


def tween(sel: str, start: str, end: str, at: float) -> str:
    return f'tl.fromTo("{sel}", {start}, {end}, {at:.2f});'


def run_lines() -> tuple[str, list[dict]]:
    rec = json.loads((V / "assets" / "rakaman.json").read_text())
    return rec["cmd"], [ln for ln in rec["lines"] if ln["text"].startswith("[")]


def terminal(sid: str, st: float, ln: float) -> tuple[str, list[str]]:
    cmd, lines = run_lines()
    e, tw = html.escape, []
    first = lines[:1] if TERM[sid] == "start" else lines
    rows = []
    for i, x in enumerate(first):
        stamp, rest = x["text"][1:].split("]", 1)  # progress.Progress: "[ 12.3s] <step, 14 wide> <text>"
        step, text = rest[1:15].strip(), rest[16:]
        cls = " fin" if step in ("bisect", "done") else ""
        rows.append(f'<div class="tl{cls}" id="{sid}-l{i}"><span class="ts">{e(stamp.strip())}</span>'
                    f'<span class="st">{e(step)}</span><span class="tx">{e(text.strip())}</span></div>')
    speed = ""
    if TERM[sid] == "start":
        tw.append(tween(f"#{sid}-cmd", '{clipPath: "inset(0 100% 0 0)"}', '{clipPath: "inset(0 0% 0 0)", duration: 1.2, ease: "none"}', st + 0.3))
        tw.append(tween(f"#{sid}-l0", "{opacity: 0}", '{opacity: 1, duration: 0.2, ease: "none"}', st + 1.8))
    else:
        span = max(ln - HOLD - 2.0, 4.0)
        t_end = lines[-1]["t"] - lines[0]["t"]
        k = t_end / span
        speed = f'<div class="laju">real run {lines[-1]["t"]:.0f} s, shown {k:.0f}× faster</div>'
        tw.append(f'tl.set("#{sid}-l0", {{opacity: 1}}, {st:.2f});')
        for i, x in enumerate(lines[1:], start=1):
            tw.append(tween(f"#{sid}-l{i}", "{opacity: 0, x: -12}", '{opacity: 1, x: 0, duration: 0.25, ease: "power2.out"}',
                            st + 0.8 + (x["t"] - lines[0]["t"]) / k))
    body = (f'<div class="term"><div class="cmd" id="{sid}-cmd"><span class="pr">$</span> {e(cmd)}</div>'
            f'<div class="out">{"".join(rows)}</div></div>{speed}')
    return body, tw


def shot(sid: str, img: str, top: int, max_h: int) -> tuple[str, float]:
    w, h = Image.open(V / "assets" / f"{img}.png").size
    shown_w = min(FRAME_W, w)
    shown_h = shown_w * h / w
    left = round((1920 - shown_w - 2 * PAD) / 2)
    vis = min(max_h, shown_h)
    style = f"top: {top}px; height: {round(vis + 2 * PAD)}px; width: {shown_w + 2 * PAD}px; left: {left}px"
    frame = (f'<div class="frame" id="f-{img}" style="{style}"><img id="i-{img}" src="assets/{img}.png" alt=""'
             f' style="width: {shown_w}px"></div>')
    return frame, max(0.0, shown_h - vis)


def card(sid: str, st: float) -> tuple[str, list[str]]:
    kind, items = CARDS[sid]
    e, tw = html.escape, []
    if kind == "angka":
        cells = "".join(f'<div class="row" id="a{i}"><b>{e(n)}</b><span>{e(lab)}</span></div>' for i, (n, lab) in enumerate(items))
        body, ids, step = f'<div class="angka">{cells}</div>', [f"#a{i}" for i in range(len(items))], None
    else:
        lis = "".join(f'<li id="m{i}">{e(x)}</li>' for i, x in enumerate(items))
        body, ids, step = f'<ol class="langkah">{lis}</ol>', [f"#m{i}" for i in range(len(items))], 0.9
    for i, sel in enumerate(ids):
        at = st + 0.3 + i * (step or 0)
        if step is None:  # numbers arrive as the narration reaches each one
            at = st + 0.3 + i * (dur(sid) / len(ids))
        tw.append(tween(sel, "{y: 24, opacity: 0}", '{y: 0, opacity: 1, duration: 0.5, ease: "expo.out"}', at))
    return body, tw


def main() -> None:
    lines = [b["id"] for b in json.loads((V / "skrip.json").read_text())["baris"]]
    t, plan = INTRO, []
    for sid in lines:
        length = dur(sid) + HOLD + (OUTRO if sid == lines[-1] else 0) + (1.6 if sid == "buka" else 0)
        plan.append((sid, round(t, 2), round(length, 2)))
        t += length
    total = round(t, 2)
    filem = json.loads((V / "filem.json").read_text())
    voice_at = {s: round(st + 0.25 + (1.6 if s == "buka" else 0), 2) for s, st, _ in plan}
    filem.update({"tempoh": total, "suara": [{"id": s, "mula": voice_at[s]} for s, _, _ in plan]})
    filem["sari"] = {"maks_perkataan": 7, "tanpa": ["tutup"]}
    filem["teks"] = {**TEXT, **{f"t_{k}": v for k, v in TITLES.items()}}
    (V / "filem.json").write_text(json.dumps(filem, indent=1, ensure_ascii=False) + "\n")

    clip = 'data-track-index="1" data-track-kind="graphics"'
    scenes = [f'<div id="s-intro" class="clip scene card" data-start="0" data-duration="{INTRO}" {clip}>'
              f'<div class="garis-aksen"></div><div class="tajuk">{{{{tajuk}}}}</div><div class="slogan">{{{{slogan}}}}</div></div>']
    tweens = ['tl.fromTo("#s-intro .garis-aksen", {width: 0}, {width: 160, duration: 0.8, ease: "expo.out"}, 0.1);',
              'tl.fromTo("#s-intro .slogan", {y: 24, opacity: 0}, {y: 0, opacity: 1, duration: 0.8, ease: "expo.out"}, 0.5);']
    for sid, st, ln in plan:
        head = f'<div id="s-{sid}" class="clip scene {{kind}}" data-start="{st}" data-duration="{ln}" {clip}>'
        label = f'<div class="label">{{{{t_{sid}}}}}</div>'
        if sid != "tutup":
            tweens.append(tween(f"#s-{sid} .label", "{y: 18, opacity: 0}", '{y: 0, opacity: 1, duration: 0.5, ease: "expo.out"}', st + 0.05))
        if sid == "tutup":
            scenes.append(head.format(kind="card") + '<div class="garis-aksen"></div><div id="tutup-tajuk" class="tajuk">{{tajuk}}</div>'
                          '<div id="tutup-url" class="url">{{url}}</div><div class="halus">{{label_ai}}</div></div>')
            tweens.append(tween("#tutup-tajuk", '{clipPath: "inset(0 100% 0 0)"}', '{clipPath: "inset(0 0% 0 0)", duration: 0.6, ease: "power3.out"}', st + 0.1))
            continue
        if sid in TERM:
            body, tw = terminal(sid, st, ln)
            scenes.append(head.format(kind="shot dark") + label + body + "</div>")
            tweens += tw
            continue
        if sid in CARDS:
            body, tw = card(sid, st)
            extra = '<div id="badge" class="badge">{{badge}}</div>' if sid == "masalah" else ""
            scenes.append(head.format(kind="card") + label + body + extra + "</div>")
            tweens += tw
            if extra:
                tweens.append(tween("#badge", "{scale: 0.8, opacity: 0}", '{scale: 1, opacity: 1, duration: 0.6, ease: "back.out(1.6)"}', st + 0.6 + dur(sid) * 0.4))
            continue
        if sid in STACK:
            # the second capture slides in over the lower part of the first (its top result stays in view);
            # each caption sits just under its own frame
            parts, top = [], 130
            for j, (img, cap) in enumerate(STACK[sid]):
                w, h = Image.open(V / "assets" / f"{img}.png").size
                frame_h = round(min(FRAME_W, w) * h / w + 2 * PAD)
                frame, _ = shot(sid, img, top, 560)
                parts.append(frame + (f'<div class="cap-img" id="c-{img}" style="top: {top + min(frame_h, 616) + 12}px">'
                                      f'{html.escape(cap)}</div>' if cap else ""))
                at = st + 0.2 if j == 0 else st + 0.25 + dur(sid) * 0.55
                tweens.append(tween(f"#f-{img}", "{y: 40, opacity: 0}", '{y: 0, opacity: 1, duration: 0.6, ease: "expo.out"}', at))
                if cap:
                    tweens.append(tween(f"#c-{img}", "{opacity: 0}", '{opacity: 1, duration: 0.4, ease: "none"}', at))
                top += min(frame_h, 616) - 130
            scenes.append(head.format(kind="shot") + label + "".join(parts) + "</div>")
            continue
        frame, pan = shot(sid, sid, 130, FRAME_H)
        scenes.append(head.format(kind="shot") + label + frame + "</div>")
        tweens.append(tween(f"#f-{sid}", "{y: 14, opacity: 0.6}", '{y: 0, opacity: 1, duration: 0.6, ease: "expo.out"}', st))
        if pan:
            tweens.append(tween(f"#i-{sid}", "{y: 0}", f'{{y: -{pan:.0f}, duration: {max(ln - 2.5, 1):.2f}, ease: "sine.inOut"}}', st + 1.2))
    tmpl = (V / "rangka.tmpl").read_text()
    tmpl = tmpl.replace("<!--ADEGAN-->", "\n      ".join(scenes)).replace("/*TWEEN*/", "\n      ".join(tweens))
    (V / "index.tmpl").write_text(tmpl)
    print(f"{len(plan)} scenes, {total} s")


if __name__ == "__main__":
    main()
