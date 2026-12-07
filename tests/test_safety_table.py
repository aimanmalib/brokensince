"""README Safety table: it comes first under `## Safety`, and the cells that name a mechanism match the code that enforces it."""
import pathlib
import re
import tomllib

ROOT = pathlib.Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text()
CFG = tomllib.loads((ROOT / "config" / "brokensince.toml").read_text())


def _safety() -> str:
    return README.split("\n## Safety\n", 1)[1].split("\n## ", 1)[0]


def test_table_is_first_block_with_four_rows():
    lines = [x for x in _safety().splitlines() if x.strip()]
    assert lines[0].startswith("|")
    rows = [x for x in lines if x.startswith("| ") and not x.startswith("| The agent")]
    assert [r.split("|")[1].strip() for r in rows] == [
        "May do without asking", f"Needs a person to type `{CFG['approve']['confirm_word']}`", "Is always refused", "Is logged"]


def test_enforcing_files_exist_and_back_the_claims():
    for path in set(re.findall(r"`(brokensince/\w+\.py)`", _safety())):
        assert (ROOT / path).is_file(), path
    src = {n: (ROOT / "brokensince" / f"{n}.py").read_text() for n in ("approve", "tools", "sandbox", "issues")}
    assert "set-url\", \"--push\"" in src["approve"]                       # "push address is disabled"
    assert "\"sent\": False" in src["tools"]                                 # post_comment never sends
    assert "\"--network\", \"none\"" in src["sandbox"]
    assert "\"-X\", \"GET\"" in src["issues"]                                # GitHub read is GET only
    assert CFG["paths"]["cache"] in _safety()                               # run files go to the cache folder
    assert "has no address to" not in README
