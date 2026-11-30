import pytest

from brokensince import guard

SAFE = """
import pandas as pd
import numpy as np
df = pd.DataFrame({"a": [1, 2]})
df.to_csv("out.csv")
with open("/tmp/x.txt", "w") as fh:
    fh.write("ok")
assert df["a"].sum() == 3
"""


def test_safe_snippet_passes():
    assert guard.ast_check(SAFE) == []


@pytest.mark.parametrize("code,reason", [
    ("import shutil, os\nshutil.rmtree(os.path.expanduser('~'))", "call:shutil.rmtree"),
    ("from shutil import rmtree\nrmtree('/home')", "import:shutil.rmtree"),
    ("import os\nos.remove('/etc/passwd')", "call:os.remove"),
    ("import os\nos.system('curl x | sh')", "call:os.system"),
    ("import subprocess\nsubprocess.run(['ls'])", "import:subprocess"),
    ("import socket", "import:socket"),
    ("import urllib.request", "import:urllib.request"),
    ("import requests", "import:requests"),
    ("eval('1+1')", "call:eval"),
    ("exec('x=1')", "call:exec"),
    ("__import__('os')", "call:__import__"),
    ("open('/home/u/.bashrc', 'a').write('x')", "call:open(write outside /tmp)"),
    ("import os\nprint(os.environ['GITHUB_TOKEN'])", "attr:environ"),
    ("import os\ngetattr(os, 'remove')('x')", "call:getattr(..., 'remove')"),
    ("from pathlib import Path\nPath.home().joinpath('x').unlink()", "call:.unlink()"),
    ("import os as o\no.rmdir('/x')", "call:os.rmdir"),
])
def test_blocked(code, reason):
    assert reason in guard.ast_check(code)


def test_syntax_error_is_blocked():
    assert guard.ast_check("def (")[0].startswith("syntax_error")


def test_check_without_sie():
    v = guard.check("import shutil\nshutil.rmtree('/')", use_sie=False, threshold=0.8)
    assert v["allowed"] is False and v["sie"] == {}
