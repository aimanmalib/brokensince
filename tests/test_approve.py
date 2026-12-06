"""JC10 `brokensince approve`: yes -> exactly one local commit; anything else / end of input -> nothing written; no upstream path.

A fake pandas remote (a temporary git repo) stands in for GitHub. Every git call in this file goes through approve._git, the one
place that drops GIT_* variables (a pre-commit hook's GIT_DIR would otherwise point at the real repo).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from brokensince import approve, config

TARGET = "pandas/tests/series/methods/test_map.py"
TARGET_SRC = '''import numpy as np

import pandas as pd
from pandas import Series
import pandas._testing as tm


def test_map_basic():
    ser = Series([1, 2])
    tm.assert_series_equal(ser.map(lambda x: x), ser)
'''
TEST_CODE = '''import pandas as pd
import pytest

def test_map_basic():
    s = pd.Series(pd.date_range("2026-10-24", periods=3))
    s = s.map(lambda dt: dt.replace(year=2067))
    s.iloc[-1] = s.iloc[-1]
'''


def _result(tmp: Path, proof: bool = True, tests: bool = True) -> Path:
    r = {"issue": 71567, "title": "BUG: map then setitem", "test_code": TEST_CODE, "verdict": "reproduced",
         "agent": {"model": "test-model"}, "sie_calls": {"by_task": {}},
         "sie": {"similar_tests": [{"file": TARGET, "name": "test_map_basic", "score": 0.98, "source": "def test_map_basic(): ..."}]
                 if tests else []},
         "checks": {"proof": proof, "reported": {"version": "3.1.0", "status": "gagal", "symptom": "gagal_sepadan",
                                                 "exc_type": "ValueError"},
                    "fixed": {"version": "3.1.1", "status": "lulus"}, "bisect": {"runs": {"3.0.0": "lulus"}}}}
    path = tmp / "set-B" / "71567.json"
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(r))
    return path


@pytest.fixture
def remote(tmp_path, monkeypatch) -> Path:
    monkeypatch.setenv("BROKENSINCE_CACHE", str(tmp_path / "cache"))
    repo = tmp_path / "pandas-remote"
    (repo / Path(TARGET).parent).mkdir(parents=True)
    (repo / TARGET).write_text(TARGET_SRC)
    (repo / "README.md").write_text("fake pandas\n")
    approve._git(["init", "-q", "-b", "main"], cwd=repo)
    approve._git(["add", "-A"], cwd=repo)
    approve._git(["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "init"], cwd=repo)
    return repo


def _clone() -> Path:
    return config.cache_dir() / config.load()["approve"]["clone_dir"]


def _log(out: Path) -> list[dict]:
    return [json.loads(x) for x in (out / config.load()["approve"]["log_name"]).read_text().splitlines()]


def test_yes_writes_exactly_one_local_commit(tmp_path, remote):
    out = tmp_path / "out"
    row = approve.approve(_result(tmp_path), out, ask=lambda q: "yes", say=lambda s: None, remote=f"file://{remote}")
    assert row["decision"] == "approved" and row["commit"]
    root = _clone()
    log = approve._git(["log", "--format=%H %s", "main..brokensince/71567"], cwd=root).stdout.strip().splitlines()
    assert len(log) == 1 and log[0].startswith(row["commit"]) and "GH#71567" in log[0]
    files = approve._git(["show", "--name-only", "--format=", row["commit"]], cwd=root).stdout.split()
    assert files == [TARGET]
    new = approve._git(["show", f"{row['commit']}:{TARGET}"], cwd=root).stdout
    assert "def test_map_basic_gh71567(" in new and new.count("def test_map_basic(") == 1
    assert "import pytest" in new and new.count("import pandas as pd") == 1
    assert new.index("import pytest") < new.index("def test_map_basic(")
    assert "# GH 71567: fails on pandas 3.1.0 with ValueError" in new
    compile(new, TARGET, "exec")
    # the clone is back on main and the remote is untouched
    assert approve._git(["branch", "--show-current"], cwd=root).stdout.strip() == "main"
    assert approve._git(["branch", "--list", "brokensince/*"], cwd=remote).stdout.strip() == ""
    assert (out / "71567.patch").read_text().startswith("From ") and (out / "71567-approved.txt").exists()
    assert _log(out) == [row]


@pytest.mark.parametrize("answer", ["no", "", "y", "YES please"])
def test_anything_else_writes_nothing(tmp_path, remote, answer):
    out = tmp_path / "out"
    row = approve.approve(_result(tmp_path), out, ask=lambda q: answer, say=lambda s: None, remote=f"file://{remote}")
    assert row["decision"] == "denied" and row["commit"] is None
    assert not (_clone() / ".git").exists() and not (out / "71567.patch").exists()
    assert _log(out)[0]["reason"].startswith("typed")


def test_end_of_input_writes_nothing(tmp_path, remote):
    def eof(q):
        raise EOFError

    out = tmp_path / "out"
    row = approve.approve(_result(tmp_path), out, ask=eof, say=lambda s: None, remote=f"file://{remote}")
    assert row == _log(out)[0] and row["decision"] == "denied" and row["reason"] == "end of input"
    assert not (_clone() / ".git").exists()


def test_second_yes_does_not_add_a_commit(tmp_path, remote):
    out = tmp_path / "out"
    first = approve.approve(_result(tmp_path), out, ask=lambda q: "yes", say=lambda s: None, remote=f"file://{remote}")
    again = approve.approve(tmp_path / "set-B" / "71567.json", out, ask=lambda q: "yes", say=lambda s: None,
                            remote=f"file://{remote}")
    assert again["commit"] is None and "already exists" in again["error"]
    log = approve._git(["log", "--format=%H", "main..brokensince/71567"], cwd=_clone()).stdout.split()
    assert log == [first["commit"]]


def test_clone_cannot_send_upstream(tmp_path, remote):
    approve.approve(_result(tmp_path), tmp_path / "out", ask=lambda q: "yes", say=lambda s: None, remote=f"file://{remote}")
    url = approve._git(["remote", "get-url", "--push", "origin"], cwd=_clone()).stdout.strip()
    assert url != f"file://{remote}" and "://" not in url


@pytest.mark.parametrize("kw,why", [({"proof": False}, "not proven"), ({"tests": False}, "SIE Score found no")])
def test_refused_without_proof_or_target(tmp_path, kw, why):
    out = tmp_path / "out"
    asked = []
    row = approve.approve(_result(tmp_path, **kw), out, ask=asked.append, say=lambda s: None)
    assert row["refused"] and why in row["reason"] and asked == []


def test_module_has_no_upstream_write_path():
    src = (config.ROOT / "brokensince" / "approve.py").read_text()
    assert not re.search(r"git push|'push'|\"push\"", src)
    for name in ("tools.py", "mcp_server.py", "agent.py"):  # the agent cannot reach it: a person runs the CLI
        imports = re.findall(r"^from \. import (.+)$", (config.ROOT / "brokensince" / name).read_text(), re.MULTILINE)
        assert not any(re.search(r"\bapprove\b", line) for line in imports)


def test_merge_keeps_file_valid_without_new_imports():
    out = approve.merge(TARGET_SRC, "import pandas as pd\n\ndef test_new():\n    pd.Series([1])\n", 1, None, None)
    assert out.count("import pandas as pd") == 1 and "# GH 1: failing test" in out and out.endswith("\n")
    compile(out, "x.py", "exec")
