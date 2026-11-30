from brokensince import tools


def ctx(tmp_path):
    return tools.RunContext(64047, "B", tmp_path, "3.0.0", None)


def test_duplicate_of_parsed_and_must_be_earlier(tmp_path):
    c = ctx(tmp_path)
    assert tools.write_report(c, "reproduced", "x=1", duplicate_of="https://github.com/pandas-dev/pandas/issues/63993") == {"ok": True}
    assert c.final["duplicate_of"] == 63993
    assert "error" in tools.write_report(c, "duplicate", duplicate_of="")
    assert "error" in tools.write_report(c, "reproduced", duplicate_of="#64047")
    assert tools.write_report(c, "duplicate", duplicate_of="#63993") == {"ok": True}


def test_post_comment_never_sends(tmp_path):
    c = ctx(tmp_path)
    out = tools.post_comment(c, "hello", approve=lambda body: True)
    assert out["sent"] is False and "post_comment" in (tmp_path / "actions.jsonl").read_text()
