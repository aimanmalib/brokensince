"""Record a REAL `brokensince triage` run line by line, with the second each line appeared (the video replays it, no mock-up).

    python3 video/rakam.py            → video/assets/rakaman.json  {"cmd", "commit", "recorded_utc", "lines": [{"t", "text"}]}

The film (susun.py) shows these lines at their recorded times, sped up, with the real elapsed clock beside them.
"""
import datetime
import json
import os
import pathlib
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "video" / "assets" / "rakaman.json"
CMD = ["uv", "run", "--frozen", "brokensince", "triage", "71567", "--fixed-in", "3.1.1"]
SHOWN = "brokensince triage 71567 --fixed-in 3.1.1"


def main() -> int:
    home = str(pathlib.Path.home())
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    t0, lines = time.monotonic(), []
    proc = subprocess.Popen(CMD, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                            env={**os.environ, "PYTHONUNBUFFERED": "1"})
    for raw in proc.stdout:
        text = raw.rstrip("\n").replace(home, "~")
        lines.append({"t": round(time.monotonic() - t0, 2), "text": text})
        print(text, flush=True)
    rc = proc.wait()
    OUT.write_text(json.dumps({"cmd": SHOWN, "commit": commit, "rc": rc, "seconds": round(time.monotonic() - t0, 1),
                               "recorded_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                               "lines": lines}, indent=1, ensure_ascii=False) + "\n")
    return rc


if __name__ == "__main__":
    sys.exit(main())
