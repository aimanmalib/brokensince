"""Live progress lines for `brokensince triage` (stderr), one line per real step, with the seconds since the start.

The pipeline calls these as each step finishes; nothing here decides anything. Eval runs pass no stream, so they stay quiet.
"""

from __future__ import annotations

import sys
import time
from typing import TextIO

STATUS = {"gagal": "FAIL", "lulus": "PASS"}
SYMPTOM = {"gagal_sepadan": "FAIL, the error the report shows", "gagal_lain": "FAIL, a different error", "lulus": "PASS"}


def _short(text: str, n: int = 64) -> str:
    text = " ".join(str(text).split())
    return text if len(text) <= n else text[: n - 1] + "…"


def _field(rec: dict, key: str) -> str | None:
    f = rec.get(key)
    return f"{f['value']} ({f['source']})" if isinstance(f, dict) and f.get("value") else None


class Progress:
    def __init__(self, stream: TextIO | None = None):
        self.stream, self.t0 = stream, time.monotonic()

    def say(self, step: str, text: str) -> None:
        if self.stream is None:
            return
        print(f"[{time.monotonic() - self.t0:6.1f}s] {step:<14} {text}", file=self.stream, flush=True)

    def issue(self, number: int, title: str, body: str) -> None:
        self.say("issue", f"#{number} {_short(title)} ({len(body):,} chars)")

    def record(self, rec: dict) -> None:
        parts = [p for p in (_field(rec, "reported_version"), _field(rec, "error_type")) if p]
        if rec.get("api_names"):
            parts.append(", ".join(rec["api_names"][:3]))
        self.say("SIE Extract", " · ".join(parts) or "no fields")

    def decision(self, decision: dict, go: bool, reason: str) -> None:
        kind, rep = decision.get("kind") or {}, decision.get("reproducible_here") or {}
        bits = [f"{kind.get('answer')} {kind.get('probabilities', {}).get(kind.get('answer'), 0):.2f}" if kind else "",
                f"{rep.get('answer')} {rep.get('probabilities', {}).get(rep.get('answer'), 0):.2f}" if rep else ""]
        self.say("SIE Decide", " · ".join(b for b in bits if b) + (" → go" if go else f" → stop: {reason}"))

    def duplicates(self, kept: list[dict], field: str, minimum: float) -> None:
        if not kept:
            self.say("SIE dups", f"no earlier report at or above {field} {minimum:.2f}")
            return
        top = kept[0]
        self.say("SIE dups", f"{len(kept)} earlier report(s) ≥ {minimum:.2f}; closest #{top['number']} ({top[field]:.2f}),"
                             " handed to Claude to judge")

    def tests(self, similar: list[dict]) -> None:
        if similar:
            self.say("SIE tests", f"closest pandas test {similar[0]['name']} ({similar[0]['score']:.2f})")

    def tool(self, tool: str, args: dict, allowed: bool, reason: str) -> None:
        """Every agent tool call, as the action log records it."""
        if tool == "run_test":
            where = f"pandas {args.get('version')}"
            self.say("Claude test", f"{where}: {SYMPTOM.get(reason, reason)}" if allowed else f"{where}: refused ({reason})")
        elif tool == "write_report":
            self.say("Claude", f"verdict {reason}")
        elif tool == "post_comment":
            self.say("post", f"not posted ({reason})")

    def check(self, label: str, version: str, status: str, exc: str | None) -> None:
        self.say(f"harness {label}", f"pandas {version}: {STATUS.get(status, status)}" + (f" {exc}" if exc else ""))

    def bisect(self, out: dict) -> None:
        if out.get("blocked"):
            self.say("bisect", "blocked by the guard")
            return
        runs = out.get("runs") or {}
        order = sorted(runs, key=lambda v: tuple(int(x) for x in v.split(".") if x.isdigit()))
        strip = " · ".join(f"{v} {STATUS.get(runs[v], runs[v])}" for v in order)
        tail = f"broken since {out['first_broken']} (last good {out['last_good']})" if out.get("first_broken") else out.get("verdict")
        self.say("bisect", f"{strip} → {tail}")

    def done(self, verdict: str) -> None:
        self.say("done", verdict)


def stderr() -> Progress:
    return Progress(sys.stderr)
