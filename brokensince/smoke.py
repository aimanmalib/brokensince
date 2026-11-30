"""`brokensince smoke`: one real call per SIE task, the sandbox on two releases, and the release list."""

from __future__ import annotations

import time

from . import sandbox, sie, versions

ISSUE = """BUG: Series.map returns read-only result
pandas 3.1.0 on Linux, python 3.12. After s = pd.Series(pd.date_range('2024', periods=3)).map(lambda x: x)
assigning s.iloc[0] = pd.Timestamp('2020') raises ValueError: assignment destination is read-only.
This worked in 3.0.6."""


def run() -> int:
    ok = True
    print(f"SIE mode {sie.mode()} models {sie.models()}")
    checks = {
        "extract": lambda: sie.extract_schema(ISSUE, {"type": "object", "properties": {
            "reported version": {"type": "string"}, "error type": {"type": "string"},
            "error message": {"type": "string"}}}, labels=["python api name"]),
        "decide": lambda: sie.decide(ISSUE, {
            "kind": {"type": "choice", "instructions": "What kind of GitHub issue is this?",
                     "criteria": {"bug": "something is broken", "enhancement": "asks for a new feature",
                                  "usage_question": "asks how to use pandas"}},
            "is_regression": {"type": "noul", "instructions": "Does the report say it worked in an earlier version?"}}),
        "encode": lambda: [len(v) for v in sie.encode(["Series.map read-only", "read_csv path objects"])],
        "score": lambda: sie.score("Series.map returns read-only result",
                                   ["test_map_datetimelike_writable", "test_read_csv_tmpdir", "test_plot_hist"]),
    }
    for task, fn in checks.items():
        start = time.monotonic()
        try:
            out = fn()
            brief = out.get("data", out.get("entities")) if isinstance(out, dict) else out
            print(f"[ok] {task} {time.monotonic() - start:.1f}s {str(brief)[:300]}")
        except Exception as exc:  # report every failure, keep going
            ok = False
            print(f"[FAIL] {task}: {type(exc).__name__}: {exc}")
    rel = versions.releases()
    print(f"[ok] releases {len(rel)}: {rel[0]} .. {rel[-1]}")
    src = "import pandas as pd\n\ndef test_v():\n    assert pd.__version__ == '%s'\n" % rel[-1]
    for v in rel[-2:]:
        r = sandbox.run_test(src, v)
        expected = "lulus" if v == rel[-1] else "gagal"
        good = r["status"] == expected
        ok &= good
        print(f"[{'ok' if good else 'FAIL'}] sandbox pandas {v}: {r['status']} ({r['seconds']}s)")
    print("SMOKE", "GREEN" if ok else "RED")
    return 0 if ok else 1
