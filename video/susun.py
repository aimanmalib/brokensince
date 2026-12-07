"""Lay out the film from the real voice lengths: writes video/filem.json (timings, titles) and video/index.tmpl (scenes).

    python3 video/susun.py && python3 -P -E ~/hackathon/pakej video bina ~/brokensince

Scene order = skrip.json order (v4, JD6). A scene is one of:
- a terminal (TERM): the lines of a REAL recorded run (video/assets/rakaman*.json from rakam.py / rakam_mcp.py), shown at their
  recorded times, sped up to fit the narration; every line keeps its own real elapsed-seconds stamp;
- the fix arm (baiki.py): #71567 replayed from its recorded result file, rows + the diff;
- a capture (video/assets/<name>.png from tangkap.py, 1:1 in the frame);
- a text card (CARDS) or the closing card.
Things appear when the voice says them: AT maps an element to a phrase of the spoken line, timed by the voice's own character
alignment (video/work/suara/<id>.json). Titles, the "how it was checked" lines and card text live here and in filem.json "teks",
so they change without touching the layout code. There is no silent title card: the voice starts at VOICE_IN.
"""
import html
import json
import pathlib
import subprocess

from PIL import Image

import baiki

V = pathlib.Path(__file__).resolve().parent
HOLD, OUTRO, VOICE_IN = 0.6, 2.0, 0.3  # gaps + end card trimmed so the cut stays <= 170 s
FRAME_W, PAD = 1444, 28  # widest shown image, inner padding
TITLES = {
    "buka": "A real pandas bug report", "kad": "What BrokenSince does",
    "kes1": "Case 1 of 3 · regression #71567", "baiki": "Fix arm · #71567",
    "kes2": "Case 2 of 3 · duplicate #65518",
    "kes3": "Case 3 of 3 · open issue #72413", "mcp": "Claude Code, calling the same tools over MCP",
    "tidakpasti": "Not sure? It says what is missing", "sekat": "Unsafe code: blocked before it runs",
    "angka": "Measured, with and without SIE", "tutup": "BrokenSince",
}
CHECKED = {  # one line under each case title: how the result was checked (README «Three cases», JC6)
    "kes1": "Checked: fails on 3.1.0 with the reported ValueError, passes on 3.1.1; bisection confirmed twice",
    "kes2": "Checked: the maintainer closed it as “Duplicate of #63879”",
    "kes3": "Checked: the harness re-ran the test on 3.1.1 and saw the reported error; nothing posted",
    "baiki": baiki.checked(baiki.record()),
}
# scene → (recording, which lines: "all" | "until:<step>" , extra lines kept besides the "[ t] step text" progress lines)
TERM = {
    "buka": ("rakaman.json", "until:issue"),
    "kes1": ("rakaman.json", "all"),
    "kes2": ("rakaman-65518.json", "until:SIE dups"),
    "kes3": ("rakaman-72413.json", "all"),
    "mcp": ("rakaman-mcp.json", "all"),
}
EVEN = {"mcp"}  # rows arrive evenly through the narration; each row keeps its real elapsed-seconds stamp
TERM_EXTRA = {"kes3": "Evidence block"}  # the recorded line that introduces the evidence block (JC2)
SIDE = {  # a capture that slides in beside / under a terminal, at a phrase of the voice
    "kes2": ("pendua-gh", "A pandas maintainer", "pandas issue #65518: the maintainer's own comment"),
}
NOTE = {  # one plain line under a terminal, at a phrase of the voice (from a committed result file, see sie-claims.json)
    "kes2": ("Claude alone", "Claude alone, same report: “reproduced”, no earlier report named"),
}
CARDS = {
    "kad": ("baris", [("Workflow", "pandas maintainers triage bug reports by hand: 1,260 closed in 2026", "Maintainers"),
                      ("Input", "a GitHub issue as people write it: prose, partial code, tracebacks", "takes the issue"),
                      ("Action", "SIE sorts it, Claude writes one test, a network-less sandbox runs it on real releases",
                       "returns a failing test"),
                      ("Proof", "the harness decides: fails on the reported release, passes on the fixing one",
                       "and the evidence")]),
    # (figure, what it counts, phrase it arrives on, row style): the two significant results first, the tie last and said plainly
    "angka": ("angka", [("28 vs 12", "of 66 maintainer-confirmed duplicates, named issue first: SIE vs keyword "
                         "search (BM25), exact McNemar p = 0.0004", "On sixty six", "kuat"),
                        ("50 vs 21", "of 95 fixed bugs, the file the fix changed ranked first: SIE vs keyword "
                         "search (BM25), p < 0.0001", "On ninety five", "kuat"),
                        ("38 vs 32", "of 60 reports closed without a fix, answered right: SIE + Claude vs Claude alone",
                         "On sixty reports", ""),
                        ("27 vs 28", "of 40 fixed bugs proven on the real releases, with SIE vs without: "
                         "no gain here, and we say so", "On forty", "redup")]),
}
TEXT = {"tajuk": "BrokenSince", "slogan": "pandas bug reports, reproduced and dated.", "url": "github.com/aimanmalib/brokensince",
        "t_buka2": "One command",
        "label_ai": "Voice: AI clone of the author's own voice. Built with Claude Code; the agent uses SIE + Claude."}


def dur(scene: str) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                          str(V / "work" / "suara" / f"{scene}.mp3")], capture_output=True, text=True, check=True)
    return float(out.stdout)


def at(scene: str, phrase: str) -> float:
    """Seconds into the voice line where `phrase` is spoken (ElevenLabs character alignment of the spoken text)."""
    voice = json.loads((V / "work" / "suara" / f"{scene}.json").read_text())
    i = voice["teks"].find(phrase)
    if i < 0:
        raise SystemExit(f"{scene}: phrase not in the spoken line: {phrase!r}")
    return voice["al"]["character_start_times_seconds"][i]


def tween(sel: str, start: str, end: str, t: float) -> str:
    return f'tl.fromTo("{sel}", {start}, {end}, {t:.2f});'


def recording(name: str) -> dict:
    return json.loads((V / "assets" / name).read_text())


def term_rows(sid: str) -> tuple[str, list[dict], float]:
    """→ (command shown, rows [{t, step, text, fin}], whole run seconds) for a terminal scene."""
    name, which = TERM[sid]
    rec = recording(name)
    rows = []
    if name == "rakaman-mcp.json":
        label = {"call": "tool call", "result": "result", "text": "Claude"}
        rows = [{"t": x["t"], "stamp": f'{x["t"]:.1f}s', "step": label[x["kind"]], "text": x["text"], "fin": x["kind"] == "text"}
                for x in rec["lines"] if x["kind"] in label]
        return f'claude -p "…issue {rec["prompt"].split("issue ", 1)[1].split(":", 1)[0]}…"   (MCP server: brokensince)', rows, rows[-1]["t"]
    for x in rec["lines"]:
        if x["text"].startswith("["):
            stamp, rest = x["text"][1:].split("]", 1)  # progress.Progress: "[ 12.3s] <step, 14 wide> <text>"
            step, text = rest[1:15].strip(), rest[16:].strip()
            rows.append({"t": x["t"], "stamp": stamp.strip(), "step": step, "text": text, "fin": step in ("bisect", "done")})
        elif sid in TERM_EXTRA and x["text"].startswith(TERM_EXTRA[sid]):
            rows.append({"t": x["t"], "stamp": "", "step": "output", "text": x["text"].rstrip(":") + ". Nothing is posted.",
                         "fin": True})
    if which.startswith("until:"):
        stop = which.split(":", 1)[1]
        end = next(i for i, r in enumerate(rows) if r["step"] == stop)
        rows = rows[: end + 1]
        if sid != "buka":
            rows[-1]["fin"] = True
    return rec["cmd"], rows, rec["seconds"]


def terminal(sid: str, st: float, ln: float) -> tuple[str, list[str]]:
    cmd, rows, whole = term_rows(sid)
    e, tw = html.escape, []
    cells = "".join(f'<div class="tl{" fin" if r["fin"] else ""}" id="{sid}-l{i}"><span class="ts">{e(r["stamp"])}</span>'
                    f'<span class="st">{e(r["step"])}</span><span class="tx">{e(r["text"])}</span></div>'
                    for i, r in enumerate(rows))
    speed = ""
    if sid == "buka":  # the command types itself while the issue is still on screen, then its first line appears
        tw.append(tween(f"#{sid}-cmd", '{clipPath: "inset(0 100% 0 0)"}', '{clipPath: "inset(0 0% 0 0)", duration: 1.0, ease: "none"}', st + 2.9))
        tw.append(tween(f"#{sid}-l0", "{opacity: 0}", '{opacity: 1, duration: 0.2, ease: "none"}', st + 4.1))
    else:
        t0, t_end = rows[0]["t"], rows[-1]["t"]
        lead = 0.8
        span = max(ln - HOLD - lead - 1.2, 2.0)
        if sid in SIDE:  # the capture takes the second half of the scene: the run must be on screen before it
            span = max(at(sid, SIDE[sid][1]) - lead - 0.3, 2.0)
        k = max((t_end - t0) / span, 1.0)
        shown = f"first {t_end:.0f} s of {whole:.0f} s" if t_end < whole - 5 else f"{whole:.0f} s"
        pace = (f", shown {k:.0f}× faster" if k >= 1.5 else ", real time")
        if sid in EVEN:  # one long wait (a cold SIE call) would leave the screen still while the voice goes on
            pace = ", waits shortened; times are real"
        speed = f'<div class="laju{"" if sid in CHECKED else " laju-bawah"}">real run, {shown}{pace}</div>'
        tw.append(f'tl.set("#{sid}-l0", {{opacity: 1}}, {st:.2f});')
        for i, r in enumerate(rows[1:], start=1):
            t_row = (i / (len(rows) - 1)) * span if sid in EVEN else (r["t"] - t0) / k
            tw.append(tween(f"#{sid}-l{i}", "{opacity: 0, x: -12}", '{opacity: 1, x: 0, duration: 0.25, ease: "power2.out"}',
                            st + lead + t_row))
    body = (f'<div class="term{" term-mcp" if sid == "mcp" else ""}"><div class="cmd" id="{sid}-cmd"><span class="pr">$</span> {e(cmd)}</div>'
            f'<div class="out">{cells}</div></div>{speed}')
    return body, tw


def shot(img: str, top: int, max_h: int, width: int = FRAME_W, left: int | None = None) -> tuple[str, float]:
    w, h = Image.open(V / "assets" / f"{img}.png").size
    shown_w = min(width, w)
    shown_h = shown_w * h / w
    left = round((1920 - shown_w - 2 * PAD) / 2) if left is None else left
    vis = min(max_h, shown_h)
    style = f"top: {top}px; height: {round(vis + 2 * PAD)}px; width: {shown_w + 2 * PAD}px; left: {left}px"
    frame = (f'<div class="frame" id="f-{img}" style="{style}"><img id="i-{img}" src="assets/{img}.png" alt=""'
             f' style="width: {shown_w}px"></div>')
    return frame, max(0.0, shown_h - vis)


def card(sid: str, st: float) -> tuple[str, list[str]]:
    kind, items = CARDS[sid]
    e, tw = html.escape, []
    times = [st + VOICE_IN + at(sid, item[2]) for item in items]
    if kind == "angka":
        cells = "".join(f'<div class="row {cls}" id="a{i}"><b>{e(n)}</b><span>{e(lab)}</span></div>'
                        for i, (n, lab, _, cls) in enumerate(items))
        body = f'<div class="angka">{cells}</div>'
        for i, t in enumerate(times):
            tw.append(tween(f"#a{i}", "{y: 24, opacity: 0}", '{y: 0, opacity: 1, duration: 0.5, ease: "expo.out"}', t))
    else:
        cells = "".join(f'<div class="row" id="b{i}"><b>{e(term)}</b><span>{e(text)}</span></div>'
                        for i, (term, text, _) in enumerate(items))
        body = f'<div class="baris">{cells}</div>'
        for i, t in enumerate(times):
            tw.append(tween(f"#b{i}", "{x: -18, opacity: 0}", '{x: 0, opacity: 1, duration: 0.5, ease: "expo.out"}', t))
    return body, tw


def main() -> None:
    lines = [b["id"] for b in json.loads((V / "skrip.json").read_text())["baris"]]
    t, plan = 0.0, []
    for sid in lines:
        length = dur(sid) + HOLD + (OUTRO if sid == lines[-1] else 0) + (VOICE_IN if sid == lines[0] else 0)
        plan.append((sid, round(t, 2), round(length, 2)))
        t += length
    total = round(t, 2)
    filem = json.loads((V / "filem.json").read_text())
    filem.update({"tempoh": total, "suara": [{"id": s, "mula": round(st + VOICE_IN, 2)} for s, st, _ in plan]})
    filem["sari"] = {"maks_perkataan": 7, "tanpa": ["tutup"]}
    filem["teks"] = {**TEXT, **{f"t_{k}": v for k, v in TITLES.items()}, **{f"c_{k}": v for k, v in CHECKED.items()}}
    (V / "filem.json").write_text(json.dumps(filem, indent=1, ensure_ascii=False) + "\n")

    clip = 'data-track-index="1" data-track-kind="graphics"'
    scenes, tweens = [], []
    for sid, st, ln in plan:
        head = f'<div id="s-{sid}" class="clip scene {{kind}}" data-start="{st}" data-duration="{ln}" {clip}>'
        label = f'<div class="label">{{{{t_{sid}}}}}</div>' + (f'<div class="cek">{{{{c_{sid}}}}}</div>' if sid in CHECKED else "")
        if sid != "tutup":
            tweens.append(tween(f"#s-{sid} .label", "{y: 18, opacity: 0}", '{y: 0, opacity: 1, duration: 0.5, ease: "expo.out"}', st + 0.05))
        if sid in CHECKED:
            tweens.append(tween(f"#s-{sid} .cek", "{opacity: 0}", '{opacity: 1, duration: 0.4, ease: "none"}', st + 0.4))
        if sid == "tutup":
            scenes.append(head.format(kind="card") + '<div class="garis-aksen"></div><div id="tutup-tajuk" class="tajuk">{{tajuk}}</div>'
                          '<div class="slogan">{{slogan}}</div><div id="tutup-url" class="url">{{url}}</div>'
                          '<div class="halus">{{label_ai}}</div></div>')
            tweens.append(tween("#tutup-tajuk", '{clipPath: "inset(0 100% 0 0)"}', '{clipPath: "inset(0 0% 0 0)", duration: 0.6, ease: "power3.out"}', st + 0.1))
            continue
        if sid == "buka":  # the issue as the reporter wrote it, then the one command over it
            frame, _ = shot("gh-71567", 130, 820)  # title + the reporter's code stay still: no pan
            body, tw = terminal(sid, st, ln)
            scenes.append(head.format(kind="shot") + label + frame + f'<div class="over dark" id="buka-term"><div class="label">{{{{t_buka2}}}}</div>{body}</div></div>')
            tweens.append(tween("#f-gh-71567", "{y: 14, opacity: 0.6}", '{y: 0, opacity: 1, duration: 0.6, ease: "expo.out"}', st))
            tweens.append(tween("#buka-term", "{opacity: 0}", '{opacity: 1, duration: 0.4, ease: "power2.out"}', st + 2.6))
            tweens += tw
            continue
        if sid == "baiki":
            body, tw = baiki.scene(sid, st, at, VOICE_IN, tween)
            scenes.append(head.format(kind="shot dark") + label + body + "</div>")
            tweens += tw
            continue
        if sid in TERM:
            body, tw = terminal(sid, st, ln)
            extra = ""
            if sid in SIDE:
                img, phrase, cap = SIDE[sid]
                frame, _ = shot(img, 590, 300, left=102)  # 1:1, so the maintainer's words are legible
                extra += frame + f'<div class="cap-side" id="c-{img}">{html.escape(cap)}</div>'
                t_in = st + VOICE_IN + at(sid, phrase)
                tweens.append(tween(f"#f-{img}", "{y: 60, opacity: 0}", '{y: 0, opacity: 1, duration: 0.6, ease: "expo.out"}', t_in))
                tweens.append(tween(f"#c-{img}", "{opacity: 0}", '{opacity: 1, duration: 0.4, ease: "none"}', t_in + 0.2))
            if sid in NOTE:
                phrase, text = NOTE[sid]
                extra += f'<div class="note" id="n-{sid}">{html.escape(text)}</div>'
                tweens.append(tween(f"#n-{sid}", "{opacity: 0, y: 12}", '{opacity: 1, y: 0, duration: 0.4, ease: "expo.out"}',
                                    st + VOICE_IN + at(sid, phrase)))
            scenes.append(head.format(kind="shot dark") + label + body + extra + "</div>")
            tweens += tw
            continue
        if sid in CARDS:
            body, tw = card(sid, st)
            scenes.append(head.format(kind="card") + label + body + "</div>")
            tweens += tw
            continue
        frame, pan = shot(sid, 130, 760)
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
