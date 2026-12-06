"""Live progress lines of `brokensince triage`: one line per real step, silent in eval runs."""
import io

from brokensince import progress, tools


def _lines(fn) -> list[str]:
    buf = io.StringIO()
    fn(progress.Progress(buf))
    return buf.getvalue().splitlines()


def test_silent_without_stream(capsys):
    p = progress.Progress()
    p.issue(1, "t", "b")
    p.check("reported", "3.1.0", "gagal", "ValueError")
    assert capsys.readouterr() == ("", "")


def test_record_splits_regex_from_sie():
    rec = {"reported_version": {"value": "3.1.0", "source": "regex"}, "error_type": {"value": "ValueError", "source": "regex"},
           "expected": {"value": "the datetime values unchanged", "source": "sie"}, "api_names": ["Series", "date_range", "map"]}
    regex_line, sie_line = _lines(lambda p: p.record(rec, ["date_range", "map"]))
    assert "Record (regex)" in regex_line and "3.1.0 · ValueError · date_range, map" in regex_line and "SIE" not in regex_line
    assert "SIE Extract" in sie_line and "expected: the datetime values unchanged" in sie_line and "API Series" in sie_line
    assert "regex" not in sie_line and "3.1.0" not in sie_line


def test_sie_label_never_on_regex_fields():
    """Run 5 demo #71567 printed 'SIE Extract 3.1.0 (regex) · ValueError (regex)': every field there came from regex."""
    rec = {"reported_version": {"value": "3.1.0", "source": "regex"}, "error_type": {"value": "ValueError", "source": "regex"},
           "api_names": ["map"]}
    _, sie_line = _lines(lambda p: p.record(rec, ["map"]))
    assert sie_line.endswith("SIE Extract    nothing beyond the regex record")
    _, unknown = _lines(lambda p: p.record(rec))  # API names of unknown origin are not credited to SIE
    assert "API" not in unknown


def test_decision_and_duplicates():
    dec = {"kind": {"answer": "bug", "probabilities": {"bug": 0.87}},
           "reproducible_here": {"answer": "self_contained", "probabilities": {"self_contained": 0.418}}}
    dups = [{"number": 62307, "rerank": 0.752}, {"number": 63420, "rerank": 0.723}]
    lines = _lines(lambda p: (p.decision(dec, True, "go"), p.duplicates(dups, "rerank", 0.5), p.duplicates([], "rerank", 0.5)))
    assert lines[0].endswith("bug 0.87 · self_contained 0.42 → go")
    assert "2 earlier report(s)" in lines[1] and "#62307 (0.75)" in lines[1]
    assert "no earlier report" in lines[2]


def test_checks_and_bisect_strip_sorted_by_release():
    out = {"verdict": "broken_since", "first_broken": "3.1.0", "last_good": "3.0.6",
           "runs": {"3.1.0": "gagal", "2.2.3": "lulus", "3.0.10": "lulus", "3.0.6": "lulus"}}
    lines = _lines(lambda p: (p.check("reported", "3.1.0", "gagal", "ValueError"), p.check("fixed", "3.1.1", "lulus", None),
                              p.bisect(out)))
    assert lines[0].endswith("harness        reported pandas 3.1.0: FAIL ValueError") and lines[1].endswith("fixed pandas 3.1.1: PASS")
    assert "2.2.3 PASS · 3.0.6 PASS · 3.0.10 PASS · 3.1.0 FAIL → broken since 3.1.0 (last good 3.0.6)" in lines[2]


def test_agent_tool_calls_reach_the_progress_lines(tmp_path):
    buf = io.StringIO()
    ctx = tools.RunContext(1, "B", tmp_path, "3.1.0", None, say=progress.Progress(buf))
    tools.log(ctx, "run_test", {"code": "x", "version": "3.1.0"}, True, "gagal_sepadan", 1.0)
    tools.log(ctx, "post_comment", {"body": "x"}, False, "dry run", 0)
    out = buf.getvalue()
    assert "Claude test" in out and "pandas 3.1.0: FAIL, the error the report shows" in out and "not posted (dry run)" in out
    assert (tmp_path / "actions.jsonl").read_text().count("\n") == 2
