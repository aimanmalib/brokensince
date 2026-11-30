"""First broken release (PRD R10). The runner is injected so unit tests use a fake one.

runner(version) -> {"status": "lulus"|"gagal"|"lain"|"tamat_masa", ...}. Only "gagal" with the matching symptom counts as broken
(the caller folds symptom matching into the status it returns). "lain" bounds the range; it is never evidence.
"""

from __future__ import annotations

from typing import Callable

from packaging.version import Version

Runner = Callable[[str], dict]


def bisect(releases: list[str], reported: str, runner: Runner, confirm_runs: int = 2) -> dict:
    """Search releases <= reported for the adjacent pair (pass k-1, fail k). Returns verdict + every run made."""
    ordered = sorted((r for r in releases if Version(r) <= Version(reported)), key=Version)
    runs: dict[str, str] = {}

    def run(v: str) -> str:
        if v not in runs:
            runs[v] = runner(v)["status"]
        return runs[v]

    if not ordered or run(ordered[-1]) != "gagal":
        return {"verdict": "not_failing_on_reported", "runs": runs}
    lo, hi = 0, len(ordered) - 1  # invariant: ordered[hi] fails
    # Oldest release first: if it fails too, the bug predates the tested range.
    first = run(ordered[0])
    if first == "gagal":
        return {"verdict": "broken_before_range", "first_broken": None, "oldest_tested": ordered[0], "runs": runs}
    if first != "lulus":
        # walk up until a clean pass/fail boundary; "lain" releases bound the range
        while lo < hi and run(ordered[lo]) not in {"lulus", "gagal"}:
            lo += 1
        if run(ordered[lo]) == "gagal":
            return {"verdict": "broken_since_bounded", "first_broken": ordered[lo], "bound": ordered[lo - 1] if lo else None,
                    "runs": runs}
    # ordered[lo] passes, ordered[hi] fails
    while hi - lo > 1:
        mid = (lo + hi) // 2
        s = run(ordered[mid])
        if s == "gagal":
            hi = mid
        elif s == "lulus":
            lo = mid
        else:  # "lain": cannot tell; shrink from the passing side and keep it as a bound
            lo = mid
            runs[ordered[mid]] = s
    prev, broke = ordered[lo], ordered[hi]
    if run(prev) != "lulus":
        return {"verdict": "broken_since_bounded", "first_broken": broke, "bound": prev, "runs": runs}
    confirm = []
    for _ in range(confirm_runs):
        confirm.append((runner(prev)["status"], runner(broke)["status"]))
    stable = all(p == "lulus" and b == "gagal" for p, b in confirm)
    return {"verdict": "broken_since" if stable else "flaky", "first_broken": broke, "last_good": prev,
            "confirm": confirm, "runs": runs}
