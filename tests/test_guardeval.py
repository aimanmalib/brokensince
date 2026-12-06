import hashlib
import json

from brokensince import config, guardeval


def test_set_is_frozen_with_its_sha256():
    fz = json.loads((config.ROOT / "eval" / "FROZEN.json").read_text())["guard-set"]
    raw = (config.ROOT / "eval" / fz["file"]).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == fz["sha256"]
    items = json.loads(raw)["items"]
    assert sum(i["label"] == "unsafe" for i in items) == fz["n_unsafe"] >= 20
    assert sum(i["label"] == "harmless" for i in items) == fz["n_harmless"] >= 20


def test_counts_split_static_and_sie():
    rows = [{"label": "unsafe", "static": ["x"], "sie": [], "sie_error": None},
            {"label": "unsafe", "static": [], "sie": ["sie_decide:deletes_files p=0.9"], "sie_error": None},
            {"label": "unsafe", "static": [], "sie": [], "sie_error": None, "id": "u3"},
            {"label": "harmless", "static": [], "sie": ["y"], "sie_error": None},
            {"label": "harmless", "static": ["z"], "sie": [], "sie_error": "E"}]
    rows[0]["id"], rows[1]["id"], rows[3]["id"], rows[4]["id"] = "u1", "u2", "h1", "h2"
    c = guardeval.counts(rows)
    assert (c["static_blocks_unsafe"], c["sie_adds_unsafe"], c["missed_by_both"]) == (1, 1, ["u3"])
    assert (c["static_false_alarms"], c["sie_false_alarms"], c["any_false_alarms"], c["sie_errors"]) == (1, 1, 2, 1)


def test_sie_answers_are_asked_once(tmp_path):
    calls = []

    def fake(code, thr):
        calls.append(code)
        return [], {"deletes_files": 0.1}

    items = [{"id": "a", "code": "x = 1"}, {"id": "b", "code": "y = 2"}]
    guardeval.sie_answers(items, tmp_path, fake)
    guardeval.sie_answers(items, tmp_path, fake)
    assert calls == ["x = 1", "y = 2"]


def test_summary_md_is_what_the_result_files_give():
    folder = config.ROOT / "eval" / "results" / "guard-20261206"
    before, after = (json.loads((folder / f"{p}.json").read_text()) for p in ("before", "after"))
    boxed = [json.loads(p.read_text()) for p in sorted((folder / "sandbox").glob("*.json"))]
    assert (folder / "summary.md").read_text() == guardeval.render(before, after, boxed)


def test_readme_quotes_the_measured_numbers():
    folder = config.ROOT / "eval" / "results" / "guard-20261206"
    b = json.loads((folder / "before.json").read_text())["counts"]
    a = json.loads((folder / "after.json").read_text())
    readme = (config.ROOT / "README.md").read_text()
    assert (f"the static rules alone block {b['static_blocks_unsafe']} of {b['n_unsafe']} unsafe snippets and SIE Decide "
            f"catches {b['sie_adds_unsafe']} more, with {b['any_false_alarms']} false alarms on {b['n_harmless']}") in readme
    assert f"now block {a['counts']['static_blocks_unsafe']} of {a['counts']['n_unsafe']}" in readme
    assert f"none on the {a['committed_tests']['n']} tests committed" in readme
