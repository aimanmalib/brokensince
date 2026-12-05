import hashlib
import json

import pytest

from brokensince import config, control2, issues

CODE = "```python\nimport pandas as pd\npd.Series([1]).sum()\n```"


def raw(n, body=CODE):
    return {"number": n, "html_url": f"u{n}", "title": f"t{n}", "body": body, "state": "closed",
            "created_at": "2025-06-01T00:00:00Z", "labels": [{"name": "Closing Candidate"}]}


def test_mcnemar_exact_matches_binomial_tables():
    assert control2.mcnemar_exact(5, 0) == pytest.approx(0.0625)
    assert control2.mcnemar_exact(0, 5) == pytest.approx(0.0625)
    assert control2.mcnemar_exact(3, 3) == 1.0
    assert control2.mcnemar_exact(0, 0) == 1.0
    assert control2.mcnemar_exact(8, 1) == pytest.approx(20 / 512)   # 2 * (1 + 9) / 2**9


def test_known_numbers_reads_every_eval_file_but_frozen_and_itself(tmp_path):
    (tmp_path / "set.json").write_text(json.dumps([{"number": 1}, {"number": 2, "duplicate_of": 3}]))
    (tmp_path / "calibration.json").write_text(json.dumps({"closed": [4, 5]}))
    (tmp_path / "culprit-truth.json").write_text(json.dumps({"6": {"verdict": "x"}}))
    (tmp_path / "open-20261205.json").write_text(json.dumps({"issues": [{"number": 7}]}))
    (tmp_path / "FROZEN.json").write_text(json.dumps({"set": {"n": 99}}))
    (tmp_path / "control2.json").write_text(json.dumps([{"number": 98}]))
    assert control2.known_numbers(tmp_path, "control2.json") == {1, 2, 3, 4, 5, 6, 7}


def test_draw_is_seeded_and_independent_of_input_order():
    rows = [{"number": n} for n in range(100)]
    a = control2.draw(rows, 10, 7)
    assert a == control2.draw(list(reversed(rows)), 10, 7)
    assert a == sorted(a, key=lambda r: r["number"]) and len(a) == 10


def test_build_pages_drops_known_and_codeless_and_keeps_old_entries(tmp_path, monkeypatch):
    old = {"control": {"file": "control.json", "sha256": "abc", "n": 1}}
    (tmp_path / "FROZEN.json").write_text(json.dumps(old, indent=1))
    (tmp_path / "control.json").write_text(json.dumps([{"number": 3}]))
    pages = []

    def fake_search(q, limit=100, sort=None, page=1):
        pages.append((q, page))
        if "Closing Candidate" not in q:
            return []
        return [raw(n) for n in range(1, 101)] if page == 1 else [raw(n) for n in range(101, 121)]
    monkeypatch.setattr(issues, "search", fake_search)
    monkeypatch.setattr(issues, "fetch", lambda n: raw(n, body=CODE if n % 2 else "no code here"))
    monkeypatch.setattr(control2, "cfg", lambda: {"file": "control2.json", "n": 5, "seed": 1, "created_since": "2025-01-01",
                                                  "search_pages": 3})
    out = control2.build(tmp_path)
    assert out["pool"] == 59                                # odd numbers 1..119, minus the known #3
    assert ("repo:pandas-dev/pandas is:issue is:closed created:>=2025-01-01 label:\"Closing Candidate\"", 2) in pages
    assert not any(p == 3 for _, p in pages)               # a short page ends the label
    frozen = json.loads((tmp_path / "FROZEN.json").read_text())
    assert frozen["control"] == old["control"]
    path = tmp_path / "control2.json"
    assert frozen["control2"]["sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
    rows = json.loads(path.read_text())
    assert len(rows) == 5 and all(r["number"] % 2 and r["number"] != 3 for r in rows)
    with pytest.raises(SystemExit):                        # a frozen set is never rebuilt in place
        control2.build(tmp_path)


def _res(folder, n, verdict, dup=None):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{n}.json").write_text(json.dumps({"issue": n, "verdict": verdict, "duplicate_of": dup}))


def test_paired_counts_discordant_pairs_over_both_sets(tmp_path):
    ev, res = tmp_path / "eval", tmp_path / "eval" / "results"
    ev.mkdir()
    (ev / "c1.json").write_text(json.dumps([{"number": 1}, {"number": 2}, {"number": 3, "control_label": "Duplicate Report"}]))
    (ev / "c2.json").write_text(json.dumps([{"number": 4}, {"number": 5}]))
    for n, v in ((1, "reproduced"), (2, "not_a_bug"), (3, "reproduced")):
        _res(res / "s1" / "control-A", n, v)
    for n, v, d in ((1, "cannot_reproduce", None), (2, "not_a_bug", None), (3, "reproduced", 9)):
        _res(res / "s1" / "control-B", n, v, d)
    for n, v in ((4, "reproduced"), (5, "duplicate")):
        _res(res / "s2" / "control2-A", n, v)
        _res(res / "s2" / "control2-B", n, "needs_info")
    p = control2.paired(res, ev, [("s1", "control", "c1.json"), ("s2", "control2", "c2.json")])
    assert p["n"] == 5 and p["B_correct"] == 5 and p["A_correct"] == 2
    assert p["sets"][0]["b_only"] == [1, 3] and p["sets"][1]["b_only"] == [4]
    assert p["b_only"] == 3 and p["a_only"] == 0 and p["both"] == 2 and p["neither"] == 0
    assert p["p"] == pytest.approx(0.25)
    assert "| **pooled** | 5 | 5 | 2 | 3 | 0 | 0.2500 |" in control2.render(p)


def test_committed_paired_file_matches_committed_results():
    """The pooled numbers quoted in README/site come from paired.json; it must equal a fresh count of the result files."""
    runs = sorted((config.ROOT / "eval" / "results").glob("control2-*/paired.json"))
    if not runs:
        pytest.skip("no control2 run committed yet")
    c = control2.cfg()
    fresh = control2.paired(config.ROOT / "eval" / "results", config.ROOT / "eval",
                            [(c["first_stamp"], "control", "control.json"), (runs[-1].parent.name, "control2", c["file"])])
    assert json.loads(runs[-1].read_text()) == json.loads(json.dumps(fresh))
